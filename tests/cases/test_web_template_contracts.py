"""Each web template page has a contract, its example passes it, and a scene that breaks it is refused by name."""

import copy
import json
import math
import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from models.web_template_spec import WebTemplateSpec
from schemas.visual_spec import VisualSpec
from services import agenda_return_service
from services import picture_source_service
from services import presenter_place_service
from services import scene_render_service
from services import timeline_compile_service
from services import web_template_catalogue_service
from services import web_template_contract_service
from validators import scene_validator

CROSS_OUT_RGB = (248, 113, 113)                               # theme.CROSS_OUT of the default dark look
SUCCESS_RGB = (74, 222, 128)                                  # the dark look's success green (#4ade80)
COLOUR_DISTANCE = 40                                          # a pixel this close to a colour is drawn in it


def _check_example(template: str,
                   data: dict | None = None,
                   events: list[dict] | None = None) -> ValidationReport:
    contract = web_template_contract_service.load_web_template_contracts()[template]
    report = ValidationReport(subject=template)
    web_template_contract_service.check_scene(template=template,
                                              scene_data=data if data is not None else contract.example["data"],
                                              events=events if events is not None else contract.example["events"],
                                              report=report)

    return report


def test_every_page_has_a_contract():
    page_names = {path.stem for path in config.WEB_TEMPLATES_DIR.glob("*.html")}
    contract_names = set(web_template_contract_service.load_web_template_contracts())
    harness.check("every web template page has a contract file", page_names == contract_names,
                  f"pages without one: {sorted(page_names - contract_names)}; "
                  f"contracts without a page: {sorted(contract_names - page_names)}")
    contract_list = list(web_template_contract_service.load_web_template_contracts().values())
    harness.check("each contract is read into a WebTemplateSpec",
                  all(isinstance(contract, WebTemplateSpec) for contract in contract_list), contract_list[:1])


def test_every_example_passes_its_own_contract():
    for template in web_template_contract_service.load_web_template_contracts():
        report = _check_example(template=template)
        harness.check(f"{template}'s example passes", report.ok, [finding.as_dict() for finding in report.findings])


def test_no_example_names_a_picture_the_program_does_not_ship_defect():
    # Defect: three picture tools opened on a black screen, since their examples named a user's own pictures
    # (`resource:`) that no new project has. Fix: examples name pictures the program ships (`sample:`).
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        text = json.dumps(contract.example["data"])
        harness.check(f"{template}'s example names no picture of the user's", '"resource:' not in text, text)
        sample_list = [part.split('"', 1)[0] for part in text.split('"sample:')[1:]]
        missing = [name for name in sample_list if not (picture_source_service.SAMPLES_DIR / name).is_file()]
        harness.check(f"{template}'s example pictures ship with the program", not missing, str(missing))


def test_a_clock_start_of_the_wrong_kind_for_its_mode_is_refused_defect():
    # Defect: a clock set to show the time of day kept a start of 30, and a countdown kept the text 09:00; the page drew
    # nonsense for both and nothing said so. Fix: the contract says a clock's start is a time like 09:00 and a countdown's or
    # a stopwatch's is a number of seconds.
    clock_report = _check_example("clock", data={"mode": "clock", "start": 30}, events=[])
    harness.check("a clock with a number for its start is refused", not clock_report.ok, clock_report.render_summary())
    countdown_report = _check_example("clock", data={"mode": "countdown", "start": "09:00"}, events=[])
    harness.check("a countdown with a time of day for its start is refused", not countdown_report.ok,
                  countdown_report.render_summary())
    stopwatch_report = _check_example("clock", data={"mode": "stopwatch", "start": "09:00"}, events=[])
    harness.check("a stopwatch with a time of day for its start is refused", not stopwatch_report.ok,
                  stopwatch_report.render_summary())
    for mode, start in (("clock", "09:00"), ("countdown", 30), ("stopwatch", 0)):
        report = _check_example("clock", data={"mode": mode, "start": start}, events=[])
        harness.check(f"a {mode} with the right kind of start passes", report.ok, report.render_summary())


def test_a_board_path_piece_colour_the_hint_does_not_list_is_refused_defect():
    # Defect: a piece coloured "purple" was accepted ("Colour changed.") and drawn in another colour. Fix: the contract takes
    # one of the four colour names or #rrggbb, as its hint says.
    example = web_template_contract_service.load_web_template_contracts()["board_path"].example
    for colour, is_right in (("purple", False), ("#2563eb", True), ("danger", True), ("#12345", False)):
        data = copy.deepcopy(example["data"])
        data["pieces"][0]["colour"] = colour
        report = _check_example("board_path", data=data, events=example["events"])
        harness.check(f"a piece coloured {colour} is {'accepted' if is_right else 'refused'}", report.ok == is_right, report.render_summary())


def test_a_brush_photo_place_hint_says_it_is_an_example_defect():
    # Defect: the grey line under a box holding 0.395 read "0.12 is 12% from the photo's left edge", as if it described the box.
    # Fix: each such line first says the box takes a number from 0 to 1, then gives its example.
    text = (config.WEB_TEMPLATES_DIR / "brush_photo.contract.json").read_text(encoding="utf-8")
    hint_list = re.findall(r'"hint": "([^"]*\d%[^"]*)"', text)
    harness.check("the brush photo has place hints with an example", len(hint_list) > 0, str(len(hint_list)))
    harness.check("each place hint starts by saying the box takes a number from 0 to 1",
                  all(hint.startswith("A number from 0 to 1: ") for hint in hint_list), str(hint_list))


def test_a_split_title_colour_that_is_no_hex_colour_is_refused_defect():
    # Defect: a right colour typed half ("#12") was accepted ("Right colour changed.") and the right half of the card went blank.
    # Fix: the contract takes #rrggbb or nothing, as its hint says.
    example = web_template_contract_service.load_web_template_contracts()["split_title"].example
    for colour, is_right in (("#12", False), ("#2563eb", True), ("", True), ("red", False)):
        data = copy.deepcopy(example["data"])
        data["right_colour"] = colour
        report = _check_example("split_title", data=data, events=example["events"])
        harness.check(f"a right colour of {colour!r} is {'accepted' if is_right else 'refused'}", report.ok == is_right,
                      report.render_summary())


def test_no_tool_field_is_named_like_the_scene_title_boxes_defect():
    # Defect: a split title's own line was called "Line under the title", as the scene title's line is, so a person typed in the
    # wrong one of two boxes with one name.
    taken = {"Scene title", "Line under the title", "Name in the scene list"}
    clashes = []
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        for name, field in contract.data_schema.get("properties", {}).items():
            if isinstance(field, dict) and field.get("title") in taken:
                clashes.append((template, name, field["title"]))
    harness.check("no tool field has the title of a scene title box", clashes == [], str(clashes))


def test_an_unknown_sample_recording_says_how_to_use_a_recording_of_ones_own_defect():
    # Defect: "sample:my-video.mp4" was refused with a list of the program's samples and no word on where a person's own
    # recording goes. Fix: the refusal also says to add it under Picture and choose A recording you added.
    report = ValidationReport(subject="sample")
    found = picture_source_service._resolve_sample(name="my-video.mp4", report=report)
    summary = report.render_summary()
    harness.check("an unknown sample is refused", found is None and not report.ok, summary)
    harness.check("the refusal says where an own recording is added", "Add your own pictures and recordings" in summary
                  and "A recording you added" in summary, summary)


def test_a_station_or_a_stage_with_no_name_is_refused_defect():
    # Defect: a conveyor's station or a cycle's stage added with an empty name was accepted and drawn as an empty box.
    # Fix: the contract wants at least one character in each name.
    conveyor = web_template_contract_service.load_web_template_contracts()["conveyor"].example["data"]
    station_data = copy.deepcopy(conveyor)
    station_data["stations"][0]["label"] = ""
    station_report = _check_example("conveyor", data=station_data, events=[])
    harness.check("a station with no name is refused", not station_report.ok, station_report.render_summary())
    cycle = web_template_contract_service.load_web_template_contracts()["cycle"].example["data"]
    stage_data = copy.deepcopy(cycle)
    stage_data["stages"][0]["name"] = ""
    stage_report = _check_example("cycle", data=stage_data, events=[])
    harness.check("a stage with no name is refused", not stage_report.ok, stage_report.render_summary())


def test_a_box_a_level_or_a_task_with_no_name_or_a_number_below_zero_is_refused_defect():
    # Defect: a flowchart box, a funnel level or a gantt task added with an empty name was accepted and drawn as an empty
    # shape, and a funnel level's number below 0 or a gantt task of length 0 was taken.
    # Fix: the contracts want at least one character in each name, a level's number of 0 or more and a length above 0.
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for template, list_key, text_key in (("flowchart", "nodes", "label"), ("funnel", "levels", "name"), ("gantt", "tasks", "name")):
        data = copy.deepcopy(contract_dict[template].example["data"])
        data[list_key][0][text_key] = ""
        report = _check_example(template, data=data, events=[])
        harness.check(f"a {template} item with no {text_key} is refused", not report.ok, report.render_summary())
    funnel_data = copy.deepcopy(contract_dict["funnel"].example["data"])
    funnel_data["levels"][1]["value"] = -20
    funnel_report = _check_example("funnel", data=funnel_data, events=[])
    harness.check("a funnel level with a number below 0 is refused", not funnel_report.ok, funnel_report.render_summary())
    gantt_data = copy.deepcopy(contract_dict["gantt"].example["data"])
    gantt_data["tasks"][0]["length"] = 0
    gantt_report = _check_example("gantt", data=gantt_data, events=[])
    harness.check("a gantt task with a length of 0 is refused", not gantt_report.ok, gantt_report.render_summary())
    for template in ("flowchart", "funnel", "gantt"):
        report = _check_example(template, data=contract_dict[template].example["data"], events=contract_dict[template].example["events"])
        harness.check(f"the {template} example still passes", report.ok, report.render_summary())


def test_a_gauge_of_bars_with_no_bar_and_an_item_with_no_name_are_refused_defect():
    # Defect: a gauge set to "bars" with no bar passed the check and the page failed ("Cannot read properties of undefined"), and a
    # place, node, commit, bar or the sweep's items with an empty name were accepted and drawn as empty boxes.
    # Fix: an `allOf` pair wants at least one bar for bars, and each name has `minLength` 1.
    contract_dict = web_template_contract_service.load_web_template_contracts()
    bars_report = _check_example("gauge", data={"kind": "bars"}, events=[])
    harness.check("a gauge of bars with no bars is refused", not bars_report.ok, bars_report.render_summary())
    empty_report = _check_example("gauge", data={"kind": "bars", "bars": []}, events=[])
    harness.check("a gauge of bars with an empty list of bars is refused", not empty_report.ok, empty_report.render_summary())
    dial_report = _check_example("gauge", data={"kind": "dial", "zones": []}, events=[])
    harness.check("a dial needs no bars", dial_report.ok, dial_report.render_summary())
    named_list = (("globe", "places", "label"), ("graph_walk", "nodes", "label"), ("git_history", "commits", "message"),
                  ("isometric", "tiles", "label"), ("state_machine", "states", "label"), ("sankey", "nodes", "name"),
                  ("map", "places", "label"), ("venn", "sets", "name"), ("venn", "items", "text"), ("pie", "slices", "label"),
                  ("kinetic_text", "phrases", "text"), ("racing_bars", "items", "name"), ("layer_stack", "layers", "name"),
                  ("matrix", "items", "text"))
    for template, list_key, text_key in named_list:
        data = copy.deepcopy(contract_dict[template].example["data"])
        data[list_key][0][text_key] = ""
        report = _check_example(template, data=data, events=[])
        harness.check(f"a {template} item of {list_key} with no {text_key} is refused", not report.ok, report.render_summary())
    for template in ("gauge", "globe", "graph_walk", "git_history", "isometric", "state_machine", "sankey", "map", "venn", "pie",
                     "kinetic_text", "racing_bars", "layer_stack", "matrix"):
        report = _check_example(template, data=contract_dict[template].example["data"], events=contract_dict[template].example["events"])
        harness.check(f"the {template} example still passes", report.ok, report.render_summary())


def test_an_event_naming_a_missing_node_is_refused():
    contract = web_template_contract_service.load_web_template_contracts()["flowchart"]
    events = [{"animation": 1, "action": "show", "targets": ["start", "nowhere"]}]
    report = _check_example(template="flowchart", data=contract.example["data"], events=events)
    codes = [finding.code for finding in report.findings]
    harness.check("the unknown node is named", codes == ["EVENT_TARGET_UNKNOWN"] and "nowhere" in report.findings[0].detail,
                  codes)


def test_an_action_the_template_lacks_is_refused():
    contract = web_template_contract_service.load_web_template_contracts()["tree"]
    events = [{"animation": 1, "action": "swap", "targets": ["site"]}]
    report = _check_example(template="tree", data=contract.example["data"], events=events)
    harness.check("the action is refused with the list of known ones",
                  [finding.code for finding in report.findings] == ["UNKNOWN_ACTION"]
                  and "walk" in report.findings[0].fix, report.findings)


def test_a_web_scene_with_no_web_data_is_told_its_actions_too():
    # Defect: a flowchart scene written in the diagram's form was repaired for `web_data` alone, then refused for each
    # `connect` event, one finding at a time. Fix: the first finding names the template's actions as well.
    spec = VisualSpec.model_validate({"template": "flowchart", "header": "x", "animations": [
        {"animation": 1, "events": [{"action": "show", "targets": ["a"]}]}]})
    scene = {"slug": "s01-a", "animations": [{"index": 1, "start": 0.0, "end": 4.0}], "duration": 4.0}
    timeline, report = timeline_compile_service.compile_timeline(spec, scene, (1920, 1080), 30)
    harness.check("the fix lists the flowchart's actions and says connect is the diagram's",
                  timeline is None and "show, highlight, send" in report.findings[0].fix
                  and "`connect`" in report.findings[0].fix, report.render_summary())


def test_a_list_over_its_limit_is_named_by_its_size_and_limit():
    # Defect: a tree with ten children at its root was refused with the whole list pasted into the finding and a fix that
    # said only "the shape the catalogue shows"; the limit of five was nowhere in it. Fix: the finding says the size and the
    # limit, and what to do.
    contract = web_template_contract_service.load_web_template_contracts()["tree"]
    data = {**contract.example["data"]}
    root = dict(data["root"]); root["children"] = [{"id": f"n{number}", "label": f"file {number}"} for number in range(10)]
    data["root"] = root
    report = ValidationReport("tree")
    web_template_contract_service.check_scene(template="tree", scene_data=data, events=[], report=report)
    finding = report.findings[0]
    harness.check("the size and the limit are named, the list is not pasted",
                  "10 items, at most 5" in finding.detail and "n9" not in finding.detail
                  and "group some" in finding.fix, finding.detail + " | " + finding.fix)


def test_a_motion_scenes_diagram_actions_are_read_as_its_own():
    # Defect: designers wrote `hide`, `focus` and `say` events in motion scenes (rounds 12 and 13) and whole scenes were
    # refused for them, one finding at a time. Fix: `hide` and `say` are read as the moves they mean, `focus` as a highlight,
    # and `reset_view` is dropped.
    data = {"objects": [{"id": "a", "src": "icon:cpu", "width": 300, "height": 300, "x": 600, "y": 500}], "moves": []}
    events = [{"animation": 1, "action": "show", "targets": ["a"]}, {"animation": 2, "action": "hide", "targets": ["a"]},
              {"animation": 2, "action": "say", "targets": ["a"], "text": "Done"},
              {"animation": 3, "action": "focus", "targets": ["a"]}, {"animation": 3, "action": "reset_view", "targets": []}]
    new_data, new_events = timeline_compile_service._adapt_motion_events(data, events)
    harness.check("hide and say became moves, focus a highlight, reset_view went",
                  [event["action"] for event in new_events] == ["show", "highlight"]
                  and [move["kind"] for move in new_data["moves"]] == ["vanish", "say"], str(new_data) + str(new_events))
    report = ValidationReport("motion")
    web_template_contract_service.check_scene(template="motion", scene_data=new_data, events=new_events, report=report)
    harness.check("the adapted scene passes the contract", report.ok, report.render_summary())


def test_a_say_event_is_told_to_be_a_move():
    # Defect: two scenes were refused for a `say` event, and the finding's fix listed the actions without saying that a
    # speech bubble is a move. Fix: a motion scene's `say` event is told to be an entry of `moves`.
    contract = web_template_contract_service.load_web_template_contracts()["motion"]
    events = [{"animation": 1, "action": "say", "targets": ["barista"]}]
    report = _check_example(template="motion", data=contract.example["data"], events=events)
    harness.check("the fix says say is a move", [finding.code for finding in report.findings] == ["UNKNOWN_ACTION"]
                  and "entry of `moves`" in report.findings[0].fix, report.findings)


def test_data_of_the_wrong_shape_is_refused_before_its_events():
    contract = web_template_contract_service.load_web_template_contracts()["pie"]
    data = copy.deepcopy(contract.example["data"])
    data["slices"] = data["slices"][:1]
    report = _check_example(template="pie", data=data)
    harness.check("one slice is too few for a pie", [finding.code for finding in report.findings] == ["SPEC_SCHEMA"],
                  report.findings)


def test_ids_in_a_tree_are_found_at_every_depth():
    contract = web_template_contract_service.load_web_template_contracts()["tree"]
    id_list = web_template_contract_service.resolve_ids(id_path="root..id", scene_data=contract.example["data"])
    harness.check("the leaves are found under the root", {"site", "src", "app", "public", "index"} == set(id_list),
                  id_list)


def test_a_memory_slot_can_be_lit_and_an_unknown_name_is_refused_defect():
    # Defect: a memory scene that lit a variable of a frame (`highlight` on the slot `who`, as the page and the contract
    # allow) was refused with "names who", so no video could be made from it. Fix: the slots' ids are read from the
    # frames, so a slot can be named and a name that is no frame, slot or object is still refused.
    contract = web_template_contract_service.load_web_template_contracts()["memory"]
    id_list = web_template_contract_service.resolve_ids(id_path=contract.id_paths["slot"],
                                                        scene_data=contract.example["data"])
    harness.check("the slots of every frame are ids", id_list == ["count", "user", "who"], id_list)
    lit_report = _check_example("memory", events=[{"animation": 1, "action": "highlight", "targets": ["who", "main"]}])
    harness.check("a slot and a frame can be lit", lit_report.is_acceptable, lit_report.render_summary())
    wrong_report = _check_example("memory", events=[{"animation": 1, "action": "highlight", "targets": ["nobody"]}])
    harness.check("a name that is no part is refused", not wrong_report.is_acceptable and "nobody" in wrong_report.render_summary(),
                  wrong_report.render_summary())


def test_the_keys_of_an_object_are_ids():
    data = {"quadrants": {"top_left": "Quick wins", "top_right": "Big bets"}, "items": []}
    id_list = web_template_contract_service.resolve_ids(id_path="quadrants{}", scene_data=data)
    harness.check("a named quadrant can be lit; an unnamed one is not an id", id_list == ["top_left", "top_right"],
                  id_list)


def _compile_spec(spec: dict) -> tuple[dict | None, ValidationReport]:
    animations = [{"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2} for index in (1, 2, 3)]
    scene = {"slug": "s01-web", "duration": 6.0, "animations": animations}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (1920, 1080), 30)


LINKED_LIST_SPEC = {"template": "linked_list", "header": "Inserting a node",
                    "web_data": {"values": [3, 7, 12], "show_null": True},
                    "animations": [{"animation": 1, "events": [{"action": "show"},
                                                     {"action": "point", "targets": ["head", 0]}]},
                              {"animation": 2, "events": [{"action": "insert", "targets": [1, 5]}]},
                              {"animation": 3, "events": [{"action": "point", "targets": ["head", None]}]}]}


def test_a_web_scene_compiles_to_the_timeline_its_page_reads():
    timeline, report = _compile_spec(spec=LINKED_LIST_SPEC)
    harness.check("the linked list spec compiles", report.ok, [finding.as_dict() for finding in report.findings])
    harness.check("its data reaches the page as given", timeline["data"] == LINKED_LIST_SPEC["web_data"],
                  timeline["data"])
    expected_event_list = [{"animation": 1, "action": "show", "targets": []},
                           {"animation": 1, "action": "point", "targets": ["head", 0]},
                           {"animation": 2, "action": "insert", "targets": [1, 5]},
                           {"animation": 3, "action": "point", "targets": ["head", None]}]
    harness.check("its events keep their numbers and null", timeline["events"] == expected_event_list,
                  timeline["events"])


def test_a_web_scene_without_its_data_or_with_another_templates_action_is_refused():
    no_data = copy.deepcopy(LINKED_LIST_SPEC)
    del no_data["web_data"]
    _, report = _compile_spec(spec=no_data)
    harness.check("a missing web_data is named", [finding.code for finding in report.findings] == ["SPEC_SCHEMA"]
                  and "web_data" in report.findings[0].detail, report.findings)
    wrong_action = copy.deepcopy(LINKED_LIST_SPEC)
    wrong_action["animations"][1]["events"] = [{"action": "swap", "targets": [0, 1]}]
    _, report = _compile_spec(spec=wrong_action)
    harness.check("an array's swap is refused in a linked list",
                  [finding.code for finding in report.findings] == ["UNKNOWN_ACTION"], report.findings)


def test_the_web_template_instructions_match_the_contracts():
    for path, render in ((web_template_catalogue_service.CHOICES_FILE, web_template_catalogue_service.render_choices),
                         (web_template_catalogue_service.CATALOGUE_FILE,
                          web_template_catalogue_service.render_catalogue)):
        harness.check(f"{path.name} is written from the contracts",
                      path.is_file() and path.read_text(encoding="utf-8") == render(),
                      "run `mvs export-schemas` after changing a web template's contract")


def _count_pixels_near(frame_path: Path,
                       box: list[float],
                       colour: tuple[int, int, int]) -> int:
    """Give me how many pixels inside a box of a frame are drawn in `colour`."""

    left, top, right, bottom = (int(round(value)) for value in box)
    pixels = np.asarray(Image.open(frame_path).convert("RGB"))[top:bottom, left:right].astype(float)
    distance = np.sqrt(((pixels - np.array(colour, dtype=float)) ** 2).sum(axis=2))

    return int((distance < COLOUR_DISTANCE).sum())


def test_an_array_crosses_out_the_cells_a_search_drops_defect():
    # Defect: an array could not show the half a binary search drops, so the director drew binary search with `log`,
    # which is not for an array being searched. Fix: `data_structure` takes `cross_out`: a red line across each named
    # cell, which is dimmed and stays readable.
    spec = {"template": "data_structure", "header": "Binary search",
            "web_data": {"kind": "array", "values": [2, 5, 8, 12, 16, 23, 38]},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "point", "targets": ["mid", 3]}]},
                      {"animation": 2, "events": [{"action": "cross_out", "targets": [0, 1, 2, 3]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.4}, {"index": 2, "start": 1.6, "end": 2.6}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-search", "duration": 3.0, "animations": animations},
                                                                 (1920, 1080), 15)
    harness.check("an array's cross_out compiles", report.ok, [finding.as_dict() for finding in report.findings])
    if not report.ok:
        return
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("it renders", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    first_keyframe, last_keyframe = sorted((scene_dir / "keyframes").glob("t*.png"))
    # cell:1 holds 2 (crossed out in animation 2), cell:6 holds 23 (never crossed out)
    red_by_moment = {"crossed cell, animation 1": _count_pixels_near(first_keyframe, boxes["cell:1"], CROSS_OUT_RGB),
                     "crossed cell, animation 2": _count_pixels_near(last_keyframe, boxes["cell:1"], CROSS_OUT_RGB),
                     "kept cell, animation 2": _count_pixels_near(last_keyframe, boxes["cell:6"], CROSS_OUT_RGB)}
    harness.check("the red line crosses the dropped cell only, from its animation on, and its number is still listed",
                  red_by_moment["crossed cell, animation 1"] == 0 and red_by_moment["crossed cell, animation 2"] > 20
                  and red_by_moment["kept cell, animation 2"] == 0 and "cell:1" in boxes, str(red_by_moment))


def _render_web_scene(spec: dict,
                      animations: list[dict],
                      duration: float,
                      resolution: tuple[int, int] = (1920, 1080),
                      presenter_box: dict | None = None,
                      presenter_face: dict | None = None,
                      layout_only: bool = False) -> Path:
    """Compile and render a web scene through the program's own steps, at 1920 x 1080 unless `resolution` says
    another, beside the presenter's box or her round face when one is given, and give me its folder. With
    `layout_only`, the render writes the layout report and the keyframes and no video, about five times sooner: for a
    test that reads no frame of the video."""

    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-web", "duration": duration,
                                                                  "animations": animations}, resolution, 15)
    harness.check(f"{spec['template']} compiles", report.ok, [finding.as_dict() for finding in report.findings])
    if timeline is None:                                       # the refusal is recorded above; there is nothing to render
        return Path(tempfile.mkdtemp())
    if presenter_box is not None:
        timeline["presenterBox"] = presenter_box               # as scene_build_service adds it for a presenter's video
    if presenter_face is not None:
        timeline["presenterFace"] = presenter_face             # a tall video's small round face at the top right
    if layout_only:
        timeline["layoutOnly"] = True
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"{spec['template']} renders", rendered["ok"], rendered["error"])

    return scene_dir


def _measure_row_width(texts: list[dict]) -> float:
    """Give me about how wide a row of array cells is, in pixels: its first to its last number's centre, plus a cell."""

    centres = sorted((text["box"][0] + text["box"][2]) / 2 for text in texts if text["id"].startswith("cell:"))
    pitch = (centres[-1] - centres[0]) / (len(centres) - 1)

    return centres[-1] - centres[0] + pitch


def _measure_found_cell(frame_path: Path,
                       number_box: list[float]) -> tuple[float, float]:
    """Give me, around a cell's number, the share of pixels in the success green and the gap in brightness between
    the number's ink and the cell's fill (0 to 255)."""

    left, top, right, bottom = (int(round(value)) for value in number_box)
    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)
    around = pixels[top - 12:bottom + 12, left - 12:right + 12]
    green_share = float((np.sqrt(((around - np.array(SUCCESS_RGB)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).mean())
    brightness = pixels[top:bottom, left:right].mean(axis=2)

    return green_share, float(np.percentile(brightness, 95) - np.percentile(brightness, 5))


def test_twenty_numbers_fit_one_array_and_seven_fill_more_than_half_the_frame_defect():
    # Defect: an array held at most 12 cells of a fixed 120 px, so a 16-number example went to model-written code,
    # and 7 cells filled less than half the frame's width. Fix: the cells are sized to the frame: up to 20 across it
    # (a stack 10 up it), and a short array's cells grow up to 180 px.
    for kind, count, is_ok in (("array", 20, True), ("array", 21, False), ("queue", 20, True), ("stack", 10, True),
                               ("stack", 11, False)):
        report = _check_example(template="data_structure", data={"kind": kind, "values": list(range(count))}, events=[])
        harness.check(f"a {kind} of {count} values is {'kept' if is_ok else 'refused'}", report.ok == is_ok,
                      report.findings)
    values = [2, 5, 8, 12, 16, 21, 25, 30, 37, 41, 45, 50, 56, 63, 70, 78, 85, 91, 99, 1000]
    spec = {"template": "data_structure", "header": "Twenty numbers",
            "web_data": {"kind": "array", "values": values, "show_indexes": True},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "point", "targets": ["low", 0]},
                                             {"action": "point", "targets": ["high", 19]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 6.0}], duration=6.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    cells = [text for text in layout["snapshots"][-1]["texts"] if text["id"].startswith("cell:")]
    harness.check("all 20 numbers are drawn inside the frame", len(cells) == 20
                  and all(text["box"][0] > 40 and text["box"][2] < 1880 for text in cells), str(len(cells)))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("no number is too small, cut or on another", report.ok, report.render_summary())
    seven = {"template": "data_structure", "header": "Seven numbers",
             "web_data": {"kind": "array", "values": [4, 9, 15, 23, 42, 57, 81]},
             "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    seven_dir = _render_web_scene(spec=seven, animations=[{"index": 1, "start": 0.0, "end": 3.0}], duration=3.6)
    texts = json.loads((seven_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]
    row_width = _measure_row_width(texts=texts["texts"])
    harness.check("seven cells fill more than half the frame's width", row_width > 960, f"{row_width:.0f} px")


def test_a_found_cell_is_filled_green_with_its_number_readable_defect():
    # Defect: the cell a search found got a thin green border and a pale green tint, its number faint on it, so the
    # find barely showed. Fix: `done` fills the cell green and writes its number in the background's colour.
    spec = {"template": "data_structure", "header": "Found",
            "web_data": {"kind": "array", "values": [4, 9, 15, 23, 42, 57, 81]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "done", "targets": [4]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 2.6}, {"index": 2, "start": 2.8, "end": 4.0}]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=4.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    number_box = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}["cell:5"]
    green_share, ink_gap = _measure_found_cell(frame_path=sorted((scene_dir / "keyframes").glob("t*.png"))[-1],
                                              number_box=number_box)
    harness.check("the found cell is filled green and its number stands out of the fill", green_share > 0.5
                  and ink_gap > 80, f"green share {green_share:.2f}, ink gap {ink_gap:.0f}")


def test_an_array_counts_its_looks_in_a_counter_defect():
    # Defect: an array had nothing to count with, so a search that said "found in three looks" was drawn with
    # model-written code, which drew its counter twice. Fix: `counters` in the data and a `count` action.
    spec = {"template": "data_structure", "header": "Counting looks",
            "web_data": {"kind": "array", "values": [4, 9, 15, 23, 42],
                         "counters": [{"id": "looks", "label": "Looks", "value": 0}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "highlight", "targets": [2]},
                                             {"action": "count", "targets": ["looks", 1]}]},
                      {"animation": 3, "events": [{"action": "count", "targets": ["looks", 2]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.8}, {"index": 2, "start": 2.0, "end": 3.8},
             {"index": 3, "start": 4.0, "end": 5.0}]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=5.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    shown = [[text["text"] for text in snapshot["texts"] if text["id"] == "counter:looks"]
             for snapshot in layout["eventSnapshots"] + layout["snapshots"]]
    harness.check("the counter reads 0 before the animation's count, then 1, then 2",
                  shown == [["Looks: 0"], ["Looks: 0"], ["Looks: 1"], ["Looks: 2"]], str(shown))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("the counter covers no other text", report.ok, report.render_summary())


def test_a_counter_with_no_name_is_drawn_with_a_dash_defect():
    # Defect: a counter whose name was left empty was drawn as a bare number, so nobody could tell what it counted.
    # Fix: the page draws a dash where the name goes ("–: 0"), and the contract asks for at least one character.
    page = (Path(web_template_contract_service.__file__).resolve().parents[2] / "renderer_web" / "templates" / "data_structure.html").read_text(encoding="utf-8")
    harness.check("the page draws a dash where an empty counter name goes (a clip made before the contract asked for a name)",
                  '`${counter.label || "–"}: ${formatCount(value)}`' in page, "the counter's text is not made with a dash for an empty name")
    spec = {"template": "data_structure", "header": "Counting looks",
            "web_data": {"kind": "array", "values": [4, 9, 15], "counters": [{"id": "looks", "label": "", "value": 0}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    _, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), {"slug": "s01-web", "duration": 2.4,
                                                          "animations": [{"index": 1, "start": 0.0, "end": 1.8}]}, (1920, 1080), 15)
    harness.check("a new scene with an empty counter name is refused: the contract asks for at least one character", not report.ok,
                  str([finding.as_dict() for finding in report.findings]))


def _read_last_boxes(scene_dir: Path) -> dict[str, list[float]]:
    """Give me every text's box at the scene's last animation end, by its id."""

    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))

    return {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}


def _count_pixels_in(pixels: np.ndarray,
                     box: list[float],
                     colour: tuple[int, int, int]) -> int:
    """Give me how many pixels of a frame's box, given as left, top, right, bottom, are drawn in `colour`."""

    left, top, right, bottom = (int(round(value)) for value in box)
    area = pixels[top:bottom, left:right]

    return int((np.sqrt(((area - np.array(colour, dtype=float)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).sum())


def test_a_counter_waits_for_its_pointer_and_a_lit_row_keeps_a_found_name_readable_defect():
    # Defect: round 11's slow search counted each look as its pointer set off, so "Looks" went up half a second before
    # the pointer reached the name; and lighting the whole row turned the found name yellow on its green fill.
    # Fix: a count after a `point` shows when the pointer arrives; a lit found cell keeps its number in the
    # background's colour.
    spec = {"template": "data_structure", "header": "Checking every name",
            "web_data": {"kind": "array", "values": ["ben", "lea", "omar", "kim", "anna", "max"],
                         "counters": [{"id": "looks", "label": "Looks", "value": 0}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "point", "targets": ["look", 0], "at": 0.1},
                                             {"action": "count", "targets": ["looks", 1], "at": 0.12},
                                             {"action": "point", "targets": ["look", 1], "at": 0.5},
                                             {"action": "count", "targets": ["looks", 2], "at": 0.52},
                                             {"action": "done", "targets": [1], "at": 0.9}]},
                      {"animation": 3, "events": [{"action": "highlight", "targets": [0, 1, 2, 3, 4, 5]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.8}, {"index": 2, "start": 2.0, "end": 6.0},
             {"index": 3, "start": 6.2, "end": 7.6}]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=8.2)
    boxes = _read_last_boxes(scene_dir=scene_dir)
    counter_box = boxes["counter:looks"]
    left, top, right, bottom = (int(round(value)) for value in (counter_box[0] - 40, counter_box[1] - 15,
                                                                counter_box[2] + 10, counter_box[3] + 15))
    second_move = 2.0 + 0.5 * 4.0                             # the pointer sets off from "ben" toward "lea"
    counter_at = {moment: _read_frame(scene_dir=scene_dir, second=second)[top:bottom, left:right]
                  for moment, second in (("before", second_move - 0.05), ("moving", second_move + 0.3),
                                         ("arrived", second_move + 0.9))}
    changed_moving = float(np.abs(counter_at["moving"] - counter_at["before"]).max())
    changed_arrived = float(np.abs(counter_at["arrived"] - counter_at["before"]).max())
    harness.check("the counter still reads 1 while the pointer moves, and 2 once it reached the cell",
                  changed_moving < 30 and changed_arrived > 100,
                  f"largest change while moving {changed_moving:.0f}, once arrived {changed_arrived:.0f}")
    green_share, ink_gap = _measure_found_cell(frame_path=sorted((scene_dir / "keyframes").glob("t*.png"))[-1],
                                              number_box=boxes["cell:2"])
    harness.check("in a lit row the found name stands out of its green fill", green_share > 0.4 and ink_gap > 80,
                  f"green share {green_share:.2f}, ink gap {ink_gap:.0f}")


def test_an_isometric_scene_measures_its_labels_inside_the_frame_at_the_first_animations_end_defect():
    # Defect: the isometric page placed its labels with a camera three.js updates only when it draws, so on the page's
    # first seek (the first animation's end) every label was measured far outside the frame while the video showed them
    # right, and a scene of five devices was refused as text outside the picture. Fix: the camera is updated once set.
    tiles = [{"id": tile_id, "label": label, "object": kind, "column": column, "row": 0}
             for column, (tile_id, label, kind) in enumerate([("pc", "A laptop", "laptop"), ("a", "Router A", "router"),
                                                               ("b", "Router B", "router"), ("c", "Router C", "router"),
                                                               ("srv", "A server", "server")])]
    links = [{"from": first["id"], "to": second["id"]} for first, second in zip(tiles, tiles[1:])]
    spec = {"template": "isometric", "header": "Five devices", "web_data": {"tiles": tiles, "links": links},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": [tile["id"] for tile in tiles]}]},
                      {"animation": 2, "events": [{"action": "highlight", "targets": ["b"]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 4.0},
                                                    {"index": 2, "start": 4.2, "end": 5.4}], duration=6.0)
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("every label is inside the frame at every animation's end", report.ok, report.render_summary())


LAYER_STACK_DATA = {"layers": [{"id": "screen", "name": "Screen", "note": "the form"},
                               {"id": "logic", "name": "Logic", "note": "checks the note"},
                               {"id": "store", "name": "Store", "note": "rows and keys"},
                               {"id": "disk", "name": "Disk", "note": "blocks"}]}
CHIP_PX = 26                                                  # the page's header chip width on a stack of 4 layers


def _count_packet_headers(frame_path: Path,
                          payload_box: list[float]) -> int:
    """Give me how many header chips sit left of a packet's text in a frame: past the light padding round the text,
    the run of pixels that differ from the layer's fill, in chip widths."""

    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)
    row = int(round((payload_box[1] + payload_box[3]) / 2))
    x = int(round(payload_box[0])) - 2
    padding = pixels[row, x]                                  # the packet's light background, left of its text
    fill = pixels[row, x - 160]                               # inside the layer box, clear of its name and the chips
    while np.sqrt(((pixels[row, x] - padding) ** 2).sum()) < COLOUR_DISTANCE:
        x -= 1
    run = 0
    while np.sqrt(((pixels[row, x - run] - fill) ** 2).sum()) > COLOUR_DISTANCE:
        run += 1

    return round(run / CHIP_PX)


def _find_nearest_layer(texts: list[dict],
                        payload_box: list[float]) -> str:
    """Give me the id of the layer whose name sits nearest the packet's height."""

    centre = (payload_box[1] + payload_box[3]) / 2
    name_list = [text for text in texts if text["id"].startswith("layer:0:")]
    nearest = min(name_list, key=lambda text: abs((text["box"][1] + text["box"][3]) / 2 - centre))

    return nearest["id"].split(":")[2]


def test_a_packet_steps_down_one_layer_per_animation_defect():
    # Defect: `down` moved the packet through every layer in one animation, so a script that named one layer per animation
    # ("the logic layer checks it", next animation "the store layer files it") saw the picture run ahead of its words.
    # Fix: `down` takes a layer id after the packet text and stops there with the headers down to it; the next `down`
    # of the same text goes on from where it stopped. A layer the data lacks, or one already passed, is refused.
    spec = {"template": "layer_stack", "header": "Saving a note", "web_data": LAYER_STACK_DATA,
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "down", "targets": ["save note", "logic"]}]},
                      {"animation": 3, "events": [{"action": "down", "targets": ["save note", "store"]}]},
                      {"animation": 4, "events": [{"action": "down", "targets": ["save note"]}]}]}
    animations = [{"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2} for index in (1, 2, 3, 4)]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=8.4)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    where_list = []
    for snapshot, keyframe in zip(layout["snapshots"][1:], keyframe_list[1:]):
        payload_box = {text["id"]: text["box"] for text in snapshot["texts"]}["packet:save note"]
        where_list.append((_find_nearest_layer(texts=snapshot["texts"], payload_box=payload_box),
                           _count_packet_headers(frame_path=keyframe, payload_box=payload_box)))
    harness.check("the packet stops at logic with 2 headers, then store with 3, then the bottom with 4",
                  where_list == [("logic", 2), ("store", 3), ("disk", 4)], str(where_list))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("the stopped packet covers no layer's name or note", report.ok, report.render_summary())

    unknown = copy.deepcopy(spec)
    unknown["animations"] = spec["animations"][:2] + [{"animation": 3, "events": [{"action": "down", "targets": ["save note",
                                                                                                    "cache"]}]}]
    _, report = _compile_spec(spec=unknown)
    harness.check("a layer the data lacks is refused by name", harness.codes(report) == {"EVENT_TARGET_UNKNOWN"}
                  and "cache" in report.findings[0].detail, report.findings)
    backwards = copy.deepcopy(unknown)
    backwards["animations"][2]["events"][0]["targets"] = ["save note", "screen"]
    _, report = _compile_spec(spec=backwards)
    harness.check("a step back up to a layer already passed is refused", harness.codes(report) == {"PACKET_ALREADY_PAST"}
                  and "logic" in report.findings[0].fix, report.findings)
    again = copy.deepcopy(backwards)
    again["animations"][2]["events"][0]["targets"] = ["save note", "logic"]
    _, report = _compile_spec(spec=again)
    harness.check("a second stop at the layer the packet is at is taken", report.ok, report.findings)
    fresh = copy.deepcopy(backwards)
    fresh["animations"][2]["events"][0]["targets"] = ["load note", "screen"]
    _, report = _compile_spec(spec=fresh)
    harness.check("another packet text starts a new packet from the top", report.ok, report.findings)


def test_a_single_stack_names_whose_stack_it_is_defect():
    # Defect: a single stack had no place for whose it was; `labels` took two names and was drawn only for a pair,
    # so a scene of the laptop's stack and one of the server's looked the same. Fix: `labels` holds one name per
    # stack, one for a single stack, drawn above it; a pair still takes two.
    data = {**LAYER_STACK_DATA, "labels": ["Office PC"]}
    spec = {"template": "layer_stack", "header": "One stack", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "down", "targets": ["save note"]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 1.8},
                                                    {"index": 2, "start": 2.0, "end": 4.0}], duration=4.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    label_box = boxes.get("label:0")
    first_name_box = boxes["layer:0:screen"]
    harness.check("the name is drawn above the stack, centred over it",
                  label_box is not None and label_box[3] < first_name_box[1]
                  and abs((label_box[0] + label_box[2]) / 2 - 960) < 20, f"label {label_box}, top layer {first_name_box}")
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("the name covers nothing and stays inside the frame", report.ok, report.render_summary())
    for is_pair, label_list, is_ok in ((False, ["Office PC", "Server"], False), (True, ["Office PC"], False),
                                       (True, ["Office PC", "Server"], True)):
        pair_data = {**LAYER_STACK_DATA, "pair": is_pair, "labels": label_list}
        report = _check_example(template="layer_stack", data=pair_data, events=[])
        harness.check(f"{len(label_list)} label(s) {'with' if is_pair else 'without'} a pair is "
                      f"{'kept' if is_ok else 'refused'}", report.ok == is_ok, report.findings)


def test_a_repeated_id_is_refused():
    contract = web_template_contract_service.load_web_template_contracts()["terminal"]
    data = copy.deepcopy(contract.example["data"])
    data["lines"][1]["id"] = data["lines"][0]["id"]
    report = _check_example(template="terminal", data=data, events=[])
    harness.check("the repeated line id is named", [finding.code for finding in report.findings] == ["DUPLICATE_ID"],
                  report.findings)


MOTION_BACKGROUND_RGB = (32, 32, 32)                           # a plain backdrop, so any other pixel is drawn on it
DRAWN_DISTANCE = 60                                            # a pixel this far from the backdrop is something drawn


def _count_drawn_pixels(scene_dir: Path,
                        second: float,
                        box: tuple[int, int, int, int]) -> int:
    """Give me how many pixels inside `box` (left, top, right, bottom) of the video's frame at `second` differ from
    the plain backdrop."""

    frame_path = scene_dir / f"frame-{second:.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(scene_dir / "video.mp4"),
                    "-frames:v", "1", str(frame_path)], check=True)
    left, top, right, bottom = box
    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)[top:bottom, left:right]

    return int((np.sqrt(((pixels - np.array(MOTION_BACKGROUND_RGB)) ** 2).sum(axis=2)) > DRAWN_DISTANCE).sum())


def test_a_motion_trail_is_drawn_behind_its_mover_and_gone_after_its_animation_defect():
    # Defect: a rising drop's dotted trail faded in whole at the move's start, so the dots stood above the drop before
    # it got there, and the trail stayed to the scene's end, through the names drawn later.
    # Fix: the trail grows behind the mover along its path with its ease, and fades out when the move's animation ends.
    spec = {"template": "motion", "header": "A drop rises",
            "web_data": {"background": {"color": "#202020"},
                         "objects": [{"id": "drop", "src": "object:droplet", "width": 100, "height": 128,
                                      "x": 960, "y": 900}],
                         "moves": [{"object": "drop", "animation": 1, "to": [960, 250], "trail": True, "start": 0,
                                    "length": 1, "ease": "linear"}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": []}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 4.0},
                                                    {"index": 2, "start": 4.2, "end": 6.0}], duration=6.6)
    # halfway, the drop's centre is at y 575 and its picture's top near 511: the column above it is the way still to go
    ahead_count = _count_drawn_pixels(scene_dir=scene_dir, second=2.0, box=(940, 240, 980, 490))
    behind_count = _count_drawn_pixels(scene_dir=scene_dir, second=2.0, box=(940, 660, 980, 900))
    harness.check("no dot stands above the drop while it rises, and dots lie behind it",
                  ahead_count == 0 and behind_count > 50, f"ahead {ahead_count}, behind {behind_count}")
    # in animation 2 the drop sits at the top: the column under it, where the trail ran, is empty again
    after_count = _count_drawn_pixels(scene_dir=scene_dir, second=5.5, box=(940, 420, 980, 900))
    harness.check("the trail is gone once its animation has ended", after_count == 0, f"{after_count} drawn pixels")


def test_a_motion_name_sits_under_its_picture_and_fades_inside_a_bigger_thing_defect():
    # Defect: the name "Cloud" hung 110 px below the cloud, under the clear band of its picture's file; and a drop's
    # name stayed where the drop went into the sea, so the sea covered it.
    # Fix: a name starts under the part of its picture that is not see-through, and fades out while its thing's middle
    # is inside a bigger thing that shows; a thing beside a bigger one keeps its name.
    spec = {"template": "motion", "header": "Into the sea",
            "web_data": {"background": {"color": "#202020"},
                         "objects": [{"id": "cloud", "src": "object:cloud", "width": 600, "height": 380, "x": 420,
                                      "y": 360, "label": "Cloud"},
                                     {"id": "sea", "src": "object:water wave", "width": 500, "height": 420,
                                      "x": 1400, "y": 700, "label": "Sea"},
                                     {"id": "drop", "src": "object:droplet", "width": 90, "height": 115, "x": 1000,
                                      "y": 300, "label": "Our drop"},
                                     {"id": "sun", "src": "object:sun", "width": 160, "height": 160, "x": 1050,
                                      "y": 700, "label": "Sun"}],
                         "moves": [{"object": "drop", "animation": 1, "to": [1400, 720], "start": 0.1, "length": 0.6}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": []}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 3.0},
                                                    {"index": 2, "start": 3.2, "end": 5.0}], duration=5.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    # where the cloud's picture really ends: its file drawn `contain` in a 600 x 380 box, less its clear rows
    cloud = Image.open(picture_source_service.OBJECTS_DIR / "cloud.png").convert("RGBA")
    fit = min(600 / cloud.width, 380 / cloud.height)
    opaque_bottom = 360 - cloud.height * fit / 2 + cloud.getchannel("A").point(lambda alpha: 255 if alpha > 24 else 0
                                                                                ).getbbox()[3] * fit
    cloud_gap = boxes["label:cloud"][1] - opaque_bottom if "label:cloud" in boxes else None
    harness.check("the cloud's name starts within 30 px under what the cloud shows",
                  cloud_gap is not None and 0 <= cloud_gap <= 30, f"gap {cloud_gap}, boxes {boxes}")
    harness.check("the drop's name is gone while the drop is in the sea, and the sun beside it keeps its name",
                  "label:drop" not in boxes and "label:sun" in boxes and "label:sea" in boxes, str(sorted(boxes)))
    covering = [crossing for crossing in layout["crossings"] if crossing["text"] == "label:drop"]
    harness.check("no picture is found covering the drop's name", not covering, str(covering))


def _build_packet_spec(packet_start_x: int) -> dict:
    """A laptop, a server and a named packet that appears at `packet_start_x`, stands still, then moves to the laptop."""

    objects = [{"id": "laptop", "src": "object:laptop", "width": 460, "height": 360, "x": 380, "y": 660,
                "label": "Your laptop"},
               {"id": "server", "src": "object:server rack", "width": 320, "height": 520, "x": 1560, "y": 620,
                "label": "Shop server"},
               {"id": "synack", "src": "object:package", "width": 110, "height": 100, "x": packet_start_x, "y": 640,
                "label": "SYN-ACK 5000/1001", "visible": False}]
    moves = [{"object": "synack", "animation": 1, "kind": "appear", "start": 0.1, "length": 0.05},
             {"object": "synack", "animation": 1, "kind": "move", "start": 0.3, "length": 0.3, "to": [800, 640]}]

    return {"template": "motion", "header": "Three messages", "web_data": {"objects": objects, "moves": moves},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}


def test_a_moving_name_that_stands_on_another_picture_is_refused_defect():
    # Defect: a packet named "SYN-ACK 5000/1001" appeared beside the server and stood there before it moved off, its
    # last digits drawn over the server's picture; the checks compared texts with texts only and passed it.
    # Fix: the layout is measured where each moving thing stands still (just before a move, where it ends), with every
    # picture's shown box, and a name on a picture not its own is refused as TEXT_OVERLAP. The same packet starting
    # clear of the server passes.
    found_dict = {}
    for name, start_x in (("beside the server", 1300), ("clear of it", 1150)):
        scene_dir = _render_web_scene(spec=_build_packet_spec(packet_start_x=start_x),
                                      animations=[{"index": 1, "start": 0.0, "end": 3.0}], duration=3.6)
        report = scene_validator.validate_layout_file(scene_dir=scene_dir, min_text_px=24.0)
        found_dict[name] = [finding.detail for finding in report.findings if finding.code == "TEXT_OVERLAP"]
    harness.check("the name standing on the server's picture is refused, and the one clear of it passes",
                  len(found_dict["beside the server"]) == 1 and "'server'" in found_dict["beside the server"][0]
                  and found_dict["clear of it"] == [], str(found_dict))


def _read_frame(scene_dir: Path,
                second: float) -> np.ndarray:
    """Give me the video's frame at `second` as an array of RGB values."""

    frame_path = scene_dir / f"frame-{second:.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(scene_dir / "video.mp4"),
                    "-frames:v", "1", str(frame_path)], check=True)

    return np.asarray(Image.open(frame_path).convert("RGB")).astype(float)


def _measure_run_width(pixels: np.ndarray,
                       row: int,
                       centre_x: int,
                       background: np.ndarray) -> int:
    """Give me how wide the unbroken run of drawn pixels through `centre_x` on `row` is, in pixels."""

    is_drawn = np.sqrt(((pixels[row] - background) ** 2).sum(axis=1)) > COLOUR_DISTANCE
    left = centre_x
    while left > 0 and is_drawn[left - 1]:
        left -= 1
    right = centre_x
    while right < len(is_drawn) - 1 and is_drawn[right + 1]:
        right += 1

    return right - left + 1 if is_drawn[centre_x] else 0


def _find_mask_box(mask: np.ndarray) -> np.ndarray:
    """Give me the part of a mask of drawn pixels that holds them all, cut to their bounds."""

    rows = np.flatnonzero(mask.any(axis=1))
    columns = np.flatnonzero(mask.any(axis=0))

    return mask[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]


def _is_drawn_mirrored(pixels: np.ndarray,
                       box: tuple[int, int, int, int],
                       picture_path: Path) -> bool:
    """Say whether the figure drawn inside `box` (left, top, right, bottom) matches its picture file mirrored better
    than as it is: each shape is cut to its drawn pixels and the overlap of the two compared."""

    left, top, right, bottom = box
    drawn = np.sqrt(((pixels[top:bottom, left:right] - np.array(MOTION_BACKGROUND_RGB)) ** 2).sum(axis=2)) > DRAWN_DISTANCE
    drawn = _find_mask_box(drawn)
    alpha = np.asarray(Image.open(picture_path).convert("RGBA").getchannel("A")) > 128
    source = Image.fromarray(_find_mask_box(alpha)).resize((drawn.shape[1], drawn.shape[0]))
    straight = np.asarray(source)
    mirrored = straight[:, ::-1]
    straight_overlap = (straight & drawn).sum() / max(1, (straight | drawn).sum())
    mirrored_overlap = (mirrored & drawn).sum() / max(1, (mirrored | drawn).sum())

    return bool(mirrored_overlap > straight_overlap)


def test_a_picture_moving_left_faces_left_and_turns_back_moving_right_defect():
    # Defect: in round 8 visitors walked left out of the shop still facing right, so they looked as if they walked
    # backwards; the owner: "characters facing forward moving backward ... flip them".
    # Fix: a move or hop that goes against the way the picture faces (right by default) mirrors the picture, and one
    # back turns it again; a picture marked `faces: none` is never mirrored.
    spec = {"template": "motion", "header": "Driving",
            "web_data": {"background": {"color": "#202020"},
                         "objects": [{"id": "walker", "src": "object:articulated lorry", "width": 300, "height": 300,
                                      "x": 1400, "y": 320},
                                     {"id": "still", "src": "object:articulated lorry", "width": 300, "height": 300,
                                      "x": 1400, "y": 780, "faces": "none"}],
                         "moves": [{"object": "walker", "animation": 1, "to": [500, 320], "start": 0, "length": 0.4},
                                   {"object": "still", "animation": 1, "to": [500, 780], "start": 0, "length": 0.4},
                                   {"object": "walker", "animation": 2, "to": [1400, 320], "start": 0, "length": 0.4},
                                   {"object": "still", "animation": 2, "to": [1400, 780], "start": 0, "length": 0.4}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": []}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 3.0},
                                                    {"index": 2, "start": 3.2, "end": 6.0}], duration=6.6)
    lorry_path = picture_source_service.find_object_path("articulated lorry")
    seen = {}
    for second, x in ((0.05, 1400), (2.5, 500), (5.5, 1400)):
        pixels = _read_frame(scene_dir=scene_dir, second=second)
        seen[second] = (_is_drawn_mirrored(pixels=pixels, box=(x - 165, 320 - 165, x + 165, 320 + 165),
                                           picture_path=lorry_path),
                        _is_drawn_mirrored(pixels=pixels, box=(x - 165, 780 - 165, x + 165, 780 + 165),
                                           picture_path=lorry_path))
    harness.check("the walker faces right at the start, left after walking left, right again after walking back",
                  [seen[second][0] for second in (0.05, 2.5, 5.5)] == [False, True, False], str(seen))
    harness.check("a picture marked faces none is never mirrored",
                  [seen[second][1] for second in (0.05, 2.5, 5.5)] == [False, False, False], str(seen))


FUNNEL_CENTRE_X = 900                                          # funnel.html's CENTRE_X
FUNNEL_SPEC = {"template": "funnel", "header": "Ten thousand visitors through one shop",
               "web_data": {"shape": "funnel", "value_suffix": " people",
                            "levels": [{"id": "visit", "name": "Visitors", "value": 10000},
                                       {"id": "product", "name": "Product page", "value": 6000},
                                       {"id": "cart", "name": "Cart", "value": 600},
                                       {"id": "paid", "name": "Paid (2%)", "value": 200}]},
               "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["visit"]}]},
                         {"animation": 2, "events": [{"action": "show", "targets": ["product"]},
                                                {"action": "highlight", "targets": ["product"], "at": 0.6}]},
                         {"animation": 3, "events": [{"action": "show", "targets": ["cart"]},
                                                {"action": "highlight", "targets": ["cart"], "at": 0.5}]},
                         {"animation": 4, "events": [{"action": "show", "targets": ["paid"]},
                                                {"action": "pour", "at": 0.2},
                                                {"action": "highlight", "targets": ["paid"], "at": 0.6}]}]}


def test_a_funnel_shows_the_drop_hides_unspoken_levels_and_drops_people_out_at_the_sides_defect():
    # Defect: round 8's shop funnel drew Cart (600) and Paid (200) as wide as the Product page band's bottom (6,000), so
    # the big drop never showed; a highlight dimmed the levels not spoken yet into pale nameless bands; the people
    # leaving faded out on the spot, so nobody was seen leaving; "Visitors" on its dimmed band was pale on pale.
    # Fix: a band is as wide as its value against the first level's; a level not shown stays hidden; a leaving dot turns
    # red and falls down beside the funnel; a name inside a dimmed band takes the text colour.
    animations = [{"index": 1, "start": 0.0, "end": 2.0}, {"index": 2, "start": 2.2, "end": 5.0},
             {"index": 3, "start": 5.2, "end": 8.0}, {"index": 4, "start": 8.2, "end": 12.0}]
    scene_dir = _render_web_scene(spec=FUNNEL_SPEC, animations=animations, duration=12.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    animation_three_boxes = {text["id"]: text["box"] for text in layout["snapshots"][2]["texts"]}

    # 1. In animation 2, after Product page is lit, the places of Cart and Paid (y 595 to 960) are empty.
    pixels = _read_frame(scene_dir=scene_dir, second=4.6)
    background = pixels[1000, 1900]
    unspoken = pixels[595:960, FUNNEL_CENTRE_X - 60:FUNNEL_CENTRE_X + 60]
    unspoken_count = int((np.sqrt(((unspoken - background) ** 2).sum(axis=2)) > COLOUR_DISTANCE).sum())
    harness.check("the levels not spoken yet are not drawn", unspoken_count == 0, f"{unspoken_count} drawn pixels")

    # 2. At animation 3's end the bands' middles: Cart (600) is far narrower than Product page (6,000 down to 600).
    pixels = _read_frame(scene_dir=scene_dir, second=7.9)
    product_width = _measure_run_width(pixels=pixels, row=496, centre_x=FUNNEL_CENTRE_X, background=background)
    cart_width = _measure_run_width(pixels=pixels, row=683, centre_x=FUNNEL_CENTRE_X, background=background)
    harness.check("Cart's band is under a fifth as wide as Product page's, so the drop shows",
                  0 < cart_width < product_width / 5, f"cart {cart_width} px, product page {product_width} px")

    # 3. "Visitors" stands on its dimmed band in ink far from the band's fill.
    left, top, right, bottom = (int(round(value)) for value in animation_three_boxes["level:visit"])
    brightness = pixels[top:bottom, left:right].mean(axis=2)
    ink_gap = float(np.percentile(brightness, 95) - np.percentile(brightness, 5))
    harness.check("the name on a dimmed band is readable", ink_gap > 120, f"brightness gap {ink_gap:.0f} of 255")

    # 4. While the dots pour, red dots slide out of the gaps beside the funnel's narrowing bands on both sides, within 420 px
    #    of its middle line (they fell to the frame's side, 610 px from it, far from the bands they left).
    pixels = _read_frame(scene_dir=scene_dir, second=10.8)
    side_counts = {}
    for side, (side_left, side_right) in {"left": (FUNNEL_CENTRE_X - 420, FUNNEL_CENTRE_X - 30),
                                          "right": (FUNNEL_CENTRE_X + 30, FUNNEL_CENTRE_X + 420)}.items():
        strip = pixels[220:1010, side_left:side_right]
        side_counts[side] = int((np.sqrt(((strip - np.array(CROSS_OUT_RGB)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).sum())
    harness.check("people leaving are seen dropping out at both sides of the narrowing bands",
                  min(side_counts.values()) > 100, str(side_counts))
    far_strip = np.concatenate([pixels[220:1010, :FUNNEL_CENTRE_X - 430], pixels[220:1010, FUNNEL_CENTRE_X + 430:]],
                               axis=1)
    far_count = int((np.sqrt(((far_strip - np.array(CROSS_OUT_RGB)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).sum())
    harness.check("no leaving dot falls away at the frame's sides", far_count == 0, f"{far_count} red pixels far out")


TALL_FUNNEL_SPEC = {"template": "funnel", "header": "A shop's funnel",
                    "web_data": {"shape": "funnel", "value_suffix": " people",
                                 "levels": [{"id": "visit", "name": "Visited the shop", "value": 5000},
                                            {"id": "cart", "name": "Added to cart", "value": 900},
                                            {"id": "pay", "name": "Reached checkout", "value": 300},
                                            {"id": "paid", "name": "Paid", "value": 90}]},
                    "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["visit", "cart"]}]},
                              {"animation": 2, "events": [{"action": "show", "targets": ["pay", "paid"]}]}]}
TALL_FUNNEL_CENTRE_X = 540                                    # funnel.html's CENTRE_X on a 1080 px wide tall frame
FUNNEL_NAME_OVERLAP_PX = 2                                    # a name may touch its band's edge by this much


def test_a_tall_funnel_never_draws_a_name_across_its_band_defect():
    # Defect: on a tall screen the funnel's name "Visited the shop 5,000 people" stood half over its own wide purple
    # band, and "Reached checkout" touched the thin band below it, because neither side of the funnel had room and the
    # name was pushed against the frame's edge anyway.
    # Fix: a name that fits neither side stands inside the top of its band when it fits there, else on the side with
    # more room, wrapped to the room that side has.
    scene_dir = _render_web_scene(spec=TALL_FUNNEL_SPEC, animations=[{"index": 1, "start": 0.0, "end": 2.0},
                                                                {"index": 2, "start": 2.2, "end": 5.0}],
                                  duration=5.6, resolution=(1080, 1920))
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    box_by_id = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    pixels = _read_frame(scene_dir=scene_dir, second=4.9)
    background = pixels[-5, -5]
    crossed = {}
    for level in TALL_FUNNEL_SPEC["web_data"]["levels"]:
        left, top, right, bottom = box_by_id[f"level:{level['id']}"]
        for row in (int(top) - 3, int(bottom) + 3):             # just above and below the name, where no ink stands
            run = _measure_run_width(pixels=pixels, row=row, centre_x=TALL_FUNNEL_CENTRE_X, background=background)
            band_left, band_right = TALL_FUNNEL_CENTRE_X - run / 2, TALL_FUNNEL_CENTRE_X + run / 2
            shared = min(right, band_right) - max(left, band_left)
            is_inside = left >= band_left and right <= band_right
            if run > 0 and shared > FUNNEL_NAME_OVERLAP_PX and not is_inside:
                crossed[level["name"]] = f"name {left:.0f} to {right:.0f}, band {band_left:.0f} to {band_right:.0f}"
    harness.check("no funnel name stands partly over its band", not crossed, str(crossed))


def _build_scene_3d_spec(data: dict,
                         animation_count: int) -> dict:
    """Give me a `scene_3d` spec of `animation_count` animations around `data`, with the contract example's events."""

    example = web_template_contract_service.load_web_template_contracts()["scene_3d"].example
    animation_list = [{"animation": animation, "events": [{key: value for key, value in event.items() if key != "animation"}
                                           for event in example["events"] if event["animation"] == animation]}
                 for animation in range(1, animation_count + 1)]

    return {"template": "scene_3d", "header": "Meeting in the park", "web_data": data, "animations": animation_list}


def test_the_3d_contract_names_exactly_the_models_and_moves_of_the_catalog():
    contract = web_template_contract_service.load_web_template_contracts()["scene_3d"]
    catalog = web_template_contract_service.load_models_3d_catalog()
    properties = contract.data_schema["properties"]
    named_by_contract = {"people": set(properties["people"]["items"]["properties"]["model"]["enum"]),
                         "objects": set(properties["objects"]["items"]["properties"]["model"]["enum"]),
                         "moves": set(properties["moves"]["items"]["properties"]["do"]["enum"]) - {"drive"},
                         "places": set(properties["place"]["enum"]),
                         "lights": set(properties["light"]["enum"])}
    for part, name_set in named_by_contract.items():
        harness.check(f"the contract's {part} are the catalog's", name_set == set(catalog[part]),
                      f"only in the contract: {sorted(name_set - set(catalog[part]))}; "
                      f"only in the catalog: {sorted(set(catalog[part]) - name_set)}")
    model_dir = web_template_contract_service.MODELS_3D_CATALOG_FILE.parent
    file_list = [entry["file"] for part in ("people", "objects", "pieces") for entry in catalog[part].values()]
    missing_list = [file for file in file_list if not (model_dir / file).is_file()]
    harness.check("every model file the catalog names is in the program", not missing_list, str(missing_list))
    licence_list = [source["folder"] for source in catalog["sources"]
                    if not (model_dir / source["folder"] / "License.txt").is_file()]
    harness.check("every model folder keeps its licence file", not licence_list, str(licence_list))


def test_a_3d_scene_names_an_unknown_model_or_a_wrong_move_by_name():
    example_data = web_template_contract_service.load_web_template_contracts()["scene_3d"].example["data"]
    unknown_model = copy.deepcopy(example_data)
    unknown_model["people"][0]["model"] = "woman-z"
    _, report = _compile_spec(spec=_build_scene_3d_spec(data=unknown_model, animation_count=3))
    harness.check("a person model the catalog lacks is refused, naming it", harness.codes(report) == {"SPEC_SCHEMA"}
                  and "woman-z" in report.findings[0].detail, report.findings)

    # the moves the schema cannot judge: each must be refused, and its lookalike must pass
    car = {"id": "taxi", "model": "car-taxi", "x": -30, "z": -4.4, "facing": 90}
    case_list = [("a person driving", {"who": "lena", "animation": 2, "do": "drive", "to": [3, 1]}, {"MOVE_UNSUITED"}),
                 ("a car waving", {"who": "taxi", "animation": 2, "do": "wave"}, {"MOVE_UNSUITED"}),
                 ("a run with no `to`", {"who": "lena", "animation": 2, "do": "run"}, {"MOVE_UNSUITED"}),
                 ("a nod with a `to`", {"who": "lena", "animation": 2, "do": "nod-yes", "to": [3, 1]}, {"MOVE_UNSUITED"}),
                 ("a move by no one the scene has", {"who": "zoe", "animation": 2, "do": "wave"}, {"EVENT_TARGET_UNKNOWN"}),
                 ("a car driving", {"who": "taxi", "animation": 2, "do": "drive", "to": [30, -4.4]}, set()),
                 ("a run with a `to`", {"who": "lena", "animation": 2, "do": "run", "to": [3, 1]}, set())]
    for name, move, expected_codes in case_list:
        data = copy.deepcopy(example_data)
        data["objects"].append(car)
        data["moves"] = [move]
        _, report = _compile_spec(spec=_build_scene_3d_spec(data=data, animation_count=3))
        harness.check(f"{name}: {'refused' if expected_codes else 'kept'}", harness.codes(report) == expected_codes,
                      report.findings)


def test_a_3d_scene_measures_every_name_inside_the_frame_at_every_animations_end():
    example_data = web_template_contract_service.load_web_template_contracts()["scene_3d"].example["data"]
    animations = [{"index": 1, "start": 0.0, "end": 3.0}, {"index": 2, "start": 3.2, "end": 5.4}]
    scene_dir = _render_web_scene(spec=_build_scene_3d_spec(data=example_data, animation_count=2), animations=animations,
                                  duration=6.0)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    name_lists = [sorted(text["id"] for text in snapshot["texts"] if text["id"].startswith("name:"))
                  for snapshot in layout["snapshots"]]
    harness.check("both names are measured at each animation's end", name_lists == [["name:lena", "name:omar"]] * 2,
                  str(name_lists))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("no name is cut by the frame, too small or on another text", report.ok, report.render_summary())


AGENDA_STOP_LIST = ("Why it matters", "How the parts fit", "Where it breaks, and why", "What to use instead",
                    "Wrap-up")                                # five names, one at the 24-character limit
AGENDA_ANIMATION_S = 0.8                                           # each stop's animation, short: only its end is measured


def _build_agenda_spec(look: str,
                       stop_count: int) -> tuple[dict, list[dict]]:
    """An agenda scene of `stop_count` stops in `look`, one animation per stop lighting it, and its animations."""

    animation_list = [{"animation": 1, "events": [{"action": "show"}, {"action": "light", "targets": [1]}]}]
    animation_list += [{"animation": number, "events": [{"action": "light", "targets": [number]}]}
                  for number in range(2, stop_count + 1)]
    spec = {"template": "agenda", "header": "Where we are going",
            "web_data": {"look": look, "stops": [{"label": label} for label in AGENDA_STOP_LIST[:stop_count]]},
            "animations": animation_list}
    animations = [{"index": number, "start": AGENDA_ANIMATION_S * (number - 1), "end": AGENDA_ANIMATION_S * number}
             for number in range(1, stop_count + 1)]

    return spec, animations


def test_every_agenda_look_shows_every_stop_name_inside_the_frame_in_full_and_in_a_return():
    # The owner asked for the agenda as a picture (a map, a metro line, a road, a puzzle, a climb, a board game), never
    # a list. Five stops are the tightest: every name must stay whole, readable and apart, in the full view and in the
    # short return before the last stop.
    look_list = web_template_contract_service.load_web_template_contracts()["agenda"].data_schema["properties"][
        "look"]["enum"]
    for look in look_list:
        spec, animations = _build_agenda_spec(look=look, stop_count=len(AGENDA_STOP_LIST))
        scene_dir = _render_web_scene(spec=spec, animations=animations, duration=AGENDA_ANIMATION_S * len(animations) + 0.6)
        return_dir = scene_dir / "return"
        agenda_return_service.render_return(agenda_timeline_path=scene_dir / "timeline.json",
                                            step=len(AGENDA_STOP_LIST),
                                            return_dir=return_dir)
        for name, folder in (("full", scene_dir), ("return", return_dir)):
            layout = json.loads((folder / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
            name_list = sorted(text["id"] for text in layout["snapshots"][-1]["texts"] if text["id"].startswith("stop:"))
            harness.check(f"{look} {name}: every stop's name is shown",
                          name_list == [f"stop:{number}" for number in range(1, len(AGENDA_STOP_LIST) + 1)],
                          str(name_list))
            report = scene_validator.validate_layout_file(folder, config.settings.render.min_text_px)
            harness.check(f"{look} {name}: no name is cut by the frame, too small or on another text", report.is_acceptable,
                          report.render_summary())


def test_an_agenda_scene_draws_the_planners_stops_and_lights_only_stops_it_has():
    spec, animations = _build_agenda_spec(look="metro", stop_count=3)
    spec["web_data"]["stops"] = [{"label": "A name the designer made up"}] * 3
    plan = ScenePlanRequest(template="agenda", cast_dict={}, on_screen_dict={},
                            agenda_stop_list=("Calls and buttons", "Picking a floor", "Rush hour"))
    scene = {"slug": "s02-agenda", "duration": 3.0, "animations": animations}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (1920, 1080),
                                                                 15, plan=plan)
    harness.check("it compiles", report.ok, report.render_summary())
    harness.check("the planner's names are drawn, never the designer's",
                  [stop["label"] for stop in timeline["data"]["stops"]] == list(plan.agenda_stop_list),
                  str(timeline["data"]))
    spec["animations"][2]["events"] = [{"action": "light", "targets": [4]}]
    _, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (1920, 1080), 15,
                                                          plan=plan)
    harness.check("lighting a fourth stop of three is refused, naming it",
                  [finding.code for finding in report.findings] == ["EVENT_TARGET_UNKNOWN"]
                  and "stop 4" in report.findings[0].detail, report.render_summary())


# a tall scene after the opening has her small round face at the top right, and its drawing the screen under her
TALL_PRESENTER_FACE = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name="shorts",
                                                                       kind_name="video", template="agenda")
TALL_FREE_AREA = (99, TALL_PRESENTER_FACE["contentTop"], 981, 1650)   # the tall content area: left, top, right, bottom
TALL_MIN_NAME_HEIGHT_PX = 52                                  # a name's box at a 44 px font, the least a phone reads
TALL_MIN_FILL_SHARE = 0.7                                     # the drawing reaches across this share of the free area
# a photo, a drawing, two stacked circles and a stack of words keep their own proportions: one side fills the area
OWN_PROPORTION_TEMPLATES = {"face_tour", "svg_drawing", "venn", "kinetic_text"}
OWN_MIN_WORD_PX = {"laptop_xray": 28}      # its words sit on a drawn laptop's deck (test_laptop_xray_template.py)
TALL_MIN_LOOK_DIFFERENCE = 0.03                               # this share of pixels differs between two looks' pictures


def _measure_drawn_box(frame_path: Path,
                       area: tuple[int, int, int, int]) -> tuple[float, float]:
    """Give me the share of `area`'s width and of its height that the drawing reaches, from its frame's pixels."""

    left, top, right, bottom = area
    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)
    background = pixels[-5, -5]
    is_drawn = np.sqrt(((pixels[top:bottom, left:right] - background) ** 2).sum(axis=2)) > COLOUR_DISTANCE
    rows = np.flatnonzero(is_drawn.any(axis=1))
    columns = np.flatnonzero(is_drawn.any(axis=0))
    if len(rows) == 0:
        return 0.0, 0.0

    return (columns[-1] - columns[0]) / (right - left), (rows[-1] - rows[0]) / (bottom - top)


def test_every_agenda_look_fills_a_tall_frame_with_its_own_picture_and_names_a_phone_reads_defect():
    # Defect: in a tall video beside the presenter, every look was drawn as the metro (a road_trip showed no road and no
    # signposts), as a thin line in the top half of the screen's left side, with names 32 px high. Fix: each look is laid
    # out down the free part of the tall content area, in its own picture, with names of 50 px and more.
    look_list = web_template_contract_service.load_web_template_contracts()["agenda"].data_schema["properties"][
        "look"]["enum"]
    stop_count = 4
    frame_by_look = {}
    for look in look_list:
        spec, animations = _build_agenda_spec(look=look, stop_count=stop_count)
        scene_dir = _render_web_scene(spec=spec, animations=animations, duration=AGENDA_ANIMATION_S * len(animations) + 0.6,
                                      resolution=(1080, 1920), presenter_face=TALL_PRESENTER_FACE)
        frame_by_look[look] = sorted((scene_dir / "keyframes").glob("*.png"))[-1]
        layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
        height_list = [round(text["box"][3] - text["box"][1]) for text in layout["snapshots"][-1]["texts"]
                       if text["id"].startswith("stop:")]
        harness.check(f"{look}: every stop's name is shown at a size a phone reads",
                      len(height_list) == stop_count and min(height_list) >= TALL_MIN_NAME_HEIGHT_PX, str(height_list))
        width_share, height_share = _measure_drawn_box(frame_by_look[look], TALL_FREE_AREA)
        harness.check(f"{look}: the route fills the part of the screen the presenter leaves free",
                      width_share >= TALL_MIN_FILL_SHARE and height_share >= TALL_MIN_FILL_SHARE,
                      f"width {width_share:.2f}, height {height_share:.2f}")
        return_dir = scene_dir / "return"
        agenda_return_service.render_return(agenda_timeline_path=scene_dir / "timeline.json", step=stop_count,
                                            return_dir=return_dir)
        for name, folder in (("full", scene_dir), ("return", return_dir)):
            report = scene_validator.validate_layout_file(folder, config.settings.render.min_text_px)
            # (a route shown again for a moment is not read again: that finding is soft, and the program lets it stand)
            harness.check(f"{look} {name}: no name is cut by the frame, too small or on another text", report.is_acceptable,
                          report.render_summary())
    metro_pixels = np.asarray(Image.open(frame_by_look["metro"]).convert("RGB")).astype(float)
    for look in look_list:
        if look == "metro":
            continue
        pixels = np.asarray(Image.open(frame_by_look[look]).convert("RGB")).astype(float)
        difference_share = float((np.sqrt(((pixels - metro_pixels) ** 2).sum(axis=2)) > COLOUR_DISTANCE).mean())
        harness.check(f"{look}: draws its own picture, not the metro's", difference_share >= TALL_MIN_LOOK_DIFFERENCE,
                      f"{difference_share:.3f} of the pixels differ")


TALL_MIN_WORD_PX = 44                                         # the smallest words a phone reads, as drawn on the screen
EXAMPLE_SENTENCE_S = 3.0                                      # as long as a short spoken sentence: a farewell refuses its next photo before the first has gone, and a quote measured sooner is still coming in
EXAMPLE_LAST_EXTRA_S = 2.0                                  # a wall of records zooms out for 3.3 s after its last song, and refuses a shorter end
WORKER_DRAWN_TEMPLATES = {"motion"}                           # laid out by a worker for the frame it is told
WIDE_ONLY_TEMPLATES = {"screen_recording", "lineup", "breakdown", "process_path", "board_path", "pc_build", "bar_panels", "hardware_stack", "score_screen", "retro_dialogue"}                  # a wide recording fills about a third of a tall frame's height; a tall run does not offer it
OWN_TITLE_IDS = {"chalkboard": "title", "arcade_machine": "title", "stat_blocks": "heading"}   # they write their title themselves
COVERED_TITLE_TEMPLATES = set(config.settings.render.no_headline_templates) - set(OWN_TITLE_IDS)   # no title is drawn over their picture
# a photo or a place seen from space fills the whole frame: it has no ground of its own to measure the drawing against
WHOLE_FRAME_TEMPLATES = {"face_tour", "place_dive"}


def _build_example_spec(template: str) -> tuple[dict, list[dict]]:
    """A scene of `template`'s contract example, and its animations: every one up to the last that has an event."""

    example = web_template_contract_service.load_web_template_contracts()[template].example
    animation_number_list = sorted({event["animation"] for event in example["events"]})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                  for event in example["events"] if event["animation"] == number]}
                      for number in animation_number_list]
    spec = {"template": template, "header": template.replace("_", " ").capitalize(), "web_data": example["data"],
            "animations": animation_spec_list}
    animations = [{"index": number, "start": EXAMPLE_SENTENCE_S * (number - 1), "end": EXAMPLE_SENTENCE_S * number}
             for number in range(1, animation_number_list[-1] + 1)]
    animations[-1]["end"] += EXAMPLE_LAST_EXTRA_S

    return spec, animations


def _check_tall_scene(template: str,
                      scene_dir: Path) -> list[tuple[str, bool, str]]:
    """Give me each check of one template's tall scene as (name, passed, detail); a scene whose render left no keyframe
    or layout report is one failed check, so the templates after it are still checked."""

    layout_path = scene_dir / scene_validator.LAYOUT_REPORT_FILE
    frame_list = sorted((scene_dir / "keyframes").glob("*.png"))
    if not layout_path.is_file() or not frame_list:
        return [(f"{template}: the tall render wrote its keyframe and layout report", False, str(scene_dir))]
    width_share, height_share = _measure_drawn_box(frame_list[-1], TALL_FREE_AREA)
    text_list = json.loads(layout_path.read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    title_id = OWN_TITLE_IDS.get(template, "header")
    header_box = next((text["box"] for text in text_list if text["id"] == title_id), None)
    if header_box is None and template not in COVERED_TITLE_TEMPLATES:
        return [(f"{template}: the layout report holds the scene's title", False,
                 f"no text `{title_id}` among {[text['id'] for text in text_list]}; {frame_list[-1]}")]
    word_list = [text for text in text_list if text["id"] not in (title_id, "header") and text["text"]
                 and text["box"][3] > text["box"][1]]
    small_list = [f"{text['text'][:20]!r} {text['screenLineHeightPx'] / 1.2:.0f} px" for text in word_list
                  if text["screenLineHeightPx"] / 1.2 < OWN_MIN_WORD_PX.get(template, TALL_MIN_WORD_PX) - 0.5]
    title_bottom = None if template in COVERED_TITLE_TEMPLATES else header_box[3]
    on_title_list = [text["id"] for text in word_list if title_bottom is not None and text["box"][1] < title_bottom]

    filled_share = (max if template in OWN_PROPORTION_TEMPLATES else min)(width_share, height_share)

    return [(f"{template}: the picture fills the part of the screen the presenter leaves free",
             template in WHOLE_FRAME_TEMPLATES or filled_share >= TALL_MIN_FILL_SHARE,
             f"width {width_share:.2f}, height {height_share:.2f}; {frame_list[-1]}"),
            (f"{template}: every word stands at a size a phone reads", not small_list, str(small_list)),
            (f"{template}: no word climbs into the title", not on_title_list, str(on_title_list))]


def _check_tall_templates(template_list: list[str],
                          render_scene: Callable[..., Path]) -> list[tuple[str, bool, str]]:
    """Render each template's example in a tall frame beside the presenter and give me every check of all of them."""

    result_list = []
    for template in template_list:
        spec, animations = _build_example_spec(template=template)
        # the checks read the keyframes and the layout report only: no video is made. Every web template made a whole
        # video here, and this one test took about six minutes of the suite
        scene_dir = render_scene(spec=spec, animations=animations, duration=animations[-1]["end"] + 0.6, resolution=(1080, 1920),
                                 presenter_face=TALL_PRESENTER_FACE, layout_only=True)
        result_list.extend(_check_tall_scene(template=template, scene_dir=scene_dir))

    return result_list


def test_every_web_template_fills_a_tall_frame_beside_the_presenter_with_words_a_phone_reads_defect():
    # Defect: in a tall video with the presenter at the bottom left, a mind map and a conveyor were laid out for the
    # whole frame and shrunk into the part above her: the map's leaves stood 18 px high, the conveyor's belt and
    # stations filled 170 px of the screen's width, and its queue climbed into the title. Fix: each template lays its
    # picture out in the free part beside the presenter, with words of 44 px and more on the screen.
    template_list = sorted(set(web_template_contract_service.load_web_template_contracts()) - WORKER_DRAWN_TEMPLATES
                           - WIDE_ONLY_TEMPLATES)
    for name, passed, detail in _check_tall_templates(template_list=template_list, render_scene=_render_web_scene):
        harness.check(name, passed, detail)


def test_the_scene_of_an_example_holds_the_sentence_that_has_no_event_of_its_own_defect():
    # Defect: a farewell's example shows something in its first and its third sentence and nothing in the second. Its test scene
    # had one sentence for each with an event, two in all, so the third did not exist and the tool was never drawn.
    # Fix: the scene has every sentence up to the last one with an event.
    for template in ("train_farewell", "poker_place"):
        spec, animations = _build_example_spec(template=template)
        event_number_list = [animation["animation"] for animation in spec["animations"]]
        index_list = [animation["index"] for animation in animations]
        harness.check(f"{template}: the scene has each sentence up to its last event", index_list == list(range(1, max(event_number_list) + 1)),
                      f"{index_list} for events in {event_number_list}")


def test_a_tall_template_whose_render_fails_is_one_failed_check_and_the_others_are_still_checked_defect():
    # Defect: when one template's tall render failed (it ran past its time limit), the test read the layout report that
    # was never written and stopped on a file error, so every template after it went unchecked.
    # Fix: a render that left no layout report is that template's failed check, and the loop goes on.
    def render_scene(spec: dict,
                     animations: list[dict],
                     duration: float,
                     resolution: tuple[int, int],
                     presenter_face: dict,
                     layout_only: bool) -> Path:
        scene_dir = Path(tempfile.mkdtemp())                    # an empty folder: the render left nothing
        if spec["template"] == "pie":
            (scene_dir / "keyframes").mkdir()
            Image.new("RGB", (1080, 1920), (32, 32, 32)).save(scene_dir / "keyframes" / "t0001.png")
            texts = [{"id": "header", "text": "Pie", "box": [80, 40, 400, 100], "screenLineHeightPx": 60}]
            (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps({"snapshots": [{"texts": texts}]}),
                                                                         encoding="utf-8")

        return scene_dir

    result_list = _check_tall_templates(template_list=["funnel", "pie", "tree"], render_scene=render_scene)
    name_list = [name for name, _, _ in result_list]
    failed_render_list = [name for name, passed, _ in result_list if not passed and "wrote its keyframe" in name]
    harness.check("a render that left nothing is one failed check each for the two failing templates",
                  failed_render_list == ["funnel: the tall render wrote its keyframe and layout report",
                                         "tree: the tall render wrote its keyframe and layout report"],
                  str(failed_render_list))
    harness.check("the template between them is still checked, on all three of its checks",
                  [name for name in name_list if name.startswith("pie:")] == [
                      "pie: the picture fills the part of the screen the presenter leaves free",
                      "pie: every word stands at a size a phone reads", "pie: no word climbs into the title"],
                  str(name_list))


def test_a_tall_template_whose_report_names_no_title_is_one_failed_check_and_the_others_are_still_checked_defect():
    # Defect: a template whose layout report held no title stopped the whole tall check (StopIteration), so every template
    # after it went unchecked. Fix: that is the template's own failed check, and the loop goes on.
    def render_scene(spec: dict,
                     animations: list[dict],
                     duration: float,
                     resolution: tuple[int, int],
                     presenter_face: dict,
                     layout_only: bool) -> Path:
        scene_dir = Path(tempfile.mkdtemp())
        (scene_dir / "keyframes").mkdir()
        Image.new("RGB", (1080, 1920), (32, 32, 32)).save(scene_dir / "keyframes" / "t0001.png")
        texts = [{"id": "header", "text": "Pie", "box": [80, 40, 400, 100], "screenLineHeightPx": 60}]
        (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(
            json.dumps({"snapshots": [{"texts": [] if spec["template"] == "funnel" else texts}]}), encoding="utf-8")

        return scene_dir

    name_list = [name for name, _, _ in _check_tall_templates(template_list=["funnel", "pie"], render_scene=render_scene)]
    harness.check("the template with no title is one failed check, the one after it keeps its three",
                  name_list[0] == "funnel: the layout report holds the scene's title" and len(name_list) == 4, str(name_list))


ACCENT_RGB = (250, 204, 21)                                   # the dark look's accent (#facc15): a lit bucket
NODE_STROKE_RGB = (56, 189, 248)                              # the dark look's box border (#38bdf8): a key's box


def test_a_not_found_mark_leaves_before_the_same_key_is_put_in_its_place_defect():
    # Defect: a lookup of a missing key late in an animation ran past the animation's end, and its "✗ eagle: not found" mark was
    # kept until the step after the lookup ended, an animation too late: the next animation put "eagle" into the very place the
    # mark stood, and the two texts overlapped. Fix: the mark leaves at the step after the lookup starts, once read.
    animations = [{"index": 1, "start": 0.0, "end": 2.0}, {"index": 2, "start": 2.0, "end": 4.0},
             {"index": 3, "start": 4.0, "end": 6.0}]
    spec = {"template": "hash_table", "header": "Look up, then store",
            "web_data": {"buckets": 8, "entries": [["dog", 3]], "hash_rule": "len(key) % 8",
                         "missing_label": "not found"},
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                      {"animation": 2, "events": [{"action": "get", "targets": ["dog"]},
                                             {"action": "get", "targets": ["eagle", 1]}]},
                      {"animation": 3, "events": [{"action": "put", "targets": ["eagle", 1]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=6.5)
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    # a scene this short leaves no time to read every word: a soft finding, which the program lets stand as well
    harness.check("the not-found mark and the key put in its place never overlap", report.is_acceptable, report.render_summary())


def test_a_hash_table_points_at_its_bucket_finds_no_key_grows_and_goes_on_from_the_last_scene_defect():
    # Defect: round 11's hash table showed no link between the hash function and the bucket it picked, could not draw
    # a lookup of a missing key or a table that grows, filled two thirds of the frame, started each scene that went on
    # from the last one empty and rebuilt it, and lighting buckets 3 and 6 left 3 unlit (a later put unlit it).
    # Fix: an arrow runs from the hash function to the picked bucket; `get` with [key, bucket] reads a chain to its end
    # and marks the key missing; `resize` spreads the rows and moves every key; the table is laid out across the
    # frame's width; `start_shown` puts the table on screen from the first frame; a put keeps a lit bucket lit.
    animations = [{"index": 1, "start": 0.0, "end": 3.0}, {"index": 2, "start": 3.2, "end": 6.4},
             {"index": 3, "start": 6.6, "end": 9.8}]
    store = {"template": "hash_table", "header": "Store and look up",
             "web_data": {"buckets": 8, "entries": [["anna", 3]], "hash_rule": "mix(letters) % 8",
                          "missing_label": "not found"},
             "animations": [{"animation": 1, "events": [{"action": "show"}]},
                       {"animation": 2, "events": [{"action": "put", "targets": ["ben", 6]}]},
                       {"animation": 3, "events": [{"action": "get", "targets": ["zoe", 6]}]}]}
    store_dir = _render_web_scene(spec=store, animations=animations, duration=10.4)
    store_boxes = _read_last_boxes(scene_dir=store_dir)
    hash_box, bucket_box = store_boxes["hash"], store_boxes["bucket:6"]
    # the hash's name sits inside its box, so the gap starts a little right of the box's own edge
    gap_box = [hash_box[2] + 120, bucket_box[1] - 120, bucket_box[0] - 30, bucket_box[3]]
    arrow_pixels = _count_pixels_in(pixels=_read_frame(scene_dir=store_dir, second=3.2 + 1.6), box=gap_box,
                                    colour=ACCENT_RGB)
    harness.check("an arrow in the accent colour runs from the hash function toward bucket 6 while ben is put",
                  arrow_pixels > 200, f"{arrow_pixels} accent pixels between the hash and bucket 6")
    harness.check("a lookup of a key not in the table marks it missing in its bucket's row, inside the frame",
                  "missing:zoe" in store_boxes and abs(store_boxes["missing:zoe"][1] - bucket_box[1]) < 30
                  and store_boxes["missing:zoe"][2] < 1880, str(store_boxes.get("missing:zoe")))

    went_on = {"template": "hash_table", "header": "Many keys in two buckets",
               "web_data": {"buckets": 8, "entries": [["anna", 3], ["carl", 3], ["ben", 6]],
                            "hash_rule": "mix(letters) % 8", "start_shown": True},
               "animations": [{"animation": 1, "events": [{"action": "highlight", "targets": [6], "at": 0.35}]},
                         {"animation": 2, "events": [{"action": "put", "targets": ["mia", 3], "at": 0.05},
                                                {"action": "put", "targets": ["leo", 6], "at": 0.2},
                                                {"action": "put", "targets": ["eva", 3], "at": 0.35},
                                                {"action": "put", "targets": ["sam", 6], "at": 0.5},
                                                {"action": "highlight", "targets": [3, 6], "at": 0.7}]}]}
    went_on_dir = _render_web_scene(spec=went_on, animations=[{"index": 1, "start": 0.0, "end": 4.0},
                                                         {"index": 2, "start": 4.6, "end": 9.5}], duration=10.8)
    went_on_boxes = _read_last_boxes(scene_dir=went_on_dir)
    first_frame = _read_frame(scene_dir=went_on_dir, second=0.6)   # the whole picture fades in before, and nothing is said yet
    # a key's words sit inside its box: the box's border lies within 60 px of them
    around_key = {key: [went_on_boxes[f"entry:{key}"][0] - 60, went_on_boxes[f"entry:{key}"][1] - 30,
                        went_on_boxes[f"entry:{key}"][2] + 60, went_on_boxes[f"entry:{key}"][3] + 30]
                  for key in ("anna", "carl", "ben")}
    shown_at_start = {key: _count_pixels_in(pixels=first_frame, box=box, colour=NODE_STROKE_RGB)
                      for key, box in around_key.items()}
    harness.check("a scene that goes on from the last one shows its keys from the first frame",
                  all(count > 50 for count in shown_at_start.values()), str(shown_at_start))
    last_frame = _read_frame(scene_dir=went_on_dir, second=9.4)
    lit = {bucket: _count_pixels_in(pixels=last_frame, box=went_on_boxes[f"bucket:{bucket}"], colour=ACCENT_RGB)
           for bucket in (3, 6, 0)}
    # a lit bucket shows 98 to 126 accent pixels here (Windows fonts) and more elsewhere; an unlit one shows none: 60 sits between
    harness.check("lighting buckets 3 and 6 lights both, though keys were put in them after", lit[3] > 60
                  and lit[6] > 60 and lit[0] < 20, str(lit))
    left = went_on_boxes["hash-rule"][0]                      # the hash function's words, the table's left side
    right = max(box[2] for name, box in went_on_boxes.items() if name.startswith("entry:"))
    harness.check("the table spreads across the frame's width", right - left > 1500, f"{left:.0f} to {right:.0f} px")

    grows = {"template": "hash_table", "header": "A full table grows",
             "web_data": {"buckets": 4, "entries": [["cat", 3], ["dog", 3], ["owl", 3], ["eagle", 1]],
                          "hash_rule": "len(key) % 4", "start_shown": True,
                          "resize": {"buckets": 8, "entries": [["cat", 3], ["dog", 3], ["owl", 3], ["eagle", 5]],
                                     "hash_rule": "len(key) % 8"}},
             "animations": [{"animation": 1, "events": [{"action": "resize"}]}]}
    grows_dir = _render_web_scene(spec=grows, animations=[{"index": 1, "start": 0.0, "end": 4.5}], duration=5.1)
    grows_boxes = _read_last_boxes(scene_dir=grows_dir)
    harness.check("a resize shows eight buckets and moves eagle into bucket 5's row",
                  "bucket:7" in grows_boxes and abs(grows_boxes["entry:eagle"][1] - grows_boxes["bucket:5"][1]) < 3,
                  str({name: box for name, box in grows_boxes.items() if name in ("bucket:5", "entry:eagle")}))
    report = scene_validator.validate_layout_file(grows_dir, config.settings.render.min_text_px)
    harness.check("the grown table's names are readable and clear of each other", report.ok, report.render_summary())


PROPS_DIR = config.PLAYBOOK_ROOT / "assets" / "props"           # library pictures, so no picture is searched or drawn


def test_a_room_of_four_places_fills_with_pictures_and_a_growing_thing_pushes_the_last_out_defect():
    # Defect: the core idea of a long video, a small memory filled by one big problem, was drawn as four icons floating
    # over a person, because no template could put pictures into a counted room and let one take more places. Fix:
    # `unit_chart` takes `items`: things shown by their pictures over the places they hold; `put` brings one in and
    # `grow` gives it more places, moving the others along and pushing out the one that no longer fits.
    item_list = [{"id": "worry", "src": str(PROPS_DIR / "explosion-burst.png"), "label": "Big worry"},
                 {"id": "cash", "src": str(PROPS_DIR / "cash-stack.png"), "label": "Rent"},
                 {"id": "crown", "src": str(PROPS_DIR / "crown.png"), "label": "Party"},
                 {"id": "coins", "src": str(PROPS_DIR / "gold-coins-stack.png"), "label": "Savings"}]
    spec = {"template": "unit_chart", "header": "Room for four things",
            "web_data": {"total": 4, "icon": "square", "groups": [], "items": item_list},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "put", "targets": ["worry"]},
                                             {"action": "put", "targets": ["cash"]},
                                             {"action": "put", "targets": ["crown"]},
                                             {"action": "put", "targets": ["coins"]}]},
                      {"animation": 2, "events": [{"action": "grow", "targets": ["worry", 2]}]},
                      {"animation": 3, "events": [{"action": "grow", "targets": ["worry", 3]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 2.4}, {"index": 2, "start": 2.6, "end": 4.0},
             {"index": 3, "start": 4.2, "end": 5.6}]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=6.2)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    snapshot_list = [{text["id"]: text for text in snapshot["texts"]} for snapshot in layout["snapshots"]]
    names_by_animation = [sorted(name for name in texts if name.startswith("item:")) for texts in snapshot_list]
    harness.check("four things fill the room, then the last one and the one before it are pushed out in turn",
                  names_by_animation == [["item:cash", "item:coins", "item:crown", "item:worry"],
                                    ["item:cash", "item:crown", "item:worry"], ["item:cash", "item:worry"]],
                  str(names_by_animation))
    first_worry, last_worry = snapshot_list[0]["item:worry"], snapshot_list[-1]["item:worry"]
    first_centre, last_centre = ((text["box"][0] + text["box"][2]) / 2 for text in (first_worry, last_worry))
    cash_left = snapshot_list[-1]["item:cash"]["box"][0]
    harness.check("the worry spreads over three places and the rent moves to the last one",
                  last_centre > first_centre + 200 and cash_left > last_worry["box"][2], f"{first_worry} {last_worry}")
    harness.check("the grown thing's name keeps its size", first_worry["lineHeightPx"] == last_worry["lineHeightPx"],
                  f"{first_worry['lineHeightPx']} {last_worry['lineHeightPx']}")
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("every name is readable and clear of the others", report.ok, report.render_summary())


def test_a_thing_taken_out_of_the_room_frees_its_place_and_the_others_close_the_gap_defect():
    # Defect: a room of places could only fill and push things out, so "the keys now live in a bowl by the door, so
    # they leave the room" had no way to be drawn. Fix: `unit_chart` has `take_out`: the thing lifts out and fades,
    # the things after it move back, and the free places are at the end, where the next `put` fills them.
    item_list = [{"id": "cash", "src": str(PROPS_DIR / "cash-stack.png"), "label": "Rent"},
                 {"id": "crown", "src": str(PROPS_DIR / "crown.png"), "label": "Party"},
                 {"id": "coins", "src": str(PROPS_DIR / "gold-coins-stack.png"), "label": "Savings"},
                 {"id": "trophy", "src": str(PROPS_DIR / "trophy.png"), "label": "Prize"}]
    spec = {"template": "unit_chart", "header": "Room for four things",
            "web_data": {"total": 4, "icon": "square", "groups": [], "items": item_list},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "put", "targets": ["cash"]},
                                             {"action": "put", "targets": ["crown"]},
                                             {"action": "put", "targets": ["coins"]}]},
                      {"animation": 2, "events": [{"action": "take_out", "targets": ["crown"]}]},
                      {"animation": 3, "events": [{"action": "put", "targets": ["trophy"]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 2.4}, {"index": 2, "start": 2.6, "end": 4.0},
             {"index": 3, "start": 4.2, "end": 5.6}]
    scene_dir = _render_web_scene(spec=spec, animations=animations, duration=6.2)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    snapshot_list = [{text["id"]: text for text in snapshot["texts"]} for snapshot in layout["snapshots"]]
    names_by_animation = [sorted(name for name in texts if name.startswith("item:")) for texts in snapshot_list]
    harness.check("three things come in, the middle one leaves, and the next thing put in takes a free place",
                  names_by_animation == [["item:cash", "item:coins", "item:crown"], ["item:cash", "item:coins"],
                                    ["item:cash", "item:coins", "item:trophy"]],
                  str(names_by_animation))
    centre_by_name = {(animation_index, name): (text["box"][0] + text["box"][2]) / 2
                      for animation_index, texts in enumerate(snapshot_list) for name, text in texts.items()}
    harness.check("the savings move back into the place the party left",
                  abs(centre_by_name[(1, "item:coins")] - centre_by_name[(0, "item:crown")]) < 3
                  and abs(centre_by_name[(1, "item:cash")] - centre_by_name[(0, "item:cash")]) < 3,
                  str(centre_by_name))
    harness.check("the prize put in after it stands in the third place, where the savings stood before",
                  abs(centre_by_name[(2, "item:trophy")] - centre_by_name[(0, "item:coins")]) < 3, str(centre_by_name))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("every name is readable and clear of the others", report.ok, report.render_summary())


ROOM_PLACE_PICTURE_SHARE = 0.88                               # a one-place thing's picture box, as a share of its place
ROOM_INSET_SHARE = 0.06                                       # the picture box stands this share of a place inside it
ROOM_GAP_SHARE = 0.28                                         # the gap between two places, as a share of one
ROOM_SHOVED_MIN_SHARE = 0.3                                # drawn pixels outside the room, as a share of a place's area


def _count_changed_pixels_outside(pixels: np.ndarray,
                                  reference: np.ndarray,
                                  room_box: list[float]) -> int:
    """Give me how many pixels outside `room_box` (left, top, right, bottom) differ between two frames."""

    is_changed = np.sqrt(((pixels - reference) ** 2).sum(axis=2)) > COLOUR_DISTANCE
    left, top, right, bottom = (int(round(value)) for value in room_box)
    is_changed[max(top, 0):bottom, max(left, 0):right] = False

    return int(is_changed.sum())


def test_a_grown_thing_spreads_its_box_over_its_places_and_the_pushed_one_is_seen_leaving_defect():
    # Defect: in a tall video, growing the notebook to two places left its picture one place large over the gap between
    # two grey places, the envelope pushed out vanished at once inside the room, and the room filled only y 20% to 56%
    # of the screen with places of 210 px. Fix: a held place is an outlined box that spreads over every place the thing
    # holds; a pushed thing is shoved whole past the room's edge, then falls; a tall room fills the free area.
    item_list = [{"id": "keys", "src": str(PROPS_DIR / "crown.png"), "label": "Keys"},
                 {"id": "dentist", "src": str(PROPS_DIR / "trophy.png"), "label": "Dentist"},
                 {"id": "physics", "src": str(PROPS_DIR / "cash-stack.png"), "label": "Physics problem"},
                 {"id": "bill", "src": str(PROPS_DIR / "gold-coins-stack.png"), "label": "Bill"}]
    spec = {"template": "unit_chart", "header": "A small room",
            "web_data": {"total": 4, "icon": "square", "caption": "Room for about **four** things", "groups": [],
                         "items": item_list},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "caption"},
                                             {"action": "put", "targets": ["keys"]},
                                             {"action": "put", "targets": ["dentist"]},
                                             {"action": "put", "targets": ["physics"]},
                                             {"action": "put", "targets": ["bill"]}]},
                      {"animation": 2, "events": [{"action": "grow", "targets": ["physics", 2]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 3.0}, {"index": 2, "start": 3.2, "end": 5.6}]
    shoved_second = 3.2 + 0.1 + 0.45                         # the grow's start, the push's delay, the shove
    for name, resolution, presenter_face in (("tall", (1080, 1920), TALL_PRESENTER_FACE), ("wide", (1920, 1080), None)):
        scene_dir = _render_web_scene(spec=spec, animations=animations, duration=6.2, resolution=resolution,
                                      presenter_face=presenter_face)
        layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
        picture_box = {picture["id"]: picture["box"] for picture in layout["snapshots"][-1]["pictures"]}
        place = (picture_box["keys"][2] - picture_box["keys"][0]) / ROOM_PLACE_PICTURE_SHARE
        inset = place * ROOM_INSET_SHARE
        last_pixels = _read_frame(scene_dir=scene_dir, second=5.5)
        # the grown thing's top outline, across the gap between its two places: an outline there joins them
        physics = picture_box["physics"]
        gap_centre = (physics[0] + physics[2]) / 2
        place_top = physics[1] - inset
        outline_box = [gap_centre - place * ROOM_GAP_SHARE / 3, place_top, gap_centre + place * ROOM_GAP_SHARE / 3,
                       place_top + 4]
        outline_count = _count_pixels_in(pixels=last_pixels, box=outline_box, colour=NODE_STROKE_RGB)
        outline_area = (outline_box[2] - outline_box[0]) * 4
        harness.check(f"{name}: the grown thing's box runs over the gap between its two places as one block",
                      outline_count > 0.5 * outline_area, f"{outline_count} of {outline_area:.0f} outline pixels")
        room_box = [min(box[0] for box in picture_box.values()) - inset - 8,
                    min(box[1] for box in picture_box.values()) - inset - 8,
                    max(box[2] for box in picture_box.values()) + inset + 8,
                    max(box[3] for box in picture_box.values()) + inset + 8]
        shoved_count = _count_changed_pixels_outside(pixels=_read_frame(scene_dir=scene_dir, second=shoved_second),
                                                     reference=last_pixels, room_box=room_box)
        harness.check(f"{name}: the pushed thing is drawn whole outside the room before it falls away",
                      shoved_count > ROOM_SHOVED_MIN_SHARE * place * place,
                      f"{shoved_count} pixels outside the room, a place is {place:.0f} px")
        report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
        harness.check(f"{name}: every name is readable and clear of the others", report.ok, report.render_summary())
        if name == "tall":
            width_share, height_share = _measure_drawn_box(scene_dir / "frame-5.50.png", TALL_FREE_AREA)
            harness.check("tall: the room and its caption fill the part of the screen the presenter leaves free",
                          width_share >= TALL_MIN_FILL_SHARE and height_share >= TALL_MIN_FILL_SHARE,
                          f"width {width_share:.2f}, height {height_share:.2f}")
            height_list = [round(text["box"][3] - text["box"][1]) for text in layout["snapshots"][-1]["texts"]
                           if text["id"].startswith("item:")]
            harness.check("tall: every name is a size a phone reads", min(height_list) >= TALL_MIN_NAME_HEIGHT_PX,
                          str(height_list))


def test_a_pendulum_swings_on_a_string_as_long_as_its_bob_starts_from_the_pivot_defect():
    # Defect: a pendulum's string had length 0, so its bob was pulled onto the pivot and showed as a ball hanging in
    # the air with no string. Fix: the string is as long as the bob starts from its pivot, and stays that long.
    pivot = (960, 300)
    spec = {"template": "physics", "header": "Physics",
            "web_data": {"bodies": [{"id": "bob", "shape": "ball", "x": 1260, "y": 300, "size": 80, "label": "bob"}],
                         "pendulums": [{"id": "swing", "pivot": list(pivot), "body": "bob"}]},
            "animations": [{"animation": 1, "events": [{"action": "highlight", "targets": ["bob"]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 2.0}], duration=2.6)
    snapshot_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))[
        "snapshots"]
    distance_list = []
    for snapshot in snapshot_list:
        box = next(text["box"] for text in snapshot["texts"] if text["id"] == "body:bob")
        distance_list.append(round(math.dist(pivot, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))))
    harness.check("the bob stays 300 px from its pivot as it swings", all(270 <= d <= 330 for d in distance_list),
                  str(distance_list))


def test_a_tall_terminal_wraps_its_lines_between_words_defect():
    # Defect: a tall video's terminal broke its lines at any letter, so a viewer read "har / ness" and
    # "presente / r". Fix: a line wraps between words, and only a word longer than the whole line is broken.
    page = (Path(config.PLAYBOOK_ROOT) / "renderer_web" / "templates" / "terminal.html").read_text(encoding="utf-8")
    harness.check("no terminal rule breaks a word at any letter", "break-all" not in page)
    harness.check("a word longer than the line may still break", "overflow-wrap: anywhere" in page)


TERMINAL_ROW_MAX_FONT_SHARE = 1.9                             # a one-row line's text is under this many font sizes tall


def _render_tall_terminal(line_list: list[tuple[str, str]]) -> tuple[Path, list[dict]]:
    """Render a tall terminal of these (kind, text) lines beside the presenter's face and give me its folder and the
    layout of each line at the end: `{"id", "box", "font_px", "is_one_row"}`."""

    lines = [{"id": f"l{number}", "kind": kind, "text": text} for number, (kind, text) in enumerate(line_list)]
    spec = {"template": "terminal", "header": "Terminal",
            "web_data": {"title": "bash", "prompt": "$", "lines": lines},
            "animations": [{"animation": 1, "events": [{"action": "type", "targets": [line["id"] for line in lines]}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 8.0}], duration=8.6,
                                  resolution=(1080, 1920), presenter_face=TALL_PRESENTER_FACE)
    text_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))[
        "snapshots"][-1]["texts"]
    row_list = []
    for text in text_list:
        if not text["id"].startswith("line:"):
            continue
        font_px = text["screenLineHeightPx"] / 1.2
        row_list.append({"id": text["id"], "box": text["box"], "font_px": font_px,
                         "is_one_row": (text["box"][3] - text["box"][1]) < TERMINAL_ROW_MAX_FONT_SHARE * font_px})

    return scene_dir, row_list


def test_a_tall_terminal_fits_its_longest_line_and_its_window_to_its_lines_defect():
    # Defect: in a tall video the terminal drew every line at 46 px in a window as tall as the free part of the screen:
    # a line of 28 letters wrapped as "4 voice, pictures, / presenter" and about 40% of the window stood empty. Fix: the
    # text is sized so the longest line fits the window in one row (down to 44 px, longer lines wrap between words),
    # and the lines start at the top of the window, as in a real terminal (they were once spread over the window's height,
    # which moved every line when one was added).
    scene_dir, row_list = _render_tall_terminal([("command", "ls output"),
                                                 ("output", "4 voice, pictures, presenter"),
                                                 ("output", "harness")])
    harness.check("every line, the 28-letter one too, stands in one row",
                  len(row_list) == 3 and all(row["is_one_row"] for row in row_list), str(row_list))
    harness.check("the text is at least as large as a phone reads", min(row["font_px"] for row in row_list) >= 44,
                  str([round(row["font_px"]) for row in row_list]))
    frame = sorted((scene_dir / "keyframes").glob("*.png"))[-1]
    width_share, height_share = _measure_drawn_box(frame, TALL_FREE_AREA)
    harness.check("the window fills most of the part of the screen the presenter leaves free",
                  width_share >= TALL_MIN_FILL_SHARE and height_share >= TALL_MIN_FILL_SHARE,
                  f"width {width_share:.2f}, height {height_share:.2f}")
    first_top = min(row["box"][1] for row in row_list)
    last_bottom = max(row["box"][3] for row in row_list)
    # the window's top edge, its title bar and the text area's padding come to 109 px below the free area's top
    harness.check("the lines start at the top of the window, one row after another",
                  first_top - TALL_FREE_AREA[1] < 130 and last_bottom < TALL_FREE_AREA[3],
                  f"{first_top} to {last_bottom}")
    # ten long lines do not fit in one row each: they wrap between words, shrink only as far as the height needs, and
    # every row stays inside the free part of the screen
    long_line_list = [("command", "d2v run --profile harness --topic bits")]
    long_line_list += [("output", f"{number} the quick brown fox jumps over the lazy dog again") for number in range(9)]
    _, long_row_list = _render_tall_terminal(long_line_list)
    free_top, free_bottom = TALL_FREE_AREA[1], TALL_FREE_AREA[3]
    outside_list = [row["box"] for row in long_row_list if row["box"][1] < free_top or row["box"][3] > free_bottom]
    harness.check("ten long lines all stand inside the free part of the screen",
                  len(long_row_list) == 10 and not outside_list, str(outside_list))


def test_a_pie_with_two_small_neighbouring_slices_writes_their_labels_apart_defect():
    # Defect: a wide donut of "Meer" 97, "Süßwasser" 2 and "Eis" 1 wrote the labels of the two small slices at the same
    # place at the top of the ring, "Süßwasser" over "Eis". Fix: a label that would stand on the label before it moves
    # along the ring's edge until it is clear, and a line joins it to its slice.
    spec = {"template": "pie", "header": "Wo das Wasser der Erde ist",
            "web_data": {"donut": True, "centre": {"value": "97 %", "caption": "ist Salzwasser"},
                         "slices": [{"id": "sea", "label": "Meer", "value": 97},
                                    {"id": "fresh", "label": "Süßwasser", "value": 2, "style": "success"},
                                    {"id": "ice", "label": "Eis", "value": 1, "style": "secondary"}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 3.0}], duration=3.5)
    box_dict = {text_id: box for text_id, box in _read_last_boxes(scene_dir).items() if text_id.startswith("slice:")}
    harness.check("the pie writes the three labels", len(box_dict) == 3, str(sorted(box_dict)))
    overlap_list = []
    for first_id, first in box_dict.items():
        for second_id, second in box_dict.items():
            is_overlapping = first_id < second_id and first[0] < second[2] and second[0] < first[2] \
                and first[1] < second[3] and second[1] < first[3]
            if is_overlapping:
                overlap_list.append((first_id, second_id))
    harness.check("no label stands on another label", not overlap_list,
                  f"{overlap_list} overlap: {box_dict}")
    harness.check("every label stands inside the frame",
                  all(box[0] >= 0 and box[2] <= 1920 and box[1] >= 0 and box[3] <= 1080 for box in box_dict.values()),
                  str(box_dict))


def _find_size_findings(width: int,
                        height: int,
                        frame: tuple[int, int] | None) -> list[str]:
    """Give me the findings `check_scene` writes for one `motion` object of this size in this frame (the default frame when None)."""

    data = {"objects": [{"id": "person", "src": "photo:Marie Curie", "width": width, "height": height, "x": 540, "y": 960}]}
    report = ValidationReport("motion")
    if frame is None:
        web_template_contract_service.check_scene(template="motion", scene_data=data, events=[], report=report)
    else:
        web_template_contract_service.check_scene(template="motion", scene_data=data, events=[], report=report, frame=frame)

    return [finding.detail for finding in report.findings]


def test_a_photo_of_a_person_may_fill_the_height_of_a_tall_frame_defect():
    # Defect: a tall 1080 x 1920 Short refused a motion scene whose photo of a person was 1343 high ("objects/0/height: 1343
    # is greater than the maximum of 900"), since the object sizes were capped for the wide frame.
    # Fix: in a tall frame an object's width and height may be up to the frame's own width and height, and the wide
    # frame keeps 1600 wide by 900 high.
    tall = (1080, 1920)
    harness.check("a person 1343 high passes in a tall frame", _find_size_findings(width=900, height=1343, frame=tall) == [],
                  str(_find_size_findings(width=900, height=1343, frame=tall)))
    harness.check("an object as big as the whole tall frame passes", _find_size_findings(width=1080, height=1920, frame=tall) == [],
                  str(_find_size_findings(width=1080, height=1920, frame=tall)))
    too_high = _find_size_findings(width=900, height=1921, frame=tall)
    harness.check("one pixel over the tall frame's height is refused with the frame's own height as the limit",
                  len(too_high) == 1 and "objects/0/height" in too_high[0] and "1920" in too_high[0], str(too_high))
    too_wide = _find_size_findings(width=1081, height=900, frame=tall)
    harness.check("one pixel over the tall frame's width is refused with the frame's own width as the limit",
                  len(too_wide) == 1 and "objects/0/width" in too_wide[0] and "1080" in too_wide[0], str(too_wide))


def test_a_wide_frame_keeps_the_motion_objects_sizes_it_had():
    wide_frame = (1920, 1080)
    harness.check("1600 wide by 900 high passes in the wide frame, given or not",
                  _find_size_findings(width=1600, height=900, frame=wide_frame) == []
                  and _find_size_findings(width=1600, height=900, frame=None) == [], "")
    high = _find_size_findings(width=900, height=1343, frame=wide_frame)
    harness.check("1343 high is still refused in the wide frame, with 900 as the limit",
                  len(high) == 1 and "objects/0/height" in high[0] and "900" in high[0], str(high))
    wide = _find_size_findings(width=1601, height=900, frame=None)
    harness.check("1601 wide is still refused with no frame given, with 1600 as the limit",
                  len(wide) == 1 and "objects/0/width" in wide[0] and "1600" in wide[0], str(wide))


def test_the_limit_that_follows_the_frame_is_in_the_contract_only_and_the_models_are_told_defect():
    # Defect: the catalogue the scene designer reads said an object may be 900 high in every frame, so a person's photo
    # never came out large in a Short. Fix: the contract keeps the wide limit in `maximum`, names the tall frame's
    # (`tall_frame_maximum`), and says in words what each frame allows; the catalogue shows the words, never the key.
    contract = web_template_contract_service.load_web_template_contracts()["motion"]
    object_item = contract.data_schema["properties"]["objects"]["items"]["properties"]
    harness.check("the width and the height each name the axis whose frame size is their tall limit",
                  object_item["width"].get("tall_frame_maximum") == {"axis": "x"}
                  and object_item["height"].get("tall_frame_maximum") == {"axis": "y"}, str(object_item["width"]) + str(object_item["height"]))
    harness.check("the wide limits stay 1600 and 900 in `maximum`", (object_item["width"]["maximum"], object_item["height"]["maximum"]) == (1600, 900),
                  str((object_item["width"]["maximum"], object_item["height"]["maximum"])))
    catalogue = web_template_catalogue_service.render_catalogue()
    harness.check("the catalogue never shows the key", "tall_frame_maximum" not in catalogue, "a page-only key is in the models' text")
    harness.check("the catalogue tells the model the tall frame's height limit in words", "1920" in object_item["height"]["description"]
                  and "1920" in catalogue.split("## `motion`", 1)[1].split("\n## `", 1)[0], object_item["height"]["description"])


def test_a_tall_motion_scene_is_checked_against_the_tall_frames_sizes_defect():
    # Defect: the scene check of a Short asked the wide frame's limits, so a motion scene with a 1343 high photo was
    # refused as SPEC_SCHEMA before anything else was looked at. Fix: the compile of a scene gives the video's frame to
    # the contract check; a scene with no picture of a place is then refused for that alone (MOTION_NO_PLACE).
    spec = {"template": "motion", "header": "Marie Curie",
            "web_data": {"objects": [{"id": "person", "src": "photo:Marie Curie", "width": 900, "height": 1343, "x": 540, "y": 960}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["person"]}]}]}
    scene = {"slug": "s01-curie", "duration": 3.5, "animations": [{"index": 1, "start": 0.0, "end": 3.0}]}
    _, tall_report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene, resolution=(1080, 1920), fps=15)
    harness.check("in a tall frame the 1343 high photo is not refused for its size", harness.codes(tall_report) == {"MOTION_NO_PLACE"},
                  tall_report.render_summary())
    _, wide_report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene, resolution=(1920, 1080), fps=15)
    wide_detail_list = [finding.detail for finding in wide_report.findings]
    harness.check("in a wide frame it is still refused for its size, with 900 as the limit", harness.codes(wide_report) == {"SPEC_SCHEMA"}
                  and len(wide_detail_list) == 1 and "objects/0/height" in wide_detail_list[0] and "900" in wide_detail_list[0],
                  str(wide_detail_list))
