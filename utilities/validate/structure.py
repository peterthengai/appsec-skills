"""Offline structural checks."""

from dataclasses import dataclass
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker

_SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"


def _validator(name):
    schema = json.loads((_SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker(["date"]))


_ASSESSMENT = _validator("assessment")
_EVIDENCE = _validator("evidence")


@dataclass(frozen=True)
class Diagnostic:
    record: str
    field: str
    gate: str
    remedy: str


class Invalid(ValueError):
    """Never include input values, paths or raw exceptions in diagnostics."""

    def __init__(self, record, field, gate, remedy):
        self.diagnostic = Diagnostic(record, field, gate, remedy)
        super().__init__(self.diagnostic)


def _identity(value, prefix, fallback):
    candidate = value.get("id" if prefix == "E" else "assessment") if isinstance(value, dict) else None
    if isinstance(candidate, str) and re.fullmatch(prefix + "[0-9]{1,8}", candidate):
        return candidate
    return fallback


def _schema(validator, value, record):
    if isinstance(value, dict) and "version" in value and value["version"] != 1:
        raise Invalid(record, "version", "version", "Use a supported version without changing the original.")
    error = next(validator.iter_errors(value), None)
    if error:
        # Schema paths contain only known fields and array indices. Never echo unknown keys.
        path = list(error.absolute_path)
        if error.validator == "required":
            path.append(next(k for k in error.validator_value if k not in error.instance))
        field = ".".join(map(str, path)) or "record"
        raise Invalid(record, field, "schema", "Supply a valid version 1 field and use extensions for optional data.")


def check_current(evidence, latest):
    """Reject current labels older than a known revision of the same source."""
    for item in evidence:
        if item["validity"] == "current" and item["sourceRevision"] < latest.get(item["locator"], 0):
            raise Invalid(item["id"], "sourceRevision", "reference",
                          "Reconcile the newer source before citing this version.")


def validate(assessment, evidence, *, prior_revisions=None):
    """Check metadata and return the latest source revisions seen across the chain."""
    aid = _identity(assessment, "A", "assessment")
    _schema(_ASSESSMENT, assessment, aid)
    if set(assessment["scope"]) & set(assessment["exclusions"]):
        raise Invalid(aid, "scope", "scope", "Separate included and excluded identifiers.")
    if not isinstance(evidence, list) or len(evidence) > 100:
        raise Invalid(aid, "evidence", "schema", "Supply an array of at most 100 records.")

    by_id = {}
    current = set()
    latest = dict(prior_revisions or {})
    for index, item in enumerate(evidence):
        eid = _identity(item, "E", f"evidence.{index}")
        _schema(_EVIDENCE, item, eid)
        if eid in by_id:
            raise Invalid(eid, "id", "identity", "Assign distinct evidence IDs.")
        by_id[eid] = item
        if item["retained"] and item["path"] != f"{eid}.txt":
            raise Invalid(eid, "path", "reference", "Use the evidence ID and .txt within this revision.")
        locator = item["locator"]
        latest[locator] = max(latest.get(locator, 0), item["sourceRevision"] or 0)
        if item["validity"] == "current":
            if locator in current:
                raise Invalid(eid, "validity", "reference", "Mark superseded source versions historical.")
            current.add(locator)
    check_current(evidence, latest)

    stages = [stage["id"] for stage in assessment["stages"]]
    if len(set(stages)) != len(stages):
        raise Invalid(aid, "stages", "identity", "Assign distinct stage IDs.")
    seen = set()
    for index, ref in enumerate(assessment["references"]):
        field = f"references.{index}"
        eid = ref["id"]
        if eid in seen or eid not in by_id:
            raise Invalid(aid, field + ".id", "reference", "Cite an existing evidence ID once.")
        seen.add(eid)
        item = by_id[eid]
        if not (item["reviewed"] and item["retained"] and item["validity"] == "current"):
            raise Invalid(aid, field, "reference", "Use reviewed, retained, current evidence or record a gap.")
        for key in ("sourceRevision", "sha256"):
            if ref[key] != item[key]:
                raise Invalid(aid, field + "." + key, "reference", "Recheck the citation against this snapshot.")
    return latest
