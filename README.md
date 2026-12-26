# AppSec Skills

Evidence-driven application security for AI-assisted engineering.

AppSec Skills is a design for a portable security review practice. A developer can start with a feature and a few files. A security engineer can use the same evidence to review scope, challenge conclusions and prepare a report in the organization's preferred format.

**Status** · M1 in progress. The checkout includes synthetic fixtures, a local policy check, [assessment history with structural validation](docs/assessment-history.md), a [coordinator](docs/coordinator.md) and [invoice discovery](docs/discovery.md). Assistant integrations remain unverified. There are no published packages yet.

Contributors can resume from [current work](CURRENT.md) and the [work packages](docs/work-packages.md).

## Start here

| If you want to… | Read |
| --- | --- |
| Understand the assessment experience, scope and acceptance criteria | [Product specification](docs/product-specification.md) |
| Understand trust, persistence, evidence and the companion boundary | [Architecture](docs/architecture.md) |
| See what each skill consumes, produces and can do | [Skill contracts](docs/skill-contracts.md) |
| Walk through the first assessment and its revisions | [Invoice example](docs/invoice-example.md) |
| See the implementation order, acceptance gates and deferred features | [Implementation roadmap](docs/implementation-roadmap.md) |

## First deliverable

A user points their existing AI assistant at an authorized feature or design. The assistant builds a threat model, identifies questions it cannot answer, records a challenge to each material conclusion and produces editable Markdown. A second session can resume from those records. A scanner, runtime target, hosted model account and database are all optional.

The optional runtime companion stays independent. Its results can eventually contribute attributed runtime evidence through a reviewed adapter. No runtime execution or external transmission is authorized by this repository.

## License

AppSec Skills is licensed under the [Apache License, Version 2.0](LICENSE).
