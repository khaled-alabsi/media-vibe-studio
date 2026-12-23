"""The `memorial_photo` web template: its contract and example hold together, every tool list knows it, and a scene compiles with the
photo as a file. On the page the photo fills the frame in colour before the death's words, and after them it is a black and white portrait
smaller than the frame, never drawn over 1.25 screen pixels per photo pixel, with the name and the years under it, clear of the subtitles."""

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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "memorial_photo.html"
SCALE_TOLERANCE = 0.002                                       # a drawn scale may pass the limit by this much (rounding)
SUBTITLE_TOP_SHARE = 0.885                                    # the burned-in subtitles start this far down the tall frame
DATA = {"src": "resource:photo.png", "face": {"x": 0.35, "y": 0.15, "w": 0.3, "h": 0.3}, "name": "Ada Example", "born": 1931, "died": 2019,
        "place": "Lisbon"}
READ_SCRIPT = "return window.memorialState;"
READ_WORDS_SCRIPT = """
return [...document.querySelectorAll("#words .line > div")].map((element) => {
  const range = document.createRange();
  range.selectNodeContents(element);
  const box = range.getBoundingClientRect();
  return {text: element.textContent, left: box.left, right: box.right};
});
"""
PHONE_SIDE_BAND_PX = 120                                      # a phone's player cuts this much off each side (constitution rule 8)


@lru_cache(maxsize=None)
def _write_photo(width: int,
                 height: int) -> Path:
    """Give me a folder that holds `photo.png`, a picture of `width` by `height` pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(width, height), color=(120, 90, 160)).save(folder / "photo.png")

    return folder


def _compile(photo_size: tuple[int, int],
             data: dict = DATA) -> tuple[dict | None, ValidationReport]:
    """Compile a `memorial_photo` scene of one 9 second animation over a photo of `photo_size`, `remember` a third of the way in."""

    animation_list = [{"index": 1, "start": 0.0, "end": 9.0}]
    spec = {"template": "memorial_photo", "header": "In memory", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "remember", "targets": [], "at": 0.33}]}]}
    plan = ScenePlanRequest(template="memorial_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo(*photo_size))

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), {"slug": "s01-memorial", "duration": 9.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _read_pages(photo_size: tuple[int, int],
                time_list: list[float],
                data: dict = DATA,
                script: str = READ_SCRIPT) -> list[dict | None]:
    """Open the page on a scene over a photo of `photo_size`, seek to each of `time_list` and give me what `script` reads there."""

    timeline, report = _compile(photo_size=photo_size, data=data)
    harness.check(f"the memorial scene over a {photo_size[0]} x {photo_size[1]} photo compiles", report.ok,
                  str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{script}}}"} for time in time_list])


def test_the_memorial_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["memorial_photo"]
    report = ValidationReport(subject="memorial_photo")
    web_template_contract_service.check_scene(template="memorial_photo", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is remember", sorted(contract.actions) == ["remember"], str(sorted(contract.actions)))
    harness.check("the page has a branch for remember", '"remember"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("memorial_photo is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "memorial_photo" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("memorial_photo is offered in a tall video", "memorial_photo" in config.settings.render.tall_templates)
    harness.check("the tool index names memorial_photo", "- `memorial_photo`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_long_name_stays_out_of_the_side_bands_a_phone_cuts_off_defect():
    # Defect: the name was set at one fixed size, so "James Van Der Beek" in capitals ran from x 28 to 1048 of the 1080 px
    # tall frame, inside the band a phone cuts off.
    # Fix: each line of words shrinks until it fits the page's content area, which keeps that band clear.
    line_list = _read_pages(photo_size=(2400, 3000), time_list=[8.5], script=READ_WORDS_SCRIPT,
                            data={**DATA, "name": "James Van Der Beek"})[0]
    harness.check("the long name is on the page", "James Van Der Beek" in [line["text"] for line in line_list], str(line_list))
    in_band_list = [line for line in line_list if line["left"] < PHONE_SIDE_BAND_PX or line["right"] > 1080 - PHONE_SIDE_BAND_PX]
    harness.check("no line of words stands in the side bands", in_band_list == [], str(in_band_list))


def test_a_name_of_forty_letters_stands_in_two_rows_a_phone_reads_defect():
    # Defect: "Margarete Zimmermann-Holzapfel" stopped at its 26th letter, in the middle of a word. Fix: a name takes 40 letters, and one
    # that would be written smaller than a phone reads breaks into two rows.
    long_name = "Margarete Zimmermann-Holzapfel von Bergh"
    script = READ_WORDS_SCRIPT.replace("left: box.left,", "left: box.left, top: box.top, bottom: box.bottom, size: parseFloat(getComputedStyle(element).fontSize),")
    line_list = _read_pages(photo_size=(2400, 3000), time_list=[8.5], script=script, data={**DATA, "name": long_name})[0]
    name_line = next(line for line in line_list if line["text"] == long_name)
    harness.check("the name is a size a phone reads", name_line["size"] >= 44, str(name_line))
    harness.check("it takes two rows", 1.8 * name_line["size"] < name_line["bottom"] - name_line["top"] < 2.6 * name_line["size"], str(name_line))
    harness.check("every line stays clear of the side bands and of a phone's buttons",
                  all(line["left"] >= PHONE_SIDE_BAND_PX and line["right"] <= 1080 - PHONE_SIDE_BAND_PX and line["bottom"] <= 1920 - 420 for line in line_list),
                  str(line_list))


def test_a_photo_too_small_to_fill_the_frame_stands_as_a_sharp_print_from_the_start_and_a_line_says_so_defect():
    # Defect: a portrait of 500 x 640 stopped the scene, since the photo fills the frame in the first seconds, though it ends as a small print.
    # Fix: such a photo is the print from its first moment, in colour. A later defect: the line that says why read as a fault though the
    # framed portrait was as large as any. Fix: only a photo whose portrait is drawn smaller gets that line.
    large_enough = _read_pages(photo_size=(914, 1364), time_list=[8.5])[0]
    harness.check("a portrait of the usual size gets no line", large_enough["noteList"] == [], str(large_enough["noteList"]))
    before, after = _read_pages(photo_size=(400, 512), time_list=[1.0, 8.5])
    harness.check("before the death's words it is a print in colour", before["grey"] == 0 and before["photoRect"]["w"] < 0.7 * before["frame"]["width"], str(before))
    harness.check("it does not move", before["photoRect"] == after["photoRect"] and after["grey"] == 1, f"{before['photoRect']} {after['photoRect']}")
    harness.check("it is sharp", before["scaleNow"] <= before["maxPixelSize"] + SCALE_TOLERANCE, str(before["scaleNow"]))
    harness.check("a line says so", len(before["noteList"]) == 1 and "400 x 512" in before["noteList"][0], str(before["noteList"]))


def test_the_photo_fills_the_frame_in_colour_then_becomes_a_black_and_white_portrait_with_the_name_and_years():
    # a small photo covers the frame too (constitution rule 4: never padded with a blurred copy of itself), drawn no larger
    # than covering needs
    for photo_size in ((2400, 3000), (1000, 1300)):
        cover_scale = max(1080 / photo_size[0], 1920 / photo_size[1])
        before, after = _read_pages(photo_size=photo_size, time_list=[1.0, 8.5])
        harness.check(f"{photo_size}: before the death's words the photo fills the whole frame in colour",
                      before["grey"] == 0 and before["photoRect"]["w"] >= before["frame"]["width"] - 1
                      and before["photoRect"]["h"] >= before["frame"]["height"] - 1, str(before))
        harness.check(f"{photo_size}: after them it is black and white and smaller than the frame",
                      after["grey"] == 1 and after["photoRect"]["w"] < 0.7 * after["frame"]["width"], str(after))
        for name, state in (("before", before), ("after", after)):
            harness.check(f"{photo_size}: {name}, the photo is drawn at most 1.25 screen pixels per photo pixel, or as covering needs",
                          state["scaleNow"] <= max(state["maxPixelSize"], cover_scale) + SCALE_TOLERANCE, str(state["scaleNow"]))
        harness.check(f"{photo_size}: the years read born to died", after["yearsText"] == "1931 – 2019", after["yearsText"])
        words = after["wordsBox"]
        harness.check(f"{photo_size}: the words stand under the portrait and end above the subtitles",
                      words["top"] >= after["photoRect"]["y"] + after["photoRect"]["h"]
                      and words["top"] + words["height"] <= SUBTITLE_TOP_SHARE * after["frame"]["height"], f"words {words}, photo {after['photoRect']}")
