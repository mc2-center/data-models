# Publishing and deposit

This page describes where a built graph goes after [Build and validation](build.md), and what the manifest records.

## Publish paths

| Make target | Destination | Contents |
|---|---|---|
| `make publish-portal-kg` | Public Synapse staging folder (`syn76958235`) | `data/{raw,harmonized,rdf}/` only, never `data/mc2_assay/`. Each run makes new versions |
| `make deploy-kg` | Synapse distribution folder (`syn77443315`) | Only `cckp_kg_full.ttl` + `manifest.ttl`. Other systems pull from this path |
| `make upload-sagebrain-s3` | SageBrain S3 bucket, date-partitioned | `schema/*.ttl` + `cckp_kg_full.ttl` + `manifest.ttl` |
| `make publish-mc2-assay` | Access-controlled staging folder (`syn76957723`) | The private assay-metadata tree |

The command `make upload-sagebrain-s3` has no CI. It uses the AWS credentials that the shell already has. The option `--dry-run` copies the same layout to a local folder. It needs no bucket and no credentials.

The command `make publish-mc2-assay` refuses to upload if the effective ACL of the target grants PUBLIC or AUTHENTICATED_USERS read or download access.

## The manifest

The script `scripts/build_manifest.py` writes `manifest.ttl`. This file is a small PROV/VOID statement about one build. It follows the manifest convention of nf-osi/kg-pipeline. The same downstream Neptune loader can therefore read the manifest of either pipeline.

| Field | Meaning | Present in |
|---|---|---|
| `prov:Activity`/`void:Dataset` subject | One node per build, keyed by git commit | Every manifest |
| `prov:generatedAtTime` | When the build ran | Every manifest |
| `prov:used` | The source commit | Every manifest |
| `cckp:portal`, `cckp:gitCommit`, `cckp:gitRef` | Build metadata | Every manifest |
| `void:dataDump` | Where the build was published | Every manifest |
| `void:triples` | Distinct triple count across the deposited files | SageBrain deposit only |
| `cckp:snapshotDate` | The date partition this snapshot landed in | SageBrain deposit only |
| `cckp:depositedAtTime` | When the deposit ran | SageBrain deposit only |

Some manifest fields of nf-osi/kg-pipeline are absent here. Examples are a CI run id and the name of the person who started the run. The deposit of this pipeline is a local script run, not a CI job. No such run exists to name. A made-up run would be a false provenance claim.

## Deposit guards

The deposit script runs three checks before anything reaches Neptune. The table below lists the checks.

![Six deposit steps in a row: date check, triple count, sync, load-path check, manifest upload, and Neptune store load.](../assets/knowledge-graph/kg-deposit-sequence.png)

| Guard | Checks | Bypass |
|---|---|---|
| Date must be free | The date partition is not already in use | `--allow-overwrite` |
| No empty files | Every file to deposit parses to at least one triple | None |
| Load path is clean | Every uploaded key ends with `.ttl`. The key set matches the staged files exactly | None |

The sync runs between the triple count and the load-path check. It replaces the whole date prefix. A second deposit on the same date therefore replaces the first deposit completely.

The script uploads `manifest.ttl` last, and only after the load-path check passes. The Neptune loader uses this file as its trigger.
