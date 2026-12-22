"""The build opens every scene's page once before it draws the first scene, so a scene its page refuses is told in seconds."""

import json
import logging
import tempfile
from pathlib import Path
from types import SimpleNamespace

from support import harness

from cli import build_command
from graph.nodes import work_one_node
from services import scene_render_service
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
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps({**timeline, "openOnly": True}), encoding="utf-8")

    return scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir), scene_dir


def test_a_scene_its_page_refuses_stops_the_build_before_any_drawing_defect():
    # Defect: a scene whose photo was too small was refused only after the scenes before it were drawn, up to ten minutes later.
    # Fix: the build opens the page of every scene first, and draws none while a page refuses its scene.
    opened = {"ok": True, "error": ""}
    refused = {"ok": False, "error": "the photo is too small"}
    refused_list, drawn_list = _build_with_outcomes({"s01-words": opened, "s02-photo": refused, "s03-question": refused})
    harness.check("every scene its page refuses is named at once", refused_list == ["s02-photo", "s03-question"], str(refused_list))
    harness.check("no scene was drawn", drawn_list == [], str(drawn_list))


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
