"""A mark of a `screen_recording` scene that names its place in words (`find`: "the Save button") is given its x, y, width
and height by Molmo 3 on the model server (`providers.pointing.url`, `POST /v1/images/points`) before the scene's contract
is checked. Every model here is a stand-in: the server is a stand-in HTTP server and FFmpeg's frame cut is a stand-in, so
no model runs and no video is read."""

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from support import harness
from support import model_server_fakes

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import media_probe_service
from services import timeline_compile_service
from services import web_template_contract_service

FRAME_SIZE = (960, 540)                                       # what the stand-in frame cut gives, as FFmpeg's scale to 960 wide would
SAVE_WORDS = "the Save button"
BOX_TOLERANCE = 0.001


class _FrameCut:
    """Stands for FFmpeg's `extract_frames`: it keeps the video and the seconds it was asked for, and writes one grey
    picture of `size`, or none (`is_written` False: a second past the end of the video), or fails as FFmpeg does."""

    def __init__(self,
                 size: tuple[int, int] = FRAME_SIZE,
                 is_written: bool = True,
                 error: Exception | None = None) -> None:
        self.size = size
        self.is_written = is_written
        self.error = error
        self.call_list: list[tuple[Path, list[float]]] = []

    def extract_frames(self,
                       video: Path,
                       seconds: list[float],
                       out_dir: Path,
                       width: int = 960) -> list[Path]:
        self.call_list.append((video, seconds))
        if self.error is not None:
            raise self.error
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / "t0000.00.png"
        if self.is_written:
            Image.new("RGB", self.size, (200, 200, 200)).save(target)

        return [target]


class _Seams:
    """FFmpeg's frame cut and the provider settings replaced by what a test names; `restore` puts both back."""

    def __init__(self,
                 provider_dict: dict,
                 frame_cut: _FrameCut) -> None:
        self.frame_cut = frame_cut
        self.saved_extract = media_probe_service.extract_frames
        self.saved_providers = config.settings.providers
        media_probe_service.extract_frames = frame_cut.extract_frames
        config.settings.providers = config.Settings(**{"providers": provider_dict}).providers

    def restore(self) -> None:
        media_probe_service.extract_frames = self.saved_extract
        config.settings.providers = self.saved_providers


class _NoServer:
    """Stands in for `serving` when nobody is to listen."""

    def __enter__(self) -> None:
        return None

    def __exit__(self,
                 error_type,
                 error,
                 trace) -> None:
        return None


def _build_points_answer(x: float,
                         y: float) -> dict:
    """What `POST /v1/images/points` answers for one point, in the picture's own pixels."""

    return {"created": 0, "model": "molmo3", "data": [{"label": SAVE_WORDS, "x": x, "y": y}]}


def _build_save_mark(**field_dict) -> dict:
    return {"id": "save", "find": SAVE_WORDS, "shape": "arrow", "kind": "strength", "label": "Save sits low", **field_dict}


def _compile(web_data: dict,
             plan: ScenePlanRequest | None = None) -> tuple[dict | None, ValidationReport]:
    spec = {"template": "screen_recording", "header": "A walk through the app", "web_data": web_data,
            "animations": [{"animation": 1, "events": [{"action": "play"}]}]}

    return timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-screen-recording", "animations": [{"index": 1, "start": 0, "end": 3}],
                                          "duration": 3.5}, (1920, 1080), 15, plan)


def _read_sent_picture(body: bytes) -> Image.Image:
    """The picture a multipart body carries as its PNG file."""

    return Image.open(io.BytesIO(body[body.index(b"\x89PNG"):]))


def _read_detail(report: ValidationReport) -> str:
    return " | ".join(f"{finding.code}: {finding.detail} -> {finding.fix}" for finding in report.findings)


def test_a_mark_with_find_gets_its_place_from_the_first_point_of_the_server():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "clip_start": 2.5,
                                                  "marks": [_build_save_mark()]})
        finally:
            seams.restore()
    mark = timeline["data"]["marks"][0] if timeline else {}
    harness.check("the scene compiles", timeline is not None and report.ok, _read_detail(report))
    harness.check("the box is a small one centred on the point (the middle of the picture), 12 % of the picture's short side",
                  abs(mark.get("x", 9) - 0.4663) <= BOX_TOLERANCE and abs(mark.get("y", 9) - 0.44) <= BOX_TOLERANCE
                  and abs(mark.get("width", 9) - 0.0675) <= BOX_TOLERANCE and abs(mark.get("height", 9) - 0.12) <= BOX_TOLERANCE,
                  str(mark))
    harness.check("the mark keeps its id, shape, kind and label", (mark.get("id"), mark.get("shape"), mark.get("kind"),
                                                                    mark.get("label")) == ("save", "arrow", "strength",
                                                                                           "Save sits low"), str(mark))
    video, second_list = seams.frame_cut.call_list[0]
    harness.check("one frame was cut, from the sample recording, at the recording's `clip_start` second",
                  len(seams.frame_cut.call_list) == 1 and video.name == "screen-recording.mp4" and second_list == [2.5],
                  str(seams.frame_cut.call_list))
    request = server.request_list[0]
    harness.check("the frame went to POST /v1/images/points as the form's `image` file, with the sentence as `prompt`",
                  request.method == "POST" and request.path == "/v1/images/points"
                  and b'name="image"; filename="' in request.body
                  and b'name="prompt"\r\n\r\nPoint to the Save button.\r\n' in request.body,
                  f"{request.method} {request.path} {request.body[:200]!r}")
    harness.check("the form has no `model` field when the provider names none, and the picture is the whole frame",
                  b'name="model"' not in request.body and _read_sent_picture(request.body).size == FRAME_SIZE,
                  str(_read_sent_picture(request.body).size))


def test_the_model_a_provider_names_is_sent_in_the_form():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url(), "model": "molmo3"}}, frame_cut=_FrameCut())
        try:
            _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()]})
        finally:
            seams.restore()
    harness.check("the form carries `model` molmo3", b'name="model"\r\n\r\nmolmo3\r\n' in server.request_list[0].body,
                  str(server.request_list[0].body[:80]))


def test_a_recording_with_no_clip_start_is_cut_at_second_zero():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()]})
        finally:
            seams.restore()
    harness.check("the frame is the recording's first picture", [second_list for _, second_list in seams.frame_cut.call_list]
                  == [[0.0]], str(seams.frame_cut.call_list))


def test_a_mark_that_has_its_place_or_no_words_is_left_alone_and_the_server_is_not_asked():
    given_mark = _build_save_mark(x=0.1, y=0.2, width=0.3, height=0.4)
    plain_mark = {"id": "plain", "x": 0.5, "y": 0.5, "width": 0.1, "height": 0.1}
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [given_mark, plain_mark]})
        finally:
            seams.restore()
    harness.check("the scene compiles with both marks as written", timeline is not None
                  and timeline["data"]["marks"] == [given_mark, plain_mark], _read_detail(report))
    harness.check("no frame was cut and the server was not asked",
                  seams.frame_cut.call_list == [] and server.request_list == [],
                  str((seams.frame_cut.call_list, len(server.request_list))))


def test_a_point_at_the_edge_of_the_picture_gives_a_box_that_stays_inside_the_recording():
    for name, x, y in (("the top left corner", 0.0, 0.0), ("the bottom right corner", 960.0, 540.0),
                       ("past the picture's edge", 990.0, -12.0)):
        server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=x, y=y))
        with model_server_fakes.serving(server):
            seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
            try:
                timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()]})
            finally:
                seams.restore()
        mark = timeline["data"]["marks"][0] if timeline else {"x": 9, "y": 9, "width": 9, "height": 9}
        harness.check(f"{name}: the scene compiles and the whole box lies in 0 to 1",
                      timeline is not None and mark["x"] >= 0 and mark["y"] >= 0
                      and mark["x"] + mark["width"] <= 1 + 1e-9 and mark["y"] + mark["height"] <= 1 + 1e-9,
                      f"{mark} {_read_detail(report)}")


def test_the_place_is_a_share_of_the_cropped_part_when_the_scene_crops_the_recording():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=120.0, y=135.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()],
                                                  "crop": {"x": 0.25, "y": 0.5, "width": 0.5, "height": 0.5}})
        finally:
            seams.restore()
    mark = timeline["data"]["marks"][0] if timeline else {}
    harness.check("the server was sent only the cropped part: half the frame's width and height",
                  _read_sent_picture(server.request_list[0].body).size == (480, 270),
                  str(_read_sent_picture(server.request_list[0].body).size))
    harness.check("the point at a quarter of the cropped part gives a box centred a quarter across it, not across the frame",
                  abs(mark.get("x", 9) - 0.2163) <= BOX_TOLERANCE and abs(mark.get("y", 9) - 0.44) <= BOX_TOLERANCE,
                  f"{mark} {_read_detail(report)}")


def test_every_mark_with_find_is_asked_in_its_own_words_from_one_frame():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4",
                                                  "marks": [_build_save_mark(), _build_save_mark(id="exit", find="the Exit link.")]})
        finally:
            seams.restore()
    harness.check("both marks have a place", timeline is not None and all("x" in mark for mark in timeline["data"]["marks"]),
                  _read_detail(report))
    harness.check("one frame was cut for the two questions", len(seams.frame_cut.call_list) == 1, str(seams.frame_cut.call_list))
    harness.check("each question holds its own words, and a full stop that ends the words is not doubled",
                  [b"Point to the Save button.\r\n" in request.body for request in server.request_list] == [True, False]
                  and b"Point to the Exit link.\r\n" in server.request_list[1].body
                  and b"link..\r\n" not in server.request_list[1].body, str([r.body[-80:] for r in server.request_list]))


def test_with_no_pointing_url_the_scene_is_refused_naming_the_mark_the_words_and_the_two_ways_out():
    seams = _Seams(provider_dict={}, frame_cut=_FrameCut())
    try:
        timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()]})
    finally:
        seams.restore()
    finding = report.findings[0] if report.findings else None
    harness.check("the scene is refused, with one finding", timeline is None and len(report.findings) == 1, _read_detail(report))
    harness.check("the finding names the mark, the words and that no server is named for pointing",
                  finding is not None and "save" in finding.detail and SAVE_WORDS in finding.detail
                  and "providers.pointing.url" in finding.detail, str(finding))
    harness.check("its fix says to give x, y, width and height, or to set `providers.pointing.url` to a server with molmo3",
                  finding is not None and "x, y, width and height" in finding.fix and "providers.pointing.url" in finding.fix
                  and "molmo3" in finding.fix, str(finding))
    harness.check("no frame was cut", seams.frame_cut.call_list == [], str(seams.frame_cut.call_list))


def test_a_server_that_refuses_does_not_answer_finds_nothing_or_gives_no_point_refuses_the_scene_with_its_cause():
    refusing = model_server_fakes.build_json_server(
        status=503, answer={"error": {"message": "model molmo3 is not installed", "type": "model_not_installed"}})
    nothing = model_server_fakes.build_json_server(status=200, answer={"created": 0, "model": "molmo3", "data": []})
    no_number = model_server_fakes.build_json_server(status=200, answer={"created": 0, "data": [{"label": "x"}]})
    nobody = model_server_fakes.build_json_server(status=200, answer={})
    nobody_url = nobody.build_url()
    nobody.server_close()                                      # its port is free again: a connection there is refused
    case_list = [("a server that answers HTTP 503", refusing, refusing.build_url(), "503"),
                 ("a server that finds nothing", nothing, nothing.build_url(), "found nothing"),
                 ("a server whose first point has no x and y", no_number, no_number.build_url(), "x and y"),
                 ("nobody listening", None, nobody_url, nobody_url)]
    for name, server, url, expected_words in case_list:
        seams = _Seams(provider_dict={"pointing": {"url": url}}, frame_cut=_FrameCut())
        try:
            with model_server_fakes.serving(server) if server is not None else _NoServer():
                timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "marks": [_build_save_mark()]})
        finally:
            seams.restore()
        finding = report.findings[0] if report.findings else None
        harness.check(f"{name}: the scene is refused, naming the mark, the words and the cause",
                      timeline is None and finding is not None and "save" in finding.detail and SAVE_WORDS in finding.detail
                      and expected_words in finding.detail, str(finding))
        harness.check(f"{name}: the fix offers the two ways out",
                      finding is not None and "x, y, width and height" in finding.fix and "providers.pointing.url" in finding.fix,
                      str(finding))


def test_a_frame_that_cannot_be_cut_refuses_the_scene_and_the_server_is_not_asked():
    cut_error = subprocess.CalledProcessError(returncode=1, cmd=["ffmpeg"])
    for name, frame_cut in (("FFmpeg fails", _FrameCut(error=cut_error)),
                            ("a second past the recording's end writes no picture", _FrameCut(is_written=False))):
        server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
        with model_server_fakes.serving(server):
            seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=frame_cut)
            try:
                timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4", "clip_start": 99,
                                                      "marks": [_build_save_mark()]})
            finally:
                seams.restore()
        finding = report.findings[0] if report.findings else None
        harness.check(f"{name}: the scene is refused, and the finding names the mark, the words and the second",
                      timeline is None and finding is not None and "save" in finding.detail and SAVE_WORDS in finding.detail
                      and "second 99" in finding.detail, str(finding))
        harness.check(f"{name}: the server was not asked", server.request_list == [], str(len(server.request_list)))


def test_a_recording_the_owner_gave_is_found_in_the_runs_pictures_and_an_unknown_one_is_refused_by_name():
    folder = Path(tempfile.mkdtemp())
    (folder / "walk.mp4").write_bytes(b"")                     # never read: FFmpeg's frame cut is a stand-in
    plan = ScenePlanRequest(template="screen_recording", cast_dict={}, on_screen_dict={}, resource_dir=folder)
    cut_error = subprocess.CalledProcessError(returncode=1, cmd=["ffmpeg"])    # ends the case before the recording is probed
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut(error=cut_error))
        try:
            _compile(web_data={"src": "resource:walk.mp4", "marks": [_build_save_mark()]}, plan=plan)
            _, unknown_report = _compile(web_data={"src": "resource:missing.mp4", "marks": [_build_save_mark()]}, plan=plan)
        finally:
            seams.restore()
    harness.check("`resource:walk.mp4` is the file in the run's pictures",
                  [video for video, _ in seams.frame_cut.call_list] == [folder / "walk.mp4"], str(seams.frame_cut.call_list))
    harness.check("`resource:missing.mp4` is refused by name, and the server was not asked",
                  "RESOURCE_UNKNOWN" in harness.codes(unknown_report) and server.request_list == [], _read_detail(unknown_report))


def test_the_contract_lets_a_mark_give_its_place_or_name_it_in_words_and_asks_for_one_of_them():
    contract = web_template_contract_service.load_web_template_contracts()["screen_recording"]
    find_field = contract.data_schema["properties"]["marks"]["items"]["properties"]["find"]
    harness.check("`find` is a text of at most 80 characters with a title and a hint",
                  find_field.get("type") == "string" and find_field.get("maxLength") == 80 and find_field.get("title")
                  and find_field.get("hint"), str(find_field))
    case_list = [("find alone", {"id": "save", "find": SAVE_WORDS}, True),
                 ("the four numbers alone", {"id": "save", "x": 0.1, "y": 0.1, "width": 0.2, "height": 0.2}, True),
                 ("find with the four numbers", {"id": "save", "find": SAVE_WORDS, "x": 0.1, "y": 0.1, "width": 0.2,
                                                 "height": 0.2}, True),
                 ("neither", {"id": "save", "label": "Save"}, False),
                 ("three of the numbers and no find", {"id": "save", "x": 0.1, "y": 0.1, "width": 0.2}, False),
                 ("find longer than 80 characters", {"id": "save", "find": "the Save button " * 6}, False),
                 ("an empty find", {"id": "save", "find": ""}, False),
                 ("a find of spaces only", {"id": "save", "find": "   "}, False)]
    for name, mark, is_accepted in case_list:
        report = ValidationReport(subject="s01")
        web_template_contract_service.check_scene(template="screen_recording",
                                                  scene_data={"src": "sample:screen-recording.mp4", "marks": [mark]},
                                                  events=[], report=report)
        harness.check(f"{name}: {'accepted' if is_accepted else 'refused'}", report.ok == is_accepted, _read_detail(report))


def test_a_find_the_contract_refuses_is_refused_before_the_server_is_asked():
    server = model_server_fakes.build_json_server(status=200, answer=_build_points_answer(x=480.0, y=270.0))
    with model_server_fakes.serving(server):
        seams = _Seams(provider_dict={"pointing": {"url": server.build_url()}}, frame_cut=_FrameCut())
        try:
            timeline, report = _compile(web_data={"src": "sample:screen-recording.mp4",
                                                  "marks": [_build_save_mark(find="the Save button " * 6)]})
        finally:
            seams.restore()
    harness.check("the scene is refused by its schema", timeline is None and "SPEC_SCHEMA" in harness.codes(report),
                  _read_detail(report))
    harness.check("neither a frame was cut nor a question sent", seams.frame_cut.call_list == [] and server.request_list == [],
                  str((seams.frame_cut.call_list, len(server.request_list))))


if __name__ == "__main__":
    harness.run_module(sys.modules[__name__])
