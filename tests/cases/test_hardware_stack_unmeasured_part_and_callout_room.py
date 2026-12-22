"""The hardware stack never draws a part whose size nobody measured with a made-up size, and a callout stands in free room, never over a
block or its words, in a box that fits its text. These cases open pages in a browser, so the unit run stops them as integration cases:
`--integration` runs them. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

BLOCKS = [{"id": "gpu", "title": "Graphics card 1", "gb": 15.9, "note": "fast slot"},
          {"id": "gpu2", "title": "Graphics card 2", "gb": 8, "note": "slow slot", "used_gb": 1.3, "used_label": "Desktop programs"},
          {"id": "ssd", "title": "Disk (SSD)", "gb": 1000, "bar": True, "used_gb": 519.3, "used_label": "Windows and other files"}]
CONTEXT = {"id": "context", "title": "Context", "kind": "context", "place": [{"block": "gpu", "gb": 0.4}, {"block": "gpu2", "gb": 0.4}]}
MODEL = {"id": "model", "title": "Qwen Flash IQ3_S", "kind": "model", "place": [{"block": "gpu", "gb": 14.8}, {"block": "gpu2", "gb": 5.5}, {"block": "ssd", "gb": 131.9}]}
UNMEASURED = {"id": "model", "title": "Qwen Flash IQ3_S", "kind": "model", "measured": False, "place": [{"block": "ssd"}]}
HALF_UNMEASURED = {**UNMEASURED, "place": [{"block": "ssd", "share": 0.5}]}
FILL_EVENTS = [(1, {"action": "show", "targets": ["gpu", "gpu2", "ssd"]}), (2, {"action": "fill", "targets": ["model", "context"]})]
UNMEASURED_SCRIPT = """
  const chips = [...document.querySelectorAll(".hs-chip")].map((chip) => ({text: chip.textContent.trim(), kind: [...chip.querySelector(".hs-swatch").classList].find((name) => name.startsWith("k-"))}));
  const track = document.querySelector(".hs-bar").getBoundingClientRect();
  const hatched = [...document.querySelectorAll(".hs-seg.k-unknown")].map((slice) => slice.getBoundingClientRect().width);
  return {chips, hatched, trackWidth: track.width, text: document.body.innerText};
"""


def test_a_part_that_was_never_measured_is_hatched_and_shows_no_number_defect():
    # Defect: every part had to carry gigabytes, so a part nobody measured (a model's file on the disk) was drawn with a made-up size,
    # and its label and the colour key printed that number. Fix: a part with `measured: false` has places with no `gb`; it is one
    # hatched area over the room its block has left (or `share` of it). Its label and the colour key name the part only, never
    # "not measured" (the owner: the video never says what is unknown); the key once read "Context" for an unmeasured model.
    full, half, measured = probe([make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [UNMEASURED, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [HALF_UNMEASURED, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [MODEL, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT)])
    if not (full and half and measured):
        return
    own = [chip for chip in full["chips"] if chip["text"].lower().startswith("qwen flash iq3_s")]
    harness.check("the unmeasured part's label is its name alone, with no number and no 'not measured'",
                  len(own) >= 1 and all(chip["text"] == "Qwen Flash IQ3_S" for chip in own), str(own))
    harness.check("no chip anywhere says 'not measured'", not [chip for chip in full["chips"] if "not measured" in chip["text"].lower()],
                  str(full["chips"]))
    unknown_keys = [chip["text"] for chip in full["chips"] if chip["kind"] == "k-unknown"]
    harness.check("the colour key names the hatched area by the part's title, never 'Context'",
                  unknown_keys and "Context" not in unknown_keys, str(full["chips"]))
    harness.check("no line of the page that names the unmeasured part holds 'GB'",
                  not [line for line in full["text"].splitlines() if "qwen flash" in line.lower() and "gb" in line.lower()], full["text"][:400])
    room = (1000 - 519.3) / 1000 * (full["trackWidth"] - 8)
    harness.check("one hatched area covers the room the disk has left", len(full["hatched"]) == 1 and abs(full["hatched"][0] - room) <= 4, f"{full['hatched']} against {room:.1f}")
    harness.check("a `share` of 0.5 covers half of that room", len(half["hatched"]) == 1 and abs(half["hatched"][0] - room / 2) <= 4, f"{half['hatched']} against {room / 2:.1f}")
    harness.check("a measured part still shows its gigabytes and has no hatched area", measured["hatched"] == []
                  and any(chip["text"].lower() == "qwen flash iq3_s 131.9 gb" for chip in measured["chips"]), str(measured["chips"]))


STACK_EVENTS = [(1, {"action": "show", "targets": ["gpu", "gpu2", "ssd"]}), (1, {"action": "highlight", "targets": ["gpu2"]}),
                (1, {"action": "callout", "targets": ["gpu2"], "text": "Little room left\nthe pipeline is sized to it"}),
                (2, {"action": "fill", "targets": ["model", "context"]}), (2, {"action": "highlight", "targets": ["ssd"]}),
                (2, {"action": "callout", "targets": ["ssd"], "text": "Pieces of 1,280 tokens\nnot 12,800"}),
                (3, {"action": "highlight", "targets": ["gpu"]}), (3, {"action": "callout", "targets": ["gpu"], "text": "One card is faster here."})]
CALLOUT_ROOM_SCRIPT = """
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const labels = [...document.querySelectorAll(".hs-co-box")].filter((label) => parseFloat(getComputedStyle(label).opacity) > 0.9).map((label) => ({
    box: rectOf(label),
    rows: [...label.querySelectorAll(".hs-co-text > div")].map((row) => {
      const range = document.createRange();
      range.selectNodeContents(row);
      const lineWidths = {};
      [...range.getClientRects()].forEach((rect) => { lineWidths[Math.round(rect.top)] = Math.max(lineWidths[Math.round(rect.top)] || 0, rect.width); });
      return Object.values(lineWidths);
    })}));
  const others = [...document.querySelectorAll(".hs-block, .hs-cell, .hs-chip, .hs-tag")].map(rectOf);
  return {labels, others, frame: {width: innerWidth, height: innerHeight}};
"""
STACK_DATA = {"unit_gb": 2, "blocks": BLOCKS, "parts": [MODEL, CONTEXT]}
STACK_TIMES = (2.9, 5.9, LATE)


def _overlaps(first: dict, second: dict) -> bool:
    return first["left"] < second["right"] and second["left"] < first["right"] and first["top"] < second["bottom"] and second["top"] < first["bottom"]


def test_a_callout_stands_in_free_room_in_a_box_that_fits_its_text_defect():
    # Defect: in a full drawing area a callout lay over a block's cells and words (it hid "Qwen Flash IQ3_S 131.9 GB" and a legend line),
    # and a wrapped label left one short word ("IT") alone on its last line in a box wider than its text. Fix: the stack leaves a free
    # column beside it (or room in a gap, or under it) and every label stands there, never over a block; its words break into lines of
    # about the same length and its box is as wide as its widest line needs, in the arcade and plain looks, wide and tall.
    cases = [(name, {**STACK_DATA, "arcade": arcade}, resolution, time) for name, arcade, resolution in
             (("arcade wide", True, WIDE), ("plain wide", False, WIDE), ("arcade tall", True, TALL), ("plain tall", False, TALL)) for time in STACK_TIMES]
    found_list = probe([make_case("hardware_stack", data, STACK_EVENTS, CALLOUT_ROOM_SCRIPT, time=time, resolution=resolution) for _, data, resolution, time in cases])
    if not all(found_list):
        return
    for (name, _, _, time), found in zip(cases, found_list):
        label = f"{name} at {time} s"
        harness.check(f"{label}: one label shows", len(found["labels"]) >= 1, str(found["labels"]))
        for shown in found["labels"]:
            box = shown["box"]
            covered = [other for other in found["others"] if _overlaps(box, other)]
            harness.check(f"{label}: the label lies over no block, cell or word of the stack", not covered, f"{box} over {covered[:2]}")
            harness.check(f"{label}: the label is inside the frame", box["left"] >= 0 and box["top"] >= 0 and box["right"] <= found["frame"]["width"]
                          and box["bottom"] <= found["frame"]["height"], str(box))
            widest = max(max(row) for row in shown["rows"])
            harness.check(f"{label}: the box is no wider than its widest line needs", box["right"] - box["left"] - 44 <= widest + 3, f"{box['right'] - box['left']} px for {widest} px of words")
            for row in shown["rows"]:
                harness.check(f"{label}: no wrapped line is a short word alone", len(row) < 2 or min(row) >= 0.4 * max(row), str(row))


KIND_BLOCKS = [{"id": "gpu", "title": "Graphics card 1", "gb": 15.9, "note": "RTX 5060 Ti", "used_gb": 0.5, "used_label": "Windows"},
               {"id": "gpu2", "title": "Graphics card 2", "gb": 8, "note": "RTX 3070 Ti", "used_gb": 5.5, "used_label": "Model layers", "used_kind": "model"},
               {"id": "ram", "title": "Main memory", "gb": 48, "used_gb": 16, "used_label": "Kept free", "used_kind": "kept_free"}]
KIND_PARTS = [{"id": "context", "title": "Context", "kind": "context", "place": [{"block": "gpu", "gb": 0.4}]}]
KIND_EVENTS = [(1, {"action": "show", "targets": ["gpu", "gpu2", "ram"]}), (2, {"action": "fill", "targets": ["context"]})]
KIND_SCRIPT = """
  const kindOf = (element) => [...element.classList].find((name) => name.startsWith("k-"));
  const chips = [...document.querySelectorAll(".hs-chip")].map((chip) => ({text: chip.textContent.trim(), kind: kindOf(chip.querySelector(".hs-swatch"))}));
  const slices = [...document.querySelectorAll(".hs-seg")].map((slice) => {
    const style = getComputedStyle(slice);
    return {kind: kindOf(slice), image: style.backgroundImage, colour: style.backgroundColor, border: style.borderTopStyle, opacity: parseFloat(style.opacity)};
  });
  return {chips, slices};
"""
LEGEND_WORDS = {"already used", "kept free", "model", "context"}


def _find_legend_kinds(found: dict) -> list[str]:
    return sorted(chip["kind"] for chip in found["chips"] if chip["text"].lower() in LEGEND_WORDS)


HEAD_SCRIPT = """
  const cellTop = Math.min(...[...document.querySelectorAll(".hs-cell")].map((cell) => cell.getBoundingClientRect().top));
  const head = document.querySelector(".hs-head").getBoundingClientRect();
  return {cellTop, headBottom: head.bottom};
"""


def test_a_blocks_note_never_runs_under_its_cells_defect():
    # Defect: in a tall frame a graphics card's note wrapped onto a second line under the first cells, though the page had measured one line: the
    # copy it measured had no colour, so no border, and was 10 px wider inside than the drawn block. Fix: the copy has a colour, and its border.
    note_list = ["RTX 5060 Ti", "RTX 5060 Ti O", "RTX 5060 Ti OC", "RTX 5060 Ti OC 1", "RTX 5060", "RTX 506", "RTX 50", "RTX 5"]
    case_list = []
    for note in note_list:
        blocks = [{**KIND_BLOCKS[0], "title": "Graphics card", "icon": "gpu", "note": note}, {"id": "ram", "title": "Main memory", "gb": 48}]
        parts = [{"id": "model", "title": "Model", "kind": "model", "place": [{"block": "gpu", "gb": 10.4}]}]
        case_list.append(make_case("hardware_stack", {"unit_gb": 2, "blocks": blocks, "parts": parts}, [(1, {"action": "show", "targets": ["gpu", "ram"]})],
                                   HEAD_SCRIPT, resolution=TALL))
    for note, found in zip(note_list, probe(case_list)):
        harness.check(f"the head with the note {note} ends over the cells", found and found["headBottom"] <= found["cellTop"], str(found))


def test_the_colour_key_calls_the_context_by_its_parts_own_title_defect():
    # Defect: the context part was titled "Prompt memory" under its block while the colour key still said "Context", two names for one
    # thing. Fix: when every context part has one title, the key item uses it.
    parts = [{**KIND_PARTS[0], "title": "Prompt memory"}]
    found = probe([make_case("hardware_stack", {"unit_gb": 2, "arcade": True, "blocks": KIND_BLOCKS, "parts": parts}, KIND_EVENTS, KIND_SCRIPT)])[0]
    if not found:
        return
    words = [chip["text"].lower() for chip in found["chips"] if chip["kind"] == "k-context"]
    harness.check("the key's context item reads 'prompt memory', never 'context'", "prompt memory" in words and "context" not in words, str(words))


def test_a_used_part_names_its_kind_and_only_other_files_are_the_grey_hatch_defect():
    # Defect: memory the engine keeps free ("Kept free") and a second card's model layers were drawn in the same grey hatch the colour
    # key calls "Already used" (Windows and other files), so they read as Windows files. Fix: a block's `used_kind` names what its used part
    # is: already_used (the default, the hatch), kept_free (an empty dashed outline, key item "Kept free") or model (the model's
    # colour); each kind has its own key item, and a kind no block draws has none.
    kinds, arcade, plain = probe([make_case("hardware_stack", {"unit_gb": 2, "blocks": KIND_BLOCKS, "parts": KIND_PARTS}, KIND_EVENTS, KIND_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "arcade": True, "blocks": KIND_BLOCKS, "parts": KIND_PARTS}, KIND_EVENTS, KIND_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "parts": KIND_PARTS,
                                                               "blocks": [{key: value for key, value in block.items() if key != "used_kind"} for block in KIND_BLOCKS]},
                                            KIND_EVENTS, KIND_SCRIPT)])
    if not (kinds and arcade and plain):
        return
    for name, found in (("plain look", kinds), ("arcade look", arcade)):
        harness.check(f"{name}: the colour key has one item each for already used, kept free, the model and the context",
                      _find_legend_kinds(found) == ["k-context", "k-kept_free", "k-model", "k-used"], str(found["chips"]))
        label_kinds = {chip["text"].lower(): chip["kind"] for chip in found["chips"]}
        harness.check(f"{name}: the words under each block carry their own kind",
                      label_kinds.get("windows 0.5 gb") == "k-used" and label_kinds.get("kept free 16 gb") == "k-kept_free"
                      and label_kinds.get("model layers 5.5 gb") == "k-model", str(label_kinds))
        kept = [slice_ for slice_ in found["slices"] if slice_["kind"] == "k-kept_free"]
        harness.check(f"{name}: the kept-free part is an empty dashed outline, no hatch and no fill",
                      len(kept) > 0 and all(slice_["border"] == "dashed" and slice_["image"] == "none" and slice_["colour"] == "rgba(0, 0, 0, 0)"
                                            and slice_["opacity"] == 1 for slice_ in kept), str(kept))
        used = [slice_ for slice_ in found["slices"] if slice_["kind"] == "k-used"]
        harness.check(f"{name}: only the other files keep the grey hatch", len(used) > 0 and all("repeating-linear-gradient" in slice_["image"] for slice_ in used), str(used))
    harness.check("without `used_kind` every used part is the grey hatch and the key has no kept-free or extra model item",
                  _find_legend_kinds(plain) == ["k-context", "k-used"] and {slice_["kind"] for slice_ in plain["slices"]} == {"k-used", "k-context"},
                  f"{_find_legend_kinds(plain)} {sorted({slice_['kind'] for slice_ in plain['slices']})}")
