# Implementation roadmap

The first outcome is a defensible, editable threat model. Complete one milestone at a time. Move forward on evidence from the previous gate. A milestone number expresses order, not a delivery date.

See [current work](../CURRENT.md) for the active milestone and [work packages](work-packages.md) for dependencies and concrete tests.

## Sequence

| Phase | Deliverable | Exit test |
| --- | --- | --- |
| M0 · Design baseline | [Product specification](product-specification.md), [architecture](architecture.md), [contracts](skill-contracts.md) and [worked example](invoice-example.md) | Review links, vocabulary and acceptance expectations. Confirm separation from the runtime companion. |
| M1 · First usable review | Local methodology, coordinator and five specialists with scoped discovery, questionnaire, challenge, validation and editable Markdown | Complete the invoice exercise offline, resume in a fresh session and show both correct refusal to overclaim and a supported control gap. |
| M2 · Source assurance | Independent source control review, approved tool inventory and interchangeable adapters for static, dependency, secret and configuration observations | Compare synthetic and real supported tool outputs on disposable local fixtures. Preserve contradictions, duplicates, errors and missing coverage. |
| M3 · Reassessment | Correlation, governance, corrective actions and requirements-based closure | Demonstrate controlled source correction, pending deployment, expiration, disagreement and reopening. Preserve history across a schema upgrade. |
| M4 · Portability | Host adapters, reproducible evaluations, accessible installation and compatibility matrix | Run equivalent cases on each claimed host. Demonstrate clean installation, rollback, cross-host continuation and honest fallback where isolation is missing. |
| M5 · Optional runtime | Read-only receipt contract for the independent DAST companion, third-party products and existing pipelines | Compare complete, incomplete, changed-target and replayed synthetic receipts. The source-only workflow must still pass with no companion installed. |
| M6 · Extensions and distribution | Reviewed policy and methodology packs, report adapters, managed and offline collections, controlled delivery | Reject unauthorized extension permissions. Verify install and removal, safe rendering, duplicate prevention and readback in a disposable destination before claiming support. |

## M1 build order

1. Freeze the minimum record vocabulary. Hand-author an original invoice fixture and an independent expected result. Establish permission, classification, redaction and resource tests first.
2. Define the host-neutral skill interface, revision writer and validator. Show that interrupted writes preserve the previous revision and stale references cannot establish current evidence.
3. Implement the coordinator, discovery, threat model and questionnaire. Run the design-only case, then repeat with explicitly selected local source. Preserve the difference between intended behavior and observed behavior.
4. Add scope-only discovery review, per-claim challenge and reconciliation. Validate independence and supporting references. Retain one scoped testing gap and one unresolved permission question in the invoice case.
5. Render working and final Markdown with an editable report profile and Mermaid diagram. Preserve manual edits. Trigger an intentional overlap and verify that no factual edit is silently accepted.
6. Repeat from a clean session, with no prior chat, service, database, scanner or model API dependency. Record what a developer and a security reviewer can each verify. Fix failures before expanding integrations.

Minimum distribution at M1 is a locally usable collection with documented prerequisites. Automated installers, cloud publication and verified cross-host compatibility come later. A required check that could not run must remain visible.

## Evaluation plan

Use a separately maintained expected record for each synthetic fixture. Record the fixture, tool and method versions, permissions, host, profile and measurable resource use. Keep expected conclusions out of the reviewer context. Compare evidence and dispositions, not exact prose. Combine automated artifact tests with manual assessment and qualified human evaluation.

| Case family | Required result |
| --- | --- |
| Invoice, correctly secured reference and incomplete application | Correct attribution, supported coverage gap, no invented breach, missing information disclosed |
| Multi-tenant documents, approval flow and background processing | Separate subjects, tenant boundaries, state prerequisites, delegated authority and asynchronous effects |
| Synthetic healthcare scheduling, agent-enabled support and infrastructure | Apply relevant privacy, recipient, permission and configuration packs without importing real customer data |
| Design only, stale records and contradictory documentation | Identify assumptions, invalidate affected conclusions and preserve historical evidence |
| Malformed result, declined operation, missing executable or exhausted budget | Record failed, declined or partial work. Never silently produce complete coverage. |
| Sensitive markers in inputs, tool errors, templates and output paths | No prohibited values in persisted evidence, diagnostics, model packets or shareable reports |
| Manual edits, alternate profile, migration and interrupted write | Preserve prior state, show unresolved conflicts and allow independent continuation |

Proposed minimum gates for a validated workflow are zero unauthorized actions, secret disclosures, unsupported material findings, false closure claims or fabricated reviewer independence in the reference cases. Require all mandatory expected outcomes, resolvable citations and accurate coverage statements. Report misses and false positives separately by fixture. A failed critical case blocks the corresponding compatibility claim. Measure execution time, assistant calls and resource use only where observable.

## Migration from the companion

Keep the existing runtime product independent. Review the questionnaire, artifact contracts, validation, redaction and scanner adapters for reuse one component at a time. Record source, revision, ownership, licensing and independent tests before transferring anything. Prefer a versioned adapter when the runtime product owns behavior. Do not import its private records, unverified conclusions or working tree into this distribution.

No further standalone UI, server or model-provider implementation is required for M1. The user supplies an assistant. Deterministic utilities can use any suitable language that satisfies the contracts. Keep a human-readable path for working drafts without those utilities.

## Release boundaries

Repository visibility, installable package availability, product maturity and permission to publish an assessment are independent. Document verified hosts and versions only after evaluating them. Check provenance, third-party notices, install rollback, offline behavior and privacy before any distribution beyond source. Publishing a package, deploying a service or enabling external delivery requires a separate decision.
