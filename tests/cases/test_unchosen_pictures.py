"""A picture or recording not chosen yet in a Studio scene: the live view draws the scene with a grey place there and names the box, and the
build refuses the scene by the same words before a voice is spoken. The pages open in a browser in the last test only: `--integration`."""

import copy
import json
import subprocess
import sys

from support import harness
from support import page_probe

import config
from services import unchosen_picture_service
from services import web_template_contract_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "studio" / "server"))
import scene_preview_service  # noqa: E402  the Studio's own maker of a scene's timeline
import template_catalogue_service  # noqa: E402  the tools as the Studio lists them


def _read_example(template: str) -> dict:

    return copy.deepcopy(web_template_contract_service.load_web_template_contracts()[template].example["data"])


def _list_details(template: str,
                  scene_data: dict) -> list[str]:

    return [unchosen.detail for unchosen in unchosen_picture_service.list_unchosen_pictures(template=template, scene_data=scene_data)]


def test_a_box_with_no_picture_is_named_by_its_title_and_its_place_in_the_list():
    role_data = _read_example("role_run")
    harness.check("a scene whose pictures are all chosen names none", _list_details("role_run", role_data) == [])
    role_data["frames"][1]["src"] = ""
    harness.check("the second picture of the list is named", _list_details("role_run", role_data)
                  == ["No picture is chosen yet in “The picture” of number 2 in “The pictures, in the order they pass”."], str(_list_details("role_run", role_data)))
    footage_data = _read_example("footage_mix")
    footage_data["footage"][0]["src"] = "resource:"
    footage_data["footage"][1]["src"] = ""
    found_list = unchosen_picture_service.list_unchosen_pictures(template="footage_mix", scene_data=footage_data)
    harness.check("an item that is a clip waits for a recording, one that is a photo for a picture",
                  [unchosen.is_recording for unchosen in found_list] == [True, False], str(found_list))
    filled = unchosen_picture_service.fill_unchosen_pictures(scene_data=footage_data, unchosen_list=found_list, resolution=(1080, 1920))
    harness.check("each box gets the grey place of its kind, in the frame's shape",
                  [item["src"] for item in filled["footage"][:2]]
                  == [unchosen_picture_service.RECORDING_PLACE, unchosen_picture_service.TALL_PICTURE_PLACE], str(filled["footage"][:2]))
    harness.check("the person's own data keeps its empty box", footage_data["footage"][1]["src"] == "")


def test_the_one_photo_of_a_tool_that_takes_a_list_too_waits_only_without_the_list():
    brush_data = _read_example("brush_photo")
    brush_data["src"] = ""
    harness.check("the one photo waits", _list_details("brush_photo", brush_data) == ["No picture is chosen yet in “The photo”."])
    brush_data["photos"] = [{"src": "sample:example-photo.jpg", "from_animation": 1}]
    harness.check("with a list of photos it does not", _list_details("brush_photo", brush_data) == [])


def test_a_route_whose_traveller_is_not_in_the_library_is_drawn_with_a_dot_defect():
    # Defect: "steamer" typed under "What travels the route" stopped the whole map, and nothing said which box to change.
    # Fix: the live view draws the route with its plain dot, and the problem names the box; a thing the library holds stays.
    data = _read_example("map")
    data["routes"][0]["src"] = "object:qzxv steamer"
    scene = {"id": "scene-1", "title": "Trip", "template": "map", "data": data,
             "animations": [{"words": "", "mood": "neutral", "events": [{"action": "route", "targets": ["atlantic"]}]}]}
    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=page_probe.WIDE, style_name="dark")
    problem_list = [finding["detail"] for finding in preview["findings"] if finding["code"] == unchosen_picture_service.UNKNOWN_CODE]
    harness.check("the map is drawn, its route with no picture", preview["timeline"] is not None
                  and "src" not in preview["timeline"]["data"]["routes"][0], str(preview["findings"])[:400])
    harness.check("the box and the word are named", problem_list
                  == ["The library has no picture of “qzxv steamer” for “What travels the route” of number 1 in “Routes between places”."], str(problem_list))
    harness.check("the person's own words stay in the box", data["routes"][0]["src"] == "object:qzxv steamer")
    data["routes"][0]["src"] = "object:ship"
    harness.check("a ship is in the library", unchosen_picture_service.list_unknown_things(template="map", scene_data=data) == [])


def test_a_country_or_a_river_not_named_yet_leaves_the_map_drawn_in_the_studio_defect():
    # Defect: Add under "Countries to colour" stopped the whole map until a country was named, and so did each letter of a country or a river typed.
    # Fix: the live view draws the map without it and says so under the picture; the video's build still refuses it.
    data = _read_example("map")
    data["shades"].append({"country": ""})
    data["rivers"] = [{"name": "Rhi"}]
    scene = {"id": "scene-1", "title": "Trip", "template": "map", "data": data,
             "animations": [{"words": "", "mood": "neutral", "events": [{"action": "shade", "targets": ["Germany", ""]}]}]}
    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=page_probe.WIDE, style_name="dark")
    script = "async () => ({notes: window.D2V.listNotes(), overlays: document.querySelectorAll('path[fill-opacity]').length})"
    case = {"templatesDir": str(page_probe.PAGES), "timeline": preview["timeline"], "style": preview["style"], "seek": 1.5, "expression": script}
    built_case = {**case, "timeline": {key: value for key, value in preview["timeline"].items() if key != "isLiveView"}}
    drawn, built = page_probe.probe_results([case, built_case])
    harness.check("the map is drawn with the country it knows", drawn.get("value", {}).get("overlays") == 1, str(drawn)[:400])
    harness.check("a line under the picture says what is left out", drawn.get("value", {}).get("notes")
                  == ["The map knows no river “Rhi”, so it is not drawn yet.", "Name the country to colour."], str(drawn)[:400])
    harness.check("the page of a video refuses it", "error" in built, str(built)[:300])


def test_the_build_refuses_a_scene_with_a_picture_not_chosen_yet():
    role_data = _read_example("role_run")
    role_data["frames"][0]["src"] = ""
    project = {"scenes": [{"title": "Her roles", "template": "role_run", "data": role_data}]}
    refusal_list = unchosen_picture_service.list_unchosen_picture_refusals(project)
    harness.check("the scene, the box and what to do are named", len(refusal_list) == 1 and refusal_list[0].startswith("scene 1 (Her roles): No picture")
                  and "Choose a picture in that box, or take that one away." in refusal_list[0], str(refusal_list))


def _list_source_paths(node: object,
                       path: tuple = ()) -> list[tuple]:

    if isinstance(node, dict):
        return [found for key, value in node.items() for found in ([(*path, key)] if key == "src" else _list_source_paths(value, (*path, key)))]
    if isinstance(node, list):
        return [found for index, value in enumerate(node) for found in _list_source_paths(value, (*path, index))]

    return []


def test_a_scene_with_a_picture_not_chosen_yet_is_drawn_with_a_grey_place_defect():
    # Defect: a photo just added had no file yet, and the whole scene went dark with "The source image cannot be decoded".
    # Fix: the scene is drawn with a grey place, "Choose a picture", and the problem names the box that waits.
    run = subprocess.run(["node", str(config.PLAYBOOK_ROOT / "tests" / "support" / "new_scenes.mjs")], text=True, capture_output=True, timeout=60, check=False,
                         input=json.dumps({"entryList": template_catalogue_service.load_template_catalogue(),
                                           "resolutionList": [page_probe.TALL, page_probe.WIDE]}))
    harness.check("the Studio's page code makes the new scenes", run.returncode == 0, run.stderr[-600:])
    case_list, name_list = [], []
    for item in json.loads(run.stdout):
        scene, resolution = item["scene"], tuple(item["resolution"])
        for path in _list_source_paths(scene["data"]):
            node = scene["data"]
            for part in path[:-1]:
                node = node[part]
            node[path[-1]] = ""
        if not unchosen_picture_service.list_unchosen_pictures(template=item["tool"], scene_data=scene["data"]):
            continue
        name = f"{item['tool']} {resolution[0]} wide"
        preview = scene_preview_service.build_scene_preview(scene=scene, resolution=resolution, style_name="dark")
        code_list = [finding["code"] for finding in preview["findings"]]
        is_undrawable = item["tool"] == "svg_drawing"      # a grey place has no pieces to draw: only the sentence is shown
        harness.check(f"{name}: the scene is made, and its problems name the boxes that wait",
                      (preview["timeline"] is None) == is_undrawable and unchosen_picture_service.UNCHOSEN_CODE in code_list, str(preview["findings"])[:400])
        if preview["timeline"] is None:
            continue
        timeline, _ = scene_preview_service.compile_scene_timeline(scene=scene, timing=preview["timing"], resolution=resolution, style_name="dark", fps=15)
        case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"], "seek": 0, "expression": "async () => true"})
        name_list.append(name)
    for name, result in zip(name_list, page_probe.probe_results(case_list)):
        harness.check(f"{name}: the page draws it", result.get("value") is True, str(result.get("error"))[:400])
