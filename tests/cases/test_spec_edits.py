"""The enhancer's edits: small named changes to a scene's last spec, applied by the program, each refused by name when
it names an animation or a line the spec does not have."""

import copy
import json
import tempfile
import types
from pathlib import Path

from support import harness
from support import pipeline_fakes

from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from prompts import enhance_messages
from schemas.spec_edit_record import SpecEditRecord
from services import scene_build_service
from services import spec_edit_service
from services.ignore_list_service import IgnoreList


def test_the_repair_request_shows_the_spec_as_the_answer_spells_it_with_no_empty_fields():
    record = {"template": "diagram", "header": "Path", "node_styles": {},
              "animations": [{"animation": 1, "events": [{"action": "send", "from_id": "R", "to": "B", "label": "latte",
                                                 "row": None, "index": None, "targets": [], "text": ""}]}]}
    shown = enhance_messages._render_as_answered(record)
    event = shown["animations"][0]["events"][0]
    harness.check("the record's from_id is shown as the answer's from", event.get("from") == "R" and "from_id" not in event,
                  str(event))
    harness.check("empty fields are left out at every level", set(event) == {"action", "from", "to", "label"}
                  and "node_styles" not in shown, str(shown))

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
DIAGRAM = ANSWERS["visuals"]["s03-order-path"]                # a diagram spec whose source has 7 lines and 3 animations


def _apply(spec: dict,
           edits: list[dict],
           animation_count: int | None = None):
    """`animation_count` is the script's; by default the spec holds every animation of it."""

    count = len(spec.get("animations", [])) if animation_count is None else animation_count

    return spec_edit_service.apply_spec_edits(spec=copy.deepcopy(spec), edits=edits, animation_count=count)


def test_an_animation_the_first_spec_left_out_is_added_in_its_place():
    # a motion scene's first design named only animation 3 of a 5-animation script; the repair fills animations 1, 2, 4 and 5
    spec = {**copy.deepcopy(DIAGRAM), "animations": [DIAGRAM["animations"][2] | {"animation": 3}]}
    shown = [{"action": "show", "targets": ["C"]}]
    edits = [{"op": "replace_animation", "animation": animation, "events": shown} for animation in (5, 1, 2, 4)]
    edited, findings = _apply(spec, edits, animation_count=5)
    harness.check("no finding", findings == [], str(findings))
    harness.check("the spec holds animations 1 to 5 in order", [entry["animation"] for entry in edited["animations"]] == [1, 2, 3, 4, 5],
                  str(edited["animations"]))
    harness.check("animation 3 is kept as it was", edited["animations"][2] == spec["animations"][0], str(edited["animations"][2]))
    refused, findings = _apply(spec, [{"op": "replace_animation", "animation": 6, "events": shown}], animation_count=5)
    harness.check("an animation past the script's last is still refused", refused is None and "1 to 5" in findings[0]["fix"],
                  str(findings))


def test_an_animation_s_events_are_replaced_and_nothing_else_moves():
    events = [{"action": "show", "targets": ["C"]}, {"action": "highlight", "targets": ["C"]}]
    edited, findings = _apply(DIAGRAM, [{"op": "replace_animation", "animation": 1, "events": events}])
    harness.check("no finding", findings == [], str(findings))
    harness.check("animation 1 holds the new events", edited["animations"][0]["events"] == events, str(edited["animations"][0]))
    harness.check("animations 2 and 3 are untouched", edited["animations"][1:] == DIAGRAM["animations"][1:])
    harness.check("the source is untouched", edited["diagram_source"] == DIAGRAM["diagram_source"])


def test_source_lines_are_replaced_inserted_and_deleted_by_their_numbers():
    lines = DIAGRAM["diagram_source"].split("\n")
    edits = [{"op": "replace_source_line", "line": 2, "text": "  C[Till] --> R"},
             {"op": "insert_source_line", "line": 7, "text": "  B --> C"},
             {"op": "delete_source_line", "line": 1}]
    edited, findings = _apply(DIAGRAM, edits)
    harness.check("no finding", findings == [], str(findings))
    # the numbers are the lines of the spec as it was sent: line 1 removed, line 2 replaced, a line after line 7
    expected = ["  C[Till] --> R", *lines[2:7], "  B --> C"]
    harness.check("each edit lands on the line it names in the spec as sent",
                  edited["diagram_source"].split("\n") == expected, edited["diagram_source"])


def test_a_field_is_set_and_the_spec_still_has_to_parse():
    edited, findings = _apply(DIAGRAM, [{"op": "set_field", "field": "header", "field_content": "Where an order goes"}])
    harness.check("the header is set", findings == [] and edited["header"] == "Where an order goes", str(findings))
    broken, findings = _apply(DIAGRAM, [{"op": "set_field", "field": "node_styles", "field_content": {"C": "glowing"}}])
    harness.check("a value the spec refuses gives EDIT_INVALID and no edited spec",
                  broken is None and [f["code"] for f in findings] == ["EDIT_INVALID"], str(findings))


def test_a_set_field_with_no_content_is_refused_by_name_and_never_empties_the_field():
    # an enhancer wrote the content under `value`; the edit emptied `title_card`, and the refusal named only its effects
    answer = SpecEditRecord.model_validate({"edits": [{"op": "set_field", "field": "header", "value": "Where an order goes"}]})
    refused, findings = _apply(DIAGRAM, [edit.model_dump() for edit in answer.edits])
    harness.check("the edit is refused as EDIT_INVALID, naming `field_content`",
                  refused is None and [f["code"] for f in findings] == ["EDIT_INVALID"]
                  and "field_content" in findings[0]["detail"], str(findings))


def test_a_web_scene_s_data_can_be_set_again():
    web_spec = {"template": "venn", "header": "Pets",
                "web_data": {"sets": [{"id": "cats", "name": "Cats"}, {"id": "dogs", "name": "Dogs"}], "items": []},
                "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    new_data = {"sets": [{"id": "cats", "name": "Cats"}, {"id": "dogs", "name": "Dogs and puppies"}], "items": []}
    # the enhancer's answer is read first: before this, an answer setting web_data did not parse at all
    answer = SpecEditRecord.model_validate({"edits": [{"op": "set_field", "field": "web_data", "field_content": new_data}]})
    edited, findings = _apply(web_spec, [edit.model_dump() for edit in answer.edits])
    harness.check("a label inside a web scene's data can be repaired", findings == [] and edited["web_data"] == new_data,
                  str(findings))


def test_an_edit_naming_an_animation_or_line_that_does_not_exist_is_refused_by_name():
    edited, findings = _apply(DIAGRAM, [{"op": "replace_animation", "animation": 4, "events": []},
                                        {"op": "delete_source_line", "line": 8}])
    codes = [finding["code"] for finding in findings]
    harness.check("both edits are refused, and nothing is applied", edited is None and codes == ["EDIT_TARGET_UNKNOWN"] * 2,
                  str(findings))
    harness.check("the fix names the animations and lines there are",
                  "1 to 3" in findings[0]["fix"] and "1 to 7" in findings[1]["fix"], str(findings))


def test_a_source_line_edit_on_a_scene_with_no_source_is_refused():
    bullets = ANSWERS["visuals"]["s05-summary"]
    edited, findings = _apply(bullets, [{"op": "replace_source_line", "line": 1, "text": "x"}])
    harness.check("a bullets scene has no source to edit", edited is None and findings[0]["code"] == "EDIT_TARGET_UNKNOWN",
                  str(findings))


def test_a_repair_whose_edits_are_refused_is_not_drawn_again_defect():
    # Defect: a repair answered a web scene with source-line edits; they were refused, yet the unchanged scene was
    # drawn again for 113 s before the refusal reached the console. Fix: refused edits end the attempt with no render.
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    info_list: list[str] = []
    ctx = types.SimpleNamespace(paths=paths, log=types.SimpleNamespace(info=info_list.append))
    request = AttemptRequest(job_kind="enhance", attempt=2, repository=root, module="m", paths=paths,
                             ignore=IgnoreList(), inputs={"slug": "s08-hall"})
    edit_report_path = scene_build_service.build_scene_dir(ctx, "s08-hall") / spec_edit_service.EDIT_REPORT_FILE
    edit_report_path.parent.mkdir(parents=True)
    edit_report_path.write_text(json.dumps({"findings": [{"code": "EDIT_TARGET_UNKNOWN", "detail": "d", "fix": "f"}]}),
                                encoding="utf-8")
    render_call_list: list[str] = []
    original_render = scene_build_service.render_scene_from_record
    scene_build_service.render_scene_from_record = lambda ctx, request: render_call_list.append(request.job_kind)
    try:
        scene_build_service.build_scene(ctx, request)
    finally:
        scene_build_service.render_scene_from_record = original_render
    harness.check("the scene is not drawn", render_call_list == [], str(render_call_list))
    harness.check("the console says why", any("edits were refused" in line for line in info_list), str(info_list))


def test_an_answer_with_no_edit_is_refused():
    edited, findings = _apply(DIAGRAM, [])
    harness.check("no edits is EDIT_EMPTY", edited is None and [f["code"] for f in findings] == ["EDIT_EMPTY"],
                  str(findings))
