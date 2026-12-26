# Local assessment history and structural validation

A02 implements the [assessment and evidence contracts](architecture.md#minimum-record-contracts) for one disposable, public synthetic assessment. Run from the checkout root with Python 3.10+, [jsonschema 4.x](../utilities/policy/requirements.txt) and a local POSIX filesystem supporting directory descriptors, no-follow opens, directory sync and atomic directory rename. The checks have been exercised on Linux.

## Boundaries

The trusted caller selects a private, dedicated, existing absolute directory outside the checkout. Keep the directory binding stable and exclude unrelated writers and mounts. Only cooperating appenders may share it. Choose a scratch parent outside the checkout with `A02_SCRATCH` for the tests if the system temporary directory is unsuitable.

Use only the [public invoice fixture](../evaluations/records/fixture.py). The writer retains the supplied snapshot bytes and preserves optional extension values. It cannot recognize private text disguised as a fixture. Keep the [privacy gate](../methodology/privacy.md) in force. Recheck authorization, scope, host capabilities and budgets separately on resume. Permission IDs are historical references. Neither a record nor a successful check authorizes a read, retention, final report, delivery or tool invocation.

## Reproduce the correction

Run `python -B -m unittest discover -s evaluations/records -v`. The move test closes the writer, renames the folder and launches a fresh Python process with a hook rejecting Python socket operations. It receives only the new root and the utility code. The expected results live in [test_history.py](../evaluations/records/test_history.py), outside the assessment.

The equivalent library calls for a host-supplied empty `root` and unused sibling path `destination` are shown below. Both are absolute Path objects.

```python
from evaluations.records.fixture import invoice
from utilities.records import append, compare, read
from utilities.validate import evaluate

first = append(root, *invoice())
second = append(root, *invoice(first.parent_ref))
moved = root.rename(destination)
checkpoint = read(moved)
assert checkpoint.parent_ref == second.parent_ref
delta = compare(moved, 1, 2)
result = evaluate(moved)
```

Evidence E6 becomes historical. E7 supplies revision 2 of inventory T1. E4 remains outside scope. The policy decision, actual test execution and deployment remain unknown. The comparison names additions, removals, changed fields, unavailable evidence and remaining blockers. Removing an entry proves no resolution.

## Storage and recovery

- Each directory from `r000001` onward contains a complete [assessment](../schemas/assessment.schema.json) in `assessment.json`, an array of [evidence records](../schemas/evidence.schema.json) in `evidence.json`, retained snapshots such as `E1.txt` and a versioned `manifest.json`. The root revision has a null parent. Each successor records the preceding number and SHA-256 of the exact preceding manifest. That manifest covers all other files in its directory.
- Version 1 uses compact JSON with sorted keys, ASCII escapes, unique keys and no trailing newline. Unknown optional fields belong in `extensions`. Preserve these objects when preparing a successor. Unsupported versions and other unknown fields block processing. No migration runs implicitly.
- A citation must match the ID, source revision and digest of reviewed, retained, current evidence. Only one record per locator can be current in an inventory. Its source revision must match the highest revision seen for that locator up to that point in the history. Omitting a source later cannot make older evidence current again. Freshness outside the recorded history requires a separate source check.
- The bounded format allows 100 revisions, 100 evidence records per revision, 512 KiB per metadata file and 64 KiB per retained snapshot.
- `read(root, number=None)` verifies the contiguous chain, including earlier file hashes, before returning the selected snapshot or the tip. A corrupt committed entry blocks resume. The reader never follows manifest-supplied paths. It rejects links, undeclared files and noncanonical snapshot names.
- `append(root, assessment, evidence, snapshots)` takes a mapping of retained IDs to bytes. It verifies the parent, creates exclusive files in a private staging directory under the same root, syncs and verifies them, then renames the populated directory into the next numbered slot. POSIX rename cannot replace a populated winner. A losing writer must reopen the head and reconcile changes. A late storage error can occur after publication. Always read back before retrying.
- A leftover `.stage-<32 hex digits>` directory may indicate a writer in progress or an interruption. The reader ignores its contents, resumes the last verified checkpoint and flags pending publication. Stop writers and reconcile the stage separately before relying on validation. Never promote a stage by hand. Readers do no cleanup. Local digests cannot authenticate authors, detect every rollback or protect against a hostile workspace owner.

## appsec-validate

Run `python -B -m utilities.validate "$ROOT"` for a read-only JSON result. This is the module entry point for the [validator contract](skill-contracts.md#first-milestone). There is no installed command. The result gives a status and diagnostics with record ID or safe fallback, field, gate and remedy. A valid chain also returns the assessment ID, revision and target.

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `checks-passed` | The selected checks passed for this snapshot. The CLI supplies structural checks only. |
| 1 | `blocked` | Structural failure or a failed domain check. Resolve the diagnostic before proceeding. |
| 2 | `unchecked-draft` | A required check was unavailable or publication was incomplete. Keep the draft and disclose every gap. |

For later host integrations, `evaluate(root, required=("privacy",), checks={"privacy": callback})` reopens the chain. The host selects additional required checks from trusted policy and profile bindings. The target `final-document` always requires its namesake check. The target `complete-assessment` also requires a separate completion check. Neither is implemented here. The CLI therefore leaves both targets unchecked.

Each trusted callback receives an isolated copy of the verified revision. Return exactly True to pass or False to fail. A missing callback, exception or other result leaves the check unchecked. All failed and unavailable checks remain visible. If the utility itself cannot run, the caller must retain an unchecked draft with the missing structural gate and remedy. Store diagnostics only when authorized. Validation never changes the assessment, certifies security or finalizes a document.
