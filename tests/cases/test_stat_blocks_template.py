"""The `stat_blocks` page: five blocks lay out in a wide and a tall frame without touching or clipping, the white frame that marks the
number being spoken has room round its words, no frame shows before its first target, and the scene's title stays readable over the
blocks. These cases open pages in a browser, so the unit run stops them as integration cases: `--integration` runs them. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each case fail on them."""

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

from services import web_template_contract_service

FRAME_STROKE_PX = 8                  # the white frame's border, drawn inside its box
FRAME_ROOM_PX = 12                   # the least clear space between a frame's inner edge and the words it marks
TALL_SAFE_TOP_PX = 240               # a Shorts player covers the top 240 px and the bottom 420 px of a tall frame
TALL_SAFE_BOTTOM_PX = 420
TALL_MIN_WORD_PX = 34                # the least a phone reads
EDGE_PX = 2                          # words keep this far from their block's edge

FIVE_BLOCKS = {"blocks": [
    {"id": "plan", "label": "Plan", "numbers": [{"text": "3 min 26 s", "unit": "to write the plan"}]},
    {"id": "build", "label": "Build", "numbers": [{"text": "13 min 6 s", "unit": "to build the game"}]},
    {"id": "fix", "label": "Fix", "numbers": [{"text": "4 min 41 s", "unit": "for the fix round"}]},
    {"id": "tests", "label": "Unit tests", "numbers": [{"text": "10 of 10", "unit": "tests pass"}]},
    {"id": "checklist", "label": "Checklist", "numbers": [{"text": "29 of 34", "unit": "checklist items ticked"}]}]}
FOUR_BLOCKS = {"blocks": FIVE_BLOCKS["blocks"][:3] + [{"id": "tests", "label": "Unit tests: 10 of 10 pass",
                                                       "numbers": [{"text": "29 of 34", "unit": "checklist items ticked"}]}]}
TWO_NUMBER_BLOCKS = {"blocks": [{"id": "short", "label": "1,000 tokens in the prompt",
                                 "numbers": [{"value": 715, "unit": "tokens a second reading"}, {"value": 19.9, "decimals": 1, "unit": "tokens a second writing"}]},
                                {"id": "long", "label": "37,000 tokens in the prompt",
                                 "numbers": [{"value": 1286, "unit": "tokens a second reading"}, {"value": 17.7, "decimals": 1, "unit": "tokens a second writing"}]}]}
SHOW = (1, {"action": "show"})
FOCUS_FIX_AT_3 = (2, {"action": "focus", "targets": ["fix"]})          # animation 2 starts at second 3
FOCUS_TESTS_AT_6 = (3, {"action": "focus", "targets": ["tests"]})      # animation 3 starts at second 6
BEFORE_FIRST_FOCUS = 1.0
JUST_AFTER_FIRST_FOCUS = 3.1

LAYOUT_SCRIPT = """
  const rectOf = (box) => ({left: box.left, top: box.top, right: box.right, bottom: box.bottom});
  const textRect = (element) => { const range = document.createRange(); range.selectNodeContents(element); return rectOf(range.getBoundingClientRect()); };
  const blocks = [...document.querySelectorAll(".sb-block")].map((block) => ({
    box: rectOf(block.getBoundingClientRect()),
    parts: [...block.querySelectorAll(".sb-label, .sb-value, .sb-unit")].map((part) => ({
      cls: part.className, text: part.textContent, box: textRect(part), line: rectOf(part.getBoundingClientRect()),
      size: parseFloat(getComputedStyle(part).fontSize),
      isClipped: part.scrollWidth > part.clientWidth + 1}))}));
  return {blocks, width: innerWidth, height: innerHeight};
"""
FRAME_SCRIPT = """
  const rectOf = (box) => ({left: box.left, top: box.top, right: box.right, bottom: box.bottom});
  const textRect = (element) => { const range = document.createRange(); range.selectNodeContents(element); return rectOf(range.getBoundingClientRect()); };
  const frame = document.querySelector(".sb-focus");
  const frameBox = rectOf(frame.getBoundingClientRect());
  const inside = [...document.querySelectorAll(".sb-number")].filter((holder) => {
    const box = holder.getBoundingClientRect();
    const middleX = (box.left + box.right) / 2; const middleY = (box.top + box.bottom) / 2;
    return middleX > frameBox.left && middleX < frameBox.right && middleY > frameBox.top && middleY < frameBox.bottom; });
  // the words' sides are the letters' own, their top and bottom the line's box (a letter's box adds air a viewer does not see)
  const parts = inside.flatMap((holder) => [...holder.querySelectorAll(".sb-value, .sb-unit")].map((part) => {
    const letters = textRect(part); const line = rectOf(part.getBoundingClientRect());
    return {left: letters.left, right: letters.right, top: line.top, bottom: line.bottom}; }));
  return {labels: [...document.querySelectorAll(".sb-label")].map((label) => rectOf(label.getBoundingClientRect())),
          frame: frameBox, opacity: Number(getComputedStyle(frame).opacity), holderCount: inside.length, parts,
          blocks: [...document.querySelectorAll(".sb-block")].map((block) => rectOf(block.getBoundingClientRect()))};
"""
TITLE_SCRIPT = """
  const band = document.querySelector(".sb-heading");
  if (!band) { return {hasBand: false}; }
  const box = band.getBoundingClientRect();
  const topmost = document.elementFromPoint((box.left + box.right) / 2, (box.top + box.bottom) / 2);
  const textBox = (() => { const range = document.createRange(); range.selectNodeContents(band); return range.getBoundingClientRect(); })();
  return {hasBand: true, text: band.textContent.trim(), isOnTop: band === topmost || band.contains(topmost), top: box.top, bottom: box.bottom,
          textRight: textBox.right, width: innerWidth, fontSize: parseFloat(getComputedStyle(band).fontSize)};
"""


def test_the_contract_allows_five_blocks_and_the_scene_check_accepts_them_defect():
    # Defect: a number scene with five blocks (plan, build, fix, unit tests, checklist) was refused with "blocks: 5 items, at most 4
    # allowed". Fix: the contract's list of blocks holds up to five, and the scene check follows it.
    schema = web_template_contract_service.load_web_template_contracts()["stat_blocks"].data_schema["properties"]["blocks"]
    harness.check("the contract's blocks hold two to five", schema["minItems"] == 2 and schema["maxItems"] == 5, str(schema))
    (found,) = probe([make_case("stat_blocks", FIVE_BLOCKS, [SHOW], LAYOUT_SCRIPT, resolution=WIDE)])
    harness.check("a scene of five blocks compiles and draws five blocks", found is not None and len(found["blocks"]) == 5, str(found)[:200])


def test_five_blocks_stand_inside_their_blocks_without_clipping_in_a_wide_and_a_tall_frame_defect():
    # Defect: the page laid out at most four blocks; five in a tall frame (about 225 px each) would run their label, number and unit
    # into each other and the frame's edge. Fix: a packed size for five blocks in a tall frame, narrower sides in a wide one.
    wide, tall = probe([make_case("stat_blocks", FIVE_BLOCKS, [SHOW], LAYOUT_SCRIPT, time=LATE, resolution=WIDE),
                        make_case("stat_blocks", FIVE_BLOCKS, [SHOW], LAYOUT_SCRIPT, time=LATE, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        harness.check(f"{name}: five blocks are drawn", len(found["blocks"]) == 5, str(len(found["blocks"])))
        for number, block in enumerate(found["blocks"]):
            for part in block["parts"]:
                inside = (part["box"]["left"] >= block["box"]["left"] + EDGE_PX and part["box"]["right"] <= block["box"]["right"] - EDGE_PX
                          and part["box"]["top"] >= block["box"]["top"] + EDGE_PX and part["box"]["bottom"] <= block["box"]["bottom"] - EDGE_PX)
                harness.check(f"{name}: block {number + 1}'s {part['text']!r} stands inside its block with room at its edge", inside,
                              f"{part['box']} in {block['box']}")
                harness.check(f"{name}: block {number + 1}'s {part['text']!r} is not cut off by its column", not part["isClipped"], str(part))
            parts = block["parts"]
            harness.check(f"{name}: block {number + 1}'s lines do not overlap each other",
                          all(first["line"]["bottom"] <= second["line"]["top"] + 1 for first, second in zip(parts, parts[1:])),
                          str([(part["text"], part["line"]["top"], part["line"]["bottom"]) for part in parts]))
    for first, second in zip(tall["blocks"], tall["blocks"][1:]):
        harness.check("tall: a block starts where the one above it ends", abs(second["box"]["top"] - first["box"]["bottom"]) <= 1,
                      f"{first['box']['bottom']} then {second['box']['top']}")
    words = [part for block in tall["blocks"] for part in block["parts"]]
    harness.check(f"tall: every word is at least {TALL_MIN_WORD_PX} px, as a phone reads", all(part["size"] >= TALL_MIN_WORD_PX - 0.5 for part in words),
                  str([(part["text"], part["size"]) for part in words if part["size"] < TALL_MIN_WORD_PX]))
    harness.check("tall: every word stands between the player's top bar and its bottom band",
                  all(part["box"]["top"] >= TALL_SAFE_TOP_PX and part["box"]["bottom"] <= tall["height"] - TALL_SAFE_BOTTOM_PX for part in words),
                  str([(part["text"], part["box"]["top"], part["box"]["bottom"]) for part in words
                       if part["box"]["top"] < TALL_SAFE_TOP_PX or part["box"]["bottom"] > tall["height"] - TALL_SAFE_BOTTOM_PX]))


def _check_the_frame_has_room(name: str, found: dict | None) -> None:
    if not found:
        return
    harness.check(f"{name}: the frame is lit and marks a number", found["opacity"] > 0.9 and found["holderCount"] >= 1, str(found)[:300])
    if not found["parts"]:
        return
    text = {"left": min(part["left"] for part in found["parts"]), "right": max(part["right"] for part in found["parts"]),
            "top": min(part["top"] for part in found["parts"]), "bottom": max(part["bottom"] for part in found["parts"])}
    frame = found["frame"]
    room = {"left": text["left"] - (frame["left"] + FRAME_STROKE_PX), "right": frame["right"] - FRAME_STROKE_PX - text["right"],
            "top": text["top"] - (frame["top"] + FRAME_STROKE_PX), "bottom": frame["bottom"] - FRAME_STROKE_PX - text["bottom"]}
    covered = [label for label in found["labels"] if label["left"] < frame["right"] and label["right"] > frame["left"]
               and label["bottom"] > frame["top"] + FRAME_STROKE_PX and label["top"] < frame["bottom"]]
    harness.check(f"{name}: the frame does not run over a block's label", not covered, f"frame {frame}, labels it covers {covered}")
    harness.check(f"{name}: the frame leaves at least {FRAME_ROOM_PX} px between its inner edge and the words it marks, on every side",
                  all(side >= FRAME_ROOM_PX for side in room.values()), f"room {room}")


def test_the_frame_round_a_number_leaves_room_round_its_words_defect():
    # Defect: the white frame sat 6 px outside the number's column, so "3 min 26 s" and "29 of 34" touched its edge. Fix: the frame is
    # drawn wider and taller than the column, so the words stand clear of it on every side, for a block's one number, its whole row
    # and one of several numbers.
    one = {"action": "focus", "targets": ["fix"]}
    row_two = {"action": "focus", "targets": ["short"]}
    number_two = {"action": "focus", "targets": ["long"], "number": 2}
    case_list = [make_case("stat_blocks", FOUR_BLOCKS, [SHOW, (2, one)], FRAME_SCRIPT, time=LATE, resolution=WIDE),
                 make_case("stat_blocks", FOUR_BLOCKS, [SHOW, (2, one)], FRAME_SCRIPT, time=LATE, resolution=TALL),
                 make_case("stat_blocks", TWO_NUMBER_BLOCKS, [SHOW, (2, row_two)], FRAME_SCRIPT, time=LATE, resolution=WIDE),
                 make_case("stat_blocks", TWO_NUMBER_BLOCKS, [SHOW, (2, number_two)], FRAME_SCRIPT, time=LATE, resolution=WIDE),
                 make_case("stat_blocks", TWO_NUMBER_BLOCKS, [SHOW, (2, number_two)], FRAME_SCRIPT, time=LATE, resolution=TALL),
                 make_case("stat_blocks", FIVE_BLOCKS, [SHOW, (2, {"action": "focus", "targets": ["checklist"]})], FRAME_SCRIPT, time=LATE, resolution=TALL),
                 make_case("stat_blocks", FIVE_BLOCKS, [SHOW, (2, {"action": "focus", "targets": ["plan"]})], FRAME_SCRIPT, time=LATE, resolution=WIDE)]
    found_list = probe(case_list)
    for name, found in zip(("wide, one number", "tall, one number", "wide, a block's row", "wide, the second of two numbers",
                            "tall, the second of two numbers", "tall, the last of five blocks", "wide, the first of five blocks"), found_list):
        _check_the_frame_has_room(name, found)


def test_no_frame_shows_before_its_first_target_and_it_does_not_slide_in_from_the_corner_defect():
    # Defect: before the first number was marked an empty frame showed at the top left and slid across to it. Fix: the frame is
    # drawn at its first target and fades in there; before that it is not visible at all.
    events = [SHOW, FOCUS_FIX_AT_3, FOCUS_TESTS_AT_6]
    case_list = [make_case("stat_blocks", FOUR_BLOCKS, events, FRAME_SCRIPT, time=BEFORE_FIRST_FOCUS, resolution=WIDE),
                 make_case("stat_blocks", FOUR_BLOCKS, events, FRAME_SCRIPT, time=JUST_AFTER_FIRST_FOCUS, resolution=WIDE),
                 make_case("stat_blocks", FOUR_BLOCKS, events, FRAME_SCRIPT, time=JUST_AFTER_FIRST_FOCUS, resolution=TALL)]
    before, wide_start, tall_start = probe(case_list)
    if not (before and wide_start and tall_start):
        return
    harness.check("no frame is visible before the first number is marked", before["opacity"] < 0.02, str(before["opacity"]))
    for name, found in (("wide", wide_start), ("tall", tall_start)):
        fix_block = found["blocks"][2]
        frame = found["frame"]
        harness.check(f"{name}: the frame starts on the block of its first number, not at the frame's corner",
                      frame["left"] >= fix_block["left"] - 40 and frame["right"] <= fix_block["right"] + 40
                      and frame["top"] >= fix_block["top"] - 40 and frame["bottom"] <= fix_block["bottom"] + 40,
                      f"frame {frame}, block {fix_block}")


def test_the_scenes_title_is_readable_over_the_number_blocks_defect():
    # Defect: the blocks covered the scene's title, so a viewer could not tell which game the numbers were for. Fix: the title is
    # written in the band at the top of the screen, above the blocks, when the scene gives no heading of its own.
    with_title, with_heading = probe([make_case("stat_blocks", FOUR_BLOCKS, [SHOW], TITLE_SCRIPT, time=LATE, resolution=WIDE),
                                      make_case("stat_blocks", {**FOUR_BLOCKS, "heading": "Sock Panic"}, [SHOW], TITLE_SCRIPT, time=LATE,
                                                resolution=WIDE)])
    tall_title, = probe([make_case("stat_blocks", FOUR_BLOCKS, [SHOW], TITLE_SCRIPT, time=LATE, resolution=TALL)])
    if not (with_title and with_heading and tall_title):
        return
    for name, found in (("wide", with_title), ("tall", tall_title)):
        harness.check(f"{name}: the scene's title (Round 19) is written in a band over the blocks", found["hasBand"] and found["text"] == "Round 19",
                      str(found))
        harness.check(f"{name}: the title's band is the top layer at its place, so nothing covers it", found.get("isOnTop") is True, str(found))
    harness.check("a heading the scene gives is written instead of the title", with_heading["text"] == "Sock Panic", str(with_heading))
