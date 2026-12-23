"""What a teacher can set on the data structure: each setting is read from the page's own picture, so a setting the page
ignores fails here. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, STROKES, make_case, probe, rgb

CELL_SCRIPT = """
  const px = (value) => parseFloat(value);
  const rectOf = (element) => { const rect = element.getBoundingClientRect(); return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom, width: rect.width}; };
  const cells = [...document.querySelectorAll(".cell")].map((element) => {
    const style = getComputedStyle(element);
    return {text: element.textContent, ...rectOf(element), fontSize: px(style.fontSize), radius: px(style.borderTopLeftRadius),
            border: style.borderTopColor, colour: style.color, fill: style.backgroundColor, strike: style.backgroundImage};
  });
  const texts = (selector) => [...document.querySelectorAll(selector)].map((element) => element.textContent);
  const counters = [...document.querySelectorAll(".counter")].map((element) => ({text: element.textContent, ...rectOf(element), fontSize: px(getComputedStyle(element).fontSize)}));
  const pointers = [...document.querySelectorAll(".pointer")].map((element) => ({colour: getComputedStyle(element).color, fontSize: px(getComputedStyle(element.firstChild).fontSize)}));
  const index = document.querySelector(".index");
  return {cells, indexes: texts(".index"), indexSize: index ? px(getComputedStyle(index).fontSize) : null, endWords: texts(".end-label"),
          counters, pointers};
"""

ARRAY = {"kind": "array", "values": [4, 8, 15, 16], "show_indexes": True, "counters": [{"id": "looks", "label": "Looks", "value": 0}]}
QUEUE = {"kind": "queue", "values": [4, 8, 15]}
EVENTS = [(1, {"action": "show"}), (2, {"action": "highlight", "targets": [1]}), (2, {"action": "done", "targets": [2]}),
          (3, {"action": "cross_out", "targets": [3]}), (3, {"action": "point", "targets": ["low", 0]})]


def read(data, events=EVENTS):
    return make_case("data_structure", data, events, CELL_SCRIPT)


def test_a_data_structure_with_no_setting_is_drawn_as_it_always_was_defect():
    # Defect guard: the new settings must not change a structure that names none of them.
    array, queue = probe([read(ARRAY), read(QUEUE, [(1, {"action": "show"})])])
    if not (array and queue):
        return
    first = array["cells"][0]
    # (the kit enlarges a short row to fill a wide frame, so the drawn width is 180 px or more; the number and the corners are the page's own)
    harness.check("a cell is at least 180 px with a 64 px number and 18 px corners", first["width"] >= 180 and [first["fontSize"], first["radius"]] == [64, 18],
                  str(first))
    harness.check("the cells are numbered from 0", array["indexes"] == ["0", "1", "2", "3"], str(array["indexes"]))
    harness.check("a queue says front and back", queue["endWords"] == ["front", "back"], str(queue["endWords"]))
    counter = array["counters"][0]
    harness.check("the counter stands above the right end of the row", abs(counter["right"] - array["cells"][-1]["right"]) <= 3 and counter["text"] == "Looks: 0", str(array["counters"]))
    harness.check("a lit cell is the highlight colour", array["cells"][1]["border"] == rgb(ACCENT), str(array["cells"][1]))
    harness.check("a done cell is green", array["cells"][2]["fill"] == rgb(STROKES["success"]), str(array["cells"][2]))
    harness.check("a crossed-out cell has a red line 6 px thick", rgb(CROSS) in array["cells"][3]["strike"] and "calc(50% - 3px)" in array["cells"][3]["strike"],
                  str(array["cells"][3]["strike"]))


def test_the_data_structure_words_can_be_changed_and_the_numbers_start_at_one_defect():
    # Defect: the words "front" and "back" were fixed and the cells always counted from 0. Fix: `front_word`, `back_word`,
    # `show_end_words` and `index_from`.
    shown_from_one, worded, hidden, empty = probe([read({**ARRAY, "index_from": 1}), read({**QUEUE, "front_word": "Anfang", "back_word": "Ende"}, [(1, {"action": "show"})]),
                                                   read({**QUEUE, "show_end_words": False}, [(1, {"action": "show"})]),
                                                   read({**QUEUE, "front_word": ""}, [(1, {"action": "show"})])])
    if not all((shown_from_one, worded, hidden, empty)):
        return
    harness.check("the cells are numbered from 1 when asked", shown_from_one["indexes"] == ["1", "2", "3", "4"], str(shown_from_one["indexes"]))
    harness.check("the words under the ends are the teacher's own", worded["endWords"] == ["Anfang", "Ende"], str(worded["endWords"]))
    harness.check("the end words can be left out", hidden["endWords"] == [], str(hidden["endWords"]))
    harness.check("one end word can be empty", empty["endWords"] == ["", "back"], str(empty["endWords"]))


def test_the_data_structure_counters_stand_where_the_teacher_puts_them_defect():
    # Defect: the counters were always at the top right. Fix: `counter_place` top_left or under the cells.
    right, left, under = probe([read({**ARRAY, "counter_place": place}) for place in ("top_right", "top_left", "under")])
    if not (right and left and under):
        return
    harness.check("the counter stands above the left end of the row when top left",
                  abs(left["counters"][0]["left"] - left["cells"][0]["left"]) <= 3 and right["counters"][0]["left"] > 1000, str([left["counters"], right["counters"]]))
    cells_bottom = max(cell["bottom"] for cell in under["cells"])
    harness.check("the counter stands in the middle under the cells", under["counters"][0]["top"] > cells_bottom
                  and abs((under["counters"][0]["left"] + under["counters"][0]["right"]) / 2 - 960) < 5, str([under["counters"], cells_bottom]))


def test_a_cell_can_be_coloured_from_the_start_defect():
    # Defect: every cell began with the plain look. Fix: `cell_colours`, one colour per cell in the order of the values.
    shown = [(1, {"action": "show"})]
    plain, coloured = probe([read(ARRAY, shown), read({**ARRAY, "cell_colours": ["danger", "", "#112233"]}, shown)])
    if not (plain and coloured):
        return
    harness.check("a cell takes a name of the look, its number too", coloured["cells"][0]["border"] == rgb(CROSS) and coloured["cells"][0]["colour"] == rgb(CROSS),
                  str(coloured["cells"][0]))
    harness.check("a cell takes a colour of the teacher's own", coloured["cells"][2]["border"] == "rgb(17, 34, 51)", str(coloured["cells"][2]))
    harness.check("an empty colour or a cell left out keeps the plain look", coloured["cells"][3]["border"] == plain["cells"][3]["border"], str([coloured["cells"][3], plain["cells"][3]]))


def test_the_data_structure_look_changes_the_cells_defect():
    # Defect: the cells were one size, one gap, one corner and the lit, done and crossed-out colours fixed. Fix: `look`.
    normal, tight, roomy, small, large, square, styled, thick = probe([read({**ARRAY, "look": look}) for look in
        ({}, {"cell_gap": "tight"}, {"cell_gap": "roomy"}, {"cell_size": "small"}, {"cell_size": "large"}, {"corners": "square"},
         {"lit_colour": "danger", "done_colour": "#112233", "cross_colour": "warning"}, {"cross_width": "thick"})])
    if not all((normal, tight, roomy, small, large, square, styled, thick)):
        return
    gap_of = lambda found: found["cells"][1]["left"] - found["cells"][0]["right"]
    harness.check("the cells stand closer when tight and further when roomy", gap_of(tight) < gap_of(roomy), str([gap_of(tight), gap_of(roomy)]))
    harness.check("small cells are smaller than the normal ones and large ones larger",
                  small["cells"][0]["width"] < normal["cells"][0]["width"] < large["cells"][0]["width"],
                  str([small["cells"][0]["width"], large["cells"][0]["width"]]))
    harness.check("square cells have square corners", square["cells"][0]["radius"] == 0, str(square["cells"][0]))
    harness.check("the lit cell takes the colour named", styled["cells"][1]["border"] == rgb(CROSS), str(styled["cells"][1]))
    harness.check("the pointer arrows take it too", styled["pointers"][0]["colour"] == rgb(CROSS), str(styled["pointers"]))
    harness.check("a done cell is filled with the colour named", styled["cells"][2]["fill"] == "rgb(17, 34, 51)", str(styled["cells"][2]))
    harness.check("a crossed-out cell's line takes the colour named", rgb(STROKES["warning"]) in styled["cells"][3]["strike"], str(styled["cells"][3]["strike"]))
    harness.check("a thick cross-out is 10 px", "calc(50% - 5px)" in thick["cells"][3]["strike"], str(thick["cells"][3]["strike"]))


def test_the_data_structure_text_size_changes_its_words_defect():
    # Defect: the structure had no size of the words. Fix: `text_size` small, normal or large.
    small, normal, large = probe([read({**ARRAY, "text_size": size}) for size in ("small", "normal", "large")])
    if not (small and normal and large):
        return
    for name, getter in (("numbers in the cells", lambda found: found["cells"][0]["fontSize"]), ("cell numbers", lambda found: found["indexSize"]),
                         ("counter", lambda found: found["counters"][0]["fontSize"]), ("pointer names", lambda found: found["pointers"][0]["fontSize"])):
        sizes = [getter(found) for found in (small, normal, large)]
        harness.check(f"the {name} are smaller when small and larger when large", sizes[0] < sizes[1] < sizes[2], str(sizes))
