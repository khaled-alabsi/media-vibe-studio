"""The `memorial_fade` web template: while the name, the years and the place rise in on the paper, no line's box ever lies
over another line's, since the scene check reads the boxes of words a mask still hides and refuses them as laid over each
other."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

DATA = {"src": "resource:photo.png", "face": {"x": 0.35, "y": 0.12, "w": 0.3, "h": 0.25}, "name": "Ada Example", "died": 2016,
        "place": "Connecticut"}
ANIMATION_SECONDS = 9.0
REMEMBER_AT = 0.33
READ_SCRIPT = """
return [...document.querySelectorAll("#words .line > div")].map((element) => {
  const box = element.getBoundingClientRect();
  return {text: element.textContent, top: box.top, bottom: box.bottom};
});
"""


@lru_cache(maxsize=None)
def _write_photo() -> Path:
    """Give me a folder that holds `photo.png`, a tall picture of 1200 by 2000 pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 2000), color=(120, 110, 100)).save(folder / "photo.png")

    return folder


def _compile(data: dict = DATA) -> tuple[dict | None, ValidationReport]:
    """Compile a `memorial_fade` scene of one animation over `data`, `remember` a third of the way in."""

    spec = {"template": "memorial_fade", "header": "", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "remember", "targets": [], "at": REMEMBER_AT}]}]}
    plan = ScenePlanRequest(template="memorial_fade", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo())
    scene = {"slug": "s01-death", "duration": ANIMATION_SECONDS + 0.6, "animations": [{"index": 1, "start": 0.0, "end": ANIMATION_SECONDS}]}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, page_probe.TALL, 15, plan)


def test_no_rising_line_of_words_lies_over_another_line_at_any_moment_defect():
    # Defect: each line rose from 110% of its own height below its place, so while the years still rose their box lay
    # over the place's; a Short's death scene was refused "'2016' overlaps 'Connecticut'" whenever its animation ended
    # before the words were all in. Fix: a line rises a quarter of its height, and a clip opens it from its top down.
    timeline, report = _compile()
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    time_list = [round(5.0 + 0.1 * step, 2) for step in range(30)]
    state_list = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                    "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])
    overlap_list = []
    for time, line_list in zip(time_list, state_list):
        harness.check(f"the page draws at {time} s", line_list is not None, str(line_list))
        for upper, lower in zip(line_list, line_list[1:]):
            if upper["bottom"] > lower["top"] + 0.5:
                overlap_list.append(f"{time} s: {upper['text']!r} over {lower['text']!r}")
    harness.check("no line's box lies over the next line's while the words rise", overlap_list == [], str(overlap_list[:5]))


def test_the_name_counts_as_shown_only_once_it_rises_defect():
    # Defect: the words were hidden by a clip alone, so the page listed the name as on the screen from the first moment, and the
    # reading-time check passed a Short whose name and years stood for one second. Fix: a line is hidden until it rises.
    script = "return D2V.listShownTexts().map((one) => one.id);"
    event_list = [(1, {"action": "remember", "targets": [], "at": 0.0, "seconds": 3})]
    photo = str(_write_photo() / "photo.png")
    case_list = [page_probe.make_case(template="memorial_fade", data={**DATA, "src": photo}, event_list=event_list, script=script,
                                      resolution=page_probe.TALL, time=time) for time in (0.5, 4.5)]
    [early, late] = page_probe.probe(case_list)
    harness.check("no word is listed before it rises", early == [], str(early))
    harness.check("the name, the year and the place are listed once they stand", late == ["name", "years", "place"], str(late))


def test_the_words_are_dark_on_the_light_paper_in_a_dark_style_defect():
    # Defect: the words took the style's own text colour, which is nearly white in a dark style, and the paper under them is always
    # light: nobody could read the name. Fix: a pale text colour gives way to a dark ink on this paper.
    script = ("const readChannels = (colour) => colour.match(/[0-9.]+/g).slice(0, 3).map(Number);"
              "const measureLight = (channels) => { const [r, g, b] = channels.map((value) => { const part = value / 255;"
              "  return part <= 0.03928 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };"
              "const paper = measureLight(window.memorialFadeState.paperColour);"
              "const ink = measureLight(readChannels(getComputedStyle(document.getElementById('words')).color));"
              "return (Math.max(paper, ink) + 0.05) / (Math.min(paper, ink) + 0.05);")
    face_photo = dict(DATA, src=str(_write_photo() / "photo.png"))
    contrast = page_probe.probe([page_probe.make_case("memorial_fade", face_photo, [(1, {"action": "remember", "targets": []})], script,
                                                      resolution=page_probe.TALL)])[0]
    harness.check("the words stand out from the paper at least 7 to 1", contrast is not None and contrast >= 7, str(contrast))


def test_the_paper_never_hides_the_face_of_an_ordinary_portrait_defect():
    # Defect: a head-and-shoulders portrait filled the frame, so the paper that rises over its lower part hid the person's mouth and
    # chin, most of all in a wide frame. Fix: the photo is drawn smaller as the paper rises, until the whole head stands above it, and
    # a photo that cannot fill the frame with its head whole stands on the paper from the first moment on.
    folder = Path(tempfile.mkdtemp())
    face_dict = {"large": {"x": 0.21, "y": 0.27, "w": 0.48, "h": 0.46}, "small": {"x": 0.38, "y": 0.1, "w": 0.24, "h": 0.18}}
    case_list, name_list = [], []
    for width, height in ((2456, 3636), (914, 1364), (600, 800)):
        photo = folder / f"photo-{width}.png"
        Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(photo)
        for frame_name, resolution in (("wide", page_probe.WIDE), ("tall", page_probe.TALL)):
            for face_name, face in face_dict.items():
                for moment, time in (("start", 0.1), ("middle", 1.5), ("end", page_probe.LATE)):
                    name_list.append(f"{width} x {height}, {frame_name}, {face_name} face, {moment}")
                    case_list.append(page_probe.make_case(template="memorial_fade",
                                                          data=dict(DATA, src=str(photo), face=face),
                                                          event_list=[(1, {"action": "remember", "targets": []})],
                                                          script="return window.memorialFadeState;",
                                                          time=time,
                                                          resolution=resolution))
    for name, result in zip(name_list, page_probe.probe_results(case_list)):
        state = result.get("value")
        harness.check(f"{name}: the photo is taken", state is not None, str(result.get("error"))[:300])
        if state is None:
            continue
        paper_start = state["paperStart"]
        harness.check(f"{name}: the whole face stands above the paper",
                      state["faceTop"] >= -1 and state["faceBottom"] <= paper_start + 1,
                      f"face {state['faceTop']:.0f} to {state['faceBottom']:.0f}, paper from {paper_start:.0f}")
        photo_rect, frame = state["photoRect"], state["frame"]
        is_bare = photo_rect["y"] > 0.5 or photo_rect["y"] + photo_rect["h"] < min(state["paperFull"], frame["height"]) - 0.5
        harness.check(f"{name}: no hard edge of the photo stands over the paper", not is_bare, str(photo_rect))


def test_a_photo_a_little_narrower_than_the_frame_has_no_hard_side_edge_defect():
    # Defect: each side of the photo faded only as wide as the paper beside it, so a photo that ended 4 px beside the frame's edge
    # showed a hard line there. Fix: once the photo is narrower than the frame, both its sides fade over the same share of its width.
    folder = Path(tempfile.mkdtemp())
    photo = folder / "photo-dark.png"
    Image.new(mode="RGB", size=(1200, 2000), color=(20, 20, 20)).save(photo)
    # the head is 1.35 times the face box; at this height the photo rests 1076 px wide in the 1080 px frame
    face_height = 0.34895
    face_dict = {"left": {"x": 0.25, "y": 0.15, "w": 0.3, "h": face_height}, "middle": {"x": 0.35, "y": 0.15, "w": 0.3, "h": face_height}}
    script = ("const canvas = document.getElementById('photoCanvas');"
              "const row = canvas.getContext('2d').getImageData(0, 300, canvas.width, 1).data;"
              "let largestStep = 0;"
              "for (let x = 1; x < canvas.width; x += 1) { largestStep = Math.max(largestStep, Math.abs(row[4 * x] - row[4 * x - 4])); }"
              "return {largestStep, middleGrey: row[4 * 540], width: window.memorialFadeState.photoRect.w, frame: canvas.width};")
    case_list = [page_probe.make_case(template="memorial_fade",
                                      data=dict(DATA, src=str(photo), face=face),
                                      event_list=[(1, {"action": "remember", "targets": []})],
                                      script=script,
                                      time=page_probe.LATE,
                                      resolution=page_probe.TALL)
                 for face in face_dict.values()]
    for name, state in zip(face_dict, page_probe.probe(case_list)):
        harness.check(f"{name} face: the page draws", state is not None, str(state))
        harness.check(f"{name} face: the photo rests a little narrower than the frame",
                      0 < state["frame"] - state["width"] < 10, str(state))
        harness.check(f"{name} face: the photo is still dark in its middle", state["middleGrey"] < 40, str(state))
        harness.check(f"{name} face: no step between two neighbouring columns is a visible line", state["largestStep"] <= 8, str(state))


def test_a_photo_as_wide_as_the_frame_keeps_its_sides():
    # the counterpart of the test above: a photo that rests exactly as wide as the frame has no side to fade, also where its width
    # comes out a rounding error under the frame's
    folder = Path(tempfile.mkdtemp())
    width_list = [1100, 1177, 1234, 1301, 1399]
    case_list = []
    for width in width_list:
        photo = folder / f"photo-{width}.png"
        Image.new(mode="RGB", size=(width, width * 2), color=(20, 20, 20)).save(photo)
        case_list.append(page_probe.make_case(template="memorial_fade",
                                              data=dict(DATA, src=str(photo), face={"x": 0.4, "y": 0.15, "w": 0.2, "h": 0.12}),
                                              event_list=[(1, {"action": "remember", "targets": []})],
                                              script=("const row = document.getElementById('photoCanvas').getContext('2d').getImageData(0, 300, 1080, 1).data;"
                                                      "return {left: row[4 * 2], right: row[4 * 1077], width: window.memorialFadeState.photoRect.w};"),
                                              time=page_probe.LATE,
                                              resolution=page_probe.TALL))
    for width, state in zip(width_list, page_probe.probe(case_list)):
        harness.check(f"{width} px photo: it rests as wide as the frame", state is not None and abs(state["width"] - 1080) < 0.01, str(state))
        harness.check(f"{width} px photo: both sides stay dark", state is not None and max(state["left"], state["right"]) < 40, str(state))


def test_a_long_name_stays_out_of_the_side_bands_a_phone_cuts_off_defect():
    # Defect: the name was set at one fixed size, so "Christopher Reeve" in capitals ran from x 38 to 1042 of the
    # 1080 px tall frame, and a Short's death scene was refused as standing in the band a phone cuts off. Fix: each line
    # of words shrinks until it fits the page's content area, which keeps that band clear.
    long_name_data = dict(DATA, name="Christopher Reeve", place="Pound Ridge, New York")
    timeline, report = _compile(long_name_data)
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    layout = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": ANIMATION_SECONDS - 0.5,
                                "expression": "async () => D2V.measureLayout()"}])[0]
    harness.check("the page draws", layout is not None, str(layout))
    side_band = layout["frame"]["phoneSideBandPx"]
    frame_width = layout["frame"]["width"]
    text_list = {text["text"]: text["box"] for text in layout["texts"]}
    harness.check("the long name is on screen", "Christopher Reeve" in text_list, str(text_list))
    in_band_list = [f"{text!r} at x {box[0]} to {box[2]}" for text, box in text_list.items()
                    if box[0] < side_band or box[2] > frame_width - side_band]
    harness.check(f"no line of words stands in the {side_band} px side bands", in_band_list == [], str(in_band_list))
