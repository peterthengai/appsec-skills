"""Independent logic for one public fixture claim. No imports from the lead pass."""
import json
import sys


def review(packet):
    claim, evidence = packet["id"], packet["evidence"]
    if claim == "H1" and set(evidence) in ({"E1", "E2"}, {"E1", "E2", "E3"}):
        if "belongs to that customer" not in evidence["E1"] or "decision service" not in evidence["E2"]:
            raise ValueError("Missing basis")
        if "E3" in evidence and "if decision != ALLOW: return DENIED" not in evidence["E3"]:
            raise ValueError("Reconcile delegation")
        expected = {"unknown"}
        reason = "A required ownership check and a delegated decision cannot prove the decision rule."
    elif claim == "G1" and set(evidence) in (set(), {"E5"}, {"E5", "E6"}, {"E5", "E7"}):
        if "E5" in evidence and "denied non-owner" not in evidence["E5"]:
            raise ValueError("Unknown test requirement")
        inventory = evidence.get("E6") or evidence.get("E7")
        if not inventory:
            expected = {"unknown", "unresolved"}
            reason = "A requirement alone does not establish list coverage."
        else:
            if not inventory.startswith("Complete acceptance inventory") or "Owner downloads" not in inventory:
                raise ValueError("Unclear inventory boundary")
            if "Non-owner requests download. Expected result: denied." in inventory:
                expected = {"listed", "closed-inventory-only"}
            else:
                expected = {"open"}
            reason = "Only the listed cases are comparable. Passing behavior was never observed."
    else:
        raise ValueError("Unrecognized claim or citation set")
    return dict(id=claim, agrees=packet["state"] in expected, reason=reason,
                citations=sorted(evidence))


if __name__ == "__main__":
    print(json.dumps(review(json.load(sys.stdin))))
