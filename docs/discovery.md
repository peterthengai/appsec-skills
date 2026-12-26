# Local discovery

[A03](../skills/appsec-discover/SKILL.md) turns a pending [A01 handoff](coordinator.md) into a cited map in one new [assessment revision](assessment-history.md). The method is host-neutral. The executable adapter supports only the public synthetic invoice exercise. It reads selected retained snapshots as data and never loads application code.

## Run both cases

From the checkout root use Python 3.10+, jsonschema 4.x and a local POSIX temporary directory outside the checkout. These callbacks simulate a trusted host only for the disposable examples.

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluations.coordinator.fixture import request, state
from evaluations.discovery.fixture import authorize, grant
from evaluations.records.fixture import invoice
from utilities.coordinator import coordinate
from utilities.discovery import discover
from utilities.records import append, read

for sources in (["S1", "S2"], ["S1", "S2", "S3"]):
    with TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        first = append(root, *invoice())
        selection = request(first.parent_ref)
        selection["sources"] = sources
        plan = coordinate(root, selection, grant(), state=state, authorize=authorize)
        selection["base"] = plan["checkpoint"]
        result = discover(root, selection, grant(), state=state, authorize=authorize)
        assert result["checkpoint"] == read(root).parent_ref
        print(result["status"], result["map"]["flows"], result["map"]["gaps"])
```

The first case maps a documented interaction. The second adds separate observations from the selected controller excerpt. A request for a decision leaves the shared service's actual policy unknown. Neither case observes execution or deployment.

## Authority and recovery

The host calls `discover(root, request, grant, *, state, authorize)` with the [version 1 request](../schemas/review-request.schema.json). Pin the **planning checkpoint** as the base. Confirm the same identity, scope, grant ID, ordered selection, current source revisions and digests. Supply current remaining limits within those recorded at planning. A changed binding requires reconciliation and fresh planning. A receipt is historical data.

- The trusted host separately approves `read-history`, `checkpoint` and `discover`. History verification covers all retained bytes. Authority to interpret selected material and persist the structured projection requires the discovery approval and A13 **read and record** permission for each source across all four layers. The planning-only fixture grants reads alone.
- The specialist checks the complete batch and rechecks each read. Reconfirm authority before staging and publication. The host maintains cumulative limits across sessions, accounting separately for history I/O and any interrupted attempt. Source usage counts the selected snapshot bytes passed to the mapper. No model is invoked.
- An explicit refusal can be checkpointed without running discovery. A rejected grant produces no map. A stale or invalid handoff, lost host authority or denied workspace operation raises a sanitized diagnostic. Reopen after any uncertain write. Never retry a declined stage automatically.
- The reference adapter accepts the invoice API scope with the shared policy and deployment excluded. It recognizes an ownership requirement, directed diagram paths, optional owner declarations such as “Invoice API is owned by O1.” and a small controller pseudocode grammar. Inputs over 4096 bytes or outside that vocabulary stay unmapped. The [adapter](../utilities/discovery/invoice.py) has no general source parser. Its interface boundaries are interpretations for this exercise.

## Record format

The assessment extension `appsec-discover-rN` records the adapter and skill versions, base, scope, exclusions, grant, limits, requested source IDs, pinned inputs, usage, status, reason, blockers, next action and map. The return value adds the new checkpoint. Preserve existing evidence and references. Treat the map as a historical projection tied to its own revision. Revalidate the inputs before reusing it.

| Map field | Interpretation |
| --- | --- |
| `actors`, `assets`, `components` | Stable IDs and cited evidence. Components include scope, technical owner and all documented owner assignments. Missing or conflicting owners remain null. |
| `ownership` | Required actor-to-asset relationship. It does not establish implementation. |
| `flows` | Directed source, destination, action and inferred interface boundary. Each row identifies design or pseudocode and its evidence ID. |
| `covered`, `gaps` | Mapped evidence IDs and unresolved subjects with reasons. Only selected inputs can support map entries. |

A completed stage maps every selected input and at least one flow. It queues question review. A partial result preserves usable observations and requests gap resolution. A budget block leaves the selection intact. A decline stops the stage. None of these statuses finalizes an assessment or activates the next skill.

Run `python -B -m unittest discover -s evaluations/discovery -v` for the [offline checks](../evaluations/discovery/test_discovery.py).
