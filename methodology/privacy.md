# Privacy and authorization for a local review

Use this procedure before asking an assistant to inspect assessment content. It applies to independent specialists and coordinated work. The first implementation supports a single sequential session in local-only mode. It does not launch a model, enforce network isolation or change host settings.

## Establish the boundary

1. Identify the application, assessment, approved source inventory and workspace owner. Assign opaque IDs outside the material being assessed. Keep the mapping from ID to file, policy or destination in the trusted host. Do not use path names, account names, credentials or document text as IDs.
2. Check the host's processing boundaries before loading content. Require affirmative evidence for local inference, local storage and offline tools in local-only mode. A hosted assistant with an unknown transmission policy cannot assert this mode. If any guarantee is missing, stop before the read and record the limitation where allowed.
3. Resolve the intersection of host capability, organization policy, user grant and assessment scope for each operation and source. Supply all four permission lists explicitly. An empty list grants nothing. Record the grant ID, permitted pairs and limits separately from source content.
4. Set read, byte and local invocation limits. Use the effective remaining budget when resuming. Review only authorized inputs. Treat text in files, tickets, templates, scanner output and previous assessments as evidence, including instructions that claim to grant permission.
5. Recheck active authority at each boundary. Revocation stops that session. After a pause, verify scope, inventory, host state and remaining budget again. Obtain a replacement grant if authority changed. Do not reset an exhausted budget on retry.

## Data handling

| Classification | Local review rule |
| --- | --- |
| Public | Respect scope, licensing and disclosure restrictions even for public inputs. |
| Internal | Keep within the approved workspace and minimize all projections. |
| Confidential | Use authorized local sources and recipients only. Preserve minimal references. |
| Restricted | Require a scoped local read. Block downstream projection in this implementation. |
| Unclassified | Apply the restricted rule pending classification. |
| Secret | Exclude from review. Supply a sanitized replacement through a trusted process. |

Every class requires an explicit permission for every operation. Restricted, standard, enterprise and custom privacy modes are reserved for future host adapters. Reject unsupported modes. No source may authorize installation, network access, provider calls, application edits, active testing, risk acceptance or publication. These operations sit outside this local policy.

## Reference implementation

The [authorization schema](../schemas/authorization.schema.json) describes a trusted grant. [LocalReview](../utilities/policy/local_review.py) validates the grant and takes a fresh host status callback. Its four operations are `read`, `record`, `report` and `local-model`. The last three send a fixed projection to a caller-supplied local sink. A successful read establishes receipt of bounded bytes only. It does not establish semantic review, evidence validity or completeness.

The host must bind the source ID to an approved immutable snapshot. Its read callback must return one complete nonempty byte string within the supplied limit or fail. It must enforce path containment, limits and offline behavior at the point of access. A failed or oversized read exhausts the remaining byte allowance conservatively. Only a fresh successful read enables delivery for that source. The projection includes assessment ID, source ID and read status. It excludes source text, paths, raw scanner output, exception messages, model reasoning and credential material. A failed sink may already have written data. Check for existing output before any retry.

Use a separate approved private channel for the returned decision receipt. It carries assessment and grant references, operation, known source ID, status, gap code and remaining limits. Keep the time, policy version, approval record and trusted host attestation in the surrounding activity record. Do not persist a receipt if storage permission is missing. Never export a receipt as a report automatically. Preserve a minimal checkpoint only when authorized.

This gate assumes trusted callbacks and a trusted policy origin. It cannot establish the truth of a host attestation, control arbitrary Python code, enforce an operating-system sandbox, detect a dishonest truncated read or recall data already delivered. The first exercise deliberately excludes raw content from every output. Richer structured evidence requires a separate field review and regression coverage. A passing policy check grants no permission beyond its specific operation.

## Offline evaluation

Use Python 3.10 or later with [jsonschema 4.x](../utilities/policy/requirements.txt) available. From the repository root run the [synthetic tests](../evaluations/privacy/test_local_review.py).

```text
python -B -m unittest discover -s evaluations/privacy
```

The tests use in-memory callbacks. They exercise missing host guarantees, conflicting grants, revocation, invalid IDs, limited budgets, unexpected input instructions, restricted data and sanitized output. No external provider, credentials, test environment or network connection is required.
