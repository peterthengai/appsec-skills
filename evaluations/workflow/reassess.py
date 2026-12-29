"""Reassess the fictional invoice exercise in a fresh process. No external inputs."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from evaluations.invoice.packet import packet
from evaluations.workflow.run import checked
from utilities.assessment import inventory_observation, reconcile, render
from utilities.reassessment import Decision, compare

CASES = ("stable", "regression", "missing", "expiry", "combined", "conflict")
EXCEPTION = dict(id="X1", authority="Fictional review board", claim="H1",
                 scope="Invoice API only", reason="Defer policy evidence follow-up",
                 issued="2026-01-03", expires="2026-02-01", trigger="controller change")


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()


def material(case):
    """RC3 is a new complete list, never a replay of the historical RC1 file."""
    if case not in CASES:
        raise ValueError("Unknown exercise")
    if case == "missing":
        return None
    records = {r["id"]: r for r in packet("recheck")["sources"]}
    text = records["E7"]["content"]
    if case == "stable" or case == "expiry":
        return text.encode()
    text = text.replace("candidate 2", "candidate 3").split("\nT-02:", 1)[0]
    return text.encode()


def evaluate(model, case):
    if (model["version"] != 1 or model["checkpoint"]["revision"] != 6
            or model["claims"]["G1"]["state"] != "closed-inventory-only"
            or model["scope"] != EXCEPTION["scope"]):
        raise ValueError("Expected a verified recheck")
    data = material(case)
    day = "2026-02-01" if case in ("expiry", "combined") else "2026-01-31"
    old = {r["id"]: r["sha256"] for r in model["inputs"]}
    baseline = {"requirement": old["E1"], "controller": old["E3"],
                "inventory": old["E7"], "criteria": old["E5"]}
    if digest(material("stable")) != old["E7"]:
        raise ValueError("Baseline inventory mismatch")
    now = dict(baseline)
    if data is None:
        del now["inventory"]
    else:
        now["inventory"] = digest(data)
    decisions = (Decision("G1", "Both test cases listed", "Acceptance inventory",
                          ("criteria",), ("inventory",)),
                 Decision("H1", "Owner access", "Controller delegates",
                          ("requirement",), ("controller",)))
    delta = compare(decisions, baseline=baseline, current=now, complete=True)
    changed = delta["G1"]["reasons"].get("inventory")
    if case == "conflict":
        # Two incompatible lists claim the same revision.
        gap = "disputed"
    elif data is None:
        gap = "unknown"
    elif changed:
        obs = inventory_observation({"E7": data})
        gap = "reopened" if obs.get("owner") and obs.get("denial") is False else "review"
    else:
        gap = "unchanged"
    expired = date.fromisoformat(day) >= date.fromisoformat(EXCEPTION["expires"])
    exception = dict(EXCEPTION, state="expired" if expired else "active")
    follow = []
    if gap != "unchanged":
        follow.append("G1")
    if expired:
        follow.append("X1")
    sources = {}
    if data is not None:
        sources["E8" if changed else "E7"] = data.decode()
    if case == "conflict":
        sources["E9"] = material("stable").decode().replace("candidate 2", "candidate 3")
        # Neither conflicting digest can be selected as authoritative.
        delta["G1"].update(status="incomplete", reasons={"inventory": "conflict"})
    return dict(version=2, application=model["application"], assessment=model["assessment"],
                scope=model["scope"], parent=model["checkpoint"], as_of=day, case=case,
                G1=gap, H1=model["claims"]["H1"]["state"], exception=exception,
                delta=delta, follow_up=follow, sources=sources,
                limitations=model["limitations"], approved=False, complete=False)


def read_file(p):
    if (p.resolve() != p or not p.is_file() or p.stat().st_nlink != 1
            or p.stat().st_size > 1048576):
        raise ValueError("Expected a bounded local exercise file")
    return p.read_bytes()


def build(base, report, case):
    if (not re.fullmatch(r"report-[1-9][0-9]{0,2}", report) or base.resolve() != base
            or base.is_relative_to(Path(__file__).resolve().parents[2])):
        raise ValueError("Select a separate exercise and a numbered report")
    src = base / report
    model = checked(base / "history")
    original = read_file(src / "assessment.json")
    if original != (json.dumps(model, indent=2) + "\n").encode():
        raise ValueError("Stale or modified source report")
    draft, final = render(model, True), render(model)
    working = read_file(src / "working.md").decode()
    public = read_file(src / "final.md").decode()
    if read_file(src / "baseline.md") != draft.encode():
        raise ValueError("Modified editing baseline")
    presentation = reconcile(draft, working, draft)
    if public != final:
        carried = reconcile(final, public, draft)
        if working != draft and carried != working:
            raise ValueError("Conflicting report edits")
        presentation = carried
    title, owner = presentation.split("\n", 2)[:2]
    result = evaluate(model, case)
    result["source_report"] = report
    result["presentation"] = [title, owner]
    reason = result["delta"]["G1"]["reasons"].get("inventory", "unchanged")
    refs = ", ".join(result["sources"]) or "missing"
    summary = "\n".join([title, owner, "", "## Invoice reassessment",
                         "Scope: Invoice API only. Hold for evidence.",
                         f"G1 inventory: {result['G1']} ({reason}). Prior E7. Current {refs}.",
                         f"H1 enforcement: {result['H1']}. Shared policy excluded.",
                         f"X1 follow-up deferral: {result['exception']['state']} on {result['as_of']}.",
                         "Revisit: " + (", ".join(result["follow_up"]) or "no new triggers"),
                         "No execution, deployment or risk acceptance established.", ""])
    files = {"assessment.json": encode(result), "review.md": summary.encode(),
             "prior-v1.json": original}
    receipt = dict(schema=2, previous_schema=1, rollback=report, case=case,
                   inputs={name: digest(read_file(src / name)) for name in
                           ("assessment.json", "working.md", "baseline.md", "final.md")},
                   outputs={name: digest(raw) for name, raw in files.items()},
                   warnings=result["limitations"])
    files["receipt.json"] = encode(receipt)
    return files


def review(folder, report, case, *, verify=False):
    base = Path(folder).absolute()
    files = build(base, report, case)
    dest = base / f"review-{report[7:]}-{case}"
    if not verify:
        dest.mkdir(mode=0o700)
        # Publish the receipt last. A partial directory cannot be resumed as valid.
        for name, raw in files.items():
            with (dest / name).open("xb") as f:
                f.write(raw)
            if read_file(dest / name) != raw:
                raise ValueError("Readback failed")
    if (dest.resolve() != dest or set(p.name for p in dest.iterdir()) != set(files)
            or any(read_file(dest / n) != b for n, b in files.items())):
        raise ValueError("Invalid reassessment or receipt")
    return dest


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("report")
    cli.add_argument("case", choices=CASES)
    cli.add_argument("--verify", action="store_true")
    opts = cli.parse_args()
    print(review(opts.folder, opts.report, opts.case, verify=opts.verify))
