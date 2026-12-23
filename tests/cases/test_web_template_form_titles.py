"""Every data field of every web template contract has a short title in plain words, and the models never read it."""

import copy
import json

from support import harness

from services import web_template_catalogue_service
from services import web_template_contract_service

MAX_TITLE_WORDS = 10                                          # a title says what its box is for in plain words, still on one or two lines of the form
SCHEMA_LIST_KEYS = ("oneOf", "anyOf", "allOf")                # branches that can hold fields of their own


def _find_untitled_fields(schema: object, path: str) -> list[str]:
    """Give me the path of every field in `schema`, at any depth, that has no text in its `title`."""

    if not isinstance(schema, dict):
        return []
    untitled_list = []
    for field_name, field_schema in (schema.get("properties") or {}).items():
        field_path = f"{path}.{field_name}"
        title = field_schema.get("title") if isinstance(field_schema, dict) else None
        if not (isinstance(title, str) and title.strip()):
            untitled_list.append(field_path)
        untitled_list += _find_untitled_fields(schema=field_schema, path=field_path)
    for child_key in ("items", "additionalProperties"):
        untitled_list += _find_untitled_fields(schema=schema.get(child_key), path=f"{path}[]")
    for list_key in SCHEMA_LIST_KEYS:
        for branch in schema.get(list_key) or []:
            untitled_list += _find_untitled_fields(schema=branch, path=path)
    for definition_name, definition in (schema.get("$defs") or {}).items():
        untitled_list += _find_untitled_fields(schema=definition, path=f"{path}.${definition_name}")

    return untitled_list


def _collect_titles(schema: object) -> list[str]:
    """Give me every field title in `schema`, at any depth."""

    if isinstance(schema, list):
        return [title for item in schema for title in _collect_titles(schema=item)]
    if not isinstance(schema, dict):
        return []
    title_list = []
    for field_schema in (schema.get("properties") or {}).values():
        if isinstance(field_schema, dict) and isinstance(field_schema.get("title"), str):
            title_list.append(field_schema["title"])
    for child in schema.values():
        title_list += _collect_titles(schema=child)

    return title_list


def test_every_data_field_of_every_contract_has_a_title():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    untitled_list = []
    for template, contract in contract_dict.items():
        untitled_list += _find_untitled_fields(schema=contract.data_schema, path=template)
    harness.check("every data field of every contract has a title", not untitled_list, str(untitled_list))


def test_a_field_without_a_title_is_found():
    schema = copy.deepcopy(web_template_contract_service.load_web_template_contracts()["pie"].data_schema)
    del schema["properties"]["slices"]["items"]["properties"]["label"]["title"]
    del schema["properties"]["donut"]["title"]
    harness.check("a nested field and a top field with no title are both found",
                  _find_untitled_fields(schema=schema, path="pie") == ["pie.donut", "pie.slices[].label"],
                  str(_find_untitled_fields(schema=schema, path="pie")))


def test_every_title_is_one_to_ten_words_with_a_capital_first_letter():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, contract in contract_dict.items():
        for title in _collect_titles(schema=contract.data_schema):
            is_right = 1 <= len(title.split()) <= MAX_TITLE_WORDS and title[0].isupper() and not title.endswith(".")
            if not is_right:
                wrong_list.append((template, title))
    harness.check("every title is 1 to 10 words, starts with a capital letter and has no full stop",
                  not wrong_list, str(wrong_list))


def test_the_catalogue_the_models_read_holds_no_field_title():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    catalogue = web_template_catalogue_service.render_catalogue()
    title_list = [title for contract in contract_dict.values() for title in _collect_titles(schema=contract.data_schema)]
    shown_list = sorted({title for title in title_list if f'"title":{json.dumps(title)}' in catalogue})
    harness.check("no field title is written into the models' catalogue", not shown_list, str(shown_list))


def test_removing_titles_keeps_a_field_that_is_named_title():
    schema = {"properties": {"title": {"title": "Title of the chapter", "type": "string"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    harness.check("the field named title stays and its label goes",
                  stripped == {"properties": {"title": {"type": "string"}}}, str(stripped))
