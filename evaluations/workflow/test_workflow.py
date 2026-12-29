import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluations.workflow.run import advance, checked, run
from utilities.assessment import assess, inventory_observation, validate
from utilities.records import read, read_for_update
from utilities.validate.structure import Invalid


class Workflow(unittest.TestCase):
    def setUp(self):
        space = TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.base = Path(space.name).resolve() / "exercise"

    def exercise(self, mode):
        path = run(mode, self.base)
        return json.loads((path / "assessment.json").read_bytes()), (path / "final.md").read_text()

    def test_design_only(self):
        model, report = self.exercise("design")
        self.assertEqual(model["claims"]["G1"]["state"], "unknown")
        self.assertIn("implementation", model["questions"]["open"])
        self.assertNotIn("E3", report)
        self.assertNotIn("E6", report)
        self.assertIn("~~~mermaid", report)

    def test_missing_inventory(self):
        model, report = self.exercise("missing")
        self.assertIn("Inventory coverage is unknown", report)
        self.assertEqual(model["claims"]["G1"]["refs"], ["E5"])
        self.assertFalse(inventory_observation({"E6": b"Partial inventory"}))

    def test_source(self):
        m, report = self.exercise("source")
        self.assertEqual(m["claims"]["G1"]["state"], "open")
        self.assertEqual(m["claims"]["G1"]["refs"], ["E5", "E6"])
        self.assertEqual(m["claims"]["H1"]["state"], "unknown")
        self.assertIn("reference", m["questions"]["open"])
        self.assertEqual(len(m["questions"]["coverage"]), 19)
        self.assertIn("Independent review pending", report)
        self.assertIn("delegated-decision", report)
        self.assertFalse(m["complete"] or m["approved"])

    def test_fresh_session_and_manual_profile(self):
        def cli(*args):
            subprocess.run([sys.executable, "-B", "-m", "evaluations.workflow.run",
                            args[0], str(self.base), *args[1:]], check=True, capture_output=True)
        cli("source")
        file = self.base / "report-1" / "working.md"
        original = file.read_text().replace("# Invoice review", "# Invoice access review").replace(
            "Owner: unassigned", "Owner: Billing team")
        file.write_text(original)
        cli("recheck", "--edits", "report-1")
        cli("resume", "--edits", "report-2")
        self.assertEqual(file.read_text(), original)
        final = (self.base / "report-3" / "final.md").read_text()
        self.assertIn("# Invoice access review", final)
        self.assertIn("Owner: Billing team", final)
        self.assertIn("closed-inventory-only", final)
        self.assertIn("Ownership enforcement is unknown", final)
        self.assertIn("E5, E7", final)
        self.assertNotIn("E5, E6", final)
        self.assertEqual(read(self.base / "history").assessment["revision"], 6)

    def test_conflict(self):
        file = run("source", self.base) / "working.md"
        file.write_text(file.read_text().replace("Ownership enforcement is unknown", "Verified in production"))
        with self.assertRaises(ValueError):
            run("resume", self.base, edits="report-1")
        self.assertTrue((self.base / "report-2" / "CONFLICT.md").exists())
        self.assertFalse((self.base / "report-2" / "final.md").exists())
        self.assertIn("Verified in production", file.read_text())
        with self.assertRaises(ValueError):
            run("recheck", self.base, edits="report-1")
        self.assertEqual(read(self.base / "history").assessment["revision"], 3)

    def test_revocation(self):
        self.base.mkdir()
        with self.assertRaises(ValueError):
            advance(self.base, "source", withdraw=True)
        self.assertTrue(read(self.base).declined)
        with self.assertRaises(ValueError):
            checked(self.base)

    def test_changed_evidence(self):
        self.exercise("source")
        path = self.base / "history" / "r000003" / "assessment.json"
        path.write_bytes(path.read_bytes().replace(b"invoice-api", b"another-api"))
        with self.assertRaises(Invalid):
            run("resume", self.base)
        self.assertFalse((self.base / "report-2").exists())

    def test_citation_and_claim_replay(self):
        self.exercise("source")
        tip, data = read_for_update(self.base / "history")
        selected = {k: data[k] for k in ["E1", "E2", "E3", "E5", "E6"]}
        model = assess(tip, selected)
        model["claims"]["H1"]["state"] = "verified"
        with self.assertRaises(ValueError):
            validate(model, tip, selected)
        with self.assertRaises(ValueError):
            assess(tip, dict(selected, E6=b"edited"))

    def test_wrong_base_recheck(self):
        self.exercise("missing")
        with self.assertRaises(ValueError):
            run("recheck", self.base)
        with self.assertRaises(ValueError):
            run("resume", self.base, edits="../other")
        self.assertEqual(read(self.base / "history").assessment["revision"], 3)

    def test_final_edit_replay(self):
        final = run("source", self.base) / "final.md"
        final.write_text(final.read_text().replace("unassigned", "Payments"))
        copy = run("resume", self.base) / "working.md"
        self.assertIn("Owner: Payments", copy.read_text())
        copy.with_name("final.md").write_text("Verified in production")
        with self.assertRaises(ValueError):
            run("recheck", self.base)

    def test_limited_challenge(self):
        from utilities.assessment import challenge
        self.exercise("source")
        tip, data = read_for_update(self.base / "history")
        claim = dict(state="closed-inventory-only", refs=["E5", "E6"])
        with self.assertRaises(ValueError):
            challenge("G1", claim, data)
        verified = challenge("H1", dict(state="unknown", refs=["E1", "E2"]), data)
        self.assertEqual(verified["citations"], ["E1", "E2"])
