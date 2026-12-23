"""What the moving pictures (`motion`) and the people in a 3D place (`scene_3d`) mark and answer for the studio: a bubble picks its own words, a bare place
picks its photo, and the camera stands still after a person was pulled. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail
on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))
PIXEL = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'><rect width='200' height='200' fill='teal'/></svg>"
PICTURES = {"sceneries": [{"src": PIXEL, "animation": 1}],
            "objects": [{"id": "cup", "src": PIXEL, "width": 200, "height": 200, "x": 500, "y": 700, "label": "Cup"}],
            "moves": [{"object": "cup", "animation": 1, "kind": "say", "text": "Hello"}, {"object": "cup", "animation": 2, "kind": "think", "text": "Hm"}]}
PEOPLE = json.loads((config.WEB_TEMPLATES_DIR / "scene_3d.contract.json").read_text(encoding="utf-8"))["example"]
STANDING = {**PEOPLE["data"], "moves": [], "shots": [{"animation": 1, "size": "close", "on": ["lena"]}]}

MARK_SCRIPT = """
  const readMark = (selector) => { const element = document.querySelector(selector); return element && [element.dataset.field, element.dataset.fieldText, element.dataset.fieldGround]; };
  return {bubble: readMark(".bubble"), cloud: readMark(".think-cloud"), place: readMark(".scenery")};
"""


def test_a_bubble_and_the_bare_place_are_marked_defect():
    # Defect: a click on a bubble or on the photo of the place picked nothing, so neither could be changed on the picture.
    # Fix: a bubble is marked with its words, the photo as a ground whose double-click chooses another picture.
    case_list = [make_case("motion", PICTURES, [(1, {"action": "show", "targets": ["cup"]})], MARK_SCRIPT, time=1.5, resolution=frame) for _, frame in FRAMES]
    for (name, _), found in zip(FRAMES, probe(case_list)):
        harness.check(f"the bubble holds its words' box, {name}", found["bubble"][:2] == ["moves.0", "moves.0.text"], str(found))
        harness.check(f"the thought holds its words' box, {name}", found["cloud"][:2] == ["moves.1", "moves.1.text"], str(found))
        harness.check(f"the photo of the place is a ground, {name}", found["place"][0] == "sceneries.0" and found["place"][2] == "yes", str(found))


VIEW_SCRIPT = """
  const answer = window.D2V.readDrag("people.0", {dx: 120, dy: 0, x: 0, y: 0});
  const label = document.querySelector('.name-label[data-field="people.0"]').getBoundingClientRect();
  return {view: answer && answer.holds_view, x: answer && answer["people.0.x"], left: label.left + label.width / 2};
"""


def test_a_pulled_person_stays_where_they_are_let_go_defect():
    # Defect: the camera framed the people anew after the drop, so a pulled person stood somewhere else than under the pointer.
    # Fix: the pull's answer holds the view of that moment, and the page draws with a view it is given back.
    events = [(1, {"action": "show", "targets": ["lena", "omar"]})]
    first_list = probe([make_case("scene_3d", STANDING, events, VIEW_SCRIPT, time=2.8, resolution=frame) for _, frame in FRAMES])
    held_case_list = []
    for (name, frame), found in zip(FRAMES, first_list):
        harness.check(f"the pull holds the view, {name}", bool(found["view"]), str(found))
        moved = {**STANDING, "people": [{**STANDING["people"][0], "x": found["x"]}, *STANDING["people"][1:]]}
        script = f"window.D2V.holdView({json.dumps(found['view'])}); await window.D2V.seek(2.8);" + VIEW_SCRIPT
        held_case_list.append(make_case("scene_3d", moved, events, script, time=2.8, resolution=frame))
    for (name, _), before, after in zip(FRAMES, first_list, probe(held_case_list)):
        harness.check(f"the person moved with the pointer, {name}", abs(after["left"] - before["left"] - 120) < 30, f"{before} {after}")


TITLE_SCRIPT = """
  const title = getComputedStyle(document.querySelector(".d2v-header"));
  const read = (colour) => colour.match(/[\\d.]+/g).slice(0, 3).map(Number);
  return {ink: read(title.color), card: read(title.backgroundColor)};
"""


def _find_contrast(first: list[float], second: list[float]) -> float:
    """Give me the contrast ratio of two colours, each [red, green, blue] from 0 to 255, from 1 to 21."""

    lightness = []
    for colour in (first, second):
        red, green, blue = [(part / 255 / 12.92) if part / 255 <= 0.04045 else ((part / 255 + 0.055) / 1.055) ** 2.4 for part in colour]
        lightness.append(0.2126 * red + 0.7152 * green + 0.0722 * blue)

    return (max(lightness) + 0.05) / (min(lightness) + 0.05)


def test_the_title_on_a_card_of_its_own_is_readable_in_every_frame_and_look_defect():
    # Defect: in a tall video the 3D scene's title was white on its white card, and in a light look the hosts' title was dark on its dark
    # card: the tall title takes the look's ink. Fix: a title with a card of its own keeps the ink made for that card.
    hosts = json.loads((config.WEB_TEMPLATES_DIR / "hosts.contract.json").read_text(encoding="utf-8"))["example"]["data"]
    light_look = {"BACKGROUND": "#f7f3e8", "TEXT": "#111827", "HEADER": "#111827"}
    case_list = [("scene_3d", STANDING, {"action": "show", "targets": ["lena"]}, None), ("hosts", hosts, {"action": "show"}, light_look)]
    for name, frame in FRAMES:
        found_list = probe([make_case(tool, data, [(1, event)], TITLE_SCRIPT, time=2.8, resolution=frame, style=style)
                            for tool, data, event, style in case_list])
        for (tool, *_), found in zip(case_list, found_list):
            contrast = _find_contrast(first=found["ink"], second=found["card"])
            harness.check(f"the title of {tool} is readable, {name}", contrast >= 7, f"{contrast:.1f}: {found}")


HEIGHT_SCRIPT = """
  const mark = [...document.querySelectorAll('[data-field="people.0"]')].filter((element) => !element.classList.contains("name-label"))
    .map((element) => element.getBoundingClientRect().height);
  return Math.max(...mark);
"""


def test_a_person_is_large_in_a_close_shot_of_a_tall_frame_defect():
    # Defect: people were tiny in a tall frame, with empty ground and sky above and below them. Fix: the camera stands nearer there.
    [height] = probe([make_case("scene_3d", STANDING, [(1, {"action": "show", "targets": ["lena"]})], HEIGHT_SCRIPT, time=2.8, resolution=TALL)])
    harness.check("the person fills at least half of the height", height >= 960, str(height))
    harness.check("the person is whole in the frame", height <= 1700, str(height))
