"""What the game effects (`pixel_fx`) and the drawing that moves (`svg_drawing`) mark and answer for the studio: an effect is pulled to a place, its drawn
words are a small box of their own, and every piece of a drawing takes the click. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each
test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

FRAMES = (("wide", WIDE), ("tall", TALL))


def _play(*id_list: str) -> list[tuple[int, dict]]:
    """Give me the events that play one effect in each animation, in the order of the ids."""

    return [(number, {"action": "play", "targets": [effect_id]}) for number, effect_id in enumerate(id_list, start=1)]


COUNT = {"effects": [{"id": "count", "effect": "countdown"}]}
AREA_SCRIPT = """
  const areaList = [...document.querySelectorAll("[data-field]")].map((element) => {
    const box = element.getBoundingClientRect();
    return {field: element.dataset.field, textField: element.dataset.fieldText ?? null, words: element.textContent.trim(),
            left: box.left, top: box.top, width: box.width, height: box.height};
  });
"""
PULL_SCRIPT = AREA_SCRIPT + """
  const before = areaList.find((area) => area.field === "effects.0");
  const values = window.D2V.readDrag("effects.0", {dx: 192, dy: -108, x: 0, y: 0});
  const far = window.D2V.readDrag("effects.0", {dx: 9000, dy: 9000, x: 0, y: 0});
  const isDrawn = values !== null && window.D2V.drawDrag("effects.0", values);
  const readBox = () => document.querySelector('[data-field="effects.0"]').getBoundingClientRect();
  const after = readBox();
  window.D2V.drawDrag("effects.0", null, true);
  return {values, far, isDrawn, movedBy: [after.left - before.left, after.top - before.top], backBy: readBox().left - before.left,
          canDrag: window.D2V.canDragField("effects.0")};
"""


def test_an_effect_is_pulled_to_a_place_defect():
    # Defect: an effect stood where two numbers of the form put it, and a pull on the picture moved nothing.
    # Fix: a pull writes the two numbers, and the effect is drawn under the pointer while the pull goes on.
    case_list = [make_case("pixel_fx", COUNT, _play("count"), PULL_SCRIPT, time=2.5, resolution=frame) for _, frame in FRAMES]
    for (name, _), found in zip(FRAMES, probe(case_list)):
        values = found["values"] or {}
        harness.check(f"the page says that an effect moves, {name}", found["canDrag"] is True, str(found))
        harness.check(f"a pull to the right and up writes both places, {name}",
                      0.5 < values.get("effects.0.x", 0) < 1 and 0 < values.get("effects.0.y", 1) < 0.5, str(found))
        harness.check(f"a pull far out stops at the edge, {name}", found["far"] == {"effects.0.x": 1, "effects.0.y": 1}, str(found))
        harness.check(f"the effect is drawn under the pointer, {name}",
                      found["isDrawn"] is True and abs(found["movedBy"][0] - 192) < 14 and abs(found["movedBy"][1] + 108) < 14, str(found))
        harness.check(f"a pull taken back puts it where it was, {name}", abs(found["backBy"]) < 1, str(found))


def test_a_change_of_the_whole_screen_is_not_pulled():
    wipe = {"effects": [{"id": "wipe", "effect": "glitch_wipe"}]}
    [can_drag, values] = probe([make_case("pixel_fx", wipe, _play("wipe"),
                                          'return [window.D2V.canDragField("effects.0"), window.D2V.readDrag("effects.0", {dx: 50, dy: 0, x: 0, y: 0})];', time=0.5)])[0]
    harness.check("a glitch wipe covers the screen and has no place", can_drag is False and values is None, str([can_drag, values]))


def test_the_drawn_words_are_a_small_box_of_their_own_defect():
    # Defect: a double-click on GO! opened a white box as large as the whole effect, with nothing in it.
    # Fix: the words are marked in a box of their own size that holds what is drawn, over the area of the whole effect.
    word_dict = {"countdown": ({}, 2.4, "effects.0.text", "GO!"), "combo": ({"number": 7}, 0.9, "effects.0.text", "COMBO"),
                 "level_up": ({}, 2.0, "effects.0.text", "LEVEL UP!"), "achievement": ({"text": "First win"}, 1.6, "effects.0.text", "FIRST WIN"),
                 "coin_collect": ({"number": 4}, 1.9, "effects.0.number", "4")}
    case_list = [make_case("pixel_fx", {"effects": [{"id": "one", "effect": effect, **extra}]}, _play("one"), AREA_SCRIPT + "return areaList;", time=moment)
                 for effect, (extra, moment, _, _) in word_dict.items()]
    for (effect, (_, _, text_field, words)), area_list in zip(word_dict.items(), probe(case_list)):
        whole = max(area_list, key=lambda area: area["width"] * area["height"])
        typed = next((area for area in area_list if area["textField"] == text_field), None)
        harness.check(f"the words of {effect} are marked with what is drawn", typed is not None and typed["words"] == words, str(area_list))
        harness.check(f"their box is no larger than they are drawn, {effect}", typed is not None and typed["height"] <= 260, str(area_list))
        harness.check(f"the whole {effect} is picked too", whole["field"] == "effects.0" and whole["width"] >= (typed or whole)["width"], str(area_list))


def test_the_counter_of_the_coins_takes_the_click_over_words_behind_it_defect():
    # Defect: a click on the coins' counter picked the title it was drawn over. Fix: of two boxes, the one drawn last is above.
    data = {"effects": [{"id": "title", "effect": "level_up", "x": 0.5, "y": 0.5}, {"id": "coins", "effect": "coin_collect", "x": 0.5, "y": 0.5}]}
    script = AREA_SCRIPT + """
      const counter = areaList.find((area) => area.textField === "effects.1.number");
      const hit = counter && document.elementsFromPoint(counter.left + 20, counter.top + counter.height / 2).find((element) => element.dataset.field);
      return hit ? hit.dataset.field : null;
    """
    [found] = probe([make_case("pixel_fx", data, [(1, {"action": "play", "targets": ["title", "coins"], "step": 0})], script, time=1.9)])
    harness.check("the counter picks the coins", found == "effects.1", str(found))


def test_an_animation_rests_where_its_effect_is_fullest_defect():
    # Defect: an animation with confetti rested on its end, when the paper had fallen, so its picture showed an empty sky.
    # Fix: it rests where the effect is fullest, also for words that leave again.
    data = {"effects": [{"id": "party", "effect": "confetti"}, {"id": "count", "effect": "countdown", "hold": False}, {"id": "coins", "effect": "coin_collect"}]}
    script = "return [1, 2, 3].map((number) => window.D2V.findAnimationMoment(number, number * 3) - (number - 1) * 3);"
    [found] = probe([make_case("pixel_fx", data, _play("party", "count", "coins"), script)])
    harness.check("confetti while the paper is in the air", 0.5 <= found[0] <= 1.1, str(found))
    harness.check("a countdown on its GO!", 2.2 <= found[1] <= 2.6, str(found))
    harness.check("coins while the counter is there", 0.7 <= found[2] <= 2.0, str(found))


PIECE_SCRIPT = """
  const readPlace = (name) => {      // a point the piece itself paints on top
    const group = document.querySelector(`.sd-drawing > svg > g[id="${name}"]`);
    const box = group.getBoundingClientRect();
    for (let row = 1; row < 20; row += 1) {
      for (let column = 1; column < 20; column += 1) {
        const [x, y] = [box.left + (box.width * column) / 20, box.top + (box.height * row) / 20];
        if (group.contains(document.elementFromPoint(x, y))) { return {x, y}; }
      }
    }
    return null;
  };
  const read = (name) => { const place = readPlace(name); return place && window.D2V.readEmptyPlace(place); };
  return {body: read("torso"), leg: read("near-foreleg"), tail: read("curled-tail"), corner: window.D2V.readEmptyPlace({x: 2, y: 2}),
          isGround: document.querySelector('[data-field="src"]').dataset.fieldGround};
"""


def test_every_piece_of_a_drawing_takes_the_click_defect():
    # Defect: a click on a piece that was not in the list picked the whole picture, and nothing said that the piece could move.
    # Fix: the page names the piece under the pointer and gives what makes it move: its place in the list and a move in the animation shown.
    data = {"src": "object:t-rex", "parts": [{"id": "tail", "name": "tail"}]}
    for name, frame in FRAMES:
        [found] = probe([make_case("svg_drawing", data, [(1, {"action": "build"}), (2, {"action": "move", "targets": ["tail"]})], PIECE_SCRIPT, time=5.5, resolution=frame)])
        harness.check(f"a leg is named, {name}", found["leg"] is not None and found["leg"]["words"] == "Make the near foreleg move", str(found))
        harness.check(f"it is written into the list with a move in the animation shown, {name}",
                      found["leg"]["values"] == {"parts.1": {"id": "near-foreleg", "name": "near foreleg"},
                                                 "animations.1.events.1": {"action": "move", "targets": ["near-foreleg"], "motion": "wiggle"}}
                      and found["leg"]["picks"] == "parts.1", str(found))
        harness.check(f"the body is another piece, {name}", found["body"] is not None and "torso" in found["body"]["words"], str(found))
        harness.check(f"a piece in the list and the bare ground make nothing, {name}", found["tail"] is None and found["corner"] is None, str(found))
        harness.check(f"the rest of the drawing is a ground, {name}", found["isGround"] == "yes", str(found))
