"""Tests for scripts/enum_descriptions.py (mc2-center-dcc#162).

Small, self-contained mapping.yaml + CV CSV fixtures written to tmp_path; no
Synapse access and no real model files.
"""

import json

import pytest

from scripts.check_json_schemas import run_checks
from scripts.enum_descriptions import (
    add_enum_descriptions,
    build_description_maps,
    postprocess_schema_files,
)

CV_HEADER = "Attribute,Description,Valid Values,Ontology Identifier,Ontology Url\n"


def _write_modules(tmp_path, mapping, cv_files):
    modules = tmp_path / "modules"
    for rel, body in cv_files.items():
        path = modules / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        # utf-8-sig: several real CV files start with a byte-order mark.
        path.write_text(CV_HEADER + body, encoding="utf-8-sig")
    mapping_path = modules / "mapping.yaml"
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for domain, entries in mapping.items():
        lines.append(f"{domain}:")
        for name, src in entries:
            lines += [f"- name: {name}", f"  src: {src}"]
    mapping_path.write_text("\n".join(lines) + "\n", encoding="utf8")
    return str(mapping_path), str(modules)


@pytest.fixture
def maps(tmp_path):
    mapping_path, modules_dir = _write_modules(
        tmp_path,
        {
            "shared": [("Assay", "shared/assay.csv"), ("Species", "shared/species.csv")],
            "grant": [("Grant Number", "grant/grant_number.csv")],
        },
        {
            "shared/assay.csv": (
                'RNA Sequencing,"Determines RNA\n  sequences.",,NCIT:C124261,\n'
                "Flow Cytometry,Counts cells in a fluid stream.,,NCIT:C16585,\n"
                "Imaging,,,,\n"
            ),
            "shared/species.csv": "Human,A person.,,,\nMouse,A mouse.,,,\n",
            "grant/grant_number.csv": "CA000001,,,,\nCA000002,,,,\n",
        },
    )
    return build_description_maps(mapping_path, modules_dir)


def test_build_description_maps(maps):
    # Keyed by curator's class label for the attribute name; whitespace is
    # normalised and values with no description are left out.
    assert maps["Assay"] == {
        "RNA Sequencing": "Determines RNA sequences.",
        "Flow Cytometry": "Counts cells in a fluid stream.",
    }
    assert maps["GrantNumber"] == {}


def test_single_value_enum_becomes_sorted_one_of(maps):
    schema = {"properties": {"Species": {"enum": ["Mouse", "Human"], "type": "string"}}}
    assert add_enum_descriptions(schema, maps) == ["Species"]
    assert schema["properties"]["Species"] == {
        "type": "string",
        "oneOf": [
            {"const": "Human", "title": "Human", "description": "A person."},
            {"const": "Mouse", "title": "Mouse", "description": "A mouse."},
        ],
    }


def test_array_enum_rewritten_under_items(maps):
    schema = {
        "properties": {
            "Assay": {
                "type": "array",
                "items": {"enum": ["RNA Sequencing", "Imaging", "Flow Cytometry"],
                          "type": "string"},
            }
        }
    }
    add_enum_descriptions(schema, maps)
    items = schema["properties"]["Assay"]["items"]
    assert "enum" not in items
    assert items["type"] == "string"
    assert items["oneOf"] == [
        {"const": "Flow Cytometry", "title": "Flow Cytometry",
         "description": "Counts cells in a fluid stream."},
        # A value with no description keeps const and title only.
        {"const": "Imaging", "title": "Imaging"},
        {"const": "RNA Sequencing", "title": "RNA Sequencing",
         "description": "Determines RNA sequences."},
    ]


def test_enum_without_descriptions_left_alone(maps):
    schema = {"properties": {"GrantNumber": {"enum": ["CA000002", "CA000001"]}}}
    assert add_enum_descriptions(schema, maps) == []
    assert schema["properties"]["GrantNumber"] == {"enum": ["CA000002", "CA000001"]}


def test_conditional_enum_left_alone(maps):
    conditional = {"if": {"properties": {"Species": {"enum": ["Human"]}}},
                   "then": {"required": ["Assay"]}}
    schema = {"properties": {}, "allOf": [conditional]}
    add_enum_descriptions(schema, maps)
    assert schema["allOf"][0]["if"]["properties"]["Species"] == {"enum": ["Human"]}


def test_class_label_collision_with_different_descriptions_raises(tmp_path):
    mapping_path, modules_dir = _write_modules(
        tmp_path,
        {"a": [("Species", "a/species.csv")], "b": [("species", "b/species.csv")]},
        {"a/species.csv": "Human,A person.,,,\n", "b/species.csv": "Human,Homo sapiens.,,,\n"},
    )
    with pytest.raises(ValueError, match="Species"):
        build_description_maps(mapping_path, modules_dir)


def test_postprocess_schema_files_keeps_curator_formatting(tmp_path):
    mapping_path, modules_dir = _write_modules(
        tmp_path, {"shared": [("Species", "shared/species.csv")]},
        {"shared/species.csv": "Human,A person.,,,\n"},
    )
    schema_path = tmp_path / "Example.json"
    schema_path.write_text(json.dumps({"properties": {"Species": {"enum": ["Human"]}}}))

    report = postprocess_schema_files([str(schema_path)], mapping_path, modules_dir)

    assert report == {"Example": ["Species"]}
    text = schema_path.read_text(encoding="utf8")
    assert not text.endswith("\n")
    assert json.loads(text)["properties"]["Species"]["oneOf"][0]["description"] == "A person."


def _model_files(tmp_path):
    csv_path = tmp_path / "mc2.model.csv"
    csv_path.write_text(
        "Attribute,Description,Valid Values,DependsOn,Required,Properties,"
        "Validation Rules,columnType,Format,Pattern,Minimum,Maximum,IsTemplate,Source\n"
        "Example,,,,,,,,,,,,True,\n"
        'Species,,"Human, Mouse",,,,,,,,,,,\n',
        encoding="utf8",
    )
    jsonld_path = tmp_path / "mc2.model.jsonld"
    jsonld_path.write_text(json.dumps({"@graph": [
        {"@id": "bts:Example", "rdfs:label": "Example", "sms:displayName": "Example"}
    ]}))
    return str(csv_path), str(jsonld_path)


@pytest.mark.parametrize("values, ok", [(["Human", "Mouse"], True), (["Human"], False)])
def test_checker_reads_one_of_enums(tmp_path, values, ok):
    csv_path, jsonld_path = _model_files(tmp_path)
    schema_path = tmp_path / "Example.json"
    schema_path.write_text(json.dumps({
        "title": "Example",
        "properties": {"Species": {"oneOf": [{"const": v, "title": v} for v in values]}},
        "required": [],
    }))
    failures = [f for f in run_checks([str(schema_path)], csv_path, jsonld_path)
                if f.rule == "enum_not_display_form"]
    assert (failures == []) == ok
    if not ok:
        assert "Mouse" in failures[0].detail
