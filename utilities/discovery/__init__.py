"""Execute one verified A01 handoff on retained public synthetic material."""

from copy import deepcopy

from utilities.coordinator import input_refs, open_review, review_receipt, selected_inputs
from utilities.records import append
from utilities.validate import Invalid

from .invoice import map_inputs

_TASK = "appsec-discover"


def _handoff(session):
    tip, request = session.tip, session.request
    assessment = tip.assessment
    aid = assessment["assessment"]
    if (request["application"] != "invoice" or request["purpose"] != "invoice-download"
            or request["scope"] != ["invoice-api"]
            or set(request["exclusions"]) != {"shared-policy", "deployment"}):
        raise Invalid(aid, "scope", "adapter", "Use the public invoice exercise and its original exclusions.")
    stage = next((s for s in assessment["stages"] if s["id"] == _TASK), None)
    if (_TASK in tip.declined or assessment["nextAction"] != _TASK
            or stage != {"id": _TASK, "state": "pending", "reason": "awaiting-discovery"}):
        raise Invalid(aid, "stages", "stage", "Require pending discovery with no prior decline.")
    gap, selected = selected_inputs(request, tip)
    if gap:
        raise Invalid(aid, "sources", gap, "Reconcile the selected inventory and replan.")
    receipt = assessment.get("extensions", {}).get(f'appsec-review-r{assessment["revision"]}')
    limits = receipt.get("limits") if isinstance(receipt, dict) else None
    expected = review_receipt({**request, "decision": "proceed"}, assessment["parent"], limits,
                              assessment["blockers"], "pending", "awaiting-discovery", input_refs(selected))
    budget = session.grant["budget"]
    if (not assessment["parent"] or receipt != expected or not isinstance(limits, dict)
            or limits.keys() != budget.keys()
            or any(type(limits[k]) is not int or budget[k] > limits[k] for k in budget)):
        raise Invalid(aid, "inputs", "handoff", "Confirm the latest A01 selection, parent and pinned evidence.")
    return selected


def _read_selection(session, selected):
    """Authorize the whole batch, then recheck each read and its recording boundary."""
    sizes = {item["source"]: len(session.snapshots[item["id"]]) for item in selected}
    gap = session.policy.plan_discovery(sizes)
    if gap:
        return gap, []
    inputs = []
    for item in selected:
        session.guard("discover")
        source = item["source"]
        data = session.snapshots[item["id"]]
        read = session.policy.review(source, lambda _, limit: data if len(data) <= limit else b"")
        if read["gap"]:
            raise Invalid(item["id"], "read", read["gap"], "Recheck authority and remaining budget.")
        inputs.append((item, data))
    return None, inputs


def discover(root, request, grant, *, state, authorize):
    """Checkpoint a cited discovery map. The request must pin the planning revision."""
    session = open_review(root, request, grant, state=state, authorize=authorize)
    tip, request = session.tip, session.request
    selected = _handoff(session)
    assessment = deepcopy(tip.assessment)
    number = assessment["revision"] + 1
    key = f"appsec-discover-r{number}"
    if key in assessment["extensions"]:
        raise Invalid(request["assessment"], "extensions", "conflict", "Preserve the existing receipt.")
    session.can_checkpoint()
    if request["decision"] == "decline":
        gap, inputs = "user-declined", []
    else:
        session.guard("discover")
        gap, inputs = _read_selection(session, selected)

    if gap:
        status = "declined" if gap in (
            "user-declined", "outside-grant", "secret-excluded", "classification-mismatch"
        ) else "blocked"
        action = "stop" if status == "declined" else "resolve-gap"
        discovery = None
    else:
        session.guard("discover")
        discovery = map_inputs(inputs)
        if len(discovery["covered"]) != len(selected) or not discovery["flows"]:
            status, gap, action = "partial", "incomplete-map", "resolve-gap"
        else:
            status, action = "completed", "review-questions"

    receipt = {
        "skill": _TASK, "version": 1, "adapter": "invoice-v1", "base": tip.parent_ref,
        "application": request["application"], "assessment": request["assessment"],
        "scope": request["scope"], "exclusions": request["exclusions"],
        "grant": request["grant"], "sources": request["sources"], "limits": session.grant["budget"],
        "status": status, "reason": gap, "nextAction": action, "blockers": assessment["blockers"],
        "inputs": input_refs(selected) if inputs else [], "map": discovery,
        "usage": {"sourceReads": len(inputs), "sourceBytes": sum(len(b) for _, b in inputs), "localCalls": 0},
    }
    stage = next(s for s in assessment["stages"] if s["id"] == _TASK)
    stage["state"] = status
    if gap:
        stage["reason"] = gap
    else:
        stage.pop("reason")
    assessment.update(revision=number, parent=tip.parent_ref, date=request["date"], nextAction=action)
    assessment["extensions"][key] = receipt

    def guard():
        if inputs:
            session.guard("discover")
            denied = session.policy.record_gap(request["sources"])
            if denied:
                raise Invalid(request["assessment"], "record", denied, "Reconfirm recording permission.")
        return session.can_checkpoint()

    guard()
    saved = append(root, assessment, tip.evidence, session.snapshots, guard=guard)
    if saved.interrupted:
        raise Invalid(request["assessment"], "revision", "publication", "Reconcile pending writes before resume.")
    return {**receipt, "checkpoint": saved.parent_ref}
