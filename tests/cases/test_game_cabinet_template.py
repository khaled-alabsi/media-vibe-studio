"""The `game_cabinet` web template: its contract and example hold together, every tool list knows it, every action of the
contract has a branch in the page, the recordings play and pause on their events, the chips and stamps appear on theirs, and
a render of the cabinet, wide and tall, keeps everything inside the frame with words a phone reads."""

import json
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness
from support import page_probe

import config
from schemas.visual_spec import VisualSpec
from services import presenter_place_service
from services import scene_render_service
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service
from validators import scene_validator

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "game_cabinet.html"
FRAME_SIZE = {"wide": (1920, 1080), "tall": (1080, 1920)}
FPS = 15
TALL_MIN_WORD_PX = 44                                         # the least a phone reads
TOLERANCE_S = 0.35                                            # how far a recording's second may be from the second its events give
EDGE_PX = 2                                                   # a box may stand this far outside the frame (anti-aliasing)
STAR_COUNT = 14                                               # the stars a good stamp throws
READ_SCRIPT = """
const boxes = (selector) => [...document.querySelectorAll(selector)].map((element) => {
  const box = element.getBoundingClientRect();
  return {left: box.left, top: box.top, right: box.right, bottom: box.bottom, opacity: parseFloat(getComputedStyle(element).opacity)};
});
const videos = [...document.querySelectorAll("video")].map((video) => video.currentTime);
return {chips: boxes(".gc-chip"), stamps: boxes(".gc-stamp"), cabinet: boxes(".gc-cab"), phone: boxes(".gc-phone"),
        screen: boxes(".gc-screen"), videos, width: innerWidth, height: innerHeight,
        stars: [...document.querySelectorAll(".gc-stamp")].map((stamp) => stamp.querySelectorAll(".gc-star").length),
        drawings: [...document.querySelectorAll(".gc-stamp")].map((stamp) => stamp.querySelectorAll(".gc-stamp-card svg, .gc-stamp-card img, .gc-face, .gc-qmark").length),
        stampTexts: [...document.querySelectorAll(".gc-stamp-card")].map((card) => card.innerText.trim())};
"""


def _read_contract() -> object:
    return web_template_contract_service.load_web_template_contracts()["game_cabinet"]


def _make_data(with_phone: bool = True) -> dict:
    """Give me the contract example's data, with the phone only when asked for."""

    data = json.loads(json.dumps(_read_contract().example["data"]))
    if not with_phone:
        data.pop("phone")

    return data


def _event(animation: int,
           action: str,
           targets: list[str] | None = None,
           **more: object) -> tuple[int, dict]:
    return animation, {"action": action, **({"targets": targets} if targets is not None else {}), **more}


def _read_page(event_list: list[tuple[int, dict]],
               time: float,
               format_name: str = "wide",
               data: dict | None = None) -> dict | None:
    """Open the page on a scene of `event_list` (animation, event), seek to `time` and give me the boxes it drew."""

    case = page_probe.make_case("game_cabinet", data or _make_data(), event_list, READ_SCRIPT, time=time, resolution=FRAME_SIZE[format_name])

    return page_probe.probe([case])[0]


def _is_inside(box: dict,
               width: float,
               height: float) -> bool:
    return box["left"] >= -EDGE_PX and box["top"] >= -EDGE_PX and box["right"] <= width + EDGE_PX and box["bottom"] <= height + EDGE_PX


def test_the_contract_is_registered_and_its_example_compiles():
    contract = _read_contract()
    harness.check("game_cabinet is a web template of the program", "game_cabinet" in config.WEB_TEMPLATE_NAMES)
    harness.check("game_cabinet is offered in a tall video", "game_cabinet" in config.settings.render.tall_templates)
    example = contract.example
    chip_id_list = [chip["id"] for chip in example["data"]["chips"]]
    stamp_id_list = [stamp["id"] for stamp in example["data"]["stamps"]]
    mark_id_list = [mark["id"] for mark in example["data"]["marks"]]
    harness.check("the example gives every chip, stamp and mark an id of its own",
                  len(set(chip_id_list + stamp_id_list + mark_id_list)) == len(chip_id_list + stamp_id_list + mark_id_list),
                  str(chip_id_list + stamp_id_list + mark_id_list))
    targeted = {target for event in example["events"] for target in event.get("targets", [])}
    harness.check("every chip, stamp and mark of the example is named by an event",
                  set(chip_id_list + stamp_id_list + mark_id_list) <= targeted, str(sorted(targeted)))
    harness.check("the example uses every action of the contract but pause and clear",
                  {event["action"] for event in example["events"]} == set(contract.actions) - {"pause", "clear"},
                  str(sorted({event["action"] for event in example["events"]})))
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "game_cabinet", "header": "Snake Rush, built by a model", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": "gc-example", "duration": 4.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 4.0 * index, "end": 4.0 * index + 3.4} for index, number in enumerate(number_list)]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                          resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the contract's example compiles into a timeline", report.ok, report.render_summary())


def test_every_action_of_the_contract_has_a_branch_in_the_page():
    page_text = PAGE.read_text(encoding="utf-8")
    missing = [action for action in _read_contract().actions if not re.search(rf'event\.action === "{action}"|candidate\.action === "{action}"', page_text)]
    harness.check("every action a scene can name is handled by the page", not missing, str(missing))


def test_the_tool_is_the_home_of_a_use_case_and_the_index_links_it():
    use_case_list = tool_index_service.load_use_cases()
    homes = [use_case.use_case_id for use_case in use_case_list if "game_cabinet" in [tool.tool for tool in use_case.tool_list]]
    harness.check("game_cabinet is the home of exactly one use case", len(homes) == 1, str(homes))
    index_text = (config.PLAYBOOK_ROOT / "agent-context" / "base" / "tool-index.md").read_text(encoding="utf-8")
    harness.check("the written tool index lists game_cabinet with its link", "- `game_cabinet`:" in index_text)


def _check_the_recordings_play(format_name: str) -> None:
    # the first animation's play starts after the page's lead-in (about 1.5 s), the phone's pause is the second animation's, at 3 s
    event_list = [_event(1, "show", ["cabinet", "phone"]), _event(1, "play", ["desktop", "phone"]), _event(2, "pause", ["phone"])]
    still = _read_page(event_list=event_list, time=0.3, format_name=format_name)
    early = _read_page(event_list=event_list, time=2.2, format_name=format_name)
    middle = _read_page(event_list=event_list, time=2.9, format_name=format_name)
    late = _read_page(event_list=event_list, time=8.5, format_name=format_name)
    if not (still and early and middle and late):
        return
    harness.check(f"{format_name}: before the play both recordings wait at their first picture, the phone's at its clip_start of 2 s",
                  abs(still["videos"][0]) < 0.1 and abs(still["videos"][1] - 2.0) < 0.1, str(still["videos"]))
    desktop_early, phone_early = early["videos"]
    desktop_middle, phone_middle = middle["videos"]
    desktop_late, phone_late = late["videos"]
    harness.check(f"{format_name}: the desktop recording runs at its own speed once played", abs((desktop_middle - desktop_early) - 0.7) < TOLERANCE_S
                  and desktop_early > 0.3, f"{desktop_early:.2f} s then {desktop_middle:.2f} s")
    harness.check(f"{format_name}: the phone recording runs from its clip_start, 2 s ahead of the desktop",
                  abs((phone_early - desktop_early) - 2.0) < TOLERANCE_S and abs((phone_middle - desktop_middle) - 2.0) < TOLERANCE_S,
                  f"phone {phone_early:.2f} s and {phone_middle:.2f} s, desktop {desktop_early:.2f} s and {desktop_middle:.2f} s")
    harness.check(f"{format_name}: a pause on the phone holds it where it stopped while the desktop goes on",
                  phone_late < phone_middle + 0.5 and desktop_late > desktop_middle + 1.0,
                  f"phone {phone_middle:.2f} s then {phone_late:.2f} s, desktop {desktop_middle:.2f} s then {desktop_late:.2f} s")


def test_the_recordings_play_and_pause_on_their_events_in_a_wide_video():
    _check_the_recordings_play(format_name="wide")


def test_the_recordings_play_and_pause_on_their_events_in_a_tall_video():
    _check_the_recordings_play(format_name="tall")


def _check_parts_appear_on_their_events(format_name: str) -> None:
    event_list = [_event(1, "show", ["cabinet", "phone"]), _event(1, "play", ["desktop", "phone"]), _event(2, "show", ["build", "rounds", "tests"],
                                                                                                       step=0.4),
                  _event(3, "stamp", ["wow"])]
    before = _read_page(event_list=event_list, time=2.0, format_name=format_name)
    after = _read_page(event_list=event_list, time=8.7, format_name=format_name)
    if not (before and after):
        return
    width, height = after["width"], after["height"]
    harness.check(f"{format_name}: no chip is on the screen before its show", all(chip["opacity"] < 0.05 for chip in before["chips"]),
                  str([chip["opacity"] for chip in before["chips"]]))
    harness.check(f"{format_name}: the three chips are on the screen after their show", len(after["chips"]) == 3
                  and all(chip["opacity"] > 0.95 for chip in after["chips"]), str([chip["opacity"] for chip in after["chips"]]))
    harness.check(f"{format_name}: no stamp is on the screen before its stamp", all(stamp["opacity"] < 0.05 for stamp in before["stamps"]),
                  str([stamp["opacity"] for stamp in before["stamps"]]))
    wow = after["stamps"][0]
    harness.check(f"{format_name}: the good stamp is on the screen after its stamp, and the bad one is not",
                  wow["opacity"] > 0.95 and after["stamps"][1]["opacity"] < 0.05, str([stamp["opacity"] for stamp in after["stamps"]]))
    harness.check(f"{format_name}: the good stamp throws its {STAR_COUNT} stars and the bad one none", after["stars"] == [STAR_COUNT, 0],
                  str(after["stars"]))
    harness.check(f"{format_name}: the cabinet, the screen and the phone stand inside the frame",
                  all(_is_inside(box, width, height) for box in after["cabinet"] + after["screen"] + after["phone"]),
                  str(after["cabinet"] + after["phone"]))
    harness.check(f"{format_name}: every chip and the good stamp stand inside the frame",
                  all(_is_inside(box, width, height) for box in after["chips"] + [wow]), str(after["chips"] + [wow]))
    harness.check(f"{format_name}: the phone does not cover the cabinet's screen",
                  not (after["phone"][0]["left"] < after["screen"][0]["right"] and after["phone"][0]["right"] > after["screen"][0]["left"]
                       and after["phone"][0]["top"] < after["screen"][0]["bottom"] and after["phone"][0]["bottom"] > after["screen"][0]["top"]),
                  f"phone {after['phone'][0]}, screen {after['screen'][0]}")


def test_chips_and_stamps_appear_on_their_events_inside_a_wide_frame():
    _check_parts_appear_on_their_events(format_name="wide")


def test_chips_and_stamps_appear_on_their_events_inside_a_tall_frame():
    _check_parts_appear_on_their_events(format_name="tall")


def test_a_stamp_is_text_only_and_the_bad_one_is_the_one_on_the_screen():
    bad = _read_page(event_list=[_event(1, "show", ["cabinet"]), _event(2, "stamp", ["hmm"])], time=8.7, data=_make_data(with_phone=False))
    good = _read_page(event_list=[_event(1, "show", ["cabinet"]), _event(2, "stamp", ["wow"])], time=8.7, data=_make_data(with_phone=False))
    if not (bad and good):
        return
    harness.check("no stamp, good or bad, draws a face, an icon or a question mark: its card holds only its words",
                  bad["drawings"] == [0, 0] and good["drawings"] == [0, 0], f"{bad['drawings']}, {good['drawings']}")
    harness.check("each stamp's card shows the words it was given",
                  all(text for text in bad["stampTexts"] + good["stampTexts"]), f"{bad['stampTexts']}, {good['stampTexts']}")
    harness.check("the bad stamp is the one on the screen", bad["stamps"][1]["opacity"] > 0.95 and bad["stamps"][0]["opacity"] < 0.05,
                  str([stamp["opacity"] for stamp in bad["stamps"]]))
    harness.check("a scene with no phone has one recording", len(bad["videos"]) == 1 and not bad["phone"], str(bad["videos"]))


def test_a_stamp_taking_the_place_of_another_clears_it():
    event_list = [_event(1, "show", ["cabinet"]), _event(2, "stamp", ["hmm"]), _event(3, "stamp", ["wow"])]
    result = _read_page(event_list=event_list, time=8.7, data=_make_data(with_phone=False))
    if not result:
        return
    harness.check("the second stamp is on the screen and the first has gone", result["stamps"][0]["opacity"] > 0.95
                  and result["stamps"][1]["opacity"] < 0.05, str([stamp["opacity"] for stamp in result["stamps"]]))


@lru_cache(maxsize=2)
def _render_example(format_name: str) -> Path:
    """Render the contract's example through the program's own steps, with the keyframes and the layout report and no film, and give
    me the scene's folder."""

    example = _read_contract().example
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "game_cabinet", "header": "Snake Rush, built by a model", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": f"gc-{format_name}", "duration": 3.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 3.0 * index, "end": 3.0 * (index + 1)} for index, number in enumerate(number_list)]}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE[format_name], fps=FPS)
    harness.check(f"the {format_name} cabinet scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    if format_name == "tall":
        timeline["presenterFace"] = presenter_place_service.find_scene_presenter_face(
            presenter="young-woman", format_name="shorts", kind_name="video", template="agenda")
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"the {format_name} cabinet scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def _check_the_render(format_name: str) -> None:
    scene_dir = _render_example(format_name=format_name)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    if not keyframe_list:
        harness.check(f"the {format_name} cabinet render left its keyframes", False, str(scene_dir))
        return
    harness.check(f"{format_name}: the render keeps one picture per animation", len(keyframe_list) == 5, str(len(keyframe_list)))
    last = np.asarray(Image.open(keyframe_list[-1]).convert("RGB")).astype(int)
    harness.check(f"{format_name}: the last picture is drawn, not an empty frame", float(last.std()) > 20.0, f"spread {last.std():.1f}")
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check(f"{format_name}: the scene check finds no fault in the cabinet's layout", layout_report.ok,
                  str([(finding.code, finding.detail) for finding in layout_report.findings])[:800])
    text_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    width, height = FRAME_SIZE[format_name]
    off_frame = [text["id"] for text in text_list if text["box"][3] > text["box"][1]
                 and (text["box"][0] < -EDGE_PX or text["box"][1] < -EDGE_PX or text["box"][2] > width + EDGE_PX or text["box"][3] > height + EDGE_PX)]
    harness.check(f"{format_name}: no word stands outside the frame", not off_frame, str(off_frame))
    if format_name == "tall":
        small_list = [f"{text['id']} {text['screenLineHeightPx'] / 1.2:.0f} px" for text in text_list
                      if text["id"] not in ("header", "credits") and text["text"] and text["box"][3] > text["box"][1]
                      and text["screenLineHeightPx"] / 1.2 < TALL_MIN_WORD_PX - 0.5]
        harness.check("tall: every word of the cabinet is at least 44 px, as a phone reads", not small_list, str(small_list))


def test_a_wide_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="wide")


def test_a_tall_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="tall")


WIDE_SCREEN_MIN_SHARE = 0.45          # the cabinet's screen is at least this share of a wide frame's width
TALL_SCREEN_MIN_SHARE = 0.60          # ... and of a tall frame's width (a tall frame holds the phone and the chips under the cabinet)
TALL_PHONE_SCREEN_MIN_PX = 170        # the phone's screen in a tall frame is at least this wide, more when the frame has room left
WIDE_CHIP_LABEL_MIN_PX = 28           # a chip's label in a wide frame
SIZE_SCRIPT = """
const rect = (selector) => { const box = document.querySelector(selector).getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom, width: box.width, height: box.height}; };
return {screen: rect(".gc-screen"), phone: rect(".gc-phone-screen"), cabinet: rect(".gc-cab"), width: innerWidth, height: innerHeight,
        chipLabel: parseFloat(getComputedStyle(document.querySelector(".gc-chip-label")).fontSize),
        chips: [...document.querySelectorAll(".gc-chip")].map((chip) => { const box = chip.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; })};
"""


@lru_cache(maxsize=1)
def _make_phone_film() -> str:
    """Give me the path of a 390 x 844 film, the shape of a phone recording."""

    film_path = Path(tempfile.mkdtemp()) / "phone.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=390x844:rate=15:duration=2", "-pix_fmt", "yuv420p",
                    str(film_path)], check=True, timeout=120)

    return str(film_path)


def _read_sizes(format_name: str) -> dict | None:
    case = page_probe.make_case("game_cabinet", _make_data(), [_event(1, "show", ["cabinet", "phone"]), _event(2, "show", ["build", "rounds", "tests"])],
                                SIZE_SCRIPT, time=8.7, resolution=FRAME_SIZE[format_name])
    case["timeline"]["data"]["phone"]["src"] = _make_phone_film()

    return page_probe.probe([case])[0]


def test_the_cabinet_and_the_phone_fill_the_frame_in_a_wide_and_a_tall_video_defect():
    # Defect: the cabinet's screen was about 715 px (37% of a wide frame) and the sides of the frame stood empty, because the cabinet's
    # sign, bezel and control panel took 330 px of its height and the phone beside it was clamped to its own height. Fix: a slimmer
    # cabinet frame, a wider chip column kept narrow, the screen as large as the free area allows, a larger phone in a tall frame.
    wide, tall = _read_sizes("wide"), _read_sizes("tall")
    if not (wide and tall):
        return
    harness.check(f"wide: the cabinet's screen is at least {WIDE_SCREEN_MIN_SHARE:.0%} of the frame's width", wide["screen"]["width"] >= WIDE_SCREEN_MIN_SHARE * wide["width"],
                  f"{wide['screen']['width']:.0f} px of {wide['width']}")
    harness.check(f"tall: the cabinet's screen is at least {TALL_SCREEN_MIN_SHARE:.0%} of the frame's width", tall["screen"]["width"] >= TALL_SCREEN_MIN_SHARE * tall["width"],
                  f"{tall['screen']['width']:.0f} px of {tall['width']}")
    harness.check(f"tall: the phone's screen is at least {TALL_PHONE_SCREEN_MIN_PX} px wide", tall["phone"]["width"] >= TALL_PHONE_SCREEN_MIN_PX,
                  f"{tall['phone']['width']:.0f} px")
    harness.check(f"wide: a chip's label is at least {WIDE_CHIP_LABEL_MIN_PX} px", wide["chipLabel"] >= WIDE_CHIP_LABEL_MIN_PX, str(wide["chipLabel"]))
    for name, found in (("wide", wide), ("tall", tall)):
        every = [found["cabinet"], found["phone"]] + found["chips"]
        harness.check(f"{name}: the larger cabinet, the phone and the chips stay inside the frame", all(_is_inside(box, found["width"], found["height"]) for box in every),
                      str(every))


VALUE_SCRIPT = """
const pairs = [...document.querySelectorAll(".gc-chip")].map((chip) => {
  const box = chip.getBoundingClientRect();
  const value = chip.querySelector(".gc-chip-value").getBoundingClientRect();
  return {chipRight: box.right - 5, valueRight: value.right, valueLeft: value.left, chipLeft: box.left + 5};
});
return {pairs};
"""
LONG_CHIP_VALUE = "ON LETTUCE"                # a real value that ran out of its chip in a wide video


def test_a_long_chip_value_stays_inside_its_chip_in_a_wide_video_defect():
    # Defect: a wide video gives every chip a fixed 300 px and its value never wraps, so "ON LETTUCE" in pixel letters ran past the
    # chip's right border onto the cabinet. Fix: the value shrinks until it fits inside the chip's border.
    data = _make_data()
    data["chips"][0]["value"] = LONG_CHIP_VALUE
    case = page_probe.make_case("game_cabinet", data, [_event(1, "show")], VALUE_SCRIPT, time=4.0, resolution=FRAME_SIZE["wide"])
    found = page_probe.probe([case])[0]
    if not found:
        return
    first = found["pairs"][0]
    harness.check(f"wide: the value {LONG_CHIP_VALUE!r} ends inside its chip's border", first["valueRight"] <= first["chipRight"] + EDGE_PX, str(first))
