import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluations.workflow.reassess import review
from evaluations.workflow.run import run


class ReassessmentWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name).resolve() / "invoice"
        one = run("source", cls.base)
        cls.heading = "# Invoice evidence\nOwner: Billing team"
        work = one / "working.md"
        work.write_text(cls.heading + "\n" + work.read_text().split("\n", 2)[2])
        cls.two = run("recheck", cls.base)

    def exercise(self, case):
        root = self.base
        original = {f: f.read_bytes() for p in ("report-1", "report-2", "history")
                    for f in (root / p).rglob("*") if f.is_file()}
        dest = review(root, "report-2", case)
        self.assertEqual(review(root, "report-2", case, verify=True), dest)
        self.assertTrue(all(p.read_bytes() == data for p, data in original.items()))
        self.assertEqual((dest / "prior-v1.json").read_bytes(), original[self.two / "assessment.json"])
        self.assertTrue((dest / "review.md").read_text().startswith(self.heading))
        obj = json.loads((dest / "assessment.json").read_bytes())
        self.assertEqual(obj["version"], 2)
        self.assertEqual(obj["H1"], "unknown")
        self.assertEqual(obj["delta"]["H1"]["status"], "unchanged")
        self.assertFalse(obj["approved"] or obj["complete"])
        return dest, obj

    def test_regression(self):
        _, obj = self.exercise("regression")
        self.assertEqual((obj["G1"], obj["follow_up"]), ("reopened", ["G1"]))
        self.assertEqual(obj["exception"]["state"], "active")

    def test_expiry_inclusive(self):
        _, obj = self.exercise("expiry")
        self.assertEqual(obj["follow_up"], ["X1"])
        self.assertEqual(obj["G1"], "unchanged")
        self.assertEqual(obj["exception"]["state"], "expired")

    def test_both(self):
        _, obj = self.exercise("combined")
        self.assertEqual(obj["follow_up"], ["G1", "X1"])
        self.assertEqual(obj["G1"], "reopened")

    def test_unknown(self):
        _, obj = self.exercise("missing")
        self.assertEqual(obj["G1"], "unknown")
        self.assertEqual(obj["delta"]["G1"]["reasons"], {"inventory": "unavailable"})

    def test_disputed(self):
        _, obj = self.exercise("conflict")
        self.assertEqual(obj["G1"], "disputed")
        self.assertEqual(set(obj["sources"]), {"E8", "E9"})
        self.assertEqual(obj["delta"]["G1"]["status"], "incomplete")

    def test_stable_and_tampering(self):
        dest, obj = self.exercise("stable")
        self.assertEqual(obj["follow_up"], [])
        with self.assertRaises(FileExistsError):
            review(self.base, "report-2", "stable")
        (dest / "review.md").write_text("Approved")
        with self.assertRaises(ValueError):
            review(self.base, "report-2", "stable", verify=True)

    def test_stale_or_invalid(self):
        for report in ("report-1", "../report-2"):
            with self.assertRaises(ValueError):
                review(self.base, report, "stable")

    def test_disputed_edits(self):
        path = self.two / "working.md"
        raw = path.read_bytes()
        try:
            path.write_bytes(raw + b"Approved")
            with self.assertRaises(ValueError):
                review(self.base, "report-2", "combined")
        finally:
            path.write_bytes(raw)

    def test_incompatible_owner_edits(self):
        path = self.two / "working.md"
        raw = path.read_bytes()
        try:
            path.write_bytes(raw.replace(b"Billing team", b"Payments team"))
            with self.assertRaisesRegex(ValueError, "Conflicting report edits"):
                review(self.base, "report-2", "stable")
        finally:
            path.write_bytes(raw)

    def test_independent_process(self):
        import subprocess
        import sys
        from evaluations.workflow.run import run
        with TemporaryDirectory() as tmp:
            other = Path(tmp).resolve() / "exercise"
            run("source", other)
            run("recheck", other)
            cmd = [sys.executable, "-B", "-m", "evaluations.workflow.reassess",
                   str(other), "report-2", "regression"]
            path = Path(subprocess.check_output(cmd, text=True).strip())
            subprocess.run([*cmd, "--verify"], check=True, capture_output=True)
            self.assertTrue((path / "receipt.json").is_file())
            (path / "receipt.json").unlink()
            self.assertNotEqual(subprocess.run([*cmd, "--verify"], capture_output=True).returncode, 0)
