"""The `spotlight_photo` web template: its contract and example hold together, every tool list knows it, and a scene compiles with the
photo as a file. On the page the photo starts dark and lights up, the camera never draws the photo over 1.25 screen pixels per photo
pixel, a focus lights the named part and dims the rest, and a card stands beside a face, never on it."""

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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "spotlight_photo.html"
SCALE_TOLERANCE = 0.002                                       # a drawn scale may pass the limit by this much (rounding)
EDGE_PX = 2                                                   # two boxes may touch by this much (anti-aliasing)
TALL_SIDE_PX = 120                                            # a Short's words stay this far in from each side (constitution rule 8)
FULL_WORD_PX = 112                                            # the size of a card's large line in the page's styles
SPOT_LIST = [{"id": "face", "x": 0.3, "y": 0.15, "w": 0.4, "h": 0.4, "person": True, "note": "Los Angeles, 2026"}]
READ_SCRIPT = """
const state = window.spotlightState;
const context = document.getElementById("photoCanvas").getContext("2d");
const brightness = (x, y) => { const [red, green, blue] = context.getImageData(Math.round(x), Math.round(y), 1, 1).data; return red + green + blue; };
const face = Object.values(state.spotBoxList)[0];   // the scene's first spot: the face, or a place's box
// the card's words as drawn: the letters' own box, never the card element's
const range = document.createRange();
range.selectNodeContents(document.getElementById("card"));
const words = range.getBoundingClientRect();
return {...state, faceBrightness: brightness(face.left + face.width / 2, face.top + face.height / 2), cornerBrightness: brightness(8, state.frame.height - 8),
        centreBrightness: brightness(state.frame.width / 2, state.frame.height / 2),
        cardWords: {left: words.left, right: words.right},
        // how far each line's mask goes below the letters' own box, their tails included
        cardTailRoomList: [...document.querySelectorAll("#card .line")].map((line) => {
          const letters = document.createRange();
          letters.selectNodeContents(line.firstElementChild);
          return line.getBoundingClientRect().bottom - letters.getBoundingClientRect().bottom;
        }),
        cardWordPx: parseFloat(getComputedStyle(document.querySelector("#card .big") || document.body).fontSize)};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int,
                 height: int) -> Path:
    """Give me a folder that holds `photo.png`, a picture of `width` by `height` pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(width, height), color=(120, 90, 160)).save(folder / "photo.png")

    return folder


def _compile(photo_size: tuple[int, int],
             event_list: list[dict],
             extra_data: dict | None = None) -> tuple[dict | None, ValidationReport]:
    """Compile a `spotlight_photo` scene over a photo of `photo_size`, its data given `extra_data` too; each event of `event_list` is
    one animation, in order."""

    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, len(event_list) + 1)]
    spec_animation_list = [{"animation": number, "events": [event]} for number, event in enumerate(event_list, start=1)]
    spec = {"template": "spotlight_photo", "header": "Portrait",
            "web_data": {"src": "resource:photo.png", "spots": SPOT_LIST, **(extra_data or {})}, "animations": spec_animation_list}
    plan = ScenePlanRequest(template="spotlight_photo", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo(*photo_size))

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-portrait", "duration": 3.0 * len(event_list) + 0.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _read_pages(photo_size: tuple[int, int],
                event_list: list[dict],
                time_list: list[float],
                extra_data: dict | None = None,
                script: str = READ_SCRIPT) -> list[dict | None]:
    """Open the page on a scene over a photo of `photo_size`, seek to each of `time_list` and give me the page's state at each."""

    timeline, report = _compile(photo_size=photo_size, event_list=event_list, extra_data=extra_data)
    harness.check(f"the spotlight scene over a {photo_size[0]} x {photo_size[1]} photo compiles", report.ok,
                  str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{script}}}"} for time in time_list])


def test_an_arabic_quote_over_a_photo_runs_right_to_left_between_its_own_marks_defect():
    # Defect: an Arabic video's words over a photo stood between “ and ” as in English, laid out left to right, so the first mark came
    # at the end of the first line and the last one before the last word. Fix: the kit writes every quotation; Arabic words run right to
    # left, upright, between « and ».
    quote_script = """
      const quote = document.querySelector(".sp-quote"), look = getComputedStyle(quote);
      return {words: quote.textContent, direction: look.direction, slant: look.fontStyle};
    """
    for name, words, expected in (("Arabic", "نحفاء، ويفضل أن يكونوا صغار الحجم", {"words": "«نحفاء، ويفضل أن يكونوا صغار الحجم»", "direction": "rtl", "slant": "normal"}),
                                  ("English", "“skinny and preferably small”", {"words": "“skinny and preferably small”", "direction": "ltr", "slant": "italic"})):
        (found,) = _read_pages(photo_size=(1080, 1920), event_list=[{"action": "quote", "text": words}], time_list=[2.0], script=quote_script)
        harness.check(f"the {name} quote is written as its language writes it", found == expected, str(found))


def test_no_tool_writes_the_marks_of_a_quotation_by_itself():
    name_list = ["spotlight_photo", "film_reel", "clipping_photo"]
    for name in name_list:
        page_text = (PAGE.parent / f"{name}.html").read_text(encoding="utf-8")
        harness.check(f"{name}: the kit writes the quotation", "kit.writeQuote(" in page_text and "= `“${" not in page_text, name)


def _is_apart(first: dict,
              second: dict) -> bool:
    """Say whether two screen boxes, each a left, top, width and height, share no area."""

    return (first["left"] + first["width"] <= second["left"] + EDGE_PX or second["left"] + second["width"] <= first["left"] + EDGE_PX
            or first["top"] + first["height"] <= second["top"] + EDGE_PX or second["top"] + second["height"] <= first["top"] + EDGE_PX)


def test_the_spotlight_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["spotlight_photo"]
    report = ValidationReport(subject="spotlight_photo")
    web_template_contract_service.check_scene(template="spotlight_photo", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's actions are light_up, focus, label, quote, wide and the two of the colour",
                  sorted(contract.actions) == ["colour_thing", "focus", "label", "light_up", "natural_colours", "quote", "wide"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action of the contract", all(f'"{action}"' in page_text for action in contract.actions), str(contract.actions))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("spotlight_photo is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "spotlight_photo" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("spotlight_photo is offered in a tall video", "spotlight_photo" in config.settings.render.tall_templates)
    harness.check("the tool index names spotlight_photo", "- `spotlight_photo`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_photo_lights_up_then_the_focus_lights_the_face_and_the_card_stands_beside_it():
    event_list = [{"action": "light_up", "targets": []}, {"action": "focus", "targets": ["face"]}, {"action": "label", "targets": ["face"]}]
    start, focused, labelled = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=[0.05, 5.5, 8.5])
    harness.check("the photo starts dark", start is not None and start["lamp"] < 0.2, str(start and start["lamp"]))
    harness.check("the focus lights the face and dims the rest", focused["litSpot"] == "face" and focused["dim"] > 0, str(focused))
    harness.check("on the screen the lit face is brighter than the dimmed corner, never darker",
                  focused["faceBrightness"] > focused["cornerBrightness"] + 30, f"face {focused['faceBrightness']}, corner {focused['cornerBrightness']}")
    for name, state in (("start", start), ("focus", focused), ("label", labelled)):
        harness.check(f"at the {name} the photo is drawn at most 1.25 screen pixels per photo pixel",
                      state["scaleNow"] <= state["maxPixelSize"] + SCALE_TOLERANCE, str(state["scaleNow"]))
    card = labelled["card"]
    harness.check("the label shows the spot's note", card is not None and card["text"] == SPOT_LIST[0]["note"], str(card))
    face = labelled["spotBoxList"]["face"]
    covered = max(0, min(card["top"] + card["height"], face["top"] + face["height"]) - max(card["top"], face["top"]))
    harness.check("the caption stands in a band the face leaves almost free", _is_apart(card, face) or covered <= 0.25 * card["height"],
                  f"card {card}, face {face}")
    harness.check("the card stands inside the frame", card["left"] >= 0 and card["top"] >= 0
                  and card["left"] + card["width"] <= labelled["frame"]["width"] and card["top"] + card["height"] <= labelled["frame"]["height"], str(card))


TALL_SAFE_BOTTOM_PX = 420                                     # a Short's words stay this far above the frame's bottom (constitution rule 8)


def test_a_card_in_a_tall_frame_ends_above_the_phone_players_bottom_band_defect():
    # Defect: a singer Short's place card ("Brighton Beach, Brooklyn") stood at rows 1500 to 1650 of the 1920-row frame, in the
    # bottom 420 px a phone's player covers. Fix: in a tall frame the card's low band ends where the safe frame ends.
    event_list = [{"action": "light_up", "targets": []}, {"action": "focus", "targets": ["face"]}, {"action": "label", "targets": ["face"]}]
    labelled = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=[8.5])[0]
    card = labelled["card"]
    safe_bottom = labelled["frame"]["height"] - TALL_SAFE_BOTTOM_PX
    harness.check("the card ends above the safe frame's bottom", card["top"] + card["height"] <= safe_bottom,
                  f"card from row {card['top']:.0f} to {card['top'] + card['height']:.0f}, safe bottom {safe_bottom}")


def test_the_light_option_takes_spot_or_none_and_refuses_any_other_value():
    focus_events = [{"animation": 1, "action": "focus", "targets": ["face"]}]
    for light, is_taken in (("none", True), ("spot", True), ("dim", False)):
        report = ValidationReport(subject="spotlight_photo")
        web_template_contract_service.check_scene(template="spotlight_photo", scene_data={"src": "resource:photo.png", "spots": SPOT_LIST, "light": light},
                                                  events=focus_events, report=report)
        harness.check(f"the contract {'takes' if is_taken else 'refuses'} the light {light!r}", report.ok == is_taken,
                      str([finding.as_dict() for finding in report.findings]))
    _, report = _compile(photo_size=(2400, 3000), event_list=[{"action": "focus", "targets": ["face"]}], extra_data={"light": "none"})
    harness.check("a scene with the light none compiles", report.ok, str([finding.as_dict() for finding in report.findings]))


def test_with_the_light_none_the_camera_glides_through_the_photo_in_even_light_and_never_stands_still():
    # The owner wants a place's photo to feel like filmed footage: "image with zoom walking around it as if it's video", with no
    # dimming and no round light. With `light` `none` a focus only moves the camera; the slow push-in keeps it moving in between.
    # a place's photo: its boxes are parts of the place, never a face that already fills the frame (on such a portrait the page
    # never zooms in and the photo slowly draws back instead)
    place_spots = [{"id": "bridge", "x": 0.55, "y": 0.55, "w": 0.2, "h": 0.15}, {"id": "village", "x": 0.2, "y": 0.1, "w": 0.25, "h": 0.15}]
    event_list = [{"action": "focus", "targets": ["bridge"], "seconds": 2.5}, {"action": "focus", "targets": ["village"], "seconds": 2.5},
                  {"action": "wide", "targets": [], "seconds": 2.5}]
    time_list = [0.05 + 0.5 * step for step in range(19)]
    state_list = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=time_list,
                             extra_data={"light": "none", "spots": place_spots})
    if not all(state_list):
        harness.check("the page draws every moment", False, str(state_list)[:300])
        return
    harness.check("no moment dims the photo", all(state["dim"] == 0 for state in state_list), str([state["dim"] for state in state_list]))
    # the frame's middle, where the camera brings the box, is as bright as its corner: no round light (a box's own middle can lie
    # off screen once the camera has moved on to the next box)
    lit = [(state["time"], state["centreBrightness"], state["cornerBrightness"]) for state in state_list
           if abs(state["centreBrightness"] - state["cornerBrightness"]) > 6]
    harness.check("the frame's middle is as bright as its corner: no round light", lit == [], str(lit[:4]))
    uncovered = [state["time"] for state in state_list if not (state["photoRect"]["left"] <= 0 and state["photoRect"]["top"] <= 0
                 and state["photoRect"]["left"] + state["photoRect"]["width"] >= state["frame"]["width"]
                 and state["photoRect"]["top"] + state["photoRect"]["height"] >= state["frame"]["height"])]
    harness.check("the photo covers the frame at every moment", uncovered == [], str(uncovered))
    still = [(one["time"], other["time"]) for one, other in zip(state_list, state_list[2:])
             if one["photoRect"] == other["photoRect"] and one["scaleNow"] == other["scaleNow"]]
    harness.check("the camera never stands still for a second", still == [], str(still[:3]))
    harness.check("the camera moves closer at the focus", state_list[6]["scaleNow"] > state_list[0]["scaleNow"] * 1.05,
                  f"{state_list[0]['scaleNow']} then {state_list[6]['scaleNow']}")
    for state in state_list:
        harness.check(f"at {state['time']:.2f} s the photo is drawn at most 1.25 screen pixels per photo pixel",
                      state["scaleNow"] <= state["maxPixelSize"] * 1.06 + SCALE_TOLERANCE, str(state["scaleNow"]))


def test_a_focus_on_a_wide_low_part_shows_the_whole_part_defect():
    # Defect: in the Villa Epecuén Short the camera closed in on a name on a wall and cut its last letters off: the zoom was
    # measured by the part's height alone. Fix: the camera comes only as close as keeps the part's whole width in the frame.
    spot_list = [{"id": "sign", "x": 0.35, "y": 0.5, "w": 0.3, "h": 0.05}]
    event_list = [{"action": "focus", "targets": ["sign"], "seconds": 1.5}, {"action": "label", "targets": ["sign"]}]
    state_list = _read_pages(photo_size=(5120, 3840), event_list=event_list, time_list=[0.05, 2.5, 4.0, 5.9],
                             extra_data={"light": "none", "spots": spot_list})
    if not all(state_list):
        harness.check("the page draws every moment", False, str(state_list)[:300])
        return
    for state in state_list[1:]:
        rect = state["photoRect"]
        left = rect["left"] + spot_list[0]["x"] * rect["width"]
        right = left + spot_list[0]["w"] * rect["width"]
        harness.check(f"at {state['time']:.2f} s the part's whole width is in the frame", left >= 0 and right <= state["frame"]["width"],
                      f"{left:.0f} to {right:.0f} of {state['frame']['width']}")


def test_on_a_close_photo_the_camera_stays_while_the_light_moves_defect():
    # Defect: on a portrait that already filled the frame, a focus on the face still sent the camera toward it; the photo had
    # 2% of room, so the picture slid down for a quarter second and stopped dead. Fix: with the part whole in view, a close
    # photo's camera stays and only the light moves.
    event_list = [{"action": "light_up", "targets": []}, {"action": "focus", "targets": ["face"]}]
    time_list = [0.05, 3.3, 3.6, 4.0, 5.0]
    state_list = _read_pages(photo_size=(1080, 2000), event_list=event_list, time_list=time_list)
    if not all(state_list):
        harness.check("the page draws every moment", False, str(state_list)[:300])
        return
    moved = [(state["time"], state["photoRect"]["top"]) for state in state_list
             if abs(state["photoRect"]["top"] - state_list[0]["photoRect"]["top"]) > 1]
    harness.check("the photo does not slide: its place is the same at every moment", moved == [], str(moved))
    face_edge = [(state["time"], state["photoRect"]["top"]) for state in state_list if state["photoRect"]["top"] < 0]
    harness.check("and the photo is held inside the frame, never pulled up over the top edge", face_edge == [], str(face_edge[:3]))
    harness.check("the focus still lights the face", state_list[-1]["litSpot"] == "face", str(state_list[-1]["litSpot"]))


def test_a_portrait_much_taller_than_the_frame_shows_the_face_and_not_the_body_under_it_defect():
    # Defect: a portrait showed a man's chest with no head: his face fitted the frame, its room for the hair and the chin did not,
    # and a view that leaves the face out counted as good as one that shows it. Fix: that room is narrowed until the face is shown.
    face = {**SPOT_LIST[0], "x": 0.36, "y": 0.105, "w": 0.25, "h": 0.28}
    state_list = _read_pages(photo_size=(1080, 4270), event_list=[{"action": "light_up", "targets": []}], time_list=[0.5, 2.9],
                             extra_data={"spots": [face]})
    if not all(state_list):
        harness.check("the page draws every moment", False, str(state_list)[:300])
        return
    edge_list = [(round(state["photoRect"]["top"] + face["y"] * state["photoRect"]["height"]),
                  round(state["photoRect"]["top"] + (face["y"] + face["h"]) * state["photoRect"]["height"])) for state in state_list]
    harness.check("the face stands whole in the frame from the first moment to the last",
                  all(top >= 0 and bottom <= state_list[0]["frame"]["height"] for top, bottom in edge_list), str(edge_list))


def test_a_move_toward_a_part_at_the_edge_eases_over_its_whole_time_defect():
    # Defect: the camera eased toward a middle the photo's edge did not allow, hit the edge early and stopped dead. Fix: the
    # move's end is held inside the photo, so the whole move is eased.
    corner_spots = [{"id": "corner", "x": 0.0, "y": 0.0, "w": 0.2, "h": 0.1}]
    event_list = [{"action": "focus", "targets": ["corner"], "seconds": 2.5}]
    state_list = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=[1.5, 2.25],
                             extra_data={"light": "none", "spots": corner_spots})
    if not all(state_list):
        harness.check("the page draws every moment", False, str(state_list)[:300])
        return
    top_list = [state["photoRect"]["top"] for state in state_list]
    harness.check("the picture is still moving late in the move", abs(top_list[1] - top_list[0]) > 5, str(top_list))


def test_the_caption_card_stays_120_px_in_from_each_side_of_a_tall_frame_defect():
    # Defect: in a Short the caption card ("Santorini" in a place video's hook) began at x 98, inside the 120 px a phone's player
    # cuts off each side (constitution rule 8): its window's sides were 6 percent of the width. Fix: in a tall frame the window's
    # sides are the 120 px of the content area.
    event_list = [{"action": "light_up", "targets": []}, {"action": "focus", "targets": ["face"]}, {"action": "label", "targets": ["face"]}]
    (labelled,) = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=[8.5])
    if not labelled or not labelled["card"]:
        harness.check("the label's card shows", False, str(labelled)[:300])
        return
    words = labelled["cardWords"]
    harness.check(f"the card's words stand between x {TALL_SIDE_PX} and x {labelled['frame']['width'] - TALL_SIDE_PX}",
                  words["left"] >= TALL_SIDE_PX and words["right"] <= labelled["frame"]["width"] - TALL_SIDE_PX, str(words))


def test_a_long_note_stands_whole_inside_a_tall_frame_defect():
    # Defect: a Short's caption "Messages for River" ran past the right edge of the frame, its last letter cut off: the card kept every
    # note on one line of one size. Fix: a long note goes on over a second line, and one long word is set smaller until it fits.
    event_list = [{"action": "light_up", "targets": []}, {"action": "label", "targets": ["face"]}]
    for note in ("Messages for River", "Llanfairpwllgwyngyll", "San Francisco Bay Area, 2001"):
        spot_list = [{**SPOT_LIST[0], "note": note}]
        (labelled,) = _read_pages(photo_size=(2400, 3000), event_list=event_list, time_list=[5.5], extra_data={"spots": spot_list})
        words = labelled["cardWords"] if labelled and labelled["card"] else {"left": 0, "right": 0}
        harness.check(f"\"{note}\" stands inside the sides a phone cuts off",
                      words["left"] >= TALL_SIDE_PX and 0 < words["right"] <= page_probe.TALL[0] - TALL_SIDE_PX, str(words))


def test_a_small_photo_covers_the_frame_and_is_never_zoomed_past_what_covering_needs_defect():
    # Defect: a small photo was drawn smaller than the frame over a blurred copy of itself, a picture on top of a picture
    # (constitution rule 4). Fix: it covers the whole frame, and the camera's focus zooms no closer than covering needs.
    event_list = [{"action": "focus", "targets": ["face"]}, {"action": "wide", "targets": []}]
    photo_size = (700, 1100)
    cover_scale = max(1080 / photo_size[0], 1920 / photo_size[1])
    focused, wide = _read_pages(photo_size=photo_size, event_list=event_list, time_list=[2.5, 5.5])
    for name, state in (("focus", focused), ("wide", wide)):
        harness.check(f"at the {name} the small photo is drawn no larger than covering the frame and the slow push-in need",
                      state is not None and state["scaleNow"] <= max(state["maxPixelSize"], cover_scale) * 1.06 + SCALE_TOLERANCE,
                      str(state and state["scaleNow"]))
    harness.check("the wide shot lights no spot", wide["litSpot"] is None, str(wide["litSpot"]))


READ_CENTRE_COLOUR = """
const state = window.spotlightState;
const context = document.getElementById("photoCanvas").getContext("2d");
const [red, green, blue] = context.getImageData(Math.round(state.frame.width / 2), Math.round(state.frame.height / 2), 1, 1).data;
return {...state, red, green, blue};
"""


def _compile_photo_list(start_list: list[int]) -> tuple[dict | None, ValidationReport]:
    """Compile a `spotlight_photo` scene of three 3 second animations over two photos (a red one, then a blue one), the photos
    starting at the animations of `start_list`; the first animation lights up, the second focuses on the face, the third is wide."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 2000), color=(220, 30, 30)).save(folder / "red.png")
    Image.new(mode="RGB", size=(1200, 2000), color=(30, 30, 220)).save(folder / "blue.png")
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 4)]
    spec = {"template": "spotlight_photo", "header": "Portraits",
            "web_data": {"photos": [{"src": "resource:red.png", "from_animation": start_list[0]},
                                    {"src": "resource:blue.png", "from_animation": start_list[1]}], "spots": SPOT_LIST},
            "animations": [{"animation": 1, "events": [{"action": "light_up", "targets": []}]},
                           {"animation": 2, "events": [{"action": "focus", "targets": ["face"]}]},
                           {"animation": 3, "events": [{"action": "wide", "targets": []}]}]}
    plan = ScenePlanRequest(template="spotlight_photo", cast_dict={}, on_screen_dict={}, resource_dir=folder)

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                     {"slug": "s01-portraits", "duration": 9.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


def _compile_grey_photo(event_list: list[list[dict]]) -> tuple[dict | None, ValidationReport]:
    """Compile a scene of a blue photo with an orange thing over all of it, then a red photo with none, one list of events for each
    of its three animations of 3 seconds; the red photo starts at the third."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 2000), color=(30, 30, 220)).save(folder / "blue.png")
    Image.new(mode="RGBA", size=(1200, 2000), color=(255, 96, 26, 255)).save(folder / "thing.png")
    Image.new(mode="RGB", size=(1200, 2000), color=(220, 30, 30)).save(folder / "red.png")
    spec = {"template": "spotlight_photo", "header": "Thing",
            "web_data": {"photos": [{"src": "resource:blue.png", "thing": "resource:thing.png", "from_animation": 1}, {"src": "resource:red.png", "from_animation": 3}],
                         "light": "none"},
            "animations": [{"animation": number, "events": events} for number, events in enumerate(event_list, start=1)]}
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 4)]
    plan = ScenePlanRequest(template="spotlight_photo", cast_dict={}, on_screen_dict={}, resource_dir=folder)

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), {"slug": "s01-thing", "duration": 9.6, "animations": animation_list},
                                                     page_probe.TALL, 15, plan)


COLOUR_EVENT = {"action": "colour_thing", "targets": []}
NATURAL_EVENT = {"action": "natural_colours", "targets": []}


def test_a_grey_photo_s_thing_takes_its_colour_on_its_own_photo_or_the_scene_is_refused():
    for name, event_list, is_refused in (("coloured on its photo", [[COLOUR_EVENT], [NATURAL_EVENT], []], False),
                                         ("never coloured", [[NATURAL_EVENT], [], []], True),
                                         ("a colour on the photo with no thing", [[COLOUR_EVENT], [], [NATURAL_EVENT]], True)):
        _, report = _compile_grey_photo(event_list=event_list)
        code_list = [finding.code for finding in report.findings]
        harness.check(f"{name}: {'refused' if is_refused else 'passes'}", code_list == (["PHOTO_COLOUR"] if is_refused else []), str(code_list))


def test_the_photo_is_grey_then_its_thing_is_orange_then_it_has_its_own_colours():
    timeline, _ = _compile_grey_photo(event_list=[[{**COLOUR_EVENT, "at": 0.4}], [NATURAL_EVENT], []])
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = {**page_probe.theme.STYLES[page_probe.STYLE_NAME], "NAME": page_probe.STYLE_NAME, "HEADER": page_probe.theme.find_header_colour()}
    grey, coloured, natural = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                                 "expression": f"async () => {{{READ_CENTRE_COLOUR}}}"} for time in (0.6, 2.8, 5.5)])
    harness.check("at first the blue photo is grey", abs(grey["red"] - grey["blue"]) <= 2, f"{grey['red']} {grey['blue']}")
    harness.check("then its thing is orange", coloured["red"] > 240 and coloured["blue"] < 60, f"{coloured['red']} {coloured['blue']}")
    harness.check("then the photo is blue again", natural["blue"] > 200 and natural["red"] < 60, f"{natural['red']} {natural['blue']}")


def test_several_photos_come_up_one_after_another_each_filling_the_frame_and_moving():
    # The owner, of a person's four newest photos: "You can use all of them in animated way". A spotlight scene of `photos` shows
    # each from its animation, the next coming up over the one before, each filling the frame with its own camera.
    timeline, report = _compile_photo_list(start_list=[1, 2])
    harness.check("a scene of two photos compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    first, crossing, second, closing = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                                          "expression": f"async () => {{{READ_CENTRE_COLOUR}}}"} for time in (2.0, 3.3, 4.5, 8.8)])
    harness.check("the first photo is on screen in the first animation", first["photoNumber"] == 1 and first["red"] > first["blue"], str(first))
    harness.check("the second photo comes up over the first in a crossfade", 0 < crossing["crossShare"] < 1, str(crossing["crossShare"]))
    harness.check("the second photo is on screen in its own animation", second["photoNumber"] == 2 and second["blue"] > second["red"], str(second))
    for name, state in (("second", second), ("closing", closing)):
        rect = state["photoRect"]
        harness.check(f"the {name} photo covers the frame", rect["left"] <= 0 and rect["top"] <= 0 and rect["left"] + rect["width"] >= state["frame"]["width"]
                      and rect["top"] + rect["height"] >= state["frame"]["height"], str(rect))
    harness.check("the camera moves on the second photo (focus, then wide)", second["scaleNow"] != closing["scaleNow"], f"{second['scaleNow']} {closing['scaleNow']}")


def test_a_label_on_the_photos_face_is_refused_and_one_clear_of_it_is_not_defect():
    # Defect: a person's name was written across their face, by the label in the top left corner and by the caption card in a
    # band of the frame, and the build's check knew nothing of faces. Fix: the page gives the check the faces on the screen, and
    # the caption card is one of the texts the check reads.
    high_face, low_face = {"x": 0.1, "y": 0.02, "w": 0.8, "h": 0.5}, {"x": 0.1, "y": 0.5, "w": 0.8, "h": 0.45}
    spot = {"id": "face", "x": 0.1, "y": 0.05, "w": 0.3, "h": 0.2, "note": "John Woo"}
    for name, place_dict, face_list, is_refused in (("the corner label on the face", {"place": "top_left"}, [high_face], True),
                                                    ("the caption card with a face in both bands", {}, [high_face, low_face], True),
                                                    ("the caption card under the face", {}, [high_face], False)):
        codes = _find_label_codes(name=name, spot=spot, face_list=face_list, place_dict=place_dict)
        harness.check(f"{name}: {'refused' if is_refused else 'passes'}", ("TEXT_ON_FACE" in codes) is is_refused, str(codes))


def _find_label_codes(name: str,
                      spot: dict,
                      face_list: list[dict],
                      place_dict: dict) -> list[str]:
    """Give me the codes of what the build's check finds on a scene that labels `spot` on a photo with the faces of `face_list`."""

    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = {**page_probe.theme.STYLES[page_probe.STYLE_NAME], "NAME": page_probe.STYLE_NAME, "HEADER": page_probe.theme.find_header_colour()}
    timeline, report = _compile(photo_size=(2160, 3840), event_list=[{"action": "label", "targets": [spot["id"]], **place_dict}],
                                extra_data={"spots": [spot]})
    harness.check(f"{name}: the scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    timeline["data"]["photo_faces"] = [{"src": timeline["data"]["src"], "faces": face_list}]
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)

    return [finding.code for finding in page_probe.find_scene_check_findings(timeline=placed, style=look)]


def test_a_caption_goes_to_the_band_with_no_face_defect():
    # Defect: "The last premiere, 2011" stood on an actor's forehead. The label's part was his jacket, low in the photo, so the
    # caption took the high band, where his face was, while no face stood in the low band. Fix: the caption takes the band where it
    # covers the least of any face, and only when both are even the band the part covers less.
    jacket = {"id": "jacket", "x": 0.05, "y": 0.45, "w": 0.6, "h": 0.4, "note": "The last premiere, 2011"}
    actor_face, other_face = {"x": 0.38, "y": 0.1, "w": 0.35, "h": 0.28}, {"x": 0.73, "y": 0.35, "w": 0.19, "h": 0.15}
    low_face = {"x": 0.1, "y": 0.5, "w": 0.8, "h": 0.45}
    head = {**jacket, "y": 0.05, "h": 0.2}
    for name, spot, face_list in (("a part low in the photo under a face", jacket, [actor_face, other_face]),
                                  ("a part high in the photo over a low face", head, [low_face])):
        codes = _find_label_codes(name=name, spot=spot, face_list=face_list, place_dict={})
        harness.check(f"{name}: the caption stands on no face", "TEXT_ON_FACE" not in codes, str(codes))


def test_a_long_name_under_a_big_face_is_set_smaller_until_it_leaves_the_chin_defect():
    # Defect: "Kiefer Sutherland" broke onto two large lines, stood on the man's chin, and the build refused it only at the drawing.
    # Fix: a name that covers a face is set smaller until it stands clear of it; one that covers none keeps its full size.
    spot = {"id": "man", "x": 0.1, "y": 0.15, "w": 0.8, "h": 0.51, "note": "Kiefer Sutherland"}
    big_face = {"x": 0.1, "y": 0.15, "w": 0.8, "h": 0.51}
    codes = _find_label_codes(name="a long name under a big face", spot=spot, face_list=[big_face], place_dict={})
    harness.check("a long name under a big face stands on no face", "TEXT_ON_FACE" not in codes, str(codes))
    (clear,) = _read_pages(photo_size=(2160, 3840), event_list=[{"action": "label", "targets": ["man"]}], time_list=[2.5], extra_data={"spots": [spot]})
    harness.check("the same name with no face under it keeps its full size", clear["cardWordPx"] == FULL_WORD_PX, str(clear["cardWordPx"]))


def test_a_label_shows_the_tails_of_its_letters_whole_defect():
    # Defect: the label "The emperor Charlemagne" stood on a photo with the tail of its "g" cut off, since the mask its words rise out
    # of ended at the letters' foot. Fix: the mask goes on below the last line, as far as the letters' tails reach.
    spot = {"id": "emperor", "x": 0.1, "y": 0.6, "w": 0.8, "h": 0.3, "note": "The emperor Charlemagne"}
    (labelled,) = _read_pages(photo_size=(2160, 3840), event_list=[{"action": "label", "targets": ["emperor"]}], time_list=[2.5], extra_data={"spots": [spot]})
    harness.check("the label holds one large line", len(labelled["cardTailRoomList"]) == 1, str(labelled["cardTailRoomList"]))
    harness.check("the label's mask ends below the letters' tails", min(labelled["cardTailRoomList"]) >= 0, str(labelled["cardTailRoomList"]))


def test_photos_that_do_not_start_at_rising_animations_are_refused():
    _, report = _compile_photo_list(start_list=[1, 1])
    harness.check("two photos at one animation are refused", any(finding.code == "BRUSH_PHOTO_START" for finding in report.findings),
                  str([finding.as_dict() for finding in report.findings]))
