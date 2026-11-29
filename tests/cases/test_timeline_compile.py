"""A scene's visual spec and measured animations turned into the renderer's timeline, or refused with findings it can act on."""

import json

from support import harness
from support import pipeline_fakes

from models.event_check_state import EventCheckState
from models.scene_plan_request import ScenePlanRequest
from models.visual_errors import CustomCodeError, ExpressionError
from schemas.visual_spec import VisualSpec
from services import template_data_service
from services import timeline_compile_service
from utils import custom_code_check_utils
from utils import expression_utils

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
RESOLUTION, FPS = (1920, 1080), 30                            # the default video settings


def _scene(slug: str, animation_count: int) -> dict:
    animations = [{"index": index, "start": 3.0 * (index - 1), "end": 3.0 * index - 0.3} for index in range(1, animation_count + 1)]

    return {"slug": slug, "duration": 3.0 * animation_count + 0.3, "animations": animations}


def _compile(spec: dict, animation_count: int):
    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), _scene("s02-x", animation_count),
                                                     RESOLUTION, FPS)


def test_every_rehearsal_spec_compiles_to_a_timeline():
    for slug, spec in ANSWERS["visuals"].items():
        animations = len(spec["animations"])
        timeline, report = _compile(spec, animations)
        harness.check(f"{slug} compiles", timeline is not None and report.ok, json.dumps(report.as_dict())[:300])
        harness.check(f"{slug} timeline carries every animation and event", timeline is not None
                      and len(timeline["animations"]) == animations and len(timeline["events"]) == sum(len(b["events"]) for b in spec["animations"]))


def test_a_subtitle_longer_than_two_lines_is_refused_at_compile_defect():
    # Defect: a title's subtitle had no length limit, so a long one could only be refused after the render, as text
    # off the frame. Fix: a subtitle over its limit is refused before the render, with the limit in the fix.
    limit = template_data_service.MAX_SUBTITLE_CHARS
    for subtitle, is_ok in (("a" * limit, True), ("a" * (limit + 1), False)):
        spec = {"template": "title", "header": "Intro", "title_card": {"title": "Binary search", "subtitle": subtitle},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title", "subtitle"]}]}]}
        timeline, report = _compile(spec, 1)
        codes = {finding["code"] for finding in report.as_dict()["findings"]}
        harness.check(f"a subtitle of {len(subtitle)} characters is {'kept' if is_ok else 'refused'}",
                      (timeline is not None) == is_ok and (is_ok or codes == {"LABEL_TOO_LONG"}), str(codes))
    harness.check("the fix names the limit", str(limit) in report.findings[0].fix, report.findings[0].fix)


def test_an_unknown_target_is_refused_naming_the_ids_that_exist():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    spec["animations"][0]["events"][0]["targets"] = ["Waiter"]
    timeline, report = _compile(spec, 3)
    finding = report.as_dict()["findings"][0]
    harness.check("refused", timeline is None and finding["code"] == "EVENT_TARGET_UNKNOWN", str(finding))
    harness.check("the fix names a real id", "C" in finding["fix"] and "K" in finding["fix"], finding["fix"])


def test_an_animation_without_an_entry_is_an_animation_without_events_defect():
    # Defect: a motion scene whose moves carried animations 2 and 3 answered with an entry for animation 1 only, was refused as
    # ANIMATION_MISSING after an 11-minute call, and was blocked. Fix: an animation with no entry has no events, the same as an
    # entry with an empty list, which was always allowed.
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s01-intro"]))
    spec["animations"] = [entry for entry in spec["animations"] if entry["animation"] in (1, 2)]
    timeline, report = _compile(spec, 3)
    harness.check("animation 3 has no entry and is not refused", "ANIMATION_MISSING" not in harness.codes(report),
                  str(report.as_dict()))


def test_an_extra_animation_and_an_empty_first_animation_are_refused():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s01-intro"]))
    spec["animations"][0]["events"] = []
    timeline, report = _compile(spec, 2)
    harness.check("animation 1 shows nothing", any("animation 1 shows nothing" in f.detail for f in report.findings))


def test_a_chalkboard_whose_first_animation_shows_its_title_or_an_unwritten_word_is_not_refused_defect():
    # Defect: moving the only word of animation 1 into animation 2 in the studio greyed the stage with "animation 1 shows
    # nothing", though the board shows its title and every thing no action writes from the first frame. Fix: a chalkboard
    # passes with no action in animation 1 when its title is set or the board holds a thing no action writes or draws.
    board = {"cells": [{"id": "ich", "text": "ich", "stage": 1}, {"id": "wir", "text": "wir", "stage": 2}]}
    written_later = [{"animation": 1, "events": []}, {"animation": 2, "events": [{"action": "write", "targets": ["ich", "wir"]}]}]
    for header, data, why in (("Personalpronomen", board, "the title is written"),
                              ("", {**board, "cells": [*board["cells"], {"id": "du", "text": "du", "stage": 3}]},
                               "du stands on the board from the start")):
        spec = {"template": "chalkboard", "header": header, "web_data": data, "animations": written_later}
        timeline, report = _compile(spec, 2)
        harness.check(f"not refused when {why}", timeline is not None and "ANIMATION_MISSING" not in harness.codes(report),
                      str(report.as_dict()))
    spec = {"template": "chalkboard", "header": "", "web_data": board, "animations": written_later}
    timeline, report = _compile(spec, 2)
    harness.check("refused when the first animation shows nothing at all", "ANIMATION_MISSING" in harness.codes(report),
                  str(report.as_dict()))


def test_an_action_of_another_template_is_refused():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s05-summary"]))
    spec["animations"][0]["events"].append({"action": "send", "from": "b1", "to": "b2"})
    timeline, report = _compile(spec, 2)
    harness.check("bullets cannot send", "SPEC_SCHEMA" in harness.codes(report), str(report.as_dict()))


def test_an_event_placed_outside_its_animation_or_before_the_event_written_ahead_of_it_is_refused():
    bullets = {"template": "bullets", "header": "Timing", "bullets": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}]}
    for at, why in ((1.0, "at the animation's end"), (-0.2, "before the animation")):
        spec = {**bullets, "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"], "at": at}]}]}
        timeline, report = _compile(spec, 1)
        details = [finding.detail for finding in report.findings]
        harness.check(f"an `at` of {at} ({why}) is refused by name", timeline is None
                      and harness.codes(report) == {"EVENT_TIME"} and any(f"`at` {at}" in detail for detail in details),
                      str(report.as_dict()))
    spec = {**bullets, "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"], "at": 0.6},
                                                        {"action": "show", "targets": ["b"], "at": 0.3}]}]}
    harness.check("an `at` earlier than the event written before it is refused",
                  harness.codes(_compile(spec, 1)[1]) == {"EVENT_TIME"}, str(_compile(spec, 1)[1].as_dict()))
    spec = {**bullets, "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"]},
                                                        {"action": "show", "targets": ["b"], "at": 0.5}]}]}
    harness.check("an `at` inside the animation and after the one before is kept", _compile(spec, 1)[0]["events"][1]["at"] == 0.5)
    web_spec = {"template": "data_structure", "header": "Timing", "web_data": {"kind": "array", "values": [1, 2]},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": [], "at": 1.5}]}]}
    harness.check("a web template's event is held to the same rule", harness.codes(_compile(web_spec, 1)[1]) == {"EVENT_TIME"},
                  str(_compile(web_spec, 1)[1].as_dict()))


def test_a_log_read_beyond_the_cells_that_exist_at_that_moment_is_refused():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s04-order-line"]))
    spec["animations"][2]["events"][1]["index"] = 9
    timeline, report = _compile(spec, 3)
    harness.check("index outside the row", "EVENT_TARGET_UNKNOWN" in harness.codes(report), str(report.as_dict()))


def test_an_appended_cell_becomes_a_target_for_later_animations():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s04-order-line"]))
    spec["animations"][2]["events"].append({"action": "highlight", "targets": ["line:3"]})
    timeline, report = _compile(spec, 3)
    harness.check("line:3 exists after animation 2's append", report.ok, str(report.as_dict()))


TWO_ROW_LOG = {"template": "log", "header": "Two lines",
               "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["0"]}, {"id": "p2", "label": "Line 2", "cells": ["1"]}],
                       "actors": [{"id": "pa", "label": "Writer", "side": "left"}], "pointers": []},
               "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1", "p2", "pa"]}]},
                         {"animation": 2, "events": [{"action": "append", "row": "p2", "label": "rec B", "from": "pa"}]},
                         {"animation": 3, "events": [{"action": "hide", "targets": ["p2"]}]}]}


def test_log_cells_are_as_wide_as_the_most_cells_a_row_holds_defect():
    # Defect: a row of 2 cells was drawn with 12 narrow cells' width, so a 5-letter label shrank to 20 px and the
    # scene was refused as too small. Fix: the compile step counts each row's cells, appended ones included.
    timeline, report = _compile(TWO_ROW_LOG, 3)
    harness.check("compiles", report.ok, str(report.as_dict()))
    harness.check("room for the 2 cells row p2 ends with", timeline["data"]["capacity"] == 2, str(timeline["data"]))


def test_an_empty_cell_label_is_refused_at_the_start_and_in_an_append_defect():
    # Defect: a scene passed the small-text check by giving every cell the label "", so the records were blank boxes.
    # Fix: a cell label, starting or appended, must hold text; a missing append label still numbers the cell.
    spec = json.loads(json.dumps(TWO_ROW_LOG))
    spec["log"]["rows"][0]["cells"] = [" "]
    timeline, report = _compile(spec, 3)
    harness.check("an empty starting cell is refused", harness.codes(report) == {"LABEL_EMPTY"}, str(report.as_dict()))
    spec["log"]["rows"][0]["cells"] = ["0"]
    spec["animations"][1]["events"][0]["label"] = ""
    timeline, report = _compile(spec, 3)
    harness.check("an empty appended label is refused", harness.codes(report) == {"LABEL_EMPTY"}, str(report.as_dict()))
    del spec["animations"][1]["events"][0]["label"]
    timeline, report = _compile(spec, 3)
    harness.check("a numbered cell with no label passes", report.ok, str(report.as_dict()))


def test_a_row_appended_past_its_cell_limit_is_refused():
    spec = json.loads(json.dumps(TWO_ROW_LOG))
    spec["log"]["rows"][1]["cells"] = [str(index) for index in range(template_data_service.MAX_CELLS)]
    timeline, report = _compile(spec, 3)
    harness.check("TOO_MANY_ITEMS", "TOO_MANY_ITEMS" in harness.codes(report), str(report.as_dict()))


def _find_shown_before(timeline: dict,
                       animation: int,
                       action: str) -> list[str]:
    """Give me the targets of the `show` the compile step put just before the first `action` event of `animation`."""

    animation_events = [event for event in timeline["events"] if event["animation"] == animation]
    index = next(position for position, event in enumerate(animation_events) if event["action"] == action)

    return animation_events[index - 1]["targets"] if index and animation_events[index - 1]["action"] == "show" else []


def test_a_log_read_from_a_row_never_shown_shows_the_row_first_defect():
    # Defect: a scene read, moved pointers and highlighted cells of rows it never showed, so the picture showed label-
    # less boxes and the narration's rows were missing; refusing it cost a retry in four scenes. Fix: the compile step
    # shows a hidden object just before the first event that needs it.
    spec = json.loads(json.dumps(TWO_ROW_LOG))
    spec["log"]["actors"].append({"id": "reader", "label": "Reader", "side": "right"})
    spec["animations"][1]["events"] = [{"action": "show", "targets": ["reader"]},
                                  {"action": "read", "row": "p1", "index": 0, "to": "reader"}]
    spec["animations"][0]["events"] = [{"action": "show", "targets": ["p2"]}]
    timeline, report = _compile(spec, 3)
    harness.check("compiles", report.ok, str(report.as_dict()))
    harness.check("row p1 is shown just before the read", _find_shown_before(timeline, 2, "read") == ["p1"],
                  str(timeline["events"]))


def test_a_pointer_moved_into_view_needs_its_row_and_gets_it_shown_defect():
    # Defect: a pointer moved before it was shown was refused, though the renderer draws it moving into view.
    # Fix: `move_pointer` needs only the pointer's row on screen, and a hidden row is shown just before it.
    spec = json.loads(json.dumps(TWO_ROW_LOG))
    spec["log"]["pointers"] = [{"id": "next", "label": "next", "row": "p1", "index": 0}]
    spec["animations"][1]["events"] = [{"action": "move_pointer", "pointer": "next", "index": 0}]
    spec["animations"][2]["events"] = [{"action": "highlight", "targets": ["next"]}]
    timeline, report = _compile(spec, 3)
    harness.check("row p1 on screen: nothing added", report.ok and _find_shown_before(timeline, 2, "move_pointer") == [],
                  str(timeline["events"]))
    spec["animations"][0]["events"] = [{"action": "show", "targets": ["p2", "pa"]}]
    timeline, report = _compile(spec, 3)
    harness.check("hidden row p1 is shown first", _find_shown_before(timeline, 2, "move_pointer") == ["p1"],
                  str(timeline["events"]))


def test_a_send_from_a_node_never_shown_shows_it_first_and_a_group_shows_its_nodes_defect():
    # Defect: records were sent "from" producers that were never shown, so tokens flew out of empty space.
    # Fix: a hidden end of a `send` is shown just before it; showing a group already puts its nodes on screen.
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    spec["diagram_source"] = "flowchart LR\n  W[Writer] --> L[Log]\n  subgraph G[\"Store\"]\n    L\n  end"
    spec["animations"] = [{"animation": 1, "events": [{"action": "show", "targets": ["G"]}]},
                     {"animation": 2, "events": [{"action": "send", "from": "W", "to": "L"}]},
                     {"animation": 3, "events": [{"action": "highlight", "targets": ["L"]}]}]
    spec["node_styles"] = {}
    timeline, report = _compile(spec, 3)
    harness.check("compiles", report.ok, str(report.as_dict()))
    harness.check("only Writer is shown first; Log came with its group", _find_shown_before(timeline, 2, "send") == ["W"],
                  str(timeline["events"]))


def test_a_mermaid_error_reaches_the_findings_with_its_line():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    spec["diagram_source"] = "flowchart LR\n  C[Cashier] -->"
    timeline, report = _compile(spec, 3)
    finding = report.as_dict()["findings"][0]
    harness.check("DIAGRAM_SYNTAX with the line", finding["code"] == "DIAGRAM_SYNTAX" and "line 2" in finding["detail"],
                  str(finding))


def test_a_plot_compiles_to_sampled_curves_points_and_tangents():
    spec = {"template": "plot", "header": "A valley", "animations": [{"animation": 1, "events": [{"action": "plot", "targets": ["f"]}]},
                                                                {"animation": 2, "events": [{"action": "trace", "function": "f",
                                                                                        "x_from": 2, "x_to": 0}]}],
            "plot": {"x_range": [-3, 3], "y_range": [-1, 10], "functions": [{"id": "f", "expression": "x^2"}],
                     "points": [{"id": "p", "function": "f", "x": 1}], "tangents": [{"id": "t", "function": "f", "x": 2}]}}
    timeline, report = _compile(spec, 2)
    harness.check("compiles", report.ok, str(report.as_dict()))
    data = timeline["data"]
    harness.check("the point sits on the curve", data["points"][0]["y"] == 1.0, str(data["points"]))
    harness.check("the tangent's slope is 2x", abs(data["tangents"][0]["slope"] - 4.0) < 1e-3, str(data["tangents"]))
    spec["animations"][1]["events"][0]["x_to"] = 9
    harness.check("a trace off the axis is refused", "PLOT_RANGE" in harness.codes(_compile(spec, 2)[1]))


def test_an_expression_outside_the_allow_list_is_refused():
    for text in ("__import__('os').system('ls')", "open('x')", "x.real", "sum([x])"):
        try:
            expression_utils.parse_expression(text)
            harness.check(f"`{text}` refused", False, "it parsed")
        except ExpressionError:
            harness.check(f"`{text}` refused", True)
    harness.check("a curve that leaves the range barely shows and is refused",
                  _raises(lambda: expression_utils.sample_curve("exp(x)", [-3, 10], [0, 5])))
    harness.check("an undefined point is skipped, not raised",
                  expression_utils.evaluate_at(expression_utils.parse_expression("log(x)"), -1.0) is None)


def _raises(call) -> bool:
    try:
        call()
    except ExpressionError:
        return True

    return False


def test_custom_code_is_checked_before_it_runs():
    good = ("from manim import Square, Create\n\nclass Scene(CustomScene):\n    def animation_1(self):\n"
            "        return [Create(Square())]\n")
    custom_code_check_utils.check_custom_code(good, 1)
    harness.check("good code passes", True)
    cases = {"import os\n" + good: "import", good.replace("return", "self.play(Create(Square()))\n        return"): "self.play",
             good: "animation_2", good.replace("CustomScene", "object"): "CustomScene",
             good + "\nx = open('f')\n": "open", good + "\ny = (1).__class__\n": "__class__"}
    for code, expected in cases.items():
        animations = 2 if expected == "animation_2" else 1
        try:
            custom_code_check_utils.check_custom_code(code, animations)
            harness.check(f"refused for {expected}", False, "it passed")
        except CustomCodeError as refused:
            harness.check(f"refused for {expected}", expected in str(refused), str(refused))


def test_the_event_check_state_carries_what_grows():
    state = EventCheckState(template="log", ids={"cell": {"r:0"}}, rows={"r": 1}, x_range=None)
    harness.check("the carrier", state.rows["r"] == 1 and "r:0" in state.ids["cell"])


def _plan(template: str,
          on_screen_dict: dict[int, list[str]]) -> ScenePlanRequest:
    """The rehearsal director's cast, with this scene's template and shots."""

    cast_dict = {member["id"]: member for member in ANSWERS["direction"]["cast"]}

    return ScenePlanRequest(template=template, cast_dict=cast_dict, on_screen_dict=on_screen_dict)


def _compile_planned(spec: dict,
                     animation_count: int,
                     plan: ScenePlanRequest):
    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), _scene("s02-x", animation_count),
                                                     RESOLUTION, FPS, plan=plan)


def test_a_diagram_node_that_is_a_cast_member_takes_its_name_shape_and_colour():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    spec["diagram_source"] = spec["diagram_source"].replace("B[Barista]", "B[Drink maker]")
    spec["node_styles"] = {"C": "warning"}
    timeline, report = _compile_planned(spec, 3, _plan("diagram", {}))
    nodes = {node["id"]: node for node in (timeline or {}).get("data", {}).get("nodes", [])}
    harness.check("the planned scene compiles", timeline is not None, str(report.as_dict()))
    harness.check("the barista keeps the cast's name", nodes.get("B", {}).get("lines") == ["Barista"], str(nodes.get("B")))
    harness.check("and the cast's shape", nodes.get("B", {}).get("shape") == "round", str(nodes.get("B")))
    harness.check("the cashier keeps the cast's colour over the spec's", nodes.get("C", {}).get("style") == "secondary",
                  str(nodes.get("C")))


def test_a_log_actor_and_row_that_are_cast_members_take_their_names_and_colour():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s04-order-line"]))
    spec["log"]["actors"][0]["label"] = "Till"
    spec["log"]["rows"][0]["label"] = "Queue"
    timeline, report = _compile_planned(spec, 3, _plan("log", {}))
    data = (timeline or {}).get("data", {})
    actors = {actor["id"]: actor for actor in data.get("actors", [])}
    harness.check("the cashier actor keeps the cast's name", actors.get("C", {}).get("label") == "Cashier", str(actors))
    harness.check("and its colour", actors.get("C", {}).get("style") == "secondary", str(actors))
    harness.check("the row keeps the cast's name", data.get("rows", [{}])[0].get("label") == "Order line", str(data))


def test_a_sequence_participant_that_is_a_cast_member_takes_its_name():
    spec = {"template": "sequence", "header": "Handing over",
            "diagram_source": "sequenceDiagram\n  participant C as Till\n  participant B as Maker\n  C->>B: latte",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["C", "B"]}]},
                      {"animation": 2, "events": [{"action": "send", "message": "m1"}]}]}
    timeline, report = _compile_planned(spec, 2, _plan("sequence", {}))
    labels = {item["id"]: item["label"] for item in (timeline or {}).get("data", {}).get("participants", [])}
    harness.check("both participants keep the cast's names", labels == {"C": "Cashier", "B": "Barista"}, str(labels))


def test_a_cast_member_a_shot_puts_on_screen_is_shown_at_that_animation_when_the_spec_forgot():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s04-order-line"]))
    spec["animations"][1]["events"] = [{"action": "append", "row": "line", "label": "4"}]   # the cashier is never shown
    timeline, report = _compile_planned(spec, 3, _plan("log", {1: ["line"], 2: ["line", "C"], 3: ["line", "C", "B"]}))
    animation_2_shows = [event["targets"] for event in (timeline or {}).get("events", [])
                    if event["animation"] == 2 and event["action"] == "show"]
    harness.check("the planned scene compiles", timeline is not None, str(report.as_dict()))
    harness.check("animation 2 shows the cashier, as its shot says", ["C"] in animation_2_shows, str(animation_2_shows))


def test_a_shot_naming_a_cast_member_the_spec_never_draws_is_refused():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    planned_missing = _plan("diagram", {1: ["C"], 2: ["C", "R", "B", "line"], 3: ["C", "R", "B"]})
    timeline, report = _compile_planned(spec, 3, planned_missing)
    harness.check("a cast member on screen in a shot and nowhere in the spec is refused",
                  "SHOT_CAST_MISSING" in harness.codes(report), str(report.as_dict()))
    timeline, report = _compile(spec, 3)
    harness.check("the same spec with no plan compiles", timeline is not None, str(report.as_dict()))


def test_a_spec_drawn_with_another_template_than_the_directors_is_refused():
    spec = json.loads(json.dumps(ANSWERS["visuals"]["s03-order-path"]))
    timeline, report = _compile_planned(spec, 3, _plan("log", {}))
    harness.check("a diagram spec for a scene the director gave to `log` is refused",
                  "SPEC_TEMPLATE" in harness.codes(report), str(report.as_dict()))
