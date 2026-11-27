"""The web template catalogue writes a part its shape holds several times once, and loses nothing by it."""

import json
import re

from support import harness

from services import web_template_catalogue_service
from services import web_template_contract_service

PLACEHOLDER = re.compile(r'"([A-Za-z_]+)":"<([A-Za-z0-9_]+)>"')


def _put_back_object_words(schema: object) -> object:
    """The schema a shape stands for: an object with `properties` gets its `type` and, unless the shape says
    `additionalProperties: true` (which is the same as saying nothing), its `additionalProperties: false` back."""

    if isinstance(schema, list):
        return [_put_back_object_words(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    restored = {key: _put_back_object_words(child) for key, child in schema.items()}
    field_map = schema.get("properties")
    if isinstance(field_map, dict) and all(isinstance(field, dict) for field in field_map.values()):
        if restored.get("additionalProperties") is True:
            del restored["additionalProperties"]
        else:
            restored.setdefault("additionalProperties", False)

    return restored


def _drop_open_object_words(schema: object) -> object:
    """The same schema without what saying nothing means as well: an object with `properties` needs no `type: object`,
    and `additionalProperties: true` is the same as leaving it out."""

    if isinstance(schema, list):
        return [_drop_open_object_words(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    has_fields = isinstance(schema.get("properties"), dict)

    return {key: _drop_open_object_words(child) for key, child in schema.items()
            if not (key == "additionalProperties" and child is True) and not (key == "type" and child == "object" and has_fields)}


def _read_entry(catalogue: str,
                template: str) -> str:
    start = catalogue.index(f"## `{template}`\n")
    end = catalogue.find("\n## `", start + 5)

    return catalogue[start:end if end != -1 else len(catalogue)]


def test_the_catalogue_writes_the_chalkboards_colour_list_once_and_keeps_every_option():
    # Defect: the chalkboard's shape named its list of seven chalk colours 15 times and its step type 10 times, 1,900
    # characters the director read again and again. Fix: each part the shape holds three times or more is written once
    # under a name, and the shape points at it; putting each part back gives exactly the contract's schema.
    catalogue = web_template_catalogue_service.render_catalogue()
    entry = _read_entry(catalogue, "chalkboard")
    colour_list = '"^(white|yellow|pink|blue|green|orange|soft|#[0-9a-fA-F]{6})$"'
    shape = entry.split("```json", 1)[1].split("```", 1)[0]
    harness.check("the chalkboard's colour names are written in its legend only, never in the shape itself",
                  shape.count(colour_list) == 0 and 1 <= entry.count(colour_list) <= 2, f"{entry.count(colour_list)} times, {shape.count(colour_list)} in the shape")
    legend = dict(re.findall(r"^- `<([A-Za-z0-9_]+)>`: `(.*)`$", entry, flags=re.MULTILINE))
    harness.check("every name the shape uses has a line that says what it stands for",
                  all(name in legend for _, name in PLACEHOLDER.findall(shape)), str(sorted(legend)))
    expanded = PLACEHOLDER.sub(lambda match: f'"{match.group(1)}":{legend[match.group(2)]}', shape)
    schema = web_template_catalogue_service.strip_form_only_words(
        schema=web_template_contract_service.load_web_template_contracts()["chalkboard"].data_schema)   # the catalogue leaves the studio's form-only words out
    harness.check("putting each shared part back gives the contract's schema, option for option",
                  _drop_open_object_words(_put_back_object_words(json.loads(expanded))) == _drop_open_object_words(schema),
                  "the expanded shape differs from the contract's data_schema")


def test_every_templates_shape_is_the_contracts_schema_once_its_shared_parts_are_put_back():
    catalogue = web_template_catalogue_service.render_catalogue()
    for template, contract in sorted(web_template_contract_service.load_web_template_contracts().items()):
        entry = _read_entry(catalogue, template)
        shape = entry.split("```json", 1)[1].split("```", 1)[0]
        legend = dict(re.findall(r"^- `<([A-Za-z0-9_]+)>`: `(.*)`$", entry, flags=re.MULTILINE))
        expanded = PLACEHOLDER.sub(lambda match: f'"{match.group(1)}":{legend[match.group(2)]}', shape)
        harness.check(f"{template}: its shape is its contract's schema",
                      _drop_open_object_words(_put_back_object_words(json.loads(expanded)))
                      == _drop_open_object_words(web_template_catalogue_service.strip_form_only_words(
                          schema=contract.data_schema)),
                      "the expanded shape differs from the contract's data_schema")
