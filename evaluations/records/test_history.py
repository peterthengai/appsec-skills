from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from evaluations.records.fixture import invoice
from utilities import records
from utilities.records import append, compare, read
from utilities.validate import Invalid, evaluate

# The child imports from this checkout and receives only the moved directory.
_OFFLINE = """
import sys
def offline(event, args):
    if event.startswith('socket.'):
        raise AssertionError('offline test')
sys.addaudithook(offline)
"""


class History(unittest.TestCase):
    def setUp(self):
        # Use an explicitly selected scratch parent when /tmp is not appropriate.
        base = os.environ.get("A02_SCRATCH")
        self.temp = TemporaryDirectory(dir=base)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "history"
        self.root.mkdir(mode=0o700)
        self.first = append(self.root, *invoice())
        self.initial = self.snapshot()
        self.second = invoice(self.first.parent_ref)

    def snapshot(self):
        return {f.relative_to(self.root): f.read_bytes() for f in self.root.rglob("*")
                if not f.is_symlink() and f.is_file()}

    def child(self, code):
        return subprocess.run([sys.executable, "-B", "-c", _OFFLINE + code, str(self.root)],
                              capture_output=True, text=True, timeout=20)

    def rejected(self, candidate, gate):
        before = self.snapshot()
        with self.assertRaises(Invalid) as error:
            append(self.root, *candidate)
        self.assertEqual(error.exception.diagnostic.gate, gate)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(list(self.root.glob(".stage-*")))
        return error.exception.diagnostic

    def test_move_and_resume_in_fresh_offline_process(self):
        second = append(self.root, *self.second)
        self.root = self.root.rename(self.base / "moved")
        result = self.child("""
import json
from utilities.records import compare, read
root = sys.argv[1]
first, latest = read(root, 1), read(root)
print(json.dumps([first.parent_ref, latest.assessment, latest.evidence, compare(root, 1, 2)]))
""")
        self.assertEqual(result.returncode, 0, result.stderr)
        first, assessment, evidence, delta = json.loads(result.stdout)
        self.assertEqual(first, self.first.parent_ref)
        self.assertEqual(assessment, self.second[0])
        self.assertEqual(evidence, self.second[1])
        self.assertEqual(read(self.root), second)
        self.assertEqual(delta, {
            "added": ["E7"], "changed": {"E6": ["validity"]}, "removed": [],
            "unavailable": ["E4"],
            "unresolved": ["deployment-unknown", "execution-unknown", "policy-unknown"],
        })
        for path, data in self.initial.items():
            self.assertEqual((self.root / path).read_bytes(), data)

    def test_duplicate_id_and_parent_identity(self):
        candidate = deepcopy(self.second)
        candidate[1].append(candidate[1][0])
        self.assertEqual(self.rejected(candidate, "identity").record, "E1")
        for field, value, gate in (
            ("application", "other", "identity"), ("assessment", "A2", "identity"),
            ("revision", 3, "history"), ("parent", None, "history"),
            ("parent", {"revision": 1, "sha256": "0" * 64}, "history"),
        ):
            with self.subTest(field=field):
                candidate = deepcopy(self.second)
                candidate[0][field] = value
                self.rejected(candidate, gate)
        self.rejected(invoice(), "history")
        winner = append(self.root, *self.second)
        self.rejected(self.second, "history")
        self.assertEqual(read(self.root), winner)
        self.assertEqual(read(self.root, 1), self.first)

    def test_concurrent_successors_reach_same_publication_point(self):
        rename = os.rename
        ready = Barrier(2, timeout=10)

        def publish(*args, **kwargs):
            ready.wait()
            return rename(*args, **kwargs)

        def attempt(label):
            candidate = deepcopy(self.second)
            candidate[0]["extensions"]["writer"] = label
            try:
                return append(self.root, *candidate)
            except Invalid as error:
                return error.diagnostic.gate

        with patch.object(records.os, "rename", publish), ThreadPoolExecutor(2) as pool:
            outcomes = list(pool.map(attempt, ["one", "two"]))
        self.assertEqual(outcomes.count("history"), 1)
        winner = next(r for r in outcomes if r != "history")
        self.assertEqual(winner.parent_ref, read(self.root).parent_ref)
        self.assertEqual(read(self.root, 1), self.first)
        self.assertEqual(sorted(os.listdir(self.root)), ["r000001", "r000002"])

    def test_versions_unknown_required_fields_and_sensitive_values(self):
        for index, key, value, gate in (
            (0, "version", 2, "version"), (1, "version", 2, "version"),
            (0, "unsupported", "private-marker", "schema"),
            (1, "sensitivity", "restricted", "schema"), (1, "origin", "private", "schema"),
            (0, "date", "2026-02-30", "schema"), (1, "id", "private-marker", "schema"),
        ):
            with self.subTest(index=index, key=key):
                candidate = deepcopy(self.second)
                row = candidate[1][0] if index else candidate[0]
                row[key] = value
                diagnostic = self.rejected(candidate, gate)
                self.assertNotIn("private-marker", str(diagnostic))
        self.assertEqual(read(self.root), self.first)

    def test_stale_unknown_and_unreviewed_citations(self):
        for key, value in (("id", "E99"), ("id", "E4"), ("id", "E6"),
                           ("sha256", "0" * 64), ("sourceRevision", 99)):
            with self.subTest(key=key):
                candidate = deepcopy(self.second)
                candidate[0]["references"][-1][key] = value
                self.rejected(candidate, "reference")
        candidate = deepcopy(self.second)
        candidate[1][0]["reviewed"] = False
        self.rejected(candidate, "reference")
        candidate[0]["references"].pop(0)
        self.assertEqual(append(self.root, *candidate).evidence[0]["reviewed"], False)

    def test_superseded_inventory_cannot_be_relabelled_current(self):
        candidate = deepcopy(self.second)
        candidate[1][-2]["validity"] = "current"
        self.rejected(candidate, "reference")
        candidate[1][-1]["validity"] = "historical"
        candidate[0]["references"] = self.first.assessment["references"]
        self.assertEqual(self.rejected(candidate, "reference").record, "E6")

    def test_omitting_newer_inventory_does_not_restore_old_citations(self):
        second = append(self.root, *self.second)
        candidate = invoice()
        candidate[0].update(revision=3, parent=second.parent_ref, date="2026-01-03")
        diagnostic = self.rejected(candidate, "reference")
        self.assertEqual((diagnostic.record, diagnostic.field), ("E6", "sourceRevision"))

        # A gap is valid, but cannot erase the known revision for locator T1.
        gap = deepcopy(candidate)
        gap[0]["references"].pop()
        gap[1].pop()
        del gap[2]["E6"]
        third = append(self.root, *gap)
        candidate[0].update(revision=4, parent=third.parent_ref)
        self.rejected(candidate, "reference")
        restored = invoice(third.parent_ref)
        restored[0].update(revision=4, date="2026-01-04")
        fourth = append(self.root, *restored)
        self.assertEqual(read(self.root), fourth)

    def test_resume_rejects_internally_consistent_stale_inventory(self):
        second = append(self.root, *self.second)
        assessment, evidence, snapshots = invoice()
        assessment.update(revision=3, parent=second.parent_ref, date="2026-01-03")
        # Reproduce a committed revision from the earlier, single-inventory writer.
        _, _, files = records._prepare(assessment, evidence, snapshots)
        folder = self.root / "r000003"
        folder.mkdir()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        before = self.snapshot()
        result = evaluate(self.root)
        self.assertEqual(result["status"], "blocked")
        diagnostic = result["diagnostics"][0]
        self.assertEqual((diagnostic["record"], diagnostic["field"], diagnostic["gate"]),
                         ("E6", "sourceRevision", "reference"))
        self.assertEqual(self.snapshot(), before)

    def test_invalid_records_on_disk_fail_before_payload_access(self):
        folder = self.root / "r000001"
        path = folder / "evidence.json"
        records_on_disk = json.loads(path.read_bytes())
        for key, value, gate in (("version", 2, "version"), ("path", "../other", "schema"),
                                 ("sha256", "0" * 64, "reference")):
            with self.subTest(key=key):
                items = deepcopy(records_on_disk)
                items[0][key] = value
                path.write_bytes(records._encode(items))
                before = self.snapshot()
                with patch.object(records, "_read", wraps=records._read) as opened:
                    result = evaluate(self.root)
                self.assertEqual(result["diagnostics"][0]["gate"], gate)
                self.assertEqual([call.args[1] for call in opened.call_args_list],
                                 ["assessment.json", "evidence.json"])
                self.assertEqual(self.snapshot(), before)
        path.write_bytes(b'[{"id":"E1","id":"E2"}]')
        self.assertEqual(evaluate(self.root)["diagnostics"][0]["gate"], "encoding")

    def test_preflight_rejects_paths_without_opening_them(self):
        for name in ("../other", "/outside", "E2.txt", "sub/E1.txt", "C:\\other", "E1.txt\n"):
            with self.subTest(name=name):
                candidate = deepcopy(self.second)
                candidate[1][0]["path"] = name
                with patch.object(records, "_read", side_effect=AssertionError("unexpected read")):
                    result = self.rejected(candidate, "reference" if name == "E2.txt" else "schema")
                self.assertEqual(result.field, "path")

    def test_links_and_missing_files_block_resume(self):
        alias = self.base / "alias"
        alias.symlink_to(self.root)
        with self.assertRaises(Invalid):
            read(alias)
        revision = self.root / "r000001"
        saved = revision.rename(self.base / "saved")
        revision.symlink_to(saved)
        with self.assertRaises(Invalid):
            read(self.root)
        revision.unlink()
        saved.rename(revision)
        path = revision / "E1.txt"
        outside = path.rename(self.base / "other")
        with self.assertRaises(Invalid):
            read(self.root)
        for link in (path.symlink_to, path.hardlink_to):
            link(outside)
            with self.assertRaises(Invalid) as error:
                read(self.root)
            self.assertEqual(error.exception.diagnostic.gate, "storage")
            path.unlink()
        outside.rename(path)
        self.assertEqual(read(self.root), self.first)

    def test_corrupt_staged_or_historical_bytes(self):
        candidate = deepcopy(self.second)
        candidate[2]["E7"] += b"altered"
        self.assertEqual(self.rejected(candidate, "integrity").record, "E7")
        append(self.root, *self.second)
        for name in ("manifest.json", "E1.txt", "assessment.json", "evidence.json"):
            with self.subTest(name=name):
                path = self.root / "r000001" / name
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                before = self.snapshot()
                with self.assertRaises(Invalid):
                    read(self.root)
                self.assertEqual(self.snapshot(), before)
                path.write_bytes(original)
        self.assertEqual(read(self.root, 1), self.first)

    def test_missing_extra_and_oversized_payloads(self):
        for key, data, gate in (("E7", None, "inventory"), ("E8", b"extra", "inventory"),
                                ("E7", b"x" * 65537, "budget")):
            with self.subTest(key=key, gate=gate):
                candidate = deepcopy(self.second)
                if data is None:
                    del candidate[2][key]
                else:
                    candidate[2][key] = data
                self.rejected(candidate, gate)
        path = self.root / "r000001" / "E1.txt"
        path.unlink()
        diagnostic = evaluate(self.root)["diagnostics"][0]
        self.assertEqual((diagnostic["record"], diagnostic["field"]), ("E1", "E1.txt"))

    def test_readback_rejects_staged_corruption(self):
        write = records._write

        def corrupt(fd, name, data):
            write(fd, name, b"altered" if name == "E7.txt" else data)

        with patch.object(records, "_write", corrupt):
            self.assertEqual(self.rejected(self.second, "integrity").record, "E7")
        self.assertEqual(read(self.root), self.first)

    def test_interruption_before_publish_allows_retry(self):
        with patch.object(records, "_write", side_effect=OSError("private-marker")):
            diagnostic = self.rejected(self.second, "storage")
        self.assertNotIn("private-marker", str(diagnostic))
        self.assertEqual(read(self.root), self.first)
        self.assertEqual(append(self.root, *self.second), read(self.root))

    def test_abrupt_exit_leaves_unpublished_stage(self):
        child = self.child("""
import os
from utilities import records
from evaluations.records.fixture import invoice
root = sys.argv[1]
write = records._write
def interrupt(fd, name, data):
    write(fd, name, data)
    os._exit(73)
records._write = interrupt
records.append(root, *invoice(records.read(root).parent_ref))
""")
        self.assertEqual(child.returncode, 73, child.stderr)
        checkpoint = read(self.root)
        self.assertEqual(checkpoint.parent_ref, self.first.parent_ref)
        self.assertEqual(evaluate(self.root)["status"], "unchecked-draft")
        self.assertEqual(evaluate(self.root)["diagnostics"][0]["gate"], "publication")
        self.assertFalse((self.root / "r000002").exists())
        self.assertTrue(append(self.root, *self.second).interrupted)
        self.assertEqual(evaluate(self.root)["status"], "unchecked-draft")

    def test_required_domain_checks_are_explicit_and_fail_closed(self):
        self.assertEqual(evaluate(self.root, required=["privacy"])["status"], "unchecked-draft")
        self.second[0]["target"] = "complete-assessment"
        revision = append(self.root, *self.second)
        before = self.snapshot()
        result = evaluate(self.root)
        self.assertEqual(result["status"], "unchecked-draft")
        self.assertEqual([d["gate"] for d in result["diagnostics"]], ["complete-assessment", "final-document"])

        def unavailable(record):
            record.assessment.clear()
            raise RuntimeError("private-marker")

        for check in (unavailable, lambda r: None, lambda r: "pass"):
            result = evaluate(self.root, checks={"final-document": check, "complete-assessment": lambda r: True})
            self.assertEqual(result["status"], "unchecked-draft")
            self.assertNotIn("private-marker", str(result))
        checks = {"complete-assessment": lambda r: True, "final-document": lambda r: False}
        self.assertEqual(evaluate(self.root, checks=checks)["status"], "blocked")
        checks["final-document"] = lambda r: True
        self.assertEqual(evaluate(self.root, checks=checks)["status"], "checks-passed")
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(read(self.root), revision)

    def test_cli_diagnostics_and_exit_codes(self):
        def run(code):
            child = self.child("from utilities.validate.__main__ import main\nraise SystemExit(main())")
            self.assertEqual(child.returncode, code, child.stderr)
            self.assertEqual(child.stderr, "")
            return json.loads(child.stdout)

        self.assertEqual(run(0)["status"], "checks-passed")
        self.second[0]["target"] = "final-document"
        append(self.root, *self.second)
        self.assertEqual(run(2)["status"], "unchecked-draft")
        (self.root / "r000002" / "E7.txt").write_bytes(b"private-marker")
        before = self.snapshot()
        result = run(1)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["diagnostics"][0], asdict(Invalid(
            "E7", "sha256", "integrity", "Restore the referenced snapshot bytes.").diagnostic))
        self.assertEqual(run(1), result)
        self.assertEqual(self.snapshot(), before)
