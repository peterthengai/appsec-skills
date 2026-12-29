"""Run or resume the public invoice exercise. Never point this at real data."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluations.coordinator.fixture import request, state
from evaluations.discovery.fixture import authorize, grant
from evaluations.records.fixture import invoice
from utilities.assessment import assess, reconcile, render, validate
from utilities.coordinator import coordinate
from utilities.discovery import discover
from utilities.records import append, read, read_for_update


CASES = {
    "design": [1, 2],
    "source": [1, 2, 3, 5, 6],
    "missing": [1, 2, 3, 5],
    "recheck": [1, 2, 3, 5, 7],
}


def selection(tip, case):
    """Separate, fixed synthetic host. The default discovery grant stays unchanged."""
    req = request(tip.parent_ref)
    req["sources"] = ["S" + str(i) for i in CASES[case]]
    policy = grant()
    policy["budget"].update(maxReads=5, maxBytes=2048)
    for entries in policy["permissions"].values():
        entries[:] = [dict(operation=op, source=s) for s in req["sources"] for op in ("read", "record")]
    return req, policy


def advance(root, case, *, withdraw=False):
    if case == "recheck":
        current, data = read_for_update(root)
        _, entries, updates = invoice(current.parent_ref)
        a = deepcopy(current.assessment)
        a.update(parent=current.parent_ref, revision=a["revision"] + 1)
        stage = next(s for s in a["stages"] if s["id"] == "appsec-discover")
        stage.update(state="pending", reason="inventory-revision")
        a["references"] = [{k: record[k] for k in ("id", "sha256", "sourceRevision")}
                           for record in entries if record["validity"] == "current"]
        if any(updates.get(i) != data[i] for i in data):
            raise ValueError("Source comparison failed")
        first = append(root, a, entries, updates)
    else:
        first = append(root, *invoice())
    req, policy = selection(first, case)
    plan = coordinate(root, req, policy, state=state, authorize=authorize)
    req["base"] = plan["checkpoint"]
    if withdraw:
        req["decision"] = "decline"
    receipt = discover(root, req, policy, state=state, authorize=authorize)
    tip, data = read_for_update(root)
    if tip.parent_ref != receipt["checkpoint"] or receipt["status"] not in ("completed", "partial"):
        raise ValueError("Review stopped. No report.")
    return tip, {ref["id"]: data[ref["id"]] for ref in receipt["inputs"]}


def checked(root):
    """Reconstruct authorized synthetic revisions independently of editable outputs."""
    actual = read(root)
    if actual.interrupted or actual.declined or actual.assessment["revision"] not in (3, 6):
        raise ValueError("Incomplete or stopped history")
    first = read(root, 3)
    receipt = first.assessment["extensions"]["appsec-discover-r3"]
    choices = [c for c in ("design", "missing", "source")
               if selection(first, c)[0]["sources"] == receipt["sources"]]
    if len(choices) != 1:
        raise ValueError("Unknown scope")
    cases = choices
    if actual.parent_ref != first.parent_ref:
        if cases != ["source"]:
            raise ValueError("Recheck requires a comparable source assessment")
        cases.append("recheck")
    previous = None
    with TemporaryDirectory() as scratch:
        for case in cases:
            tip, selected = advance(Path(scratch).resolve(), case)
            observed = read(root, tip.assessment["revision"])
            if tip.parent_ref != observed.parent_ref:
                raise ValueError("Unexpected revision or component. Preserve history and reconcile.")
            model = assess(observed, selected, previous)
            validate(model, observed, selected, previous)
            previous = model
    return model


def export(folder, model, edited=None, baseline=None):
    folder.mkdir(mode=0o700)
    def save(name, text):
        path = folder / name
        with path.open("xb") as f:
            f.write(text.encode())
        if path.read_bytes() != text.encode():
            raise OSError("Readback failed")

    save("assessment.json", json.dumps(model, indent=2) + "\n")
    working = render(model, True)
    final = render(model)
    save("baseline.md", working)
    if edited is not None:
        try:
            working = reconcile(baseline, edited, working)
            final = reconcile(baseline, edited, final)
        except ValueError:
            save("CONFLICT.md", "Resolve the disputed edit in the prior working file. "
                 "Compare it with baseline.md here. No final report issued.\n")
            raise
    save("working.md", working)
    save("final.md", final)


def run(mode, folder, *, edits=None):
    fixture = Path(__file__).resolve().parents[1] / "invoice" / "materials.json"
    digest = sha256(json.dumps(json.loads(fixture.read_bytes()), sort_keys=True).encode()).hexdigest()
    if digest != "065f4fa041369fed77541df4648123ea8138906fcb470c4edadd00f934047c93":
        raise ValueError("Changed fixture. Reconcile identity and evidence first.")
    base = Path(folder).absolute()
    if base.resolve() != base or base.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("Choose a separate absolute workspace without links")
    root = base / "history"
    if mode in ("design", "source", "missing"):
        if edits is not None:
            raise ValueError("Start without edits")
        base.mkdir(mode=0o700)
        root.mkdir(mode=0o700)
        advance(root, mode)
    elif mode not in ("resume", "recheck"):
        raise ValueError("Unknown mode")
    model = checked(root)
    edited = baseline = None
    if edits is None and mode in ("resume", "recheck"):
        reports = [p for p in base.iterdir() if re.fullmatch(r"report-[1-9][0-9]{0,2}", p.name)]
        if reports:
            edits = max(reports, key=lambda p: int(p.name[7:])).name
    if edits is not None:
        if not re.fullmatch(r"report-[1-9][0-9]{0,2}", edits):
            raise ValueError("Select a local report directory")
        source = base / edits / "working.md"
        if source.resolve() != source or not source.is_file() or source.stat().st_nlink != 1 or source.stat().st_size > 65536:
            raise ValueError("Expected one bounded local working file")
        baseline = render(model, True)
        edited = source.read_text(encoding="utf-8")
        final = source.with_name("final.md")
        if final.resolve() != final or not final.is_file() or final.stat().st_nlink != 1 or final.stat().st_size > 65536:
            raise ValueError("Reconcile the incomplete report before continuing")
        public = final.read_text(encoding="utf-8")
        if public != render(model):
            carried = reconcile(render(model), public, baseline)
            if edited != baseline and carried != edited:
                raise ValueError("Conflicting working and final edits")
            edited = carried
    if mode == "recheck":
        if model["claims"]["G1"]["state"] != "open":
            raise ValueError("No comparable inventory gap to recheck")
        if edited is not None:
            # Reject edits before advancing the immutable evidence history.
            reconcile(baseline, edited, baseline)
        advance(root, mode)
        model = checked(root)
    directory = next(base / f"report-{i}" for i in range(1, 1000)
                     if not (base / f"report-{i}").exists())
    export(directory, model, edited, baseline)
    return directory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["design", "source", "missing", "resume", "recheck"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--edits", help="Earlier report directory name within this exercise")
    options = parser.parse_args()
    print(run(options.mode, options.folder, edits=options.edits))
