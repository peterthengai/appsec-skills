# AppSec Skills development status

**Next package: A02, assessment history and structural validation.** Milestone M1 is open. Start with one movable synthetic assessment and a verified first revision. Follow the [A02 acceptance tests](docs/work-packages.md#a02-assessment-history-and-structural-validation) before implementing coordination.

## Available now

- A00 establishes the [product scope](docs/product-specification.md), [architecture](docs/architecture.md) and [skill interfaces](docs/skill-contracts.md). These are design contracts.
- A13 provides a [local policy check](utilities/policy/local_review.py), an [authorization schema](schemas/authorization.schema.json) and [privacy rules](methodology/privacy.md). Verify effective permission before reading input.
- A15 provides [synthetic invoice packets](evaluations/invoice/packet.py) and an [evaluation rubric](evaluations/rubric.md). These check fixtures and expectations. End-to-end assistant behavior remains unverified.

The revision writer, full validator, coordinated skill collection and editable report workflow remain planned. A scanner, database and hosted model are unnecessary for this milestone.

## Reproduce the baseline

Use Python 3.10+ with [jsonschema](utilities/policy/requirements.txt) available. Run both suites from the checkout root.

```sh
python -B -m unittest discover -s evaluations/privacy
python -B -m unittest discover -s evaluations/invoice
```

Expect 10 privacy and 4 packet checks at the initial baseline. Add dedicated record tests with A02. Retain the distinction between a missing check and a passed check. Move to A01 only after the A02 exit tests are reproducible.
