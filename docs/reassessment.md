# Which decisions need another review?

Run `python -B -m evaluations.questions.reassessment_demo` from the checkout. The read-only exercise uses the invoice discovery result, including the verified requirement and controller references. No new permission follows from a review.

| Requirement | Enforcement to verify | Evidence to check | Reopen when |
|---|---|---|---|
| Only the owner can download an invoice | Controller delegates to policy service | Requirement, design, controller, approved rule, owner and non-owner test, deployment | Controller scope, rule, test or deployment changes |
| Keep data inside approved services | Egress policy | Data-flow map | External integration set changes |
| Require additional authentication for administrators | Identity service | Authentication test | Identity policy changes |

The first invoice view stops short of an enforcement claim. A call to the policy service cannot establish its rule. Missing deployment, rule and owner-test evidence remain unknown. The independent expanded example uses fictional digests for all three decisions. Changing just the shared rule reopens the invoice decision. No scope expansion takes place.

## Compare an authorized change

Feed `python -B -m utilities.decision_review` one UTF-8 JSON object on stdin, up to 1 MiB. For example, the following fictional change removes the current policy digest.

```json
{
  "decisions": [{
    "key": "invoice-read",
    "requirement": "Only the owner may download an invoice",
    "enforcement": "Shared policy service",
    "evidence": ["owner-test"],
    "triggers": ["policy"]
  }],
  "baseline": {"owner-test": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "policy": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
  "current": {"owner-test": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
  "complete": true
}
```

Use a trusted baseline maintained outside the proposed change. Bind the decision definitions and scope to that reviewed version. Pass lowercase SHA-256 digests of authorized evidence and the relevant configuration, including inventories of integrations where additions matter. Changing the decision definitions, affected scope or review authority itself requires manual review. The caller must declare incomplete coverage when source collection failed or was partial. Do not pass raw documents. No repository discovery, publishing, credential access or untrusted code execution is required.

Exit 0 means unchanged tracked inputs. Exit 1 means review is needed. The supplied example returns `reopen` with `policy` marked `unavailable`. Missing from both inventories is `unknown`. New evidence needs review, even if it appears favorable. Incomplete coverage prevents a clean result. Exit 2 means invalid input. Treat an absent result as an error. The output is advisory, carries untrusted text and never updates the baseline, validates a control, or grants release approval.

The exercise covers selected evidence changes. Exception expiry, history migration, independent verification and production integration remain outside it. See [ASVS V8](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x17-V8-Authorization.md) for authorization documentation and enforcement requirements.
