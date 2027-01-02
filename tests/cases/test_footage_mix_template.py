"""The `footage_mix` web template: its contract and example hold together, every tool list knows it, and each rule of the contract
refuses a scene by name (a clip that is no .mp4, a field of the other kind, a cut of a photo, a stretch with no `clip_end`, a change
of the screen before anything is shown). On the page, in a tall and a wide frame: every clip and photo fills the whole frame, no
moment is black and no change is a hard cut, an insert gives the screen back to the running clip at the second it has reached, a
stretched clip lasts its seconds, a photo never stands still, the words stay where a Short shows them, and the build's scene
check finds nothing. The page cases open a browser, so the unit run stops them as integration cases: `--integration` runs them."""

import copy

import pydantic

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.WEB_TEMPLATES_DIR / "footage_mix.html"
CLIP = "sample:footage-clip.mp4"              # 1920 x 1080, 7 s long: real footage's size, which fills a tall frame sharp
TALL_PHOTO = "sample:example-space-place.jpg"  # 1620 x 2880
WIDE_PHOTO = "sample:example-space-region.jpg" # 2700 x 4800
TALL_SAFE_BOX = (120, 120, 960, 1500)         # where a Short's words stay: 120 px from the sides, rows 120 to 1500 (every text here
                                              # is the place tag, which constitution rule 8 lets stand above row 240)
MIN_WORD_PX = 34
SAMPLE_SECONDS = 0.05
COVER_TOLERANCE_PX = 1
SECOND_TOLERANCE = 0.08                       # a clip's second may differ from the expected one by this much (a frame and rounding)
STILL_GAP_SECONDS = 1.0                       # a photo's picture changes within every second
BASE_FOOTAGE = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 0},
                {"id": "photo-b", "kind": "photo", "src": TALL_PHOTO, "move": "push_in",
                 "boxes": [{"id": "middle", "x": 0.4, "y": 0.4, "w": 0.2, "h": 0.15}]},
                {"id": "clip-c", "kind": "clip", "src": CLIP, "clip_start": 2.5}]
READ_SCRIPT = """
  const end = %(end)s;
  const states = [];
  for (let time = 0.02; time < end; time += %(step)s) {
    await window.D2V.seek(time);
    states.push(JSON.parse(JSON.stringify(window.footageMixState)));
  }
  const words = [];
  for (const time of %(word_times)s) {
    await window.D2V.seek(time);
    words.push({time, texts: window.D2V.measureLayout().texts});
  }
  return {states, words};
"""


def _build_spec(footage: list[dict],
                animation_list: list[list[dict]],
                texts: list[dict] | None = None) -> dict:
    data = {"footage": footage, **({"texts": texts} if texts else {})}

    return {"template": "footage_mix", "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(animation_list, start=1)]}


def _compile(spec: dict,
             seconds_list: list[float],
             frame: tuple[int, int] = page_probe.TALL) -> tuple[dict | None, ValidationReport]:
    """Compile `spec` through the program's own step, its animations lasting `seconds_list`."""

    animation_list = []
    start = 0.0
    for number, seconds in enumerate(seconds_list, start=1):
        animation_list.append({"index": number, "start": start, "end": start + seconds})
        start += seconds

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), {"slug": "s01-footage", "duration": start, "animations": animation_list},
                                                     frame, 15, None)


def _find_codes(spec: dict,
                seconds_list: list[float]) -> list[str]:
    _, report = _compile(spec=spec, seconds_list=seconds_list)

    return [finding.code for finding in report.findings]


def _build_look() -> dict:
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return look


def _read_page(spec: dict,
               seconds_list: list[float],
               frame: tuple[int, int] = page_probe.TALL,
               word_times: list[float] | None = None,
               face_list: list[dict] | None = None) -> dict:
    """Open the scene's page and give me the page's answer: its state every SAMPLE_SECONDS and the words at `word_times` under
    `value`, or its refusal under `error`; `face_list` is handed to the page as the faces found on the first photo."""

    timeline, report = _compile(spec=spec, seconds_list=seconds_list, frame=frame)
    harness.check("the footage scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    if face_list:
        # the faces as the program's face search hands them to the page (a sample picture holds none it could find)
        first_photo = next(item for item in timeline["data"]["footage"] if item["kind"] == "photo")
        timeline["data"]["photo_faces"] = [{"src": first_photo["src"], "faces": face_list}]
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    script = READ_SCRIPT % {"end": sum(seconds_list) - 0.02, "step": SAMPLE_SECONDS, "word_times": word_times or []}
    (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": _build_look(), "seek": 0.0,
                                           "expression": f"async () => {{{script}}}"}])

    return result


# ---- the contract, the lists and each refusal (unit cases) -------------------------------------------------------------

def test_the_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["footage_mix"]
    report = ValidationReport(subject="footage_mix")
    web_template_contract_service.check_scene(template="footage_mix", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    web_template_contract_service.check_footage_mix(scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract and the footage rules", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the actions are show, insert, cut, stretch, focus, the two of the colour and text",
                  sorted(contract.actions) == ["colour_thing", "cut", "focus", "insert", "natural_colours", "show", "stretch", "text"],
                  str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action", all(f'"{action}"' in page_text for action in contract.actions), str(contract.actions))
    harness.check("the page moves a photo with the shared camera of spotlight_photo",
                  "photo_camera_kit.js" in page_text and "photo_camera_kit.js" in (config.WEB_TEMPLATES_DIR / "spotlight_photo.html").read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("footage_mix is the home of one use case", "footage_mix" not in tool_index_service.find_tools_without_home(use_case_list)
                  and "footage_mix" not in str(tool_index_service.find_tools_with_two_homes(use_case_list)))
    harness.check("footage_mix is offered in a tall video", "footage_mix" in config.settings.render.tall_templates)
    harness.check("the tool index names footage_mix", "- `footage_mix`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))
    harness.check("a clip is a recording: the compile lets it play here", "footage_mix" in web_template_contract_service.list_recording_templates())


def test_a_scene_of_a_clip_a_photo_and_a_clip_compiles_with_its_change_and_cut_settings():
    spec = _build_spec(footage=BASE_FOOTAGE, animation_list=[[{"action": "show", "targets": ["clip-a"]}],
                                                             [{"action": "show", "targets": ["photo-b"], "how": "slide"}],
                                                             [{"action": "show", "targets": ["clip-c"], "how": "zoom_through"},
                                                              {"action": "cut", "targets": ["clip-c"], "jump_to": 1.0, "at": 0.5}]])
    timeline, report = _compile(spec=spec, seconds_list=[3, 4, 4])
    harness.check("the scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    if timeline is None:
        return
    event_list = timeline["events"]
    harness.check("a show keeps its `how`", [event.get("how") for event in event_list if event["action"] == "show"] == [None, "slide", "zoom_through"],
                  str(event_list))
    harness.check("a cut keeps its `jump_to`", [event.get("jump_to") for event in event_list if event["action"] == "cut"] == [1.0], str(event_list))


def test_a_change_named_another_way_than_fade_slide_or_zoom_through_is_refused():
    spec = _build_spec(footage=BASE_FOOTAGE, animation_list=[[{"action": "show", "targets": ["clip-a"], "how": "wipe"}]])
    try:
        VisualSpec.model_validate(spec)
        is_refused = False
    except pydantic.ValidationError:
        is_refused = True
    harness.check("a `how` of wipe is refused", is_refused)


def _with_item(number: int,
               **fields: object) -> list[dict]:
    footage = copy.deepcopy(BASE_FOOTAGE)
    footage[number].update(fields)

    return footage


def test_each_item_that_does_not_fit_its_kind_is_refused_by_name():
    show_all = [[{"action": "show", "targets": ["clip-a"]}], [{"action": "show", "targets": ["photo-b"]}], [{"action": "show", "targets": ["clip-c"]}]]
    for name, footage, code in (("a clip with a camera move", _with_item(0, move="push_in"), "FOOTAGE_FIELD"),
                                ("a photo with a start second", _with_item(1, clip_start=2), "FOOTAGE_FIELD"),
                                ("a clip that is a picture", _with_item(0, src=TALL_PHOTO), "FOOTAGE_SOURCE"),
                                ("a photo that is a clip", _with_item(1, src=CLIP, boxes=[]), "FOOTAGE_SOURCE"),
                                ("a clip that ends before it starts", _with_item(2, clip_end=2.0), "FOOTAGE_CLIP_END"),
                                ("a clip played under 0.4 times its speed", _with_item(0, speed=0.3), "SPEC_SCHEMA")):
        code_list = _find_codes(spec=_build_spec(footage=footage, animation_list=show_all), seconds_list=[3, 3, 3])
        harness.check(f"{name} is refused with {code}", code in code_list, str(code_list))


def test_a_clip_whose_parts_to_go_to_were_all_removed_is_drawn_defect():
    # Defect: in the Studio, adding a part to a clip and removing it again left the scene refused for good ("has boxes, which only a photo has").
    # Fix: an empty list of boxes counts as no boxes; a clip with a box in the list is still refused.
    show_all = [[{"action": "show", "targets": ["clip-a"]}], [{"action": "show", "targets": ["photo-b"]}], [{"action": "show", "targets": ["clip-c"]}]]
    emptied_code_list = _find_codes(spec=_build_spec(footage=_with_item(0, boxes=[]), animation_list=show_all), seconds_list=[3, 3, 3])
    harness.check("a clip with an empty list of boxes is not refused", emptied_code_list == [], str(emptied_code_list))
    boxed_clip = _with_item(0, boxes=[{"id": "corner", "x": 0.1, "y": 0.1, "w": 0.2, "h": 0.2}])
    boxed_code_list = _find_codes(spec=_build_spec(footage=boxed_clip, animation_list=show_all), seconds_list=[3, 3, 3])
    harness.check("a clip with a box is refused", "FOOTAGE_FIELD" in boxed_code_list, str(boxed_code_list))


def test_a_cut_of_a_clip_that_is_not_on_the_screen_is_refused_before_the_voice_defect():
    # Defect: an Arabic version that left out the sentence which showed a clip kept the cut of that clip, and the drawing failed
    # minutes after the voice with "a cut moves the clip on the screen, and another is on the screen then". Fix: the contract
    # check, which runs before the voice, refuses a cut of any clip but the one the last `show` put on the screen.
    cut_c = {"action": "cut", "targets": ["clip-c"], "jump_to": 1.0}
    for name, events, is_refused in (("a cut while another clip is shown", [{"action": "show", "targets": ["clip-a"]}, cut_c], True),
                                     ("a cut of a clip that was never shown", [cut_c], True),
                                     ("a cut of the clip just shown", [{"action": "show", "targets": ["clip-c"]}, cut_c], False)):
        code_list = _find_codes(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=[events]), seconds_list=[4])
        harness.check(f"{name} {'is refused' if is_refused else 'passes'}", ("FOOTAGE_EVENT" in code_list) == is_refused, str(code_list))


def test_each_event_that_breaks_the_footage_rules_is_refused_by_name():
    show_a = {"action": "show", "targets": ["clip-a"]}
    for name, footage, events in (
            ("a change before anything is shown", BASE_FOOTAGE, [{"action": "insert", "targets": ["photo-b"]}]),
            ("a cut of a photo", BASE_FOOTAGE, [{"action": "show", "targets": ["photo-b"]}, {"action": "cut", "targets": ["photo-b"], "jump_to": 1}]),
            ("a cut with no second", BASE_FOOTAGE, [show_a, {"action": "cut", "targets": ["clip-a"]}]),
            ("a cut past the clip's end", _with_item(0, clip_end=3), [show_a, {"action": "cut", "targets": ["clip-a"], "jump_to": 3.5}]),
            ("a stretch of a clip with no clip_end", BASE_FOOTAGE, [show_a, {"action": "stretch", "targets": ["clip-a"], "seconds": 4}]),
            ("a focus on an item that is no box", BASE_FOOTAGE, [show_a, {"action": "focus", "targets": ["clip-c"]}]),
            ("a show of two items at once", BASE_FOOTAGE, [{"action": "show", "targets": ["clip-a", "clip-c"]}])):
        code_list = _find_codes(spec=_build_spec(footage=footage, animation_list=[events]), seconds_list=[4])
        harness.check(f"{name} is refused with FOOTAGE_EVENT", "FOOTAGE_EVENT" in code_list, str(code_list))


def test_an_event_naming_no_item_box_or_text_of_the_scene_is_refused():
    code_list = _find_codes(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=[[{"action": "show", "targets": ["clip-x"]}]]), seconds_list=[3])
    harness.check("a show of an unknown item is refused", "EVENT_TARGET_UNKNOWN" in code_list, str(code_list))


def test_words_that_stay_until_an_item_that_never_comes_are_refused_before_the_voice():
    event_list = [[{"action": "show", "targets": ["clip-a"]}, {"action": "text", "targets": ["sign"], "at": 0.3}],
                  [{"action": "show", "targets": ["photo-b"]}],
                  [{"action": "show", "targets": ["clip-c"]}]]
    for until, is_refused in (("clip-c", False), ("end", False), ("clip-a", True), ("clip-x", True)):
        code_list = _find_codes(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=event_list, texts=[{"id": "sign", "text": "Imagined", "until": until}]),
                                seconds_list=[3, 3, 3])
        harness.check(f"words until {until} {'are refused' if is_refused else 'pass'}", code_list == (["FOOTAGE_TEXT"] if is_refused else []), str(code_list))


def test_a_grey_photo_s_one_thing_takes_its_colour_or_the_scene_is_refused():
    show_b = {"action": "show", "targets": ["photo-b"]}
    colour_b = {"action": "colour_thing", "targets": ["photo-b"], "at": 0.3}
    with_thing = _with_item(1, thing=TALL_PHOTO)
    for name, footage, events, expected_list in (
            ("a thing that takes its colour", with_thing, [show_b, colour_b], []),
            ("a thing that never takes its colour", with_thing, [show_b], ["FOOTAGE_COLOUR"]),
            ("a colour for a photo with no thing", BASE_FOOTAGE, [show_b, colour_b], ["FOOTAGE_COLOUR"]),
            ("a thing on a clip", _with_item(0, thing=TALL_PHOTO), [{"action": "show", "targets": ["clip-a"]}, {**colour_b, "targets": ["clip-a"]}],
             ["FOOTAGE_FIELD"])):
        code_list = _find_codes(spec=_build_spec(footage=footage, animation_list=[events]), seconds_list=[4])
        harness.check(f"{name}: {expected_list or 'passes'}", code_list == expected_list, str(code_list))


# ---- the page (integration cases) --------------------------------------------------------------------------------------

def test_the_page_brings_the_thing_s_colour_in_then_the_photo_s_own_colours_back():
    footage = [{"id": "photo-b", "kind": "photo", "src": TALL_PHOTO, "thing": TALL_PHOTO}]
    animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "colour_thing", "targets": ["photo-b"]}],
                      [{"action": "natural_colours", "targets": ["photo-b"]}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2, 2, 2])
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    share_dict = {round(state["time"], 2): (state["layers"][0]["rect"]["thingShare"], state["layers"][0]["rect"]["naturalShare"])
                  for state in result["value"]["states"]}
    harness.check("the photo starts in grey with nothing in colour", share_dict[0.02] == (0, 0), str(share_dict[0.02]))
    harness.check("the thing has its colour before the photo has its own", share_dict[3.52] == (1, 0), str(share_dict[3.52]))
    harness.check("at the end the whole photo has its natural colours", share_dict[5.92] == (1, 1), str(share_dict[5.92]))


MIX_SECONDS = [3, 4, 4]
MIX_ANIMATIONS = [[{"action": "show", "targets": ["clip-a"]}],
                  [{"action": "show", "targets": ["photo-b"]}, {"action": "text", "targets": ["year"], "at": 0.2}],
                  [{"action": "show", "targets": ["clip-c"], "how": "slide"}]]
MIX_TEXTS = [{"id": "year", "text": "From above, 2016", "place": "bottom"}]


def _is_covering(rect: dict,
                 place: dict) -> bool:
    return (rect["left"] <= COVER_TOLERANCE_PX and rect["top"] <= COVER_TOLERANCE_PX
            and rect["left"] + rect["width"] >= place["width"] - COVER_TOLERANCE_PX and rect["top"] + rect["height"] >= place["height"] - COVER_TOLERANCE_PX)


def _is_screen_full(state: dict) -> bool:
    """Say whether the place is covered at this moment: by a layer fully shown and in place, or by two sliding layers that meet."""

    layer_list = state["layers"]
    if any(layer["opacity"] >= 0.999 and abs(layer["offsetX"]) < 0.5 and layer["scale"] >= 1 for layer in layer_list):
        return True
    sliding = [layer for layer in layer_list if layer["opacity"] >= 0.999]

    return len(sliding) == 2 and abs(abs(sliding[0]["offsetX"] - sliding[1]["offsetX"]) - state["place"]["width"]) < 1


def test_every_item_fills_the_place_and_no_moment_is_black_tall_and_wide():
    for frame_name, frame, photo in (("tall", page_probe.TALL, TALL_PHOTO), ("wide", page_probe.WIDE, WIDE_PHOTO)):
        footage = _with_item(1, src=photo)
        result = _read_page(spec=_build_spec(footage=footage, animation_list=MIX_ANIMATIONS, texts=MIX_TEXTS), seconds_list=MIX_SECONDS, frame=frame)
        if "value" not in result:
            harness.check(f"{frame_name}: the page draws the scene", False, str(result.get("error"))[:600])
            continue
        state_list = result["value"]["states"]
        place = state_list[0]["place"]
        uncovered = [(round(state["time"], 2), layer["id"]) for state in state_list for layer in state["layers"] if not _is_covering(layer["rect"], place)]
        harness.check(f"{frame_name}: every clip and photo covers the whole place", uncovered == [], str(uncovered[:4]))
        black = [round(state["time"], 2) for state in state_list if not _is_screen_full(state)]
        harness.check(f"{frame_name}: no moment leaves the place uncovered (never black)", black == [], str(black[:6]))
        enlarged = sorted({(layer["id"], round(layer["enlargement"], 2)) for state in state_list for layer in state["layers"] if layer["enlargement"] > 2.001})
        harness.check(f"{frame_name}: nothing is enlarged more than 2 times", enlarged == [], str(enlarged))
        shown_order = []
        for state in state_list:
            if not shown_order or shown_order[-1] != state["shot"]["id"]:
                shown_order.append(state["shot"]["id"])
        harness.check(f"{frame_name}: the items take the screen in the order of their words", shown_order == ["clip-a", "photo-b", "clip-c"], str(shown_order))


def test_a_short_s_clips_and_photos_fill_the_whole_frame_with_no_black_strip_under_them_defect():
    # Defect: in a Short every clip and photo stopped above the burnt captions' strip, so a black strip 246 px high lay under each
    # picture behind the subtitles (constitution rule 4). Fix: the film's place is the whole frame, and the captions lie over it.
    result = _read_page(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=MIX_ANIMATIONS, texts=MIX_TEXTS), seconds_list=MIX_SECONDS,
                        frame=page_probe.TALL)
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    state_list = result["value"]["states"]
    place = state_list[0]["place"]
    harness.check("the film's place is the whole tall frame, 1080 x 1920 from its top left corner",
                  (place["left"], place["top"], place["width"], place["height"]) == (0, 0, 1080, 1920), str(place))
    uncovered = [(round(state["time"], 2), layer["id"]) for state in state_list for layer in state["layers"] if not _is_covering(layer["rect"], place)]
    harness.check("every clip and photo covers the whole frame down to its bottom row", uncovered == [], str(uncovered[:4]))


def test_a_clip_of_720_lines_fills_a_tall_frame_defect():
    # Defect: a place whose only free film is 1280 x 720 got no clip at all in a Short, since filling 1080 x 1920 enlarges it 2.67
    # times and the page refused more than 2. Fix: a clip may be enlarged 2.7 times, since its motion hides the softness a still
    # photo shows; a clip of fewer lines is still refused, and a photo keeps its limit of 2.
    show_clip = [[{"action": "show", "targets": ["clip-a"]}]]
    film_720 = _with_item(0, crop={"x": 0, "y": 0, "width": 1, "height": 720 / 1080})[:1]
    result = _read_page(spec=_build_spec(footage=film_720, animation_list=show_clip), seconds_list=[2])
    if "value" in result:
        enlargement_set = {round(layer["enlargement"], 2) for state in result["value"]["states"] for layer in state["layers"]}
        harness.check("720 lines of a clip fill the tall frame, enlarged 2.67 times", enlargement_set == {2.67}, str(enlargement_set))
    else:
        harness.check("the page draws a clip of 720 lines", False, str(result.get("error"))[:600])
    film_648 = _with_item(0, crop={"x": 0, "y": 0, "width": 1, "height": 648 / 1080})[:1]
    error = str(_read_page(spec=_build_spec(footage=film_648, animation_list=show_clip), seconds_list=[2]).get("error", ""))
    harness.check("648 lines of a clip are refused with the clip's own limit", "2.96 times" in error and "at most 2.7" in error, error[:300])


SMALL_FILM_CROP = {"x": 0.3, "y": 0.3, "width": 0.25, "height": 1 / 3}   # 480 x 360 of the sample clip: an old film's size


def test_a_film_of_360_lines_is_shown_whole_on_a_strip_tall_and_wide_defect():
    # Defect: the only free film of a woman filmed in 1929 is 480 x 360, and no tool could show it silent under the narrator: this one
    # refused it as too small to fill the screen. Fix: `as` film_strip shows it whole in the lit frame of a strip of film.
    show_clip = [[{"action": "show", "targets": ["clip-a"]}]]
    for frame_name, frame in (("tall", page_probe.TALL), ("wide", page_probe.WIDE)):
        small_film = _with_item(0, crop=SMALL_FILM_CROP)[:1]
        error = str(_read_page(spec=_build_spec(footage=small_film, animation_list=show_clip), seconds_list=[2], frame=frame).get("error", ""))
        harness.check(f"{frame_name}: filling the screen with it is still refused", "at most 2.7" in error, error[:300])

        strip_film = _with_item(0, crop=SMALL_FILM_CROP, **{"as": "film_strip"})[:1]
        result = _read_page(spec=_build_spec(footage=strip_film, animation_list=show_clip), seconds_list=[2], frame=frame)
        harness.check(f"{frame_name}: the page draws it on a strip", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        last = result["value"]["states"][-1]
        layer, rect = last["layers"][0], last["layers"][0]["rect"]
        harness.check(f"{frame_name}: the film is enlarged less than 2.7 times", layer["enlargement"] < 2.7, str(layer["enlargement"]))
        harness.check(f"{frame_name}: the lit frame keeps the film's own shape", abs(rect["width"] / rect["height"] - 480 / 360) < 0.01, str(rect))
        middle = (rect["left"] + rect["width"] / 2, rect["top"] + rect["height"] / 2)
        harness.check(f"{frame_name}: it rests in the middle of the screen", abs(middle[0] - frame[0] / 2) < 1 and abs(middle[1] - frame[1] / 2) < 1, str(middle))


def test_words_over_a_strip_stand_inside_its_lit_frame_defect():
    # Defect: the name over an old film on its strip lay across the film's holes and on the forehead of the dimmed frame below.
    # Fix: over a strip, words stand inside the lit frame, low or high as their `place` says.
    strip_film = _with_item(0, crop=SMALL_FILM_CROP, **{"as": "film_strip"})[:1]
    show_words = [[{"action": "show", "targets": ["clip-a"]}, {"action": "text", "targets": ["name"]}]]
    for frame_name, frame in (("tall", page_probe.TALL), ("wide", page_probe.WIDE)):
        for place in ("bottom", "top", "top_left"):
            spec = _build_spec(footage=strip_film, animation_list=show_words, texts=[{"id": "name", "text": "Anna Berg", "place": place}])
            result = _read_page(spec=spec, seconds_list=[3], frame=frame)
            harness.check(f"{frame_name}, {place}: the page draws the words", "value" in result, str(result.get("error"))[:600])
            if "value" not in result:
                continue
            last = result["value"]["states"][-1]
            rect, box = last["layers"][0]["rect"], last["tags"][0]["box"]
            is_inside = (rect["left"] <= box["left"] and box["left"] + box["width"] <= rect["left"] + rect["width"]
                         and rect["top"] <= box["top"] and box["top"] + box["height"] <= rect["top"] + rect["height"])
            harness.check(f"{frame_name}, {place}: the words stand inside the lit frame", is_inside, f"{box} in {rect}")
            is_low = box["top"] > rect["top"] + rect["height"] / 2
            harness.check(f"{frame_name}, {place}: they stand low only when asked to", is_low == (place == "bottom"), f"{box} in {rect}")


def test_only_a_clip_is_shown_on_a_strip():
    code_list = _find_codes(spec=_build_spec(footage=_with_item(1, **{"as": "film_strip"}), animation_list=[[{"action": "show", "targets": ["photo-b"]}]]),
                            seconds_list=[3])
    harness.check("a photo on a strip is refused", "FOOTAGE_FIELD" in code_list, str(code_list))


def test_the_builds_scene_check_finds_nothing_on_a_strip():
    strip_film = [*_with_item(0, crop=SMALL_FILM_CROP, **{"as": "film_strip"})[:1], BASE_FOOTAGE[1]]
    timeline, report = _compile(spec=_build_spec(footage=strip_film, animation_list=MIX_ANIMATIONS[:2], texts=MIX_TEXTS), seconds_list=MIX_SECONDS[:2])
    harness.check("the scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    findings = page_probe.find_scene_check_findings(timeline=placed, style=_build_look())
    harness.check("the build's scene check finds nothing", findings == [], str([finding.as_dict() for finding in findings])[:900])


def test_every_change_crosses_over_and_is_never_a_hard_cut():
    result = _read_page(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=MIX_ANIMATIONS, texts=MIX_TEXTS), seconds_list=MIX_SECONDS)
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    state_list = result["value"]["states"]
    change_list = [(before["shot"]["id"], after["shot"]["id"], after["time"]) for before, after in zip(state_list, state_list[1:])
                   if before["shot"]["id"] != after["shot"]["id"]]
    harness.check("the scene has its two changes", len(change_list) == 2, str(change_list))
    for _, new_id, at in change_list:
        crossing = [state for state in state_list if at - 0.01 <= state["time"] <= at + 0.5 and len(state["layers"]) == 2]
        harness.check(f"the change to {new_id} shows the old and the new item together for a moment", len(crossing) >= 3, str(len(crossing)))


def test_an_insert_gives_the_screen_back_to_the_running_clip_at_the_second_it_has_reached():
    footage = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 0.5}, BASE_FOOTAGE[1]]
    animation_list = [[{"action": "show", "targets": ["clip-a"]}], [{"action": "insert", "targets": ["photo-b"], "seconds": 1.5}], []]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2, 2, 1.5])
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    state_list = result["value"]["states"]
    insert_start = next(state["time"] for state in state_list if state["shot"]["id"] == "photo-b")
    back = [state for state in state_list if state["shot"]["id"] == "clip-a" and state["time"] > insert_start + 1.5 + 0.3]
    harness.check("the running clip comes back after the insert", bool(back), str([state["shot"]["id"] for state in state_list][-10:]))
    wrong = [(round(state["time"], 2), round(layer["second"], 2)) for state in back for layer in state["layers"]
             if layer["id"] == "clip-a" and abs(layer["second"] - (0.5 + state["time"])) > SECOND_TOLERANCE]
    harness.check("it comes back at the second it would be at by then: its start plus the scene's time", wrong == [], str(wrong[:4]))


def test_a_cut_jumps_the_clip_on_and_crosses_over_from_its_old_second():
    footage = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 0}]
    animation_list = [[{"action": "show", "targets": ["clip-a"]}], [{"action": "cut", "targets": ["clip-a"], "jump_to": 4.0, "at": 0}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2, 2])
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    state_list = result["value"]["states"]
    crossing = [state for state in state_list if 2.02 <= state["time"] <= 2.2]
    harness.check("during the cut's crossfade the old picture plays on from its own second under the new one",
                  bool(crossing) and all(len(state["layers"]) == 2 and abs(state["layers"][0]["second"] - state["time"]) <= SECOND_TOLERANCE
                                         and abs(state["layers"][1]["second"] - (4 + state["time"] - 2)) <= SECOND_TOLERANCE for state in crossing),
                  str([(round(state["time"], 2), [round(layer["second"], 2) for layer in state["layers"]]) for state in crossing][:3]))
    later = [state for state in state_list if state["time"] >= 2.4]
    wrong = [(round(state["time"], 2), round(state["layers"][0]["second"], 2)) for state in later
             if abs(state["layers"][0]["second"] - (4 + state["time"] - 2)) > SECOND_TOLERANCE]
    harness.check("after the cut the clip plays on from its second 4", wrong == [], str(wrong[:4]))


def test_a_stretched_clip_lasts_its_seconds():
    footage = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 1, "clip_end": 3}, BASE_FOOTAGE[1]]
    # the stretch comes later in the show's sentence: it still counts from the show
    animation_list = [[{"action": "show", "targets": ["clip-a"]}, {"action": "stretch", "targets": ["clip-a"], "seconds": 4, "at": 0.5}],
                      [{"action": "show", "targets": ["photo-b"]}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[4, 2])
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    seconds = [(state["time"], layer["second"]) for state in result["value"]["states"] for layer in state["layers"] if layer["id"] == "clip-a"]
    wrong = [(round(time, 2), round(second, 2)) for time, second in seconds if time <= 4 and abs(second - (1 + time / 2)) > SECOND_TOLERANCE]
    harness.check("the clip's two seconds (1 to 3) are played at half speed over the 4 seconds", wrong == [], str(wrong[:4]))


def test_a_stretch_under_0_4_times_the_clips_speed_is_refused_by_name():
    footage = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 1, "clip_end": 2}]
    animation_list = [[{"action": "show", "targets": ["clip-a"]}, {"action": "stretch", "targets": ["clip-a"], "seconds": 4}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[4])
    error = str(result.get("error", ""))
    harness.check("the page refuses a clip slowed to 0.25 times, naming it", "clip-a" in error and "0.4" in error, error[:300] or str(result)[:200])


def test_a_clip_on_screen_past_its_last_second_is_refused_by_name():
    footage = [{"id": "clip-a", "kind": "clip", "src": CLIP, "clip_start": 1, "clip_end": 2}]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=[[{"action": "show", "targets": ["clip-a"]}]]), seconds_list=[3])
    error = str(result.get("error", ""))
    harness.check("the page refuses a clip that would stand still past its clip_end", "clip-a" in error and "clip_end" in error, error[:300] or str(result)[:200])


def test_a_photo_never_stands_still_and_glides_to_its_box():
    for move in ("push_in", "pull_out", "across"):
        footage = [_with_item(1, move=move)[1]]
        animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "focus", "targets": ["middle"], "seconds": 1.5}]]
        result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2.5, 3])
        if "value" not in result:
            harness.check(f"{move}: the page draws the scene", False, str(result.get("error"))[:600])
            continue
        rect_list = [(state["time"], state["layers"][-1]["rect"]) for state in result["value"]["states"]]
        step = round(STILL_GAP_SECONDS / SAMPLE_SECONDS)
        still = [round(time, 2) for (time, rect), (_, later) in zip(rect_list, rect_list[step:]) if rect == later]
        harness.check(f"{move}: the photo's picture changes within every second", still == [], str(still[:4]))
        before_focus = rect_list[round(2.4 / SAMPLE_SECONDS)][1]
        after_focus = rect_list[-1][1]
        harness.check(f"{move}: the camera closes in on the box at the focus", after_focus["width"] > before_focus["width"] * 1.05,
                      f"{before_focus['width']:.0f} then {after_focus['width']:.0f}")


SIGN_BOX = {"id": "sign", "x": 0.2, "y": 0.5, "w": 0.5, "h": 0.06}  # a wide, low box, as round a name on a wall


def test_a_focus_on_a_wide_low_box_shows_the_whole_box_defect():
    # Defect: in the Plymouth Short the camera closed in on a bank's name until only "NK" of it was left: the zoom was measured
    # by the box's height alone. Fix: the camera comes only as close as keeps the box's whole width in the frame, its drift too.
    footage = [{"id": "photo-b", "kind": "photo", "src": WIDE_PHOTO, "move": "push_in", "boxes": [SIGN_BOX]}]
    animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "focus", "targets": ["sign"], "seconds": 1.2}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2.0, 8.0])
    harness.check("the page draws the scene", "value" in result, str(result.get("error"))[:600])
    cut_list = []
    for state in result["value"]["states"]:
        rect = state["layers"][-1]["rect"]
        left = rect["left"] + SIGN_BOX["x"] * rect["width"]
        right = rect["left"] + (SIGN_BOX["x"] + SIGN_BOX["w"]) * rect["width"]
        if state["time"] > 3.3 and (left < 0 or right > state["place"]["width"]):
            cut_list.append(f"{state['time']:.2f} s: box {left:.0f} to {right:.0f} across")
    harness.check("the whole width of the box is in the frame from the glide's end to the scene's end", cut_list == [], str(cut_list[:3]))
    first_rect = result["value"]["states"][round(1.9 / SAMPLE_SECONDS)]["layers"][-1]["rect"]
    last_rect = result["value"]["states"][-1]["layers"][-1]["rect"]
    harness.check("the camera still comes closer at the focus", last_rect["width"] > first_rect["width"] * 1.1,
                  f"{first_rect['width']:.0f} then {last_rect['width']:.0f}")


SPEAKER_FACE = {"x": 0.3, "y": 0.3, "w": 0.25, "h": 0.14}       # a face in the upper middle of the tall photo
UNDER_FACE_BOX = {"id": "microphone", "x": 0.2, "y": 0.43, "w": 0.5, "h": 0.15}  # a box round his chin and the microphone under it


def test_a_focus_on_a_box_over_part_of_a_face_keeps_the_face_whole_defect():
    # Defect: a hearing photo's focus box round a microphone took in the speaker's chin, so the camera glided in until only
    # his mouth and chin were left, then drifted closer still. Fix: the page reads the faces found on the photo; a focus
    # whose box covers part of a face comes only as close as keeps that face whole, and its drift stops there too.
    # the larger sample photo, so the camera has room to come as close as the box asks
    footage = [{"id": "photo-b", "kind": "photo", "src": WIDE_PHOTO, "move": "push_in", "boxes": [UNDER_FACE_BOX]}]
    animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "focus", "targets": ["microphone"], "seconds": 1.2}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2.0, 6.0], face_list=[SPEAKER_FACE])
    harness.check("the page draws the scene", "value" in result, str(result.get("error"))[:600])
    cut_list = []
    for state in result["value"]["states"]:
        rect = state["layers"][-1]["rect"]
        left = rect["left"] + SPEAKER_FACE["x"] * rect["width"]
        right = rect["left"] + (SPEAKER_FACE["x"] + SPEAKER_FACE["w"]) * rect["width"]
        top = rect["top"] + SPEAKER_FACE["y"] * rect["height"]
        bottom = rect["top"] + (SPEAKER_FACE["y"] + SPEAKER_FACE["h"]) * rect["height"]
        if left < 0 or top < 0 or right > state["place"]["width"] or bottom > state["place"]["height"]:
            cut_list.append(f"{state['time']:.2f} s: face {left:.0f} to {right:.0f} across, {top:.0f} to {bottom:.0f} down")
    harness.check("the face stays whole in the frame through the focus and the drift after it", cut_list == [], str(cut_list[:3]))
    first_rect = result["value"]["states"][round(1.9 / SAMPLE_SECONDS)]["layers"][-1]["rect"]
    last_rect = result["value"]["states"][-1]["layers"][-1]["rect"]
    harness.check("the camera still comes closer at the focus", last_rect["width"] > first_rect["width"] * 1.1,
                  f"{first_rect['width']:.0f} then {last_rect['width']:.0f}")


GUITAR_BOX = {"id": "guitar", "x": 0.2, "y": 0.52, "w": 0.5, "h": 0.3}  # a box under his face that touches no part of it
FEET_BOX = {"id": "feet", "x": 0.35, "y": 0.86, "w": 0.2, "h": 0.12}    # a box so far down that the camera's view leaves the face wholly out


def _list_cut_faces(state_list: list[dict], face: dict) -> list[str]:
    """Name each moment at which the frame shows only a part of `face` (shares of the photo)."""

    cut_list = []
    for state in state_list:
        rect, place = state["layers"][-1]["rect"], state["place"]
        left, right = (rect["left"] + share * rect["width"] for share in (face["x"], face["x"] + face["w"]))
        top, bottom = (rect["top"] + share * rect["height"] for share in (face["y"], face["y"] + face["h"]))
        is_out = right <= 0 or left >= place["width"] or bottom <= 0 or top >= place["height"]
        is_whole = left >= -0.5 and top >= -0.5 and right <= place["width"] + 0.5 and bottom <= place["height"] + 0.5
        if not is_out and not is_whole:
            cut_list.append(f"{state['time']:.2f} s: face {left:.0f} to {right:.0f} across, {top:.0f} to {bottom:.0f} down")

    return cut_list


def test_a_focus_beside_a_face_never_rests_with_the_face_cut_defect():
    # Defect: a camera gliding to a singer's guitar, a box that touches no part of his face, rested with his eyes and hair cut
    # off by the frame's top. Fix: the camera also keeps whole a face that its view at the box would cut, not only a face the
    # box covers; a face its view leaves wholly out changes nothing.
    animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "focus", "targets": ["guitar"], "seconds": 1.2}]]
    footage = [{"id": "photo-b", "kind": "photo", "src": WIDE_PHOTO, "move": "push_in", "boxes": [GUITAR_BOX, FEET_BOX]}]
    spec = _build_spec(footage=footage, animation_list=animation_list)
    result = _read_page(spec=spec, seconds_list=[2.0, 6.0], face_list=[SPEAKER_FACE])
    harness.check("the page draws the scene", "value" in result, str(result.get("error"))[:600])
    rest_list = [state for state in result["value"]["states"] if state["time"] > 3.3]
    cut_list = _list_cut_faces(state_list=rest_list, face=SPEAKER_FACE)
    harness.check("the face is whole or wholly out from the glide's end to the scene's end", cut_list == [], str(cut_list[:3]))

    animation_list = [[{"action": "show", "targets": ["photo-b"]}], [{"action": "focus", "targets": ["feet"], "seconds": 1.2}]]
    spec = _build_spec(footage=footage, animation_list=animation_list)
    with_face, without_face = (_read_page(spec=spec, seconds_list=[2.0, 6.0], face_list=one) for one in ([SPEAKER_FACE], None))
    last_widths = [one["value"]["states"][-1]["layers"][-1]["rect"]["width"] for one in (with_face, without_face)]
    harness.check("a face the view leaves wholly out does not hold the camera back", abs(last_widths[0] - last_widths[1]) < 1, str(last_widths))


def test_a_tall_portrait_in_a_wide_frame_shows_the_whole_face_defect():
    # Defect: a wide video showed an admiral's tall portrait from his mouth down, since the photo's middle filled the frame.
    # Fix: a photo that would cut its largest face, or leave it out, is moved until that face stands whole in the frame.
    spec = _build_spec(footage=[_with_item(1)[1]], animation_list=[[{"action": "show", "targets": ["photo-b"]}]])
    for name, face in (("cut by the frame's top", {"x": 0.36, "y": 0.2, "w": 0.25, "h": 0.2}),
                       ("above the frame", {"x": 0.36, "y": 0.05, "w": 0.25, "h": 0.2})):
        result = _read_page(spec=spec, seconds_list=[4.0], frame=page_probe.WIDE, face_list=[face])
        harness.check("the page draws the scene", "value" in result, str(result.get("error"))[:600])
        state_list = result["value"]["states"] if "value" in result else []
        seen_list = [(state["layers"][-1]["rect"], state["place"]["height"]) for state in state_list]
        cut_list = [round(rect["top"] + face["y"] * rect["height"]) for rect, place_height in seen_list
                    if rect["top"] + face["y"] * rect["height"] < -0.5
                    or rect["top"] + (face["y"] + face["h"]) * rect["height"] > place_height + 0.5]
        harness.check(f"a face that stood {name} is whole at every moment", seen_list != [] and cut_list == [], str(cut_list[:3]))


CLOSE_FACE = {"x": 0.2, "y": 0.2, "w": 0.6, "h": 0.34}           # a close portrait: the face alone takes 60% of the photo's width
CHIN_BOX = {"id": "chin", "x": 0.3, "y": 0.45, "w": 0.4, "h": 0.15}  # a box round the chin and the neck under it


def test_a_close_face_whose_margin_is_wider_than_the_frame_is_drawn_not_refused_defect():
    # Defect: a hospital close-up of a face was refused by the build ("the face ... is 65% of the photo's width and the frame
    # shows 65% of it"): the face fitted, only its room for hair, chin and sides did not. Fix: the camera narrows that room
    # as far as needed, and refuses a photo only when the bare face itself cannot be held whole.
    footage = [{"id": "photo-c", "kind": "photo", "src": WIDE_PHOTO, "move": "push_in", "boxes": [CHIN_BOX]}]
    animation_list = [[{"action": "show", "targets": ["photo-c"]}], [{"action": "focus", "targets": ["chin"], "seconds": 1.2}]]
    result = _read_page(spec=_build_spec(footage=footage, animation_list=animation_list), seconds_list=[2.0, 6.0], face_list=[CLOSE_FACE])
    harness.check("the page draws the scene", "value" in result, str(result.get("error"))[:600])
    if "value" not in result:
        return
    cut_list = []
    for state in result["value"]["states"]:
        rect = state["layers"][-1]["rect"]
        left = rect["left"] + CLOSE_FACE["x"] * rect["width"]
        right = rect["left"] + (CLOSE_FACE["x"] + CLOSE_FACE["w"]) * rect["width"]
        top = rect["top"] + CLOSE_FACE["y"] * rect["height"]
        bottom = rect["top"] + (CLOSE_FACE["y"] + CLOSE_FACE["h"]) * rect["height"]
        if left < -0.5 or top < -0.5 or right > state["place"]["width"] + 0.5 or bottom > state["place"]["height"] + 0.5:
            cut_list.append(f"{state['time']:.2f} s: face {left:.0f} to {right:.0f} across, {top:.0f} to {bottom:.0f} down")
    harness.check("the bare face stays whole in the frame through the focus and the drift after it", cut_list == [], str(cut_list[:3]))


def test_the_words_stay_where_a_short_shows_them_at_34_px_or_more():
    result = _read_page(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=MIX_ANIMATIONS, texts=MIX_TEXTS), seconds_list=MIX_SECONDS, word_times=[4.5])
    if "value" not in result:
        harness.check("the page draws the scene", False, str(result.get("error"))[:600])
        return
    texts = [text for text in result["value"]["words"][0]["texts"] if text["text"]]
    harness.check("the words are on screen", any(text["text"] == MIX_TEXTS[0]["text"] for text in texts), str(texts))
    left, top, right, bottom = TALL_SAFE_BOX
    outside = [(text["text"], text["box"]) for text in texts if text["box"][0] < left or text["box"][2] > right or text["box"][1] < top or text["box"][3] > bottom]
    harness.check("every word stands inside the part a Short's player leaves free", outside == [], str(outside))
    small = [(text["text"], round(text["screenLineHeightPx"] / 1.2, 1)) for text in texts if text["screenLineHeightPx"] / 1.2 < MIN_WORD_PX - 0.5]
    harness.check(f"every word is at least {MIN_WORD_PX} px", small == [], str(small))


def test_words_with_until_stay_over_every_picture_up_to_the_named_one_defect():
    # Defect: words left with the picture they came in on, so "Imagined" over seven pictures needed seven texts, and between two of
    # them a Short showed an imagined picture with no such word for 0.75 s. Fix: `until` keeps one text over the pictures that follow.
    events = [[{"action": "show", "targets": ["clip-a"]}, {"action": "text", "targets": ["sign"], "at": 0.0}, {"action": "insert", "targets": ["clip-c"], "at": 0.4, "seconds": 1}],
              [{"action": "show", "targets": ["photo-b"]}],
              [{"action": "show", "targets": ["clip-c"]}]]
    for until, last_second in (("photo-b", 3.0), ("end", 10.0), (None, 1.2)):
        text = {"id": "sign", "text": "Imagined", **({"until": until} if until else {})}
        result = _read_page(spec=_build_spec(footage=BASE_FOOTAGE, animation_list=events, texts=[text]), seconds_list=[3, 4, 3])
        if "value" not in result:
            harness.check(f"until {until}: the page draws the scene", False, str(result.get("error"))[:600])
            continue
        time_list = [state["time"] for state in result["value"]["states"] if any(tag["id"] == "sign" and tag["shown"] > 0.5 for tag in state["tags"])]
        gap_list = [earlier for earlier, later in zip(time_list, time_list[1:]) if later - earlier > 1.5 * SAMPLE_SECONDS]
        harness.check(f"until {until}: the words stand with no gap", time_list != [] and gap_list == [], str(gap_list))
        harness.check(f"until {until}: the words leave at {last_second} s", time_list != [] and abs(time_list[-1] - last_second) < 0.4, str(time_list[-1:]))


def test_a_name_on_the_photos_face_is_refused_and_one_at_the_bottom_is_not_defect():
    # Defect: a name with no `place` stands at the top left, and on a close portrait it was written across the face; the
    # build's check knew nothing of faces and passed it. Fix: the page gives the check the faces of the photo on the screen.
    footage = [{"id": "photo-c", "kind": "photo", "src": WIDE_PHOTO, "move": "push_in"}]
    face = {"x": 0.1, "y": 0.02, "w": 0.8, "h": 0.5}              # a close portrait whose face reaches into the top left corner
    for place, is_refused in (("top_left", True), ("bottom", False)):
        spec = _build_spec(footage=footage,
                           animation_list=[[{"action": "show", "targets": ["photo-c"]}, {"action": "text", "targets": ["name"], "at": 0.3}]],
                           texts=[{"id": "name", "text": "Tiger Chen", "place": place}])
        timeline, report = _compile(spec=spec, seconds_list=[5.0])
        harness.check(f"{place}: the scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
        timeline["data"]["photo_faces"] = [{"src": timeline["data"]["footage"][0]["src"], "faces": [face]}]
        placed = page_probe.event_timing.place_event_starts(timeline=timeline)
        codes = [finding.code for finding in page_probe.find_scene_check_findings(timeline=placed, style=_build_look())]
        harness.check(f"{place}: refused only when the name lies on the face", ("TEXT_ON_FACE" in codes) is is_refused, str(codes))


def test_the_builds_scene_check_finds_nothing_tall_and_wide():
    for frame_name, frame, photo in (("tall", page_probe.TALL, TALL_PHOTO), ("wide", page_probe.WIDE, WIDE_PHOTO)):
        timeline, report = _compile(spec=_build_spec(footage=_with_item(1, src=photo), animation_list=MIX_ANIMATIONS, texts=MIX_TEXTS),
                                    seconds_list=MIX_SECONDS, frame=frame)
        harness.check(f"{frame_name}: the scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
        if timeline is None:
            continue
        placed = page_probe.event_timing.place_event_starts(timeline=timeline)
        findings = page_probe.find_scene_check_findings(timeline=placed, style=_build_look())
        harness.check(f"{frame_name}: the build's scene check finds nothing", findings == [], str([finding.as_dict() for finding in findings])[:900])
