"""The `stat_blocks` page: five blocks lay out in a wide and a tall frame without touching or clipping, the white frame that marks the
number being spoken has room round its words, no frame shows before its first target, and the scene's title stays readable over the
blocks. These cases open pages in a browser, so the unit run stops them as integration cases: `--integration` runs them. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each case fail on them."""

import json
import tempfile
from pathlib import Path

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

import config
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from services import web_template_contract_service
from validators import scene_validator

FRAME_SIZE = {"wide": (1920, 1080), "tall": (1080, 1920)}
FPS = 15
SCENE_TITLE = "Sock Panic in numbers"      # a scene's title as the game video gives it: no heading in the data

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
  const shown = (element) => { const box = element.getBoundingClientRect(); return box.width > 0 && box.height > 0 && getComputedStyle(element).display !== "none"; };
  const header = document.querySelector(".d2v-header");
  const band = document.querySelector(".sb-heading");
  const topmost = (element) => { const box = element.getBoundingClientRect(); return document.elementFromPoint((box.left + box.right) / 2, (box.top + box.bottom) / 2); };
  const titles = [header, band].filter((element) => element && shown(element)).map((element) => element.textContent.trim());
  const blockTops = [...document.querySelectorAll(".sb-block")].map((block) => block.getBoundingClientRect().top);
  const headerBox = header ? header.getBoundingClientRect() : null;
  const bandBox = band ? band.getBoundingClientRect() : null;
  return {titles, headerBottom: headerBox ? headerBox.bottom : null, bandBottom: bandBox ? bandBox.bottom : null,
          firstBlockTop: Math.min(...blockTops), isHeaderOnTop: header ? (topmost(header) === header || header.contains(topmost(header))) : null,
          bandText: band ? band.textContent.trim() : null, width: innerWidth, height: innerHeight};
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


def test_the_scenes_title_shows_once_and_the_blocks_start_under_it_defect():
    # Defect: the blocks covered the scene's title; a first fix wrote the title a second time in a band of the page's own, so the
    # title stood twice on the screen and the band lay over the first block. Fix: the title the page kit draws is the only title,
    # the blocks start under it, and a heading the scene gives replaces it instead of standing beside it.
    wide, tall, heading = probe([make_case("stat_blocks", FIVE_BLOCKS, [SHOW], TITLE_SCRIPT, time=LATE, resolution=WIDE),
                                 make_case("stat_blocks", FIVE_BLOCKS, [SHOW], TITLE_SCRIPT, time=LATE, resolution=TALL),
                                 make_case("stat_blocks", {**FIVE_BLOCKS, "heading": "Sock Panic"}, [SHOW], TITLE_SCRIPT, time=LATE,
                                           resolution=WIDE)])
    if not (wide and tall and heading):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        harness.check(f"{name}: the scene's title (Round 19) is on the screen once", found["titles"] == ["Round 19"], str(found))
        harness.check(f"{name}: the first block starts under the title", found["headerBottom"] is not None
                      and found["firstBlockTop"] >= found["headerBottom"], str(found))
        harness.check(f"{name}: nothing covers the title", found["isHeaderOnTop"] is True, str(found))
    harness.check("a heading the scene gives is the only title on the screen", heading["titles"] == ["Sock Panic"], str(heading))


COLUMN_SCRIPT = """
  const rectOf = (box) => ({left: box.left, top: box.top, right: box.right, bottom: box.bottom});
  const textRect = (element) => { const range = document.createRange(); range.selectNodeContents(element); return rectOf(range.getBoundingClientRect()); };
  return [...document.querySelectorAll(".sb-number")].map((holder) => ({column: rectOf(holder.getBoundingClientRect()),
    parts: [...holder.querySelectorAll(".sb-value, .sb-unit")].map((part) => ({text: part.textContent, box: textRect(part),
                                                                              size: parseFloat(getComputedStyle(part).fontSize)}))}));
"""
LAYOUT_ONLY_SCRIPT = "return window.D2V.measureLayout();"
TESTS_AND_CHECKLIST = {"id": "tests", "label": "Unit tests",
                       "numbers": [{"value": 28, "unit": "of 28 unit tests passed"}, {"value": 27, "unit": "of 27 checklist items"}]}
TWO_NUMBERS_IN_FIVE_BLOCKS = {"blocks": [*FIVE_BLOCKS["blocks"][:3], TESTS_AND_CHECKLIST, FIVE_BLOCKS["blocks"][4]]}
LONG_WORD_UNIT = "Supercalifragilisticexpialidocious"       # 34 letters, one word: no size makes it fit half of a block's width
ONE_WORD_TOO_LONG = {"blocks": [*FIVE_BLOCKS["blocks"][:3],
                                {**TESTS_AND_CHECKLIST, "numbers": [TESTS_AND_CHECKLIST["numbers"][0], {"value": 27, "unit": LONG_WORD_UNIT}]},
                                FIVE_BLOCKS["blocks"][4]]}
UNIT_LEAST_PX = 28                    # a unit shrinks to fit its column, never below this


INK_SCRIPT = """
  const readColour = (text) => (text.match(/[\\d.]+/g) || []).map(Number);
  const frame = document.querySelector(".sb-focus");
  return [...document.querySelectorAll(".sb-block")].map((block) => ({
    fill: readColour(getComputedStyle(block).backgroundColor),
    shade: readColour(getComputedStyle(block.querySelector(".sb-shade")).backgroundColor),
    words: [...block.querySelectorAll(".sb-label, .sb-value, .sb-unit")].map((part) => ({text: part.textContent, cls: part.className,
      colour: readColour(getComputedStyle(part).color),
      dim: part.closest(".sb-number") ? parseFloat(getComputedStyle(part.closest(".sb-number")).opacity) : 1})),
    star: readColour(getComputedStyle(block.querySelector(".sb-star")).backgroundColor),
    frame: block.contains(document.elementFromPoint(frame.getBoundingClientRect().left + 30, frame.getBoundingClientRect().top + 30))
      ? readColour(getComputedStyle(frame).borderTopColor) : null}));
"""
LARGE_WORD_CONTRAST = 3                                      # the least contrast large, bold words need from their ground (WCAG 2)
WORD_CONTRAST = 4.5                                          # the least contrast every other word needs (WCAG 2)
WHITE = [255, 255, 255]
OLD_UNIT_ALPHA = 0.92                                        # the strength a white scene's units and dimmed numbers always had
OLD_DIM = 0.5
INK_EVENTS = [SHOW, (2, {"action": "focus", "targets": ["low"]}), (3, {"action": "highlight", "targets": ["top"]})]


def _paint_over(ground: list[float],
                paint: list[float]) -> list[float]:
    """Give me the colour a paint of `paint` (r, g, b and an optional alpha) leaves on `ground` (r, g, b)."""

    alpha = paint[3] if len(paint) == 4 else 1.0

    return [paint[channel] * alpha + ground[channel] * (1 - alpha) for channel in range(3)]


def _calculate_luminance(colour: list[float]) -> float:
    """Give me the relative luminance of an r, g, b colour (WCAG 2)."""

    linear_list = [value / 255 / 12.92 if value / 255 <= 0.03928 else ((value / 255 + 0.055) / 1.055) ** 2.4 for value in colour[:3]]

    return 0.2126 * linear_list[0] + 0.7152 * linear_list[1] + 0.0722 * linear_list[2]


def _calculate_contrast(first: list[float],
                        second: list[float]) -> float:
    """Give me the contrast ratio of two r, g, b colours (WCAG 2)."""

    lighter, darker = sorted((_calculate_luminance(first), _calculate_luminance(second)), reverse=True)

    return (lighter + 0.05) / (darker + 0.05)


def test_the_words_of_a_block_stand_out_from_a_pale_or_a_strong_fill_defect():
    # Defect: a horror video's blocks took its pale paper accent (#d9d4c7), and their white words stood at 1.5 to 1 on it, so the
    # numbers could not be read; a first fix chose the words' colour per block, and an orange scene spoke in dark and white at once.
    # Fix: a scene's words, units, frame and BEST tag take one colour, white while white stands out 3 to 1 from the lightest fill
    # (the words are large and bold), else near black; a dark-word scene raises its dimmed numbers and units to 4.5 to 1.
    for colour in ("#d9d4c7", "#1d4e89", "#e2572b"):
        data = {"colour": colour, "blocks": [{"id": "top", "label": "Closed since", "numbers": [{"value": 1974, "unit": "the year"}]},
                                             {"id": "low", "label": "The viewpoint", "numbers": [{"value": 2, "unit": "kilometres away"}]}]}
        found_list = probe([make_case("stat_blocks", data, INK_EVENTS, INK_SCRIPT, time=LATE, resolution=resolution)
                            for resolution in (TALL, WIDE)])
        for frame_name, found in zip(("tall", "wide"), found_list):
            name = f"{colour}, {frame_name}"
            ground_list = [_paint_over(ground=block["fill"], paint=block["shade"]) for block in found or []]
            harness.check(f"{name}: the page draws both blocks", len(ground_list) == 2, f"{len(ground_list)} blocks")
            if not ground_list:
                continue
            lightest = max(ground_list, key=_calculate_luminance)
            is_white_scene = _calculate_contrast(WHITE, lightest) >= LARGE_WORD_CONTRAST
            ink_set = {tuple(round(value) for value in word["colour"][:3]) for block in found for word in block["words"]}
            harness.check(f"{name}: every word of the scene has one colour", len(ink_set) == 1, f"colours {sorted(ink_set)}")
            harness.check(f"{name}: the words are white while white stands out 3 to 1 from the lightest block, else dark",
                          ink_set == ({tuple(WHITE)} if is_white_scene else ink_set - {tuple(WHITE)}),
                          f"colours {sorted(ink_set)}, white on the lightest block {_calculate_contrast(WHITE, lightest):.1f} to 1")
            for block, ground in zip(found, ground_list):
                for word in block["words"]:
                    alpha = (word["colour"][3] if len(word["colour"]) == 4 else 1.0) * word["dim"]
                    paint = [*word["colour"][:3], alpha]
                    contrast = _calculate_contrast(_paint_over(ground=ground, paint=paint), ground)
                    if is_white_scene and word["dim"] < 1:
                        harness.check(f"{name}: the dimmed {word['text']!r} keeps its old strength", word["dim"] == OLD_DIM, f"{word['dim']}")
                    elif is_white_scene and word["cls"] == "sb-unit":
                        harness.check(f"{name}: the unit {word['text']!r} keeps its old strength", abs(alpha - OLD_UNIT_ALPHA) < 0.01,
                                      f"{alpha:.2f}")
                    elif is_white_scene:
                        harness.check(f"{name}: {word['text']!r} stands out from its block, 3 to 1 or more", contrast >= LARGE_WORD_CONTRAST,
                                      f"{contrast:.1f} to 1")
                    else:
                        harness.check(f"{name}: {word['text']!r}, dimmed or not, stands out from its block, 4.5 to 1 or more",
                                      contrast >= WORD_CONTRAST, f"{contrast:.1f} to 1 at strength {alpha:.2f}")
                star_contrast = _calculate_contrast(_paint_over(ground=ground, paint=block["star"]), ground)
                harness.check(f"{name}: the BEST tag stands out from its block, 3 to 1 or more", star_contrast >= LARGE_WORD_CONTRAST,
                              f"{star_contrast:.1f} to 1")
                if block["frame"]:
                    frame_contrast = _calculate_contrast(_paint_over(ground=ground, paint=block["frame"]), ground)
                    harness.check(f"{name}: the frame round a number stands out from its block, 3 to 1 or more",
                                  frame_contrast >= LARGE_WORD_CONTRAST, f"{frame_contrast:.1f} to 1")


def _read_overflow_findings(layout: dict) -> list:
    """Give me the scene check's findings of words running past their column for the layout a page measured."""

    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps({"snapshots": [{"animation": 1, **layout}]}), encoding="utf-8")

    return [finding for finding in scene_validator.validate_layout_file(scene_dir, 24).findings if finding.code == "TEXT_OVERFLOW"]


def test_a_unit_of_a_block_with_two_numbers_stays_inside_its_own_column_in_a_five_block_row_defect():
    # Defect: in a row of five blocks at 1920 x 1080 a block with two numbers let a unit's words run past its half of the block
    # into the next number: "of 27 checklist items" was cut to "checkli" and "passed" ran into the next number. Fix: the words wrap
    # inside the number's column, and a unit whose longest word is still wider shrinks until it fits.
    (columns,) = probe([make_case("stat_blocks", TWO_NUMBERS_IN_FIVE_BLOCKS, [SHOW], COLUMN_SCRIPT, time=LATE, resolution=WIDE)])
    if not columns:
        return
    for column in columns:
        for part in column["parts"]:
            harness.check(f"{part['text']!r} stands inside its own column", part["box"]["left"] >= column["column"]["left"] - 1
                          and part["box"]["right"] <= column["column"]["right"] + 1, f"{part['box']} in {column['column']}")
    units = [part for column in columns for part in column["parts"] if part["text"].startswith("of 2")]
    harness.check("the two long units shrink but stay readable", len(units) == 2 and all(part["size"] >= UNIT_LEAST_PX - 0.5 for part in units),
                  str([(part["text"], part["size"]) for part in units]))


def test_the_scene_check_reports_words_that_still_run_past_their_column_defect():
    # Defect: the scene check never saw words running out of their column into the next number (the block cut them off at its
    # edge, a place the check does not know). Fix: the page tells the check each number's column, and words wider than it are
    # reported as TEXT_OVERFLOW, naming the words; a unit that fits is not reported.
    fits, too_long = probe([make_case("stat_blocks", TWO_NUMBERS_IN_FIVE_BLOCKS, [SHOW], LAYOUT_ONLY_SCRIPT, time=LATE, resolution=WIDE),
                            make_case("stat_blocks", ONE_WORD_TOO_LONG, [SHOW], LAYOUT_ONLY_SCRIPT, time=LATE, resolution=WIDE)])
    if not (fits and too_long):
        return
    harness.check("units that fit their columns give no finding", _read_overflow_findings(fits) == [],
                  str([finding.detail for finding in _read_overflow_findings(fits)]))
    found = _read_overflow_findings(too_long)
    harness.check("a one-word unit wider than its column is reported, naming it",
                  len(found) == 1 and LONG_WORD_UNIT in found[0].detail, str([finding.detail for finding in found]))


def _render_scene(format_name: str, header: str, data: dict) -> Path:
    """Render a number scene (show, then a mark on the first and the last block) through the program's own steps, with the keyframes
    and the layout report and no film, and give me the scene's folder."""

    spec = {"template": "stat_blocks", "header": header, "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                           {"animation": 2, "events": [{"action": "focus", "targets": [data["blocks"][0]["id"]]}]},
                           {"animation": 3, "events": [{"action": "focus", "targets": [data["blocks"][-1]["id"]]}]}]}
    scene = {"slug": f"sb-{format_name}", "duration": 9.6, "animations": [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number}
                                                                      for number in (1, 2, 3)]}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE[format_name], fps=FPS)
    harness.check(f"{format_name}: the number scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"{format_name}: the number scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def test_the_studios_scene_check_finds_no_overlapping_words_in_a_five_block_scene_defect():
    # Defect: a scene of five blocks with the title "Sock Panic in numbers" and no heading failed the Studio's scene check with
    # "'Sock Panic in numbers' overlaps 'Sock Panic in numbers'" (the title written twice) and with the title overlapping the
    # first block's words 0.055 s into the scene. Fix: one title, and the blocks start under it and slide in clear of it.
    for format_name in ("wide", "tall"):
        for name, header, data in (("title only", SCENE_TITLE, FIVE_BLOCKS), ("with a heading", SCENE_TITLE, {**FIVE_BLOCKS, "heading": "Sock Panic"}),
                                   ("four blocks, title only", SCENE_TITLE, FOUR_BLOCKS)):
            scene_dir = _render_scene(format_name=format_name, header=header, data=data)
            if not (scene_dir / scene_validator.LAYOUT_REPORT_FILE).exists():
                harness.check(f"{format_name}, {name}: the render left its layout report", False, str(scene_dir))
                continue
            layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
            overlaps = [(finding.code, finding.detail) for finding in layout_report.findings]
            harness.check(f"{format_name}, {name}: the scene check finds no fault in the layout", layout_report.ok, str(overlaps)[:800])
            snapshots = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"]
            title_count = max(sum(1 for text in snapshot["texts"] if text["text"] == SCENE_TITLE and text["box"][3] > text["box"][1])
                              for snapshot in snapshots)
            if "title only" in name:
                harness.check(f"{format_name}, {name}: the title is written once in every picture checked", title_count == 1, str(title_count))
