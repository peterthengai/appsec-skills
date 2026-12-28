# Which questions still matter?

Run `python -B -m evaluations.questions.demo` from the checkout with the [baseline prerequisites](../CURRENT.md#reproduce-the-baseline). The demo creates disposable local assessments. It uses the public fixtures and simulated authorization callbacks. It makes no network requests.

## Follow the invoice

1. The coordinator plans a selection. Discovery checks the decision again. The example reads back the resulting checkpoint and compares its identity with the discovery receipt.
2. The first selection covers the ownership requirement (E1) and design (E2). The working summary asks about controller behavior, the service owner and an approved reference for the rule.
3. The second selection includes controller pseudocode (E3). It shows a decision request. That answers the implementation question. Who owns the decision and what the rule checks remain open.
4. Challenge the claim that ownership is enforced. Inspect `challenge_detail` for the requirement, evidence of delegation, unconfirmed calls and missing evidence. The rule and deployment lie outside the selected scope. The same deterministic logic produces and challenges the draft. Independent review remains open.
5. The refusal example stops without asking follow-up questions. An earlier plan never permits further work.

## Compare views

Pass a verified, authorized invoice fixture revision from `records.read` to `utilities.questions.invoice_view`. Pass the earlier view as `previous` only when both selections are authorized for comparison. The demo compares separate histories, each at revision 3. Compare checkpoint identities before assuming ancestry. A difference describes the selected evidence and does not establish a change in the deployed application.

- `coverage` tracks 19 internal topics. Each entry records a limited observation or the reason it remains unknown. A partial observation does not close the entire topic.
- `open` retains all unresolved questions relevant to the next decision. `ask` shows new or reopened questions. Repeating a selection suppresses duplicate requests. Losing support for an answer can reopen its question.
- `answered` identifies questions retired by evidence. `changes` retains both versions of changed conclusions. Conflicting declarations leave the owner unknown in the current summary.
- `render` displays a draft and its limits. The view cannot grant access, schedule another read, issue a finding or replace the assessment record.

## Try a different rule

The library example shares the comparison and rendering code. Adding confirmation (L3) to the requirement (L1) and request (L2) answers one question. Actual seat allocation remains outside scope. This example exercises a second vocabulary with fixed events. A library discovery adapter, independent challenge, editable reporting and live assistant evaluation remain future work.
