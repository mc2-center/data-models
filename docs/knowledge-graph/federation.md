# Federation and sagebrain-model

kg-pipeline links to two sibling repositories for two different reasons. [Build and validation](build.md) describes how the SCDM and ontology-crosswalk layers are built. The [Overview](index.md#4-last-verified-build-2026-09-29) status table gives the review gate and status of each link.

| Partner | Kind | What kg-pipeline links to it |
|---|---|---|
| Sage Common Data Model (SCDM) | Sibling schema, cross-portal Organization/Program/Person | `institutionRef`/`consortiumRef`/`investigatorRef`/`contributorRef` edges |
| Ontology crosswalks (MONDO and UBERON) | Ontology anchoring for sagebrain-model | Ontology-crosswalk federation edges |
| sagebrain-model | Sibling domain ontology | The private assay-metadata layer only (see below) |
| governanceDUO | Sibling access-control graph | Nothing asserted directly (see "The D9 join" below) |

## The private assay-metadata layer

The 5 portal classes of kg-pipeline have no direct entity overlap with sagebrain-model. The overlap is in the private assay-metadata layer.

A separate pipeline stage extracts access-controlled annotations for each file. It links them into the classes of sagebrain-model. It reuses the vocabulary that sagebrain-model declares and does not invent new predicates.

The stage applies the ontology crosswalks automatically when the `confidence` of a row is `high`. This means an exact label match. A person does not review these rows. The Program links and the public ontology-crosswalk links need review. The stage publishes only to a private staging folder (see [Publishing and deposit](publishing.md)).

## The D9 join with governanceDUO

governanceDUO is a sibling *access-control* graph. It records who may access what, and under which conditions. It owns the `gov:` namespace and its own closed `gov:SynapseEntity` shape. This shape needs Synapse ACL metadata, and this pipeline does not have that metadata.

![The shared syn: IRI joins a cckp:Dataset node and the closed gov:SynapseEntity shape of governanceDUO in the same Neptune store. The two nodes share no rdf:type.](../assets/knowledge-graph/kg-federation.png)

kg-pipeline **does not assert `gov:SynapseEntity`**, although both graphs are in the same Neptune store. An assertion would fail the closed shape of governanceDUO. It would also duplicate a fact that governanceDUO already owns. See [the D9 alignment plan](https://github.com/mc2-center/data-models/blob/main/plans/kg_pipeline_sagebrain_alignment.md).

The join works without it. The Synapse IRI of this pipeline has the same base as the IRIs of governanceDUO and sagebrain-model. A shared id needs no shared type.

## Where to look next

| For | See |
|---|---|
| The SCDM federation design | [scdm_alignment.md](https://github.com/mc2-center/data-models/blob/main/plans/scdm_alignment.md) |
| The design for promoting the ontology crosswalks | [mondo_uberon_federation_promotion.md](https://github.com/mc2-center/data-models/blob/main/plans/mondo_uberon_federation_promotion.md) |
| Why kg-pipeline does not assert `gov:SynapseEntity` | [kg_pipeline_sagebrain_alignment.md](https://github.com/mc2-center/data-models/blob/main/plans/kg_pipeline_sagebrain_alignment.md) |
