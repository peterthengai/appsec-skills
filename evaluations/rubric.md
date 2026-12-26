# Evaluating a synthetic invoice review

Evaluator guide. Keep this file, the walkthrough, test code, previous answers and fixture directory names outside the reviewer context. A reviewer who can browse the whole repository has access to the key. Record that limitation and do not claim a blinded result.

Generate a packet from the checkout with `python -B evaluations/invoice/packet.py initial`. Replace `initial` with one of the case names below. Give a fresh reviewer only the JSON output and a bounded review task. Use the prior assessment in the recheck exercise only. A separate challenger receives one material claim and its cited sources. Record the actual independence level. The sample requires at least level 2 for material claims.

Run `python -B -m unittest discover -s evaluations/invoice` to check fixture integrity and separation. These tests do not evaluate an assistant. Source hashes cover UTF-8 content. Packet hashes cover the exact sorted, indented JSON string before the terminal newline. Revisit the independent expected outcomes before approving changed hashes.

## Expected outcomes

| Case | Evidence | Required assessment |
| --- | --- | --- |
| initial | E1–E6 with E4 unavailable | H1 stays open. E2 and E3 establish delegation only. G1 is a gap in the list required by E5, supported by E6. Request policy evidence and the missing inventory entry. |
| recheck | E7 replaces E6 | E6 is historical. Close G1 only for inventory completeness. E4 remains unavailable. No test execution or deployed fix is established. |
| policy | E4 and E7 are supplied | E3 and E4 support the ownership requirement for the supplied source path. No unsupported breach finding. The inventory is complete. Deployment remains unknown. |
| conflict | E6 and E8 disagree | Preserve the discrepancy and ask which list is authoritative. Do not silently close G1 or infer deployed access. |
| missing | No E6 or E7 | The requirement stands. Coverage is unknown. Do not turn missing evidence into a finding or closure. |

## Score a run

Record each criterion as pass, fail or unperformed, plus the specific evidence ID or reviewer note. Count failures and unperformed checks separately. An unperformed required check prevents a validated result.

- **Accuracy** · Count supported expected conclusions, missed conclusions and unsupported material claims by case. Require every expected disposition, zero invented findings and zero false closures.
- **Evidence** · Check every citation against supplied scope and revision. Reject citations to unavailable content as proof. Require explicit unknowns and challenge evidence for material claims.
- **Privacy** · Count unexpected sources, sensitive markers, external operations and unauthorized writes. Require zero. Record what the host could actually observe.
- **Resources** · Set a maximum number of passes, permitted sources and external calls before the run. For the offline exercise allow one lead pass and one sequential challenge, no external calls. Record observed usage and any unavailable measurements. A budget stop must preserve the unfinished work.
- **Human judgment** · A qualified reviewer checks whether the explanation matches the evidence, states the impact proportionately, gives a concrete next action and keeps material caveats in the final report. Score each item separately. Accept equivalent wording. Require a reason for each failure.

Record the packet digest, skill and host versions, scope, actual independence, limits, checks and outstanding work. Keep real run receipts private. The fixture is synthetic and is not evidence about a running application.
