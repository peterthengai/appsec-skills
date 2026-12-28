"""Compare two supplied, already scoped evidence inventories. No automatic reads."""
import json
import sys

from utilities.reassessment import Decision, compare


def distinct(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate key")
    return data


def review(data):
    if type(data) is not dict or set(data) != {"baseline", "current", "complete", "decisions"}:
        raise ValueError("Expected two inventories, decisions and coverage")
    if type(data["decisions"]) is not list:
        raise ValueError("Expected a decision list")
    decisions = []
    for row in data["decisions"]:
        if (type(row) is not dict or set(row) != {"key", "requirement", "enforcement", "evidence", "triggers"}
                or type(row["evidence"]) is not list or type(row["triggers"]) is not list):
            raise ValueError("Invalid decision")
        decisions.append(Decision(row["key"], row["requirement"], row["enforcement"],
                                  tuple(row["evidence"]), tuple(row["triggers"])))
    return compare(decisions, baseline=data["baseline"], current=data["current"],
                   complete=data["complete"])


def main():
    try:
        blob = sys.stdin.buffer.read(1048577)
        if len(blob) > 1048576:
            return 2
        rows = review(json.loads(blob.decode("utf-8"), object_pairs_hook=distinct))
        print(json.dumps(rows, indent=2))
        return int(any(row["status"] != "unchanged" for row in rows.values()))
    except (ValueError, RecursionError):
        return 2


if __name__ == "__main__":
    sys.exit(main())
