"""Deterministic review of the versioned public invoice exercise only."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

from utilities.questions import invoice_view


def inventory_observation(inputs):
    """Scope-only pass. Receives selected bytes, no proposed conclusions."""
    observations = {}
    for eid, data in inputs.items():
        text = data.decode("utf-8")
        if eid == "E5":
            observations["required"] = "both an owner download case and a denied non-owner case" in text
        if eid in ("E6", "E7"):
            lines = text.splitlines()
            if not lines or not lines[0].startswith("Complete acceptance inventory for invoice download,"):
                continue
            if not all(re.fullmatch(r"T-\d+: .+\. Expected result: (?:permitted|denied)\.", line)
                       for line in lines[1:]):
                continue
            observations["list"] = eid
            observations["owner"] = any(
                line.endswith(": Owner downloads their invoice. Expected result: permitted.")
                for line in lines[1:])
            observations["denial"] = any(
                line.endswith(": Non-owner requests download. Expected result: denied.")
                for line in lines[1:])
    return observations


def challenge(key, claim, selected):
    packet = dict(id=key, state=claim["state"],
                  evidence={eid: selected[eid].decode() for eid in claim["refs"]})
    raw = subprocess.check_output(
        [sys.executable, "-I", "-B", Path(__file__).with_name("challenge.py")],
        input=json.dumps(packet).encode(), timeout=10)
    result = json.loads(raw)
    if (result["id"] != key or result["agrees"] is not True
            or result["citations"] != sorted(claim["refs"])):
        raise ValueError("Unreconciled claim")
    return result


def assess(tip, selected, previous=None):
    """Caller verifies the fixture chain, current grant and selected bytes before use."""
    a = tip.assessment
    receipt = a["extensions"][f'appsec-discover-r{a["revision"]}']
    if receipt["status"] not in ("partial", "completed"):
        raise ValueError("Stopped review")
    if {ref["id"]: ref["sha256"] for ref in receipt["inputs"]} != {
            key: sha256(data).hexdigest() for key, data in selected.items()}:
        raise ValueError("Selection does not match the recorded inputs")
    observation = inventory_observation(selected)
    view = invoice_view(tip, previous["questions"] if previous else None)
    if view["decision"] == "stop" or "requirement" not in view["facts"]:
        raise ValueError("Missing approved invariant")
    graph = receipt["map"]
    rule = observation.get("required") and observation.get("owner")
    listing = observation.get("list")
    refs = [i for i in ("E5", listing) if i in selected]
    if not rule or not listing:
        status = "unknown"
        text = "Inventory coverage is unknown. Obtain a complete comparable list and its requirement."
    elif not observation["denial"]:
        status = "open"
        text = ("The complete acceptance inventory lists the owner case only. Add a denied "
                "non-owner case and recheck the list.")
    else:
        status = "listed"
        text = "Both required cases are listed. Verify execution separately."
    if previous and previous["claims"]["G1"]["state"] == "open":
        if status == "listed" and listing == "E7":
            status = "closed-inventory-only"
        elif status == "unknown":
            status = "unresolved"
            text += " The previous gap remains unresolved."
    view["coverage"][17] = dict(topic="Invariant tests", status=status,
                                reason=text + " Execution unknown.", evidence=refs)
    delegated = "implementation" in view["facts"]
    consent = ("The controller requires an allow decision before retrieval." if delegated else
               "The diagram describes a decision before retrieval. Implementation is unconfirmed.")
    claims = {
        "H1": dict(state="unknown", kind="permission question",
                   refs=sorted(set(view["challenge_detail"]["support_for_delegation"] + ["E1"])),
                   text="Ownership enforcement is unknown. Obtain the approved rule and verify its binding.",
                   challenge=consent + " Delegation alone cannot establish the ownership rule or an access failure."),
        "G1": dict(state=status, kind="inventory coverage", refs=refs, text=text,
                   challenge="The owner example covers a different condition. A listed test is not an execution result.")
    }
    for key, claim in claims.items():
        claim["review"] = challenge(key, claim, selected)
    model = dict(version=1, checkpoint=tip.parent_ref, scope=view["scope"],
                 exclusions=view["exclusions"], profile=a["profile"], application=a["application"],
                 assessment=a["assessment"], date=a["date"], inputs=receipt["inputs"],
                 selection=receipt["sources"], grant=receipt["grant"], resource_use=receipt["usage"],
                 independence={"required": 2, "achieved": 2,
                               "method": "Separate limited-context processes, deterministic, no blind reviewer"},
                 observations=observation, questions=view, claims=claims,
                 scenario=dict(id="INV-1", asset="invoice", actor="signed-in customer",
                               invariant="Only the owner may download the invoice (E1).",
                               prerequisite="A request concerns an invoice belonging to another customer.",
                               impact="A mistaken decision could disclose invoice contents.",
                               likelihood="Unknown without the decision rule and execution evidence.",
                               mitigation=consent, flows=graph["flows"]),
                 limitations=["No deployment or execution evidence", "Shared policy excluded",
                              "Independent review pending"], complete=False, approved=False)
    if previous:
        model["changes"] = {k: [previous["claims"][k]["state"], v["state"]]
                            for k, v in claims.items() if previous["claims"][k] != v}
    return model


def validate(model, tip, selected, previous=None):
    """Replay the approved inputs. This checks consistency, not real security."""
    if model != assess(tip, selected, previous):
        raise ValueError("Reconcile the report with current evidence")
    if len(model["questions"]["coverage"]) != 19 or not model["scenario"]["flows"]:
        raise ValueError("Incomplete review record")
    for claim in model["claims"].values():
        if not set(claim["refs"]) <= selected.keys() or not claim["challenge"]:
            raise ValueError("Unresolved evidence link")


def render(model, working=False):
    scenario = model["scenario"]
    lines = ["# Invoice review", "Owner: unassigned", "",
             "## Decision", "Hold for evidence. Limited technical review. No risk acceptance.",
             f"Invoice API only. Assessment A1, revision {model['checkpoint']['revision']}.",
             "Excluded or outstanding: " + ". ".join(model["limitations"]) + ".",
             "Review method: " + model["independence"]["method"] + ".", "",
             "## INV-1", scenario["invariant"], "Actor: " + scenario["actor"] + ".",
             scenario["prerequisite"], scenario["impact"], "Likelihood: " + scenario["likelihood"],
             scenario["mitigation"], "", "~~~mermaid", "flowchart LR"]
    for flow in scenario["flows"]:
        lines.append(f'  {flow["from"]} -->|{flow["boundary"]} {flow["basis"]} {flow["evidence"]}| {flow["to"]}')
    lines += ["~~~", "", "## Decisions and next steps"]
    for key, claim in model["claims"].items():
        lines.extend([f"### {key} / {claim['kind']} / {claim['state']}",
                      claim["text"] + (" [" + ", ".join(claim["refs"]) + "]" if claim["refs"] else ""),
                      claim["challenge"], claim["review"]["reason"]])
    if model.get("changes"):
        lines.append("## Changed decisions")
        for key, (old, new) in model["changes"].items():
            lines.append(f"- {key} changed from {old} to {new}.")
    lines.append("## Open questions")
    lines.extend("- " + q for q in model["questions"]["open"].values())
    lines.append("## Selected evidence")
    for ref in model["inputs"]:
        lines.append(f"- {ref['id']} revision {ref['sourceRevision']} / SHA-256 {ref['sha256']}")
    if working:
        lines.append("## Working coverage")
        for i, topic in model["questions"]["coverage"].items():
            lines.append(f"- {i}. {topic['topic']} ({topic['status']}) / {topic['reason']}")
    return "\n".join(lines) + "\n"


def reconcile(baseline, edited, generated):
    """Only presentation edits carry forward. Preserve factual edits for review."""
    old = baseline.split("\n", 2)
    user = edited.split("\n", 2)
    if (len(user) != 3 or user[2] != old[2]
            or not re.fullmatch(r"# [\w .-]{1,80}", user[0])
            or not re.fullmatch(r"Owner: [\w .-]{1,60}", user[1])):
        raise ValueError("Manual conflict. Keep original edits and review the generated candidate.")
    return "\n".join(user[:2] + [generated.split("\n", 2)[2]])
