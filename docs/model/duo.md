# Data Use Codes (DUO)

MC<sup>2</sup> Center uses the [Data Use Ontology (DUO)](https://github.com/EBISPOT/DUO) to record the consent permissions and use restrictions that apply to data and materials. DUO terms are defined once, in the shared vocabulary (`modules/shared/annotationProperty.csv` and `modules/shared/duo.csv`). Full definitions for every term are on the [Shared Standard Terms page](../valid_values/shared.md#attribute-data-use-codes).

Which attribute records DUO codes depends on the template:

| Template | Attribute | Controlled list and companion fields? |
|---|---|---|
| Study | `Data Use Codes` | Yes |
| DataDSP | `DSP Data Use Codes` | Yes |
| File View and the file-level assay templates (Imaging, Sequencing, NanoString GeoMx, Visium) | `File Data Use Codes` | No |
| Dataset View | `Dataset Data Use Codes` | No |
| DataCatalog | `dataCatalogDataUseModifiers` | No |

All five are string-list attributes. You can enter more than one value. Most values are real DUO term CURIEs (e.g. `DUO:0000006`, `DUO:0000021`), plus a `Pending Annotation` placeholder for records that have not yet been reviewed for data use restrictions. The Dataset View and DataCatalog attributes have no controlled list, so they never add companion fields; each value must still look like a DUO code (`DUO:0000042`, `DUOPlus3`) or be `Pending Annotation`.

## DUOPlus terms: Sage Bionetworks extensions to DUO

DUO does not have terms for a few governance concepts this model needs to track (deidentification method, data tier, license, etc.), so Sage Bionetworks defined seven extension terms, `DUOPlus1` through `DUOPlus7`, that this model uses alongside the real DUO terms:

| DUOPlus Term | Governance Concept | Companion Field |
|---|---|---|
| DUOPlus1 | Source geography | `sourceGeography` |
| DUOPlus2 | Study population | `populationType` |
| DUOPlus3 | Data deidentification | `deidentificationType` |
| DUOPlus4 | Data permission | `dataPermission` |
| DUOPlus5 | Data tier | `dataTier` |
| DUOPlus6 | License | `License` |
| DUOPlus7 | Attribution | `attribution` |

## How conditionally required fields are surfaced

Most DUO terms (e.g. `DUO:0000042`/General Research Use, `DUO:0000006`/Health or Medical or Biomedical Research) are self-contained labels — selecting one doesn't require anything else. A subset of terms, however, indicate that additional detail must be provided alongside the code. For these terms, the model links the code to a **companion field**: a separate attribute where the contributor records that detail. In the templates whose DUO attribute uses the controlled list (see the table above), selecting the code makes its companion field conditionally required; all other companion fields remain optional.

This conditional relationship is declared directly in `modules/shared/annotationProperty.csv`: each of these DUO/DUOPlus terms also appears there as its own `Attribute` row, and that row's `DependsOn` column names the companion field it requires. When the model is compiled to JSON Schema, each of these rows becomes an `if`/`then` rule on the DUO attribute — e.g. `DataUseCodes` containing `DUO:0000026` requires `UserSpecificRestriction` to be filled in. `json_schemas/Study.json` has 14 such rules, one for each term below except `DUOPlus6`: Study always includes `License`, so it needs no rule.

| DUO Term | Meaning | Companion Field (conditionally required) |
|---|---|---|
| DUO:0000007 | Disease-specific research | `diseaseSpecificResearch` (MONDO ID) |
| DUO:0000012 | Research-specific restrictions | `researchSpecificRestrictions` |
| DUO:0000020 | Collaboration required | `collaborationRequired` (PI contact email) |
| DUO:0000022 | Geographical restriction | `geographicalRestriction` (country code) |
| DUO:0000024 | Publication moratorium | `publicationMoratorium` (end date) |
| DUO:0000025 | Time limit on use | `timeLimitOnUse` (number of months) |
| DUO:0000026 | User-specific restriction | `userSpecificRestriction` |
| DUO:0000028 | Institution-specific restriction | `institutionSpecificRestriction` (ROR ID) |
| DUOPlus1–DUOPlus7 | Sage Bionetworks DUOPlus governance extensions (see table above) | `sourceGeography`, `populationType`, `deidentificationType`, `dataPermission`, `dataTier`, `License`, `attribution` |

For example, a Study entry with `Data Use Codes` set to `DUO:0000024, DUO:0000022` must also provide values for `publicationMoratorium` (the moratorium end date) and `geographicalRestriction` (the applicable country code(s)) — but can leave every other companion field blank, since none of the other DUO/DUOPlus terms were selected.
