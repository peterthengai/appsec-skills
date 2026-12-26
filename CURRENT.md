# AppSec Skills development status

**Next package: A01, skill interface and coordinator.** Milestone M1 remains open. Start from the [A01 acceptance criteria](docs/work-packages.md#remaining-sequence) and verify A02 and A13 first. A01 has not started.

## Available now

- A00 establishes the [product scope](docs/product-specification.md), [architecture](docs/architecture.md) and [skill interfaces](docs/skill-contracts.md). These are design contracts.
- A13 provides a [local policy check](utilities/policy/local_review.py), an [authorization schema](schemas/authorization.schema.json) and [privacy rules](methodology/privacy.md). Verify effective permission before reading input.
- A15 provides [synthetic invoice packets](evaluations/invoice/packet.py) and an [evaluation rubric](evaluations/rubric.md). These check fixtures and expectations. End-to-end assistant behavior remains unverified.

A02 provides [local revision history and structural validation](docs/assessment-history.md) for one public synthetic assessment. All four [A02 acceptance cases](docs/work-packages.md#a02-assessment-history-and-structural-validation) passed on Linux. Domain validation, coordinated skills and the editable report workflow remain planned. A scanner, database and hosted model are unnecessary for this milestone.

## Reproduce the baseline

Use Python 3.10+ with [jsonschema](utilities/policy/requirements.txt) available. Run all three suites from the checkout root on a local POSIX filesystem. Keep the disposable test directory outside the checkout.

```sh
python -B -m unittest discover -s evaluations/privacy
python -B -m unittest discover -s evaluations/invoice
python -B -m unittest discover -s evaluations/records -v
```

Expect 10 privacy, 4 packet and 16 record checks. Missing checks leave an unchecked draft. The record tests exercise structural behavior with synthetic inputs. The domain callbacks in the tests are stand-ins. No security conclusion or assistant compatibility follows from these results.
