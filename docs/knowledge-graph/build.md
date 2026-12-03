# Build and validation

This page describes how the model and live Synapse data become a validated merged graph. The [kg-pipeline README](https://github.com/mc2-center/data-models/blob/main/kg-pipeline/README.md) has the full flag reference.

## The stage pipeline

![Six build steps in a row: 2 Extract, 3 Harmonize, 4 Build triples, 5 Validate, Link, merge and check, and Publish.](../assets/knowledge-graph/kg-build-pipeline.png)

The Stage numbers are the numbers in the kg-pipeline README. The README gives no number to the optional stages or to the merge. You must run the merge before you publish.

| Stage | Make target | Script | Input | Output |
|---|---|---|---|---|
| 0 | `make mc2-model-linkml` | `scripts/vendor/csv_to_linkml.py` + `scripts/resolve_prefixes.py` | `mc2.model.csv`, `modules/mapping.yaml` | `schema/mc2_model.linkml.yaml` |
| 0 and 1 | `make schema` | `linkml generate owl` | Both LinkML schemas | `schema/mc2_model.ttl`, `schema/cckp_portal.ttl` |
| 2 | `make extract` | `scripts/extract_cckp_tables.py` | Synapse: 5 CCKP View tables | `data/raw/*.csv`, `data_sources.yaml` |
| 3 | `make harmonize` | `scripts/harmonize.py` | `data/raw/*.csv`, CVs from this repo | `data/harmonized/*_harmonized.csv`, `mappings/sssom/*.sssom.tsv` |
| 4 | `make triples` | `scripts/build_triples.py` | Harmonized CSVs, schema TTLs | `data/rdf/{Class}.ttl`, merged into `cckp_kg.ttl` |
| 5 | `make validate` | `scripts/validate_graph.py` | `data/harmonized/unmapped_terms.csv`, `data/rdf/*.ttl` | Pass or fail result (see Validation below) |
| Optional | `make triples-datacatalog` | `scripts/build_datacatalog_triples.py` | Native Synapse Dataset annotations | `data/rdf/DataCatalog.ttl` |
| Optional | `make link-scdm` | `scripts/link_scdm.py` | Reviewed crosswalk rows | `data/rdf/scdm_links.ttl` |
| Optional | `make link-ontology-crosswalk` | `scripts/link_ontology_crosswalk.py` | Reviewed ontology-crosswalk rows | `data/rdf/ontology_crosswalk_links.ttl` |
| Merge | `make full-kg` | `scripts/merge_ttl.py` | All of the above | `data/rdf/cckp_kg_full.ttl` |
| 6 | `make manifest` | `scripts/build_manifest.py` | The merged graph, git metadata | `data/rdf/manifest.ttl` |

`make full-kg` rebuilds every input into a separate output file. It does not change `cckp_kg.ttl` in place. See "Consuming the graph" in the kg-pipeline README.

## Harmonization and SSSOM

The command `make harmonize` resolves every CV-backed portal value against the vocabulary that the value maps to. Nonpreferred terms count as aliases.

| Report | Meaning |
|---|---|
| `unmapped_terms.csv` | A value that matched nothing. It passes through unresolved and is never dropped |
| `malformed_cv_terms.csv` | The identifier or URL of a CV row is not valid. The pipeline treats it as no mapping |
| `mappings/sssom/{enum}.sssom.tsv` | Every value that resolved. A person can review this file |

Each pass writes its own SSSOM files, so no pass overwrites another. The passes are the portal, the DataCatalog and the private assay-metadata layer.

The coverage gate compares the unmapped-value count of each field with a committed baseline. It fails only if a count grows. Use `make update-coverage-baseline` to move the baseline forward after an intended change.

## Suggest-mappings and crosswalks (human review, never auto-applied)

The command `make suggest-mappings` turns unresolved values into a worklist for review. Each item is a curation gap, a likely typo, or a candidate term from an external registry. The command never edits a CV file directly.

The commands `make crosswalk-ontology` and `make crosswalk-scdm` propose a second kind of crosswalk. These crosswalks map the CVs of this pipeline to the ontologies that sagebrain-model and SCDM use for the same concepts. The kg-pipeline README has details.

| Crosswalk | Target |
|---|---|
| `consortium_to_scdm_program.tsv` | `sagecdm:Program` |
| Ontology crosswalks (MONDO and UBERON) | `link_ontology_crosswalk.py` |
| `institution_to_scdm_organization.tsv` | `sagecdm:Organization` |
| `investigatorRef`/`contributorRef` Person stubs | `sagecdm:Person` |

The [Overview](index.md#4-last-verified-build-2026-09-29) status table gives the review gate and the status of each crosswalk.

Each gated crosswalk has a `reviewed` column. The default is false. Only a row with `reviewed=true` becomes an edge. The gate survives regeneration of the crosswalk.

## Validation

The script `scripts/validate_graph.py` runs these checks. You can run each check alone:

| Check | Catches | Severity |
|---|---|---|
| `--parse-only` | RDF syntax errors | Fails the build |
| `--coverage` | A coverage gate failure (see Harmonization and SSSOM) | Fails the build |
| `--shacl` structural shapes (`sh:class` join targets, external-IRI patterns) | A join that lands on the wrong class, a malformed DOI or PubMed IRI | Fails the build |
| `--shacl` literal data-quality shapes | A field value that does not fit its expected shape | Printed only |
| `--queries` sanity checks (`queries/*.rq`) | Core classes present, dual-typing consistency, merged-node conflicts | Fails the build if not met |

SHACL validation runs without RDFS or OWL inference. This matches the configuration of sagebrain-model. Inference would add the type that a class-membership check looks for, so the check could never fail.

The files `queries/*.rq` are the pass/fail checks. The files `queries/examples/*.rq` are a separate cookbook with no pass/fail result. See [Querying the graph](querying.md).

## Tests

The directory `kg-pipeline/test/` holds a pytest suite (`make test`). It uses small, hand-made fixtures. It needs no live Synapse access.
