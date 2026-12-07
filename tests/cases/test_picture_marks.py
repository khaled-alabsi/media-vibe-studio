"""A `picture` scene's marks name a thing in the photo in words ("the left engine"); Molmo 3 on the model server
(`providers.pointing.url`, `POST /v1/images/points`) gives the point when the scene is built, and `show` draws the ring or
arrow there while `focus` zooms to it. The photo search and the server are stand-ins: no model runs and nothing is fetched."""

from __future__ import annotations

import tempfile
from pathlib import Path

from PIL import Image

from support import harness
from support import model_server_fakes

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import image_search_service
from services import timeline_compile_service

PHOTO_SIZE = (960, 540)
ENGINE_WORDS = "the left engine"
SHARE_TOLERANCE = 0.001


class _Seams:
    """The photo search gives a grey photo of `PHOTO_SIZE` and the providers are what a test names; `restore` puts both
    back."""

    def __init__(self,
                 provider_dict: dict,
                 folder: Path) -> None:
        photo_path = folder / "plane.png"
        Image.new("RGB", PHOTO_SIZE, (200, 200, 200)).save(photo_path)
        self.saved_find = image_search_service.find_picture
        self.saved_providers = config.settings.providers
        image_search_service.find_picture = lambda query, is_place=False: image_search_service.PictureResult(
            path=str(photo_path), title="plane", creator="A. Person", license="CC BY 4.0", license_url="", landing_url="")
        config.settings.providers = config.Settings(**{"providers": provider_dict}).providers

    def restore(self) -> None:
        image_search_service.find_picture = self.saved_find
        config.settings.providers = self.saved_providers


def _compile(provider_dict: dict,
             mark_list: list[dict],
             event_list: list[dict]) -> tuple[dict | None, ValidationReport]:
    spec = {"template": "picture", "header": "The cargo plane",
            "picture": {"query": "cargo plane", "marks": mark_list},
            "animations": [{"animation": 1, "events": event_list}]}
    with tempfile.TemporaryDirectory() as folder:
        seams = _Seams(provider_dict=provider_dict, folder=Path(folder))
        try:
            return timeline_compile_service.compile_timeline(
                VisualSpec.model_validate(spec), {"slug": "s01-plane", "animations": [{"index": 1, "start": 0, "end": 3}],
                                                  "duration": 3.5}, (1920, 1080), 15, None)
        finally:
            seams.restore()


def _read_detail(report: ValidationReport) -> str:
    return " | ".join(f"{finding.code}: {finding.detail} -> {finding.fix}" for finding in report.findings)


def test_a_mark_named_in_words_gets_the_point_the_server_finds_as_shares_of_the_photo():
    answer = {"created": 0, "model": "molmo3", "data": [{"label": ENGINE_WORDS, "x": 240.0, "y": 405.0}]}
    server = model_server_fakes.build_json_server(status=200, answer=answer)
    with model_server_fakes.serving(server):
        timeline, report = _compile(provider_dict={"pointing": {"url": server.build_url()}},
                                    mark_list=[{"id": "engine", "find": ENGINE_WORDS, "shape": "arrow", "label": "Engine"}],
                                    event_list=[{"action": "show", "targets": ["photo"]},
                                                {"action": "show", "targets": ["engine"]},
                                                {"action": "focus", "targets": ["engine"]}])
    mark_list = timeline["data"]["marks"] if timeline else []
    harness.check("the scene compiles, its events showing and zooming to the mark", timeline is not None and report.ok,
                  _read_detail(report))
    harness.check("the mark carries its point as shares of the photo, with its shape and label",
                  len(mark_list) == 1 and abs(mark_list[0]["x"] - 0.25) <= SHARE_TOLERANCE
                  and abs(mark_list[0]["y"] - 0.75) <= SHARE_TOLERANCE
                  and (mark_list[0]["shape"], mark_list[0]["label"]) == ("arrow", "Engine"), str(mark_list))
    request = server.request_list[0] if server.request_list else None
    harness.check("the photo went to POST /v1/images/points with \"Point to the left engine.\"",
                  request is not None and request.path == "/v1/images/points"
                  and b'name="prompt"\r\n\r\nPoint to the left engine.\r\n' in request.body,
                  "" if request is None else f"{request.path} {request.body[:200]!r}")


def test_with_no_pointing_url_a_mark_is_refused_by_its_name_and_the_setting():
    timeline, report = _compile(provider_dict={},
                                mark_list=[{"id": "engine", "find": ENGINE_WORDS}],
                                event_list=[{"action": "show", "targets": ["photo"]}])
    harness.check("the scene is refused", timeline is None, str(timeline))
    harness.check("the finding names the mark, its words and the setting",
                  any(finding.code == "MARK_PLACE_NOT_FOUND" and "`engine`" in finding.detail
                      and ENGINE_WORDS in finding.detail and "providers.pointing.url" in finding.fix
                      for finding in report.findings), _read_detail(report))


def test_a_server_that_finds_nothing_refuses_the_scene_and_never_guesses():
    server = model_server_fakes.build_json_server(status=200, answer={"created": 0, "model": "molmo3", "data": []})
    with model_server_fakes.serving(server):
        timeline, report = _compile(provider_dict={"pointing": {"url": server.build_url()}},
                                    mark_list=[{"id": "engine", "find": ENGINE_WORDS}],
                                    event_list=[{"action": "show", "targets": ["photo"]}])
    harness.check("the scene is refused with the mark's finding", timeline is None and any(
        finding.code == "MARK_PLACE_NOT_FOUND" and "found nothing" in finding.detail for finding in report.findings),
                  _read_detail(report))


def test_a_picture_takes_at_most_four_marks_and_short_labels():
    mark_list = [{"id": f"m{number}", "find": ENGINE_WORDS, "label": "x" * 40} for number in range(5)]
    timeline, report = _compile(provider_dict={}, mark_list=mark_list,
                                event_list=[{"action": "show", "targets": ["photo"]}])
    code_list = [finding.code for finding in report.findings]
    harness.check("five marks and a 40-character label are refused before any server is asked",
                  timeline is None and "TOO_MANY_ITEMS" in code_list and "LABEL_TOO_LONG" in code_list
                  and "MARK_PLACE_NOT_FOUND" not in code_list, str(code_list))
