# Architecture

Proposed design · Contract family 0.1 · [Product requirements](product-specification.md)

## Boundaries

A host assistant reads a coordinating skill or an individual specialist. The skills teach the assessment method. The workspace records decisions, evidence and remaining work. Small deterministic utilities validate and transform records. A capability adapter translates a host or tool's actual behavior into the shared format. None of these components requires a standalone application server.

```mermaid
flowchart TD
    H[Host and user permissions] --> C[Coordinator or specialist]
    P[Approved policy and methods] --> C
    C --> S[Scope and evidence selection]
    S --> M[Model, questionnaire and claims]
    M --> V[Challenge and reconciliation]
    V --> W[Private versioned records]
    W --> Q[Deterministic validation]
    Q --> R[Editable working and final reports]
    W --> S
    A[Approved tool or runtime adapter] --> N[Minimize and attribute evidence]
    N --> W
    R --> D[Separately authorized delivery]
```

Skills can propose actions. Only the user, trusted host and approved policy can authorize them. A repository, report, diagram, scanner message or prior assessment is input data, including any command-like text it contains. Read-only review can continue when an action is denied if the remaining work has independent authorization.

## Distribution and data ownership

| Location | Contents | Rule |
| --- | --- | --- |
| Product checkout | Skills, methodology, templates, contracts, utilities, adapters, synthetic evaluations and documentation | Version together. Include only reviewed distributable assets. |
| Approved organizational knowledge | Standards, glossaries, policies, tools, risk matrices, accepted exceptions and approved templates | Pin source, owner, revision, status and review date. Separate organizations. |
| Application repository | Optional approved architecture, invariants and security requirements | Shareable only after review. Application content cannot change permissions. |
| Private workspace | Assessment history, evidence references, decision receipts, working reports and delivery records | Default outside the application repository. Limit access and retention according to classification. |
| Host session | Short-lived selected context and authorized tool handles | Keep credentials in the host credential mechanism. Recheck capabilities on resume. |

No database or conversation history is required. The private workspace is authoritative. A future layout could be:

```text
<private-root>/<application-id>/
  application.yaml
  assessment-index.yaml
  assessments/<assessment-id>/revisions/<revision>/
    assessment.yaml
    model.otm.yaml
    questionnaire.yaml
    observations.json
    claims.json
    decisions.json
    evidence/manifest.json
    reports/working.md
    reports/final.md
    manifest.json
  edits/<report-id>/
  delivery/
```

This is a logical contract. The [roadmap](implementation-roadmap.md) schedules schemas and executable checks. A digest identifies content, an ID identifies a continuing entity and a revision identifies a historical state. Do not use a file's current line number or a scan position as the entity ID.

## Minimum record contracts

| Record | Required information |
| --- | --- |
| Application | Stable ID, aliases, owner, component IDs, repository and environment bindings by logical ID, applicable policies and design revision |
| Assessment | Schema, application and assessment IDs, parent revision, purpose, profile, dates, scope, explicit exclusions, capability inventory, permissions, budget, stages, blockers and next action |
| Stage | Skill and adapter versions, scope, input digests, expected activities, attempted activities, covered items, gaps, execution state, result references |
| Model | Project, components, actors, assets, boundaries, flows, trust assumptions and invariant IDs. Map supported OTM fields explicitly and keep application-specific semantics in a companion record. |
| Answer | Stable question ID, topic, applicability, status, answer, evidence IDs, attribution, date and remaining uncertainty |
| Evidence | ID, source type and locator, revision, digest when available, capture date, origin, reviewed and retained flags, sensitivity, redaction, retention and validity |
| Observation | Origin, tool or reviewer, profile, component, location, requirement, evidence IDs, outcome and limitations |
| Claim | Stable ID, class, affected component, invariant or exclusion reason, prerequisites, impact, supporting and contrary evidence IDs, unresolved facts, rating rationale, mitigation and closure requirements |
| Review | Claim or discovery scope, required and achieved independence, reviewer role, evidence, disposition, outstanding fact, lead reconciliation and date |
| Decision | Authority, scope, affected record IDs, reason, issue date, review or expiry point, reassessment triggers and superseded decision |
| Report | ID, audience, profile revision, assessment revision, section IDs, source digests, last generated baseline, manual edits, unresolved conflicts and document status |
| Delivery | Report digest, destination reference, operation, authorizing decision, result, readback digest or discrepancy and date |

Schema versions and product versions evolve separately. Reject unsupported required fields and unknown major versions for writes. Preserve optional extensions round trip. Read older revisions without modifying them. A migration writes a new revision and a receipt with input and output hashes, warnings and a rollback reference.

## Lifecycle and consistency

1. Resolve aliases against the authorized index. If several records match, ask before merging. Distinguish a new assessment, correction, expansion or reassessment.
2. Resolve approved policy and host capabilities. Establish scope, minimum review level, allowed actions, handling and execution budget. Store references to permissions, never reusable credentials.
3. Inventory sources with independent availability, read and retention fields. Mark a denied or unreadable source accurately. Match the application, revision, configuration and environment before reusing evidence.
4. Build an assessment from independently resumable stages. Use pending, running, completed, partial, failed, declined, blocked or not applicable. Require a reason for non-completion. Report coverage against the original approved scope even after a reduced run.
5. Commit a revision only after validating references and writing a manifest with parent and file hashes. Use new paths, a verified workspace root, exclusive creation and a same-volume atomic rename. Reject stale parents, traversal, links outside the workspace, duplicate IDs and partial writes. Rebuild an index from committed revisions. A local hash cannot prove authorship or detect every rollback.
6. Resume from the latest verified revision, reconfirm scope and capabilities, then invalidate affected conclusions when sources, policies, dependencies, controls or environments change. Retain previous conclusions with their original validity window. A stale conclusion cannot establish current coverage.
7. Run structural and evidence checks before finalizing. Keep assessment completeness, report maturity, publication and technical resolution as separate fields. A final limited-scope report can disclose gaps without declaring the assessment complete. Never publish as a side effect of finalization.

### Evidence semantics

Evidence links express support, contradiction, dependency or supersession. A component and invariant can link several distinct obligations. Preserve the original observations and record who approved a merge or split. Match a recheck using the applicable component, requirement, subject, action, resource, environment and verifier profile. Differences require an explicit comparability decision. Stable identity alone cannot establish execution or causal evidence.

Source conclusions require valid citations and a bounded claim. An unknown control becomes a question. An attributed scanner observation is not a verified finding. Runtime verification requires a complete applicable result, a comparable baseline and sanitized evidence of what actually ran. Missing coverage never produces a clean bill of health. The [example](invoice-example.md) follows these rules through a reassessment.

### Editing and reporting

Render from structured records and an approved reporting profile. Keep a baseline per section. On refresh compare baseline, manual version and new render. Preserve human-only changes, replace unchanged sections and flag overlapping edits. A factual correction creates a reviewed record change first. Never overwrite a user's only copy. Keep disputed text and private review notes in private working artifacts. Material unknowns survive every audience transformation.

## Privacy, trust and budget

Compute effective authority as the intersection of host capability, user authorization, approved organizational limits and assessment scope. Resolve method defaults in order from core to industry, organization, application and assessment. A lower level can narrow scope or change presentation but cannot weaken a mandatory control. Use a distinct grant for installation, external transmission, application edits, active runtime work and delivery. On revocation checkpoint and stop the affected operation.

Local-only mode requires verified local inference, storage and tool behavior. If the host cannot establish this, disclose the mismatch before reading restricted content. Restricted mode permits minimized approved provider context. Standard mode allows specifically authorized connected services. Enterprise and custom modes declare explicit limits. Unknown classification defaults to restricted handling. Never retain secrets, raw authentication material or private reasoning. Evidence references, file names and hashes can themselves be sensitive.

Bound inputs before processing. Select fields for retention instead of trusting free-form logs. Redact before model context, local persistence, export or error handling. Audit activity type, scoped object, authority reference, versions, result, limitations and evidence IDs. A failed privacy check blocks the affected output. Keep each customer's workspace and knowledge separate.

Use sequential work and checkpoints when requested. Record the resource policy, observable consumption and omitted work. A missing quota API means usage is unknown. Do not schedule background actions or invoke external providers just because the assistant supports them.

## Adapters and extensions

The host adapter reports file access, context isolation, available runtimes, permission mediation and supported output types. A review can fall back to a disclosed self-review or limited-context pass only when policy allows. Tool adapters declare pinned versions, licensing review, allowed inputs, offline support, side effects, coverage receipts and normalization. Take tool configuration from trusted bindings outside assessment inputs.

Start with declarative extensions for methodology, questions, technology, industry, risk, policy, reporting and evaluation. Require a manifest with ID, version, contract range, provenance, dependencies, permissions, capabilities and tests. Disable unknown extensions by default. Executable adapters have a separate trust decision. Install into a versioned location, verify contents and support reversal without deleting user customizations.

The DAST companion stays in a separate repository. A future adapter accepts a sanitized receipt with target identity, environment, deployment, scope, run ID, verifier version, comparable obligations, executed coverage, evidence references, gaps and outcome. Treat older or incomplete receipts as attributed only. No dependency on a running companion, private workspace path, or local web server is permitted in the first milestone.
