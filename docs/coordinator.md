# Local discovery coordination

The [appsec-review method](../skills/appsec-review/SKILL.md) and [reference implementation](../utilities/coordinator/__init__.py) implement A01 for one existing, public synthetic invoice draft. Use the [A02 prerequisites](assessment-history.md) and a trusted local host. No database, assistant installation or network is required.

## Reproduce a handoff

From the checkout root, run the following with the system temporary directory outside the checkout. The fixture callbacks simulate authority only for this disposable example.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluations.coordinator.fixture import authorize, grant, request, state
from evaluations.records.fixture import invoice
from utilities.coordinator import coordinate
from utilities.records import append, read

with TemporaryDirectory() as directory:
    root = Path(directory).resolve()
    base = append(root, *invoice())
    selection = request(base.parent_ref)
    result = coordinate(root, selection, grant(), state=state, authorize=authorize)
    assert result["nextAction"] == "appsec-discover"
    assert result["checkpoint"] == read(root).parent_ref
```

The default selection covers the requirement and diagram (S1 and S2). Include S3 explicitly to plan a controller read. To test refusal, set `selection["decision"] = "decline"` before coordination. A fresh request against the returned checkpoint will still stop. Run `python -B -m unittest discover -s evaluations/coordinator -v` for the full exercise. Use the [discovery example](discovery.md) for execution with separate recording permission.

## Host interface

Pass five independently bound inputs to `coordinate(root, request, grant, *, state, authorize)`.

| Input | Trusted binding |
| --- | --- |
| `root` | One existing absolute A02 directory selected by the host. Keep its binding stable. |
| [Request v1](../schemas/review-request.schema.json) | Host-confirmed identity, intent, profile, date, scope, exclusions, base number and digest, grant ID, selected source IDs and decision. The only task is discovery and the only planned operation is read. |
| [Grant v1](../schemas/authorization.schema.json) | Current A13 source inventory, classifications, four permission layers and remaining limits for this assessment. Recompute remaining budgets on resume. |
| `state(assessment, grant_id)` | Fresh [HostState](../utilities/policy/local_review.py) confirming active authority, local inference, local storage and offline tools. Invalidate the grant if its bindings change. |
| `authorize(operation, selection)` | Trusted callback bound to this root and grant. Return exactly True for each approved operation. Check the request against approved scope and consent. No record supplies this callback. |

The workspace operations are `read-history` (verify all metadata and retained bytes) and `checkpoint` (copy the complete synthetic inventory and save the assessment decision). They require independent authority even when a source read is denied. The host must cover local history I/O and storage separately. A13 checks the proposed **future** source reads against their known snapshot sizes. Planning consumes no source reads or model calls. It reserves no budget. A13's fixed output projection remains unchanged.

## Result and recovery

An authorized checkpoint preserves the existing inventory, references, extensions, blockers and unrelated stages. It sets the discovery stage and next action and stores a versioned receipt under `assessment.extensions["appsec-review-rN"]`, where N is the new revision. A key collision stops the write. The receipt identifies the skill, task, application, assessment, base, profile, scope, exclusions, operation, decision, grant, limits, requested sources, input references, status, reason, next action, coverage, unresolved blockers and usage. The return value adds `checkpoint` (revision and manifest digest) and `written`.

| Status | Next action | Meaning |
| --- | --- | --- |
| `pending` | `appsec-discover` | All selected inputs passed planning. References pin evidence IDs, source revisions and digests. Coverage is still empty. |
| `blocked` | `resolve-gap` | Resolve the named limitation and recheck all inputs. No partial handoff. |
| `declined` | `stop` | The user or policy rejected discovery. A prior decline returns the current checkpoint with `written=false`, even after changed selections or an intervening correction. Version 1 has no override. |

Invalid requests, missing workspace permissions, invalid history, stale bases and conflicts raise [Invalid](../utilities/validate/structure.py) with a sanitized diagnostic. Keep the draft and stop. If a decline could not be saved, the host must preserve the refusal where authorized and must not infer consent on retry. A late storage error can follow publication. Reopen and reconcile before any retry. The host must independently verify current evidence and authorization at execution. Historical permissions and receipt text cannot activate a specialist.
