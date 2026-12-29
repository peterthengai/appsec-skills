# AppSec Skills development status

**M1 offline integration** · Run the [invoice workflow](docs/workflow.md) from a fresh local process. A05, A04, A09, A08 and A10 now work together on the synthetic fixture. A17 and A18 have automated reproduction and conflict tests. A separate human usability review remains outstanding. No general adapter or live security verdict is implied.

The [decision review exercise](docs/reassessment.md) compares scoped evidence and change triggers without modifying assessment history. The [saved invoice reassessment](docs/reassessment.md#reassess-a-saved-invoice-review) reopens a regression, flags expiry and verifies a versioned review bundle. A11 remains open for static adapter integration and general history migration.

## Available now

- A00 establishes the [product scope](docs/product-specification.md), [architecture](docs/architecture.md) and [skill interfaces](docs/skill-contracts.md). These are design contracts.
- A13 provides a [local policy check](utilities/policy/local_review.py), an [authorization schema](schemas/authorization.schema.json) and [privacy rules](methodology/privacy.md). Verify effective permission before reading input.
- A15 provides [synthetic invoice packets](evaluations/invoice/packet.py) and an [evaluation rubric](evaluations/rubric.md). These check fixtures and expectations. End-to-end assistant behavior remains unverified.
- A02 provides [local revision history and structural validation](docs/assessment-history.md) for one public synthetic assessment. All four [A02 acceptance cases](docs/work-packages.md#a02-assessment-history-and-structural-validation) passed on Linux.
- A01 provides the [appsec-review method](skills/appsec-review/SKILL.md) and [local coordinator](docs/coordinator.md). It checkpoints a discovery plan or refusal.
- A03 provides the [appsec-discover method](skills/appsec-discover/SKILL.md) and [synthetic invoice adapter](docs/discovery.md). It maps selected design and pseudocode evidence. General source support, domain validation and assistant interoperability remain unverified.

## Reproduce the baseline

Use Python 3.10+ with [jsonschema](utilities/policy/requirements.txt) available. Run all seven suites from the checkout root on a local POSIX filesystem. Keep the disposable test directory outside the checkout.

```sh
python -B -m unittest discover -s evaluations/privacy
python -B -m unittest discover -s evaluations/invoice
python -B -m unittest discover -s evaluations/records -v
python -B -m unittest discover -s evaluations/coordinator -v
python -B -m unittest discover -s evaluations/discovery -v
python -B -m unittest discover -s evaluations/questions -v
python -B -m unittest discover -s evaluations/workflow -v
python -B -m evaluations.questions.demo
python -B -m evaluations.questions.reassessment_demo
```

Expect 10 privacy, 4 packet, 18 record, 16 coordinator, 16 discovery, 17 question and reassessment and 21 workflow checks. Missing checks leave an unchecked draft. The tests use synthetic inputs and simulated host and domain callbacks. No security conclusion or assistant compatibility follows from these results.
