"""Trusted host inputs for one public, disposable invoice exercise only."""

from utilities.policy.local_review import HostState


def request(base):
    return {
        "version": 1, "application": "invoice", "assessment": "A1", "base": base,
        "purpose": "invoice-download", "profile": "feature", "date": "2026-01-03",
        "scope": ["invoice-api"], "exclusions": ["shared-policy", "deployment"],
        "grant": "G2", "task": "appsec-discover", "operation": "read",
        "sources": ["S1", "S2"], "decision": "proceed",
    }


def grant():
    return {
        "version": 1, "assessment": "A1", "grant": "G2", "mode": "local-only",
        "sources": {f"S{i}": "public" for i in range(1, 8)},
        "permissions": {
            layer: [{"source": f"S{i}", "operation": "read"} for i in (1, 2, 3, 5, 7)]
            for layer in ("host", "organization", "user", "scope")
        },
        "budget": {"maxReads": 3, "maxBytes": 1024, "maxLocalCalls": 0},
    }


def state(assessment, grant_id):
    return HostState(assessment == "A1" and grant_id == "G2", True, True, True)


def authorize(operation, selection):
    return (operation in ("read-history", "checkpoint") and selection["application"] == "invoice"
            and selection["assessment"] == "A1" and selection["scope"] == ["invoice-api"])
