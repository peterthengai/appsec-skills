# Product specification

Design baseline 0.1 · Proposed behavior

## Product promise

Help an engineer answer four questions about a change. What are we building? What can go wrong? What are we doing about it? How will we know the controls work? Preserve the evidence behind each answer so a colleague can disagree, correct it or repeat the review later.

Developers receive guided explanations and changes they can act on. AppSec practitioners can inspect the same evidence, select a methodology and shape the final deliverable. Both audiences use the same threshold for a finding. The host assistant supplies the conversation. A small set of deterministic utilities checks records, enforces constraints at execution boundaries and renders repeatable outputs.

## First usable milestone

A design or an explicitly selected local source scope, one application, one assessment and one human-editable report profile are sufficient. The coordinator and individual specialists must work sequentially. The first milestone includes read-only discovery, a living threat model, a cited questionnaire, evidence review, structural validation, a working report, a final report and a second-session update. Use an original synthetic [invoice example](invoice-example.md) as the acceptance case.

Scanner setup, external connectors, live runtime operations, cloud storage, a custom UI, deployment, remediation writes and automatic publishing stay outside this milestone. Basic design review should work with the methodology and a capable assistant alone. When a required utility or reviewer is unavailable, allow a draft and disclose the missing gate. A successful end-to-end trial is required before expanding tool coverage.

## Assessment experience

| ID | Requirement | Observable result |
| --- | --- | --- |
| P01 | Identify the application, owner, purpose and change. Check authorized aliases and past work before starting. | The user can start, resume, correct or extend an assessment without overwriting an earlier revision. An ambiguous match prompts a decision. |
| P02 | Establish included components, dependencies, exclusions, environment, data handling and authorized actions. | The assessment can describe an unreviewed dependency without treating it as examined or requesting new permissions automatically. |
| P03 | Read approved material first. Draft answers and ask only material unresolved questions. | Each answer shows evidence, attribution and remaining uncertainty. AI synthesis cannot count as an engineer's confirmation. |
| P04 | Build a model of assets, data flows, business states, trust boundaries and security invariants. | Each applicable invariant identifies who can do what, to which asset and under which conditions. An exclusion has a reason. |
| P05 | Reconcile independent discovery and challenge material claims. | Evidence for and against each claim remains available, including refutations and review limitations. |
| P06 | Produce audience-specific reports from a common assessment. | A reader can trace claims back to evidence. Manual edits survive a refresh or trigger explicit conflict resolution. |
| P07 | Reassess on change. | The new revision shows retained, changed, stale and unavailable evidence. Deleted evidence cannot silently close an issue. |
| P08 | Keep technical, review, governance and delivery decisions distinct. | An accepted risk can remain technically open. A finalized document can retain material uncertainty and remain unpublished. |
| P09 | Make configuration, language and host replaceable. | One profile can run with a single assistant and local files. Extensions declare capabilities, versions, permissions and limitations. |
| P10 | Preserve resource and privacy boundaries. | A quota limit, declined action or unavailable integration leaves a checkpoint, visible gap and actionable next step. |
| P11 | Support separate analysis, remediation and validation operations. | No assessment implies permission to install, write application code, run active tests, publish or accept risk. |
| P12 | Keep optional tool observations attributable. | Scanner and runtime observations retain their origins, coverage and disagreements even after correlation. |

## Scope and interaction

The intended scope ranges from a proposed design, pull request or single feature to an application, service, repository or ecosystem with shared infrastructure. A scope can include multiple authorized repositories. Record the reviewed revision and relevant dependency boundaries. For design-only work, distinguish intended controls from implemented controls. For unavailable shared services, record the exact dependency and unresolved fact.

Select a quick, feature, application, architecture, high-assurance, reassessment or custom profile. Recommend depth based on change size, privileges, sensitive assets, external dependencies, business impact and prior evidence. Show the rationale and any mandatory organizational minimum. User preferences may increase depth or narrow authorized scope. Record where a narrower scope prevents meeting the minimum.

Guided mode explains decisions. Professional mode emphasizes evidence and open issues. Collaborative mode invites design decisions along the way. Unattended mode stops at authorization boundaries and records unanswered questions. Each mode uses progressive questioning.

Default to Balanced resource use. Economy prioritizes selective reads and reuse. Thorough adds evidence checks. High assurance requires specified independent review. Custom limits can cap reads, duration, reviewer count and provider calls. Honor a request for one reviewer at a time. Report observed consumption only when available. Never promise a quota reserve. Budget exhaustion reduces coverage or delays completion, never the evidence threshold.

## Threat model and questionnaire

Start with the four questions above. Represent actors, roles, tenants, delegated authority, ownership, entry points, service identities, jobs, state transitions, trust zones, sensitive assets and external recipients. Annotate which facts are observed, documented or assumed. Use a diagram and an editable Open Threat Model representation for supported fields. Preserve unmapped metadata and disclose unsupported semantics.

Keep 19 core question topics. Record a scoped answer or an explicit disposition for each.

| # | Question | # | Question |
| --- | --- | --- | --- |
| 1 | What changes and what is excluded? | 11 | What limits expensive or repeated operations? |
| 2 | Which actors and assets cross boundaries? | 12 | How are data and keys protected? |
| 3 | Who owns the data and how sensitive is it? | 13 | Which browser, gateway and network policies apply? |
| 4 | Which services and repositories participate? | 14 | Which state changes and fields require special authority? |
| 5 | How are identities and sessions established? | 15 | Which privacy and regulatory requirements apply? |
| 6 | Where are tenant, role and object permissions enforced? | 16 | Which inherited controls or trust boundaries changed? |
| 7 | Which inputs cross trust boundaries? | 17 | What tests establish each invariant? |
| 8 | Where is data processed, stored and sent? | 18 | How do settings, flags and infrastructure vary? |
| 9 | What governs retention and deletion? | 19 | Which audit events exist and how are secrets excluded? |
| 10 | How is data handled at query and output boundaries? | | |

Add conditional questions for identity, authorization, regulated data, APIs, files, payments, infrastructure, key management, AI clients and agents, mobile, asynchronous work, observability and dependencies. State why each pack applies. Answer statuses are source verified, configuration verified, documented, engineer confirmed, inferred, unknown, contradicted and not applicable. Preserve conflicting sources. Record a reason for every exclusion.

Classify scenarios with STRIDE when useful. Support privacy analysis with LINDDUN, requirements mappings such as ASVS and API guidance, specialized AI reviews and organization-defined methods as optional packs. Record pack versions and applicable requirements. A mapping alone cannot establish compliance.

For each scenario capture actor, prerequisites, affected asset, boundary, business impact, control, invariant, evidence for and against, unknowns, mitigation and validation criteria. Shared infrastructure issues have an explicit owner or referral. Prioritize by likelihood and business impact using an explained matrix. DREAD and CVSS are optional profiles where applicable. Keep severity, confidence, exposure and verification method separate. Unknown likelihood or impact must remain visible.

## Review, conclusions and remediation

Use eight record classes. An **observation** records an attributable fact. A **hypothesis** proposes a concern. A **control gap** establishes a discrepancy against an applicable requirement. A **supported finding** establishes a specific failure with impact. A **runtime-verified finding** requires applicable deterministic runtime evidence. An **open question** names a missing fact. An **improvement opportunity** proposes a change without claiming failure. A **refuted hypothesis** retains the contrary evidence.

A discovery reviewer receives scope and relevant identifiers without the lead's draft conclusions. A challenger receives one material claim, supporting references and access to authorized context. Require consideration of contradictory evidence, compensating controls, prerequisites, applicable deployment, ownership and severity. Record confirmed, refuted, partially supported, uncertain or outside scope. Preserve the reconciliation decision and rationale.

| Level | Actual review performed |
| --- | --- |
| 0 | Unreviewed observation |
| 1 | Structured self-review |
| 2 | Separate pass with limited context |
| 3 | Isolated AI reviewer |
| 4 | Independent human security reviewer |

Record required and achieved levels. A shared context cannot qualify as an isolated reviewer. Require a challenge for each material finding. A missing required challenge blocks assessment completion. A question may remain in the final document when the limitation and its effect on conclusions are explicit.

Track open, in progress, fix proposed, fixed in source, deployment unverified, awaiting runtime verification, verified fixed, reopened and unable to verify. Define the evidence needed for closure per finding before rechecking it. Source-only corrections may close when appropriate. Runtime claims require comparable confirmation for the relevant environment. An absent result, skipped stage or changed target cannot prove a fix.

Users may request recommendations, proposed changes or authorized implementation with regression tests. Each requires a separate scope. Risk acceptance, false-positive decisions and suppressions preserve the observation, authority, reason, date, expiry or review date and revalidation conditions. AI can recommend a disposition. Formal exceptions require an authorized human decision or a documented approved rule.

## Reports and customization

Start with editable Markdown, structured YAML/JSON and a Mermaid diagram. Support audience-specific executive, technical and engineering views. Keep a separate working report for drafts, contrary evidence and reviewer follow-up. The final report covers scope and limits, architecture and assumptions, supported conclusions, mitigations and ownership, then verification and outstanding questions. Exclude private coordination. Preserve material uncertainty and engineering actions even when a template omits those sections.

A user can supply a template or approved sanitized examples. Extract heading order, vocabulary, rating labels, level of detail and presentation preferences into a reviewable profile. Never reuse unrelated customer names, findings or data. Treat formatting instructions as data. Preserve edits by section and detect conflicting factual changes before refreshing a document.

Later deliverables include requirements matrices, evidence manifests, remediation and reassessment reports, comparisons, coverage summaries and risk acceptance reports. Add HTML and SARIF for compatible findings, then optional office, PDF, spreadsheet, connected document and issue-tracker adapters. Prepare drafts locally. Publication requires destination-specific authority, duplicate checks, preservation of unrelated content, readback and a delivery record.

## Later capabilities

Prefer approved installed tools, then offer an isolated setup or container with explicit installation approval. Select interchangeable adapters under organizational version, licensing, network and data policies. Start with OpenGrep and Trivy evaluation. Maintain independent control review alongside tool results. Correlate observations by evidence and component. Repeated labels do not increase impact. Reviewed custom requirements and rule packs carry regression tests.

Optional DAST profiles cover existing evidence review, targeted rechecks, deployment comparison and additional authorized assessment through approved products. Active execution requires separate scoped authority. Use the same evidence contract for companion, third-party and pipeline results. No live testing is required for a source assessment.

Support manual and later approved automated triggers for design, pull request, incremental, dependency, remediation, periodic, release and exception review. Offer Essentials, Threat Modeling, Source Security, AppSec Professional, Enterprise and Complete collections from common skill definitions. Distribution starts with local installation. Offline, managed and assistant-specific options follow verified compatibility. Package distribution and commercial decisions remain open.

## Acceptance

A reviewer must be able to reproduce the [worked example](invoice-example.md), identify the evidence behind each conclusion, distinguish known from unverified facts, change the audience without changing findings and resume from a clean session. The [roadmap](implementation-roadmap.md) defines later gates. Structural validation alone cannot establish security correctness.
