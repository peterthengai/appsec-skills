"""Read-only comparison of reviewed design decisions and current evidence digests."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Decision:
    key: str
    requirement: str
    enforcement: str
    evidence: tuple[str, ...]
    triggers: tuple[str, ...]


def compare(decisions, *, baseline, current, complete):
    """Re-evaluate against the last human-reviewed baseline, never the last diff.

    Inputs are scoped by the caller. The inventory includes evidence digests and
    change triggers such as the digest of the set of external integrations.
    This function never reads files, accepts a decision or promotes a baseline.
    """
    if type(complete) is not bool:
        raise ValueError("Declare coverage explicitly")
    for inventory in (baseline, current):
        if type(inventory) is not dict or any(
            type(k) is not str or not k.strip() or type(v) is not str
            or not re.fullmatch("[a-f0-9]{64}", v) for k, v in inventory.items()
        ):
            raise ValueError("Expected scoped SHA-256 references")
    output = {}
    for decision in decisions:
        if not isinstance(decision, Decision):
            raise ValueError("Expected a decision")
        if any(type(x) is not str or not x.strip()
               for x in (decision.key, decision.requirement, decision.enforcement)):
            raise ValueError("Incomplete decision")
        if decision.key in output or any(type(v) is not tuple or not v for v in
                                         (decision.evidence, decision.triggers)):
            raise ValueError("Expected unique decisions with evidence and triggers")
        refs = decision.evidence + decision.triggers
        if any(type(k) is not str or not k.strip() for k in refs) or len(set(refs)) != len(refs):
            raise ValueError("Expected distinct named dependencies")
        reasons = {}
        for ref in refs:
            if ref not in current:
                reasons[ref] = "unavailable" if ref in baseline else "unknown"
            elif ref not in baseline:
                reasons[ref] = "new"
            elif current[ref] != baseline[ref]:
                reasons[ref] = "changed"
        status = "incomplete" if not complete else "reopen" if reasons else "unchanged"
        output[decision.key] = dict(status=status, reasons=reasons,
                                    requirement=decision.requirement,
                                    enforcement=decision.enforcement,
                                    evidence=list(decision.evidence), triggers=list(decision.triggers))
    if not output:
        raise ValueError("No decisions selected")
    return output


def invoice_decision(view):
    """Map a scoped A05 view to a proposed review. Exclusions stay unknown."""
    if (view.get("domain") != "invoice" or view.get("stage") != "completed"
            or view.get("scope") != "Invoice API only" or view.get("authorized") is not False):
        raise ValueError("Expected a completed invoice view")
    facts = view["facts"]
    if "requirement" not in facts:
        raise ValueError("Obtain an ownership requirement before modeling it")
    evidence = tuple(ref for name in ("requirement", "design", "implementation")
                     for ref in facts.get(name, {}).get("refs", []))
    return Decision("invoice-read", facts["requirement"]["text"],
                    facts.get("implementation", {}).get("text", "Controller behavior unknown"),
                    evidence, ("controller-scope", "shared-rule", "deployment", "owner-test"))
