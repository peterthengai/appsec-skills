# AppSec Skills work packages

[Milestones](implementation-roadmap.md) define the product outcomes. [Current work](../CURRENT.md) identifies the next package. Numbers are stable references. Follow the order below and verify prerequisites in source before relying on them.

## A02 Assessment history and structural validation

Use the records in the [architecture](architecture.md), [validator contract](skill-contracts.md), [privacy rules](../methodology/privacy.md) and [invoice example](invoice-example.md). A00 and A13 are prerequisites. A15 supplies repeatable input. Keep assessment data in a disposable directory outside the checkout.

1. Specify versioned assessment and evidence schemas under `schemas/`. Separate logical IDs, immutable revisions and content digests. Record parent, scope, source revision, sensitivity, availability, reviewed and retained state, and the selected completion target. Preserve unknown optional extensions.
2. Implement read, validate, compare and exclusive append under `utilities/records/`. Begin with one invoice assessment, a root revision and one correction. Use relative references under a verified root. Stage on the same volume and verify references, parent and content hashes before atomic publication. A stale writer must never overwrite a valid revision.
3. Expose deterministic diagnostics under `utilities/validate/` with record ID, failing field or reference, gate and remedy. Offer an explicit interface for later domain checks. Define how `appsec-validate` reports an unchecked draft when a required check cannot run.
4. Reopen a moved copy without conversation history. Compare the two revisions and show what evidence changed and what remained unresolved. Preserve old bytes. Do not infer deployment, control effectiveness or permission to deliver.

| Synthetic case | Required result |
| --- | --- |
| Fresh process, moved folder, no network | Resolve identities and references, verify both revisions and resume from the last complete one. |
| Duplicate ID, conflicting writers or stale parent | One valid successor at most. Original and winning revision still verify. |
| Unsupported major version, invalid reference, altered digest or path escaping the root | Explain the failure without reading unrelated files or modifying the workspace. No implicit migration. |
| Interrupted write or missing required domain check | Preserve the previous revision. Block finalization and identify the missing evidence or check. |

Exercise each row with automated positive and negative cases. Keep expected answers outside the review packet. No database, external synchronization or new provider is in scope.

### A02 acceptance evidence

The [18 record tests](../evaluations/records/test_history.py) passed on Linux with disposable synthetic data. See [storage, recovery and validator usage](assessment-history.md) for prerequisites and limits.

| Case | Demonstrated result |
| --- | --- |
| Move and resume | A fresh offline process verified both revisions and the original bytes. E7 was added, E6 became historical and E4 remained unavailable. |
| Exclusive append | Two writers reached publication for the same parent. One won. Both committed revisions verified, and duplicate IDs and stale parents were rejected. |
| Invalid records | Unsupported versions, stale citations, changed bytes, malformed paths and links blocked validation. Append and resume rejected E6 as current after E7, even when a later inventory omitted E7. Invalid metadata was rejected before reading that revision's payloads. |
| Incomplete work | A forced process exit left the previous revision readable. Pending publication and unavailable domain checks returned an unchecked draft. |

These results satisfy the synthetic A02 gate only. M1 remains open.

## A01 Skill interface and coordinator

Use A02 and A13 to resolve an existing assessment and base revision, enforce permissions and record the next permitted step. A rejected stage stays rejected on resume.

### A01 acceptance evidence

The [16 coordinator tests](../evaluations/coordinator/test_review.py) passed on Linux using disposable synthetic histories and simulated host callbacks. See the [request and handoff](coordinator.md) and [skill](../skills/appsec-review/SKILL.md).

| Case | Demonstrated result |
| --- | --- |
| Identity and history | A mismatched digest, stale parent, different scope, protected target, corrupt payload or pending publication stopped planning. |
| Authority | Missing host assurances or workspace approval prevented access. Each A13 permission layer could reject the selection. Revocation during staging prevented publication. |
| Checkpoint | Design-only and selected-controller inputs produced pending discovery plans. Missing, ambiguous or stale evidence and insufficient budgets yielded visible gaps. Plans recorded zero new coverage. |
| Resume | Declines survived a move, offline process restart, changed selection, broader permissions and a correction omitting the stage. A stale writer could not replace a concurrent decline. |

These checks cover planning only. A03 must verify the handoff and current authorization before reading material for discovery.

## A03 Discovery

Use A01 and A15 to map components, owners, assets, boundaries, flows and scope gaps from selected material without running application code.

### A03 acceptance evidence

The [16 discovery tests](../evaluations/discovery/test_discovery.py) passed on Linux. See the [skill](../skills/appsec-discover/SKILL.md) and [two-case exercise](discovery.md).

| Case | Demonstrated result |
| --- | --- |
| Design and selected source | The map cited the ownership requirement, design and explicitly selected controller separately. Shared decision rules and deployment stayed unresolved. |
| Changed or missing evidence | Removing a call left the design expectation unconfirmed. Conflicting component owners were retained. Unsupported material produced a partial map without executing or echoing instructions. |
| Execution authority | Each permission layer could deny a read or recording. Budget exhaustion, refusal, changes in scope and loss of host authority prevented the handoff from establishing new coverage. |
| Resume | A fresh offline process consumed a moved checkpoint. Stale requests, changed citations and replay failed. Previous evidence and blockers survived. |

This gate covers the synthetic invoice vocabulary only. Assistant behavior and security conclusions remain unverified.

## Remaining sequence

| Package | Input | Observable completion |
| --- | --- | --- |
| A05 · Questions | A03 | Cover the 19 core topics and only applicable follow-ups. [Compare the two synthetic domains](questions.md), separate controller behavior, service ownership and rule evidence, keep refusals terminal without outreach and reopen a missing answer when support disappears. Cite evidence, leave unknowns open and distinguish inference from engineer testimony. |
| A04 · Threat model | A03 and A05 | Tie scenarios to named invariants and assets. Explain likelihood, impact, mitigations and contrary evidence. A missing answer alone produces no finding. |
| A09 · Classification | A04 | Preserve source attribution and conflicting observations. Distinguish duplicates from shared fixes and keep technical disposition separate from risk acceptance. |
| A08 · Evidence challenge | A04 and A09 | Exercise scope-only discovery before reconciliation. Challenge each material claim against enforcement and counterevidence. Record actual independence and unresolved facts. |
| A10 · Reports | A02 and A08 | Render editable working and final Markdown, including scope, flows, limits and actions. Preserve manual edits and surface overlapping factual changes. |
| A17 · Usability | A10 | A second reader can reproduce the invoice review, tell supported conclusions from unknowns and resume without chat history. |
| A18 · M1 integration | A15 and A17 | Repeat design-only and selected-source cases from a clean session. Test incomplete evidence and manual conflicts. Meet the roadmap criteria before expanding. |
| A06 · Independent source review | M1 | Trace an invariant through callers, enforcement and configuration. Distinguish confirmed source behavior from deployment. |
| A07 · Static adapters | A06 and A13 | Normalize authorized tool results with tool identity, scope and omissions. Missing, partial and failed runs remain distinguishable. |
| A11 · Reassessment | A07, A09 and A10 | Use the [read-only comparison](reassessment.md) to show selective reopening and missing evidence without automatic closure. Reopen a regression, expire an exception and retain old evidence through a schema change. The [invoice exercise](reassessment.md#reassess-a-saved-invoice-review) must retain v1 input bytes in a verified v2 bundle, reject stale reports and preserve conflicting evidence. General migration and A07 integration remain pending. |
| A16 · Portability | A11 | Verify install, rollback, host capability limits and continuation on each claimed host. |
| A12 · Optional runtime evidence | A11 and A16 | Consume a sanitized read-only receipt. Reject replay and changed targets. Preserve the complete source-only workflow without a companion. |
| A14 · Extensions | A12 and A13 | Check provenance and permissions for policy and report packs. Test isolation, rollback and duplicate prevention with fictional destinations. |

Use the [roadmap gates](implementation-roadmap.md) to evaluate each milestone. Keep real assessments, review outcomes, integration credentials and delivery approvals outside the distribution.

## Offline invoice acceptance

Run [the reproduction](workflow.md) and the workflow suite in CURRENT. Require design and selected-source attribution, zero unsupported findings, named boundaries, unknown policy, a separately supported inventory gap, mixed evidence scope and limited-context challenge. Reject invented closure, changed history, withdrawal, unsafe edit paths and disputed facts. Verify the owner and heading on resume and the limited closure on recheck. Record independent reader results separately before claiming human usability.
