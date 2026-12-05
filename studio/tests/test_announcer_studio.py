"""Feature: announcer styles in the studio. The page's Announcer style menu is filled from the catalogue: each saved style with its
title, its summary and the kinds of line its animations take; a scene saved with a style and kinds is carried into the script."""

import scene_template_service
import studio_server
from services import announcer_opening_service

STYLE_ID = "arena-model-showdown"


def test_the_page_is_offered_each_announcer_style_with_its_summary_and_kinds_of_line():
    catalogue = studio_server.build_catalogue()

    assert STYLE_ID in [style["id"] for style in catalogue["announcerStyles"]]
    style = next(style for style in catalogue["announcerStyles"] if style["id"] == STYLE_ID)
    assert style["title"] and style["summary"]
    assert [kind["id"] for kind in style["kinds"]] == ["hush", "rising", "louder", "corner", "name"]
    for kind in style["kinds"]:
        assert kind["title"] and kind["useFor"], kind["id"]


def test_the_ready_made_opening_scene_is_offered_and_the_opening_service_accepts_it():
    entry = next(entry for entry in scene_template_service.list_scene_templates() if entry["folder"] == "intro-arena-announcer")
    scene = entry["scene"]
    opening = {"id": "intro", "announcer": scene["announcer"],
               "animations": [{"text": animation["words"], **{field: animation[field] for field in ("announcerKind", "announcerName", "announcerSpelling")
                                                               if animation.get(field)}} for animation in scene["animations"]]}

    assert scene["announcer"] == STYLE_ID
    announcer_opening_service.check_scene(scene=opening)
    assert [animation["announcerKind"] for animation in scene["animations"]] == ["hush", "rising", "louder", "corner", "name", "corner", "name"]
    assert [animation.get("announcerName") for animation in scene["animations"] if animation.get("announcerName")] == ["Qwen", "Claude Haiku"]


def test_the_catalogue_lists_each_style_once_in_a_fixed_order():
    ids = [style["id"] for style in studio_server.build_catalogue()["announcerStyles"]]

    assert ids == sorted(ids) and len(ids) == len(set(ids))
