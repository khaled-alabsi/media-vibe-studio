"""The tools that play a recording inside a drawing, in the studio: the recording, the words over it and each line is a thing of its own.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, probe_results

FILM = "sample:screen-recording.mp4"
ARCADE = {"marquee": "Game night", "games": [{"id": "snake", "name": "Snake Rush", "src": FILM}, {"id": "long", "name": "Lighthouse Keeper II", "src": FILM}],
          "credit": {"lines": ["Made by", "Claude Haiku 5.5"], "effect": "type"}}
READ_ARCADE = """
  const read = (element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")];
  const sizeOf = (element) => parseFloat(getComputedStyle(element).fontSize) / parseFloat(getComputedStyle(document.querySelector(".am-machine")).width) * 1000;
  const inside = (outer, inner) => inner.getBoundingClientRect().right <= outer.getBoundingClientRect().right + 1;
  const [first, second] = [...document.querySelectorAll(".am-name")];
  return {films: [...document.querySelectorAll(".am-film")].map(read), lines: [...document.querySelectorAll(".am-credit-line")].map(read),
          sizes: [sizeOf(first), sizeOf(second)], fits: inside(document.querySelector(".am-glass"), second),
          sparkIndex: Number(getComputedStyle(document.querySelector(".am-spark")).zIndex) || 0, wordsIndex: Number(getComputedStyle(document.querySelector(".am-credit-line")).zIndex) || 0};
"""


CABINET = {"name": "Snake Rush", "desktop": {"src": FILM}, "phone": {"src": FILM, "colour": "mint"}, "colour": "sky",
           "chips": [{"id": "build", "label": "Build", "value": "9 min", "tone": "pink"}, {"id": "tests", "label": "Tests", "value": "24/24"}],
           "marks": [{"id": "score", "x": 0.3, "y": 0.3, "width": 0.3, "height": 0.2, "label": "Score never moves"}], "stamps": [{"id": "wow", "text": "Works", "mood": "good"}]}
READ_CABINET = """
  const isSeen = (element) => { let share = 1; for (let node = element; node?.nodeType === 1; node = node.parentElement) { share *= parseFloat(getComputedStyle(node).opacity); } return share > 0.05; };
  const at = (x, y) => { const marked = document.elementsFromPoint(x, y).map((element) => element.closest("[data-field]")).find((element) => element && isSeen(element));
                         return marked ? [marked.getAttribute("data-field"), marked.getAttribute("data-field-text")] : null; };
  const boxOf = (selector) => document.querySelector(selector).getBoundingClientRect();
  const middle = (selector) => { const box = boxOf(selector); return at(box.left + box.width / 2, box.top + box.height / 2); };
  const screen = boxOf(".gc-screen");
  const colourOf = (selector) => getComputedStyle(document.querySelector(selector)).backgroundColor;
  return {name: middle(".gc-marquee-text"), corner: at(screen.right - 12, screen.top + 12), middle: at(screen.left + screen.width * 0.45, screen.top + screen.height * 0.4),
          words: middle(".gc-label"), phone: middle(".gc-phone-screen"), phoneBody: middle(".gc-home"), panel: middle(".gc-slot"), chipLabel: middle(".gc-chip-label"), chipValue: middle(".gc-chip-value"),
          stamp: middle(".gc-stamp-text"), pulled: D2V.readDrag("marks.0", {dx: screen.width * 0.1, dy: -screen.height * 0.1, x: 0, y: 0}),
          phoneColour: colourOf(".gc-phone"), chipColour: colourOf(".gc-chip")};
"""


def test_every_part_of_the_game_cabinet_is_a_thing_of_its_own_defect():
    # Defect: only chips and stamps were marked, so words typed on the red circle or on a recording became the game's name. Fix: each part has its own box.
    show = [(1, {"action": "show", "targets": ["build"]}), (2, {"action": "point", "targets": ["score"]})]
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("game_cabinet", CABINET, show, READ_CABINET, resolution=frame)])[0]
        for part, wanted in (("name", ["name", "name"]), ("corner", ["desktop", "desktop.src"]), ("middle", ["marks.0", "marks.0.label"]), ("words", ["marks.0", "marks.0.label"]),
                             ("phone", ["phone", "phone.src"]), ("phoneBody", ["phone", "phone.colour"]), ("panel", ["colour", "colour"]),
                             ("chipLabel", ["chips.0", "chips.0.label"]), ("chipValue", ["chips.0", "chips.0.value"])):
            harness.check(f"a press on the {part} finds its own box, {frame_name}", found[part] == wanted, str(found[part]))
        harness.check(f"a pulled place moves on its recording, {frame_name}", found["pulled"] == {"marks.0.x": 0.4, "marks.0.y": 0.2}, str(found["pulled"]))
        harness.check(f"the phone and a chip have the colours given, {frame_name}", [found["phoneColour"], found["chipColour"]] == ["rgb(183, 236, 213)", "rgb(255, 213, 229)"], str(found))
    stamped = probe([make_case("game_cabinet", CABINET, [(1, {"action": "show", "targets": ["build"]}), (2, {"action": "stamp", "targets": ["wow"]})], READ_CABINET)])[0]
    harness.check("a stamp over the recording is picked, not the recording", stamped["stamp"] == ["stamps.0", "stamps.0.text"], str(stamped["stamp"]))


def test_the_arcade_machine_marks_its_film_and_its_credit_lines_defect():
    # Defect: a click on the playing recording picked nothing, and the credit's lines were one thing. Fix: each is marked, the film with its own box.
    for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
        found = probe([make_case("arcade_machine", ARCADE, [(1, {"action": "select", "targets": ["snake"]}), (2, {"action": "credits"})], READ_ARCADE, resolution=frame)])[0]
        harness.check(f"a film opens its recording, never the game's name, {frame_name}", found["films"] == [["games.0", "games.0.src"], ["games.1", "games.1.src"]], str(found["films"]))
        harness.check(f"each credit line is a thing of its own, {frame_name}", found["lines"] == [["credit.lines.0", "credit.lines.0"], ["credit.lines.1", "credit.lines.1"]], str(found["lines"]))
        harness.check(f"the sparks fly behind the words, {frame_name}", found["sparkIndex"] < found["wordsIndex"], str(found))


def test_a_start_second_past_the_end_of_a_recording_is_refused_in_words_defect():
    # Defect: a start at second 900 of a film of 6.7 seconds was taken without a word, and the film stood still. Fix: the page names the recording, the box and the length.
    box_by_tool = {"arcade_machine": (["games", 1], "Second the recording starts at", "“Brick Smash”"), "game_cabinet": (["phone"], "Second the recording starts at", "on the phone"),
                   "lineup": (["sides", 0], "Second the recording starts at", "“"), "versus": (["sides", 1], "Second the recording starts at", "“"),
                   "screen_recording": ([], "Start second in the recording", "the recording"), "footage_mix": (["footage", 0], "Start second in the clip", "“first-clip”")}
    case_list = []
    for tool, (path, _, _) in box_by_tool.items():
        example = json.loads((config.WEB_TEMPLATES_DIR / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        thing = example["data"]
        for key in path:
            thing = thing[key]
        thing["src"] = FILM
        thing["clip_start"] = 900
        event_list = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"] if event["animation"] <= 3]
        case_list.append(make_case(tool, example["data"], event_list, "return 1;"))
    for (tool, (_, box_title, thing_name)), result in zip(box_by_tool.items(), probe_results(case_list)):
        said = str(result.get("error", ""))
        harness.check(f"{tool}: the refusal names the recording, the box and the length", all(words in said for words in (box_title, thing_name, "900", "6.7 seconds")), str(result)[:300])


def test_one_long_name_leaves_the_other_names_large_defect():
    # Defect: a name of 20 letters made every name of the menu small. Fix: only the long name gets smaller letters.
    found = probe([make_case("arcade_machine", ARCADE, [(1, {"action": "show"})], READ_ARCADE)])[0]
    harness.check("the short name keeps its size", found["sizes"][0] > 38, str(found["sizes"]))
    harness.check("the long name is smaller and stays on the glass", found["sizes"][1] < found["sizes"][0] and found["fits"], str(found))
