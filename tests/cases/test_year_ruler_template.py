"""The `year_ruler` web template: its contract and example hold together, and a scene compiles with its photos as files. On the page
a `focus` moves the camera in on a part of the frame's photo at its word, so a photo the voice stays on long still changes, and the
camera never draws the photo over 1.25 screen pixels per photo pixel."""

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
from services import web_template_contract_service
from validators import scene_validator

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "year_ruler.html"
SCALE_TOLERANCE = 0.002                                       # a drawn scale may pass the limit by this much (rounding)
ANIMATION_SECONDS = 4.0                                       # each animation of the test scene lasts this long
FOCUS_BOX = {"x": 0.55, "y": 0.1, "w": 0.3, "h": 0.25}        # the part of the late photo the camera moves in on
READ_SCRIPT = "return window.yearRulerState;"


@lru_cache(maxsize=None)
def _write_photos() -> Path:
    """Give me a folder that holds `early.png`, a small photo, and `late.png`, a large one with room to come closer."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 1800), color=(150, 120, 90)).save(folder / "early.png")
    Image.new(mode="RGB", size=(2600, 3900), color=(90, 120, 150)).save(folder / "late.png")
    Image.new(mode="RGB", size=(2000, 4400), color=(60, 60, 60)).save(folder / "tall.png")

    return folder


def _compile(event_list: list[dict],
             focus_box: dict = FOCUS_BOX,
             next_box: dict | None = None) -> tuple[dict | None, ValidationReport]:
    """Compile a `year_ruler` scene of an early and a late frame, the late one with `focus_box` (and `next_box` as its
    `focus_next` when given); each event of `event_list` is one animation, in order."""

    animation_list = [{"index": number, "start": ANIMATION_SECONDS * (number - 1), "end": ANIMATION_SECONDS * number}
                      for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    frame_list = [{"id": "early", "src": "resource:early.png", "year": 1958, "caption": "Korea"},
                  {"id": "late", "src": "resource:late.png", "year": 1972, "focus": focus_box}]
    if next_box:
        frame_list[1]["focus_next"] = next_box
    spec ={"template": "year_ruler", "header": "", "web_data": {"frames": frame_list}, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="year_ruler", cast_dict={}, on_screen_dict={}, resource_dir=_write_photos())
    scene = {"slug": "s01-life", "duration": ANIMATION_SECONDS * len(event_list) + 0.6, "animations": animation_list}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, page_probe.TALL, 15, plan)


def _build_cases(event_list: list[dict],
                 time_list: list[float],
                 focus_box: dict = FOCUS_BOX,
                 next_box: dict | None = None) -> list[dict]:
    """Give me one probe case per time of `time_list`, each on the page of the scene of `event_list`, `focus_box` and
    `next_box`."""

    timeline, report = _compile(event_list=event_list, focus_box=focus_box, next_box=next_box)
    harness.check("the year ruler scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return [{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
             "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list]


def _read_pages(event_list: list[dict],
                time_list: list[float]) -> list[dict | None]:
    """Open the page on the scene of `event_list`, seek to each of `time_list` and give me the page's state at each."""

    return page_probe.probe(_build_cases(event_list=event_list, time_list=time_list))


def test_the_year_ruler_contract_and_example_hold_together():
    contract = web_template_contract_service.load_web_template_contracts()["year_ruler"]
    report = ValidationReport(subject="year_ruler")
    web_template_contract_service.check_scene(template="year_ruler", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's actions are caption, focus and show", sorted(contract.actions) == ["caption", "focus", "show"],
                  str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action of the contract", all(f'"{action}"' in page_text for action in contract.actions), str(contract.actions))


def _check_frame_count(frame_count: int) -> ValidationReport:
    """Give me the contract's report on a life scene of `frame_count` photos, each with its own year and `show`."""

    frame_list = [{"id": f"event{number}", "src": "resource:early.png", "year": 1936 + number} for number in range(frame_count)]
    event_list = [{"animation": number + 1, "action": "show", "targets": [f"event{number}"]} for number in range(frame_count)]
    report = ValidationReport(subject="year_ruler")
    web_template_contract_service.check_scene(template="year_ruler", scene_data={"frames": frame_list}, events=event_list, report=report)

    return report


def test_a_long_life_gets_a_photo_for_each_of_sixteen_moments_defect():
    # Defect: the tool took 12 photos at most, so a life of ten sentences had none left for a second photo and held one
    # picture 9 to 10 seconds (constitution rule 18). Fix: it takes 16.
    full_report = _check_frame_count(frame_count=16)
    harness.check("sixteen photos pass the contract", full_report.ok, str([finding.as_dict() for finding in full_report.findings]))
    harness.check("seventeen photos are refused", not _check_frame_count(frame_count=17).ok, "17 photos passed")


def test_the_year_is_whole_and_readable_in_a_wide_frame_and_a_dark_style_defect():
    # Defect: the band was a tenth of the frame's height, 113 px in a wide one, so the frame's edge cut the year's upper half off; and in a
    # dark style the year was dark on a dark photo, since the page took the style's text colour for the dark one. Fix: a wide band is
    # tall enough for the year, and the ink is chosen by how it stands out from the band.
    script = ("const year = document.getElementById('year'); const band = document.getElementById('band'); const box = year.getBoundingClientRect();"
              "const light = (colour) => { const [r, g, b] = colour.match(/[0-9.]+/g).slice(0, 3).map((value) => { const part = value / 255;"
              "  return part <= 0.03928 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };"
              "const pair = [light(getComputedStyle(year).color), light(getComputedStyle(band).backgroundColor)];"
              "return {top: box.top, bottom: box.bottom, contrast: (Math.max(...pair) + 0.05) / (Math.min(...pair) + 0.05)};")
    data = {"frames": [{"id": "late", "src": str(_write_photos() / "late.png"), "year": 1972}, {"id": "dark", "src": str(_write_photos() / "tall.png"), "year": 1985}]}
    event_list = [(1, {"action": "show", "targets": ["late"]}), (2, {"action": "show", "targets": ["dark"]})]
    for name, resolution in (("wide", page_probe.WIDE), ("tall", page_probe.TALL)):
        found = page_probe.probe([page_probe.make_case("year_ruler", data, event_list, script, resolution=resolution)])[0]
        harness.check(f"{name}: the whole year stands inside the frame", found is not None and found["top"] >= 0, str(found))
        harness.check(f"{name}: the year stands out from its band at least 4.5 to 1", found is not None and found["contrast"] >= 4.5, str(found))


def test_the_build_accepts_the_years_place_in_a_wide_frame_defect():
    # Defect: a wide scene was refused with "'1955' is cut by the frame edge": the box the build reads stood 7 px under the frame's
    # top, and the build asks for 8. Fix: the band of a wide frame is a little higher, so the year stands clear of the edge.
    data = {"frames": [{"id": "early", "src": str(_write_photos() / "tall.png"), "year": 1955}, {"id": "late", "src": str(_write_photos() / "late.png"), "year": 1955}]}
    event_list = [(1, {"action": "show", "targets": ["early"]}), (2, {"action": "show", "targets": ["late"]})]
    case = page_probe.make_case("year_ruler", data, event_list, "return window.D2V.measureLayout().texts;", resolution=page_probe.WIDE)
    found = page_probe.probe([case])[0]
    year_list = [text for text in found or [] if text["text"] == "1955"]
    harness.check("the year is on screen", len(year_list) == 1, str(found))
    fault = scene_validator._find_frame_fault(box=year_list[0]["box"], width=page_probe.WIDE[0], height=page_probe.WIDE[1])
    harness.check("the build finds the year whole inside the frame", fault == "", f"{fault}: {year_list}")


def test_a_focus_moves_the_camera_in_on_the_part_of_a_photo_the_voice_stays_on_defect():
    # Defect: a life scene held one photo 10 to 12 seconds with nothing changing but a 5% push-in (constitution rule 18), since the
    # year ruler had no move of its own. Fix: a frame names a `focus` box, and a `focus` event moves the camera in on it at its word.
    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["late"]},
                  {"action": "focus", "targets": ["late"]}]
    before, after = _read_pages(event_list=event_list, time_list=[ANIMATION_SECONDS * 2 - 0.2, ANIMATION_SECONDS * 3 - 0.2])
    harness.check("the page draws both moments", before is not None and after is not None, f"{before} {after}")
    harness.check("the late frame is on screen at both moments", before["frameId"] == "late" and after["frameId"] == "late",
                  f"{before['frameId']} {after['frameId']}")
    harness.check("the camera comes at least a third closer at the focus", after["scaleNow"] >= before["scaleNow"] * 1.33,
                  f"{before['scaleNow']} then {after['scaleNow']}")
    for name, state in (("before the focus", before), ("after the focus", after)):
        harness.check(f"{name} the photo is drawn at most 1.25 screen pixels per photo pixel",
                      state["scaleNow"] <= state["maxPixelSize"] + SCALE_TOLERANCE, str(state["scaleNow"]))


def test_the_first_years_numerals_wait_for_a_show_on_the_first_frame_defect():
    # Defect: the first frame's year stood in the band from the scene's first moment, though the voice said it 3.7 s later
    # at the end of the first sentence (constitution rules 3 and 10). Fix: a `show` on the first frame brings its numerals
    # in at that word; before it the band and the photo show with no year.
    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["early"]},
                  {"action": "show", "targets": ["late"]}]
    case_list = _build_cases(event_list=event_list, time_list=[2.0, ANIMATION_SECONDS + 1.5])
    for case in case_list:
        case["expression"] = "async () => window.D2V.listShownTexts().map((shown) => shown.text)"
    before, after = page_probe.probe(case_list)
    harness.check("the page draws both moments", before is not None and after is not None, f"{before} {after}")
    harness.check("before the first frame's show the year 1958 is not on screen", "1958" not in before, str(before))
    harness.check("after the first frame's show the year 1958 is on screen", "1958" in after, str(after))


NEXT_BOX = {"x": 0.1, "y": 0.55, "w": 0.3, "h": 0.25}         # a second part of the late photo, down and to the left of FOCUS_BOX


def test_a_second_focus_moves_the_camera_on_to_the_frames_next_box_defect():
    # Defect: a frame had one focus box, so a drawing the voice stayed on for four sentences held still 7 s after its one
    # focus. Fix: a frame may name a `focus_next` box, and a second `focus` event on it moves the camera on to that box.
    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["late"]},
                  {"action": "focus", "targets": ["late"]}, {"action": "focus", "targets": ["late"]}]
    first, second = page_probe.probe(_build_cases(event_list=event_list, time_list=[ANIMATION_SECONDS * 3 - 0.2, ANIMATION_SECONDS * 4 - 0.2],
                                                  next_box=NEXT_BOX))
    harness.check("the page draws both moments", first is not None and second is not None, f"{first} {second}")
    moved_px = abs(second["photo"]["left"] - first["photo"]["left"]) + abs(second["photo"]["top"] - first["photo"]["top"])
    harness.check("the second focus moves the photo at least 200 px", moved_px >= 200, f"{first['photo']} then {second['photo']}")
    harness.check("the second focus stays as close as the photo stays sharp", second["scaleNow"] <= second["maxPixelSize"] + SCALE_TOLERANCE,
                  str(second["scaleNow"]))


HIGH_FACE = {"x": 0.4, "y": 0.04, "w": 0.2, "h": 0.1}         # a face near the top of the late photo, as in a tall stage photo


def test_a_face_near_a_photos_top_is_never_cut_by_the_band_before_a_focus_defect():
    # Defect: a frame's photo came in with its middle 40% down, so on a tall photo whose face stood near its top the face's
    # forehead lay under the year band until the focus moved down a second later. Fix: the page reads the faces the program
    # found and places the photo so each face, with room for its hair and chin, stays whole in the photo area.
    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["late"]},
                  {"action": "caption", "targets": ["late"]}]
    case_list = _build_cases(event_list=event_list, time_list=[ANIMATION_SECONDS + 1.5, ANIMATION_SECONDS * 3 - 0.2])
    for case in case_list:
        late_frame = case["timeline"]["data"]["frames"][1]
        # a photo taller than the photo area, so the page must choose how far down to show it
        late_frame["src"] = late_frame["src"].replace("late.png", "tall.png")
        case["timeline"]["data"]["photo_faces"] = [{"src": late_frame["src"], "faces": [HIGH_FACE]}]
    state_list = page_probe.probe(case_list)
    for state in state_list:
        harness.check("the page draws the late frame", state is not None and state["frameId"] == "late", str(state))
        photo = state["photo"]
        face_top = state["photoArea"]["top"] + photo["top"] + HIGH_FACE["y"] * photo["height"]
        harness.check(f"at {state['time']:.1f} s the face's top stands under the band, inside the photo area",
                      face_top >= state["photoArea"]["top"], f"face top {face_top:.0f} px, photo area from {state['photoArea']['top']} px")


CLOSE_FACE = {"x": 0.15, "y": 0.2, "w": 0.7, "h": 0.6}        # a close portrait: its chin stands where the tab usually stands
UPPER_FACE = {"x": 0.35, "y": 0.15, "w": 0.3, "h": 0.25}      # a face well above the tab's usual place
FULL_FACE = {"x": 0.1, "y": 0.03, "w": 0.8, "h": 0.9}         # a face the frame holds whole, but with no room over or under it


def _probe_tab_over_face(face: dict) -> dict:
    """Open the page on an early photo with `face` on it, once its tab stands, and give me the probe's result."""

    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["late"]}]
    case_list = _build_cases(event_list=event_list, time_list=[ANIMATION_SECONDS - 1.0])
    timeline_data = case_list[0]["timeline"]["data"]
    timeline_data["photo_faces"] = [{"src": timeline_data["frames"][0]["src"], "faces": [face]}]

    return page_probe.probe_results(case_list)[0]


def test_a_tab_never_stands_on_a_face_defect():
    # Defect: the tab always stood at one height, so on a close portrait "Arrested communist" lay across the man's chin
    # (constitution rule 37: never write on people's faces). Fix: the page reads the faces the program found and stands the tab
    # right under the band when its usual place would cover one; a photo with a face in both places is refused by name.
    state_by_name = {}
    for name, face in (("close", CLOSE_FACE), ("upper", UPPER_FACE)):
        result = _probe_tab_over_face(face=face)
        state = result.get("value")
        harness.check(f"{name}: the page draws the tab", bool(state and state["tab"]), str(result)[:400])
        photo_top = state["photoArea"]["top"] + state["photo"]["top"]
        face_top = photo_top + face["y"] * state["photo"]["height"]
        face_bottom = face_top + face["h"] * state["photo"]["height"]
        tab_top = state["tab"]["top"]
        tab_bottom = tab_top + state["tab"]["height"]
        harness.check(f"{name}: the tab stands off the face", tab_bottom <= face_top or tab_top >= face_bottom,
                      f"tab {tab_top:.0f} to {tab_bottom:.0f} px, face {face_top:.0f} to {face_bottom:.0f} px")
        state_by_name[name] = state
    harness.check("a face above the usual place leaves the tab there, its foot 420 px over the frame's bottom",
                  round(state_by_name["upper"]["tab"]["top"] + state_by_name["upper"]["tab"]["height"]) == 1500,
                  str(state_by_name["upper"]["tab"]))
    harness.check("the raised tab keeps to a Short's words' area, 240 px from the top", state_by_name["close"]["tab"]["top"] >= 240,
                  str(state_by_name["close"]["tab"]))
    error_text = _probe_tab_over_face(face=FULL_FACE).get("error", "")
    harness.check("a photo whose face leaves no room for the tab is refused by its frame's name", "the tab of early" in error_text
                  and "face" in error_text, error_text[:400])


def test_a_long_caption_stands_whole_between_the_side_margins_defect():
    # Defect: "Rolling Stone magazine" has the 22 letters a caption may have, and the tall frame's edge cut its end off.
    # Fix: a caption too wide for the frame gets smaller letters, set closer, and stays at least 34 px tall in its capitals.
    script = ("const tab = document.getElementById('tab').getBoundingClientRect(); const words = document.querySelector('#tab .words');"
              "return {left: tab.left, right: tab.right, size: parseFloat(getComputedStyle(words).fontSize)};")
    found_by_caption = {}
    for caption in ("Rolling Stone magazine", "Hollywood Walk of Fame", "Korea"):
        data = {"frames": [{"id": "late", "src": str(_write_photos() / "late.png"), "year": 2000, "caption": caption},
                           {"id": "dark", "src": str(_write_photos() / "tall.png"), "year": 2005}]}
        event_list = [(1, {"action": "caption", "targets": ["late"]})]
        found = page_probe.probe([page_probe.make_case("year_ruler", data, event_list, script, resolution=page_probe.TALL)])[0]
        harness.check(f"{caption}: the whole tab stands inside the side margins",
                      found is not None and found["left"] >= 119 and found["right"] <= 961, str(found))
        found_by_caption[caption] = found
    harness.check("a long caption's capitals stay readable", found_by_caption["Rolling Stone magazine"]["size"] >= 47, str(found_by_caption))
    harness.check("a short caption keeps its large letters", found_by_caption["Korea"]["size"] == 56, str(found_by_caption))


def test_a_focus_box_too_tall_is_refused_for_its_box_not_for_the_photo_size_defect():
    # Defect: a drawing of 3456 x 6144 with a focus box 0.4 of its height was refused as "too small for a focus", so the maker
    # enlarged it and was refused again; the box, not the photo, kept the camera from coming closer. Fix: the refusal names the
    # box and the tallest box that works on that photo.
    tall_box = {"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.6}
    event_list = [{"action": "caption", "targets": ["early"]}, {"action": "show", "targets": ["late"]},
                  {"action": "focus", "targets": ["late"]}]
    result_list = page_probe.probe_results(_build_cases(event_list=event_list, time_list=[ANIMATION_SECONDS * 3 - 0.2],
                                                        focus_box=tall_box))
    error_text = result_list[0].get("error", "")
    harness.check("the page refuses the tall focus box", bool(error_text), str(result_list[0]))
    harness.check("the refusal names the focus box and the tallest box that works", "focus box" in error_text
                  and "at most" in error_text, error_text[:400])
    harness.check("the refusal does not blame the photo's size", "too small" not in error_text, error_text[:400])
