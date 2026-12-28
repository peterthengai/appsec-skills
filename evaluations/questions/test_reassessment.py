import unittest
import json
import sys
import subprocess
from dataclasses import asdict
from evaluations.questions.demo import exercise
from evaluations.questions.reassessment_demo import digest, example
from utilities.questions import invoice_view
from utilities.reassessment import Decision, compare, invoice_decision


class ReassessmentTests(unittest.TestCase):
    def setUp(self):
        self.d = Decision("read", "Owner only", "Policy", ("test",), ("rule",))
        self.base = {"test": digest("a"), "rule": digest("b")}

    def check(self, now, complete=True):
        return compare([self.d], baseline=self.base, current=now, complete=complete)["read"]

    def test_two_scopes(self):
        scoped, full = example()
        self.assertEqual(scoped["invoice-read"]["reasons"], {
            "shared-rule": "unknown", "deployment": "unknown", "owner-test": "unknown"})
        self.assertEqual(full["invoice-read"]["reasons"], {"shared-rule": "changed"})
        self.assertEqual(full["admin"]["status"], "unchanged")
        self.assertEqual(full["data-boundary"]["status"], "unchanged")

    def test_stopped_review(self):
        with self.assertRaises(ValueError):
            invoice_decision(invoice_view(exercise(withdraw=True)))

    def test_change_does_not_self_approve(self):
        now = dict(self.base, rule=digest("c"))
        for _ in range(2):
            self.assertEqual(self.check(now)["status"], "reopen")
        self.assertEqual(self.base["rule"], digest("b"))

    def test_loss_and_partial_inventory(self):
        self.assertEqual(self.check({"rule": digest("b")})["reasons"], {"test": "unavailable"})
        self.assertEqual(self.check(self.base, False)["status"], "incomplete")
        self.assertEqual(self.check(dict(self.base, other=digest("c")))["status"], "unchanged")

    def test_new_evidence(self):
        previous = self.base.copy()
        del previous["test"]
        row = compare([self.d], baseline=previous, current=self.base, complete=True)["read"]
        self.assertEqual(row["reasons"], {"test": "new"})

    def test_ambiguous_inputs(self):
        with self.assertRaises(ValueError):
            self.check({"test": "unverified"})
        with self.assertRaises(ValueError):
            compare([self.d, self.d], baseline=self.base, current=self.base, complete=True)
        with self.assertRaises(ValueError):
            self.check(self.base, "false")

    def test_cli_readback(self):
        for current, code in [(self.base, 0), ({}, 1), ({"rule": "bad"}, 2)]:
            data = dict(decisions=[asdict(self.d)], baseline=self.base, current=current, complete=True)
            p = subprocess.run([sys.executable, "-B", "-m", "utilities.decision_review"],
                               input=json.dumps(data), text=True, capture_output=True)
            self.assertEqual(p.returncode, code, p.stderr)
            if code < 2:
                self.assertEqual(json.loads(p.stdout)["read"], self.check(current))
            else:
                self.assertFalse(p.stdout)
