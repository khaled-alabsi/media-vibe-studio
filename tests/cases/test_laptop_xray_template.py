"""The `laptop_xray` web template: its contract and example hold together, every tool list knows it, every action of the contract
has a branch in the page, the words of a block wait for their label, a fill puts each part's gigabytes on its gauge, a spill grows
the main memory by the spilled gigabytes and moves the speed down, a screen types its lines, a stamp lands on its event and the
dial turns to the position an event names. The big number and the keys show the value the voice says and never count through
values between, one screen has left before the next comes, a highlight dims to 70% and ends when the next event starts, a scene
can start filled, the pending stamp wears the accent 40 px under the text, and every key is one size. The haystack, the app and
the phone game each play as a moving picture. A render of the example, wide and tall, keeps every word inside the frame (and,
tall, inside the area a phone's player leaves free) without one word on another, and draws the opening, the filled laptop and
the spill with the trial as three different pictures."""

import json
import re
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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "laptop_xray.html"
FRAME_SIZE = {"wide": (1920, 1080), "tall": (1080, 1920)}
FPS = 15
ANIMATION_SECONDS = 8.0                                       # one animation of the rendered example: long enough for a stamp's words and a screen's last line to be read
TALL_MIN_WORD_PX = 28                                         # the least a tall laptop's words may be: they sit on a deck, so below a full-frame tool's 44; the program's own check wants 24
TALL_SAFE_AREA = (120, 240, 960, 1500)                        # left, top, right, bottom of the area a phone's player leaves free in a tall frame
EDGE_PX = 2                                                   # a box may stand this far outside the frame (anti-aliasing)
OVERLAP_PX = 4                                                # two words may share this much of a side (anti-aliasing and a rotated stamp's corner)
GB_TOLERANCE = 0.06                                           # a gauge's segment is read back to this many gigabytes
SPEED_TOLERANCE = 0.06
SCENE_FADE_SECONDS = 0.5                                      # every scene fades in over this long (page_kit.js TAIL_FADE_SECONDS): at second 0 nothing is seen yet
READ_SCRIPT = """
const shown = (element) => { let value = 1; for (let node = element; node && node !== document.body; node = node.parentElement) { value *= parseFloat(getComputedStyle(node).opacity); } return value; };
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
const wordList = [...document.querySelectorAll(".lx-word, .lx-stamp, .lx-number, .lx-unit, .lx-screen-title, .lx-line, .lx-s-text, .lx-needle, .lx-pill")]
  .filter((element) => element.textContent.trim() && shown(element) > 0.5 && getComputedStyle(element).visibility !== "hidden")
  .map((element) => ({text: element.textContent.trim(), box: rect(element)}));
const gaugeList = [...document.querySelectorAll(".lx-segments")].map((group) => {
  const perGb = parseFloat(group.getAttribute("data-gauge-width")) / parseFloat(group.getAttribute("data-gauge-gb"));
  return {block: group.getAttribute("data-block"), gbList: [...group.querySelectorAll("rect")].map((one) => { const width = parseFloat(one.getAttribute("width")); return width > 0 ? (width + 4) / perGb : 0; })};
});
const layerOpacity = [...document.querySelectorAll(".lx-screen > div")].map((element) => parseFloat(element.style.opacity));
const dimOpacity = [...document.querySelectorAll(".lx-dim")].map((element) => parseFloat(getComputedStyle(element).opacity));
const clipList = [...document.querySelectorAll(".lx-layer")].map((element) => element.style.clipPath).filter(Boolean);
const needle = document.querySelector(".lx-needle");
const colourOf = (element) => getComputedStyle(element).color;
return {words: wordList, gauges: gaugeList,
        legends: [...document.querySelectorAll(".lx-legend")].map((element) => ({text: element.textContent.trim(), shown: shown(element),
          size: parseFloat(getComputedStyle(element).fontSize), box: rect(element), partBox: rect(element.closest(".lx-part"))})),
        numbers: [...document.querySelectorAll(".lx-number")].map((element) => ({text: element.textContent.trim(), shown: shown(element)})),
        lines: [...document.querySelectorAll(".lx-line")].map((element) => ({text: element.textContent.trim(), shown: shown(element), box: rect(element)})),
        stamps: [...document.querySelectorAll(".lx-stamp")].map((element) => ({text: element.textContent.trim(), shown: shown(element), colour: colourOf(element), box: rect(element)})),
        chips: [...document.querySelectorAll(".lx-chip")].map((element) => ({text: element.textContent.trim(), on: element.classList.contains("on"), shown: shown(element), fits: element.scrollWidth <= element.clientWidth + 1})),
        layerOpacity: layerOpacity, dimOpacity: dimOpacity, clipList: clipList,
        hayLineCount: document.querySelectorAll(".lx-hay-line").length,
        needle: needle ? {text: needle.textContent.trim(), isFound: needle.classList.contains("found"), colour: colourOf(needle), isHidden: getComputedStyle(needle).visibility === "hidden",
                          weight: parseInt(getComputedStyle(needle).fontWeight), size: parseFloat(getComputedStyle(needle).fontSize)} : null,
        bandOpacity: document.querySelector(".lx-band") ? parseFloat(document.querySelector(".lx-band").style.opacity) : null,
        pictureBoxes: [...document.querySelectorAll(".lx-app, .lx-phone, .lx-hay-panel")].filter((element) => shown(element) > 0.5).map((element) => rect(element)),
        bracket: document.querySelector(".lx-bracket") ? {text: document.querySelector(".lx-bracket").textContent.trim(), shown: shown(document.querySelector(".lx-bracket")),
                                                          isHidden: getComputedStyle(document.querySelector(".lx-bracket")).visibility === "hidden"} : null,
        background: getComputedStyle(document.body).backgroundColor, rootBackground: getComputedStyle(document.documentElement).backgroundColor,
        pills: [...document.querySelectorAll(".lx-pill")].map((element) => ({text: element.textContent.trim(), shown: shown(element)})),
        boxes: [...document.querySelectorAll(".lx-s-text")].map((element) => ({text: element.textContent.trim(), border: getComputedStyle(element).borderTopColor, shown: shown(element)})),
        width: innerWidth, height: innerHeight};
"""
# one page, seeked through many seconds: `READ_SCRIPT`'s body is the function `read` in the series script
SERIES_SCRIPT = "const read = () => {" + READ_SCRIPT + "}; const reads = []; for (const second of SECONDS_LIST) { await D2V.seek(second); reads.push({second, ...read()}); } return reads;"


def _read_contract() -> object:
    return web_template_contract_service.load_web_template_contracts()["laptop_xray"]


def _make_data(placed: bool = False) -> dict:
    """Give me the contract example's data; with `placed` every part already stands in its block."""

    data = json.loads(json.dumps(_read_contract().example["data"]))
    if placed:
        for part in data["parts"]:
            part["placed"] = True

    return data


def _event(animation: int,
           action: str,
           targets: list[str] | None = None,
           **more: object) -> tuple[int, dict]:
    return animation, {"action": action, **({"targets": targets} if targets is not None else {}), **more}


def _read_page(event_list: list[tuple[int, dict]],
               time: float,
               format_name: str = "wide",
               data: dict | None = None,
               style: dict | None = None) -> dict | None:
    """Open the page on a scene of `event_list` (animation, event), seek to `time` and give me what it drew; `style` changes the video's look."""

    case = page_probe.make_case("laptop_xray", data or _make_data(), event_list, READ_SCRIPT, time=time, resolution=FRAME_SIZE[format_name], style=style)

    return page_probe.probe([case])[0]


def _read_series(event_list: list[tuple[int, dict]],
                 second_list: list[float],
                 format_name: str = "wide",
                 data: dict | None = None) -> list[dict] | None:
    """Open the page once on a scene of `event_list`, seek it to each second of `second_list` in turn and give me what it drew at each."""

    script = SERIES_SCRIPT.replace("SECONDS_LIST", json.dumps(second_list))
    case = page_probe.make_case("laptop_xray", data or _make_data(), event_list, script, time=0.0, resolution=FRAME_SIZE[format_name])

    return page_probe.probe([case])[0]


def _change_screen(data: dict,
                   screen_id: str,
                   key: str,
                   value: object) -> dict:
    """Give me `data` with the field `key` of the screen `screen_id` set to `value`."""

    next(screen for screen in data["screens"] if screen["id"] == screen_id)[key] = value

    return data


def _gauge(result: dict,
           block: str) -> list[float]:
    """Give me the gigabytes of each segment on a block's gauge, in the order they stand."""

    return next((gauge["gbList"] for gauge in result["gauges"] if gauge["block"] == block), [])


def _is_close(values: list[float],
              wanted: list[float],
              tolerance: float = GB_TOLERANCE) -> bool:
    return len(values) == len(wanted) and all(abs(value - target) <= tolerance for value, target in zip(values, wanted))


def _is_inside(box: dict,
               left: float,
               top: float,
               right: float,
               bottom: float) -> bool:
    return box["left"] >= left - EDGE_PX and box["top"] >= top - EDGE_PX and box["right"] <= right + EDGE_PX and box["bottom"] <= bottom + EDGE_PX


def _find_overlaps(word_list: list[dict]) -> list[str]:
    found = []
    for index, first in enumerate(word_list):
        for second in word_list[index + 1:]:
            across = min(first["box"]["right"], second["box"]["right"]) - max(first["box"]["left"], second["box"]["left"])
            down = min(first["box"]["bottom"], second["box"]["bottom"]) - max(first["box"]["top"], second["box"]["top"])
            if across > OVERLAP_PX and down > OVERLAP_PX:
                found.append(f"{first['text']} / {second['text']}")

    return found


def test_the_contract_is_registered_and_its_example_compiles():
    contract = _read_contract()
    harness.check("laptop_xray is a web template of the program", "laptop_xray" in config.WEB_TEMPLATE_NAMES)
    harness.check("laptop_xray is offered in a tall video", "laptop_xray" in config.settings.render.tall_templates)
    example = contract.example
    block_id_list = [block["id"] for block in example["data"]["blocks"]]
    harness.check("the example gives every block an id of its own", len(set(block_id_list)) == len(block_id_list), str(block_id_list))
    harness.check("the example uses every action of the contract but the dial and the highlight",
                  {event["action"] for event in example["events"]} >= set(contract.actions) - {"dial", "highlight"},
                  str(sorted({event["action"] for event in example["events"]})))
    harness.check("the example's file is bigger than its card, so the opening shows a model that does not fit",
                  example["data"]["model"]["gb"] > example["data"]["blocks"][0]["gb"], str(example["data"]["model"]))
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "laptop_xray", "header": "My laptop", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": "lx-example", "duration": 4.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 4.0 * index, "end": 4.0 * index + 3.4} for index, number in enumerate(number_list)]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                          resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the contract's example compiles into a timeline", report.ok, report.render_summary())


def test_an_event_that_names_a_target_the_data_does_not_hold_is_refused():
    example = _read_contract().example
    spec = {"template": "laptop_xray", "header": "My laptop", "web_data": example["data"],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["gpu", "tower"]}]}]}
    scene = {"slug": "lx-unknown", "duration": 4.0, "animations": [{"index": 1, "start": 0.0, "end": 3.4}]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene, resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("a show that names a block the data does not hold fails the compile", not report.ok, report.render_summary())
    harness.check("the finding names the unknown target", "tower" in str([finding.as_dict() for finding in report.findings]),
                  str([finding.as_dict() for finding in report.findings]))


def test_every_action_of_the_contract_has_a_branch_in_the_page():
    page_text = PAGE.read_text(encoding="utf-8")
    missing = [action for action in _read_contract().actions if not re.search(rf'event\.action === "{action}"', page_text)]
    harness.check("every action a scene can name is handled by the page", not missing, str(missing))


def test_the_tool_is_the_home_of_a_use_case_and_the_index_links_it():
    use_case_list = tool_index_service.load_use_cases()
    homes = [use_case.use_case_id for use_case in use_case_list if "laptop_xray" in [tool.tool for tool in use_case.tool_list]]
    harness.check("laptop_xray is the home of exactly one use case", len(homes) == 1, str(homes))
    index_text = (config.PLAYBOOK_ROOT / "agent-context" / "base" / "tool-index.md").read_text(encoding="utf-8")
    harness.check("the written tool index lists laptop_xray with its link", "- `laptop_xray`:" in index_text)


def test_the_words_of_a_block_wait_for_the_label_that_names_them():
    # a show brings the blocks in with no words; each label brings the words of one block (the file's own words come with `model`)
    show = _event(1, "show", ["gpu", "cpu", "ram", "model"])
    bare = _read_page(event_list=[show], time=8.7)
    labelled = _read_page(event_list=[show, _event(2, "label", ["gpu"])], time=8.7)
    if not (bare and labelled):
        return
    bare_text = {word["text"] for word in bare["words"]}
    labelled_text = {word["text"] for word in labelled["words"]}
    harness.check("after a show alone no block name and no file name is on the laptop",
                  not ({"RTX A2000", "Main memory", "Core i7", "Qwen3.6 35B A3B"} & bare_text), str(sorted(bare_text)))
    harness.check("after a label of the card its name and size are on the laptop and the memory's name still is not",
                  {"RTX A2000", "4 GB"} <= labelled_text and "Main memory" not in labelled_text, str(sorted(labelled_text)))


def test_a_fill_puts_each_parts_gigabytes_on_its_gauge_and_the_card_stays_inside_its_size():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(2, "fill", ["oncard", "inram"])]
    before = _read_page(event_list=event_list, time=2.9)
    after = _read_page(event_list=event_list, time=8.7)
    if not (before and after):
        return
    harness.check("before the fill the card's gauge and the memory's bar hold nothing", sum(_gauge(before, "gpu")) < GB_TOLERANCE
                  and sum(_gauge(before, "ram")) < GB_TOLERANCE, f"{_gauge(before, 'gpu')} {_gauge(before, 'ram')}")
    harness.check("after the fill the card's gauge holds the part's 2.6 GB", _is_close(_gauge(after, "gpu"), [2.6]), str(_gauge(after, "gpu")))
    harness.check("after the fill the memory's bar holds the part's 9.1 GB", _is_close(_gauge(after, "ram"), [9.1, 0.0]), str(_gauge(after, "ram")))
    legend_text = [legend["text"] for legend in after["legends"] if legend["shown"] > 0.95]
    harness.check("the keys of the two parts name their sizes", "On the card 2.6 GB" in legend_text and "In main memory 9.1 GB" in legend_text, str(legend_text))
    harness.check("the card's gauge is no wider than its 4 GB", sum(_gauge(after, "gpu")) <= 4.0 + GB_TOLERANCE, str(_gauge(after, "gpu")))


def test_a_spill_grows_the_memory_by_the_spilled_gigabytes_and_the_speed_changes_with_no_value_between():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram"]), _event(1, "screen", ["speed"]), _event(2, "spill", ["longer"])]
    data = _make_data(placed=True)
    before = _read_page(event_list=event_list, time=2.9, data=data)
    after = _read_page(event_list=event_list, time=8.7, data=data)
    if not (before and after):
        return
    speed = lambda result: float(next(number["text"] for number in result["numbers"] if number["shown"] > 0.5).replace(",", ""))
    harness.check("before the spill the memory holds only the part that stood there: 9.1 GB", _is_close(_gauge(before, "ram"), [9.1, 0.0]), str(_gauge(before, "ram")))
    harness.check("after the spill the memory holds the 9.1 GB and the 1.4 GB that fell in", _is_close(_gauge(after, "ram"), [9.1, 1.4]), str(_gauge(after, "ram")))
    harness.check("the part's own share on the card is not touched by the spill", _is_close(_gauge(after, "gpu"), [2.6]), str(_gauge(after, "gpu")))
    harness.check("the fallen pieces carry the spill's own name and size in the memory's key",
                  "Fell over 1.4 GB" in [legend["text"] for legend in after["legends"]], str([legend["text"] for legend in after["legends"]]))
    harness.check("the speed on the screen is 36.2 before the spill and 12.1 after",
                  abs(speed(before) - 36.2) < SPEED_TOLERANCE and abs(speed(after) - 12.1) < SPEED_TOLERANCE, f"{speed(before)} {speed(after)}")


def test_a_screen_types_its_lines_one_after_another_and_a_stamp_lands_on_its_event():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram"]), _event(1, "screen", ["trial"]), _event(2, "stamp", ["pending"])]
    data = _make_data(placed=True)
    before = _read_page(event_list=event_list, time=2.9, data=data)
    after = _read_page(event_list=event_list, time=8.7, data=data)
    if not (before and after):
        return
    wanted = _read_contract().example["data"]["screens"][1]["lines"]
    harness.check("the trial screen's three lines are typed out in full by the end", [line["text"] for line in after["lines"] if line["shown"] > 0.5] == wanted,
                  str([line["text"] for line in after["lines"]]))
    harness.check("before the stamp's event the stamp is not on the glass", all(stamp["shown"] < 0.05 for stamp in before["stamps"]), str(before["stamps"]))
    harness.check("after the event the stamp is on the glass, with its words",
                  any(stamp["shown"] > 0.95 and stamp["text"].lower() == "result pending" for stamp in after["stamps"]), str(after["stamps"]))
    harness.check("the stamp does not stand on a line of the screen", not [pair for pair in _find_overlaps(after["words"]) if "Result pending" in pair],
                  str(_find_overlaps(after["words"])))


def test_a_dial_event_turns_the_knob_lights_its_chip_and_moves_the_speed():
    event_list = [_event(1, "show"), _event(2, "dial", ["best"])]
    data = _make_data(placed=True)
    before = _read_page(event_list=event_list, time=2.9, data=data)
    after = _read_page(event_list=event_list, time=8.7, data=data)
    if not (before and after):
        return
    lit = lambda result: [chip["text"] for chip in result["chips"] if chip["on"]]
    harness.check("the dial starts on its start position", lit(before) == ["Power saving"], str(before["chips"]))
    harness.check("after the event the chip of the position it names is the lit one", lit(after) == ["Best performance"], str(after["chips"]))
    harness.check("the position's speed is on the screen's big number", any(abs(float(number["text"]) - 36.2) < SPEED_TOLERANCE for number in after["numbers"] if number["shown"] > 0.5),
                  str(after["numbers"]))


def test_a_dial_label_of_the_longest_allowed_length_is_shown_whole():
    data = _make_data(placed=True)
    for dial in data["dials"]:
        for position in dial["positions"]:
            position["label"] = "Windows best performance"[:24]
    page = _read_page(event_list=[_event(1, "show"), _event(2, "dial", ["best"])], time=8.7, data=data)
    if page:
        harness.check("every chip holds its whole 24-character label", page["chips"] and all(chip["fits"] for chip in page["chips"]), str(page["chips"]))


def test_the_big_number_shows_the_value_the_voice_says_at_once_and_never_counts_through_values_between():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram"]), _event(1, "screen", ["speed"]), _event(2, "spill", ["longer"])]
    series = _read_series(event_list=event_list, second_list=[round(0.1 * step, 1) for step in range(5, 90)], data=_make_data(placed=True))
    if not series:
        return
    text_list = sorted({number["text"] for read in series for number in read["numbers"] if number["text"]})
    harness.check("the only values the big number ever shows are the two the voice says: 36.2, then 12.1", text_list == ["12.1", "36.2"], str(text_list))
    fade_list = [number["shown"] for read in series for number in read["numbers"] if number["text"] and 0.05 < number["shown"] < 0.95]
    harness.check("a value comes in with a fade", bool(fade_list), str(fade_list))


def test_a_key_names_its_final_size_from_its_first_second_and_never_counts_up():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(2, "fill", ["oncard", "inram"]), _event(3, "spill", ["longer"])]
    series = _read_series(event_list=event_list, second_list=[round(0.2 * step, 1) for step in range(0, 46)])
    if not series:
        return
    text_list = sorted({legend["text"] for read in series for legend in read["legends"]})
    harness.check("every key shows one text all through the scene, its final size", text_list == ["Fell over 1.4 GB", "In main memory 9.1 GB", "On the card 2.6 GB"],
                  str(text_list))


def test_a_screen_has_left_before_the_next_one_comes():
    event_list = [_event(1, "screen", ["speed"]), _event(2, "screen", ["trial"]), _event(3, "screen", ["search"])]
    series = _read_series(event_list=event_list, second_list=[round(0.05 * step, 2) for step in range(0, 190)], data=_make_data(placed=True))
    if not series:
        return
    overlap_list = [read["second"] for read in series if sum(1 for opacity in read["layerOpacity"] if opacity > 0.02) > 1]
    harness.check("never are two screens on the glass together", not overlap_list, str(overlap_list[:8]))
    shown_set = {index for read in series for index, opacity in enumerate(read["layerOpacity"]) if opacity > 0.9}
    harness.check("the three screens each took their turn", len(shown_set) == 3, str(shown_set))


def test_a_highlight_dims_the_rest_to_70_percent_and_ends_when_the_next_event_starts():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(2, "highlight", ["gpu"]), _event(3, "screen", ["trial"])]
    series = _read_series(event_list=event_list, second_list=[5.5, 6.5, 7.5], data=_make_data(placed=True))
    if not series:
        return
    dimmed, after_next, last = series
    dim_list = sorted({round(opacity, 2) for opacity in dimmed["dimOpacity"]})
    harness.check("while the highlight lasts the parts it does not name stay at 70% and the named one at 100%", dim_list == [0.7, 1.0], str(dim_list))
    harness.check("0.5 s after the next event started every part is clear again", min(after_next["dimOpacity"]) > 0.99, str(after_next["dimOpacity"]))
    harness.check("and stays clear", min(last["dimOpacity"]) > 0.99, str(last["dimOpacity"]))


def test_a_scene_that_starts_filled_has_the_laptop_open_with_its_words_and_parts_at_the_first_frame():
    filled_data = _make_data()
    filled_data["start"] = "filled"
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(1, "label", ["gpu"]), _event(2, "fill", ["oncard", "inram"])]
    filled = _read_page(event_list=event_list, time=SCENE_FADE_SECONDS, data=filled_data)
    opening = _read_page(event_list=event_list, time=0.0)
    if not (filled and opening):
        return
    filled_text ={word["text"] for word in filled["words"]}
    wanted = {"RTX A2000", "4 GB", "Main memory", "32 GB", "Core i7", "Qwen3.6 35B A3B", "11.7 GB"}
    harness.check("at time 0 the labels of every block and of the file are in", wanted <= filled_text, str(sorted(wanted - filled_text)))
    legend_text = [legend["text"] for legend in filled["legends"] if legend["shown"] > 0.95]
    harness.check("at time 0 the keys of both parts are in", "On the card 2.6 GB" in legend_text and "In main memory 9.1 GB" in legend_text, str(legend_text))
    harness.check("at time 0 the card holds 2.6 GB and the memory 9.1 GB, with no piece to fly", _is_close(_gauge(filled, "gpu"), [2.6])
                  and _is_close(_gauge(filled, "ram"), [9.1, 0.0]), f"{_gauge(filled, 'gpu')} {_gauge(filled, 'ram')}")
    harness.check("the opening, with the same events, has none of those words and no gigabyte yet at time 0",
                  not (wanted & {word["text"] for word in opening["words"]}) and sum(_gauge(opening, "gpu")) < GB_TOLERANCE, str(_gauge(opening, "gpu")))
    open_inset = lambda result: float(re.search(r"inset\([\d.-]+px ([\d.-]+)px", result["clipList"][0]).group(1))
    harness.check("the see-through window is open at time 0: its right side is not cut off as the opening's is", open_inset(filled) < 0.25 * open_inset(opening),
                  f"{open_inset(filled)} against {open_inset(opening)}")
    during = _read_page(event_list=event_list, time=3.4, data=filled_data)
    if during:
        harness.check("during the fill's own seconds nothing moves: the gauges stay as they were at time 0", _is_close(_gauge(during, "gpu"), [2.6])
                      and _is_close(_gauge(during, "ram"), [9.1, 0.0]), f"{_gauge(during, 'gpu')} {_gauge(during, 'ram')}")


def _check_the_pending_stamp(format_name: str) -> None:
    event_list = [_event(1, "show", ["gpu", "cpu", "ram"]), _event(1, "screen", ["trial"]), _event(2, "stamp", ["pending"])]
    result = _read_page(event_list=event_list, time=8.7, format_name=format_name, data=_make_data(placed=True))
    if not result:
        return
    stamp = next((one for one in result["stamps"] if one["shown"] > 0.95), None)
    harness.check(f"{format_name}: the pending stamp is on the glass", stamp is not None, str(result["stamps"]))
    if stamp is None:
        return
    harness.check(f"{format_name}: the pending stamp wears the theme's accent, not the old burnt orange", stamp["colour"] == page_probe.rgb(page_probe.ACCENT),
                  f"{stamp['colour']} against {page_probe.rgb(page_probe.ACCENT)}")
    last_bottom = max(line["box"]["bottom"] for line in result["lines"] if line["shown"] > 0.5)
    gap = stamp["box"]["top"] - last_bottom
    harness.check(f"{format_name}: the stamp stands at least 40 px under the last line of its screen", gap >= 39, f"{gap:.1f} px")


def test_a_stamp_stays_inside_the_laptop_screen_while_it_lands_defect():
    event_list = [_event(1, "show", ["gpu", "cpu", "ram"]), _event(1, "screen", ["trial"]), _event(2, "stamp", ["pending"])]
    series = _read_series(event_list=event_list, second_list=[round(0.05 * step, 2) for step in range(40, 180)], data=_make_data(placed=True))
    if not series:
        return
    screen = {"left": 576, "top": 76, "right": 576 + 1208, "bottom": 76 + 488}   # the wide layout's screen glass
    outside = [(read_index, stamp["box"]) for read_index, read in enumerate(series) for stamp in read["stamps"]
               if stamp["shown"] > 0.05 and not (stamp["box"]["left"] >= screen["left"] and stamp["box"]["right"] <= screen["right"]
                                                 and stamp["box"]["top"] >= screen["top"] and stamp["box"]["bottom"] <= screen["bottom"])]
    harness.check("at every moment of its landing the stamp stands inside the laptop's screen", not outside, str(outside[:3]))
    harness.check("the stamp did land in the seconds read", any(stamp["shown"] > 0.95 for read in series for stamp in read["stamps"]), "")


def test_a_wide_pending_stamp_wears_the_accent_and_keeps_40_px_from_the_text():
    _check_the_pending_stamp(format_name="wide")


def test_a_tall_pending_stamp_wears_the_accent_and_keeps_40_px_from_the_text():
    _check_the_pending_stamp(format_name="tall")


def _check_the_legends_are_one_size(format_name: str) -> None:
    data = _make_data()
    data["parts"][1]["title"] = "Experts in main memory"
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(2, "fill", ["oncard", "inram"]), _event(3, "spill", ["longer"])]
    result = _read_page(event_list=event_list, time=8.7, format_name=format_name, data=data)
    if not result:
        return
    shown = [legend for legend in result["legends"] if legend["shown"] > 0.95]
    size_list = sorted({legend["size"] for legend in shown})
    harness.check(f"{format_name}: all {len(shown)} keys are one size, the long title wrapped and not shrunk", len(shown) == 3 and len(size_list) == 1, str(size_list))
    outside = [legend["text"] for legend in shown if legend["box"]["bottom"] > legend["partBox"]["bottom"] + 2 or legend["box"]["right"] > legend["partBox"]["right"] + 2]
    harness.check(f"{format_name}: every key stays inside its block", not outside, str(outside))
    harness.check(f"{format_name}: no key stands on another word", not _find_overlaps(result["words"]), str(_find_overlaps(result["words"])))


def test_in_a_wide_video_a_long_key_wraps_and_every_key_keeps_one_size():
    _check_the_legends_are_one_size(format_name="wide")


def test_in_a_tall_video_a_long_key_wraps_and_every_key_keeps_one_size():
    _check_the_legends_are_one_size(format_name="tall")


def test_a_haystack_screen_scrolls_many_lines_and_marks_the_needle_when_it_is_found():
    event_list = [_event(1, "screen", ["search"])]
    series = _read_series(event_list=event_list, second_list=[0.4, 8.7], data=_make_data(placed=True))
    if not series:
        return
    early, late = series
    harness.check("many lines of grey text are drawn to scroll by", early["hayLineCount"] >= 30, str(early["hayLineCount"]))
    harness.check("early the needle's line has not scrolled into the panel and no result is said", early["needle"]["isHidden"] and not early["pills"][0]["shown"] > 0.05,
                  f"{early['needle']} {early['pills']}")
    harness.check("late the needle is in view, marked in the accent, with the found words said",
                  late["needle"]["text"] == "The secret code is 4172" and late["needle"]["isFound"] and not late["needle"]["isHidden"]
                  and late["needle"]["colour"] == page_probe.rgb(page_probe.ACCENT) and late["pills"][0]["text"] == "Found it" and late["pills"][0]["shown"] > 0.95,
                  f"{late['needle']} {late['pills']}")
    missed_data = _change_screen(_make_data(placed=True), "search", "haystack", {"needle": "The secret code is 4172", "found": False, "missing_words": "Missed it"})
    missed = _read_page(event_list=event_list, time=8.7, data=missed_data)
    if missed:
        harness.check("a needle that was not found stays grey and the missing words are said", not missed["needle"]["isFound"] and missed["pills"][0]["text"] == "Missed it"
                      and missed["pills"][0]["shown"] > 0.95, f"{missed['needle']} {missed['pills']}")
    pending_data = _change_screen(_make_data(placed=True), "search", "haystack", {"needle": "The secret code is 4172", "pending": True})
    pending = _read_page(event_list=event_list, time=8.7, data=pending_data)
    if pending:
        harness.check("a trial with no result yet marks nothing and writes no result words", not pending["needle"]["isFound"] and not pending["pills"],
                      f"{pending['needle']} {pending['pills']}")


def test_an_app_screen_lights_its_steps_one_after_another():
    event_list = [_event(1, "screen", ["build"])]
    series = _read_series(event_list=event_list, second_list=[0.1, 1.7, 2.1, 2.9], data=_make_data(placed=True))
    if not series:
        return
    accent = page_probe.rgb(page_probe.ACCENT)
    box_list_series = [[box for box in read["boxes"] if box["shown"] > 0.05] for read in series]
    harness.check("the screen draws the back end, the front end and the three steps, each with its title",
                  [box["text"] for box in box_list_series[0]] == ["Recipe server", "Web page", "Sign in", "Pick a recipe", "Shopping list"], str(box_list_series[0]))
    lit_counts = [sum(1 for box in box_list[2:] if box["border"] == accent) for box_list in box_list_series]
    harness.check("no step is lit at first, then one, two and three of them one after another", lit_counts == [0, 1, 2, 3], str(lit_counts))
    harness.check("the back end is not lit at the very start and is lit once the picture is under way",
                  box_list_series[0][0]["border"] != accent and box_list_series[1][0]["border"] == accent, str([box_list[0]["border"] for box_list in box_list_series]))


def test_a_phone_game_screen_runs_and_its_score_counts_the_obstacles_it_cleared():
    event_list = [_event(1, "screen", ["game"])]
    second_list = [0.5, 2.0, 4.0, 8.7]
    series = _read_series(event_list=event_list, second_list=second_list, data=_change_screen(_make_data(placed=True), "game", "phone_game", {"score_label": "Points"}))
    if not series:
        return
    score_list = [int(next(box["text"] for box in read["boxes"] if box["text"].startswith("Points ")).split()[1]) for read in series]
    harness.check("the score starts at 0 and rises as obstacles are cleared", score_list == [0, 1, 3, 6], str(score_list))


def test_a_picture_screen_with_a_step_of_five_words_or_a_needle_too_long_is_refused():
    example = _read_contract().example
    scene = {"slug": "lx-refuse", "duration": 4.0, "animations": [{"index": 1, "start": 0.0, "end": 3.4}]}
    for name, screen_id, key, value in (("an app step of five words", "build", "app", {"backend": "Server", "frontend": "Page", "steps": ["one two three four five", "ok"]}),
                                        ("a needle of 45 characters", "search", "haystack", {"needle": "x" * 45}),
                                        ("an app of one step", "build", "app", {"backend": "Server", "frontend": "Page", "steps": ["only"]})):
        data = _change_screen(json.loads(json.dumps(example["data"])), screen_id, key, value)
        spec = {"template": "laptop_xray", "header": "My laptop", "web_data": data, "animations": [{"animation": 1, "events": [{"action": "screen", "targets": [screen_id]}]}]}
        _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene, resolution=FRAME_SIZE["wide"], fps=FPS)
        harness.check(f"{name} fails the compile", not report.ok, report.render_summary())
    ok_data = _change_screen(json.loads(json.dumps(example["data"])), "build", "app", {"backend": "Server", "frontend": "Page", "steps": ["one two three four", "ok"]})
    spec = {"template": "laptop_xray", "header": "My laptop", "web_data": ok_data, "animations": [{"animation": 1, "events": [{"action": "screen", "targets": ["build"]}]}]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene, resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("a step of four words is accepted", report.ok, report.render_summary())


def _check_every_word_is_inside_and_apart(format_name: str) -> None:
    # the filled laptop with its number on the screen, and the one with a trial and its stamp: both with every part of the example on view
    scene = [_event(1, "show", ["gpu", "cpu", "ram", "power", "model"]), _event(1, "label", ["gpu"]), _event(1, "label", ["ram"]), _event(1, "label", ["model"]),
             _event(2, "fill", ["oncard", "inram"]), _event(2, "screen", ["speed"])]
    trial = [_event(1, "show", ["gpu", "cpu", "ram", "power"]), _event(1, "screen", ["trial"]), _event(2, "stamp", ["pending"])]
    picture = lambda screen_id: [_event(1, "show", ["gpu", "cpu", "ram", "power"]), _event(1, "screen", [screen_id])]
    width, height = FRAME_SIZE[format_name]
    for name, event_list, data in (("the filled laptop", scene, _make_data()), ("the trial with its stamp", trial, _make_data(placed=True)),
                                   ("the haystack", picture("search"), _make_data(placed=True)), ("the app being built", picture("build"), _make_data(placed=True)),
                                   ("the phone game", picture("game"), _make_data(placed=True))):
        result = _read_page(event_list=event_list, time=8.7, format_name=format_name, data=data)
        if not result:
            continue
        outside = [word["text"] for word in result["words"] if not _is_inside(word["box"], 0, 0, width, height)]
        harness.check(f"{format_name}: {name}: no word stands outside the frame", not outside, str(outside))
        harness.check(f"{format_name}: {name}: words are on the screen", len(result["words"]) >= 5, str(len(result["words"])))
        harness.check(f"{format_name}: {name}: no word stands on another word", not _find_overlaps(result["words"]), str(_find_overlaps(result["words"])))
        if format_name == "tall":
            safe = [word["text"] for word in result["words"] if not _is_inside(word["box"], *TALL_SAFE_AREA)]
            harness.check(f"tall: {name}: every word stands inside the area the phone's player leaves free", not safe, str(safe))


def test_in_a_wide_video_every_word_stands_inside_the_frame_and_apart_from_the_others():
    _check_every_word_is_inside_and_apart(format_name="wide")


def test_in_a_tall_video_every_word_stands_inside_the_safe_area_and_apart_from_the_others():
    _check_every_word_is_inside_and_apart(format_name="tall")


@lru_cache(maxsize=2)
def _render_example(format_name: str) -> Path:
    """Render the contract's example through the program's own steps, with the keyframes and the layout report and no film, and give
    me the scene's folder."""

    example = _read_contract().example
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "laptop_xray", "header": "", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": f"lx-{format_name}", "duration": ANIMATION_SECONDS * len(number_list) + 0.6,
             "animations": [{"index": number, "start": ANIMATION_SECONDS * index, "end": ANIMATION_SECONDS * (index + 1)} for index, number in enumerate(number_list)]}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE[format_name], fps=FPS)
    harness.check(f"the {format_name} laptop scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    if format_name == "tall":
        timeline["presenterFace"] = presenter_place_service.find_scene_presenter_face(
            presenter="young-woman", format_name="shorts", kind_name="video", template="agenda")
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"the {format_name} laptop scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def _check_the_render(format_name: str) -> None:
    scene_dir = _render_example(format_name=format_name)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    if not keyframe_list:
        harness.check(f"the {format_name} laptop render left its keyframes", False, str(scene_dir))
        return
    animation_count = len({event["animation"] for event in _read_contract().example["events"]})
    harness.check(f"{format_name}: the render keeps one picture per animation", len(keyframe_list) == animation_count,
                  f"{len(keyframe_list)} of {animation_count}")
    last = np.asarray(Image.open(keyframe_list[-1]).convert("RGB")).astype(int)
    harness.check(f"{format_name}: the last picture is drawn, not an empty frame", float(last.std()) > 20.0, f"spread {last.std():.1f}")
    harness.check(f"{format_name}: the laptop is a light picture, never a dark one", float(last.mean()) > 150.0, f"mean {last.mean():.0f}")
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check(f"{format_name}: the scene check finds no fault in the laptop's layout", layout_report.ok,
                  str([(finding.code, finding.detail) for finding in layout_report.findings])[:800])
    text_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    width, height = FRAME_SIZE[format_name]
    drawn = [text for text in text_list if text["text"] and text["box"][3] > text["box"][1]]
    off_frame = [text["id"] for text in drawn if text["box"][0] < -EDGE_PX or text["box"][1] < -EDGE_PX or text["box"][2] > width + EDGE_PX or text["box"][3] > height + EDGE_PX]
    harness.check(f"{format_name}: no word stands outside the frame", not off_frame, str(off_frame))
    if format_name == "tall":
        small_list = [f"{text['id']} {text['screenLineHeightPx'] / 1.2:.0f} px" for text in drawn
                      if text["id"] != "header" and text["screenLineHeightPx"] / 1.2 < TALL_MIN_WORD_PX - 0.5]
        harness.check("tall: every word of the laptop is at least 28 px", not small_list, str(small_list))


def test_a_wide_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="wide")


def test_a_tall_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="tall")


def _check_the_stills(format_name: str) -> None:
    # the example's animations: 1 opens the laptop and brings the file in, 2 fills the card and main memory, 3 spills and shows the trial with its stamp
    scene_dir = _render_example(format_name=format_name)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    if len(keyframe_list) < 3:
        harness.check(f"{format_name}: the render left a picture for each animation of the example", False, str(len(keyframe_list)))
        return
    picture_list = [np.asarray(Image.open(path).convert("RGB")).astype(float) for path in keyframe_list]
    width, height = FRAME_SIZE[format_name]
    middle = (slice(height // 5, height * 4 // 5), slice(width // 5, width * 4 // 5))
    distance = lambda first, second: float(np.abs(first[middle] - second[middle]).mean())
    opening, filled, trial = picture_list[0], picture_list[1], picture_list[2]
    harness.check(f"{format_name}: the opening, the filled laptop and the trial are three different pictures",
                  distance(opening, filled) > 4 and distance(opening, trial) > 4 and distance(filled, trial) > 4,
                  f"{distance(opening, filled):.1f} {distance(opening, trial):.1f} {distance(filled, trial):.1f}")
    snapshot_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"]
    id_list = [{text["id"] for text in snapshot["texts"] if text["text"]} for snapshot in snapshot_list]
    harness.check(f"{format_name}: the filled laptop's snapshot lists the keys of both parts", {"legend:oncard:gpu", "legend:inram:ram"} <= id_list[1], str(sorted(id_list[1])))
    harness.check(f"{format_name}: the last snapshot lists the spill's key and the stamp", {"legend:longer:ram", "stamp:pending"} <= id_list[2], str(sorted(id_list[2])))


def test_a_wide_render_draws_the_opening_the_filled_laptop_and_the_spill_with_the_trial():
    _check_the_stills(format_name="wide")


def test_a_tall_render_draws_the_opening_the_filled_laptop_and_the_spill_with_the_trial():
    _check_the_stills(format_name="tall")


def test_a_second_number_screen_replaces_the_first_and_shows_its_own_value_to_the_scenes_end_defect():
    # Defect: after a screen "222 tokens a second reading", an event that showed a second number screen left the glass blank for seconds and its "36.2" never came.
    # Fix: every screen with a number gets its own first value when it is first shown, not only the first number screen of the data.
    data = _make_data(placed=True)
    data["screens"].insert(0, {"id": "reading", "number": {"value": 222, "unit": "tokens a second reading"}})
    event_list = [_event(1, "screen", ["reading"]), _event(2, "screen", ["speed"])]
    series = _read_series(event_list=event_list, second_list=[2.5, 5.5, 8.7], data=data)
    if not series:
        return
    shown_texts = [[number["text"] for number in read["numbers"] if number["shown"] > 0.5] for read in series]
    harness.check("the first number screen shows 222, then the second shows 36.2 and keeps it to the scene's end", shown_texts == [["222"], ["36.2"], ["36.2"]], str(shown_texts))


def test_a_phone_game_with_its_score_switched_off_shows_no_score_text_and_the_default_still_shows_it():
    event_list = [_event(1, "screen", ["game"])]
    score_words = lambda result: [box["text"] for box in result["boxes"] if box["text"].startswith("Score") and box["shown"] > 0.05]
    off = _read_page(event_list=event_list, time=8.7, data=_change_screen(_make_data(placed=True), "game", "phone_game", {"show_score": False}))
    plain = _read_page(event_list=event_list, time=8.7, data=_change_screen(_make_data(placed=True), "game", "phone_game", {}))
    if not (off and plain):
        return
    harness.check("with show_score off the phone game draws no score text", not score_words(off) and not [word for word in off["words"] if "Score" in word["text"]], str(off["boxes"]))
    harness.check("with show_score left out the score still counts on the phone", len(score_words(plain)) == 1, str(plain["boxes"]))
    field = _read_contract().data_schema["properties"]["screens"]["items"]["properties"]["phone_game"]["properties"]["show_score"]
    harness.check("the contract offers show_score as a switch that is on by default", field["type"] == "boolean" and field["default"] is True, str(field))


def test_the_page_behind_the_laptop_is_the_floors_cool_light_colour_whatever_tint_the_videos_look_has_defect():
    # Defect: the scene's closing fade went through the video look's warm cream, a washed tint the laptop's cool floor does not have.
    # Fix: the laptop's page sets its own cool light background, which the fade ends in (the fade itself is the shared page kit's: `#stage` goes clear).
    result = _read_page(event_list=[_event(1, "show", ["gpu", "cpu", "ram"])], time=8.7, style={"BACKGROUND": "#f7f3e8"})
    if not result:
        return
    for name in ("background", "rootBackground"):
        red, green, blue = [int(value) for value in re.findall(r"\d+", result[name])[:3]]
        harness.check(f"the {name} is light and not warm: blue is at least red", min(red, green, blue) >= 220 and blue >= red, result[name])


def _check_a_stamp_stands_below_the_picture(format_name: str) -> None:
    pending_data = _change_screen(_make_data(placed=True), "search", "haystack", {"needle": "The secret code is 4172", "pending": True})
    for name, screen_id, data in (("the app being built", "build", _make_data(placed=True)), ("the phone game", "game", _make_data(placed=True)),
                                  ("the haystack", "search", _make_data(placed=True)), ("the haystack with no result yet", "search", pending_data)):
        event_list = [_event(1, "screen", [screen_id]), _event(2, "stamp", ["pending"])]
        result = _read_page(event_list=event_list, time=8.7, format_name=format_name, data=data)
        if not result:
            continue
        stamp = next((one for one in result["stamps"] if one["shown"] > 0.95), None)
        harness.check(f"{format_name}: {name}: the stamp is on the glass and the picture is drawn", stamp is not None and len(result["pictureBoxes"]) == 1, str(result["stamps"]))
        if stamp is None or not result["pictureBoxes"]:
            continue
        picture = result["pictureBoxes"][0]
        harness.check(f"{format_name}: {name}: the stamp stands below the picture, not over it", stamp["box"]["top"] >= picture["bottom"] - 1,
                      f"stamp top {stamp['box']['top']:.0f}, picture bottom {picture['bottom']:.0f}")
        covered = [pair for pair in _find_overlaps(result["words"]) if "Result pending" in pair]
        harness.check(f"{format_name}: {name}: the stamp stands on none of the picture's words or boxes", not covered, str(covered))


def test_a_wide_stamp_on_a_picture_screen_stands_below_the_picture_defect():
    # Defect: the "RESULT PENDING" stamp lay across the bottom of the app screen's boxes and the phone's bottom.
    # Fix: a picture a stamp lands on ends above a room of its own, and the stamp is sized to stand in that room.
    _check_a_stamp_stands_below_the_picture(format_name="wide")


def test_a_tall_stamp_on_a_picture_screen_stands_below_the_picture_defect():
    # Defect: the "RESULT PENDING" stamp lay across the bottom of the app screen's boxes and the phone's bottom.
    # Fix: a picture a stamp lands on ends above a room of its own, and the stamp is sized to stand in that room.
    _check_a_stamp_stands_below_the_picture(format_name="tall")


def test_a_needle_with_no_result_yet_stands_out_without_being_marked_found_defect():
    # Defect: a needle line with no result yet was barely larger than the grey filler lines around it.
    # Fix: it gets the accent colour, bold letters and a light band, but never the found mark or the result words.
    pending_data = _change_screen(_make_data(placed=True), "search", "haystack", {"needle": "The secret code is 4172", "pending": True})
    result = _read_page(event_list=[_event(1, "screen", ["search"])], time=8.7, data=pending_data)
    if not result:
        return
    needle = result["needle"]
    harness.check("the pending needle is in the accent colour and bold", needle["colour"] == page_probe.rgb(page_probe.ACCENT) and needle["weight"] >= 700, str(needle))
    harness.check("the pending needle has a light band behind it", result["bandOpacity"] > 0.1, str(result["bandOpacity"]))
    harness.check("the pending needle is still not marked as found and no result words are said", not needle["isFound"] and not result["pills"], str(result["pills"]))


def test_the_card_bracket_under_the_file_goes_once_the_parts_are_placed_defect():
    # Defect: a "4 GB" bracket stayed under the model file's card for the whole video, unexplained, after the parts were placed.
    # Fix: the bracket is hidden from the moment the last fill ends, and from the start when every part is already placed.
    event_list = [_event(1, "show", ["gpu", "cpu", "ram", "model"]), _event(1, "label", ["model"]), _event(2, "fill", ["oncard", "inram"])]
    series = _read_series(event_list=event_list, second_list=[2.5, 5.0, 8.7])
    if not series:
        return
    visible = [bool(read["bracket"]) and not read["bracket"]["isHidden"] and read["bracket"]["shown"] > 0.5 for read in series]
    harness.check("the bracket shows while the file is bigger than the card and the parts are not all in, and is gone once they are", visible == [True, True, False], str(visible))
    filled_data = _make_data()
    filled_data["start"] = "filled"
    filled = _read_page(event_list=event_list, time=0.0, data=filled_data)
    placed = _read_page(event_list=event_list, time=2.5, data=_make_data(placed=True))
    if filled and placed:
        harness.check("a scene that starts filled, or has every part placed, shows no bracket", filled["bracket"]["isHidden"] and placed["bracket"]["isHidden"],
                      f"{filled['bracket']} {placed['bracket']}")
