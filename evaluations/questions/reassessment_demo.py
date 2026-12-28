"""Show the scope boundary and a separate hypothetical expanded review."""
import hashlib

from evaluations.questions.demo import exercise
from utilities.questions import invoice_view
from utilities.reassessment import Decision, compare, invoice_decision


def digest(value):
    return hashlib.sha256(value.encode("utf8")).hexdigest()


def example():
    revision = exercise()
    view = invoice_view(revision)
    decision = invoice_decision(view)
    receipt = revision.assessment["extensions"][f"appsec-discover-r{view['revision']}"]
    known = {r["id"]: r["sha256"] for r in receipt["inputs"]}
    known["controller-scope"] = digest(view["scope"])
    scoped = compare([decision], baseline=known, current=known, complete=True)
    # Separate synthetic scenario. No additional evidence is read or added to A05.
    controls = [
        decision,
        Decision("data-boundary", "Keep data inside approved services", "Egress policy",
                 ("flow-map",), ("integration-set",)),
        Decision("admin", "Require additional authentication", "Identity provider",
                 ("admin-test",), ("authentication-policy",)),
    ]
    baseline = dict(known)
    for item in controls:
        for ref in item.evidence + item.triggers:
            baseline.setdefault(ref, digest("fixture-v1-" + ref))
    current = dict(baseline)
    current["shared-rule"] = digest("fixture-v2-rule")
    return scoped, compare(controls, baseline=baseline, current=current, complete=True)


if __name__ == "__main__":
    for label, result in zip(("Invoice scope", "Independent expanded fixture"), example()):
        print(label)
        for key, row in result.items():
            print(key, row["status"], row["reasons"])
