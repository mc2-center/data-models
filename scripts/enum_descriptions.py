"""Per-value descriptions for enums in generated JSON Schemas (mc2-center-dcc#162).

Background / why this exists
-----------------------------
``synapseclient.extensions.curator.generate_jsonschema`` writes every enum as
a bare list of values (``"enum": ["RNA Sequencing", ...]``), so the Curator
grid and Curie cannot show what a value means. The controlled-vocabulary CSVs
under ``modules/`` (the ``src`` files of ``modules/mapping.yaml``) already
carry a ``Description`` per value.

This post-processing pass rewrites a property's enum into ``oneOf`` entries,
one per value, in the same shape as ``linkml-curator``'s ``gen-curator`` (used
for the NAM Hub models):

    {"oneOf": [{"const": "RNA Sequencing", "title": "RNA Sequencing",
                "description": "A procedure that ..."}, ...]}

``title`` and ``description`` are the per-value metadata the RJSF forms that
Curator uses read. Values are sorted; a value with no description gets only
``const`` and ``title``. An enum none of whose values has a description is
left as ``enum``.

Only a property's own declaration is rewritten (``properties.<Key>.enum`` and
``properties.<Key>.items.enum``). Enums inside conditional-dependency branches
(``allOf``/``if``/``then``/...) narrow a property to a subset of its values to
express a rule, not to present a picklist, so they keep ``enum``.

Run it after ``scripts.enum_display_labels.postprocess_schema_files``: it
expects enum values already in display-label form.

Usage
-----
    maps = build_description_maps("modules/mapping.yaml", "modules")
    converted = add_enum_descriptions(schema_dict, maps)
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, Iterator, List, Optional, Tuple

from scripts.enum_display_labels import _walk_nodes, get_curator_class_label

# {property class label: {value: description}}
DescriptionMaps = Dict[str, Dict[str, str]]


def normalise_text(text: str) -> str:
    """Collapse runs of whitespace (including newlines) to single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def _read_cv_descriptions(cv_path: str) -> Dict[str, str]:
    """{value: description} from one CV CSV; values without a description are omitted."""
    import pandas as pd

    df = pd.read_csv(cv_path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    if "Attribute" not in df.columns or "Description" not in df.columns:
        return {}

    descriptions: Dict[str, str] = {}
    for value, description in zip(df["Attribute"], df["Description"]):
        value = value.strip()
        description = normalise_text(description)
        if value and description and value not in descriptions:
            descriptions[value] = description
    return descriptions


def build_description_maps(mapping_path: str, modules_dir: str) -> DescriptionMaps:
    """Build {property class label: {value: description}} from the CV CSVs.

    Each ``mapping.yaml`` entry ties an attribute name to the CV file that
    supplies its Valid Values; the property key curator writes for that
    attribute is its class label.

    Raises:
        ValueError: if two attributes share a class label but are backed by
            CV files with different descriptions, since the generated schema
            could not tell which one a property key means.
    """
    import yaml

    with open(mapping_path, encoding="utf8") as fle:
        mapping = yaml.safe_load(fle) or {}

    cache: Dict[str, Dict[str, str]] = {}
    maps: DescriptionMaps = {}
    sources: Dict[str, Tuple[str, str]] = {}
    for entries in mapping.values():
        for entry in entries or []:
            name, src = entry.get("name"), entry.get("src")
            if not name or not src:
                continue
            if src not in cache:
                cache[src] = _read_cv_descriptions(os.path.join(modules_dir, src))
            label = get_curator_class_label(name)
            if label in maps and maps[label] != cache[src]:
                other_name, other_src = sources[label]
                raise ValueError(
                    f"Attributes {other_name!r} ({other_src}) and {name!r} ({src}) "
                    f"share the class label {label!r} but have different value "
                    "descriptions."
                )
            maps[label] = cache[src]
            sources[label] = (name, src)
    return maps


def one_of_entries(values: List[str], descriptions: Dict[str, str]) -> List[dict]:
    """``oneOf`` entries for ``values``, sorted, as linkml-curator writes them."""
    return [
        {"const": value, "title": value,
         **({"description": descriptions[value]} if value in descriptions else {})}
        for value in sorted(values)
    ]


def const_values(node: dict) -> Optional[List[Any]]:
    """The values of a ``oneOf`` list made only of ``const`` entries, else None."""
    entries = node.get("oneOf")
    if (
        isinstance(entries, list)
        and entries
        and all(isinstance(e, dict) and "const" in e for e in entries)
    ):
        return [e["const"] for e in entries]
    return None


def iter_value_lists(schema: dict) -> Iterator[Tuple[Optional[str], List[Any], bool]]:
    """Yield (property_key, values, in_conditional) for every enum in a schema,
    whether written as ``enum`` or as ``oneOf`` ``const`` entries."""
    for key, node, in_conditional in _walk_nodes(schema):
        if isinstance(node.get("enum"), list):
            yield key, node["enum"], in_conditional
        values = const_values(node)
        if values is not None:
            yield key, values, in_conditional


def add_enum_descriptions(schema: dict, maps: DescriptionMaps) -> List[str]:
    """Rewrite each property's own enum to described ``oneOf`` entries, in place.

    Returns the property keys that were rewritten.
    """
    converted: List[str] = []
    properties = schema.get("properties")
    if not isinstance(properties, dict):
        return converted

    for key, prop in properties.items():
        if not isinstance(prop, dict):
            continue
        items = prop.get("items")
        container = items if isinstance(items, dict) and "enum" in items else prop
        values = container.get("enum")
        if not isinstance(values, list):
            continue
        descriptions = maps.get(key, {})
        if not any(value in descriptions for value in values):
            continue
        container["oneOf"] = one_of_entries(values, descriptions)
        del container["enum"]
        converted.append(key)
    return converted


def postprocess_schema_files(
    file_paths: List[str], mapping_path: str, modules_dir: str
) -> Dict[str, List[str]]:
    """Add enum value descriptions to each generated JSON Schema file.

    Keeps curator's JSON formatting (``sort_keys=True, indent=2,
    ensure_ascii=False``, no trailing newline), like
    ``scripts.enum_display_labels.postprocess_schema_files``.

    Returns {schema name: rewritten property keys}.
    """
    maps = build_description_maps(mapping_path, modules_dir)
    report: Dict[str, List[str]] = {}
    for file_path in file_paths:
        schema_name = os.path.splitext(os.path.basename(file_path))[0]
        with open(file_path, encoding="utf8") as fle:
            schema = json.load(fle)
        converted = add_enum_descriptions(schema, maps)
        if not converted:
            continue
        report[schema_name] = converted
        with open(file_path, "w", encoding="utf8") as fle:
            json.dump(schema, fle, sort_keys=True, indent=2, ensure_ascii=False)
    return report
