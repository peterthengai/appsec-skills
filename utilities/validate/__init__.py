"""Offline appsec-validate interface. Only the trusted host supplies domain checks."""

from copy import deepcopy
from dataclasses import asdict
import re

from .structure import Diagnostic, Invalid, validate


def evaluate(root, *, required=(), checks=None):
    """Reopen the current checkpoint before running the host's required checks."""
    from utilities.records import read

    try:
        revision = read(root)
    except Invalid as error:
        return {"status": "blocked", "diagnostics": [asdict(error.diagnostic)]}
    assessment = revision.assessment
    aid = assessment["assessment"]
    target = assessment["target"]
    gates = set(required)
    if target != "draft":
        gates.add("final-document")
    if target == "complete-assessment":
        gates.add("complete-assessment")
    failed = []
    missing = []
    for name in sorted(gates):
        if not re.fullmatch("[a-z][a-z0-9-]{0,63}", name):
            raise ValueError("invalid host check name")
        check = (checks or {}).get(name)
        try:
            result = check(deepcopy(revision)) if check else None
        except Exception:
            result = None
        if result is False:
            failed.append(Diagnostic(aid, "target", name, "Resolve the failed check before proceeding."))
        elif result is not True:
            missing.append(Diagnostic(aid, "target", name, "Run the unavailable required check."))
    if revision.interrupted:
        missing.append(Diagnostic(aid, "revision", "publication", "Reconcile incomplete staging with the verified parent."))
    status = "unchecked-draft" if missing else "blocked" if failed else "checks-passed"
    return {"status": status, "target": target, "revision": assessment["revision"],
            "assessment": aid, "diagnostics": [asdict(d) for d in failed + missing]}
