# AppSec Skills

Evidence-driven application security for AI-assisted engineering.

AppSec Skills is a design for a portable security review practice. A developer can start with a feature and a few files. A security engineer can use the same evidence to review scope, challenge conclusions and prepare a report in the organization's preferred format.

**Status** · The [offline invoice exercise](docs/workflow.md) runs from discovery through editable reports. For the source case the generated report includes these decisions.

> **H1 / permission question / unknown**
>
> Ownership enforcement is unknown. Obtain the approved rule and verify its binding. [E1, E2, E3]
>
> **G1 / inventory coverage / open**
>
> The complete acceptance inventory lists the owner case only. Add a denied non-owner case and recheck the list. [E5, E6]

Rechecking the revised list closes G1 only. Assistant integrations remain unverified.

Contributors can resume from [current work](CURRENT.md) and the [work packages](docs/work-packages.md).

## Try a draft assessment

Run `python -B -m evaluations.questions.demo` from the checkout on a local POSIX filesystem with Python 3.10+ and jsonschema 4. The demonstration runs the coordinator and discovery on disposable invoice examples. Adding one controller excerpt to the design produces this working summary.

<!-- demo start -->
```text
Invoice discovery r3 (completed). Decision pending.
Invoice API only. The review excludes the shared policy rule and deployment.
Only the customer who owns an invoice should be able to download it. This is a requirement. Enforcement is unknown. [E1]
The design assigns the read decision to the shared policy service. The invoice API calls it. [E2]
The controller pseudocode asks the shared policy service for a read decision. [E3]
The controller excerpt answers only the question about the caller.
The service owner and the approved rule reference remain unknown.
We still cannot tell how the service checks ownership. An approved rule could explain the check. Deployment needs separate evidence.
```
<!-- demo end -->

The decision stays open. The same exercise shows a refusal and a library reservation where acknowledgment and confirmation differ. [Inspect the questions, comparison and limits](docs/questions.md).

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
