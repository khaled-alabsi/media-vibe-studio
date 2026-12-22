"""A scene's picture redrawn as a drawing in named parts by the model server: the parts the drawing has, the part a
scene's word names, and the drawing made once and kept. The server is a stand-in at the endpoint client: no test reaches
a model."""

from __future__ import annotations

import tempfile
from pathlib import Path

from support import harness

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import model_endpoint_client
from services import svg_drawing_client_service
from services import timeline_compile_service

DRAWING_TEXT = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
                '<g id="background"><path d="M0 0H1024V1024H0Z"/></g>'
                '<g id="far-arm"><path d="M1 1L2 2Z"/></g>'
                '<g id="body-and-tail"><path d="M1 1L2 2Z"/></g>'
                '<g id="mouth"><path d="M1 1L2 2Z"/></g>'
                '<g id="teeth"><path d="M1 1L2 2Z"/></g>'
                '<path d="M3 3L4 4Z"/></svg>')
ENDPOINT = ModelEndpointSpec(base_url="http://drawing-server/v1", api_key_env="", timeout_s=600)


def _draw_with_stand_in(template_data: dict,
                        answer: dict | Exception,
                        call_list: list,
                        used_id_set: set[str] | None = None) -> tuple[dict | None, ValidationReport]:
    """Run `build_drawing_data` with a server that answers `answer` and a fresh drawings folder."""

    def send_stand_in(endpoint, path, field_dict, file_dict):
        call_list.append(path)
        if isinstance(answer, Exception):
            raise answer
        return answer

    real_find, real_send = model_endpoint_client.find_endpoints, model_endpoint_client.send_multipart
    real_dir = svg_drawing_client_service.DRAWINGS_DIR
    model_endpoint_client.find_endpoints = lambda kind: [ENDPOINT] if kind == "svg_drawing" else []
    model_endpoint_client.send_multipart = send_stand_in
    report = ValidationReport(subject="scene")
    try:
        with tempfile.TemporaryDirectory() as folder:
            svg_drawing_client_service.DRAWINGS_DIR = Path(folder) / "drawings"
            picture_path = Path(folder) / "trex.png"
            picture_path.write_bytes(b"a picture")
            data = svg_drawing_client_service.build_drawing_data(template_data={**template_data, "src": str(picture_path)},
                                                                 report=report, used_id_set=used_id_set)
            # the same picture again: the kept drawing, no second request
            if data is not None:
                svg_drawing_client_service.build_drawing_data(template_data={**template_data, "src": str(picture_path)},
                                                              report=ValidationReport(subject="scene"))
    finally:
        model_endpoint_client.find_endpoints, model_endpoint_client.send_multipart = real_find, real_send
        svg_drawing_client_service.DRAWINGS_DIR = real_dir

    return data, report


def test_the_parts_are_the_named_groups_in_painting_order_without_the_background():
    part_id_list = svg_drawing_client_service.list_part_ids(svg_text=DRAWING_TEXT)
    harness.check("the parts are the drawing's named groups, painted first first, the white sheet left out",
                  part_id_list == ["far-arm", "body-and-tail", "mouth", "teeth"], str(part_id_list))


def test_a_scene_word_names_the_part_of_that_name_or_the_one_part_holding_its_words():
    part_id_list = ["far-arm", "near-arm", "body-and-tail", "mouth", "teeth"]
    found_dict = {words: svg_drawing_client_service.find_part_id(words=words, part_id_list=part_id_list)
                  for words in ["mouth", "Teeth", "tail", "body", "arm", "jaw", "near arm", "far-arm"]}
    harness.check("an exact name, in any capitals, is its part", found_dict["mouth"] == "mouth" and
                  found_dict["Teeth"] == "teeth" and found_dict["far-arm"] == "far-arm", str(found_dict))
    harness.check("a word one part's name holds is that part", found_dict["tail"] == "body-and-tail" and
                  found_dict["body"] == "body-and-tail" and found_dict["near arm"] == "near-arm", str(found_dict))
    harness.check("a word two parts hold, or none, names no part", found_dict["arm"] is None and found_dict["jaw"] is None,
                  str(found_dict))


def test_the_drawing_is_asked_once_and_its_named_parts_get_their_group():
    call_list = []
    data, report = _draw_with_stand_in(template_data={"parts": [{"id": "bite", "name": "mouth"},
                                                                {"id": "tail", "name": "tail"}]},
                                       answer={"data": [{"svg": DRAWING_TEXT}]}, call_list=call_list)
    harness.check("the scene is accepted", report.ok, str(report.findings))
    harness.check("the server is asked once: the second scene with the same picture reads the kept drawing",
                  call_list == ["images/svg"], str(call_list))
    harness.check("the page gets the drawing", data is not None and data["svg"] == DRAWING_TEXT, str(data)[:200])
    harness.check("each named part gets its group in the drawing",
                  data is not None and data["parts"] == [{"id": "bite", "name": "mouth", "group": "mouth"},
                                                         {"id": "tail", "name": "tail", "group": "body-and-tail"}],
                  str(data and data["parts"]))
    harness.check("the page gets the order the parts are painted in",
                  data is not None and data["part_order"] == ["far-arm", "body-and-tail", "mouth", "teeth"],
                  str(data and data["part_order"]))


def test_a_part_the_drawing_lacks_is_refused_with_the_drawing_s_parts():
    data, report = _draw_with_stand_in(template_data={"parts": [{"id": "bite", "name": "jaw"}]},
                                       answer={"data": [{"svg": DRAWING_TEXT}]}, call_list=[])
    finding_list = [(finding.code, finding.fix) for finding in report.findings]
    harness.check("the scene is refused", data is None, str(data))
    harness.check("the finding lists the parts the drawing has, so the scene can name one",
                  finding_list == [("DRAWING_PART_UNKNOWN", "name one of the drawing's parts: far-arm, body-and-tail, "
                                                            "mouth, teeth")], str(finding_list))


def test_a_part_just_added_that_no_action_names_leaves_the_drawing_standing_defect():
    # Defect: "Add" under the parts of a drawing made the whole picture go, since the new part's word named nothing in the drawing yet.
    # Fix: a part no action names is left out when the drawing lacks it; one an action moves is still refused.
    template_data = {"parts": [{"id": "bite", "name": "mouth"}, {"id": "new", "name": "New"}]}
    answer = {"data": [{"svg": DRAWING_TEXT}]}
    data, report = _draw_with_stand_in(template_data=template_data, answer=answer, call_list=[], used_id_set={"bite"})
    harness.check("the drawing stands with the part it has",
                  report.ok and data is not None and [part["id"] for part in data["parts"]] == ["bite"], str(report.findings))
    data, report = _draw_with_stand_in(template_data=template_data, answer=answer, call_list=[], used_id_set={"bite", "new"})
    finding_list = [finding.code for finding in report.findings]
    harness.check("a part an action moves is still refused", data is None and finding_list == ["DRAWING_PART_UNKNOWN"], str(finding_list))


def test_a_server_that_gives_no_drawing_refuses_the_scene_naming_the_setting():
    data, report = _draw_with_stand_in(template_data={"parts": []},
                                       answer=ModelEndpointError(url="http://drawing-server/v1", status=503,
                                                                 detail="model_not_installed"),
                                       call_list=[])
    finding_list = [finding.code for finding in report.findings]
    harness.check("the scene is refused as a drawing not made", data is None and finding_list == ["DRAWING_NOT_MADE"],
                  str(finding_list))
    harness.check("the finding names the setting", "providers.svg_drawing.url" in report.findings[0].fix,
                  report.findings[0].fix)


def test_no_server_set_refuses_a_picture_not_drawn_yet_without_asking_anyone():
    real_find = model_endpoint_client.find_endpoints
    real_dir = svg_drawing_client_service.DRAWINGS_DIR
    model_endpoint_client.find_endpoints = lambda kind: []
    report = ValidationReport(subject="scene")
    try:
        with tempfile.TemporaryDirectory() as folder:
            svg_drawing_client_service.DRAWINGS_DIR = Path(folder) / "drawings"
            picture_path = Path(folder) / "trex.png"
            picture_path.write_bytes(b"a picture")
            data = svg_drawing_client_service.build_drawing_data(template_data={"src": str(picture_path), "parts": []},
                                                                 report=report)
    finally:
        model_endpoint_client.find_endpoints, svg_drawing_client_service.DRAWINGS_DIR = real_find, real_dir
    detail_list = [finding.detail for finding in report.findings]
    harness.check("the scene is refused, saying no server is set", data is None and len(detail_list) == 1 and
                  "`providers.svg_drawing.url` is empty" in detail_list[0], str(detail_list))


def test_a_drawing_scene_of_the_library_t_rex_compiles_with_its_kept_drawing_and_the_named_part():
    # the library's T-rex was drawn once by the model server and kept in the program's drawings folder, so the scene
    # compiles with no server set
    spec = {"template": "svg_drawing", "header": "Meet the T-rex",
            "web_data": {"src": "object:t-rex", "parts": [{"id": "tail", "name": "tail"}]},
            "animations": [{"animation": 1, "events": [{"action": "build"}]},
                           {"animation": 2, "events": [{"action": "move", "targets": ["tail"], "motion": "wiggle"}]}]}
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-t-rex", "animations": [{"index": 1, "start": 0, "end": 3},
                                                                               {"index": 2, "start": 3, "end": 5}],
                                          "duration": 5.5}, (1920, 1080), 15, None)
    data = timeline["data"] if timeline else {}
    detail = " | ".join(f"{finding.code}: {finding.detail}" for finding in report.findings)
    harness.check("the scene compiles", timeline is not None and report.ok, detail)
    harness.check("the scene's data carries the drawing and its parts in painting order",
                  data.get("svg", "").startswith("<svg") and "curled-tail" in data.get("part_order", []),
                  str(data.get("part_order")))
    harness.check("the part named `tail` is the drawing's `curled-tail` group",
                  data.get("parts") == [{"id": "tail", "name": "tail", "group": "curled-tail"}], str(data.get("parts")))
