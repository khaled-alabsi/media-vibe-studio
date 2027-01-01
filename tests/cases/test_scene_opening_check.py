"""The build opens every scene's page once before it draws the first scene, so a scene its page refuses is told in seconds."""

import logging
import tempfile
from pathlib import Path
from types import SimpleNamespace

from support import harness
from support import page_probe

from cli import build_command
from graph.nodes import work_one_node
from steps import scene_build_service

SLUG_LIST = ["s01-words", "s02-photo", "s03-question"]
PIE_TIMELINE = {"scene": "s02-photo", "template": "pie", "title": "Sources", "titleLine": "Sources", "resolution": [1080, 1920],
                "fps": 30, "duration": 2.0, "style": "dark", "language": "en",
                "data": {"slices": [{"id": "search", "label": "Search", "value": 60},
                                    {"id": "direct", "label": "Direct", "value": 40}]},
                "animations": [{"index": 1, "start": 0.0, "end": 2.0}], "events": []}


def _build_with_outcomes(outcome_by_slug: dict) -> tuple[list[str], list[str]]:
    """Run the build's scene step with stand-ins for the page and the drawing; give me the refused scenes and the drawn ones."""

    drawn_list = []

    def open_scene(ctx, request) -> dict | None:
        return outcome_by_slug[request.inputs["slug"]]

    def draw_scene(ctx, slug, position) -> bool:
        drawn_list.append(slug)

        return True

    ctx = SimpleNamespace(log=logging.getLogger("test"), store=SimpleNamespace(set_item_status=lambda *args, **kwargs: None),
                          repository=None, module=None, paths=None, ignore=None)
    real_parts = (getattr(scene_build_service, "open_scene_from_record", None), build_command._render_scene,
                  work_one_node.build_scene_job, work_one_node.rebuild_phase_file)
    scene_build_service.open_scene_from_record = open_scene
    build_command._render_scene = draw_scene
    work_one_node.build_scene_job = lambda ctx, slug: SimpleNamespace(inputs={"slug": slug})
    work_one_node.rebuild_phase_file = lambda ctx: None
    try:
        refused_list = build_command._render_every_scene(ctx, SLUG_LIST)
    finally:
        (scene_build_service.open_scene_from_record, build_command._render_scene,
         work_one_node.build_scene_job, work_one_node.rebuild_phase_file) = real_parts

    return refused_list, drawn_list


def _open_page(timeline: dict) -> tuple[dict, Path]:
    scene_dir = Path(tempfile.mkdtemp())

    return scene_build_service._open_scene_page(scene_dir=scene_dir, timeline=timeline), scene_dir


def _make_board_timeline(second_word_y: float) -> dict:
    """Give me a chalk board with two words, the second one at this height."""

    board = {"drawings": [{"id": "dot", "strokes": ["M 10 10 L 90 10 L 90 90 L 10 90 Z"], "x": 50, "y": 20, "size": 10}],
             "words": [{"id": "iron", "text": "Iron", "x": 50, "y": 50, "size": 14}, {"id": "gold", "text": "Gold", "x": 50, "y": second_word_y, "size": 14}]}
    event_list = [(1, {"action": "draw", "targets": ["iron", "gold"]})]

    return page_probe.make_timeline("chalk_drawing", board, event_list, page_probe.TALL)


def test_a_scene_its_page_refuses_stops_the_build_before_any_drawing_defect():
    # Defect: a scene whose photo was too small was refused only after the scenes before it were drawn, up to ten minutes later.
    # Fix: the build opens the page of every scene first, and draws none while a page refuses its scene.
    opened = {"ok": True, "error": ""}
    refused = {"ok": False, "error": "the photo is too small"}
    refused_list, drawn_list = _build_with_outcomes({"s01-words": opened, "s02-photo": refused, "s03-question": refused})
    harness.check("every scene its page refuses is named at once", refused_list == ["s02-photo", "s03-question"], str(refused_list))
    harness.check("no scene was drawn", drawn_list == [], str(drawn_list))


def test_words_that_stand_wrong_stop_the_build_before_any_drawing_defect():
    # Defect: a word in the strip a phone cuts off was refused only after its scene was drawn for 5 min 39 s, with the scenes around it.
    # Fix: the build measures where the words of every scene stand when it opens them, and draws none while one stands wrong.
    opened = {"ok": True, "error": ""}
    wrong = {"ok": True, "error": "", "findings": [{"code": "TEXT_IN_PHONE_CUT", "detail": "animation 1: 'Gold' stands at x 97", "fix": "move it"}]}
    refused_list, drawn_list = _build_with_outcomes({"s01-words": opened, "s02-photo": wrong, "s03-question": opened})
    harness.check("the scene whose word stands wrong is named", refused_list == ["s02-photo"], str(refused_list))
    harness.check("no scene was drawn", drawn_list == [], str(drawn_list))


def test_opening_a_scene_measures_where_its_words_stand():
    over_each_other, scene_dir = _open_page(_make_board_timeline(second_word_y=50))
    found_list = [finding["code"] for finding in over_each_other.get("findings", [])]
    harness.check("two words written over each other are found", found_list == ["TEXT_OVERLAP"], str(over_each_other))
    harness.check("no video is made for it", not (scene_dir / "video.mp4").exists())
    apart, _ = _open_page(_make_board_timeline(second_word_y=75))
    harness.check("two words with room between them are fine", apart["ok"] is True and apart.get("findings") == [], str(apart))


def test_scenes_their_pages_take_are_all_drawn():
    opened = {"ok": True, "error": ""}
    refused_list, drawn_list = _build_with_outcomes({slug: opened for slug in SLUG_LIST})
    harness.check("nothing is refused", refused_list == [], str(refused_list))
    harness.check("every scene is drawn once, in order", drawn_list == SLUG_LIST, str(drawn_list))


def test_a_page_that_is_only_opened_makes_no_video_and_says_what_it_refuses():
    opened, scene_dir = _open_page(PIE_TIMELINE)
    harness.check("the page takes a whole scene", opened["ok"] is True, opened["error"])
    harness.check("no video is made", not (scene_dir / "video.mp4").exists())
    broken, _ = _open_page({**PIE_TIMELINE, "data": {}})
    harness.check("a scene its page cannot build is refused, with the page's own words",
                  broken["ok"] is False and broken["error"] != "", str(broken))
