# AppSec Skills development status

**Next package · A03, discovery.** Milestone M1 remains open. Start from the [A03 acceptance criteria](docs/work-packages.md#remaining-sequence), the [A01 handoff](docs/coordinator.md) and A15 packets. Recheck source permissions at execution.

## Available now

- A00 establishes the [product scope](docs/product-specification.md), [architecture](docs/architecture.md) and [skill interfaces](docs/skill-contracts.md). These are design contracts.
- A13 provides a [local policy check](utilities/policy/local_review.py), an [authorization schema](schemas/authorization.schema.json) and [privacy rules](methodology/privacy.md). Verify effective permission before reading input.
- A15 provides [synthetic invoice packets](evaluations/invoice/packet.py) and an [evaluation rubric](evaluations/rubric.md). These check fixtures and expectations. End-to-end assistant behavior remains unverified.
- A02 provides [local revision history and structural validation](docs/assessment-history.md) for one public synthetic assessment. All four [A02 acceptance cases](docs/work-packages.md#a02-assessment-history-and-structural-validation) passed on Linux.
- A01 provides the [appsec-review method](skills/appsec-review/SKILL.md) and [local coordinator](docs/coordinator.md). It checkpoints a discovery plan or refusal. Discovery, domain validation and editable reports remain planned.

## Reproduce the baseline

Use Python 3.10+ with [jsonschema](utilities/policy/requirements.txt) available. Run all four suites from the checkout root on a local POSIX filesystem. Keep the disposable test directory outside the checkout.

```sh
python -B -m unittest discover -s evaluations/privacy
python -B -m unittest discover -s evaluations/invoice
python -B -m unittest discover -s evaluations/records -v
python -B -m unittest discover -s evaluations/coordinator -v
```

Expect 10 privacy, 4 packet, 18 record and 16 coordinator checks. Missing checks leave an unchecked draft. The tests use synthetic inputs and simulated host and domain callbacks. No security conclusion or assistant compatibility follows from these results.
