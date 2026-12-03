import html
import json
import os
import re
from os.path import getsize, isfile, join

import pandas as pd
import yaml
from mkdocs.plugins import event_priority

# --- Configuration ---

# Data models to display on the documentation site: filename -> page title
DATA_MODELS = {
    "dataset": "Dataset",
    "dataCatalog": "Data Catalog",
    "sharingPlans": "Dataset Sharing Plan",
    "education": "Education Resource",
    "file": "File",
    "grant": "Grant",
    "person": "Person",
    "publication": "Publication",
    "study": "Study",
    "tool": "Tool",
    "biospecimen": "Biospecimen",
    "individual": "Individual",
    "model": "Model",
    "imagingChannel": "Imaging Channel",
    "imagingLevel1": "Imaging Level 1",
    "imagingLevel2": "Imaging Level 2",
    "imagingLevel3Image": "Imaging Level 3 (Image)",
    "imagingLevel3Segments": "Imaging Level 3 (Segments)",
    "imagingLevel4": "Imaging Level 4",
    "geomxAux": "NanoString GeoMx Auxiliary Files",
    "geomxImaging": "NanoString GeoMx Imaging",
    "geomxLevel1": "NanoString GeoMx Level 1",
    "geomxLevel2": "NanoString GeoMx Level 2",
    "geomxLevel3": "NanoString GeoMx Level 3",
    "geomxRoi": "NanoString GeoMx ROI Segment Annotation",
    "sequencingLevel1": "Sequencing Level 1",
    "sequencingLevel2": "Sequencing Level 2",
    "sequencingLevel3": "Sequencing Level 3",
    "sequencingRNALevel1": "Sequencing RNA Level 1",
    "visiumRNAAux": "Visium Auxiliary Files",
    "visiumRNALevel1": "Visium RNA Level 1",
    "visiumRNALevel2": "Visium RNA Level 2",
    "visiumRNALevel3": "Visium RNA Level 3",
    "visiumRNALevel4": "Visium RNA Level 4",
}

# Each model's exported JSON Schema is the authoritative list of which
# attributes actually belong to its manifest (resolved from DependsOn when
# the schema was generated) - map module folder -> json_schemas/<name>.json.
# Only listed where it differs from the module folder name itself.
SCHEMA_COMPONENT = {
    "dataset": "DatasetView",
    "sharingPlans": "DataDSP",
    "education": "EducationalResource",
    "file": "FileView",
    "grant": "GrantView",
    "person": "PersonView",
    "publication": "PublicationView",
    "tool": "ToolView",
    "geomxAux": "NanoStringGeoMxAuxiliaryFiles",
    "geomxImaging": "NanoStringGeoMxDSPImaging",
    "geomxLevel1": "NanoStringGeoMxDSPLevel1",
    "geomxLevel2": "NanoStringGeoMxDSPLevel2",
    "geomxLevel3": "NanoStringGeoMxDSPLevel3",
    "geomxRoi": "NanoStringGeoMXROISegmentAnnotation",
    "visiumRNAAux": "VisiumAuxiliaryFiles",
}

# Columns to render for the full field reference tables.
COLS_TO_RENDER = [
    "Attribute",
    "Description",
    "Required",
    "Column Type",
    "Format",
    "Regex Pattern",
    "Standard Terms",
    "CDE",
    "Examples",
]

MAPPING_FILENAME = "mapping.yaml"
NAVIGATION_FILENAME = "nav.yml"
MODEL_CSV_FILENAME = "mc2.model.csv"
SCHEMA_DIR = "json_schemas"
ANNOTATIONS_FILENAME = "annotationProperty.csv"
EXAMPLE_FILENAME = "exampleColumn.csv"
REFERENCE_FILENAME = "reference.csv"
NO_DESCRIPTION_PLACEHOLDER = "No description provided"
NO_ONTOLOGY_PLACEHOLDER = "Not available"

# table-reader's `data_path` is "modules" (mkdocs.yml), so cleaned CV copies
# live under modules/ too - a single cache dir, keyed by source path, since
# one CV file (e.g. shared/tumorType.csv) commonly backs several models'
# valid-values pages and shouldn't be rewritten once per model.
VALID_VALUES_CACHE_DIR = join("modules", ".valid_values_cache")

# DUO terms (duo.csv) that need a companion field, merged into one table for
# docs/model/duo.md. Written to the cache dir above.
SHARED_MODULE = "shared"
DUO_FILENAME = "duo.csv"
DUO_COMPANIONS_FILENAME = "duo_companions.csv"
DUO_TERM_RE = re.compile(r"^(DUO:|DUOPlus)(\d+)$")

# Placeholders for docs/model/<page>.md, expanded by on_page_markdown().
TEMPLATE_LINK_PLACEHOLDER = "<!-- template-link -->"
FULL_REFERENCE_PLACEHOLDER = "<!-- full-reference -->"
TEMPLATES_DIR = "templates"
TEMPLATE_URL = "https://github.com/mc2-center/data-models/raw/main/templates"
# Model pages whose file name differs from their DATA_MODELS key.
PAGE_TO_MODEL = {"DataDSP": "sharingPlans"}


# --- Helper Functions ---
def _create_markdown_link(attribute: str, model: str, text: str = None) -> str:
    """Create markdown link to list of valid values for the given attribute."""
    link_prefix = f"../valid_values/{model}.md#attribute"
    slug = attribute.lower().replace(" ", "-")
    return f"[{text or attribute}]({link_prefix}-{slug})"


def _format_technical_column(col: pd.Series, escape_backslashes: bool = False) -> pd.Series:
    """Format a technical metadata column, replacing empty strings with '_None_'."""
    if escape_backslashes:
        col = col.str.replace(r"\\", r"\\\\", regex=True)
    return col.replace("", "_None_")


CDE_TAG_RE = re.compile(r"^(CDE|CRDC_CDE):(\S+)$")

# The only verified-working public endpoint for a caDSR CDE record - see
# plans/crdc_cde_integration.md: the friendlier-looking "Deep Link" caDSR UI
# pattern was tested there and found broken (always redirects to a generic
# landing page). This REST endpoint returns raw XML/JSON, not a formatted
# page, but it's real and resolvable - confirmed live against known-good
# CDE ids (88, 12445832). Both CDE: and CRDC_CDE: tags share the same caDSR
# public-id numbering, so one template covers both.
CADSR_DATAELEMENT_URL = "https://cadsrapi.cancer.gov/rad/NCIAPI.v1_0:NciApiRad/DataElement"


def _extract_cde_tags(properties: str) -> str:
    """Pull just the CDE:/CRDC_CDE: caDSR mappings out of a Properties cell,
    which also carries non-CDE markers (primary_key, foreign_key, DUO: CV
    codes) that don't belong in a "CDE" column, and render each as a
    markdown link to its real caDSR record (a raw-data REST response, not a
    formatted page - see CADSR_DATAELEMENT_URL)."""
    if not properties:
        return ""
    tags = [t.strip() for t in properties.split(",")]
    links = []
    for t in tags:
        m = CDE_TAG_RE.match(t)
        if m:
            links.append(f"[{t}]({CADSR_DATAELEMENT_URL}/{m.group(2)})")
    return ", ".join(links)


def _get_model_attributes(model: str) -> list:
    """Get the ordered list of attribute display names that make up a
    model's manifest.

    DependsOn (in the module's own annotationProperty.csv) is the live,
    hand-edited source of truth, but the exported JSON Schema is used to
    cross-check it, since either can drift independently: DependsOn can
    gain attributes a schema hasn't been regenerated for yet, while an
    un-regenerated schema can still list attributes since removed from
    DependsOn (e.g. Study.json still has ~15 access-requirement fields that
    were moved out to the governance model but never regenerated away).
    Attributes must appear in DependsOn; the schema, when available, is
    used to filter out anything no longer current.
    """
    annotations_file = join("modules", model, ANNOTATIONS_FILENAME)
    annotation_df = pd.read_csv(
        annotations_file, quoting=1, dtype=str, keep_default_na=False
    )
    # The manifest/root row is the one with a non-empty DependsOn - the
    # only reliable signal (it isn't always the first row, e.g. person's
    # "Person View" row, and IsTemplate isn't consistently set either,
    # e.g. visiumRNALevel1's root row).
    root = annotation_df[annotation_df["DependsOn"].str.strip() != ""].iloc[0]
    depends_on = [a.strip() for a in root["DependsOn"].split(",") if a.strip()]

    component = SCHEMA_COMPONENT.get(model, model[0].upper() + model[1:])
    schema_file = join(SCHEMA_DIR, f"{component}.json")
    if not isfile(schema_file):
        return depends_on

    with open(schema_file) as f:
        schema = json.load(f)
    schema_titles = {prop.get("title", key) for key, prop in schema["properties"].items()}
    return [a for a in depends_on if a in schema_titles]


def _load_attribute_owners() -> dict:
    """Reverse-lookup: which model's valid-values page a given attribute's
    standard-terms anchor actually lives on.

    Attributes are often shared across models via DependsOn (e.g. "File
    Assay" is used by several imaging/sequencing/spatial modules), but its
    anchor is only ever generated on the one model mapping.yaml lists it
    under.
    """
    with open(join("modules", MAPPING_FILENAME)) as f:
        mapping = yaml.safe_load(f)
    return {
        attribute["name"]: owning_model
        for owning_model, attributes in mapping.items()
        for attribute in attributes
    }


def _extra_vocab_owners() -> dict:
    """mapping.yaml top-level keys that own attributes, aren't one of the
    data-model pages in DATA_MODELS, but are still linked to from a data
    model's valid-values column (e.g. "shared" - cross-model vocab like
    Assay/Tissue/Tumor Type, referenced via DependsOn from many models but
    with no page of its own otherwise). These need a standalone valid-values
    page too, or the "View" link _create_markdown_link() builds for them
    points nowhere. A key that owns attributes but that no model page ever
    references (e.g. "consortium", "institution", "project" - each only
    self-referenced by its own non-page root manifest attribute) doesn't
    need one.

    Returns {mapping.yaml key: human-readable nav title}.
    """
    owners = _load_attribute_owners()
    referenced = set()
    for model in DATA_MODELS:
        for attribute in _get_model_attributes(model):
            owner = owners.get(attribute)
            if owner and owner not in DATA_MODELS:
                referenced.add(owner)
    return {key: key[0].upper() + key[1:] for key in referenced}


# --- Core logic functions ---
def generate_linked_table(model: str):
    """Generate CSV with linked attributes to list of valid values.

    Desired markdown look: render model reference table so that
        - it is known which attributes require valid values
        - clicking on attribute will direct to valid values table

    The attribute list comes from the model's JSON Schema (its DependsOn-
    resolved manifest), and every attribute's metadata is looked up from the
    fully collated mc2.model.csv, since attributes referenced via DependsOn
    (e.g. "Study Key") are often defined in a different module's file than
    the one requesting them.
    """
    parent = join("modules", model)
    example_file = join(parent, EXAMPLE_FILENAME)
    reference_file = join(parent, REFERENCE_FILENAME)

    model_df = (
        pd.read_csv(MODEL_CSV_FILENAME, quoting=1, dtype=str, keep_default_na=False)
        .drop_duplicates(subset="Attribute", keep="first")
        .set_index("Attribute")
    )

    table = pd.DataFrame({"Attribute": _get_model_attributes(model)})
    table = table.merge(
        model_df[["Description", "Required", "Valid Values", "columnType", "Format", "Pattern", "Properties"]],
        left_on="Attribute",
        right_index=True,
        how="left",
    ).fillna("").rename(columns={"columnType": "Column Type", "Pattern": "Regex Pattern"})

    # Normalize Required to explicit True/False (rather than blank/NaN).
    table["Required"] = table["Required"].apply(
        lambda v: "True" if str(v).strip() == "True" else "False"
    )

    # Every attribute currently has a real Description, but guard against a
    # future gap rendering as a blank cell rather than being explicit about it.
    table["Description"] = table["Description"].apply(lambda d: d.strip() or NO_DESCRIPTION_PLACEHOLDER)

    # Surface each attribute's caDSR CDE mapping(s), if any (see
    # _extract_cde_tags - Properties also carries non-CDE markers).
    table["CDE"] = table["Properties"].apply(_extract_cde_tags)

    # Add the Example column and rename it to Examples, if example data
    # exists for this model. Some newer modules don't yet have curated
    # examples, in which case the column is left blank.
    if isfile(example_file):
        examples_df = pd.read_csv(example_file, quoting=1).fillna("")
        table = table.merge(
            examples_df[["Attribute", "Example"]],
            on="Attribute",
            how="left",
        ).rename(columns={"Example": "Examples"})
    else:
        table["Examples"] = ""
    table["Examples"] = table["Examples"].fillna("")

    # If an attribute has a list of standard terms, link to its anchor on
    # whichever model's valid-values page actually owns it. An attribute can
    # have Valid Values without a mapping.yaml owner (the list is inline in
    # annotationProperty.csv rather than backed by a CV file) - there's no
    # valid-values page for those to link to, so render "None" rather than a
    # dead link.
    attribute_owners = _load_attribute_owners()
    table["Standard Terms"] = table.apply(
        lambda row: (
            _create_markdown_link(
                row["Attribute"], attribute_owners[row["Attribute"]], text="View"
            )
            if row["Attribute"] in attribute_owners
            else "None"
        ),
        axis=1,
    )

    # Fix any remaining rendering issues, then output table as CSV.
    table["Column Type"] = _format_technical_column(table["Column Type"])
    table["Format"] = _format_technical_column(table["Format"])
    table["Regex Pattern"] = _format_technical_column(table["Regex Pattern"], escape_backslashes=True)
    table[COLS_TO_RENDER].to_csv(reference_file, index=False)


def _ontology_link(row) -> str:
    """The term's Ontology Identifier as a link to its Ontology Url, the ID
    alone if it has no URL, or NO_ONTOLOGY_PLACEHOLDER if the term has no
    ontology mapping."""
    ident = (row.get("Ontology Identifier") or "").strip()
    url = (row.get("Ontology Url") or "").strip()
    if not ident:
        return NO_ONTOLOGY_PLACEHOLDER
    if not url.startswith(("http://", "https://")):
        return html.escape(ident)
    return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{html.escape(ident)}</a>'


def _cleaned_valid_values_src(valid_values_src: str) -> str:
    """Write the Standard Terms table for a CV file - Valid Value,
    Description (blank cells replaced by NO_DESCRIPTION_PLACEHOLDER) and
    Ontology (a link to the term's ontology entry, when it has one) - and
    return the path (relative to modules/,
    the table-reader plugin's data_path) to use in place of the raw source.

    Without this, a blank Description cell reaches mkdocs-table-reader-
    plugin's read_csv() with no `keep_default_na=False`, so pandas parses
    it as NaN and it renders as a literal "nan" in the built table - and
    even with that flag, blank would just render as an empty cell, not the
    explicit placeholder text the docs should show. Cached by source path
    (not per-model), since one CV file often backs several models' pages.
    """
    os.makedirs(VALID_VALUES_CACHE_DIR, exist_ok=True)
    cached_name = valid_values_src.replace("/", "__")
    cached_path = join(VALID_VALUES_CACHE_DIR, cached_name)

    df = pd.read_csv(join("modules", valid_values_src), quoting=1, dtype=str, keep_default_na=False)
    df["Description"] = df["Description"].apply(lambda d: d.strip() or NO_DESCRIPTION_PLACEHOLDER)
    # The page renders this as raw HTML (tablefmt='unsafehtml', so the
    # Ontology links below aren't escaped), so escape every cell's text here.
    out = pd.DataFrame({
        "Valid Value": df["Attribute"].map(html.escape),
        "Description": df["Description"].map(html.escape),
        "Ontology": df.apply(_ontology_link, axis=1),
    })
    out.to_csv(cached_path, index=False)

    return join(".valid_values_cache", cached_name)


def generate_valid_values_markdown(model: str):
    """Generate docs page for standard terms of the given data model.

    Some models have no attributes with a controlled list of standard terms
    (i.e. no entry in mapping.yaml). Skip writing a page for those, so they
    don't show up as an empty, un-linked orphan page in the built site.
    """
    dest_parent_dir = join("docs", "valid_values")

    with open(join("modules", MAPPING_FILENAME)) as f:
        mapping = yaml.safe_load(f)

    if not mapping.get(model):
        return

    with open(join(dest_parent_dir, f"{model}.md"), "w") as md:
        # Create a section in the docs page for each attribute that has a list
        # of standard terms.
        for attribute in mapping.get(model, {}):
            name = attribute.get("name")
            valid_values_src = _cleaned_valid_values_src(attribute.get("src"))

            md.write(f"## Attribute: `{name}`\n\n")
            # The table's scroll box (height capped to the window, so both
            # scrollbars stay reachable) comes from docs/stylesheets/extra.css.
            # 'unsafehtml' so the Ontology column's links render; every
            # cell is escaped in _cleaned_valid_values_src().
            md.write(
                "{{ read_csv('"
                + valid_values_src
                + "', keep_default_na=False, tablefmt='unsafehtml') }}\n\n\n"
            )


def _duo_sort_key(term: str) -> tuple:
    """Sort DUO terms by number first, then DUOPlus terms by number."""
    prefix, number = DUO_TERM_RE.match(term).groups()
    return (prefix != "DUO:", int(number))


def generate_duo_companions_table():
    """Write one CSV of every DUO/DUOPlus term that needs a companion field.

    A term needs a companion field when its own row in the shared
    annotationProperty.csv has a DependsOn value. Meaning comes from duo.csv
    (without its "If providing this term..." sentence, which the "What to
    enter" column replaces); What to enter is the companion attribute's
    Description in mc2.model.csv.
    """
    shared = join("modules", SHARED_MODULE)
    terms = pd.read_csv(
        join(shared, ANNOTATIONS_FILENAME), quoting=1, dtype=str, keep_default_na=False
    )
    terms = terms[terms["Attribute"].str.match(DUO_TERM_RE) & (terms["DependsOn"] != "")]
    meanings = pd.read_csv(
        join(shared, DUO_FILENAME), quoting=1, dtype=str, keep_default_na=False
    ).set_index("Attribute")["Description"]
    descriptions = (
        pd.read_csv(MODEL_CSV_FILENAME, quoting=1, dtype=str, keep_default_na=False)
        .drop_duplicates(subset="Attribute", keep="first")
        .set_index("Attribute")["Description"]
    )

    rows = []
    for term in sorted(terms["Attribute"], key=_duo_sort_key):
        companion = terms.loc[terms["Attribute"] == term, "DependsOn"].iloc[0].strip()
        rows.append({
            "Term": term,
            "Meaning": meanings[term].split(" If providing")[0].strip(),
            "Companion field": f"`{companion}`",
            "What to enter": descriptions[companion].strip(),
        })

    os.makedirs(VALID_VALUES_CACHE_DIR, exist_ok=True)
    pd.DataFrame(rows).to_csv(join(VALID_VALUES_CACHE_DIR, DUO_COMPANIONS_FILENAME), index=False)


def _template_stem(model: str) -> str:
    """The file name (without .csv) of a model's template in templates/."""
    return SCHEMA_COMPONENT.get(model, model[0].upper() + model[1:])


# --- MkDocs event hooks ---
def on_pre_build(config):
    """Pre-process docs setup for the data models of interest.

    For each model, generate:
        - a table CSV that links an attribute to its list of standard terms
        - a docs page of the aforementioned list of standard terms
    """
    for model in DATA_MODELS:
        generate_linked_table(model)
        generate_valid_values_markdown(model)

    # Cross-model vocab keys (e.g. "shared") aren't data models themselves -
    # no linked table/reference.csv, since there's no template to render one
    # for - but still need their own valid-values page, since data-model
    # pages link "View" for these attributes to it (see _extra_vocab_owners).
    for key in _extra_vocab_owners():
        generate_valid_values_markdown(key)

    generate_duo_companions_table()


@event_priority(100)  # run before table-reader, which expands read_csv
def on_page_markdown(markdown, page, config, files):
    """Expand the template-link and full-reference placeholders on model pages.

    The model comes from the page's file name (docs/model/<model>.md, see
    PAGE_TO_MODEL). The priority above makes this hook run before the
    table-reader plugin, so that plugin also expands the read_csv macro that
    this hook adds.
    """
    if TEMPLATE_LINK_PLACEHOLDER not in markdown and FULL_REFERENCE_PLACEHOLDER not in markdown:
        return markdown

    # Other pages (e.g. contributing.md) can mention the placeholders as text.
    if os.path.dirname(page.file.src_path) != "model":
        return markdown

    page_name = os.path.splitext(os.path.basename(page.file.src_path))[0]
    model = PAGE_TO_MODEL.get(page_name, page_name)
    if model not in DATA_MODELS:
        raise ValueError(f"{page.file.src_path}: placeholders are only valid on data model pages")

    if TEMPLATE_LINK_PLACEHOLDER in markdown:
        stem = _template_stem(model)
        if not isfile(join(TEMPLATES_DIR, f"{stem}.csv")):
            raise FileNotFoundError(
                f"{page.file.src_path}: template file {TEMPLATES_DIR}/{stem}.csv does not exist"
            )
        link = (
            f"Download the [{stem} CSV template]({TEMPLATE_URL}/{stem}.csv) to enter your data."
        )
        markdown = markdown.replace(TEMPLATE_LINK_PLACEHOLDER, link)

    reference = (
        "## Full Field Reference\n\n"
        "{{ read_csv('" + model + "/" + REFERENCE_FILENAME + "', keep_default_na=False) }}"
    )
    return markdown.replace(FULL_REFERENCE_PLACEHOLDER, reference)


def on_files(_, config):
    """Update docs site navigation after all files are gathered and generated.

    !!! note
    This is a hacky solution to updating config.nav to include the auto-
    generated markdown pages created by generate_valid_values_markdown().
    """
    with open(NAVIGATION_FILENAME) as f:
        nav_mapping = yaml.safe_load(f)

    # Initial setup for config.nav.
    config["nav"] = nav_mapping
    config["nav"]["Standard Terms"] = {
        "All terms": "valid_values/all_terms.md",
        "Terms by model": [],
    }

    # Dynamically add valid_values docs page for each data model to config.nav
    # if the docs page exists and has contents.
    for model, page_title in DATA_MODELS.items():
        docs_page = join("valid_values", f"{model}.md")
        if isfile(join("docs", docs_page)) and getsize(join("docs", docs_page)) > 0:
            config["nav"]["Standard Terms"]["Terms by model"].append(
                {page_title: docs_page}
            )

    # Cross-model vocab pages (e.g. "Shared") go after the per-model entries.
    for key, page_title in _extra_vocab_owners().items():
        docs_page = join("valid_values", f"{key}.md")
        if isfile(join("docs", docs_page)) and getsize(join("docs", docs_page)) > 0:
            config["nav"]["Standard Terms"]["Terms by model"].append(
                {page_title: docs_page}
            )
