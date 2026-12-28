"""Read-only decision views for the two public exercises. No workspace or source access."""

import re

TOPICS = (
    "Scope and exclusions", "Actors and assets", "Ownership and sensitivity",
    "Participating services", "Identity and sessions", "Permissions",
    "Boundary inputs", "Data movement", "Retention", "Query and output handling",
    "Resource limits", "Data and key protection", "Network and browser policy",
    "Privileged changes", "Privacy obligations", "Inherited controls",
    "Invariant tests", "Deployment variation", "Audit and secret handling",
)


def _review(domain, stage, scope, facts, questions, exclusions, challenge, previous):
    if previous is not None and previous["domain"] != domain:
        raise ValueError("Use the same assessment scope")
    stop = stage in {"declined", "blocked"}
    if stop:
        facts, questions, challenge = {}, {}, "Stopped. No evidence conclusion."
    old = previous if previous and previous["stage"] not in {"declined", "blocked"} else {}
    prior = old.get("facts", {})
    # A repeat can be silent without converting a missing answer into a resolved one.
    opened = {k: v for k, v in questions.items() if old.get("open", {}).get(k) != v}
    answered = [k for k in old.get("open", {}) if k not in questions and k in facts
                and facts[k]["status"] in {"documented", "observed"}]
    changes = {k: [prior.get(k), facts.get(k)] for k in sorted(prior.keys() | facts.keys())
               if prior.get(k) != facts.get(k)} if old and not stop else {}
    gaps = "Review stopped" if stop else "No answer in the selected evidence"
    topics = {i: dict(topic=label, status="unknown", reason=gaps)
              for i, label in enumerate(TOPICS, 1)}
    if not stop:
        topics[1].update(status="documented", reason=scope)
        topics[18].update(reason="Deployment excluded from scope")
        for fact in facts.values():
            for i in fact["topics"]:
                topics[i].update(status=fact["status"], reason=fact["text"], evidence=fact["refs"])
    return dict(domain=domain, stage=stage, scope=scope, coverage=topics, facts=facts,
                open=questions, ask=opened, answered=answered, changes=changes,
                exclusions=exclusions, challenge=challenge, authorized=False,
                decision="stop" if stop else "pending", independence="same evidence, deterministic check")


def _fact(text, refs, *topics, status="documented"):
    return dict(text=text, refs=sorted(set(refs)), topics=list(topics), status=status)


def invoice_view(revision, previous=None):
    """Pass a verified, authorized public invoice Revision from records.read."""
    a = revision.assessment
    number = a["revision"]
    receipt = a["extensions"].get(f"appsec-discover-r{number}")
    if (revision.interrupted or a["application"] != "invoice" or a["scope"] != ["invoice-api"]
            or set(a["exclusions"]) != {"shared-policy", "deployment"} or not receipt
            or receipt["adapter"] != "invoice-v1" or receipt["base"] != a["parent"]
            or receipt["nextAction"] != a["nextAction"] or receipt["scope"] != a["scope"]
            or receipt["assessment"] != a["assessment"] or receipt["exclusions"] != a["exclusions"]):
        raise ValueError("Expected the current invoice discovery checkpoint")
    if previous is not None and previous.get("assessment") != a["assessment"]:
        raise ValueError("Different assessment")
    stage = receipt["status"]
    if not any(s["id"] == "appsec-discover" and s["state"] == stage for s in a["stages"]):
        raise ValueError("Stage mismatch")
    scope = "Invoice API only"

    def view(facts, questions, challenge):
        result = _review("invoice", stage, scope, facts, questions,
                         ["the shared policy rule", "deployment"], challenge, previous)
        return dict(result, revision=number, assessment=a["assessment"], checkpoint=revision.parent_ref,
                    next_action=a["nextAction"], reason=receipt["reason"])

    graph = receipt["map"]
    if stage in {"declined", "blocked"}:
        return view({}, {}, "")
    if stage not in {"completed", "partial"} or not graph or "appsec-discover" in revision.declined:
        raise ValueError("No current discovery map")
    selected = {e["id"] for e in receipt["inputs"]}
    current = {e["id"]: e for e in revision.evidence if e["validity"] == "current" and e["reviewed"]}
    for ref in receipt["inputs"]:
        if ref["id"] not in current or any(current[ref["id"]].get(k) != ref[k]
                                           for k in ("sha256", "sourceRevision")):
            raise ValueError("Stale receipt input")
    covered = set(graph["covered"])
    if not covered <= selected:
        raise ValueError("Unselected evidence")
    for flow in graph["flows"]:
        kind = {"design": "diagram", "pseudocode": "controller"}.get(flow["basis"])
        if (flow["evidence"] not in covered or not kind
                or current[flow["evidence"]]["sourceType"] != kind):
            raise ValueError("Inconsistent flow attribution")
    facts, questions = {}, {}
    required = [x["evidence"] for x in graph["ownership"] if x["basis"] == "required"]
    if any(eid not in covered or current[eid]["sourceType"] != "requirement" for eid in required):
        raise ValueError("Inconsistent requirement attribution")
    if required:
        facts["requirement"] = _fact("Only the customer who owns an invoice should be able to "
                                     "download it. This is a requirement. Enforcement is unknown.",
                                     required, 2)
    else:
        questions["requirement"] = "Which customer may download the invoice?"
    for basis, key, text in [
        ("design", "design", "The design assigns the read decision to the shared policy service. "
                             "The invoice API calls it."),
        ("pseudocode", "implementation", "The controller pseudocode asks the shared policy service "
                                         "for a read decision."),
    ]:
        refs = [f["evidence"] for f in graph["flows"] if f["from"] == "invoice-api"
                and f["to"] == "shared-policy" and f["basis"] == basis
                and f["action"] == "request-read-decision"]
        if refs:
            facts[key] = _fact(text, refs, 4 if key == "design" else 8,
                               status="documented" if key == "design" else "observed")
    if not graph["flows"]:
        questions["design"] = "Which components handle the request?"
    if graph["flows"] and "design" not in facts:
        questions["design"] = "Does the design describe a delegated decision?"
    if "implementation" not in facts:
        questions["implementation"] = "What does the controller code show about requesting a read decision?"
    if "design" in facts or "implementation" in facts:
        component = next(c for c in graph["components"] if c["id"] == "shared-policy")
        questions["reference"] = ("Which approved rule, if any, defines how the service checks "
                                  "invoice ownership?")
        declarations = component["ownerDeclarations"]
        owners = {d["owner"] for d in declarations}
        refs = [d["evidence"] for d in declarations]
        if len(owners) == 1 and re.fullmatch(r"O[0-9]{1,8}", component["owner"] or "") and component["owner"] in owners:
            facts["owner"] = _fact("Documented decision service owner " + component["owner"] + ".", refs)
        else:
            if owners:
                facts["owner"] = _fact("Conflicting owner declarations. Owner unknown.", refs,
                                       status="contradicted")
            questions["owner"] = "Which team maintains the shared policy service?"
    if any(not set(x["refs"]) <= covered for x in facts.values()):
        raise ValueError("Unsupported citation")
    if "implementation" in facts:
        challenge = ("We still cannot tell how the service checks ownership. An approved rule "
                     "could explain the check. Deployment needs separate evidence.")
    elif "design" in facts:
        challenge = ("Each question needs independent evidence. Controller code shows the call. "
                     "A policy document defines the check. A service directory identifies the team. "
                     "Any one of these may be available without the other two.")
    else:
        challenge = "No documented decision flow is established by this selection."
    result = view(facts, questions, challenge)
    result["map_gaps"] = list(graph["gaps"])
    result["challenge_detail"] = {
        "claim": "The invoice ownership rule is enforced.",
        "requirement": required,
        "support_for_delegation": sorted({r for k in ("design", "implementation")
                                          for r in facts.get(k, {}).get("refs", [])}),
        "unconfirmed_calls": [g["subject"] for g in graph["gaps"]
                              if g["reason"] == "design-call-unconfirmed"],
        "disposition": "unknown",
        "missing": ["decision rule", "execution evidence", "deployment evidence"],
    }
    result["coverage"][6]["reason"] = "The decision rule is outside scope"
    result["coverage"][17]["reason"] = "No execution evidence in the selection"
    return result


def library_view(events, previous=None):
    """Second fixture with a different invariant. Only public event labels are accepted."""
    catalog = {"L1": ("requirement", "Only confirmed reservations may allocate a library seat.", 2),
               "L2": ("request", "The desk recorded a reservation request.", 7),
               "L3": ("confirmation", "The desk confirmed the reservation.", 14)}
    events = set(events)
    if not events <= catalog.keys() or ("L3" in events and "L2" not in events):
        raise ValueError("Unexpected library selection")
    facts, questions = {}, {}
    for eid in sorted(events):
        key, text, topic = catalog[eid]
        facts[key] = _fact(text, [eid], topic)
    if "L1" not in events:
        questions["requirement"] = "When can a seat be allocated?"
    if "L2" not in events:
        questions["request"] = "Was a reservation requested?"
    elif "L3" not in events:
        questions["confirmation"] = "Did the desk confirm this reservation?"
    return _review("library", "completed" if "L3" in events else "partial", "Reservation desk only",
                   facts, questions, ["deployment", "seat allocation"],
                   "A request alone proves no confirmation. Confirmation alone proves no seat allocation.",
                   previous)


def render(result):
    """Render a working summary. Never issue a finding, instruction or final decision."""
    header = result["domain"].title() + " discovery"
    if "revision" in result:
        header += f' r{result["revision"]}'
    lines = [header + " (" + result["stage"] + "). Decision " + result["decision"] + "."]
    if result["decision"] == "stop":
        if result["stage"] == "declined":
            return (header + " (declined). Review stopped. Do not ask for clarification, "
                    "contact anyone or collect more evidence. No assessment conclusion.")
        return header + " (blocked). Review stopped. No assessment conclusion."
    lines.append(result["scope"] + ". The review excludes " + " and ".join(result["exclusions"]) + ".")
    for fact in result["facts"].values():
        lines.append(fact["text"] + " [" + ", ".join(fact["refs"]) + "]")
    if result["answered"]:
        if result["answered"] == ["implementation"]:
            lines.append("The controller excerpt answers only the question about the caller.")
        else:
            lines.append("The new evidence answers the question about " + ", ".join(result["answered"]) + ".")
    for key, (old, new) in result["changes"].items():
        if old and not new:
            lines.append("The current selection no longer supports the earlier " + key + " conclusion.")
        elif old and new:
            lines.append("The " + key + " conclusion changed.")
        elif key not in result["answered"]:
            lines.append("The evidence now covers " + key + ".")
    lines.extend(result["ask"].values())
    pending = sorted(result["open"].keys() - result["ask"].keys())
    if pending:
        labels = {"owner": "the service owner", "reference": "the approved rule reference"}
        subjects = " and ".join(labels.get(k, k) for k in pending)
        verb = "remain" if len(pending) > 1 else "remains"
        lines.append(subjects.capitalize() + " " + verb + " unknown.")
    if result.get("challenge_detail", {}).get("unconfirmed_calls"):
        lines.append("The pseudocode leaves a design dependency unconfirmed.")
    lines.append(result["challenge"])
    return "\n".join(lines)
