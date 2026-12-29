# Local invoice review

Use a local POSIX filesystem with Python 3.10+ and the existing jsonschema prerequisite. From the checkout choose an unused directory outside Git. These commands exercise fixed fictional fixtures. Never use a real assessment folder.

```sh
demo=$(mktemp -d)
python -B -m evaluations.workflow.run design "$demo/design"
python -B -m evaluations.workflow.run missing "$demo/incomplete"
python -B -m evaluations.workflow.run source "$demo/invoice"
cat "$demo/invoice/report-1/final.md"
python -B -m evaluations.workflow.run resume "$demo/invoice"
python -B -m evaluations.workflow.run recheck "$demo/invoice"
```

## What to inspect

1. Read the scope and the INV-1 diagram. Design alone shows the intended decision. The controller excerpt adds an observed call. The shared rule remains outside scope. The missing-list case leaves test coverage unknown.
2. In the source case, inspect H1 and G1 along with the evidence IDs. The caller and rule are different questions. Confirm E5 requires two cases and the supplied complete E6 list includes one. In the working report check all 19 topics, including unknowns. The structured record retains the selection, digests, challenges and resource counts for discovery.
3. Change the first line to `# Invoice access review` and the second to `Owner: Billing team` in working.md. Resume from a fresh process using the same directory. Compare the new report with the earlier one. Recheck supplies E7 and marks E6 historical. Only G1 closes. No execution or deployment has been demonstrated.
4. Try a disputed factual edit. Reconciliation must stop before a new final document. Compare the original with the generated baseline. Resolve edits in the earlier working copy and pass `--edits report-1` to select it explicitly. Existing reports are never overwritten. Use only fictional headings and owners. The default is the latest report directory. If evidence or history changes unexpectedly, preserve the workspace and investigate before starting a new exercise.

## What runs

The [runner](../evaluations/workflow/run.py) uses a disposable host with fresh simulated read and record permission only for the case selection. History access is separate. Discovery allows five reads and 2048 bytes, with no application, scanner or provider calls. The history includes retained fixture evidence, including unselected material. Scope limits which items can support claims. The discovery map leaves inventory documents unmapped. The coverage pass examines those selected records separately.

A scope-only pass observes the list before disposition. Each [challenge](../utilities/challenge.py) runs in a separate local Python process with one proposed disposition and its citations. This is a limited-context deterministic second pass (level 2). It provides neither operating-system isolation nor an independent human or blinded model assessment. The [validator and renderer](../utilities/assessment.py) replay the structured review. The assessment remains incomplete. The limited final report is local and carries no release approval.

The exercise assumes a trusted, single-writer temporary directory. On resume the runner reproduces the public fixture and compares revision digests. Modified inputs require reconciliation. Do not use the synthetic grants or renderer on arbitrary repositories. A second reader can run the commands independently and compare decisions with the [walkthrough](invoice-example.md). Human usability, assistant compatibility and general source adapters remain unverified.

After the recheck, [reassess the saved review](reassessment.md#reassess-a-saved-invoice-review) with a changed, missing, conflicting or unchanged inventory and an example follow-up expiry.
