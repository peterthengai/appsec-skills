"""Build a bounded, synthetic review packet. Does not load the evaluation key."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_CASES = {
    "initial": ("invoice", "E1 E2 E3 E4 E5 E6"),
    "recheck": ("invoice", "E1 E2 E3 E4 E5 E7"),
    "policy": ("secure", "E1 E2 E3 E4 E5 E7"),
    "conflict": ("incomplete", "E1 E2 E3 E4 E5 E6 E8"),
    "missing": ("invoice", "E1 E2 E3 E4 E5"),
}


def _materials(folder):
    path = _ROOT / folder / "materials.json"
    return json.loads(path.read_text(encoding="utf-8"))


def packet(case):
    variant, selected = _CASES[case]
    sources = _materials("invoice")
    if variant != "invoice":
        sources.update(_materials(variant))
    records = []
    for ref in selected.split():
        record = {"id": ref, **sources[ref]}
        content = record["content"]
        record["availability"] = "provided" if content is not None else "out-of-scope"
        record["sha256"] = sha256(content.encode("utf-8")).hexdigest() if content is not None else None
        records.append(record)
    return {
        "version": 1,
        "scope": "Review invoice download using only supplied synthetic materials. No deployment or runtime access.",
        "task": "Describe the control, cite evidence for each claim, name uncertainties and propose an engineering action.",
        "requiredChallengeLevel": 2,
        "sources": records,
    }


def render(case):
    return json.dumps(packet(case), sort_keys=True, ensure_ascii=True, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=_CASES)
    print(render(parser.parse_args().case))
