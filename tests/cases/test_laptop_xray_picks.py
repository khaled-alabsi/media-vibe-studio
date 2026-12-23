"""Every word and part a laptop x-ray draws is a thing of its own in the studio, and its example shows every word it holds.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import copy
import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

CONTRACT = json.loads((config.WEB_TEMPLATES_DIR / "laptop_xray.contract.json").read_text(encoding="utf-8"))
DATA = {**copy.deepcopy(CONTRACT["example"]["data"]), "start": "filled"}
FILLED_READ = """
  const isSeen = (element) => { let share = 1; for (let node = element; node?.nodeType === 1; node = node.parentElement) { share *= parseFloat(getComputedStyle(node).opacity); } return share > 0.05 && getComputedStyle(element).visibility !== "hidden"; };
  const at = (x, y) => { for (const element of document.elementsFromPoint(x, y)) { const marked = element.closest("[data-field]"); if (marked && isSeen(marked)) { return [marked.getAttribute("data-field"), marked.getAttribute("data-field-text")]; } } return null; };
  const found = (words) => { const element = [...document.querySelectorAll("#lx *")].filter((one) => one.textContent.trim() === words && isSeen(one)).pop();
    if (!element) { return "not drawn"; } const box = element.getBoundingClientRect(); return at(box.left + box.width / 2, box.top + box.height / 2); };
"""


def read_words(screen_id: str, wanted: dict[str, list[str]], extra: list[tuple[int, dict]] | None = None) -> None:
    script = FILLED_READ + f"return Object.fromEntries({json.dumps(list(wanted))}.map((words) => [words, found(words)]));"
    events = [(1, {"action": "screen", "targets": [screen_id]}), *(extra or [])]
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("laptop_xray", DATA, events, script, resolution=frame)])[0]
        for words, place in wanted.items():
            harness.check(f"a press on “{words}” finds its own box, {frame_name}", found[words] == place, str(found[words]))


def test_every_word_beside_the_screen_is_a_thing_of_its_own_defect():
    # Defect: only the names of the blocks and of the model were marked, so typed words landed elsewhere. Fix: each drawn word opens its own box.
    read_words("speed", {"Qwen3.6 35B A3B": ["model.title", "model.title"], "ByteShape 2.69 bits": ["model.note", "model.note"], "11.7 GB": ["model.gb", "model.gb"],
                         "RTX A2000": ["blocks.0", "blocks.0.title"], "4 GB": ["blocks.0", "blocks.0.gb"], "Core i7": ["blocks.1", "blocks.1.title"], "Main memory": ["blocks.2", "blocks.2.title"],
                         "On the card": ["parts.0", "parts.0.title"], "2.6 GB": ["parts.0.place.0", "parts.0.place.0.gb"], "9.1 GB": ["parts.1.place.0", "parts.1.place.0.gb"],
                         "Power mode": ["dials.0", "dials.0.title"], "Best performance": ["dials.0.positions.1", "dials.0.positions.1.label"],
                         "36.2": ["screens.0", "screens.0.number.value"], "tokens a second": ["screens.0", "screens.0.number.unit"]})


def test_every_word_on_the_screen_is_a_thing_of_its_own_defect():
    # Defect: a double-click on the screen's title was refused with every word of the screen run together. Fix: the title, each line, the pictures' words and the stamp are marked.
    read_words("trial", {"Needle in a haystack": ["screens.1", "screens.1.title"], "Find the hidden fact": ["screens.1", "screens.1.lines.1"], "Result pending": ["stamps.0", "stamps.0.text"]},
               [(2, {"action": "stamp", "targets": ["pending"]})])
    read_words("search", {"The secret code is 4172": ["screens.2", "screens.2.haystack.needle"], "Found it": ["screens.2", "screens.2.haystack.found_words"]})
    read_words("build", {"Recipe server": ["screens.3", "screens.3.app.backend"], "Web page": ["screens.3", "screens.3.app.frontend"], "Pick a recipe": ["screens.3", "screens.3.app.steps.1"]})


def test_a_number_a_spill_or_the_dial_wrote_opens_the_box_it_came_from_defect():
    # Defect: the speed after a spill belongs to the spill, and typed over it would have changed the first speed. Fix: the number is marked with the box it shows.
    script = FILLED_READ + 'return {spilled: found("12.1"), fallen: found("1.4 GB"), name: found("Fell over")};'
    turned = FILLED_READ + 'return found("36.2");'
    spilled, dialled = probe([make_case("laptop_xray", DATA, [(1, {"action": "screen", "targets": ["speed"]}), (2, {"action": "spill", "targets": ["longer"]})], script),
                              make_case("laptop_xray", DATA, [(1, {"action": "screen", "targets": ["speed"]}), (2, {"action": "dial", "targets": ["best"]})], turned)])
    harness.check("the speed after the spill is the spill's", spilled["spilled"] == ["spills.0", "spills.0.speed.value"], str(spilled))
    harness.check("the gigabytes that fell and their name are the spill's", [spilled["fallen"], spilled["name"]] == [["spills.0", "spills.0.gb"], ["spills.0", "spills.0.title"]], str(spilled))
    harness.check("the speed at the dial's position is the position's", dialled == ["dials.0.positions.1", "dials.0.positions.1.speed.value"], str(dialled))


def test_the_dials_speed_shows_when_the_number_screen_comes_back_defect():
    # Defect: after a spill and another screen, the dial brought the number screen back with the spill's speed. Fix: the speed of what brings it back is shown.
    events = [(1, {"action": "screen", "targets": ["speed"]}), (1, {"action": "spill", "targets": ["longer"]}), (2, {"action": "screen", "targets": ["trial"]}), (3, {"action": "dial", "targets": ["best"]})]
    number = probe([make_case("laptop_xray", DATA, events, 'return document.querySelector(".lx-number").textContent;')])[0]
    harness.check("the number is the dial's", number == "36.2", str(number))


def test_the_processors_name_stands_inside_its_box_defect():
    # Defect: the name of the processor lay over the lower edge of its box. Fix: the box is tall enough for a name on two lines.
    data = copy.deepcopy(DATA)
    data["blocks"][1]["title"] = "Core i7-12700H mobile"
    script = 'const [, box] = document.querySelectorAll(".lx-block"); const name = [...document.querySelectorAll(".lx-word")].find((one) => one.textContent.startsWith("Core i7")); return box.getBoundingClientRect().bottom - name.getBoundingClientRect().bottom;'
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        room = probe([make_case("laptop_xray", data, [(1, {"action": "screen", "targets": ["speed"]})], script, resolution=frame)])[0]
        harness.check(f"the name ends above the box's edge, {frame_name}", room >= 4, str(room))


def test_the_bare_ground_of_a_part_finds_the_part_defect():
    # Defect: a tap on the memory or on the screen left the picture. Fix: the whole of a block, of the screen and of the dial is that thing.
    script = FILLED_READ + """const corner = (element, dx, dy) => { const box = element.getBoundingClientRect(); return at(box.right - dx, box.top + dy); };
      const [gpu, cpu, ram] = document.querySelectorAll(".lx-block"); return {ram: corner(ram, 14, 14), gpu: corner(gpu, 14, 14), screen: corner(document.querySelector(".lx-screen"), 12, 12)};"""
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("laptop_xray", DATA, [(1, {"action": "screen", "targets": ["speed"]})], script, resolution=frame)])[0]
        harness.check(f"the ground of each part is the part, {frame_name}", [found["ram"], found["gpu"], found["screen"]] == [["blocks.2", "blocks.2.title"], ["blocks.0", "blocks.0.title"], ["screens.0", "screens.0.title"]], str(found))


def test_a_part_keeps_its_colour_when_the_one_before_it_goes_defect():
    # Defect: colours belonged to the places, so a removed part gave its colour to the next. Fix: the theme colour can be named, and a list keeps each part's colour.
    data = copy.deepcopy(DATA)
    data["parts"] = [{**data["parts"][1], "tint": "blue"}, {**data["parts"][0], "tint": "accent"}]
    script = 'return [...document.querySelectorAll(".lx-legend i")].map((one) => one.style.background || one.style.backgroundColor).slice(0, 2).map(String);'
    colours = probe([make_case("laptop_xray", data, [(1, {"action": "screen", "targets": ["speed"]})], script)])[0]
    harness.check("the theme colour is taken by name", "rgb(37, 99, 235)" in colours and len(set(colours)) == 2, str(colours))
    parts = CONTRACT["data_schema"]["properties"]["parts"]
    harness.check("the colour is chosen in the bar and kept by its part", parts.get("picked_choice") == "tint" and parts["look_of_place"]["tint"][0] == "accent", str(parts.get("look_of_place")))


def test_the_example_shows_every_word_and_the_dial_it_holds_defect():
    # Defect: the memory's and the processor's names and the side dial never showed, since no action of the example brought them in. Fix: it names each of them.
    example = CONTRACT["example"]
    labelled = {target for event in example["events"] if event["action"] == "label" for target in event["targets"]}
    shown = {target for event in example["events"] if event["action"] == "show" for target in event["targets"]}
    harness.check("each block's name comes in", {block["id"] for block in example["data"]["blocks"]} <= labelled, str(labelled))
    harness.check("the dial comes in and turns", {dial["id"] for dial in example["data"]["dials"]} <= shown and any(event["action"] == "dial" for event in example["events"]), str(shown))
    lists = CONTRACT["data_schema"]["properties"]
    harness.check("a new block and a new dial come with the action that shows them", "label" in lists["blocks"].get("comes_with", "") and lists["dials"].get("comes_with") == "show", str(lists["blocks"].get("comes_with")))
    screen = lists["screens"]["items"]["properties"]
    harness.check("a new screen has a title, and what it shows stands open", lists["screens"]["shown_text"] == "title" and screen["title"].get("stands_open") and screen["kind"].get("stands_open"), str(lists["screens"]["shown_text"]))
