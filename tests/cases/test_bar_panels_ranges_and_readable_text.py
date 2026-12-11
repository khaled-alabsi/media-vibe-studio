"""A value measured more than once is drawn as a range, the numbers beside growing bars never show a value nobody measured, and the
case names, the unit lines, the notes and a table's header are readable in a wide frame. These cases open pages in a browser, so the
unit run stops them as integration cases: `--integration` runs them. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to
see each test fail on them."""

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe

import theme

FRAME_HEIGHT_WIDE = 1080
MIN_TEXT_PX = 0.03 * FRAME_HEIGHT_WIDE         # a wide frame: a case name, a unit line and a note are at least 3% of the frame's height
MIN_CONTRAST = 4.5

RANGE_DATA = {"series": [{"id": "read", "title": "Reading", "unit": "tokens a second", "colour": "success"},
                         {"id": "write", "title": "Writing", "unit": "tokens a second", "colour": "warning"}],
              "cases": [{"id": "ram16", "title": "16 GB", "values": [202.2, [24.8, 32.8]]},
                        {"id": "ram48", "title": "48 GB", "values": [[387.1, 400], 51.6]}]}
SINGLE_DATA = {**RANGE_DATA, "cases": [{"id": "ram16", "title": "16 GB", "values": [202.2, 24.8]},
                                       {"id": "ram48", "title": "48 GB", "values": [387.1, 51.6]}]}
EVENTS = [(1, {"action": "show", "targets": ["ram16", "ram48"]})]
BAR_SCRIPT = """
  const bars = [...document.querySelectorAll(".bp-bar")];
  return {values: [...document.querySelectorAll(".bp-value")].map((value) => value.textContent.trim()),
          shown: [...document.querySelectorAll(".bp-value")].map((value) => Number(getComputedStyle(value).opacity)),
          barWidths: bars.map((bar) => parseFloat(bar.style.width)), drawnWidths: bars.map((bar) => bar.getBoundingClientRect().width),
          hatches: bars.map((bar) => { const hatch = bar.querySelector(".bp-range");
                                       return hatch ? {share: parseFloat(getComputedStyle(hatch).getPropertyValue("--range-low")), width: hatch.getBoundingClientRect().width,
                                                       left: hatch.getBoundingClientRect().left - bar.getBoundingClientRect().left} : null; })};
"""


def test_bar_panels_draw_a_value_measured_more_than_once_as_a_range_defect():
    # Defect: a value measured several times could only be one number, so a speed that varied between 24.8 and 32.8 was drawn as one of
    # them. Fix: a case's value may be [min, max]: the bar runs to max, the part from min to max is hatched, and the number reads
    # "24.8–32.8". A single number is drawn as it was.
    found, single = probe([make_case("bar_panels", RANGE_DATA, EVENTS, BAR_SCRIPT), make_case("bar_panels", SINGLE_DATA, EVENTS, BAR_SCRIPT)])
    if not (found and single):
        return
    # bars come case by case, each case's measures in order: [ram16 read, ram16 write, ram48 read, ram48 write]
    harness.check("a range reads min, a dash, max, with the most decimals of the two", found["values"] == ["202.2", "24.8–32.8", "387.1–400.0", "51.6"], str(found["values"]))
    harness.check("single numbers read as before", single["values"] == ["202.2", "24.8", "387.1", "51.6"], str(single["values"]))
    harness.check("only the two ranges are hatched", [hatch is not None for hatch in found["hatches"]] == [False, True, True, False], str(found["hatches"]))
    harness.check("a single-number page has no hatch", all(hatch is None for hatch in single["hatches"]), str(single["hatches"]))
    write_hatch = found["hatches"][1]
    write_bar = found["drawnWidths"][1]
    harness.check("the bar runs to the biggest measure: 32.8 is as long as 32.8 of the 51.6 scale",
                  abs(found["barWidths"][1] / found["barWidths"][3] - 32.8 / 51.6) <= 0.01, str(found["barWidths"]))
    harness.check("the hatched part starts at 24.8 of 32.8 of the bar and runs to the bar's end",
                  abs(write_hatch["left"] / write_bar - 24.8 / 32.8) <= 0.03 and abs((write_hatch["left"] + write_hatch["width"]) / write_bar - 1) <= 0.06,
                  f"{write_hatch} in a bar {write_bar} long")


def test_bar_panels_show_the_final_number_from_the_first_frame_defect():
    # Defect: while the bars grew, the number beside a bar counted up through values never measured ("45.5 / 5.6" on the way to 202.2 /
    # 24.8). Fix: each number stands whole, as its final number or range, from its bar's first frame; only the bar grows.
    times = [0.45, 0.8, LATE]
    found_list = probe([make_case("bar_panels", RANGE_DATA, EVENTS, BAR_SCRIPT, time=time) for time in times])
    if not all(found_list):
        return
    final = found_list[-1]["values"]
    for time, found in zip(times, found_list):
        harness.check(f"at {time} s every number reads its final value", found["values"] == final, f"{found['values']} against {final}")
    growing = found_list[1]
    harness.check("at 0.8 s the bars are still growing", all(drawn < width - 1 for drawn, width in zip(growing["drawnWidths"], growing["barWidths"])),
                  f"{growing['drawnWidths']} of {growing['barWidths']}")
    harness.check("at 0.8 s the numbers are on the page", all(opacity > 0.99 for opacity in growing["shown"]), str(growing["shown"]))


READABLE_SCRIPT = """
  const size = (element) => parseFloat(getComputedStyle(element).fontSize);
  const rectOf = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, right: box.right, top: box.top, bottom: box.bottom}; };
  const frame = {width: innerWidth, height: innerHeight};
  const notes = [...document.querySelectorAll(".bp-note")];
  const panels = [...document.querySelectorAll(".bp-panel")];
  const area = D2V.contentArea();
  const fitsInHead = [...document.querySelectorAll(".bp-head")].map((head) => {
    const box = head.getBoundingClientRect();
    const parts = [...head.querySelectorAll(".bp-key, .bp-title, .bp-unit")].map(rectOf);
    return parts.every((part) => part.top >= box.top - 1 && part.bottom <= box.bottom + 1 && part.left >= box.left - 1 && part.right <= box.right + 1);
  });
  const labels = [...document.querySelectorAll(".bp-label")];
  const bars = [...document.querySelectorAll(".bp-bar")].map(rectOf);
  const everything = [...panels, ...notes, ...labels].map(rectOf);
  return {labels: labels.map(size), units: [...document.querySelectorAll(".bp-key-unit, .bp-unit")].map(size), notes: notes.map(size), fitsInHead,
          labelsClearOfBars: labels.every((label) => { const range = document.createRange(); range.selectNodeContents(label); const text = range.getBoundingClientRect();
                                                         return bars.every((bar) => text.right <= bar.left + 1 || text.bottom <= bar.top || text.top >= bar.bottom); }),
          valuesInPanels: [...document.querySelectorAll(".bp-value")].every((value) => { const box = value.getBoundingClientRect();
                                                                                         return panels.some((panel) => { const room = panel.getBoundingClientRect();
                                                                                           return box.left >= room.left && box.right <= room.right; }); }),
          inFrame: everything.every((box) => box.left >= 0 && box.top >= 0 && box.right <= frame.width && box.bottom <= frame.height),
          panelBottom: Math.max(...panels.map((panel) => panel.getBoundingClientRect().bottom)), areaBottom: area.bottom,
          noteTop: Math.min(...notes.map((note) => note.getBoundingClientRect().top))};
"""
LONG_UNITS = {"series": [{"id": "read", "title": "Reading", "unit": "tokens a second read", "colour": "success"},
                         {"id": "write", "title": "Writing", "unit": "tokens a second written", "colour": "warning"}],
              "cases": [{"id": "k1", "title": "1 thousand", "values": [357.4, 52]}, {"id": "k24", "title": "24 thousand", "values": [1011.3, 42.1]},
                        {"id": "k249", "title": "249 thousand", "values": [1386.7, 39]}, {"id": "m1", "title": "1 million", "values": [574, 30.5]}]}
LONG_UNITS_EVENTS = [(1, {"action": "show", "targets": ["k1", "k24", "k249", "m1"]})]
NOTE = "Q2_0, one graphics card, the same 1,061-token prompt, the same server settings"


def test_bar_panels_case_names_unit_lines_and_notes_are_at_least_3_percent_of_a_wide_frame_defect():
    # Defect: in a 1080-high frame the case names were about 18 px, the unit lines under the legend 12 to 14 px and the note 22 px,
    # unreadable in a phone-sized preview. Fix: in a wide frame a case name, a unit line and the note are at least 3% of the frame's
    # height (32.4 px of 1080), in the arcade look and the plain one, one panel or one per measure; the legend's band grows to hold
    # them, everything stays inside the frame, and the note stays clear of the panels.
    cases = [("plain", {**LONG_UNITS, "note": NOTE}), ("arcade", {**LONG_UNITS, "arcade": True, "note": NOTE}),
             ("arcade, panel per measure", {**LONG_UNITS, "arcade": True, "grouped": False, "note": NOTE}),
             ("plain, panel per measure", {**LONG_UNITS, "grouped": False, "note": NOTE})]
    found_list = probe([make_case("bar_panels", data, LONG_UNITS_EVENTS, READABLE_SCRIPT, resolution=WIDE) for _, data in cases])
    if not all(found_list):
        return
    for (name, _), found in zip(cases, found_list):
        harness.check(f"{name}: every case name is at least {MIN_TEXT_PX:.1f} px", bool(found["labels"]) and min(found["labels"]) >= MIN_TEXT_PX - 0.01, str(found["labels"]))
        harness.check(f"{name}: every unit line is at least {MIN_TEXT_PX:.1f} px", bool(found["units"]) and min(found["units"]) >= MIN_TEXT_PX - 0.01, str(found["units"]))
        harness.check(f"{name}: the note is at least {MIN_TEXT_PX:.1f} px", bool(found["notes"]) and min(found["notes"]) >= MIN_TEXT_PX - 0.01, str(found["notes"]))
        harness.check(f"{name}: the legend or head holds its words inside its band", all(found["fitsInHead"]), str(found["fitsInHead"]))
        harness.check(f"{name}: everything is inside the frame, the names clear of the bars, the numbers inside their panel",
                      found["inFrame"] and found["labelsClearOfBars"] and found["valuesInPanels"], str(found))
        harness.check(f"{name}: the note stands under the panels", found["noteTop"] >= found["panelBottom"] - 1, f"note top {found['noteTop']}, panels end {found['panelBottom']}")


TALL_MIN_TEXT_PX = 34                          # a tall frame: every text is at least this high
TALL_LOWEST_PX = 1600                          # a tall frame: nothing reaches under this row (YouTube prints the title and channel under 1632)
TALL_SCRIPT = """
  const size = (element) => parseFloat(getComputedStyle(element).fontSize);
  const texts = [...document.querySelectorAll(".bp-label, .bp-value, .bp-key-title, .bp-key-unit, .bp-title, .bp-unit, .bp-note")];
  const drawn = [...document.querySelectorAll(".bp-panel, .bp-note, .bp-label, .bp-bar, .bp-value")];
  return {sizes: texts.map((text) => [text.className, text.textContent.trim(), size(text)]),
          lowest: Math.max(...drawn.map((element) => element.getBoundingClientRect().bottom)),
          key_overlaps: [...document.querySelectorAll(".bp-key")].filter((key) => key.querySelector(".bp-key-unit")).map((key) =>
            key.querySelector(".bp-key-title").getBoundingClientRect().bottom - key.querySelector(".bp-key-unit").getBoundingClientRect().top),
          legend_room: Math.min(999, ...[...document.querySelectorAll(".bp-head")].filter((head) => head.querySelector(".bp-legend")).map((head) =>
            head.querySelector(".bp-legend").getBoundingClientRect().top - head.getBoundingClientRect().top))};
"""
SPEEDS_BY_CARD ={"arcade": True, "series": RANGE_DATA["series"],
                  "cases": [{"id": "one16", "title": "1 card, 16 GB", "values": [933, 28]}, {"id": "two16", "title": "2 cards, 16 GB", "values": [[477.6, 485.6], [33.5, 36.6]]},
                            {"id": "one", "title": "1 card, 48 GB", "values": [1010.9, 42.1]}, {"id": "two", "title": "2 cards, 48 GB", "values": [747.6, 50]}],
                  "note": "IQ3_S, the same 24,071-token prompt"}
SPEEDS_BY_CARD_EVENTS = [(1, {"action": "show", "targets": ["one16", "two16", "one", "two"]})]
SPEEDS_BY_MEMORY = {"arcade": True, "series": RANGE_DATA["series"],
                    "cases": [{"id": "ram16", "title": "16 GB", "values": [202.2, [24.8, 32.8]]}, {"id": "ram24", "title": "24 GB", "values": [263.9, 29.5]},
                              {"id": "ram48", "title": "48 GB", "values": [387.1, 51.6]}],
                    "note": "IQ3_S, one card, the same 1,061-token prompt"}
SPEEDS_BY_MEMORY_EVENTS = [(1, {"action": "show", "targets": ["ram16", "ram24", "ram48"]})]


def test_bar_panels_in_a_tall_frame_have_34_px_words_and_stay_above_youtubes_bottom_band_defect():
    # Defect: in a 1080 x 1920 Short the arcade chart's note was about 25 px high at y 1833, the legend's "tokens a second" about 24 px,
    # a case name such as "1 card, 16 GB" about 28 px, and the last case's bars reached y 1730, under the title and channel name YouTube
    # prints over the bottom 15% of the frame (from y 1632). Fix: in a tall frame every word of the chart is at least 34 px, and the chart
    # and its note end by y 1600, in the arcade look and the plain one, one diagram or one panel per measure.
    cases = [("arcade, four cards", SPEEDS_BY_CARD, SPEEDS_BY_CARD_EVENTS), ("arcade, three memories", SPEEDS_BY_MEMORY, SPEEDS_BY_MEMORY_EVENTS),
             ("plain, four cards", {**SPEEDS_BY_CARD, "arcade": False}, SPEEDS_BY_CARD_EVENTS),
             ("arcade, panel per measure", {**SPEEDS_BY_MEMORY, "grouped": False}, SPEEDS_BY_MEMORY_EVENTS)]
    found_list = probe([make_case("bar_panels", data, events, TALL_SCRIPT, resolution=TALL) for _, data, events in cases])
    if not all(found_list):
        return
    for (name, _, _), found in zip(cases, found_list):
        small = [entry for entry in found["sizes"] if entry[2] < TALL_MIN_TEXT_PX - 0.01]
        harness.check(f"{name}: every word is at least {TALL_MIN_TEXT_PX} px", bool(found["sizes"]) and not small, str(small))
        harness.check(f"{name}: the chart and its note end by y {TALL_LOWEST_PX}", found["lowest"] <= TALL_LOWEST_PX + 0.5, f"lowest {found['lowest']:.1f}")
        # Defect: at 34 px a legend key's name ("READING") touched its unit line ("TOKENS A SECOND") under it, and the first name
        # touched the top edge of the legend's band
        harness.check(f"{name}: a legend key's name ends at least 6 px above its unit line", all(gap <= -6 for gap in found["key_overlaps"]),
                      str(found["key_overlaps"]))
        harness.check(f"{name}: the legend starts at least 6 px inside its band", found["legend_room"] >= 6, str(found["legend_room"]))


TALL_MIN_LETTER_PX = 34                        # a tall frame: a capital letter of every word is at least this high, measured in the drawn glyph
TALL_LEFTMOST_PX = 40                          # a tall frame: every word stands between x 40 and x 900 (YouTube puts the like, comment and share buttons right of that)
TALL_RIGHTMOST_PX = 900
SHORT_NOTE = "One card, 48 GB of main memory, the same 1,061-token prompt"
TALL_WORDS_SCRIPT = """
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
  const wordBox = (element) => { const range = document.createRange(); range.selectNodeContents(element); const box = range.getBoundingClientRect();
                                 return {left: box.left, right: box.right}; };
  const words = [...document.querySelectorAll(".bp-label, .bp-value, .bp-key-title, .bp-key-unit, .bp-title, .bp-unit, .bp-note")];
  return {letters: words.map((word) => [word.className, word.textContent.trim(), letterHeight(word)]),
          places: words.map((word) => [word.className, word.textContent.trim(), wordBox(word).left, wordBox(word).right])};
"""


def test_bar_panels_in_a_tall_frame_have_34_px_letters_and_words_clear_of_the_right_buttons_defect():
    # Defect: in a 1080 x 1920 Short the arcade chart's legend unit line ("TOKENS A SECOND") had capitals about 30 px high (a 34 px font of
    # the arcade face draws 30 px letters, so the 34 px size check passed), and the note under the chart ("One card, 48 GB of main memory,
    # the same 1,061-token prompt") ran to x 1012, under the like, comment and share buttons at the right edge. Fix: in a tall frame a
    # word's font size is at least 40 px in the arcade face (48 px in the plain one), so its capitals are at least 34 px high, and every
    # word of the chart, the note included, stands between x 40 and x 900: a long note wraps onto more lines.
    cases = [("arcade, four cards", {**SPEEDS_BY_CARD, "note": SHORT_NOTE}, SPEEDS_BY_CARD_EVENTS),
             ("arcade, three memories", {**SPEEDS_BY_MEMORY, "note": SHORT_NOTE}, SPEEDS_BY_MEMORY_EVENTS),
             ("plain, four cards", {**SPEEDS_BY_CARD, "arcade": False, "note": SHORT_NOTE}, SPEEDS_BY_CARD_EVENTS),
             ("arcade, panel per measure", {**SPEEDS_BY_MEMORY, "grouped": False, "note": SHORT_NOTE}, SPEEDS_BY_MEMORY_EVENTS)]
    found_list = probe([make_case("bar_panels", data, events, TALL_WORDS_SCRIPT, resolution=TALL) for _, data, events in cases])
    if not all(found_list):
        return
    for (name, _, _), found in zip(cases, found_list):
        low = [(kind, text, round(height, 1)) for kind, text, height in found["letters"] if height < TALL_MIN_LETTER_PX - 0.01]
        harness.check(f"{name}: a capital of every word is at least {TALL_MIN_LETTER_PX} px high", bool(found["letters"]) and not low, str(low))
        outside = [(kind, text, round(left), round(right)) for kind, text, left, right in found["places"]
                   if left < TALL_LEFTMOST_PX - 0.5 or right > TALL_RIGHTMOST_PX + 0.5]
        harness.check(f"{name}: every word stands between x {TALL_LEFTMOST_PX} and x {TALL_RIGHTMOST_PX}", bool(found["places"]) and not outside, str(outside))


CROWDED_DATA = {"series": SINGLE_DATA["series"],
                "cases": [{"id": f"c{number}", "title": f"Model number {number}", "values": [100 + 70 * number, 137 + 70 * number]}
                          for number in range(1, 7)]}
CROWDED_EVENTS = [(1, {"action": "show", "targets": [case["id"] for case in CROWDED_DATA["cases"]]})]
CROWDED_SCRIPT = """
  const boxesOf = (selector) => [...document.querySelectorAll(selector)].map((element) => { const box = element.getBoundingClientRect();
    return {text: element.textContent.trim(), left: box.left, right: box.right, top: box.top, bottom: box.bottom}; });
  // two boxes lie on each other when they share more than 2 px both ways
  const isOn = (one, other) => Math.min(one.right, other.right) - Math.max(one.left, other.left) > 2
    && Math.min(one.bottom, other.bottom) - Math.max(one.top, other.top) > 2;
  const values = boxesOf(".bp-value");
  const others = [...boxesOf(".bp-bar"), ...boxesOf(".bp-label")];
  return {count: values.length,
          onEachOther: values.flatMap((value, place) => values.slice(place + 1).filter((other) => isOn(value, other)).map((other) => `${value.text} on ${other.text}`)),
          onOthers: values.filter((value) => others.some((other) => isOn(value, other))).map((value) => value.text)};
"""


def test_bar_panels_six_cases_in_a_tall_frame_keep_their_numbers_apart_defect():
    # Defect: with six cases of two measures in a tall frame the bars were thinner than the smallest number size, so a case's two
    # numbers lay on each other and on the bars. Fix: there the numbers stand side by side on the name's line, in their measures'
    # colours, and the bars take the whole width.
    found_list = probe([make_case("bar_panels", {**CROWDED_DATA, "note": SHORT_NOTE}, CROWDED_EVENTS, CROWDED_SCRIPT, resolution=TALL)])
    if not all(found_list):
        return
    found = found_list[0]
    harness.check("every case has its two numbers", found["count"] == 12, str(found["count"]))
    harness.check("no number lies on another", not found["onEachOther"], str(found["onEachOther"]))
    harness.check("no number lies on a bar or a name", not found["onOthers"], str(found["onOthers"]))


FULL_LEGEND_DATA = {"series": [{"id": "load", "title": "Loading it first", "unit": "seconds until the first word", "colour": "primary"},
                               {"id": "read", "title": "Reading a prompt", "unit": "tokens a second on one card", "colour": "success"},
                               {"id": "write", "title": "Writing answers", "unit": "tokens a second on one card", "colour": "warning"}],
                    "cases": [{"id": f"c{number}", "title": f"Model number {number}", "values": [number, 100 + 70 * number, 137 + 70 * number]}
                              for number in range(1, 7)]}
FULL_LEGEND_EVENTS = [(1, {"action": "show", "targets": [case["id"] for case in FULL_LEGEND_DATA["cases"]]})]
FULL_LEGEND_SCRIPT = """
  const head = document.querySelector(".bp-head").getBoundingClientRect();
  const words = [...document.querySelectorAll(".bp-key-title, .bp-key-unit, .bp-swatch")].map((word) => word.getBoundingClientRect());
  const labels = [...document.querySelectorAll(".bp-label")].map((label) => label.getBoundingClientRect());
  return {head: [head.top, head.bottom], words: [Math.min(...words.map((box) => box.top)), Math.max(...words.map((box) => box.bottom))],
          first_name_top: Math.min(...labels.map((box) => box.top)),
          thinnest_bar: Math.min(...[...document.querySelectorAll(".bp-bar")].map((bar) => parseFloat(bar.style.height)))};
"""


def test_bar_panels_a_legend_of_three_long_measures_stays_in_its_band_defect():
    # Defect: three measures with long names and units made a legend taller than its band was allowed to grow, so it ran out of
    # the band and over the first case's name. Fix: the band is as high as the legend needs.
    cases = [("tall", TALL, False), ("tall arcade", TALL, True), ("wide", WIDE, False)]
    found_list = probe([make_case("bar_panels", {**FULL_LEGEND_DATA, "arcade": is_arcade, "note": SHORT_NOTE}, FULL_LEGEND_EVENTS,
                                  FULL_LEGEND_SCRIPT, resolution=resolution) for _, resolution, is_arcade in cases])
    if not all(found_list):
        return
    for (name, _, _), found in zip(cases, found_list):
        harness.check(f"{name}: the legend stays inside its band",
                      found["words"][0] >= found["head"][0] - 1 and found["words"][1] <= found["head"][1] + 1, str(found))
        harness.check(f"{name}: the first case name stands under the legend", found["first_name_top"] >= found["words"][1], str(found))
        harness.check(f"{name}: every bar is thick enough to see", found["thinnest_bar"] >= 8, str(found))


HEAD_CONTRAST_SCRIPT = """
  const parse = (text) => text.match(/[0-9]*\\.?[0-9]+/g).map(Number).slice(0, 3);
  const light = (channels) => { const [r, g, b] = channels.map((value) => { const unit = value / 255; return unit <= 0.03928 ? unit / 12.92 : ((unit + 0.055) / 1.055) ** 2.4; });
                                return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (first, second) => { const [high, low] = [light(first), light(second)].sort((a, b) => b - a); return (high + 0.05) / (low + 0.05); };
  return {contrasts: [...document.querySelectorAll(".bp-head")].map((head) =>
    ratio(parse(getComputedStyle(head).color), parse(getComputedStyle(head).backgroundColor)))};
"""


def test_bar_panels_legend_words_stand_out_from_the_legends_colour_in_every_look_defect():
    # Defect: the legend's words were white whatever its colour, so on a bright yellow accent they could hardly be read.
    # Fix: they are dark on a light legend and white on a dark one, at least 4.5 to 1 in every look.
    names = ["dark", "blueprint", "whiteboard", "chalkboard", "neon"]
    found_list = probe([make_case("bar_panels", data, EVENTS, HEAD_CONTRAST_SCRIPT, style={**theme.STYLES[name], "NAME": name})
                        for name in names for data in (SINGLE_DATA, {**SINGLE_DATA, "grouped": False})])
    if not all(found_list):
        return
    for name, found in zip([f"{name}, {kind}" for name in names for kind in ("one diagram", "a panel per measure")], found_list):
        harness.check(f"{name}: the legend's words have a contrast of at least {MIN_CONTRAST} to 1",
                      bool(found["contrasts"]) and min(found["contrasts"]) >= MIN_CONTRAST, str(found["contrasts"]))


NUMBER_MARK_SCRIPT = """
  return {marks: [...document.querySelectorAll(".bp-value")].map((value) => [value.getAttribute("data-field"), value.getAttribute("data-field-text")])};
"""


def test_bar_panels_a_number_is_marked_with_its_case_and_its_place_so_it_can_be_typed_on_the_picture_defect():
    # Defect: a bar's number carried no mark, so on a phone a tap on it opened the form instead of a box under the picture.
    # Fix: it is marked as its case, its words being that measure's number; a smallest and biggest value is typed in the form.
    found_list = probe([make_case("bar_panels", data, EVENTS, NUMBER_MARK_SCRIPT)
                        for data in (RANGE_DATA, {**RANGE_DATA, "grouped": False})])
    if not all(found_list):
        return
    wanted = {"one diagram": [["cases.0", "cases.0.values.0"], ["cases.0", None], ["cases.1", None], ["cases.1", "cases.1.values.1"]],
              "a panel per measure": [["cases.0", "cases.0.values.0"], ["cases.1", None], ["cases.0", None], ["cases.1", "cases.1.values.1"]]}
    for (name, marks), found in zip(wanted.items(), found_list):
        harness.check(f"{name}: each number is marked with its case, and a single number with its place", found["marks"] == marks,
                      str(found["marks"]))


SCORE_DATA = {"players": [{"id": "start", "name": "Where I started"}, {"id": "best", "name": "Best setup"}],
              "rows": [{"id": "write", "label": "Writing",
                        "values": [{"range": [24.8, 32.8], "fill": 0.4, "fill_from": 0.3}, {"text": "72.6", "fill": 0.8, "best": True}]},
                       {"id": "read", "label": "Reading",
                        "values": [{"range": [202, 230.5], "text": "t/s", "fill": 0.2}, {"text": "682.1", "fill": 0.9}]}]}
SCORE_EVENTS = [(1, {"action": "show", "targets": ["start", "best", "write", "read"], "step": 0.1, "seconds": 0.5})]
SCORE_SCRIPT = """
  const hatched = [...document.querySelectorAll(".ss-seg")].filter((segment) => getComputedStyle(segment).backgroundImage.includes("gradient"));
  return {values: [...document.querySelectorAll(".ss-value")].map((value) => value.textContent.trim()), hatched: hatched.length};
"""


def test_score_screen_draws_a_value_measured_more_than_once_as_a_range_defect():
    # Defect: a score cell could only show one text, so a value measured more than once was shown as one of its measures. Fix: a cell may
    # give `range: [min, max]`, shown "24.8–32.8" (its `text` after it as a unit), and `fill_from` hatches the bar from there to `fill`.
    found = probe([make_case("score_screen", SCORE_DATA, SCORE_EVENTS, SCORE_SCRIPT)])[0]
    if not found:
        return
    harness.check("a range cell reads min, a dash, max; a text cell reads as before; a range with a text carries it as a unit",
                  found["values"] == ["24.8–32.8", "72.6", "202.0–230.5 t/s", "682.1"], str(found["values"]))
    harness.check("the bar's part from fill_from to fill is hatched, one segment in the first row", found["hatched"] == 1, str(found["hatched"]))


TABLE_DATA = {"arcade": True, "columns": ["What changed", "Reading", "Writing"],
              "rows": [{"id": "a", "cells": ["First build", "202.2", "24.8"]}, {"id": "b", "cells": ["More memory", "387.1", "51.6"]},
                       {"id": "c", "cells": ["Second card", "574", "30.5"]}],
              "note": "Tokens a second, the same prompt for every row"}
TABLE_EVENTS = [(1, {"action": "show"})]
TABLE_SCRIPT = """
  const parse = (text) => {
    const numbers = text.match(/[-+]?[0-9]*\\.?[0-9]+(?:e[-+]?[0-9]+)?/g).map(Number);
    return text.startsWith("color(srgb") ? numbers.slice(0, 3).map((value) => value * 255) : numbers.slice(0, 3);
  };
  const light = (channels) => { const [r, g, b] = channels.map((value) => { const unit = value / 255; return unit <= 0.03928 ? unit / 12.92 : ((unit + 0.055) / 1.055) ** 2.4; });
                                return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (first, second) => { const [high, low] = [light(first), light(second)].sort((a, b) => b - a); return (high + 0.05) / (low + 0.05); };
  const table = document.querySelector(".results");
  const head = document.querySelector(".results-head .results-cell");
  const size = (element) => parseFloat(getComputedStyle(element).fontSize);
  const box = table.getBoundingClientRect();
  const parts = [...table.querySelectorAll(".results-row, .results-note, .results-cell")].map((part) => part.getBoundingClientRect());
  const nameBoxes = [...document.querySelectorAll(".is-body .is-name")];
  return {contrast: ratio(parse(getComputedStyle(head).color), parse(getComputedStyle(table).backgroundColor)),
          names: [...document.querySelectorAll(".is-body .is-name")].map(size), notes: [...document.querySelectorAll(".results-note")].map(size),
          inBox: parts.every((part) => part.top >= box.top - 1 && part.bottom <= box.bottom + 1 && part.left >= box.left - 1 && part.right <= box.right + 1),
          oneLineNames: nameBoxes.every((name) => name.getBoundingClientRect().height <= size(name) * 1.8), frameHeight: innerHeight};
"""


def test_results_tables_arcade_header_has_a_readable_contrast_defect():
    # Defect: in the arcade look the header row (the column titles) was in the accent colour on the near-black frame, dark green and
    # nearly invisible. Fix: the header words have a contrast of at least 4.5 to 1 against the frame, in every look.
    names = ["dark", "blueprint", "whiteboard", "chalkboard", "neon"]
    found_list = probe([make_case("results_table", TABLE_DATA, TABLE_EVENTS, TABLE_SCRIPT, style={**theme.STYLES[name], "NAME": name}) for name in names])
    if not all(found_list):
        return
    for name, found in zip(names, found_list):
        harness.check(f"{name}: the arcade header's contrast is at least {MIN_CONTRAST} to 1", found["contrast"] >= MIN_CONTRAST, f"{found['contrast']:.2f}")


def test_results_tables_row_names_and_note_are_at_least_3_percent_of_a_wide_frame_defect():
    # Defect: a row's name and the note under the table were 26 to 34 px in a 1080-high frame. Fix: in a wide frame both are at least 3%
    # of the frame's height (32.4 px), in the arcade look and the plain one, and the rows and the note stay inside the table's box.
    long_table = {**TABLE_DATA, "rows": [{"id": f"r{number}", "cells": [f"Row number {number}", "202.2", "24.8"]} for number in range(8)],
                  "note": "Tokens a second, the same prompt for every row of this long table of eight rows"}
    cases = [("arcade", TABLE_DATA), ("plain", {**TABLE_DATA, "arcade": False}), ("arcade, eight rows", long_table),
             ("plain, eight rows", {**long_table, "arcade": False})]
    found_list = probe([make_case("results_table", data, TABLE_EVENTS, TABLE_SCRIPT, resolution=WIDE) for _, data in cases])
    if not all(found_list):
        return
    for (name, _), found in zip(cases, found_list):
        harness.check(f"{name}: every row name is at least {MIN_TEXT_PX:.1f} px", min(found["names"]) >= MIN_TEXT_PX - 0.01, str(found["names"]))
        harness.check(f"{name}: the note is at least {MIN_TEXT_PX:.1f} px", min(found["notes"]) >= MIN_TEXT_PX - 0.01, str(found["notes"]))
        harness.check(f"{name}: the rows, the cells and the note stay inside the table", found["inBox"], str(found))
        harness.check(f"{name}: every row name stands on one line", found["oneLineNames"], str(found))
