"""The `stage_bar` web template, a singer's opening: its contract and example hold together, every tool list knows it, and on the page
the portrait fills the frame, the bar stands under the chin and above the safe bottom, comes in only at `bar`, and the song and the name
show only from their own `print`."""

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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "stage_bar.html"
SAFE_BOTTOM_PX = 420                                          # a Short's safe frame ends this far above the tall frame's bottom
DATA = {"src": "resource:portrait.png", "face": {"x": 0.35, "y": 0.12, "w": 0.3, "h": 0.25}, "genre": "metal", "kicker": "Known for",
        "song": "The Long Road Home", "name": "Ada Example",
        "shots": [{"src": "resource:stage.png", "from": {"x": 0.4, "y": 0.3}, "to": {"x": 0.5, "y": 0.25}}]}
READ_SCRIPT = ("const state = window.stageBarState; return {...state, songShown: Number(document.getElementById('song').style.opacity), "
               "nameShown: Number(document.getElementById('name').style.opacity)};")


@lru_cache(maxsize=None)
def _write_photos() -> Path:
    """Give me a folder that holds a tall `portrait.png` and a wide `stage.png`."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 1800), color=(120, 90, 160)).save(folder / "portrait.png")
    Image.new(mode="RGB", size=(1600, 1000), color=(40, 60, 90)).save(folder / "stage.png")

    return folder


def _read_pages(time_list: list[float]) -> list[dict | None]:
    """Open the page on a two-sentence opening (bar and song in the first, name in the second), seek to each of `time_list` and give
    me the page's state at each."""

    animation_list = [{"index": 1, "start": 0.0, "end": 4.0}, {"index": 2, "start": 4.0, "end": 8.0}]
    spec = {"template": "stage_bar", "header": "Opening", "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "bar", "targets": [], "at": 0.25},
                                                         {"action": "print", "targets": ["song"], "at": 0.3}]},
                           {"animation": 2, "events": [{"action": "print", "targets": ["name"], "at": 0.5}]}]}
    plan = ScenePlanRequest(template="stage_bar", cast_dict={}, on_screen_dict={}, resource_dir=_write_photos())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-opening", "duration": 8.4, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the opening scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])


def test_the_stage_bar_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["stage_bar"]
    report = ValidationReport(subject="stage_bar")
    web_template_contract_service.check_scene(template="stage_bar", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's actions are bar and print", sorted(contract.actions) == ["bar", "print"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action", '"bar"' in page_text and '"print"' in page_text)
    use_case_list = tool_index_service.load_use_cases()
    harness.check("stage_bar is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "stage_bar" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("stage_bar is offered in a tall video", "stage_bar" in config.settings.render.tall_templates)
    harness.check("the tool index names stage_bar", "- `stage_bar`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_bar_comes_in_under_the_chin_and_the_words_show_only_from_their_own_print():
    before_bar, after_song, after_name = _read_pages(time_list=[0.5, 3.5, 7.5])
    frame_height = after_name["frame"]["height"]
    bar = after_name["bar"]
    harness.check("the bar ends where the safe frame ends", bar["top"] + bar["height"] == frame_height - SAFE_BOTTOM_PX, str(bar))
    harness.check("the bar stands under the chin", after_name["chinY"] < bar["top"], f"chin {after_name['chinY']}, bar {bar}")
    harness.check("before its event the bar is out of the frame", before_bar["barShare"] == 0, str(before_bar["barShare"]))
    harness.check("after its event the bar is in", after_song["barShare"] == 1, str(after_song["barShare"]))
    harness.check("the song shows after its print, the name not yet", after_song["songShown"] == 1 and after_song["nameShown"] == 0,
                  f"song {after_song['songShown']}, name {after_song['nameShown']}")
    harness.check("the name shows after its own print", after_name["nameShown"] == 1, str(after_name["nameShown"]))
