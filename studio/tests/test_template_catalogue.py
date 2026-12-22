"""Feature: the tool picker offers every web template of d2v, with what each is for, its form and its actions."""

import repo_paths
import template_catalogue_service
from services import studio_project_service  # the program's source is on the path once the catalogue's module is loaded


def test_every_web_template_with_a_contract_is_a_tool_with_its_form_and_actions():
    page_names = {path.stem for path in repo_paths.TEMPLATES_DIR.glob("*.html")}

    catalogue_list = template_catalogue_service.load_template_catalogue()

    assert {entry["name"] for entry in catalogue_list} == page_names
    for entry in catalogue_list:
        assert entry["useFor"], entry["name"]
        assert entry["dataSchema"]["type"] == "object", entry["name"]
        assert entry["actions"], entry["name"]
        assert "data" in entry["example"] and "events" in entry["example"], entry["name"]


def test_a_tool_that_shows_no_headline_says_so_defect():
    # Defect: the split title offered the box "Line under the title", which changes nothing on its picture. Fix: the catalogue says which tools
    # show the headline, and the page offers the line only there.
    shown_dict = {entry["name"]: entry["showsHeadline"] for entry in template_catalogue_service.load_template_catalogue()}

    assert shown_dict["split_title"] is False
    assert shown_dict["pie"] is True


def test_a_tool_the_build_refuses_in_a_tall_video_is_offered_for_a_wide_one_only_defect():
    # Defect: the Studio offered six tools in a tall project that the build of the video then refused, and tall drawings in a wide one.
    # Fix: each tool says the frame it is made for, from the same lists the build reads, and the page offers it there only.
    made_for_dict = {entry["name"]: entry["madeFor"] for entry in template_catalogue_service.load_template_catalogue()}
    short_list = studio_project_service.list_tools_for_kind(kind="short")

    assert {name for name, frame in made_for_dict.items() if frame == "wide"} == {name for name in made_for_dict if name not in short_list}
    assert made_for_dict["retro_dialogue"] == "wide"
    assert made_for_dict["set_take"] == "tall"
    assert made_for_dict["pie"] == ""
