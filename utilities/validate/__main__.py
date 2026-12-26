"""Read-only appsec-validate interface for an authorized synthetic workspace."""

import argparse
import json

from utilities.validate import evaluate


def main():
    parser = argparse.ArgumentParser(prog="appsec-validate", description=__doc__)
    parser.add_argument("root")
    args = parser.parse_args()
    result = evaluate(args.root)
    print(json.dumps(result, sort_keys=True))
    return {"checks-passed": 0, "blocked": 1, "unchecked-draft": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
