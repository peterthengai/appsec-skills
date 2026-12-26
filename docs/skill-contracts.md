# Skill contracts

Names are logical identifiers. A host adapter supplies invocation syntax. The [appsec-review method](../skills/appsec-review/SKILL.md) and [reference interface](coordinator.md) cover local planning. The [appsec-discover method](../skills/appsec-discover/SKILL.md) and [invoice adapter](discovery.md) cover synthetic discovery. No assistant compatibility has been verified.

## Common contract

Each distributable skill declares an ID, version, purpose, supported schema range, required and optional capabilities, dependencies, permissions, permitted side effects, inputs, outputs, evidence rules, failure behavior, evaluation cases and change history. A standalone invocation must follow the same checks as a coordinated one.

A request names the application, assessment and base revision, task, scoped source IDs, policy and profile references, permitted operations, workspace binding and resource limits. An existing artifact can satisfy a prerequisite only after validation. Missing prerequisites result in an explicit gap or a narrowly scoped question. No specialist inherits extra authority by delegation.

A result records the effective scope, skill version, status, affected IDs, evidence references, observed coverage, unresolved questions, blockers, next permitted action and measured resource usage where available. Record a receipt even for a declined or incomplete operation when storage is permitted. The coordinator reconciles results and preserves contradictory observations. It cannot upgrade reviewer independence or evidence strength.

### First milestone

| Skill | Required input | Output and acceptance boundary |
| --- | --- | --- |
| `appsec-review` | Intent, approved scope, workspace and policy | Resolve identity and prior work. Select stages, record consent boundaries and checkpoint. Never imply publication. |
| `appsec-discover` | Approved source inventory, component identifiers and exclusions | Describe assets, actors, flows, dependencies and coverage. Mark design assumptions and missing components. Do not execute project code. |
| `appsec-threat-model` | Application facts, evidence references and relevant requirements | Produce the model, invariant list, questionnaire, scenarios and conditional questions. Unknowns remain questions. |
| `appsec-evidence-review` | Scope-only discovery brief or one material claim plus citations | Record independent discovery or challenge, actual independence, contrary evidence, disposition and unresolved facts. A challenge cannot retroactively count as blind discovery. |
| `appsec-validate` | Versioned assessment, selected completion target and profile | Return deterministic diagnostics by record and gate. If unavailable, record an unchecked draft. No security certification. |
| `appsec-report` | Validated records, audience, profile and optional existing edits | Render a working or final local document, list limitations and reconcile edits. Return a conflict for disputed factual changes. |

### Later specialist contracts

| Skill | Input and output | Limit |
| --- | --- | --- |
| `appsec-source-review` | Controls, approved sources and optional static results to an implementation evidence matrix | Separate control review from vendor observations. |
| `appsec-dependencies` | Inventories, manifests and approved advisory data to component observations | Distinguish presence, use, reachability and database freshness. |
| `appsec-infrastructure` | Approved configuration and applicable controls to configuration evidence | A declaration does not prove deployed state. |
| `appsec-remediation` | Finding, closure conditions and chosen permission level to guidance, proposed patch or authorized change receipt | Verify separately. Preserve unanswered deployment questions. |
| `appsec-runtime` | Approved product or pipeline receipt and target mapping to attributed or verified evidence | Default to evidence review. Require explicit authorization and enforced scope for any later active operation. |
| `appsec-setup` | Host capabilities, selected collection and existing installations to a reversible installation plan and receipt | No implicit installation, credential changes, network access or host reconfiguration. |

## Coordinator rules

1. Use a single sequential pass by default for constrained sessions. Work from the last verified checkpoint. If scope is ambiguous, complete only independent permitted tasks.
2. Separate the lead's initial conclusions from the discovery brief. A reviewer who saw those conclusions cannot claim blind discovery. A limited-context second pass must carry its actual review level.
3. Reconcile candidates, then challenge material claims individually. Preserve contrary evidence and the precise missing fact. An unavailable reviewer yields a gap and limits completion according to the selected profile.
4. Validate the selected target independently. Draft readiness needs consistent scope, attribution, and visible gaps. Final document readiness additionally requires supported claims, challenges, uncertainty disclosure, privacy checks and no unresolved editing conflicts. Assessment completeness also requires all mandatory activities and independence minima. Delivery requires its own authorization and readback.
5. Reopen on new evidence without mutating history. Offer manual or conversational edits through the reporting profile. Never infer remediation from silence.

## Compatibility and evaluation

Start with a host-neutral Markdown method and fixture. Implement assistant-specific adapters only after observing their actual capability boundaries. Record host, model if known, skill and schema versions, fixture version, profile, permissions, costs if measurable, dates and limitations. Repeat the same cases for each host.

Support levels are experimental, compatible, validated, maintained and unsupported. Experimental requires an adapter and disclosed gaps. Compatible requires the core handoff cases. Validated additionally requires the quality thresholds in the [roadmap](implementation-roadmap.md). Maintained requires recurring regression evidence. Mark known incompatible versions unsupported. Unknown support remains untested. Provider evaluations need a separately approved budget and data scope.
