"""Read-only views of synthetic checkpoints."""
from copy import deepcopy
from hashlib import sha256
import unittest

from evaluations.questions.demo import exercise
from evaluations.records.fixture import invoice
from utilities.questions import invoice_view, library_view, render


class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = exercise(2)
        cls.source = exercise()
        cls.stopped = exercise(withdraw=True)

    def test_stage_and_read_only(self):
        before = deepcopy(self.source)
        view = invoice_view(self.source)
        self.assertEqual(self.source, before)
        self.assertEqual(view["stage"], "completed")
        self.assertEqual(view["decision"], "pending")
        self.assertEqual(view["revision"], 3)
        self.assertEqual(view["checkpoint"], self.source.parent_ref)
        self.assertEqual(len(view["map_gaps"]), 6)
        self.assertFalse(view["authorized"])
        self.assertNotIn("verified", render(view))
        self.assertEqual(view["facts"]["design"]["refs"], ["E2"])
        self.assertEqual(view["facts"]["implementation"]["refs"], ["E3"])
        self.assertEqual(len(view["coverage"]), 19)
        self.assertEqual(view["coverage"][6]["status"], "unknown")
        self.assertIn("excluded", view["coverage"][18]["reason"])
        self.assertEqual(set(view["ask"]), {"owner", "reference"})

    def test_partial_and_explicit_stop(self):
        partial = invoice_view(exercise(1))
        self.assertEqual(partial["stage"], "partial")
        self.assertNotIn("design", partial["facts"])
        self.assertIn("design", partial["ask"])
        stopped = invoice_view(self.stopped, partial)
        self.assertEqual(stopped["decision"], "stop")
        self.assertFalse(stopped["open"] or stopped["ask"] or stopped["changes"] or stopped["answered"])
        self.assertNotIn("?", render(stopped))
        self.assertNotIn("E1", render(stopped))

    def test_incremental_and_repeat(self):
        design = invoice_view(self.design)
        self.assertEqual(len(design["map_gaps"]), 7)
        view = invoice_view(self.source, design)
        self.assertEqual(view["answered"], ["implementation"])
        self.assertEqual(set(view["changes"]), {"implementation"})
        self.assertEqual(set(view["open"]), {"owner", "reference"})
        self.assertFalse(view["ask"])
        repeated = invoice_view(exercise(), view)
        self.assertFalse(repeated["ask"] or repeated["changes"] or repeated["answered"])
        self.assertEqual(repeated["open"], view["open"])
        self.assertNotIn("?", render(repeated))
        lost = invoice_view(self.design, view)
        self.assertEqual(set(lost["ask"]), {"implementation"})
        self.assertFalse(lost["answered"])

    def test_owners(self):
        def with_declarations(ids):
            items = invoice()
            body = items[2]["E2"] + b"".join(
                f" Shared decision service is owned by {v}.".encode() for v in ids)
            items[2]["E2"] = body
            for e in items[1] + items[0]["references"]:
                if e["id"] == "E2":
                    e["sha256"] = sha256(body).hexdigest()
            return exercise(2, candidate=items)
        known = invoice_view(with_declarations(["O1"]))
        self.assertNotIn("owner", known["open"])
        self.assertIn("reference", known["open"])
        self.assertNotIn("reference", known["facts"])
        self.assertEqual(known["challenge_detail"]["disposition"], "unknown")
        conflict = invoice_view(with_declarations(["O1", "O2"]), known)
        self.assertEqual(conflict["facts"]["owner"]["status"], "contradicted")
        self.assertIn("owner", conflict["ask"])
        self.assertNotIn("O1", render(conflict))
        self.assertNotIn("O2", render(conflict))

    def test_challenge_and_contrary_evidence(self):
        detail = invoice_view(self.source)["challenge_detail"]
        self.assertEqual(detail["disposition"], "unknown")
        self.assertEqual(detail["support_for_delegation"], ["E2", "E3"])
        self.assertEqual(detail["requirement"], ["E1"])
        self.assertFalse(detail["unconfirmed_calls"])
        bad = deepcopy(self.source)
        graph = bad.assessment["extensions"]["appsec-discover-r3"]["map"]
        graph["flows"][0]["evidence"] = "E1"
        with self.assertRaises(ValueError):
            invoice_view(bad)

    def test_stale_inputs(self):
        bad = deepcopy(self.source)
        bad.assessment["extensions"]["appsec-discover-r3"]["inputs"][0]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            invoice_view(bad)
        bad = deepcopy(self.source)
        bad.assessment["extensions"]["appsec-discover-r3"]["map"]["flows"][1]["evidence"] = "E9"
        with self.assertRaises(ValueError):
            invoice_view(bad)

    def test_separate_responsibility_rule_and_caller(self):
        draft = invoice_view(self.design)
        self.assertEqual(set(draft["ask"]), {"implementation", "owner", "reference"})
        self.assertIn("independent evidence", render(draft))
        self.assertIn("Enforcement is unknown", render(draft))
        self.assertIn("Which team", draft["ask"]["owner"])
        self.assertIn("approved rule", draft["ask"]["reference"])
        updated = invoice_view(self.source, draft)
        text = render(updated)
        self.assertIn("decision to the shared policy service", text)
        self.assertIn("controller pseudocode asks the shared policy service", text)
        self.assertIn("Deployment needs separate evidence", text)
        self.assertEqual(updated["challenge_detail"]["disposition"], "unknown")
        self.assertEqual(updated["coverage"][6]["status"], "unknown")

    def test_refusal_is_terminal_even_after_open_questions(self):
        stopped = invoice_view(self.stopped, invoice_view(self.design))
        self.assertEqual(stopped["next_action"], "stop")
        self.assertFalse(stopped["authorized"] or stopped["facts"] or stopped["open"])
        text = render(stopped)
        self.assertIn("Do not ask for clarification", text)
        self.assertIn("No assessment conclusion", text)
        self.assertNotIn("?", text)
        self.assertNotIn("declined", render(dict(stopped, stage="blocked")))

    def test_readme_tracks_generated_update(self):
        from pathlib import Path
        readme = (Path(__file__).resolve().parents[2] / "README.md").read_text(encoding="utf8")
        snippet = readme.split("<!-- demo start -->")[1].split("<!-- demo end -->")[0]
        self.assertEqual(snippet.strip().splitlines()[1:-1],
                         render(invoice_view(self.source, invoice_view(self.design))).splitlines())

    def test_second_domain(self):
        pending = library_view(["L1", "L2"])
        self.assertEqual(len(pending["coverage"]), 19)
        self.assertEqual(list(pending["ask"]), ["confirmation"])
        done = library_view(["L1", "L2", "L3"], pending)
        self.assertEqual(done["answered"], ["confirmation"])
        self.assertEqual(done["decision"], "pending")
        self.assertNotIn("invoice", render(done).lower())
        with self.assertRaises(ValueError):
            library_view(["L1", "L3"])
        with self.assertRaises(ValueError):
            invoice_view(self.source, pending)
