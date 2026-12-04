"""The bar chart draws measures that name one scale on that scale and can say what was held fixed; the hardware stack's legends and notes are
big enough to read in a phone-sized preview. These cases open pages in a browser, so the unit run stops them as integration
cases: `--integration` runs them. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

SAME_UNIT = {"series": [{"id": "whole", "title": "Whole file", "unit": "GB", "colour": "warning", "scale": "size"},
                        {"id": "experts", "title": "Experts only", "unit": "GB", "colour": "success", "scale": "size"}],
             "cases": [{"id": "big", "title": "IQ3_S", "values": [78, 50]}, {"id": "small", "title": "Q2_0", "values": [39, 25]}]}
OTHER_UNITS = {"series": [{"id": "read", "title": "Reading", "unit": "tokens a second", "colour": "success"},
                          {"id": "write", "title": "Writing", "unit": "tokens a second", "colour": "warning"}],
               "cases": [{"id": "big", "title": "IQ3_S", "values": [800, 50]}, {"id": "small", "title": "Q2_0", "values": [400, 25]}]}
EVENTS = [(1, {"action": "show", "targets": ["big", "small"]})]
WIDTH_SCRIPT = """
  return [...document.querySelectorAll(".bp-bar")].map((bar) => parseFloat(bar.style.width));
"""
NOTE_TEXT = "IQ3_S, one card, 1,061-token prompt"
LONG_NOTE_TEXT = "IQ3_S, one graphics card, the same 1,061-token prompt, the same server settings"
NOTE_SCRIPT = """
  const area = D2V.contentArea();
  const note = document.querySelector(".bp-note");
  const panel = document.querySelector(".bp-panel").getBoundingClientRect();
  if (!note) { return null; }
  const box = note.getBoundingClientRect();
  return {text: note.textContent.trim(), fontPx: parseFloat(getComputedStyle(note).fontSize), top: box.top, bottom: box.bottom, left: box.left, right: box.right,
          panelBottom: panel.bottom, area: {left: area.left, right: area.right, top: area.top, bottom: area.bottom}, frame: {width: innerWidth, height: innerHeight}};
"""


def test_bar_panels_draw_measures_of_one_unit_on_one_scale_defect():
    # Defect: every measure had its own scale, so "whole file 78 GB" and "experts only 50 GB" were drawn as equal bars and the chart
    # lied. Fix: measures that name the same `scale` share it (the biggest number of any of them fills the bar room). Defect of
    # that first fix: it shared by unit, so writing at 50 tokens a second became a sliver beside reading at 800; measures that
    # name no scale keep one each, whatever their unit.
    same, other = probe([make_case("bar_panels", SAME_UNIT, EVENTS, WIDTH_SCRIPT), make_case("bar_panels", OTHER_UNITS, EVENTS, WIDTH_SCRIPT)])
    if not (same and other):
        return
    # bars come case by case, each case's measures in order: [big whole, big experts, small whole, small experts]
    harness.check("78 GB and 50 GB are drawn 78 to 50 long", abs(same[1] / same[0] - 50 / 78) <= 0.01, str(same))
    harness.check("39 GB is half of 78 GB, and 25 GB half of 50 GB", abs(same[2] / same[0] - 0.5) <= 0.01 and abs(same[3] / same[1] - 0.5) <= 0.01, str(same))
    harness.check("reading and writing in one unit but no shared scale: each measure's biggest bar is as long as the other's", abs(other[0] - other[1]) <= 1 and abs(other[2] / other[0] - 0.5) <= 0.01, str(other))


def test_bar_panels_show_a_note_of_what_was_held_fixed_in_a_readable_size_defect():
    # Defect: a comparison could not say what was held the same ("IQ3_S, one card, 1,061-token prompt"). Fix: an optional `note`
    # stands in one line under the panels, at least 22 px high in a 1080-high frame (the arcade look in its own font), inside the
    # frame and the drawing area, clear of the panels; a long note wraps instead of running off the frame.
    cases = [("plain wide", {**SAME_UNIT, "note": NOTE_TEXT}, WIDE), ("arcade wide", {**SAME_UNIT, "arcade": True, "note": NOTE_TEXT}, WIDE),
             ("arcade wide, long note", {**SAME_UNIT, "arcade": True, "note": LONG_NOTE_TEXT}, WIDE),
             ("plain tall", {**SAME_UNIT, "note": NOTE_TEXT}, TALL)]
    found_list = probe([make_case("bar_panels", data, EVENTS, NOTE_SCRIPT, resolution=resolution) for _, data, resolution in cases])
    without = probe([make_case("bar_panels", SAME_UNIT, EVENTS, NOTE_SCRIPT)])[0]
    if not all(found_list):
        return
    harness.check("with no note nothing is added", without is None, str(without))
    for (name, data, _), found in zip(cases, found_list):
        harness.check(f"{name}: the note shows its words", found["text"].lower() == data["note"].lower(), found["text"])
        harness.check(f"{name}: the note's letters are at least 22 px", found["fontPx"] >= 22, f"{found['fontPx']} px")
        harness.check(f"{name}: the note stands under the panel, inside the drawing area and the frame",
                      found["top"] >= found["panelBottom"] - 1 and found["bottom"] <= found["area"]["bottom"] + 1 and found["left"] >= found["area"]["left"] - 1
                      and found["right"] <= found["area"]["right"] + 1 and found["right"] <= found["frame"]["width"] and found["bottom"] <= found["frame"]["height"],
                      str(found))
    wide = found_list[0]
    harness.check("a short note stands on one line", wide["bottom"] - wide["top"] <= wide["fontPx"] * 1.6, str(wide))


LEGEND_SCRIPT = """
  const sizes = (selector) => [...document.querySelectorAll(selector)].map((element) => parseFloat(getComputedStyle(element).fontSize));
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const area = D2V.contentArea();
  const parts = [...document.querySelectorAll(".hs-block, .hs-cell, .hs-tag")].map(rectOf);
  return {note: sizes(".hs-note"), chip: sizes(".hs-chip"), used: sizes(".hs-used"), area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right},
          frame: {width: innerWidth, height: innerHeight},
          top: Math.min(...parts.map((box) => box.top)), bottom: Math.max(...parts.map((box) => box.bottom)),
          left: Math.min(...parts.map((box) => box.left)), right: Math.max(...parts.map((box) => box.right))};
"""
LEGEND_BLOCKS = [{"id": "gpu", "title": "Graphics card", "gb": 15.9, "note": "RTX 5060 Ti", "used_gb": 0.5, "used_label": "Windows"},
                 {"id": "ram", "title": "Main memory", "gb": 48, "note": "16 GB at first, then 48 GB", "used_gb": 6, "used_label": "System and programs"},
                 {"id": "ssd", "title": "Disk (SSD)", "gb": 1000, "bar": True, "used_gb": 651, "used_label": "System and files"}]
LEGEND_PARTS = [{"id": "model", "title": "Model", "kind": "model", "place": [{"block": "gpu", "gb": 10.4}, {"block": "ram", "gb": 38.5}, {"block": "ssd", "gb": 78}]},
                {"id": "context", "title": "Context", "kind": "context", "place": [{"block": "gpu", "gb": 1.1}, {"block": "ram", "gb": 2.3}]}]
LEGEND_DATA = {"unit_gb": 2, "blocks": LEGEND_BLOCKS, "parts": LEGEND_PARTS}
LEGEND_EVENTS = [(1, {"action": "show", "targets": ["gpu", "ram", "ssd"]}), (2, {"action": "fill", "targets": ["model", "context"]})]
LEGEND_PLAIN = {"unit_gb": 4, "blocks": [{"id": "gpu", "title": "Graphics card", "gb": 8, "note": "RTX 3070 Ti"},
                                         {"id": "ram", "title": "Main memory", "gb": 16, "note": "two sticks"}],
                "file": {"id": "model", "title": "The model, 13 GB", "gb": 13}}
LEGEND_PLAIN_EVENTS = [(1, {"action": "show", "targets": ["gpu", "ram"]}), (2, {"action": "fill", "targets": ["model"]})]
MIN_LEGEND_PX = 24


def test_a_wide_hardware_stacks_legends_and_notes_are_at_least_24_px_defect():
    # Defect: the legend under each block and the note beside its name were about 18 px high in a 1080-high frame, unreadable in a
    # phone-sized preview. Fix: in a wide video the legend, the note and the words on a disk bar are at least 24 px, in the arcade
    # look and the plain one, and the stack still fills the drawing area and stays inside the frame.
    cases = [("plain, parts", LEGEND_DATA, LEGEND_EVENTS), ("arcade, parts", {**LEGEND_DATA, "arcade": True}, LEGEND_EVENTS),
             ("plain, notes", LEGEND_PLAIN, LEGEND_PLAIN_EVENTS), ("arcade, notes", {**LEGEND_PLAIN, "arcade": True}, LEGEND_PLAIN_EVENTS)]
    found_list = probe([make_case("hardware_stack", data, events, LEGEND_SCRIPT, resolution=WIDE) for _, data, events in cases])
    if not all(found_list):
        return
    for (name, _, _), found in zip(cases, found_list):
        words = found["note"] + found["chip"] + found["used"]
        harness.check(f"{name}: every note, legend line and bar word is at least {MIN_LEGEND_PX} px", bool(words) and min(words) >= MIN_LEGEND_PX,
                      f"note {found['note']}, legend {found['chip']}, bar {found['used']}")
        area_height = found["area"]["bottom"] - found["area"]["top"]
        harness.check(f"{name}: the stack stays inside the frame and fills at least 70% of the drawing area's height",
                      found["left"] >= 0 and found["right"] <= found["frame"]["width"] and found["top"] >= 0 and found["bottom"] <= found["frame"]["height"]
                      and found["bottom"] - found["top"] >= 0.7 * area_height, str([found["left"], found["top"], found["right"], found["bottom"]]))
