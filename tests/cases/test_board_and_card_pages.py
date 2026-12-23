"""The `chalkboard` and `text_card` pages as a person builds with them: a thing put somewhere by hand keeps its size, a new thing takes free
room, an arrow starts and ends at its two things, a line alone on a board is drawn, and a quote's photo takes a click. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from models.validation_report import ValidationReport
from services import web_template_contract_service
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

BOXES_SCRIPT = """
  const boxOf = (element) => {const {left, top, right, bottom} = element.getBoundingClientRect(); return {left, top, right, bottom};};
  return {boxes: Object.fromEntries([...document.querySelectorAll("[data-piece]")].filter((element) => element.querySelector("path"))
                                    .map((element) => [element.getAttribute("data-piece"), boxOf(element)])),
          inked: [...document.querySelectorAll("[data-piece]")].filter((element) => [...element.querySelectorAll("path")]
                    .some((path) => Number(getComputedStyle(path).opacity) > 0 && parseFloat(path.style.strokeDashoffset) < 1)).map((element) => element.getAttribute("data-piece")),
          places: window.D2V.readBoardPlaces ? window.D2V.readBoardPlaces() : null};
"""
CHART = {"id": "sales", "chart": {"kind": "bar_chart", "names": ["A", "B", "C"], "values": [3, 5, 2]}, "stage": 1}
PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"


def probe_board(data, targets, resolution=WIDE, arrows=()):
    """Give me where every piece of this board stands at the end of its scene, or nothing when the page was not drawn."""

    events = [(1, {"action": "write", "targets": targets})] + ([(2, {"action": "arrow", "targets": list(arrows)})] if arrows else [])
    [found] = probe([make_case("chalkboard", data, events, BOXES_SCRIPT, time=8.9, resolution=resolution)])
    return found


def is_apart(first, second, gap=0):
    """Do the two boxes lie apart by at least `gap` pixels?"""

    return (first["right"] + gap <= second["left"] or second["right"] + gap <= first["left"]
            or first["bottom"] + gap <= second["top"] or second["bottom"] + gap <= first["top"])


def is_on_board(box, resolution):
    """Does the box lie inside the frame?"""

    return box["left"] >= 0 and box["top"] >= 0 and box["right"] <= resolution[0] and box["bottom"] <= resolution[1]


def test_a_thing_put_somewhere_by_hand_keeps_the_size_it_had_defect():
    # Defect: a pulled bar chart grew to twice its size and past the board, since a thing with its own place was drawn as large as an empty board allows.
    # Fix: the page says each thing's place and `size`, both are kept with the pull, and a thing never grows larger than the board.
    for name, resolution in (("wide", WIDE), ("tall", TALL)):
        data = {"cells": [CHART, {"id": "rain", "text": "Rain cloud", "stage": 2}], "sentences": [{"id": "s", "text": "Water goes up, then falls."}]}
        targets = ["sales", "rain", "s"]
        before = probe_board(data, targets, resolution)
        if not before:
            continue
        places = before["places"]
        harness.check(f"{name}: the page says where each thing stands and how large it is written", bool(places) and set(places) == {"cell:sales", "cell:rain", "sentence:s"}, str(places))
        if not places:
            continue
        kept = {"cells": [{**cell, **places[f"cell:{cell['id']}"]} for cell in data["cells"]],
                "sentences": [{**data["sentences"][0], **places["sentence:s"]}]}
        after = probe_board(kept, targets, resolution)
        for piece in ("cell:sales", "cell:rain", "sentence:s"):
            off = max(abs(before["boxes"][piece][side] - after["boxes"][piece][side]) for side in ("left", "top", "right", "bottom"))
            harness.check(f"{name}: {piece} stands and is as large as before", off <= 3, f"{off:.1f} px off")
        alone = probe_board({"cells": [{**CHART, "at": [0.6, 0.5]}]}, ["sales"], resolution)
        harness.check(f"{name}: a chart with a place and no size stays on the board", is_on_board(alone["boxes"]["cell:sales"], resolution), str(alone["boxes"]["cell:sales"]))


def test_an_arrow_starts_and_ends_at_its_two_things_on_the_board_defect():
    # Defect: with a formula between two words the arrow bent far off, left the board, and ended in empty space.
    # Fix: when the arch over the things in its way does not fit, the arrow takes the shortest bend that stays on the board, from edge to edge.
    for name, places in (("a formula on the way down", ([0.25, 0.17], [0.42, 0.57], [0.73, 0.77])),("a word above the row", ([0.15, 0.08], [0.45, 0.1], [0.85, 0.12])),
                         ("a row at the foot of the board", ([0.15, 0.9], [0.5, 0.92], [0.85, 0.9]))):
        cells = [{"id": "rain", "text": "Rain cloud", "stage": 1, "at": places[0], "size": 0.8}, {"id": "mid", "math": "H2O -> H2 + O2", "stage": 2, "at": places[1], "size": 0.8},
                 {"id": "sun", "text": "Evaporation","stage": 3, "at": places[2], "size": 0.8}]
        found = probe_board({"cells": cells, "arrows": [{"from": "rain", "to": "sun"}]}, ["rain", "mid", "sun"], arrows=["rain->sun"])
        if not found:
            continue
        arrow, rain, sun, middle = (found["boxes"][piece] for piece in ("arrow:rain->sun", "cell:rain", "cell:sun", "cell:mid"))
        harness.check(f"{name}: the arrow stays on the board", is_on_board(arrow, WIDE), str(arrow))
        harness.check(f"{name}: it ends within 70 px of the last word", sun["left"] - arrow["right"] <= 70 and arrow["top"] - sun["bottom"] <= 70 and sun["top"] - arrow["bottom"] <= 70, f"{arrow} {sun}")
        harness.check(f"{name}: it starts within 70 px of the first word", arrow["left"] - rain["right"] <= 70 and arrow["top"] - rain["bottom"] <= 70 and rain["top"] - arrow["bottom"] <= 70, f"{arrow} {rain}")
        harness.check(f"{name}: the thing between them is drawn", middle["right"] > middle["left"], str(middle))


def test_an_arrow_between_two_things_that_stand_close_stays_between_them_defect():
    # Defect: between two words closer than the arrow's own margins the arrow ran backwards, across the word it left.
    # Fix: the arrow then goes from frame to frame, the meanings left out, with margins that fit the gap.
    cells = [{"id": "du", "text": "du", "note": "you", "frame": "box", "stage": 1, "at": [0.66, 0.54], "size": 1.15},
             {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "stage": 2, "at": [0.816, 0.269], "size": 1.15}]
    found = probe_board({"cells": cells, "arrows": [{"from": "du", "to": "wir"}]}, ["du", "wir"], arrows=["du->wir"])
    if found:
        arrow, frame, word = (found["boxes"][piece] for piece in ("arrow:du->wir", "frame:du", "cell:du"))
        harness.check("the arrow does not cross the word it leaves", is_apart(arrow, word), f"{arrow} {word}")
        harness.check("it reaches no deeper than its head into the frame", arrow["bottom"] <= frame["top"] + 30, f"{arrow} {frame}")


def test_an_arrow_beside_a_column_points_at_the_word_below_defect():
    # Defect: past a thing between two words of a column, the arrow's head pointed down beside the lower word, at bare board.
    # Fix: the arrow bends round the thing in its way and its head points at the word.
    cells = [{"id": "ich", "text": "ich", "note": "I", "frame": "box", "stage": 1, "at": [0.31, 0.23], "size": 0.8}, {**CHART, "stage": 2, "at": [0.5, 0.52], "size": 0.45},
             {"id": "wir", "text": "wir", "note": "we", "frame": "circle", "stage": 3, "at": [0.3, 0.7], "size": 0.8}]
    script = """
      const lengths = [...document.querySelectorAll('[data-piece="arrow:ich->wir"] path')].map((path) => [path.getPointAtLength(path.getTotalLength() * 0.9), path.getPointAtLength(path.getTotalLength())]);
      return lengths[0].map(({x, y}) => [x, y]);
    """
    events = [(1, {"action": "write", "targets": ["ich", "sales", "wir"]}), (2, {"action": "arrow", "targets": ["ich->wir"]})]
    [found] = probe([make_case("chalkboard", {"cells": cells, "arrows": [{"from": "ich", "to": "wir"}]}, events, script, time=8.9, resolution=TALL)])
    if found:
        (from_x, from_y), (tip_x, tip_y) = found
        middle_x, middle_y = 0.3 * TALL[0], 0.7 * TALL[1]
        towards = (tip_x - from_x) * (middle_x - tip_x) + (tip_y - from_y) * (middle_y - tip_y)
        share = towards / max(1e-6, ((tip_x - from_x) ** 2 + (tip_y - from_y) ** 2) ** 0.5 * ((middle_x - tip_x) ** 2 + (middle_y - tip_y) ** 2) ** 0.5)
        harness.check("the head points at the word, within about 45 degrees", share > 0.7, f"{found}, {share:.2f}")


def test_a_line_alone_on_a_board_is_drawn_defect():
    # Defect: a board with a drawn line and no word was refused, and nothing was drawn, in the played scene either.
    # Fix: a drawn line is content of its own, so a board may hold no word.
    data = {"cells": [], "drawings": [{"id": "line", "points": [[0.2, 0.4], [0.7, 0.45]]}]}
    report = ValidationReport(subject="chalkboard")
    web_template_contract_service.check_scene("chalkboard", data, [{"animation": 1, "action": "write", "targets": ["line"]}], report)
    harness.check("the contract takes a board with a line alone", report.ok, report.render_summary())
    found = probe_board(data, ["line"])
    harness.check("the line is drawn", bool(found) and "drawing:line" in found["inked"], str(found and found["inked"]))


def test_a_new_thing_takes_free_room_beside_the_things_put_by_hand_defect():
    # Defect: a new sentence or chart landed on the words a person had put somewhere, which took no room in the board's rows.
    # Fix: on a board with things put by hand, a new one goes to the nearest free place, smaller where none is large enough, and the others stay.
    placed = [{"id": "rain", "text": "Rain cloud", "stage": 1, "at": [0.25, 0.2], "size": 0.8}, {"id": "mid", "math": "H2O + O2", "stage": 2, "at": [0.45, 0.5], "size": 0.8},
              {"id": "sun", "text": "Evaporation", "stage": 3, "at": [0.7, 0.82], "size": 0.8}]
    for name, resolution in (("wide", WIDE), ("tall", TALL)):
        first = probe_board({"cells": placed}, ["rain", "mid", "sun"], resolution)
        for thing, data, targets in (("a sentence", {"cells": placed, "sentences": [{"id": "s", "text": "Water goes up, then falls back down."}]}, ["s"]),
                                     ("a chart", {"cells": [*placed, {**CHART, "stage": 4}]}, ["sales"]), ("a word", {"cells": [*placed, {"id": "new", "text": "Wind", "stage": 1}]}, ["new"])):
            found = probe_board(data, ["rain", "mid", "sun", *targets], resolution)
            if not found or not first:
                continue
            piece = next(name for name in found["boxes"] if name in {f"cell:{targets[0]}", f"sentence:{targets[0]}"})
            new_box = found["boxes"][piece]
            covered = [other for other in ("cell:rain", "cell:mid", "cell:sun") if not is_apart(new_box, found["boxes"][other])]
            harness.check(f"{name}: {thing} covers nothing", covered == [], f"{new_box} covers {covered}")
            harness.check(f"{name}: {thing} stands on the board", is_on_board(new_box, resolution), str(new_box))
            moved = [other for other in ("cell:rain", "cell:mid", "cell:sun")
                     if max(abs(first["boxes"][other][side] - found["boxes"][other][side]) for side in ("left", "top", "right", "bottom")) > 1]
            harness.check(f"{name}: {thing} moves none of the others", moved == [], str(moved))


def test_the_photo_of_a_quote_is_marked_as_its_photo_defect():
    # Defect: the photo beside a quote took no click. Fix: it is marked with the box that holds it, so a double-click chooses another one.
    data = {"kind": "quote", "text": "Imagination is more important than knowledge.", "author": "Albert Einstein", "face": {"src": PIXEL}}
    script = "return [...document.querySelectorAll('[data-field=\"face\"]')].map((element) => element.getAttribute('data-field-text'));"
    [found] = probe([make_case("text_card", data, [(1, {"action": "show"})], script, time=8.9)])
    harness.check("the photo carries its box", found == ["face.src"], str(found))
