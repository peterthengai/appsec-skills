"""Public synthetic snapshots only. Keep expected answers in the tests."""

from evaluations.invoice.packet import packet


def invoice(parent=None):
    sources = packet("initial")["sources"]
    if parent:
        sources.append(packet("recheck")["sources"][-1])
    date = "2026-01-02" if parent else "2026-01-01"
    evidence, references, snapshots = [], [], {}
    kinds = {"R": "requirement", "D": "diagram", "C": "controller", "P": "policy", "T": "inventory"}
    for source in sources:
        eid = source["id"]
        provided = source["availability"] == "provided"
        validity = "current" if provided else "unknown"
        if parent and eid == "E6":
            validity = "historical"
        record = {
            "version": 1, "id": eid, "source": "S" + eid[1:],
            "locator": source["document"], "sourceType": kinds[source["document"][0]],
            "sourceRevision": source["revision"], "sha256": source["sha256"],
            "captured": date if eid == "E7" else "2026-01-01", "origin": "synthetic",
            "availability": source["availability"], "reviewed": provided, "retained": provided,
            "sensitivity": "public", "redaction": "synthetic-only",
            "retention": "disposable" if provided else "none", "validity": validity,
            "path": f"{eid}.txt" if provided else None,
            "extensions": {"future": {"values": [1, None, "v2"]}},
        }
        evidence.append(record)
        if provided:
            snapshots[eid] = source["content"].encode("utf-8")
        if validity == "current":
            references.append({k: record[k] for k in ("id", "sha256", "sourceRevision")})
    assessment = {
        "version": 1, "application": "invoice", "assessment": "A1",
        "revision": 2 if parent else 1, "parent": parent, "date": date,
        "purpose": "invoice-download", "profile": "feature", "target": "draft",
        "scope": ["invoice-api"], "exclusions": ["shared-policy", "deployment"],
        "capabilities": ["local-fixture"], "permissions": ["G1"], "budget": "balanced",
        "stages": [{"id": "inventory", "state": "partial", "reason": "policy-out-of-scope"}],
        "blockers": ["policy-unknown", "execution-unknown", "deployment-unknown"],
        "nextAction": "request-policy-evidence", "references": references,
        "extensions": {"example": {"future": True}},
    }
    return assessment, evidence, snapshots
