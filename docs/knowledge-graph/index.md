# Knowledge graph: Overview

The Cancer Complexity Knowledge Portal lists datasets, publications, tools, grants and educational resources as five separate tables. Some questions need more than one table. Examples are which tools were used on datasets about a given disease, and what a consortium's funding produced. Today a person must join those tables by hand. This pipeline builds the same information into one graph. A single query can then answer such a question.

![Four layers feed the SageBrain S3 bucket: schema, portal graph, enrichment and federation. A private assay-metadata layer sits alongside.](../assets/knowledge-graph/kg-layers.png)

## 1. What the graph is for

The graph links each portal value to a real scientific term where one exists. It also links related records. For example, it links a dataset to its funding grant, and a publication to the dataset that it describes. The graph never guesses. A value with no match stays as plain text.

Most links come from matching values. The Program links and the ontology crosswalks into the public graph wait for a person to review them. The ontology crosswalks map to MONDO and UBERON. The private assay-metadata layer links to sagebrain-model automatically. It uses an exact label match only.

What the graph does not do:

| The graph does not | Because |
|---|---|
| Force a match for every value | An unmatched value stays as plain text, not a guess |
| Apply a public-graph crosswalk on its own | Program and ontology-crosswalk rows wait for review (see Federation) |
| Assert the access-control graph's own facts | That graph owns those facts. This graph only shares an identifier with it |
| Extract the portal's own Person table | Not pulled in yet. Investigators and contributors become provisional stubs instead |
| Mix in the private assay-metadata layer | It is built and published separately |

## 2. Where it sits

![A flow from Synapse and this repo's model, through the pipeline, to the published graph and its federation targets.](../assets/knowledge-graph/kg-architecture.png)

| Part | Role |
|---|---|
| Synapse | The source: portal tables, dataset annotations and file-level annotations |
| This repo's model | Supplies the vocabulary the graph resolves values against |
| The pipeline | Builds, checks and publishes the graph (see Build and validation) |
| The published graph | Available from Synapse and from the SageBrain Neptune store |
| Federation targets | Links to the Sage Common Data Model and to ontology crosswalks (see Federation) |
| The private assay-metadata layer | A separate, access-controlled graph of file-level facts |
| The access-control graph | A sibling system. It shares only an identifier with this graph |

## 3. The layers

The graph has four layers:

- A schema.
- One record for each portal row.
- Enrichment, which adds real terms and a second type.
- Federation links to sibling systems.

A separate, private assay-metadata layer covers file-level facts. Details are in Model and identifiers and Build and validation.

## 4. Last verified build

The last verified build ran on 2026-09-29.

| | |
|---|---|
| Rows extracted | 1141 datasets, 4773 publications, 349 tools (331 nodes), 160 grants, 10 resources, 966 catalog rows |
| Graph size | 304,989 triples in the public portal graph. 337,917 triples after federation is added |
| Deposited to the SageBrain S3 bucket | 360,370 distinct triples |

| Part | Status |
|---|---|
| Portal graph, validation and query checks | Operational. All checks pass on the live build |
| Organization links to the Sage Common Data Model | Operational. Minted automatically from each institution's registry id |
| Person stubs (investigators and contributors) | Not gated. Flagged `cckp:provisional true` instead of resolved |
| Program links | Operational. All 11 consortium rows are reviewed, so 11 Program nodes exist. A new row starts as not reviewed |
| Ontology crosswalks, public graph | Built and tested. No rows are reviewed yet, so no links exist (0 edges) |
| Ontology crosswalks, private assay-metadata layer | Operational. Applies automatically on an exact label match (`confidence: high`) |
| Private assay-metadata layer | Implemented. Published only to an access-restricted location |
| Deposit to the SageBrain S3 bucket | Operational. Latest deposit 2026-09-29 |

## Where to look next

| For | See |
|---|---|
| Schemas, identifiers, and a worked example | [Model and identifiers](model.md) |
| The build pipeline and validation | [Build and validation](build.md) |
| Publishing and the deposit guards | [Publishing and deposit](publishing.md) |
| A query cookbook | [Querying the graph](querying.md) |
| Federation with sibling systems | [Federation and sagebrain-model](federation.md) |
| The full command reference | [the kg-pipeline README](https://github.com/mc2-center/data-models/blob/main/kg-pipeline/README.md) |
| Design rationale and scope limits | [the architecture decisions plan](https://github.com/mc2-center/data-models/blob/main/plans/kg_pipeline_architecture_decisions.md) |
| The data model itself | [Home](../index.md) and the Data Models section |
