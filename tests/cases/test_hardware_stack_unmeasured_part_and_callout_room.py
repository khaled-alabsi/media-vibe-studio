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
    # hatched area over the room its block has left (or `share` of it), and its label and the colour key say "not measured".
    full, half, measured = probe([make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [UNMEASURED, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [HALF_UNMEASURED, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT),
                                  make_case("hardware_stack", {"unit_gb": 2, "blocks": BLOCKS, "parts": [MODEL, CONTEXT]}, FILL_EVENTS, UNMEASURED_SCRIPT)])
    if not (full and half and measured):
        return
    own = [chip for chip in full["chips"] if chip["text"].lower().startswith("qwen flash iq3_s")]
    harness.check("the unmeasured part's label says not measured and holds no number", len(own) == 1 and own[0]["text"].lower().endswith("not measured")
                  and not any(character.isdigit() for character in own[0]["text"].replace("IQ3_S", "").replace("iq3_s", "")), str(own))
    legend = [chip for chip in full["chips"] if chip["kind"] == "k-unknown" and chip["text"].lower() == "not measured"]
    harness.check("the colour key names the hatched area 'Not measured'", len(legend) == 1, str(full["chips"]))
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
