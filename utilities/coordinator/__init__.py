"""appsec-review v1. Plan one discovery handoff on an authorized synthetic draft."""

from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable

from jsonschema import Draft202012Validator, FormatChecker

from utilities.policy.local_review import LocalReview
from utilities.records import Revision, append, read_for_update
from utilities.validate import Invalid

_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "review-request.schema.json"
_REQUEST = Draft202012Validator(json.loads(_SCHEMA.read_text(encoding="utf-8")),
                               format_checker=FormatChecker(["date"]))
_TASK = "appsec-discover"


def _match(request, tip):
    assessment = tip.assessment
    aid = request["assessment"]
    for key in ("application", "assessment", "purpose", "profile"):
        if request[key] != assessment[key]:
            raise Invalid(aid, key, "identity", "Resolve the intended assessment and profile.")
    if request["base"] != tip.parent_ref:
        raise Invalid(aid, "base", "history", "Review the latest verified revision and its digest.")
    for key in ("scope", "exclusions"):
        if set(request[key]) != set(assessment[key]):
            raise Invalid(aid, key, "scope", "Reconcile the approved scope and exclusions.")
    if assessment["target"] != "draft":
        raise Invalid(aid, "target", "target", "Select a draft for discovery planning.")
    if request["date"] < assessment["date"]:
        raise Invalid(aid, "date", "history", "Use a checkpoint date at or after the base date.")


def selected_inputs(request, tip):
    """Resolve the ordered selection against only this verified inventory."""
    inventory = {item["source"]: item for item in tip.evidence}
    if len(inventory) != len(tip.evidence):
        return "ambiguous-source", []
    selected = []
    for source in request["sources"]:
        item = inventory.get(source)
        if not item or item["availability"] != "provided" or not item["retained"]:
            return "source-unavailable", []
        if item["validity"] != "current":
            return "source-stale", []
        selected.append(item)
    return None, selected


def input_refs(selected):
    return [{k: item[k] for k in ("id", "sourceRevision", "sha256")} for item in selected]


def _plan(request, tip, snapshots, policy):
    if request["decision"] == "decline":
        return "declined", "user-declined", []
    gap, selected = selected_inputs(request, tip)
    if gap:
        return "blocked", gap, []
    gap = policy.plan_reads({item["source"]: len(snapshots[item["id"]]) for item in selected})
    if gap in ("outside-grant", "secret-excluded", "classification-mismatch"):
        return "declined", gap, []
    if gap:
        return "blocked", gap, []
    return "pending", "awaiting-discovery", input_refs(selected)


@dataclass
class ReviewSession:
    """Trusted inputs and verified local state for one sequential invocation."""

    request: dict
    grant: dict
    policy: LocalReview
    tip: Revision
    snapshots: dict
    guard: Callable[[str], None]

    def can_checkpoint(self):
        self.guard("read-history")
        self.guard("checkpoint")
        return True


def open_review(root, request, grant, *, state, authorize):
    """Revalidate identity, permissions and history for planning or execution."""
    request = deepcopy(request)
    if not _REQUEST.is_valid(request):
        raise Invalid("request", "request", "schema", "Supply a version 1 discovery request.")
    aid = request["assessment"]
    grant = deepcopy(grant)
    try:
        policy = LocalReview(grant, state)
    except ValueError:
        raise Invalid(aid, "grant", "policy", "Supply a valid local grant.") from None
    if grant["assessment"] != aid or grant["grant"] != request["grant"]:
        raise Invalid(aid, "grant", "identity", "Bind the current grant to this assessment.")
    if not set(request["sources"]).issubset(grant["sources"]):
        raise Invalid(aid, "sources", "policy", "Select only sources in the trusted inventory.")

    def guard(operation):
        try:
            allowed = authorize(operation, deepcopy(request))
        except Exception:
            allowed = False
        if allowed is not True:
            raise Invalid(aid, operation, "permission", "Confirm authority for this workspace operation.")
        gap = policy.host_gap()
        if gap:
            raise Invalid(aid, operation, gap, "Reconfirm active authority and local-only processing.")

    guard("read-history")
    tip, snapshots = read_for_update(root)
    guard("read-history")
    _match(request, tip)
    return ReviewSession(request, grant, policy, tip, snapshots, guard)


def review_receipt(request, base, limits, blockers, status, reason, refs):
    """Build the same versioned receipt for publication and handoff verification."""
    action = {"pending": _TASK, "declined": "stop", "blocked": "resolve-gap"}[status]
    return {
        "skill": "appsec-review", "version": 1, "task": _TASK, "operation": "read",
        "application": request["application"], "decision": request["decision"],
        "assessment": request["assessment"], "base": base, "profile": request["profile"],
        "scope": request["scope"], "exclusions": request["exclusions"],
        "grant": request["grant"], "limits": limits, "sources": request["sources"],
        "status": status, "reason": reason, "nextAction": action, "inputs": refs,
        "covered": [], "blockers": blockers,
        "usage": {"sourceReads": 0, "sourceBytes": 0, "localCalls": 0},
    }


def coordinate(root, request, grant, *, state, authorize):
    """Check a trusted host request and checkpoint exactly one stage decision.

    The host binds root and explicitly authorizes whole-history access separately
    from the A13 source grant. No source provider or specialist is invoked.
    """
    session = open_review(root, request, grant, state=state, authorize=authorize)
    tip, request, grant = session.tip, session.request, session.grant
    aid = request["assessment"]
    assessment = deepcopy(tip.assessment)
    stages = assessment["stages"]
    stage = next((s for s in stages if s["id"] == _TASK), None)
    if _TASK in tip.declined:
        status, reason, refs = "declined", "previously-declined", []
    elif stage and stage["state"] not in ("pending", "blocked"):
        raise Invalid(aid, "stages", "stage", "Reconcile existing discovery work before planning.")
    else:
        status, reason, refs = _plan(request, tip, session.snapshots, session.policy)
    receipt = review_receipt(request, tip.parent_ref, grant["budget"], assessment["blockers"],
                             status, reason, refs)
    if _TASK in tip.declined:
        return {**receipt, "checkpoint": tip.parent_ref, "written": False}
    if stage is None:
        stage = {"id": _TASK}
        stages.append(stage)
    stage.update(state=status, reason=reason)
    assessment.update(parent=tip.parent_ref, revision=assessment["revision"] + 1,
                      date=request["date"], nextAction=receipt["nextAction"])
    if grant["grant"] not in assessment["permissions"]:
        assessment["permissions"].append(grant["grant"])
    extensions = assessment.setdefault("extensions", {})
    key = f'appsec-review-r{assessment["revision"]}'
    if key in extensions:
        raise Invalid(aid, "extensions", "conflict", "Reconcile the occupied receipt key.")
    extensions[key] = receipt

    session.can_checkpoint()
    saved = append(root, assessment, tip.evidence, session.snapshots, guard=session.can_checkpoint)
    if saved.interrupted:
        raise Invalid(aid, "revision", "publication", "Reopen the history and reconcile pending writes.")
    return {**receipt, "checkpoint": saved.parent_ref, "written": True}
