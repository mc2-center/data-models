# CCKP Data Model 14.1.4

This is a **patch release** on top of 14.1.3. It makes two changes. See `release_14.1.3_notes.md` for the 14.1.3 changes.

## Three new institutions

- Three institutions are added to `modules/institution/institution_name.csv`, `institution_alias.csv` and `institution_id.csv`. Each row uses the institution's ROR identifier, like the other rows.

| Institution Name | Institution Alias | Institution_id | ROR |
|---|---|---|---|
| Case Western Reserve University | CWRU | org.case-western-reserve-university | 051fd9666 |
| Sanford Research | Sanford | org.sanford-research | 00sfn8y78 |
| University of Rochester | URochester | org.university-of-rochester | 022kthw22 |

- **Why:** they are the institutions of three new grants in the 2026 grant curation round (data-models #238): CA304453 (Case Western Reserve University), CA291976 (Sanford Research) and CA313692 (University of Rochester). The admin GrantView RecordSet already holds these rows. They fail validation against 14.1.3 until this release is registered and bound.
- The new values are valid for `Grant Institution Name`, `Grant Institution Alias` and `Institution_id`.

## Duplicate Visium File Type rows removed

- `modules/visiumRNALevel3/visiumFileType.csv` listed `json scale factors` and `probe dataset csv` twice. The two duplicate rows are removed. The rows were identical, so no value or description changes.

## Regenerated files

- `mc2.model.csv`, `mc2.model.jsonld`, `all_valid_values.csv`, and the JSON Schemas that have the changed enums (`GrantView.json`, `Institution.json`).
- `kg-pipeline/schema/mc2_model.linkml.yaml` (only the three institution enums), `mc2_model.ttl` (the large diff is mostly reordering; the graph gains 48 triples and loses none) and the ROR count in `mc2_model_prefixes_report.md`.
- `cckp_portal.ttl` is not changed.

## Not in this release

- Regenerating the LinkML schema from `main` also changes 10 Assay terms (descriptions or ontology identifiers), because the committed LinkML schema does not match `modules/shared/assay.csv`. This release keeps only the institution changes in the kg-pipeline files. The Assay differences are left for a separate review.
- The JSON Schema generator also rewrites the DUO enums in `DataDSP.json` and `Study.json`. Those two files are not regenerated in this release because their attributes are not changed.
