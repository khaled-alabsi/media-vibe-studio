"""The `bar_panels`, `hardware_stack` and `score_screen` pages fill the drawing area of a wide and of a tall frame, and each is
read from its own picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them.
These cases open pages in a browser, so the unit run stops them as integration cases: `--integration` runs them."""

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

import theme

FILL_SHARE = 0.8                      # the picture is at least this share of the drawing area's height
BAR_DATA = {"arcade": True,
            "series": [{"id": "read", "title": "Reading", "unit": "tokens a second", "colour": "success"},
                       {"id": "write", "title": "Writing", "unit": "tokens a second", "colour": "warning"}],
            "cases": [{"id": "ram16", "title": "16 GB", "values": [202.2, 24.8]},
                      {"id": "ram48", "title": "48 GB", "values": [387.1, 51.6]}]}
BAR_BIG_DATA = {**BAR_DATA, "cases": [{"id": "k1", "title": "1 thousand", "values": [357.4, 52]},
                                      {"id": "k249", "title": "249 thousand", "values": [1386.7, 39]}]}
BAR_EVENTS = [(1, {"action": "show", "targets": ["ram16", "ram48"]})]
BAR_BIG_EVENTS = [(1, {"action": "show", "targets": ["k1", "k249"]})]
BAR_SCRIPT = """
  const area = D2V.contentArea();
  const panels = [...document.querySelectorAll(".bp-panel")].map((panel) => panel.getBoundingClientRect());
  const values = [...document.querySelectorAll(".bp-value")].map((value) => value.textContent.trim());
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right},
          top: Math.min(...panels.map((box) => box.top)), bottom: Math.max(...panels.map((box) => box.bottom)),
          left: Math.min(...panels.map((box) => box.left)), right: Math.max(...panels.map((box) => box.right)), values};
"""

HW_A = {"arcade": True, "unit_gb": 4,
        "blocks": [{"id": "gpu", "title": "Graphics card", "icon": "", "gb": 16, "note": "RTX 5060 Ti"},
                   {"id": "ram", "title": "Main memory", "icon": "", "gb": 48, "note": "16 GB at first, then 48 GB"},
                   {"id": "ssd", "title": "Disk (SSD)", "icon": "", "gb": 14, "hide_size": True}],
        "file": {"id": "model", "title": "IQ3_S build: 78 GB", "gb": 78}}
HW_A_EVENTS = [(1, {"action": "show", "targets": ["gpu", "ram", "ssd"]}), (2, {"action": "fill", "targets": ["model"]})]
HW_B = {"arcade": True, "unit_gb": 4,
        "blocks": [{"id": "gpu", "title": "Graphics card 1", "icon": "", "gb": 16, "note": "fast slot"},
                   {"id": "gpu2", "title": "Graphics card 2", "icon": "", "gb": 8, "note": "slow slot"},
                   {"id": "ssd", "title": "Disk (SSD)", "icon": "", "gb": 6, "hide_size": True}]}
HW_B_EVENTS = [(1, {"action": "show", "targets": ["gpu"]}), (2, {"action": "show", "targets": ["gpu2"]}), (3, {"action": "show", "targets": ["ssd"]})]
HW_C = {"unit_gb": 2,
        "blocks": [{"id": "gpu", "title": "Graphics card", "icon": "", "gb": 8, "note": "RTX 3070 Ti"},
                   {"id": "ram", "title": "Main memory", "icon": "", "gb": 16}],
        "file": {"id": "model", "title": "The model, 13 GB", "gb": 13}}
HW_C_EVENTS = [(1, {"action": "show", "targets": ["gpu", "ram"]}), (2, {"action": "fill", "targets": ["model"]}),
               (3, {"action": "callout", "targets": ["gpu"], "text": "This card holds 8 GB\nthe model needs 13"}),
               (3, {"action": "callout", "targets": ["ram"], "index": 2, "text": "The rest of the model waits here, in main memory"})]
HW_C_FIRST_EVENTS = [HW_C_EVENTS[0], (2, {"action": "callout", "targets": ["gpu"]}), HW_C_EVENTS[3]]   # a label with no words of its own
HW_C_REPLACED_EVENTS = [HW_C_EVENTS[0], (2, HW_C_EVENTS[2][1]), HW_C_EVENTS[3]]   # animation 3's label takes animation 2's place
AFTER_FIRST_CALLOUT = 5.5            # animation 2 (seconds 3 to 6) has drawn its label in; animation 3 has not started
NEON = {**theme.STYLES["neon"], "NAME": "neon"}
AFTER_FIRST_BEAT = 2.9               # animation 1 ends at second 3, animation 3 at second 9
HW_SCRIPT = """
  const area = D2V.contentArea();
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const shown = (element) => Number(getComputedStyle(element).opacity) > 0.5;
  const parts = [...document.querySelectorAll(".hs-block, .hs-cell, .hs-tag")].filter(shown).map(rectOf);
  const blocks = [...document.querySelectorAll(".hs-block")].map(rectOf);
  const heads = [...document.querySelectorAll(".hs-block")].map((block) => ({
    title: [...block.querySelectorAll(".hs-title")].map(rectOf)[0] || null, size: [...block.querySelectorAll(".hs-size")].map(rectOf)[0] || null,
    titleText: (block.querySelector(".hs-title") || {}).textContent || ""}));
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right}, frame: {width: innerWidth, height: innerHeight},
          parts, blocks, heads,
          top: Math.min(...parts.map((box) => box.top)), bottom: Math.max(...parts.map((box) => box.bottom)),
          left: Math.min(...parts.map((box) => box.left)), right: Math.max(...parts.map((box) => box.right))};
"""

SCORE_DATA = {"players": [{"id": "start", "name": "Where I started", "note": "IQ3_S, one card, 16 GB"},
                          {"id": "best", "name": "Best setup", "note": "Q2_0, one card, 48 GB"}],
              "rows": [{"id": "write", "label": "Writing, tokens a second",
                        "values": [{"text": "24.8", "fill": 0.2}, {"text": "72.6", "fill": 0.8, "best": True}]},
                       {"id": "read", "label": "Reading, tokens a second",
                        "values": [{"text": "202.2", "fill": 0.2}, {"text": "682.1", "fill": 0.9, "best": True}]}],
              "banner": {"id": "msg", "text": "Buy memory first. Keep one card."}}
SCORE_EVENTS = [(1, {"action": "show", "targets": ["start", "best", "write", "read", "msg"], "step": 0.1, "seconds": 0.5})]
SCORE_SCRIPT = """
  const area = D2V.contentArea();
  const boxes = [...document.querySelectorAll(".ss-box, .ss-banner")].map((box) => box.getBoundingClientRect());
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right},
          top: Math.min(...boxes.map((box) => box.top)), bottom: Math.max(...boxes.map((box) => box.bottom)),
          left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right))};
"""


def _fills(found: dict) -> tuple[bool, str]:
    """Is the picture at least FILL_SHARE of the drawing area's height, and inside the area's width?"""

    area_height = found["area"]["bottom"] - found["area"]["top"]
    height = found["bottom"] - found["top"]
    is_inside = found["left"] >= found["area"]["left"] - 12 and found["right"] <= found["area"]["right"] + 12

    return height >= FILL_SHARE * area_height and is_inside, f"picture {height:.0f} px high of {area_height:.0f} px, left {found['left']:.0f}, right {found['right']:.0f}"


def test_bar_panels_fill_the_drawing_area_of_a_wide_and_a_tall_frame_defect():
    # Defect: the chart stood about a third of the drawing area high, with small bars and words. Fix: the panel takes the whole
    # area under the title and its rows, bars and words are sized from it.
    wide, tall = probe([make_case("bar_panels", BAR_DATA, BAR_EVENTS, BAR_SCRIPT, resolution=WIDE),
                        make_case("bar_panels", BAR_DATA, BAR_EVENTS, BAR_SCRIPT, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        is_filled, detail = _fills(found)
        harness.check(f"the bar chart fills the {name} frame's drawing area", is_filled, detail)


def test_bar_panels_show_a_value_with_its_own_decimals_defect():
    # Defect: every value was rounded to a whole number (24.8 showed 25). Fix: a value shows the decimals it is written with.
    (small, big) = probe([make_case("bar_panels", BAR_DATA, BAR_EVENTS, BAR_SCRIPT), make_case("bar_panels", BAR_BIG_DATA, BAR_BIG_EVENTS, BAR_SCRIPT)])
    if not (small and big):
        return
    harness.check("202.2, 24.8, 387.1 and 51.6 are shown as they are", small["values"] == ["202.2", "24.8", "387.1", "51.6"], str(small["values"]))
    harness.check("1386.7 is shown as 1,386.7 and 52 as 52", big["values"] == ["357.4", "52", "1,386.7", "39"], str(big["values"]))


def test_a_hardware_stack_fills_the_drawing_area_and_every_block_stays_in_the_frame_defect():
    # Defect: the stack sat small in a corner and a 12-cell block ran off the right edge. Fix: the stack is laid out once, with
    # cells wrapped onto more rows, and sized and centred to fill the drawing area.
    wide, tall, one_by_one = probe([make_case("hardware_stack", HW_A, HW_A_EVENTS, HW_SCRIPT, resolution=WIDE),
                                    make_case("hardware_stack", HW_A, HW_A_EVENTS, HW_SCRIPT, resolution=TALL),
                                    make_case("hardware_stack", HW_B, HW_B_EVENTS, HW_SCRIPT, resolution=WIDE)])
    if not (wide and tall and one_by_one):
        return
    for name, found in (("wide", wide), ("tall", tall), ("wide, blocks one beat at a time", one_by_one)):
        is_filled, detail = _fills(found)
        harness.check(f"the stack fills the {name} frame's drawing area", is_filled, detail)
        harness.check(f"every block and cell is inside the {name} frame",
                      found["left"] >= 0 and found["right"] <= found["frame"]["width"] and found["top"] >= 0 and found["bottom"] <= found["frame"]["height"],
                      str([found["left"], found["top"], found["right"], found["bottom"]]))


def test_a_hardware_stack_keeps_its_place_while_blocks_come_in_one_beat_at_a_time_defect():
    # Defect: with blocks shown one beat at a time the whole stack jumped place and size at each beat. Fix: the final stack
    # is laid out once and the blocks only appear, so the first block's box is the same after every beat.
    first, last = probe([make_case("hardware_stack", HW_B, HW_B_EVENTS, HW_SCRIPT, time=AFTER_FIRST_BEAT),
                         make_case("hardware_stack", HW_B, HW_B_EVENTS, HW_SCRIPT)])
    if not (first and last):
        return
    moves = [abs(first["blocks"][0][edge] - last["blocks"][0][edge]) for edge in ("left", "right", "top", "bottom")]
    harness.check("the first block stands in the same place after the first and after the last beat", max(moves) <= 1, str([first["blocks"][0], last["blocks"][0]]))


def test_a_hardware_stack_block_title_does_not_overlap_its_size_defect():
    # Defect: the title "Graphics card 2" was drawn over its "8 GB" size. Fix: the head keeps its title and its size apart,
    # wrapping or shrinking the title when the block is narrow.
    wide, tall = probe([make_case("hardware_stack", HW_B, HW_B_EVENTS, HW_SCRIPT, resolution=WIDE),
                        make_case("hardware_stack", HW_B, HW_B_EVENTS, HW_SCRIPT, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        for head in found["heads"]:
            if head["size"] is None or head["title"] is None:
                continue
            is_apart = head["title"]["right"] <= head["size"]["left"] + 1 or head["size"]["right"] <= head["title"]["left"] + 1 \
                or head["title"]["bottom"] <= head["size"]["top"] + 1 or head["size"]["bottom"] <= head["title"]["top"] + 1
            harness.check(f"in the {name} frame the title {head['titleText']!r} does not touch its size", is_apart, str(head))


CALLOUT_SCRIPT = """
  const area = D2V.contentArea();
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const shown = (element) => Number(getComputedStyle(element).opacity) > 0.5;
  const blocks = [...document.querySelectorAll(".hs-block")].map((block) => ({
    box: rectOf(block), words: [...block.querySelectorAll(".hs-title, .hs-note, .hs-size")].map(rectOf)}));
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right}, frame: {width: innerWidth, height: innerHeight}, blocks,
          tags: [...document.querySelectorAll(".hs-tag")].map(rectOf),
          labels: [...document.querySelectorAll(".hs-co-box")].filter(shown).map((label) => ({box: rectOf(label), text: label.textContent.trim()})),
          lines: [...document.querySelectorAll(".hs-hud g")].filter(shown).length};
"""


def _overlaps(first: dict, second: dict) -> bool:
    return first["left"] < second["right"] and second["left"] < first["right"] and first["top"] < second["bottom"] and second["top"] < first["bottom"]


def _check_callouts(name: str, found: dict, label_count: int) -> None:
    harness.check(f"{name}: {label_count} label(s) show, each with its line", len(found["labels"]) == label_count and found["lines"] == label_count,
                  f"{len(found['labels'])} labels, {found['lines']} lines")
    for label in found["labels"]:
        box = label["box"]
        harness.check(f"{name}: the label {label['text'][:20]!r} is inside the frame",
                      box["left"] >= 0 and box["right"] <= found["frame"]["width"] and box["top"] >= 0 and box["bottom"] <= found["frame"]["height"], str(box))
        harness.check(f"{name}: the label {label['text'][:20]!r} is inside the drawing area",
                      box["left"] >= found["area"]["left"] - 1 and box["right"] <= found["area"]["right"] + 1
                      and box["top"] >= found["area"]["top"] - 1 and box["bottom"] <= found["area"]["bottom"] + 1, f"{box} in {found['area']}")
        covered = [other for block in found["blocks"] for other in block["words"] if _overlaps(box, other)] + [tag for tag in found["tags"] if _overlaps(box, tag)]
        harness.check(f"{name}: the label {label['text'][:20]!r} covers no block name, size or file tag", not covered, str(covered))
        for first in found["labels"]:
            if first is not label:
                harness.check(f"{name}: two labels do not overlap", not _overlaps(box, first["box"]), str([box, first["box"]]))


def test_a_hardware_stack_callout_stays_in_the_frame_and_covers_no_other_words_in_every_look_defect():
    # A callout is a label on a thin line from a block (or one of its cells): it stands where there is room, inside the frame,
    # clear of every block's words and of the file's tag, in the neon look and the others, wide and tall; the label of an
    # earlier animation goes when the next animation's label comes.
    cases = [("neon wide", NEON, WIDE, HW_C_REPLACED_EVENTS, LATE, 1), ("neon tall", NEON, TALL, HW_C_REPLACED_EVENTS, LATE, 1),
             ("dark wide, first label", None, WIDE, HW_C_FIRST_EVENTS, AFTER_FIRST_CALLOUT, 1),
             ("dark tall, first label", None, TALL, HW_C_FIRST_EVENTS, AFTER_FIRST_CALLOUT, 1)]
    found_list = probe([make_case("hardware_stack", HW_C, events, CALLOUT_SCRIPT, time=time, resolution=resolution, style=style)
                        for _, style, resolution, events, time, _ in cases])
    if not all(found_list):
        return
    for (name, _, _, _, _, label_count), found in zip(cases, found_list):
        _check_callouts(name, found, label_count)
    harness.check("a label with no words of its own shows its block's name and size", found_list[2]["labels"][0]["text"] == "Graphics card: 8 GB",
                  str(found_list[2]["labels"]))


ARCADE_LABEL_SCRIPT = """
  return [...document.querySelectorAll(".hs-co-box")].map((label) => parseFloat(getComputedStyle(label).fontSize));
"""


def test_an_arcade_callouts_words_are_big_enough_for_the_scene_check_defect():
    # Defect: in the arcade look a label was 15 px with an 18 px line, and the scene check refused the scene as
    # TEXT_TOO_SMALL (24 px is its least line). Fix: the arcade label's words are 22 px, the arcade title's size.
    events = HW_B_EVENTS + [(3, {"action": "callout", "targets": ["gpu2"], "text": "Little room left\nthe pipeline is sized to it"})]
    wide, tall = probe([make_case("hardware_stack", HW_B, events, ARCADE_LABEL_SCRIPT, resolution=WIDE),
                        make_case("hardware_stack", HW_B, events, ARCADE_LABEL_SCRIPT, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        harness.check(f"{name}: the arcade label's words are at least 20 px (a line of about 24 px)", bool(found) and min(found) >= 20, str(found))


def test_a_hardware_stack_with_two_labels_at_once_keeps_both_clear_defect():
    # Two callouts of one animation stay together, each in its own place; they never lie over each other.
    both = [HW_C_EVENTS[0], (2, HW_C_EVENTS[2][1]), (2, HW_C_EVENTS[3][1])]
    wide, tall = probe([make_case("hardware_stack", HW_C, both, CALLOUT_SCRIPT, time=AFTER_FIRST_CALLOUT, resolution=WIDE),
                        make_case("hardware_stack", HW_C, both, CALLOUT_SCRIPT, time=AFTER_FIRST_CALLOUT, resolution=TALL)])
    if not (wide and tall):
        return
    _check_callouts("two labels, wide", wide, 2)
    _check_callouts("two labels, tall", tall, 2)


HW_D = {**HW_B, "file": {"id": "model", "title": "The model: 78 GB", "gb": 78}}
HW_D_EVENTS = [(1, {"action": "show", "targets": ["gpu", "gpu2", "ssd"]}), (1, {"action": "highlight", "targets": ["gpu2"]}),
               (1, {"action": "callout", "targets": ["gpu2"], "text": "Little room left\nthe pipeline is sized to it"}),
               (2, {"action": "fill", "targets": ["model"]}), (2, {"action": "highlight", "targets": ["ssd"]}),
               (2, {"action": "callout", "targets": ["ssd"], "text": "Pieces of 1,280 tokens\nnot 12,800"}),
               (3, {"action": "highlight", "targets": ["gpu"]}), (3, {"action": "callout", "targets": ["gpu"], "text": "One card is faster here."})]
HW_D_NO_LABEL_EVENTS = [(number, event) for number, event in HW_D_EVENTS if event["action"] != "callout"]
STACK_SCRIPT = """
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const blocks = [...document.querySelectorAll(".hs-block")].map(rectOf);
  const cells = [...document.querySelectorAll(".hs-cell")].map(rectOf);
  return {blocks, cellHeight: cells[0].bottom - cells[0].top, cellWidth: cells[0].right - cells[0].left,
          stack: {left: Math.min(...blocks.map((box) => box.left)), right: Math.max(...blocks.map((box) => box.right)),
                  top: Math.min(...blocks.map((box) => box.top)), bottom: Math.max(...blocks.map((box) => box.bottom))}};
"""


def test_a_wide_hardware_stack_keeps_its_size_and_place_with_labels_beside_it_defect():
    # Defect: three labels in the arcade look made the page plan the stack again to keep room for them: the cells shrank to
    # dashes a few pixels high, the stack stood small in the top half and moved between animations, though the wide frame had
    # room at the side. Fix: a label takes the room beside the stack (its words wrap narrower to fit) and the stack is laid out
    # as it is with no label; it shrinks only when a label finds no place at all.
    times = (2.9, 5.9, LATE)
    with_labels = probe([make_case("hardware_stack", HW_D, HW_D_EVENTS, STACK_SCRIPT, time=time, resolution=WIDE, style=NEON) for time in times])
    without = probe([make_case("hardware_stack", HW_D, HW_D_NO_LABEL_EVENTS, STACK_SCRIPT, time=LATE, resolution=WIDE, style=NEON)])[0]
    if not (all(with_labels) and without):
        return
    harness.check("the cells are as high with labels as without", all(abs(found["cellHeight"] - without["cellHeight"]) <= 1 for found in with_labels),
                  str([found["cellHeight"] for found in with_labels] + [without["cellHeight"]]))
    harness.check("the cells are not dashes: at least 40 px high", without["cellHeight"] >= 40 and with_labels[-1]["cellHeight"] >= 40,
                  str(with_labels[-1]["cellHeight"]))
    for found, time in zip(with_labels, times):
        moves = [abs(found["stack"][edge] - without["stack"][edge]) for edge in ("left", "right", "top", "bottom")]
        harness.check(f"at {time} s the stack stands where it stands with no label", max(moves) <= 1, str([found["stack"], without["stack"]]))


def test_the_score_screen_fills_the_drawing_area_of_a_wide_and_a_tall_frame_defect():
    # Defect: the score screen stood about a third of the drawing area high. Fix: the names, the rows and the banner share the
    # area's height by weight, and the words and bars grow with their boxes.
    wide, tall = probe([make_case("score_screen", SCORE_DATA, SCORE_EVENTS, SCORE_SCRIPT, resolution=WIDE),
                        make_case("score_screen", SCORE_DATA, SCORE_EVENTS, SCORE_SCRIPT, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        is_filled, detail = _fills(found)
        harness.check(f"the score screen fills the {name} frame's drawing area", is_filled, detail)


def test_the_score_screen_shows_every_part_by_the_end_of_its_animation_without_a_pace_of_its_own_defect():
    # Defect: with no `seconds` or `step` the parts came in at 0.9 and 0.5 second paces, so the rows and the banner of a short
    # animation were still hidden when it ended. Fix: the default pace is cut so the last part is whole when the animation ends.
    script = """
      const shown = [...document.querySelectorAll(".ss-box, .ss-banner")].map((box) => Number(getComputedStyle(box).opacity));
      return {count: shown.length, hidden: shown.filter((opacity) => opacity < 0.95).length};
    """
    (found,) = probe([make_case("score_screen", SCORE_DATA, [(1, {"action": "show", "targets": ["start", "best", "write", "read", "msg"]})],
                                script, time=AFTER_FIRST_BEAT)])
    if not found:
        return
    harness.check("every box of the screen is fully shown just before the first animation ends", found["hidden"] == 0, str(found))
