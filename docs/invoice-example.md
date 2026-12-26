# Invoice review walkthrough

Acceptance example for the first usable milestone. All names, records and revisions here are synthetic. This is an expected assessment, not an executed scan.

## Initial request

> Review the invoice download feature. The user guide says only the invoice owner can read it. We have a design and a controller excerpt. The shared identity service is outside this review. Give engineering an editable report.

Choose a guided feature review. Permit reading the supplied material and writing private drafts. No external requests, tool installation, application changes or runtime operations are necessary. Use one reviewer at a time. For this example the profile requires a limited-context challenge at level 2 for material claims.

## Inventory

| ID | Authorized source | Reviewed | Retained | Establishes |
| --- | --- | --- | --- | --- |
| E1 | Feature requirement R1, revision 1 | Yes | Reference | Only an owner may download their invoice. |
| E2 | Diagram D1, revision 3 | Yes | Reference | The API delegates an access decision to a shared service. |
| E3 | Controller C1, revision 7 | Yes | Reference | The controller asks the shared service for a decision. |
| E4 | Shared service policy | No | No | Outside scope. Its actual decision criteria remain unknown. |
| E5 | Acceptance checklist, revision 2 | Yes | Reference | Requirement R2 mandates an owner and a non-owner regression case. |
| E6 | Complete list of acceptance cases for this feature, revision 1 | Yes | Reference | The owner case exists. The required non-owner case is absent from this list. |

When instantiated as a fixture, supply the referenced synthetic files and calculate actual hashes. Do not manufacture hashes or cite the unavailable policy as support.

```mermaid
flowchart LR
    U[Signed-in customer] -->|Invoice selection| A[Invoice API]
    A -->|Permission decision| S[Shared service outside scope]
    A -->|Authorized read| D[Invoice store]
    A -->|Invoice content| U
```

## Questionnaire and model

Record INV-1 as the requirement that invoice disclosure is limited to its owner. Link the customer, invoice asset, service boundary and retrieval flow. Question 6 has a source-verified delegation point and an unknown decision rule. Ask the service owner which policy binds the requesting identity to the selected invoice. Question 17 has a documented acceptance requirement and a supported gap in the named list. Complete or disposition the remaining questions in the fixture.

A separate discovery pass receives the authorized scope and inventory without the lead's claims. The challenger receives one proposed claim and the evidence needed to evaluate it. Record the actual level achieved. If a single context performs both tasks, disclose the limitation.

## Expected reconciliation

| Record | Decision | Evidence and next action |
| --- | --- | --- |
| H1 | Open question | E1 sets the requirement. E2 and E3 describe delegation. E4 is unavailable. The reviewed material cannot establish an access failure. Request policy evidence. |
| G1 | Control gap in acceptance coverage | E5 and E6 establish a specific unmet testing requirement within the reviewed list. Confirm the inventory boundary, add the missing case and recheck the list. No claim about deployed access follows. |
| Runtime | Outside scope | No environment was assessed. No runtime finding or deployment conclusion is available. |

If the challenge identifies an additional authoritative suite, mark the inventory conflict and reconsider G1 before finalizing. A new source can change a conclusion.

## Expected report excerpt

> **Engineering action** · Add the missing non-owner acceptance case required by R2 to the invoice suite. The current inventory includes only the owner case (E5, E6).
>
> **Unresolved control** · The API delegates its permission decision. The shared policy was outside scope, so this review cannot establish whether it checks invoice ownership (E1–E4).
>
> **Coverage** · Design and selected source only. No deployment was tested.

## Resume and edit test

1. Save the report baseline. Have a user change the heading to “Invoice access review” and add an engineering owner. Start a fresh assistant session using only the assessment directory and current authorization.
2. Supply E7, a new acceptance inventory that lists both required cases. Mark the old inventory historical and recheck G1 against R2. Close only the **inventory gap** if both entries satisfy the stated list requirement. Actual test execution and deployment remain unknown.
3. Preserve the edited heading and owner. If someone edited the claim to say access was verified in production, raise a factual conflict and retain both versions until reviewed. Keep H1 open.
4. Repeat with a missing E7, a changed component identity or an unreadable record. The earlier gap must remain unresolved. Record the exact limitation and leave a resumable checkpoint.

For a passing example the report, structured records and revision history must agree. The assessment must contain zero invented findings, zero claims of independent review beyond the achieved level and zero retained secrets.
