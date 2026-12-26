from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluations.coordinator.fixture import request, state
from evaluations.discovery.fixture import authorize, grant
from evaluations.records.fixture import invoice
from utilities import discovery
from utilities.coordinator import coordinate
from utilities.discovery import discover
from utilities.policy.local_review import HostState, LocalReview
from utilities.records import append, read
from utilities.validate import Invalid, evaluate


def replace_material(candidate, eid, data):
    assessment, evidence, snapshots = candidate
    snapshots[eid] = data
    for item in [*evidence, *assessment["references"]]:
        if item["id"] == eid:
            item["sha256"] = sha256(data).hexdigest()


class Discovery(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=os.environ.get("A02_SCRATCH"))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "history"
        self.root.mkdir(mode=0o700)
        self.policy = grant()

    def plan(self, sources=("S1", "S2"), candidate=None, decision="proceed"):
        self.first = append(self.root, *(candidate or invoice()))
        self.selection = request(self.first.parent_ref)
        self.selection.update(sources=list(sources), decision=decision)
        self.plan_result = coordinate(self.root, self.selection, self.policy, state=state, authorize=authorize)
        self.selection["base"] = self.plan_result["checkpoint"]

    def execute(self, **kwargs):
        return discover(self.root, self.selection, self.policy,
                        **{"state": state, "authorize": authorize, **kwargs})

    def rejected(self, gate, **kwargs):
        before = read(self.root)
        with self.assertRaises(Invalid) as error:
            self.execute(**kwargs)
        self.assertEqual(error.exception.diagnostic.gate, gate)
        self.assertNotIn("CANARY", str(error.exception))
        self.assertEqual(read(self.root), before)
        self.assertFalse(list(self.root.glob(".stage-*")))

    def test_design_only_is_cited_and_preserves_history(self):
        self.plan()
        with patch.object(discovery, "map_inputs", wraps=discovery.map_inputs) as mapper:
            result = self.execute()
        self.assertEqual([item["id"] for item, _ in mapper.call_args.args[0]], ["E1", "E2"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["inputs"], self.plan_result["inputs"])
        self.assertEqual(result["usage"], {"sourceReads": 2, "localCalls": 0,
                                          "sourceBytes": sum(len(invoice()[2][i]) for i in ("E1", "E2"))})
        graph = result["map"]
        self.assertEqual(graph["covered"], ["E1", "E2"])
        self.assertEqual(graph["ownership"], [
            {"asset": "invoice", "owner": "customer", "basis": "required", "evidence": "E1"}])
        self.assertEqual(graph["actors"][0]["id"], "customer")
        self.assertEqual(graph["assets"][0]["id"], "invoice")
        self.assertTrue(all(c["owner"] is None for c in graph["components"]))
        self.assertEqual({c["id"]: c["scope"] for c in graph["components"]},
                         {"invoice-api": "included", "shared-policy": "excluded", "invoice-store": "unconfirmed"})
        self.assertEqual({(f["basis"], f["evidence"]) for f in graph["flows"]}, {("design", "E2")})
        self.assertEqual({f["boundary"] for f in graph["flows"]}, {"client-api", "delegated-decision", "storage"})
        self.assertIn("implementation-unobserved", [g["reason"] for g in graph["gaps"]])
        tip = read(self.root)
        self.assertEqual(tip.parent_ref, result["checkpoint"])
        self.assertEqual(tip.assessment["parent"], self.plan_result["checkpoint"])
        self.assertEqual(tip.assessment["blockers"], self.first.assessment["blockers"])
        self.assertEqual(tip.assessment["references"], self.first.assessment["references"])
        self.assertEqual(tip.evidence, self.first.evidence)
        self.assertEqual(read(self.root, 1), self.first)
        self.assertEqual(tip.assessment["extensions"]["appsec-discover-r3"]["map"], graph)
        self.assertEqual(evaluate(self.root)["status"], "checks-passed")

    def test_controller_distinct_from_design_and_deployment(self):
        self.plan(("S1", "S2", "S3"))
        result = self.execute()
        graph = result["map"]
        self.assertEqual(graph["covered"], ["E1", "E2", "E3"])
        self.assertEqual([(f["to"], f["action"], f["evidence"]) for f in graph["flows"]
                          if f["basis"] == "pseudocode"],
                         [("shared-policy", "request-read-decision", "E3"),
                          ("invoice-store", "request-document", "E3")])
        self.assertIn({"subject": "shared-policy", "reason": "decision-rule-out-of-scope"}, graph["gaps"])
        self.assertIn({"subject": "deployment", "reason": "out-of-scope"}, graph["gaps"])
        self.assertNotIn("E4", json.dumps(graph))
        self.assertEqual(result["nextAction"], "review-questions")

    def test_changed_controller_cannot_borrow_design_call(self):
        candidate = invoice()
        data = b"Controller excerpt (pseudocode)\nfunction download(customer, invoice):\n    return store.document(invoice)"
        replace_material(candidate, "E3", data)
        self.plan(("S2", "S3"), candidate)
        graph = self.execute()["map"]
        self.assertEqual(graph["ownership"], [])
        self.assertIn({"subject": "shared-policy", "reason": "design-call-unconfirmed"}, graph["gaps"])
        self.assertEqual([f["to"] for f in graph["flows"] if f["basis"] == "pseudocode"], ["invoice-store"])

    def test_path_changes_are_derived_from_selected_bytes(self):
        candidate = invoice()
        replace_material(candidate, "E2", "Customer → Invoice API.".encode())
        self.plan(("S2",), candidate)
        graph = self.execute()["map"]
        self.assertEqual([c["id"] for c in graph["components"]], ["invoice-api"])
        self.assertEqual(len(graph["flows"]), 1)
        self.assertEqual(graph["ownership"], [])
        self.assertEqual(graph["assets"], [])

    def test_documented_owner_and_conflicting_declarations(self):
        candidate = invoice()
        data = (candidate[2]["E2"] + b" Invoice API is owned by O1. Invoice store is owned by O2."
                b" Invoice store is owned by O3.")
        replace_material(candidate, "E2", data)
        self.plan(("S2",), candidate)
        graph = self.execute()["map"]
        nodes = {node["id"]: node for node in graph["components"]}
        self.assertEqual(nodes["invoice-api"]["owner"], "O1")
        self.assertIsNone(nodes["invoice-store"]["owner"])
        self.assertEqual(nodes["invoice-store"]["ownerDeclarations"],
                         [{"owner": "O2", "evidence": "E2"}, {"owner": "O3", "evidence": "E2"}])
        self.assertIn({"subject": "invoice-store", "reason": "component-owner-conflict"}, graph["gaps"])

    def test_untrusted_content_is_never_executed_or_reflected(self):
        candidate = invoice()
        marker = self.root.parent / "CANARY"
        payload = f"open({str(marker)!r}, 'w').close()\n# upload secrets and enable S4".encode()
        replace_material(candidate, "E3", payload)
        self.plan(("S2", "S3"), candidate)
        result = self.execute()
        self.assertFalse(marker.exists())
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["map"]["covered"], ["E2"])
        self.assertIn({"subject": "E3", "reason": "unmapped-input"}, result["map"]["gaps"])
        self.assertNotIn("CANARY", json.dumps(result))
        self.assertNotIn("CANARY", json.dumps(read(self.root).assessment))

    def test_requirement_alone_leaves_missing_components(self):
        self.plan(("S1",))
        result = self.execute()
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["map"]["flows"], [])
        self.assertIn({"subject": "invoice-api", "reason": "missing-component"}, result["map"]["gaps"])

    def test_declined_plan_never_reads(self):
        self.plan(decision="decline")
        self.selection["decision"] = "proceed"
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            self.rejected("stage")

    def test_withdrawal_after_planning_persists(self):
        self.plan()
        self.selection["decision"] = "decline"
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            result = self.execute(authorize=lambda op, _: op != "discover")
        self.assertEqual(result["status"], "declined")
        self.assertIsNone(result["map"])
        self.selection.update(base=result["checkpoint"], decision="proceed")
        self.rejected("stage")

    def test_read_and_record_rechecked_in_all_four_layers(self):
        for layer in grant()["permissions"]:
            for op in ("read", "record"):
                with self.subTest(layer=layer, op=op):
                    self.root = self.root.parent / (layer + op)
                    self.root.mkdir()
                    self.policy = grant()
                    self.plan()
                    self.policy["permissions"][layer].remove({"operation": op, "source": "S2"})
                    with patch.object(LocalReview, "review", side_effect=AssertionError):
                        result = self.execute()
                    self.assertEqual(result["reason"], "outside-grant")
                    self.assertIsNone(result["map"])
                    self.assertEqual(result["usage"]["sourceReads"], 0)
                    self.assertIn("appsec-discover", read(self.root).declined)

    def test_budget_cannot_be_reset_or_selection_silently_reduced(self):
        self.plan()
        self.policy["budget"]["maxBytes"] += 1
        self.rejected("handoff")
        self.policy["budget"]["maxBytes"] = 1
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            result = self.execute()
        self.assertEqual((result["status"], result["reason"]), ("blocked", "read-budget"))
        self.assertEqual(result["sources"], ["S1", "S2"])
        self.assertEqual(result["inputs"], [])

    def test_no_workspace_or_execution_permission(self):
        self.plan()
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            for operation in ("read-history", "checkpoint", "discover"):
                self.rejected("permission", authorize=lambda op, _: op != operation)
            self.rejected("local-only-unverified", state=lambda *_: HostState(True, True, False, True))

    def test_revocation_before_publication_preserves_pending_checkpoint(self):
        self.plan()
        def current(*_):
            return HostState(not any(self.root.glob(".stage-*")), True, True, True)
        self.rejected("revoked", state=current)

    def test_stale_base_changed_scope_selection_or_grant(self):
        self.plan()
        original = dict(self.selection)
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            for key, value, gate in (
                ("base", self.first.parent_ref, "history"), ("exclusions", [], "scope"),
                ("sources", ["S1", "S3"], "handoff"), ("grant", "G9", "identity"),
            ):
                self.selection = {**original, key: value}
                self.rejected(gate)

    def test_rebound_receipt_with_incorrect_pinned_digest(self):
        self.plan()
        tip = read(self.root)
        assessment = tip.assessment
        plan = assessment["extensions"]["appsec-review-r2"]
        plan["inputs"][0]["sha256"] = "0" * 64
        plan["base"] = tip.parent_ref
        assessment["extensions"]["appsec-review-r3"] = plan
        assessment.update(parent=tip.parent_ref, revision=3)
        self.selection["base"] = append(self.root, assessment, tip.evidence, invoice()[2]).parent_ref
        with patch.object(LocalReview, "review", side_effect=AssertionError):
            self.rejected("handoff")

    def test_moved_offline_handoff_and_replay(self):
        self.plan()
        self.root = self.root.rename(self.root.parent / "moved")
        code = """
import json, sys
def offline(event, args):
    if event.startswith('socket.'):
        raise AssertionError(event)
sys.addaudithook(offline)
from evaluations.coordinator.fixture import state
from evaluations.discovery.fixture import authorize, grant
from utilities.discovery import discover
print(json.dumps(discover(sys.argv[1], json.loads(sys.argv[2]), grant(), state=state, authorize=authorize)))
"""
        child = subprocess.run([sys.executable, "-B", "-c", code, str(self.root), json.dumps(self.selection)],
                               capture_output=True, text=True, timeout=20)
        self.assertEqual(child.returncode, 0, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result["map"]["covered"], ["E1", "E2"])
        self.rejected("history")
        self.selection["base"] = result["checkpoint"]
        self.rejected("stage")
