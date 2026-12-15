"""The `tour_photos` web template, a singer's life photo after photo with a backstage pass for the year and the place: its contract and
example hold together, and every tool list knows it."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "tour_photos.html"
DATA = {"genre": "rock", "stops": [
    {"id": "born", "src": "resource:one.png", "year": 1946, "place": "Lisbon", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}},
    {"id": "band", "src": "resource:two.png", "year": 1970, "place": "London", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
READ_SCRIPT = ("return {...window.tourPhotosState, passVisibility: document.getElementById('pass').style.visibility};")


@lru_cache(maxsize=None)
def _write_photos() -> Path:
    """Give me a folder that holds two tall photos, `one.png` and `two.png`."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 1800), color=(120, 90, 160)).save(folder / "one.png")
    Image.new(mode="RGB", size=(1200, 1800), color=(40, 60, 90)).save(folder / "two.png")

    return folder


def _read_pages(time_list: list[float]) -> list[dict | None]:
    """Open the page on two stops of 8 seconds each, seek to each of `time_list` and give me the page's state at each."""

    animation_list = [{"index": 1, "start": 0.0, "end": 8.0}, {"index": 2, "start": 8.0, "end": 16.0}]
    spec = {"template": "tour_photos", "header": "Life", "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "stop", "targets": ["born"], "at": 0.0}]},
                           {"animation": 2, "events": [{"action": "stop", "targets": ["band"], "at": 0.0}]}]}
    plan = ScenePlanRequest(template="tour_photos", cast_dict={}, on_screen_dict={}, resource_dir=_write_photos())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s02-life", "duration": 16.4, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the life scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])


def test_the_tour_photos_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["tour_photos"]
    report = ValidationReport(subject="tour_photos")
    web_template_contract_service.check_scene(template="tour_photos", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is stop", sorted(contract.actions) == ["stop"], str(sorted(contract.actions)))
    harness.check("the page has a branch for stop", '"stop"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("tour_photos is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "tour_photos" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("tour_photos is offered in a tall video", "tour_photos" in config.settings.render.tall_templates)
    harness.check("the tool index names tour_photos", "- `tour_photos`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_pass_pulled_up_out_of_the_frame_is_hidden_so_its_words_never_count_outside_the_picture_defect():
    # Defect: the pass's year and place stayed visible above the frame once pulled up, and the scene check refused the
    # scene for words shown outside the picture. Fix: the page hides the pass whenever it is wholly out of the frame.
    hanging, pulled_up = _read_pages(time_list=[2.0, 7.0])
    harness.check("while it hangs in the frame the pass is visible", hanging["pass"]["inShare"] > 0 and hanging["passVisibility"] == "visible",
                  f"{hanging['pass']}, {hanging['passVisibility']}")
    harness.check("once pulled up out of the frame the pass is hidden", pulled_up["pass"]["inShare"] == 0 and pulled_up["passVisibility"] == "hidden",
                  f"{pulled_up['pass']}, {pulled_up['passVisibility']}")
