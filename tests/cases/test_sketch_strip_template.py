"""The `sketch_strip` web template: its contract and example hold together, every tool list knows it, and a scene compiles with its
sketches as files. On the page the strip runs at a pace the eye can follow and then stands still on its named sketch."""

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

SKETCH_ID_LIST = ["one", "two", "three", "four", "five", "six"]
READ_SCRIPT = "return window.stripState;"
READ_FILTERS = "return [...document.querySelectorAll('#room img')].map((image) => getComputedStyle(image).filter);"


@lru_cache(maxsize=None)
def _write_sketches() -> Path:
    """Give me a folder that holds one square picture per sketch id, each its own colour."""

    folder = Path(tempfile.mkdtemp())
    for number, sketch_id in enumerate(SKETCH_ID_LIST):
        Image.new(mode="RGB", size=(512, 512), color=(40 * number, 120, 200 - 30 * number)).save(folder / f"{sketch_id}.png")

    return folder


def _read_pages(time_list: list[float],
                look: str | None = None,
                script: str = READ_SCRIPT) -> list:
    """Compile a scene of two 4 second animations, the strip running to "four" in the first, open the page, seek to each of
    `time_list` and give me what `script` reads there, the page's state by default; `look` is the data's look when given."""

    animation_list = [{"index": 1, "start": 0.0, "end": 4.0}, {"index": 2, "start": 4.0, "end": 8.0}]
    web_data = {"sketches": [{"id": sketch_id, "src": f"resource:{sketch_id}.png"} for sketch_id in SKETCH_ID_LIST]}
    if look:
        web_data["look"] = look
    spec = {"template": "sketch_strip", "header": "Roles",
            "web_data": web_data,
            "animations": [{"animation": 1, "events": [{"action": "run", "targets": ["four"], "seconds": 3.5}]},
                           {"animation": 2, "events": []}]}
    plan = ScenePlanRequest(template="sketch_strip", cast_dict={}, on_screen_dict={}, resource_dir=_write_sketches())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-roles", "duration": 8.6, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the strip scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    page_look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    page_look["NAME"] = page_probe.STYLE_NAME
    page_look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": page_look, "seek": time,
                              "expression": f"async () => {{{script}}}"} for time in time_list])


def test_the_negative_look_shows_every_picture_as_film_held_to_the_light_and_paper_shows_it_as_it_is():
    # The owner asked for the opening strip's pictures "how they will look like if you put them to the light ... not too
    # much detail, but they have specific colours": the `negative` look turns light and dark around, tints with the film's
    # amber and softens each picture; `paper`, the default, leaves the picture as it is.
    negative_list, plain_list = _read_pages(time_list=[5.0], look="negative", script=READ_FILTERS) + _read_pages(time_list=[5.0], script=READ_FILTERS)
    harness.check("with the negative look every picture is turned around, tinted and softened",
                  bool(negative_list) and all("invert(1)" in one and "sepia" in one and "blur" in one for one in negative_list), str(negative_list[:2]))
    harness.check("with no look given every picture is shown as it is", bool(plain_list) and all(one == "none" for one in plain_list), str(plain_list[:2]))


READ_HOLES = """const strip = document.getElementById('strip');
return ['::before', '::after'].map((side) => {
  const style = getComputedStyle(strip, side);
  const box = strip.getBoundingClientRect();
  const own = getComputedStyle(strip);   // a hole row stands from the strip's inner edge, inside its dark border
  const left = side === '::before' ? box.left + parseFloat(own.borderLeftWidth) + parseFloat(style.left)
                                   : box.right - parseFloat(own.borderRightWidth) - parseFloat(style.right) - parseFloat(style.width);
  return [left, left + parseFloat(style.width)];
});"""


def test_the_strip_holes_stay_inside_the_side_band_a_phone_cuts_off_defect():
    # Defect: TikTok and YouTube enlarge a tall video to fill a taller phone and cut about 100 px off each side; the strip's
    # holes began at x 111 and were cut. Fix: in a tall frame the film frames are narrow enough that both rows of holes
    # stand at least the side band (120 px) in from the sides.
    band_px = config.VideoSettings().shorts_safe_side_px
    (left_holes, right_holes), = _read_pages(time_list=[5.0], script=READ_HOLES)
    width = page_probe.TALL[0]
    harness.check(f"the left holes start at least {band_px} px in", left_holes[0] >= band_px - 0.5, str(left_holes))
    harness.check(f"the right holes end at least {band_px} px in", right_holes[1] <= width - band_px + 0.5, str(right_holes))


def test_the_strip_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["sketch_strip"]
    report = ValidationReport(subject="sketch_strip")
    web_template_contract_service.check_scene(template="sketch_strip", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    # the owner asked for the strip only: it runs and stops, and nothing flies across, lands or is held by tape
    harness.check("the only action is run", sorted(contract.actions) == ["run"], str(sorted(contract.actions)))
    page_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "sketch_strip.html").read_text(encoding="utf-8")
    harness.check("the page draws no paper sheet and no tape", all(word not in page_text for word in ('className = "sheet"', ".sheet", "tape")))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("sketch_strip is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "sketch_strip" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("sketch_strip is offered in a tall video", "sketch_strip" in config.settings.render.tall_templates)
    harness.check("the tool index names sketch_strip", "- `sketch_strip`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_strip_runs_at_a_pace_the_eye_follows_then_stands_still_on_its_sketch():
    running, stopped, held = _read_pages(time_list=[0.4, 3.8, 7.0])
    harness.check("the strip runs at its start", running["speed"] > 0, str(running))
    # a strip of four rounds of eight sketches ran past at up to 27 sketches a second, "too fast" for the owner: now it passes
    # 1.8 a second on average, so at most about 4 at its fastest
    frame_pitch = running["frame"]["width"] * 0.72 + 26
    harness.check("the strip never passes more than 4 sketches a second", running["speed"] <= 4.0 * frame_pitch,
                  f"{running['speed'] / frame_pitch:.1f} sketches a second")
    harness.check("the strip shows sketches from its first moment, never an empty frame", running["visible"] > 0, str(running))
    harness.check("the strip stands still on its named sketch at its end", stopped["speed"] == 0 and stopped["stopped"] == "four", str(stopped))
    harness.check("the strip stays on its sketch until the scene ends", held["speed"] == 0 and held["stopped"] == "four", str(held))
