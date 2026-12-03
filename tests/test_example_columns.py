"""Tests that each modules/<m>/exampleColumn.csv matches its data model.

For every module that has an exampleColumn.csv:
  - its Attribute list equals the model's manifest attributes, in order
  - no Example value is blank or "nan"
  - the example row is valid against the module's JSON Schema

Run from the repo root (the paths are relative, as in scripts/hooks.py).
"""

import csv
import json
from glob import glob
from os.path import basename, dirname, join

import pytest
from jsonschema import Draft7Validator, FormatChecker

from scripts import hooks

EXAMPLE_FILES = sorted(glob(join("modules", "*", hooks.EXAMPLE_FILENAME)))
MODULES = [basename(dirname(f)) for f in EXAMPLE_FILES]


def _read_examples(module):
    with open(join("modules", module, hooks.EXAMPLE_FILENAME), newline="") as f:
        return list(csv.DictReader(f))


def _load_schema(module):
    component = hooks.SCHEMA_COMPONENT.get(module, module[0].upper() + module[1:])
    with open(join(hooks.SCHEMA_DIR, f"{component}.json")) as f:
        return json.load(f)


def _convert(value, prop):
    """Convert an example string to the type that the schema property needs."""
    kind = prop.get("type")
    if kind == "array":
        return [v.strip() for v in value.split(",")]
    if kind == "number":
        return float(value)
    if kind == "integer":
        return int(value)
    if kind == "boolean":
        return value.strip().lower() == "true"
    return value


def test_example_files_found():
    assert MODULES, "no exampleColumn.csv files found - run pytest from the repo root"


@pytest.mark.parametrize("module", MODULES)
def test_attributes_match_model(module):
    attributes = [row["Attribute"] for row in _read_examples(module)]
    assert len(attributes) == len(set(attributes)), f"{module}: duplicate attributes"
    assert attributes == hooks._get_model_attributes(module)


@pytest.mark.parametrize("module", MODULES)
def test_no_blank_examples(module):
    bad = [
        row["Attribute"]
        for row in _read_examples(module)
        if not row["Example"].strip() or row["Example"].strip().lower() == "nan"
    ]
    assert not bad, f"{module}: blank or nan Example for {bad}"


@pytest.mark.parametrize("module", MODULES)
def test_example_validates_against_schema(module):
    schema = _load_schema(module)
    key_by_title = {p.get("title", k): k for k, p in schema["properties"].items()}

    record, missing = {}, []
    for row in _read_examples(module):
        key = key_by_title.get(row["Attribute"])
        if key is None:
            missing.append(row["Attribute"])
            continue
        record[key] = _convert(row["Example"], schema["properties"][key])

    errors = [
        f"{'/'.join(map(str, e.path))}: {e.message[:120]}"
        for e in Draft7Validator(schema, format_checker=FormatChecker()).iter_errors(record)
    ]
    assert not missing, f"{module}: no schema property for {missing}"
    assert not errors, f"{module}: example row is invalid:\n" + "\n".join(errors)
