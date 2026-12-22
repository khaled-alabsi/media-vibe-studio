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


PARTS_BLOCKS = [{"id": "gpu", "title": "Graphics card", "gb": 15.9, "used_gb": 0.5, "used_label": "Windows"},
                {"id": "ram", "title": "Main memory", "gb": 48, "used_gb": 6, "used_label": "System and programs"},
                {"id": "ssd", "title": "Disk (SSD)", "gb": 1000, "bar": True, "used_gb": 651, "used_label": "System and files"}]
PARTS_LIST = [{"id": "model", "title": "Model", "kind": "model", "place": [{"block": "gpu", "gb": 10.4}, {"block": "ram", "gb": 38.5}, {"block": "ssd", "gb": 78}]},
              {"id": "context", "title": "Context", "kind": "context", "place": [{"block": "gpu", "gb": 1.1}, {"block": "ram", "gb": 2.3}]}]
HW_PARTS = {"unit_gb": 2, "blocks": PARTS_BLOCKS, "parts": PARTS_LIST}
HW_PARTS_ARCADE = {**HW_PARTS, "arcade": True}
HW_PARTS_EVENTS = [(1, {"action": "show", "targets": ["gpu", "ram", "ssd"]}), (2, {"action": "fill", "targets": ["model"]}),
                   (3, {"action": "fill", "targets": ["context"]})]
AFTER_MODEL_FILL = 5.5               # animation 2 (seconds 3 to 6) has filled the model; animation 3 has not started
PARTS_SCRIPT = """
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const shown = (element) => Number(getComputedStyle(element).opacity) > 0.5;
  const slices = [...document.querySelectorAll(".hs-seg")].map((slice) => ({kind: slice.className.match(/k-(\\w+)/)[1], box: rectOf(slice), shown: shown(slice)}));
  const swatches = Object.fromEntries([...document.querySelectorAll(".hs-swatch")].map((swatch) => [swatch.className.match(/k-(\\w+)/)[1], getComputedStyle(swatch).backgroundColor + "|" + getComputedStyle(swatch).backgroundImage]));
  const rows = [...document.querySelectorAll(".hs-labels")].map((row) => ({box: rectOf(row), chips: [...row.querySelectorAll(".hs-chip")].map((chip) => ({text: chip.textContent.trim(), shown: shown(chip)}))}));
  const blocks = [...document.querySelectorAll(".hs-block")].map((block) => ({box: rectOf(block), size: block.querySelector(".hs-size").textContent.trim()}));
  const cells = [...document.querySelectorAll(".hs-cell")].map(rectOf);
  return {slices, swatches, rows, blocks, cells, frame: {width: innerWidth, height: innerHeight}};
"""


def _chip_text_of(found: dict) -> list[list[str]]:
    return [[chip["text"] for chip in row["chips"]] for row in found["rows"]]


def test_a_hardware_stack_draws_parts_where_they_are_placed_with_exact_sizes_and_a_colour_key_defect():
    # Defect: a model, its context and what was already used could not be drawn at their measured sizes: one whole-number file
    # filled the blocks in turn. Fix: `parts` sit exactly where `place` says, a part not filling its last cell fills it partly,
    # each part shows its exact size under each block, and a colour key stands under the stack.
    wide, arcade = probe([make_case("hardware_stack", HW_PARTS, HW_PARTS_EVENTS, PARTS_SCRIPT, resolution=WIDE),
                          make_case("hardware_stack", HW_PARTS_ARCADE, HW_PARTS_EVENTS, PARTS_SCRIPT, resolution=WIDE, style=NEON)])
    if not (wide and arcade):
        return
    for name, found in (("plain", wide), ("arcade", arcade)):
        texts = _chip_text_of(found)
        harness.check(f"{name}: each block's words give every part's exact size", texts[:3] == [["Windows 0.5 GB", "Model 10.4 GB", "Context 1.1 GB"],
                      ["System and programs 6 GB", "Model 38.5 GB", "Context 2.3 GB"], ["System and files 651 GB", "Model 78 GB"]], str(texts[:3]))
        harness.check(f"{name}: the colour key names already used, the model and the context", texts[3] == ["Already used", "Model", "Context"], str(texts[3:]))
        harness.check(f"{name}: a block's size shows its decimal", [block["size"] for block in found["blocks"]] == ["15.9 GB", "48 GB", "1,000 GB"], str(found["blocks"]))
        colours = found["swatches"]
        harness.check(f"{name}: the model, the context and what is used each have their own colour",
                      len({colours["model"], colours["context"], colours["used"]}) == 3 and "gradient" in colours["used"] and colours["model"] != colours["context"], str(colours))
        key = found["rows"][3]["box"]
        harness.check(f"{name}: the colour key stands under every block and inside the frame",
                      key["top"] >= max(block["box"]["bottom"] for block in found["blocks"]) and key["bottom"] <= found["frame"]["height"], str([key, found["blocks"]]))
        def slices_of(kind: str) -> list[dict]:
            return [slice_ for slice_ in found["slices"] if slice_["kind"] == kind]

        # 2 GB cells: the card's cells 0 to 5 and the memory's cells 0 to 23 are reached; the bar holds one slice of each part it has
        harness.check(f"{name}: used, model and context have the slices their cells reach, and the bar its own",
                      [len(slices_of(kind)) for kind in ("used", "model", "context")] == [5, 27, 3], str({kind: len(slices_of(kind)) for kind in ("used", "model", "context")}))
        ssd = found["blocks"][2]["box"]
        bar_model = [slice_ for slice_ in slices_of("model") if slice_["box"]["top"] > ssd["top"]]
        bar_used = [slice_ for slice_ in slices_of("used") if slice_["box"]["top"] > ssd["top"]]
        harness.check(f"{name}: on the bar the model's share starts where the used part ends and is 78 of 1000 as wide as the bar",
                      len(bar_model) == 1 and len(bar_used) == 1 and abs(bar_model[0]["box"]["left"] - bar_used[0]["box"]["right"]) <= 2, str([bar_used, bar_model]))
        bar_inner = (bar_used[0]["box"]["right"] - bar_used[0]["box"]["left"]) / 651 * 1000
        harness.check(f"{name}: the used and the model slices on the bar are in proportion to 651 and 78 GB",
                      abs((bar_model[0]["box"]["right"] - bar_model[0]["box"]["left"]) - bar_inner * 0.078) <= 3, str([bar_used, bar_model, bar_inner]))


def test_a_hardware_stack_part_that_does_not_fill_its_last_cell_fills_it_partly_defect():
    # Defect: a part's size was rounded up to whole cells, so 38.5 GB of a 2 GB cell looked like 40. Fix: the slices of a block's cells
    # add up to the part's share of them: here 38.5 GB of 2 GB cells is 19.25 cells' width.
    (found,) = probe([make_case("hardware_stack", HW_PARTS, HW_PARTS_EVENTS, PARTS_SCRIPT, resolution=WIDE)])
    if not found:
        return
    ram = found["blocks"][1]["box"]
    in_ram = [slice_ for slice_ in found["slices"] if slice_["kind"] == "model" and ram["top"] <= slice_["box"]["top"] <= ram["bottom"]]
    cell_width = found["cells"][8]["right"] - found["cells"][8]["left"]
    inner = cell_width - 2 * 3                                                    # a cell's border is 3 px
    total = sum(slice_["box"]["right"] - slice_["box"]["left"] for slice_ in in_ram)
    harness.check("the model's slices in the main memory add up to 38.5 GB of 2 GB cells (19.25 cells wide, to the pixel)",
                  abs(total - 19.25 * inner) <= 2 * len(in_ram), f"{total:.1f} px of {19.25 * inner:.1f}")
    partial = [slice_ for slice_ in found["slices"] if slice_["kind"] in ("model", "context") and slice_["box"]["right"] - slice_["box"]["left"] < inner - 2]
    harness.check("a cell shared by the model and the context holds both, side by side, and neither passes the cell",
                  len(partial) >= 4 and all(slice_["box"]["right"] - slice_["box"]["left"] > 1 for slice_ in partial), str(partial))


def test_a_hardware_stack_fill_of_one_part_fills_only_that_part_defect():
    # `fill` may name a part id: that part's slices (and its words) fill on every block it sits on, and the others wait for their own fill.
    (found,) = probe([make_case("hardware_stack", HW_PARTS, HW_PARTS_EVENTS, PARTS_SCRIPT, time=AFTER_MODEL_FILL, resolution=WIDE)])
    if not found:
        return
    def shown(kind: str) -> list[bool]:
        return [slice_["shown"] for slice_ in found["slices"] if slice_["kind"] == kind]

    harness.check("after the model's fill the used part and every model slice show and no context slice does",
                  all(shown("used")) and all(shown("model")) and not any(shown("context")), str({kind: shown(kind) for kind in ("used", "model", "context")}))
    harness.check("the context's words and its place in the colour key wait for its fill",
                  all(chip["shown"] == (not chip["text"].startswith("Context")) for row in found["rows"] for chip in row["chips"]), str(found["rows"]))


def test_a_hardware_stack_block_of_cells_can_hold_what_is_already_used_defect():
    # Defect: `used_gb` was drawn only on a bar. Fix: on every block, a cell block included, in its own colour before everything else.
    data = {"unit_gb": 1, "blocks": [{"id": "gpu", "title": "Graphics card", "gb": 8, "used_gb": 1.5, "used_label": "Desktop"}, {"id": "ram", "title": "Main memory", "gb": 16}]}
    (found,) = probe([make_case("hardware_stack", data, [(1, {"action": "show", "targets": ["gpu", "ram"]})], PARTS_SCRIPT, resolution=WIDE)])
    if not found:
        return
    used = [slice_ for slice_ in found["slices"] if slice_["kind"] == "used"]
    first_cell = found["cells"][0]
    harness.check("the used 1.5 GB of the card is one whole cell and half of the next, from the first cell on",
                  len(used) == 2 and abs(used[0]["box"]["left"] - first_cell["left"]) <= 4 and used[0]["shown"]
                  and abs((used[1]["box"]["right"] - used[1]["box"]["left"]) - (used[0]["box"]["right"] - used[0]["box"]["left"]) / 2) <= 3, str(used))
    harness.check("its words stand under the card's cells", _chip_text_of(found)[0] == ["Desktop 1.5 GB"], str(_chip_text_of(found)))


SPEED_LAB_DATA = {"arcade": True, "unit_gb": 2,
                  "blocks": [{"id": "gpu", "title": "Graphics card 1", "gb": 15.9, "note": "fast slot"},
                             {"id": "gpu2", "title": "Graphics card 2", "gb": 8, "note": "slow slot", "used_gb": 1.3, "used_label": "Desktop programs"},
                             {"id": "ssd", "title": "Disk (SSD)", "gb": 1000, "bar": True, "used_gb": 519.3, "used_label": "Windows and other files"}],
                  "parts": [{"id": "model", "title": "Qwen Flash IQ3_S", "kind": "model",
                             "place": [{"block": "gpu", "gb": 14.8}, {"block": "gpu2", "gb": 5.5}, {"block": "ssd", "gb": 131.9}]},
                            {"id": "context", "title": "Context", "kind": "context", "place": [{"block": "gpu", "gb": 0.4}, {"block": "gpu2", "gb": 0.4}]}]}
SPEED_LAB_EVENTS = [(1, {"action": "show", "targets": ["gpu", "gpu2", "ssd"]}), (1, {"action": "highlight", "targets": ["gpu2"]}),
                    (1, {"action": "callout", "targets": ["gpu2"], "text": "Little room left\nthe pipeline is sized to it"}),
                    (2, {"action": "fill", "targets": ["model", "context"]}), (2, {"action": "highlight", "targets": ["ssd"]}),
                    (2, {"action": "callout", "targets": ["ssd"], "text": "Pieces of 1,280 tokens\nnot 12,800"}),
                    (3, {"action": "highlight", "targets": ["gpu"]}), (3, {"action": "callout", "targets": ["gpu"], "text": "One card is faster here."})]
SPEED_LAB_SCRIPT = """
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const area = D2V.contentArea();
  const cells = [...document.querySelectorAll(".hs-cell")].map(rectOf);
  const blocks = [...document.querySelectorAll(".hs-block")].map(rectOf);
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right}, cellHeight: cells[0].bottom - cells[0].top,
          cellWidth: cells[0].right - cells[0].left, cellCount: cells.length,
          stack: {top: Math.min(...blocks.map((box) => box.top)), bottom: Math.max(...blocks.map((box) => box.bottom)),
                  left: Math.min(...blocks.map((box) => box.left)), right: Math.max(...blocks.map((box) => box.right))}};
"""


def test_a_hardware_stack_with_long_part_words_and_three_labels_keeps_readable_cells_defect():
    # Defect: two cards with a model part named "Qwen Flash IQ3_S", a disk bar and a label for each of three animations left no cell size
    # at which the stack, the words under each block and the room kept for the labels fitted, so the page fell back to the smallest cells:
    # thin strips with no cells to see, the stack small in a corner. Fix: the words stand on one line (the blocks are as wide as they need),
    # and when the room kept for the labels leaves no fit, the stack keeps its own room and the labels lie over the cells.
    times = (2.9, 5.9, LATE)
    found_list = probe([make_case("hardware_stack", SPEED_LAB_DATA, SPEED_LAB_EVENTS, SPEED_LAB_SCRIPT, time=time, resolution=WIDE) for time in times])
    if not all(found_list):
        return
    for found, time in zip(found_list, times):
        harness.check(f"at {time} s the cells are at least 50 px high and 100 px wide", found["cellHeight"] >= 50 and found["cellWidth"] >= 100,
                      f"{found['cellWidth']} x {found['cellHeight']} px")
        area_height = found["area"]["bottom"] - found["area"]["top"]
        harness.check(f"at {time} s the stack fills at least 70% of the drawing area's height and stays inside it",
                      found["stack"]["bottom"] - found["stack"]["top"] >= 0.7 * area_height and found["stack"]["bottom"] <= found["area"]["bottom"] + 1
                      and found["stack"]["right"] <= found["area"]["right"] + 1, f"{found['stack']} in {found['area']}")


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


TALL_MIN_TEXT_PX = 34                 # a tall frame: every text is at least this high
TALL_LOWEST_PX = 1600                 # a tall frame: nothing reaches under this row (YouTube prints the title and channel under 1632)
SCORE_TALL_SCRIPT = """
  const size = (element) => parseFloat(getComputedStyle(element).fontSize);
  const texts = [...document.querySelectorAll(".ss-player-name, .ss-player-note, .ss-label, .ss-value, .ss-best, .ss-banner")];
  const drawn = [...document.querySelectorAll(".ss-box, .ss-banner, .ss-best")];
  return {sizes: texts.map((text) => [text.className, text.textContent.trim(), size(text)]),
          lowest: Math.max(...drawn.map((element) => element.getBoundingClientRect().bottom))};
"""
SCORE_SHORT_DATA = {"players": [{"id": "start", "name": "Where I started", "note": "IQ3_S, 16 GB"}, {"id": "best", "name": "Best setup", "note": "Q2_0, 48 GB"}],
                    "rows": [{"id": "write", "label": "Writing, tokens a second",
                              "values": [{"range": [24.8, 32.8], "fill_from": 0.34, "fill": 0.45}, {"text": "72.6", "fill": 1, "best": True}]},
                             {"id": "read", "label": "Reading, tokens a second",
                              "values": [{"text": "202.2", "fill": 0.3}, {"text": "682.1", "fill": 1, "best": True}]}],
                    "banner": {"id": "msg", "text": "More memory. Smaller quantization. No new card."}}


def test_the_score_screen_in_a_tall_frame_has_34_px_words_and_stays_above_youtubes_bottom_band_defect():
    # Defect: in a 1080 x 1920 Short the players' notes ("IQ3_S, one card, 16 GB") were about 25 px high, and the banner's box sat at
    # y 1660 to 1750, under the title and channel name YouTube prints over the bottom 15% of the frame (from y 1632). Fix: in a tall frame
    # every word of the screen is at least 34 px, and the screen ends by y 1600, in the arcade skin and the menu skin.
    cases = [("arcade", SCORE_DATA), ("arcade, the Short's words", SCORE_SHORT_DATA), ("menu skin", {**SCORE_DATA, "skin": "rpg_menu"})]
    found_list = probe([make_case("score_screen", data, SCORE_EVENTS, SCORE_TALL_SCRIPT, resolution=TALL) for _, data in cases])
    if not all(found_list):
        return
    for (name, _), found in zip(cases, found_list):
        small = [entry for entry in found["sizes"] if entry[2] < TALL_MIN_TEXT_PX - 0.01]
        harness.check(f"{name}: every word is at least {TALL_MIN_TEXT_PX} px", bool(found["sizes"]) and not small, str(small))
        harness.check(f"{name}: the screen ends by y {TALL_LOWEST_PX}", found["lowest"] <= TALL_LOWEST_PX + 0.5, f"lowest {found['lowest']:.1f}")


TALL_MIN_LETTER_PX = 34               # a tall frame: a capital letter of every word is at least this high, measured in the drawn glyph
NEAR_WHITE = 225                      # a player's note in a tall frame has every colour channel at least this bright (of 255)
SCORE_LETTERS_SCRIPT = """
  // a capital H drawn at the word's font on a canvas, its rows of ink counted: the glyph's own height, not the font size (the canvas's
  // measureText reports the arcade face's full 1 em for it, which is not what is drawn)
  const canvasElement = document.createElement("canvas");
  canvasElement.width = 200;
  canvasElement.height = 200;
  const canvas = canvasElement.getContext("2d", {willReadFrequently: true});
  const letterHeight = (element) => { const style = getComputedStyle(element);
    canvas.clearRect(0, 0, 200, 200);
    canvas.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    canvas.fillText("H", 20, 150);
    const data = canvas.getImageData(0, 0, 200, 200).data;
    const inkRows = [];
    for (let row = 0; row < 200; row += 1) {
      if ([...Array(200).keys()].some((column) => data[(row * 200 + column) * 4 + 3] > 127)) { inkRows.push(row); }
    }
    return inkRows.length === 0 ? 0 : inkRows[inkRows.length - 1] - inkRows[0] + 1; };
  const words = [...document.querySelectorAll(".ss-player-name, .ss-player-note, .ss-label, .ss-value, .ss-best, .ss-banner")];
  const note = document.querySelector(".ss-player-note");
  return {letters: words.map((word) => [word.className, word.textContent.trim(), letterHeight(word)]),
          noteChannels: getComputedStyle(note).color.match(/[0-9.]+/g).slice(0, 3).map(Number)};
"""


def test_the_score_screen_in_a_tall_frame_has_34_px_letters_and_a_white_player_note_defect():
    # Defect: in a 1080 x 1920 Short the player names ("WHERE I STARTED", "BEST SETUP") had capitals about 26 px high and the notes under
    # them ("IQ3_S, 16 GB") about 30 px, because the 34 px size check does not give 34 px letters (the arcade face's capitals are 0.875 of
    # its size, the plain face's of the names 0.73); the note was also dim grey (brightest pixel 166 of 255). Fix: in a tall frame the
    # smallest font size is 40 px (names 48 px), so every capital is at least 34 px high, and the player's note is white, in both skins.
    cases = [("arcade", SCORE_SHORT_DATA), ("menu skin", {**SCORE_SHORT_DATA, "skin": "rpg_menu"})]
    found_list = probe([make_case("score_screen", data, SCORE_EVENTS, SCORE_LETTERS_SCRIPT, resolution=TALL) for _, data in cases])
    if not all(found_list):
        return
    for (name, _), found in zip(cases, found_list):
        low = [(kind, text, round(height, 1)) for kind, text, height in found["letters"] if height < TALL_MIN_LETTER_PX - 0.01]
        harness.check(f"{name}: a capital of every word is at least {TALL_MIN_LETTER_PX} px high", bool(found["letters"]) and not low, str(low))
        harness.check(f"{name}: the player's note is near white", min(found["noteChannels"]) >= NEAR_WHITE, str(found["noteChannels"]))


FILL_BOTTOM_PX = 1500                 # a tall frame: the drawing area's lowest row, the bottom 420 px a Short's player covers (config.py shorts_safe_bottom_px)
TALL_FILL_SHARE = 0.9                 # the screen is at least this share of the height between the drawing area's top and FILL_BOTTOM_PX
FILL_SCRIPT = """
  const boxes = [...document.querySelectorAll(".ss-box, .ss-banner")].map((element) => element.getBoundingClientRect());
  return {top: Math.min(...boxes.map((box) => box.top)), bottom: Math.max(...boxes.map((box) => box.bottom)), areaTop: D2V.contentArea().top};
"""


def test_the_score_screen_of_two_players_two_rows_and_a_banner_fills_a_tall_frames_height_defect():
    # Defect: reported as the whole score screen standing in the top quarter of a 1080 x 1920 frame with the rest empty. Fix: the names, the
    # rows and the banner share the height from the drawing area's top down to y 1600, in the arcade skin and the menu skin; this case holds
    # the reported content ("Where I started" and "Best setup", a range, a best value, a banner) and measures the share it fills.
    cases = [("arcade", SCORE_SHORT_DATA), ("menu skin", {**SCORE_SHORT_DATA, "skin": "rpg_menu"})]
    found_list = probe([make_case("score_screen", data, SCORE_EVENTS, FILL_SCRIPT, resolution=TALL) for _, data in cases])
    if not all(found_list):
        return
    for (name, _), found in zip(cases, found_list):
        share = (found["bottom"] - found["top"]) / (FILL_BOTTOM_PX - found["areaTop"])
        harness.check(f"{name}: the screen fills at least {TALL_FILL_SHARE:.0%} of the height from y {found['areaTop']:.0f} to y {FILL_BOTTOM_PX}",
                      share >= TALL_FILL_SHARE and found["bottom"] <= FILL_BOTTOM_PX + 0.5, f"top {found['top']:.0f}, bottom {found['bottom']:.0f}, share {share:.2f}")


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


LONG_BANNER = "Core goal reached on all three games, and the fix round paid off."
BANNER_TEXT_SCRIPT = "return document.querySelector('.ss-banner span').textContent;"
BANNER_TYPING_SECONDS = 1.5          # the closing line is typed out this long after its event starts, at the most
BANNER_ROW_TARGETS = ["start", "best", "write", "read"]


def test_the_score_screens_closing_line_is_typed_within_a_second_and_a_half_of_its_event_defect():
    # Defect: the closing line began typing only after every player and row of its show had come in, and typed 0.04 s a letter, so a 65-
    # letter line was still being typed 2.6 to 2.8 s after its sentence started. Fix: it starts with its event, and its letters come
    # fast enough that the whole line stands within 1.5 s, however long it is.
    data = {**SCORE_DATA, "banner": {"id": "msg", "text": LONG_BANNER}}
    alone = [(1, {"action": "show", "targets": BANNER_ROW_TARGETS}), (2, {"action": "show", "targets": ["msg"]})]    # animation 2 starts at second 3
    mixed = [(1, {"action": "show", "targets": BANNER_ROW_TARGETS + ["msg"]})]                                          # animation 1 starts at second 0
    case_list = [make_case("score_screen", data, events, BANNER_TEXT_SCRIPT, time=event_start + after)
                 for events, event_start in ((alone, 3.0), (mixed, 0.0)) for after in (0.3, BANNER_TYPING_SECONDS + 0.05)]
    alone_early, alone_late, mixed_early, mixed_late = probe(case_list)
    if None in (alone_early, alone_late, mixed_early, mixed_late):
        return
    for name, early, late in (("closing line in its own event", alone_early, alone_late), ("closing line in the show of the rows", mixed_early, mixed_late)):
        harness.check(f"{name}: it has started typing 0.3 s after its event starts", len(early.rstrip("▌")) >= 3, repr(early))
        harness.check(f"{name}: the whole line stands {BANNER_TYPING_SECONDS} s after its event starts", late == LONG_BANNER, repr(late))


GAME_PLAYER_LIST = [{"id": "snake", "name": "Snake", "note": "Qwen 27B"}, {"id": "invaders", "name": "Space Invaders", "note": "GLM 4.7"},
                    {"id": "tetris", "name": "Tetris", "note": "Qwen 35B"}, {"id": "breakout", "name": "Breakout", "note": "Kimi K2"}]
GAME_ROW_LIST = [("minutes", "Build minutes", ["11 min", "9 min", "14 min", "7 min"], [0.6, 0.5, 0.8, 0.4]),
                 ("round", "Fix round", ["R2", "R1", "R3", "R1"], [0.5, 0.3, 0.9, 0.3]),
                 ("faults", "Faults fixed", ["6", "4", "9", "2"], [0.6, 0.4, 0.9, 0.2]),
                 ("checklist", "Checklist", ["14 / 14", "12 / 14", "10 / 14", "13 / 14"], [1, 0.86, 0.71, 0.93]),
                 ("write", "Tokens a second", ["24.8", "72.6", "31.2", "55.0"], [0.3, 1, 0.4, 0.7])]
WIDE_MIN_TEXT_PX = 20                 # a wide 1920 x 1080 frame: every word of the screen is at least this high (the base sizes are 22 and up)
COMPACT_TALL_MIN_LETTER_PX = {2: 26, 3: 26, 4: 21}   # a tall frame of five rows or of three or four players, which share 840 px: the smallest capital of
                                                     # a word by player count (a 34 px capital needs 40 px of font, which fits no "14 / 14" in a column
                                                     # of 270 px or less, and no row of five)
BEST_FLAG_MIN_LETTER_PX = 14          # the small BEST flag of a crowded screen: a capital in a tall frame ...
WIDE_MIN_FLAG_PX = 16                 # ... and its font size in a wide one
MANY_SCRIPT = """
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const area = D2V.contentArea();
  const boxes = [...document.querySelectorAll(".ss-box, .ss-banner, .ss-best")].map(rectOf);
  // a box that holds a value is judged by its value (the BEST tag stands over the box's edge on purpose); every other box by its own scroll size
  const spilled = [...document.querySelectorAll(".ss-box, .ss-banner")].filter((box) => !box.querySelector(".ss-value"))
    .filter((box) => box.scrollWidth > box.clientWidth + 1 || box.scrollHeight > box.clientHeight + 1).map((box) => box.textContent.trim().slice(0, 30));
  const touching = [...document.querySelectorAll(".ss-value")].filter((value) => {
    const text = rectOf(value); const box = rectOf(value.parentElement); const bar = value.parentElement.querySelector(".ss-bar");
    return text.left < box.left + 6 || text.right > box.right - 6 || text.top < box.top || text.bottom > (bar ? rectOf(bar).top : box.bottom) + 1; })
    .map((value) => value.textContent.trim());
  const cards = [...document.querySelectorAll(".ss-box")].filter((box) => box.querySelector(".ss-player-name")).map(rectOf);
  const cellLefts = [...document.querySelectorAll(".ss-box")].filter((box) => box.querySelector(".ss-value")).map((box) => Math.round(rectOf(box).left));
  const sizes = [...document.querySelectorAll(".ss-player-name, .ss-player-note, .ss-label, .ss-value, .ss-best, .ss-banner")]
    .map((text) => [text.className, text.textContent.trim(), parseFloat(getComputedStyle(text).fontSize)]);
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right}, cards, cellLefts, spilled, touching, sizes,
          top: Math.min(...boxes.map((box) => box.top)), bottom: Math.max(...boxes.map((box) => box.bottom)),
          left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right))};
"""


def build_many_player_data(player_count: int, row_count: int, skin: str) -> dict:
    """Give me a score screen of `player_count` games with `row_count` rows, in `skin`; the first row's last value is the best one."""

    row_list = [{"id": row_id, "label": label,
                 "values": [{"text": text_list[index], "fill": fill_list[index], **({"best": True} if index == 1 else {})} for index in range(player_count)]}
                for row_id, label, text_list, fill_list in GAME_ROW_LIST[:row_count]]

    return {"skin": skin, "players": GAME_PLAYER_LIST[:player_count], "rows": row_list, "banner": {"id": "msg", "text": "Space Invaders wins on build time."}}


def build_many_player_events(data: dict) -> list[tuple[int, dict]]:
    """Give me the one `show` event that brings in every player, row and the banner of `data`."""

    target_list = [player["id"] for player in data["players"]] + [row["id"] for row in data["rows"]] + [data["banner"]["id"]]

    return [(1, {"action": "show", "targets": target_list, "step": 0.1, "seconds": 0.5})]


def test_a_score_screen_of_three_and_four_players_with_five_rows_fits_a_wide_and_a_tall_frame_in_both_skins_defect():
    # Defect: a video comparing three games could not have a final score screen: the contract allowed two players and two values a row
    # (and four rows), so three columns were refused at compile. Fix: up to four players with four values a row and up to five rows,
    # the columns share the width, and in both skins and both frames every box stays in the drawing area, no word spills out of its box,
    # no word is under the readable size (20 px wide; tall, a capital of 26 px for two to three players and 21 for four, where the
    # frame has three players or more or five rows), and each value stands in its player's column.
    shape_list = [(2, 5), (3, 5), (4, 5), (4, 3)]
    case_list = [(f"{player_count} players, {row_count} rows, {skin}, {frame_name}", build_many_player_data(player_count, row_count, skin), frame_name, resolution)
                 for player_count, row_count in shape_list for skin in ("arcade", "rpg_menu") for frame_name, resolution in (("wide", WIDE), ("tall", TALL))]
    measure_list = [make_case("score_screen", data, build_many_player_events(data), MANY_SCRIPT, resolution=resolution) for _, data, _, resolution in case_list]
    letter_case_list = [case for case in case_list if case[2] == "tall"]
    letter_list = [make_case("score_screen", data, build_many_player_events(data), SCORE_LETTERS_SCRIPT, resolution=resolution)
                   for _, data, _, resolution in letter_case_list]
    if not all(case["timeline"] for case in measure_list + letter_list):
        return                                     # a scene that did not compile has already failed its check above
    found_list = probe(measure_list)
    letter_found_list = probe(letter_list)
    if not (all(found_list) and all(letter_found_list)):
        return
    for (name, data, frame_name, _), found in zip(case_list, found_list):
        area = found["area"]
        lowest = TALL_LOWEST_PX if frame_name == "tall" else area["bottom"]
        harness.check(f"{name}: every box is inside the drawing area", found["left"] >= area["left"] - 12 and found["right"] <= area["right"] + 12
                      and found["top"] >= area["top"] - 1 and found["bottom"] <= lowest + 1,
                      f"boxes {found['left']:.0f}..{found['right']:.0f} x {found['top']:.0f}..{found['bottom']:.0f} in {area}")
        card_list = found["cards"]
        harness.check(f"{name}: the player cards stand side by side without touching",
                      len(card_list) == len(data["players"]) and all(first["right"] <= second["left"] for first, second in zip(card_list, card_list[1:])), str(card_list))
        harness.check(f"{name}: every value stands in the column of its player", set(found["cellLefts"]) == {round(card["left"]) for card in card_list},
                      f"cells {sorted(set(found['cellLefts']))}, cards {[round(card['left']) for card in card_list]}")
        harness.check(f"{name}: no word spills out of its box", not found["spilled"] and not found["touching"], f"spilled {found['spilled']}, touching {found['touching']}")
        if frame_name == "wide":
            small = [entry for entry in found["sizes"] if "ss-best" not in entry[0] and entry[2] < WIDE_MIN_TEXT_PX - 0.01]
            harness.check(f"{name}: every word is at least {WIDE_MIN_TEXT_PX} px", not small, str(small))
            small_flags = [entry for entry in found["sizes"] if "ss-best" in entry[0] and entry[2] < WIDE_MIN_FLAG_PX - 0.01]
            harness.check(f"{name}: the BEST flag is at least {WIDE_MIN_FLAG_PX} px", not small_flags, str(small_flags))
    for (name, data, *_), found in zip(letter_case_list, letter_found_list):
        word_min = COMPACT_TALL_MIN_LETTER_PX[len(data["players"])]
        low = [(kind, text, round(height, 1)) for kind, text, height in found["letters"] if "ss-best" not in kind and height < word_min - 0.01]
        harness.check(f"{name}: a capital of every word is at least {word_min} px high", bool(found["letters"]) and not low, str(low))
        flag_low = [(text, round(height, 1)) for kind, text, height in found["letters"] if "ss-best" in kind and height < BEST_FLAG_MIN_LETTER_PX - 0.01]
        harness.check(f"{name}: a capital of the BEST flag is at least {BEST_FLAG_MIN_LETTER_PX} px high", not flag_low, str(flag_low))
