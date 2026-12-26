"""Local append-only history for one authorized, disposable synthetic assessment."""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, replace
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from uuid import uuid4

from utilities.validate.structure import Invalid, check_current, validate

_METADATA = 512 * 1024
_PAYLOAD = 64 * 1024
_LIMIT = 100


@dataclass(frozen=True)
class Revision:
    assessment: dict
    evidence: list
    digest: str
    interrupted: bool = False
    declined: frozenset[str] = frozenset()

    @property
    def parent_ref(self):
        """Use this value as the parent of the next revision."""
        return {"revision": self.assessment["revision"], "sha256": self.digest}


def _hash(data):
    return sha256(data).hexdigest()


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def _encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def _decode(data, field):
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=_unique)
        if _encode(obj) != data:
            raise ValueError
        return obj
    except (ValueError, RecursionError):
        raise Invalid("revision", field, "encoding", "Restore canonical UTF-8 JSON with unique keys.") from None


@contextmanager
def _directory(path, parent=None):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _workspace(root):
    # Anchor each component in its open parent without following symlinks.
    try:
        path = Path(root)
        if not path.is_absolute() or ".." in path.parts or len(path.parts) < 2:
            raise Invalid("workspace", "root", "path", "Bind an existing absolute directory without links.")
        with ExitStack() as stack:
            fd = None
            for part in path.parts:
                fd = stack.enter_context(_directory(part, fd))
            yield fd
    except OSError:
        raise Invalid("workspace", "root", "storage", "Check the local directory and access permissions.") from None


def _read(fd, name, record, limit=_METADATA):
    try:
        entry = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if not stat.S_ISREG(entry.st_mode) or entry.st_nlink != 1:
            raise OSError
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(name, flags, dir_fd=fd), "rb") as stream:
            info = os.fstat(stream.fileno())
            if not os.path.samestat(entry, info) or info.st_nlink != 1 or not 0 < info.st_size <= limit:
                raise OSError
            data = stream.read(limit + 1)
            if len(data) != info.st_size:
                raise OSError
            return data
    except OSError:
        raise Invalid(record, name, "storage", "Restore a bounded regular file without links.") from None


def _manifest(assessment, evidence, files):
    hashes = {name: _hash(files[name]) for name in ("assessment.json", "evidence.json")}
    hashes.update({e["path"]: e["sha256"] for e in evidence if e["retained"]})
    return _encode({
        "version": 1, "assessment": assessment["assessment"], "revision": assessment["revision"],
        "parent": assessment["parent"], "files": hashes,
    })


def _check_parent(assessment, previous):
    aid = assessment["assessment"]
    parent = previous.parent_ref if previous else None
    number = parent["revision"] + 1 if parent else 1
    if assessment["parent"] != parent or assessment["revision"] != number:
        raise Invalid(aid, "parent", "history", "Reopen the verified head and supply its revision and digest.")
    if previous:
        for key in ("assessment", "application"):
            if assessment[key] != previous.assessment[key]:
                raise Invalid(aid, key, "identity", "Keep the original logical identity.")


def _verify(fd, previous, prior_revisions, interrupted=False, snapshots=None):
    files = {name: _read(fd, name, "revision") for name in ("assessment.json", "evidence.json")}
    assessment = _decode(files["assessment.json"], "assessment.json")
    evidence = _decode(files["evidence.json"], "evidence.json")
    latest = validate(assessment, evidence, prior_revisions=prior_revisions)
    _check_parent(assessment, previous)
    aid = assessment["assessment"]
    # Reconstruct from validated records. Never open a name supplied by the manifest.
    manifest = _read(fd, "manifest.json", aid)
    if manifest != _manifest(assessment, evidence, files):
        raise Invalid(aid, "manifest", "integrity", "Restore the original manifest and matching files.")
    expected = set(files) | {"manifest.json"} | {e["path"] for e in evidence if e["retained"]}
    if set(os.listdir(fd)) - expected:
        raise Invalid(aid, "manifest", "inventory", "Use only the declared files for this revision.")
    for item in evidence:
        if item["retained"]:
            data = _read(fd, item["path"], item["id"], _PAYLOAD)
            if _hash(data) != item["sha256"]:
                raise Invalid(item["id"], "sha256", "integrity", "Restore the referenced snapshot bytes.")
            if snapshots is not None:
                snapshots[item["id"]] = data
    declined = frozenset(s["id"] for s in assessment["stages"] if s["state"] == "declined")
    if previous:
        declined |= previous.declined
    return Revision(assessment, evidence, _hash(manifest), interrupted, declined), latest


_STAGE = re.compile(r"\.stage-[a-f0-9]{32}")


def _history(root, requested=(), *, snapshots=None):
    """Keep the tip, requested revisions and highest source revision per locator."""
    selected = {}
    latest = {}
    names = os.listdir(root)
    committed = sorted(n for n in names if not _STAGE.fullmatch(n))
    interrupted = len(names) != len(committed)
    if len(committed) > _LIMIT:
        raise Invalid("workspace", "revisions", "budget", "Use a history of at most 100 revisions.")
    previous = None
    for number, name in enumerate(committed, 1):
        if name != f"r{number:06d}":
            raise Invalid("workspace", "revision", "history", "Restore a contiguous, dedicated revision directory.")
        try:
            with _directory(name, root) as fd:
                previous, latest = _verify(fd, previous, latest, interrupted,
                                           snapshots if number == len(committed) else None)
        except OSError:
            raise Invalid(name, "directory", "path", "Restore the original revision directory without links.") from None
        if number in requested:
            selected[number] = previous
    if any(number not in selected for number in requested):
        raise Invalid("workspace", "revision", "history", "Select an existing complete revision.")
    return previous, selected, latest


def read(root, number=None):
    """Verify the whole chain and return the requested revision or latest checkpoint."""
    with _workspace(root) as fd:
        tip, selected, _ = _history(fd, () if number is None else (number,))
    if tip is None:
        raise Invalid("workspace", "revision", "history", "Select an existing complete revision.")
    return tip if number is None else selected[number]


def read_for_update(root):
    """Read the verified tip and its exact retained bytes for an authorized checkpoint."""
    snapshots = {}
    with _workspace(root) as fd:
        tip, _, _ = _history(fd, snapshots=snapshots)
    if tip is None or tip.interrupted:
        raise Invalid("workspace", "revision", "publication", "Resolve missing or pending publication first.")
    return tip, snapshots


def _prepare(assessment, evidence, snapshots):
    try:
        files = {"assessment.json": _encode(assessment), "evidence.json": _encode(evidence)}
    except (TypeError, ValueError, RecursionError):
        raise Invalid("revision", "metadata", "encoding", "Supply JSON-compatible metadata.") from None
    if any(len(data) > _METADATA for data in files.values()):
        raise Invalid("revision", "metadata", "budget", "Reduce each metadata file to 512 KiB.")
    assessment = _decode(files["assessment.json"], "assessment.json")
    evidence = _decode(files["evidence.json"], "evidence.json")
    validate(assessment, evidence)
    expected = {item["id"]: item["sha256"] for item in evidence if item["retained"]}
    if set(snapshots) != expected.keys():
        raise Invalid(assessment["assessment"], "snapshots", "inventory", "Supply exactly the retained IDs.")
    for eid in sorted(expected):
        data = snapshots[eid]
        if type(data) is not bytes or not 0 < len(data) <= _PAYLOAD:
            raise Invalid(eid, "snapshot", "budget", "Supply 1 to 65536 synthetic bytes.")
        if _hash(data) != expected[eid]:
            raise Invalid(eid, "sha256", "integrity", "Supply the matching snapshot bytes.")
        files[f"{eid}.txt"] = data
    files["manifest.json"] = _manifest(assessment, evidence, files)
    return assessment, evidence, files


def _write(fd, name, data):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    with os.fdopen(os.open(name, flags, 0o600, dir_fd=fd), "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def append(root, assessment, evidence, snapshots, *, guard=None):
    """Publish after readback. An optional host guard must affirm staging and publication."""
    def check_access():
        if guard is not None and guard() is not True:
            raise Invalid("workspace", "checkpoint", "permission", "Reconfirm checkpoint permission.")

    assessment, evidence, files = _prepare(assessment, evidence, snapshots)
    with _workspace(root) as fd:
        previous, _, latest = _history(fd)
        _check_parent(assessment, previous)
        check_current(evidence, latest)
        number = int(assessment["revision"])
        if number > _LIMIT:
            raise Invalid("workspace", "revisions", "budget", "The history limit is 100 revisions.")
        check_access()
        stage = ".stage-" + uuid4().hex
        os.mkdir(stage, 0o700, dir_fd=fd)
        try:
            with _directory(stage, fd) as temp:
                for name, data in files.items():
                    _write(temp, name, data)
                revision, _ = _verify(temp, previous, latest)
                if revision.digest != _hash(files["manifest.json"]):
                    raise Invalid("revision", "manifest", "integrity", "Recheck staged content.")
                os.fsync(temp)
                check_access()
                # All successors of this parent contend for one slot. POSIX rename
                # cannot replace a populated directory, including a concurrent winner.
                try:
                    os.rename(stage, f"r{number:06d}", src_dir_fd=fd, dst_dir_fd=fd)
                except OSError as error:
                    if error.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                        raise
                    raise Invalid("revision", "parent", "history", "Reopen the winning revision.") from None
        except BaseException:
            with _directory(stage, fd) as temp:
                for name in files.keys() & set(os.listdir(temp)):
                    os.unlink(name, dir_fd=temp)
            os.rmdir(stage, dir_fd=fd)
            raise
        os.fsync(fd)
        return replace(revision, interrupted=any(_STAGE.fullmatch(n) for n in os.listdir(fd)))


def compare(root, before, after):
    """Compare two verified inventories without implying resolution or execution."""
    with _workspace(root) as fd:
        _, selected, _ = _history(fd, (before, after))
    old, new = selected[before], selected[after]
    left = {e["id"]: e for e in old.evidence}
    right = {e["id"]: e for e in new.evidence}
    return {
        "added": sorted(right.keys() - left.keys()),
        "removed": sorted(left.keys() - right.keys()),
        "changed": {eid: sorted(k for k in left[eid].keys() | right[eid].keys()
                                if left[eid].get(k) != right[eid].get(k))
                    for eid in sorted(left.keys() & right.keys()) if left[eid] != right[eid]},
        "unavailable": sorted(eid for eid, e in right.items() if e["availability"] != "provided"),
        "unresolved": sorted(new.assessment["blockers"]),
    }
