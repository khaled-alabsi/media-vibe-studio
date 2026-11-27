"""Feature: the tool picker offers every web template of d2v, with what each is for, its form and its actions."""

import repo_paths
import template_catalogue_service


def test_every_web_template_with_a_contract_is_a_tool_with_its_form_and_actions():
    page_names = {path.stem for path in repo_paths.TEMPLATES_DIR.glob("*.html")}

    catalogue_list = template_catalogue_service.load_template_catalogue()

    assert {entry["name"] for entry in catalogue_list} == page_names
    for entry in catalogue_list:
        assert entry["useFor"], entry["name"]
        assert entry["dataSchema"]["type"] == "object", entry["name"]
        assert entry["actions"], entry["name"]
        assert "data" in entry["example"] and "events" in entry["example"], entry["name"]
