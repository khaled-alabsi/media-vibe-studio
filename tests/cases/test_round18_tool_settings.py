"""Round 18: what a teacher can set on seven web tools (heat map, pie, racing bars, gauge, funnel, sankey, bits), checked on
the drawn page. Each case builds the scene a teacher's form would save, opens the tool's page in a browser, seeks to a second
of the scene and reads what the page drew. Every case also reads the same scene with the setting left out, so a setting is
shown to change the picture and the picture without it is shown to be what the page drew before the round.

Each case is named for the finding it covers (C1 to C14 of one round of the studio web page review).
Set `D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against the pages as they
were before the round, to see each case fail first."""

import copy
import json

from support import harness
from support import page_probe

MAGENTA = "#ff00ff"
GREEN = "#00ff00"
RED = "#ff0000"
MAGENTA_RGB = page_probe.rgb(MAGENTA)
GREEN_RGB = page_probe.rgb(GREEN)
SUCCESS_RGB = page_probe.rgb(page_probe.STROKES["success"])
WARNING_RGB = page_probe.rgb(page_probe.STROKES["warning"])


def _near(value: object, expected: float, tolerance: float = 1.0) -> bool:
    """Is this number within `tolerance` of the one expected?"""

    return isinstance(value, (int, float)) and abs(value - expected) <= tolerance


def _show_and(*event_list: tuple[int, dict]) -> list[tuple[int, dict]]:
    return [(1, {"action": "show"}), *event_list]


def _look(**setting_dict) -> dict:
    return {"look": setting_dict}


# ---- C1 and C9: the gauge ----

GAUGE_DIAL = {"kind": "dial", "min": 0, "max": 10, "caption": "Rating",
              "zones": [{"to": 6, "style": "success"}, {"to": 10, "style": "danger"}]}
GAUGE_DIAL_EVENTS = _show_and((1, {"action": "set", "targets": [4.7]}))
GAUGE_DIAL_FACTS = """
  const svg = document.querySelector('#stage svg');
  const paths = [...svg.querySelectorAll('path')];
  return {reading: document.querySelector('.gauge-value')?.textContent ?? null,
          scale: [...document.querySelectorAll('.gauge-end')].map((element) => element.textContent),
          ticks: svg.querySelectorAll('line').length,
          widths: paths.map((path) => path.getAttribute('stroke-width')),
          fills: paths.map((path) => getComputedStyle(path).fill),
          trackHeight: paths[0].getBBox().height,
          captions: document.querySelectorAll('.gauge-caption').length,
          values: document.querySelectorAll('.gauge-value').length};"""


def test_a_gauge_dial_shows_a_decimal_its_scale_ticks_sweep_arc_and_needle_when_asked_c1():
    # Defect: a dial that read 4.7 wrote "5" and gave no way to write the scale, the marks, the sweep, the arc's width or the
    # needle's colour, or to leave out the number and the caption. Fix: `decimals`, and a `look` of `show_scale`, `show_ticks`,
    # `sweep`, `arc_width`, `needle_style`, `show_value` and `show_caption`; with none of them the dial is drawn as before.
    look = {"show_scale": True, "show_ticks": "few", "sweep": "half", "arc_width": 30, "needle_style": GREEN, "show_caption": False}
    case_list = [page_probe.make_case("gauge", GAUGE_DIAL, GAUGE_DIAL_EVENTS, GAUGE_DIAL_FACTS),
                 page_probe.make_case("gauge", {**GAUGE_DIAL, "decimals": 1, "look": look}, GAUGE_DIAL_EVENTS, GAUGE_DIAL_FACTS)]
    plain, set_up = page_probe.probe(case_list)
    harness.check("a dial with no new key writes 4.7 as 5, as before, with no scale, no marks, the 56 px arc and its caption",
                  plain["reading"] == "5" and plain["scale"] == [] and plain["ticks"] == 0 and "56" in plain["widths"]
                  and plain["captions"] == 1, str(plain))
    harness.check("a dial with decimals 1 writes 4.7", set_up["reading"] == "4.7", str(set_up))
    harness.check("the scale writes the lowest and highest value and the marks' numbers between",
                  set_up["scale"] == ["0.0", "2.5", "5.0", "7.5", "10.0"], str(set_up["scale"]))
    harness.check("few marks are 5 lines across the arc", set_up["ticks"] == 5, str(set_up["ticks"]))
    harness.check("the arc is 30 px wide", "30" in set_up["widths"] and "56" not in set_up["widths"], str(set_up["widths"]))
    harness.check("the needle takes the colour chosen", GREEN_RGB in set_up["fills"], str(set_up["fills"]))
    harness.check("a half circle is lower than the three quarters of a circle", set_up["trackHeight"] < plain["trackHeight"] * 0.8,
                  f"{set_up['trackHeight']} against {plain['trackHeight']}")
    harness.check("the caption is left out when it is turned off", set_up["captions"] == 0, str(set_up["captions"]))
    value_off = page_probe.probe([page_probe.make_case("gauge", {**GAUGE_DIAL, "look": {"show_value": False}}, GAUGE_DIAL_EVENTS,
                                                       GAUGE_DIAL_FACTS)])[0]
    harness.check("the number under the dial is left out when it is turned off", value_off["values"] == 0, str(value_off))


GAUGE_BARS = {"kind": "bars", "min": 0, "max": 100,
              "bars": [{"id": "cpu", "label": "CPU"}, {"id": "disk", "label": "Disk"}]}
GAUGE_BARS_EVENTS = [(1, {"action": "show"}), (1, {"action": "set", "targets": ["cpu", 50]}),
                     (1, {"action": "set", "targets": ["disk", 50]}), (2, {"action": "highlight", "targets": ["disk"]})]
GAUGE_BARS_FACTS = """
  const bars = [...document.querySelectorAll('.bar-value')].map((valueText) => {
    const track = valueText.nextElementSibling;
    const fill = track.firstElementChild;
    return {text: valueText.textContent, width: fill.style.width, colour: getComputedStyle(fill).backgroundColor,
            height: track.style.height, radius: track.style.borderRadius};
  });
  return bars;"""


def test_gauge_bars_take_a_colour_and_a_scale_each_a_thickness_ends_a_highlight_and_a_percent_when_asked_c9():
    # Defect: every bar was blue, filled against one maximum, 40 px high with round ends, lit in the one highlight colour and
    # wrote only its value. Fix: a bar's `style` and `max`, and a `bar_look` of `bar_thickness`, `bar_ends`, `highlight_colour`
    # and `show_as`; with none of them the bars are drawn as before.
    bar_list = [{"id": "cpu", "label": "CPU", "style": "warning", "max": 200}, {"id": "disk", "label": "Disk"}]
    bar_look = {"bar_thickness": "thick", "bar_ends": "square", "highlight_colour": GREEN, "show_as": "both"}
    case_list = [page_probe.make_case("gauge", GAUGE_BARS, GAUGE_BARS_EVENTS, GAUGE_BARS_FACTS),
                 page_probe.make_case("gauge", {**GAUGE_BARS, "bars": bar_list, "bar_look": bar_look}, GAUGE_BARS_EVENTS,
                                      GAUGE_BARS_FACTS)]
    plain, set_up = page_probe.probe(case_list)
    harness.check("bars with no new key are 40 px high with 20 px ends, write only the value and fill to half",
                  [bar["height"] for bar in plain] == ["40px", "40px"] and plain[0]["radius"] == "20px"
                  and plain[0]["text"] == "50" and plain[0]["width"] == "50%", str(plain))
    harness.check("a bar with its own highest value of 200 fills a quarter and takes its own colour",
                  set_up[0]["width"] == "25%" and set_up[0]["colour"] == WARNING_RGB, str(set_up[0]))
    harness.check("thick bars are 64 px high with square ends", [bar["height"] for bar in set_up] == ["64px", "64px"]
                  and set_up[0]["radius"] == "0px", str(set_up))
    harness.check("the number is written with its percent, against the bar's own highest value",
                  [bar["text"] for bar in set_up] == ["50 (25%)", "50 (50%)"], str([bar["text"] for bar in set_up]))
    harness.check("the highlighted bar takes the colour chosen", set_up[1]["colour"] == GREEN_RGB, str(set_up[1]))


# ---- C2 and C12: the funnel ----

FUNNEL = {"shape": "funnel", "levels": [{"id": "visit", "name": "Visited", "value": 1000},
                                        {"id": "cart", "name": "Added to cart", "value": 300},
                                        {"id": "paid", "name": "Paid", "value": 90}]}
FUNNEL_EVENTS = _show_and((2, {"action": "pour"}), (3, {"action": "highlight", "targets": ["cart"]}))
FUNNEL_FACTS = """
  const bands = [...document.querySelectorAll('#stage svg polygon')].map((polygon) => {
    const points = polygon.getAttribute('points').split(' ').map((pair) => pair.split(',').map(Number));
    return {fill: getComputedStyle(polygon).fill, width: polygon.getAttribute('stroke-width'),
            opacity: getComputedStyle(polygon).opacity, top: points[0][1], bottom: points[2][1],
            left: points[0][0], right: points[1][0]};
  });
  const circles = [...document.querySelectorAll('#stage svg circle')];
  return {bands, rates: [...document.querySelectorAll('.level-rate')].map((element) => element.textContent),
          values: document.querySelectorAll('.level-value').length,
          dots: circles.length, dotRadius: circles.length > 0 ? circles[0].getAttribute('r') : null,
          dotFills: [...new Set(circles.map((circle) => circle.getAttribute('fill')))].length,
          names: [...document.querySelectorAll('.level-text')].map((element) => element.className)};"""


def test_a_funnel_takes_a_colour_per_level_the_share_between_levels_dots_dimming_and_gaps_when_asked_c2():
    # Defect: every level took its colour from its place, no number said how many of the level before were left, and the gap
    # between the bands, their outline, the dimming of the others and the dots of a pour could not be set. Fix: a level's
    # `style`, `show_rates`, `show_values`, `rate_decimals` and a `look` of `band_gap`, `outline_width`, `dim_strength`,
    # `dot_count` and `dot_size`; with none of them the funnel is drawn as before.
    level_list = copy.deepcopy(FUNNEL["levels"])
    level_list[1]["style"] = "success"
    level_list[2]["style"] = MAGENTA
    data = {**FUNNEL, "levels": level_list, "show_rates": "previous", "show_values": False,
            "look": {"band_gap": 30, "outline_width": 8, "dim_strength": 0.2, "dot_count": 20, "dot_size": 7}}
    plain, set_up = page_probe.probe([page_probe.make_case("funnel", FUNNEL, FUNNEL_EVENTS, FUNNEL_FACTS),
                                      page_probe.make_case("funnel", data, FUNNEL_EVENTS, FUNNEL_FACTS)])
    plain_gap = plain["bands"][1]["top"] - plain["bands"][0]["bottom"]
    set_gap = set_up["bands"][1]["top"] - set_up["bands"][0]["bottom"]
    harness.check("a funnel with no new key has a 10 px gap, a 4 px outline, 48 dots of 11 px, a number for each level and no share",
                  _near(plain_gap, 10, 0.5) and plain["bands"][0]["width"] == "4" and plain["dots"] == 48
                  and plain["dotRadius"] == "11" and plain["values"] == 3 and plain["rates"] == [], str(plain))
    harness.check("the levels take the colours chosen", set_up["bands"][1]["fill"] == SUCCESS_RGB and set_up["bands"][2]["fill"] == MAGENTA_RGB,
                  str([band["fill"] for band in set_up["bands"]]))
    harness.check("each level after the first writes its share of the level before",
                  set_up["rates"] == ["30% of the level before", "30% of the level before"], str(set_up["rates"]))
    harness.check("the numbers are left out when they are turned off", set_up["values"] == 0, str(set_up["values"]))
    harness.check("the gap between bands is 30 px and the outline 8 px", _near(set_gap, 30, 0.5) and set_up["bands"][0]["width"] == "8",
                  f"gap {set_gap}, outline {set_up['bands'][0]['width']}")
    harness.check("the bands that are not highlighted fade to the strength chosen",
                  _near(float(set_up["bands"][0]["opacity"]), 0.2, 0.01) and _near(float(plain["bands"][0]["opacity"]), 0.35, 0.01),
                  f"{set_up['bands'][0]['opacity']} against {plain['bands'][0]['opacity']}")
    harness.check("a pour is 20 dots of 7 px", set_up["dots"] == 20 and set_up["dotRadius"] == "7", f"{set_up['dots']} dots of {set_up['dotRadius']}")


def test_a_funnel_shape_takes_a_width_a_place_a_place_for_its_names_and_no_leaving_dots_when_asked_c12():
    # Defect: the shape was always 1100 px wide and a little left of the middle, a level's name stood inside its band only
    # when it fitted, and the dots that leave always turned red. Fix: a `look` of `shape_width`, `shape_place`, `names_place`
    # and `show_leaving`; with none of them the funnel is drawn as before.
    look = {"shape_width": "narrow", "shape_place": "centre", "names_place": "beside", "show_leaving": False}
    mid_pour = 5.5
    case_list = [page_probe.make_case("funnel", FUNNEL, FUNNEL_EVENTS, FUNNEL_FACTS, time=mid_pour),
                 page_probe.make_case("funnel", {**FUNNEL, "look": look}, FUNNEL_EVENTS, FUNNEL_FACTS, time=mid_pour)]
    plain, set_up = page_probe.probe(case_list)
    plain_top, set_top = plain["bands"][0], set_up["bands"][0]
    harness.check("a funnel with no new key is 1100 px wide, 60 px left of the middle, with its first name inside and some dots leaving",
                  _near(plain_top["right"] - plain_top["left"], 1100, 2) and _near((plain_top["left"] + plain_top["right"]) / 2, 900, 2)
                  and any("inside" in name for name in plain["names"]) and plain["dotFills"] == 2, str(plain))
    harness.check("a narrow shape is 864 px wide", _near(set_top["right"] - set_top["left"], 864, 2), str(set_top))
    harness.check("a centred shape stands in the middle of the frame", _near((set_top["left"] + set_top["right"]) / 2, 960, 2), str(set_top))
    harness.check("every name stands beside its band", all("outside" in name for name in set_up["names"]), str(set_up["names"]))
    harness.check("the dots that leave stay one colour", set_up["dotFills"] == 1, str(set_up["dotFills"]))


# ---- C3 and C10: the heat map ----

HEAT_MAP = {"rows": ["North", "South"], "columns": ["Jan", "Jul"], "values": [[2, 18], [9, 27]], "unit": "°"}
HEAT_MAP_EVENTS = _show_and((2, {"action": "highlight", "targets": ["South|Jul"]}))
HEAT_MAP_FACTS = """
  const cells = [...document.querySelectorAll('.cell')];
  const boxes = cells.map((cell) => cell.getBoundingClientRect());
  const frame = document.querySelector('.frame');
  return {colours: cells.map((cell) => getComputedStyle(cell).backgroundColor), texts: cells.map((cell) => cell.textContent),
          gap: boxes[1].left - boxes[0].right, radius: getComputedStyle(cells[0]).borderRadius,
          border: getComputedStyle(cells[0]).borderTopWidth, legend: document.querySelectorAll('.legend-end, .legend-bar').length,
          rowNames: document.querySelectorAll('.row-label').length, columnNames: document.querySelectorAll('.column-label').length,
          frameWidth: frame ? getComputedStyle(frame).borderTopWidth : null,
          frameColour: frame ? getComputedStyle(frame).borderTopColor : null};"""


def test_a_heat_map_takes_a_low_middle_and_high_colour_a_fixed_range_and_no_legend_when_asked_c3():
    # Defect: the colours always ran from the panel colour to orange over the grid's own smallest and largest number, with no
    # middle colour, no fixed range and a legend that could not be left out. Fix: a `look` of `low_colour`, `middle_colour`,
    # `high_colour`, `middle_value`, `scale_from`, `scale_to` and `show_legend`; with none of them the grid is drawn as before.
    look = {"low_colour": "#0000ff", "middle_colour": "#ffffff", "high_colour": RED, "middle_value": 10, "scale_from": 0,
            "scale_to": 30, "show_legend": False}
    plain, set_up = page_probe.probe([page_probe.make_case("heat_map", HEAT_MAP, HEAT_MAP_EVENTS, HEAT_MAP_FACTS),
                                      page_probe.make_case("heat_map", {**HEAT_MAP, "look": look}, HEAT_MAP_EVENTS, HEAT_MAP_FACTS)])
    harness.check("a grid with no new key keeps its legend (a bar and two ends) and its panel-to-orange colours",
                  plain["legend"] == 3 and plain["colours"][0] != "rgb(51, 51, 255)", str(plain["colours"]))
    harness.check("the cell of 2 is a fifth of the way from blue to white, the cell of 18 is 40 percent from white to red",
                  set_up["colours"][0] == "rgb(51, 51, 255)" and set_up["colours"][1] == "rgb(255, 153, 153)", str(set_up["colours"]))
    harness.check("the legend is left out when it is turned off", set_up["legend"] == 0, str(set_up["legend"]))


def test_heat_map_cells_take_a_gap_corners_a_border_decimals_a_frame_and_no_names_when_asked_c10():
    # Defect: the cells were 6 px apart with round corners and a border, wrote each number with its own decimals, were framed
    # in the text colour 5 px wide when highlighted, and the row and column names could not be left out. Fix: a `look` of
    # `cell_gap`, `cell_corners`, `cell_border`, `decimals`, `frame_colour`, `frame_width`, `show_row_names` and
    # `show_column_names`; with none of them the grid is drawn as before, its frame 9 px wide so it shows on a phone.
    look = {"cell_gap": 20, "cell_corners": "square", "cell_border": False, "decimals": 1, "frame_colour": GREEN, "frame_width": 12,
            "show_row_names": False, "show_column_names": False}
    plain, set_up = page_probe.probe([page_probe.make_case("heat_map", HEAT_MAP, HEAT_MAP_EVENTS, HEAT_MAP_FACTS),
                                      page_probe.make_case("heat_map", {**HEAT_MAP, "look": look}, HEAT_MAP_EVENTS, HEAT_MAP_FACTS)])
    harness.check("a grid with no new key has 6 px gaps, a 9 px frame, its numbers as given and both kinds of names",
                  _near(plain["gap"], 6, 0.5) and plain["frameWidth"] == "9px" and plain["texts"][0] == "2°"
                  and plain["rowNames"] == 2 and plain["columnNames"] == 2, str(plain))
    harness.check("the cells are 20 px apart", _near(set_up["gap"], 20, 0.5), str(set_up["gap"]))
    harness.check("the corners are square and the border is gone", set_up["radius"] == "0px" and set_up["border"] == "0px"
                  and plain["radius"] != "0px" and plain["border"] != "0px", f"{set_up['radius']} {set_up['border']} against {plain['radius']} {plain['border']}")
    harness.check("every number is written with one decimal", set_up["texts"] == ["2.0°", "18.0°", "9.0°", "27.0°"],
                  str(set_up["texts"]))
    harness.check("the frame is 12 px wide and in the colour chosen", set_up["frameWidth"] == "12px" and set_up["frameColour"] == GREEN_RGB,
                  f"{set_up['frameWidth']} {set_up['frameColour']}")
    harness.check("the row and column names are left out when they are turned off", set_up["rowNames"] == 0 and set_up["columnNames"] == 0,
                  f"{set_up['rowNames']} rows, {set_up['columnNames']} columns")


# ---- C4 and C13: the sankey ----

SANKEY = {"nodes": [{"id": "pay", "name": "Salary"}, {"id": "save", "name": "Savings"}, {"id": "food", "name": "Food"},
                    {"id": "rent", "name": "Rent"}, {"id": "invest", "name": "Fund"}],
          "links": [{"from": "pay", "to": "save", "value": 300}, {"from": "pay", "to": "food", "value": 500},
                    {"from": "pay", "to": "rent", "value": 1200}, {"from": "save", "to": "invest", "value": 200}],
          "unit": "EUR"}
SANKEY_EVENTS = _show_and((2, {"action": "flow"}))
SANKEY_FACTS = """
  const svg = document.querySelector('#stage svg');
  const rects = [...svg.querySelectorAll('rect')].map((rect) => ({x: Number(rect.getAttribute('x')), y: Number(rect.getAttribute('y')),
    width: Number(rect.getAttribute('width')), height: Number(rect.getAttribute('height')), fill: getComputedStyle(rect).fill}));
  const flows = [...svg.querySelectorAll('path')].map((path) => ({stroke: getComputedStyle(path).stroke,
                                                                  opacity: path.getAttribute('stroke-opacity')}));
  return {rects, flows, amounts: [...document.querySelectorAll('.link-value')].map((element) => element.textContent),
          totals: document.querySelectorAll('.node-value').length, plain: document.querySelectorAll('.node-label.plain').length};"""


def test_a_sankey_takes_a_colour_per_box_a_flow_colour_and_strength_and_the_amount_on_each_flow_c4():
    # Defect: the boxes took their colour from their place, each flow took its box's colour at half strength, and only the
    # boxes' totals were written. Fix: a node's `style`, `flow_colour` (from, into or grey), `flow_strength` and
    # `show_flow_values`; with none of them the diagram is drawn as before.
    node_list = copy.deepcopy(SANKEY["nodes"])
    node_list[3]["style"] = MAGENTA
    node_list[1]["style"] = "success"
    data = {**SANKEY, "nodes": node_list, "flow_colour": "into", "flow_strength": 0.8, "show_flow_values": True}
    plain, set_up = page_probe.probe([page_probe.make_case("sankey", SANKEY, SANKEY_EVENTS, SANKEY_FACTS),
                                      page_probe.make_case("sankey", data, SANKEY_EVENTS, SANKEY_FACTS)])
    harness.check("a diagram with no new key has flows at half strength in their source's colour and no amount on a flow",
                  {flow["opacity"] for flow in plain["flows"]} == {"0.5"} and len({flow["stroke"] for flow in plain["flows"][:3]}) == 1
                  and plain["amounts"] == [], str(plain["flows"]))
    harness.check("the boxes take the colours chosen", set_up["rects"][3]["fill"] == MAGENTA_RGB and set_up["rects"][1]["fill"] == SUCCESS_RGB,
                  str([rect["fill"] for rect in set_up["rects"]]))
    harness.check("a flow into a box takes that box's colour", set_up["flows"][2]["stroke"] == MAGENTA_RGB
                  and set_up["flows"][0]["stroke"] == SUCCESS_RGB, str(set_up["flows"]))
    harness.check("the flows are at the strength chosen", {flow["opacity"] for flow in set_up["flows"]} == {"0.8"}, str(set_up["flows"]))
    harness.check("every flow writes its amount with the unit", sorted(set_up["amounts"]) == ["1,200 EUR", "200 EUR", "300 EUR", "500 EUR"],
                  str(set_up["amounts"]))
    grey = page_probe.probe([page_probe.make_case("sankey", {**SANKEY, "flow_colour": "grey"}, SANKEY_EVENTS, SANKEY_FACTS)])[0]
    harness.check("grey flows are one colour that no box has", len({flow["stroke"] for flow in grey["flows"]}) == 1
                  and grey["flows"][0]["stroke"] not in {rect["fill"] for rect in grey["rects"]}, str(grey["flows"]))


def test_a_sankey_takes_a_box_width_and_gap_no_totals_no_label_backing_an_alignment_and_a_sort_c13():
    # Defect: the boxes were 30 px wide and 34 px apart, wrote their total, stood on a backing, and were laid out by the
    # library's own rules (a box with no flow out in the last column, the biggest not first). Fix: a `look` of `box_width`,
    # `box_gap`, `show_amounts`, `label_backing`, `align` and `sort_boxes`; with none of them the diagram is drawn as before.
    look = {"box_width": 60, "box_gap": 70, "show_amounts": False, "label_backing": False, "align": "left", "sort_boxes": "largest_first"}
    plain, set_up = page_probe.probe([page_probe.make_case("sankey", SANKEY, SANKEY_EVENTS, SANKEY_FACTS),
                                      page_probe.make_case("sankey", {**SANKEY, "look": look}, SANKEY_EVENTS, SANKEY_FACTS)])
    plain_rect, set_rect = plain["rects"], set_up["rects"]
    harness.check("a diagram with no new key has boxes 30 px wide, a total under every name and the backing",
                  {rect["width"] for rect in plain_rect} == {30} and plain["totals"] == 5 and plain["plain"] == 0, str(plain_rect))
    harness.check("the boxes are 60 px wide", {rect["width"] for rect in set_rect} == {60}, str(set_rect))
    column = sorted([rect for rect in set_rect if rect["x"] == set_rect[3]["x"]], key=lambda rect: rect["y"])
    gap_list = [round(below["y"] - (above["y"] + above["height"])) for above, below in zip(column, column[1:])]
    harness.check("the boxes of a column are 70 px apart", gap_list and set(gap_list) == {70}, str(gap_list))
    harness.check("the totals are left out and every label is without a backing", set_up["totals"] == 0 and set_up["plain"] == 5,
                  f"{set_up['totals']} totals, {set_up['plain']} plain labels")
    harness.check("a box with no flow out stands in the last column by default and as far left as its flow allows when asked",
                  plain_rect[3]["x"] == plain_rect[4]["x"] and set_rect[3]["x"] == set_rect[1]["x"] != set_rect[4]["x"],
                  f"{[rect['x'] for rect in plain_rect]} against {[rect['x'] for rect in set_rect]}")
    same_column = sorted([rect for rect in set_rect if rect["x"] == set_rect[3]["x"]], key=lambda rect: rect["y"])
    harness.check("the largest box of a column stands on top when asked, and the boxes stand in the library's order by default",
                  plain_rect[2]["y"] < plain_rect[3]["y"]
                  and [rect["height"] for rect in same_column] == sorted([rect["height"] for rect in same_column], reverse=True),
                  f"{[round(rect['y']) for rect in plain_rect]} against {[round(rect['y']) for rect in set_rect]}")


# ---- C6 and C7: the pie ----

PIE = {"donut": True, "centre": {"value": "48,000", "caption": "visits"},
       "slices": [{"id": "search", "label": "Search", "value": 52}, {"id": "social", "label": "Social", "value": 21},
                  {"id": "direct", "label": "Direct", "value": 27}]}
PIE_EVENTS = _show_and((2, {"action": "highlight", "targets": ["search"]}))
PIE_FACTS = """
  const angleOf = (d) => {
    const [x, y] = d.match(/^M(-?[\\d.e-]+),(-?[\\d.e-]+)/).slice(1).map(Number);
    return Math.round((Math.atan2(x, -y) * 180 / Math.PI + 360) % 360);
  };
  const moveOf = () => {
    const [x, y] = document.querySelector('#stage svg path').getAttribute('transform').match(/-?[\\d.]+/g).map(Number);
    return [x, y];
  };
  D2V.seek(2.9);
  const before = moveOf();
  D2V.seek(5.9);
  const after = moveOf();
  const paths = [...document.querySelectorAll('#stage svg path')];
  return {angles: paths.map((path) => angleOf(path.getAttribute('d'))), gaps: paths.map((path) => path.getAttribute('stroke-width')),
          pull: Math.round(Math.hypot(after[0] - before[0], after[1] - before[1])),
          hole: parseFloat(document.querySelector('.centre-text').style.width)};"""


def test_a_pie_takes_a_hole_a_start_angle_a_slice_gap_a_pull_distance_and_an_order_when_asked_c6():
    # Defect: the hole was 55 percent, the first slice began at the top, the slices were 4 px apart, a highlighted slice moved
    # 36 px and the slices stood in the order written. Fix: `hole_size` and a `look` of `start_angle`, `slice_gap`,
    # `pull_distance` and `order`; with none of them the pie is drawn as before.
    look = {"start_angle": 90, "slice_gap": 10, "pull_distance": 80, "order": "biggest_first"}
    plain, set_up = page_probe.probe([page_probe.make_case("pie", PIE, PIE_EVENTS, PIE_FACTS, time=5.9),
                                      page_probe.make_case("pie", {**PIE, "hole_size": 70, "look": look}, PIE_EVENTS, PIE_FACTS, time=5.9)])
    harness.check("a pie with no new key starts at the top, in the order written, with 4 px gaps and a pull of 36 px",
                  plain["angles"][0] == 0 and plain["angles"][1] < plain["angles"][2] and set(plain["gaps"]) == {"4"} and plain["pull"] == 36,
                  str(plain))
    harness.check("a hole of 70 is 70/55 of the default hole", _near(set_up["hole"] / plain["hole"], 70 / 55, 0.01),
                  f"{set_up['hole']} against {plain['hole']}")
    harness.check("the first slice starts at 90 degrees, a quarter turn clockwise", set_up["angles"][0] == 90, str(set_up["angles"]))
    harness.check("the slices are 10 px apart and the highlighted one moves 80 px", set(set_up["gaps"]) == {"10"} and set_up["pull"] == 80,
                  f"{set_up['gaps']}, {set_up['pull']}")
    turns = [(angle - set_up["angles"][0]) % 360 for angle in set_up["angles"]]
    harness.check("the biggest slice is first and the next biggest follows it", turns[2] < turns[1], str(set_up["angles"]))


PIE_CROWDED = {"slices": [{"id": "a", "label": "Alpha", "value": 40}, {"id": "b", "label": "Beta", "value": 30},
                          {"id": "c", "label": "Gamma", "value": 26}, {"id": "d", "label": "Delta", "value": 2},
                          {"id": "e", "label": "Epsilon", "value": 2}], "unit": "people"}
PIE_LABEL_FACTS = """
  const labels = [...document.querySelectorAll('.slice-label')];
  return {shares: labels.map((label) => label.querySelector('.share')?.textContent ?? null),
          names: labels.map((label) => label.querySelector('.name')?.textContent ?? null),
          classes: labels.map((label) => label.className), leaders: document.querySelectorAll('#stage svg line').length};"""


def test_pie_labels_take_what_they_show_where_they_stand_decimals_a_unit_and_no_leader_lines_when_asked_c7():
    # Defect: a label was always the share in whole percent and the name, outside its slice, with a line to it when it had to
    # move away from a neighbour; no number, no unit and no decimals. Fix: `unit` and `labels` of `label_shows`,
    # `percent_decimals`, `label_place` and `show_leader_lines`; with none of them the pie is drawn as before.
    def label_case(labels: dict) -> dict:
        return page_probe.make_case("pie", {**PIE_CROWDED, "labels": labels}, _show_and(), PIE_LABEL_FACTS)

    plain, numbers, decimals, inside, no_lines = page_probe.probe([
        label_case({}), label_case({"label_shows": "number_and_name"}), label_case({"percent_decimals": 1}),
        label_case({"label_place": "inside", "label_shows": "name"}), label_case({"show_leader_lines": False})])
    harness.check("a pie with no new key writes the share in whole percent and the name, outside, with a line to a label that moved",
                  plain["shares"][0] == "40%" and plain["names"][0] == "Alpha" and "inside" not in plain["classes"][0]
                  and plain["leaders"] > 0, str(plain))
    harness.check("a label can show the number with the unit and the name", numbers["shares"][0] == "40 people" and numbers["names"][0] == "Alpha",
                  str(numbers))
    harness.check("a share can have a decimal", decimals["shares"][0] == "40.0%", str(decimals["shares"]))
    harness.check("a label can stand inside its slice with the name alone", all("inside" in label for label in inside["classes"])
                  and inside["shares"][0] is None, str(inside))
    harness.check("the lines from moved labels are left out when they are turned off", no_lines["leaders"] == 0, str(no_lines["leaders"]))


# ---- C8: the racing bars ----

RACING = {"items": [{"id": "a", "name": "Apples"}, {"id": "b", "name": "Bananas"}],
          "periods": [{"label": 2000, "values": {"a": 5, "b": 3}}, {"label": 2020, "values": {"a": 4, "b": 9}}], "unit": " t"}
RACING_EVENTS = _show_and((2, {"action": "play"}), (3, {"action": "highlight", "targets": ["b"]}))
RACING_FACTS = """
  const rows = [...document.querySelectorAll('.row')];
  const tops = rows.map((row) => row.getBoundingClientRect().top).sort((first, second) => first - second);
  const bars = [...document.querySelectorAll('.row-bar')];
  const lit = bars.find((bar) => getComputedStyle(bar).boxShadow !== 'none');
  return {colours: bars.map((bar) => getComputedStyle(bar).backgroundColor), heights: bars.map((bar) => bar.style.height),
          pitch: Math.round(tops[1] - tops[0]), values: [...document.querySelectorAll('.row-value')].map((element) => element.textContent),
          period: document.querySelector('.period')?.textContent ?? null,
          periodSize: document.querySelector('.period') ? parseFloat(getComputedStyle(document.querySelector('.period')).fontSize) : null,
          lit: lit ? getComputedStyle(lit).boxShadow : null};"""


def test_racing_bars_take_a_colour_per_bar_a_thickness_a_gap_values_a_period_name_and_a_highlight_when_asked_c8():
    # Defect: every bar took its colour from its place, was 52 px high and 24 px from the next, wrote its value at its end
    # with as many decimals as the data had, named the period in the corner and was lit in the look's highlight colour with a
    # glow. Fix: an item's `style` and a `look` of `bar_thickness`, `row_gap`, `show_values`, `value_decimals`, `show_period`,
    # `period_size`, `highlight_colour` and `highlight_glow`; with none of them the bars are drawn as before.
    item_list = copy.deepcopy(RACING["items"])
    item_list[0]["style"] = MAGENTA
    look = {"bar_thickness": "thick", "row_gap": 40, "show_values": False, "show_period": False, "highlight_colour": GREEN,
            "highlight_glow": False}
    decimals_look = {"value_decimals": 1, "period_size": "large"}
    plain, set_up, decimals = page_probe.probe([
        page_probe.make_case("racing_bars", RACING, RACING_EVENTS, RACING_FACTS),
        page_probe.make_case("racing_bars", {**RACING, "items": item_list, "look": look}, RACING_EVENTS, RACING_FACTS),
        page_probe.make_case("racing_bars", {**RACING, "look": decimals_look}, RACING_EVENTS, RACING_FACTS)])
    # two bars alone in a wide frame are drawn 1.8 times as large, their words with them
    harness.check("bars with no new key are 137 px apart (76 px at 1.8), write their values and the period, and glow when lit",
                  plain["pitch"] == 137 and plain["values"] != [] and plain["period"] is not None and plain["lit"] and "24px" in plain["lit"],
                  str(plain))
    harness.check("a bar takes the colour chosen", set_up["colours"][0] == MAGENTA_RGB and plain["colours"][0] != MAGENTA_RGB, str(set_up["colours"]))
    harness.check("thick bars are 122 px high and 72 px apart (68 and 40 px at 1.8)", set_up["heights"] == ["122px", "122px"] and set_up["pitch"] == 194,
                  f"{set_up['heights']}, pitch {set_up['pitch']}")
    harness.check("the values and the period are left out when they are turned off", set_up["values"] == [] and set_up["period"] is None,
                  f"{set_up['values']}, {set_up['period']}")
    harness.check("the highlighted bar takes the colour chosen and does not glow",
                  set_up["lit"] is not None and GREEN_RGB in set_up["lit"] and "24px" not in set_up["lit"], str(set_up["lit"]))
    harness.check("values are written with one decimal", "9.0 t" in decimals["values"], str(decimals["values"]))
    harness.check("a large period name is 1.3 times the normal one", _near(decimals["periodSize"] / plain["periodSize"], 1.3, 0.02),
                  f"{decimals['periodSize']} against {plain['periodSize']}")


# ---- C11 and C14: bits ----

BITS = {"bits": "00101101", "label": "a byte"}
BITS_EVENTS = _show_and((2, {"action": "highlight", "targets": [0]}))
BITS_FACTS = """
  const cells = [...document.querySelectorAll('.bit')];
  const boxes = cells.map((cell) => cell.getBoundingClientRect());
  const lefts = boxes.map((box) => box.left).sort((first, second) => first - second);
  const lit = cells[0];
  return {colours: cells.map((cell) => getComputedStyle(cell).backgroundColor), digits: cells.map((cell) => cell.textContent),
          places: [...document.querySelectorAll('.place')].map((element) => element.textContent),
          number: document.querySelector('.value').textContent, numberColour: getComputedStyle(document.querySelector('.value')).color,
          rows: new Set(boxes.map((box) => Math.round(box.top))).size, width: boxes[0].width,
          steps: lefts.slice(1).map((left, index) => Math.round(left - lefts[index])),
          litColour: getComputedStyle(lit).color};"""


def test_bits_show_a_1_in_a_colour_of_its_own_the_number_in_a_base_and_powers_of_two_when_asked_c11():
    # Defect: a 1 looked like a 0 apart from its digit, the number was only ever decimal and the places under the cells
    # were only ever numbers. Fix: a `look` with `one_colour`, `number_as` (decimal, hexadecimal, octal, signed, decimal and
    # hexadecimal) and `place_values_as` (numbers or powers); with none of them the bits are drawn as before.
    plain, coloured, powers, hexadecimal, octal, both = page_probe.probe([
        page_probe.make_case("bits", BITS, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "look": {"one_colour": GREEN}}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "place_values_as": "powers"}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "number_as": "hexadecimal"}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "number_as": "octal"}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "number_as": "decimal_and_hexadecimal"}, BITS_EVENTS, BITS_FACTS)])
    signed = page_probe.probe([page_probe.make_case("bits", {"bits": "11111111", "number_as": "signed"}, BITS_EVENTS, BITS_FACTS)])[0]
    harness.check("bits with no new key write the number in decimal and the places as numbers",
                  plain["number"] == "= 45" and plain["places"][0] == "1" and plain["places"][7] == "128", str(plain))
    ones = [index for index, digit in enumerate(coloured["digits"]) if digit == "1"]
    zeros = [index for index, digit in enumerate(coloured["digits"]) if digit == "0"]
    harness.check("a cell that holds a 1 takes the colour chosen and a 0 does not",
                  all(coloured["colours"][index] == GREEN_RGB for index in ones) and all(coloured["colours"][index] != GREEN_RGB for index in zeros),
                  str(coloured["colours"]))
    harness.check("the places can be written as powers of two", powers["places"][0] == "2^0" and powers["places"][7] == "2^7", str(powers["places"]))
    harness.check("the number can be written in hexadecimal, octal, both decimal and hexadecimal, or as a signed number",
                  hexadecimal["number"] == "= 0x2D" and octal["number"] == "= 0o055" and both["number"] == "= 45 = 0x2D"
                  and signed["number"] == "= -1", f"{hexadecimal['number']} {octal['number']} {both['number']} {signed['number']}")


def test_bits_take_bits_per_row_a_cell_size_a_gap_after_four_and_a_colour_for_the_lit_bit_and_the_number_c14():
    # Defect: the 8 bits stood in one row of one size, the lit bit and the number took the look's highlight colour, and a
    # byte had no gap between its two nibbles. Fix: a `look` of `bits_per_row`, `cell_size`, `group_size`, `highlight_colour`
    # and `number_colour`; with none of them the bits are drawn as before.
    plain, rows, large, grouped, coloured = page_probe.probe([
        page_probe.make_case("bits", BITS, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "look": {"bits_per_row": "4"}}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "look": {"cell_size": "large"}}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "look": {"group_size": "4"}}, BITS_EVENTS, BITS_FACTS),
        page_probe.make_case("bits", {**BITS, "look": {"highlight_colour": GREEN, "number_colour": MAGENTA}}, BITS_EVENTS, BITS_FACTS)])
    harness.check("8 bits with no new key stand in one row", plain["rows"] == 1, str(plain["rows"]))
    harness.check("4 bits in a row make two rows", rows["rows"] == 2, str(rows["rows"]))
    harness.check("large cells are bigger than normal ones", large["width"] > plain["width"], f"{large['width']} against {plain['width']}")
    harness.check("a byte grouped by four has one wider step than the others", max(grouped["steps"]) > min(grouped["steps"]) + 20
                  and max(plain["steps"]) == min(plain["steps"]), f"{grouped['steps']} against {plain['steps']}")
    harness.check("the lit bit and the number take the colours chosen", coloured["litColour"] == GREEN_RGB and coloured["numberColour"] == MAGENTA_RGB,
                  f"{coloured['litColour']} {coloured['numberColour']}")


# ---- C5: the text size of every tool ----

def _text_size_case(template: str, data: dict, events: list[tuple[int, dict]], selector: str, text_size: str) -> dict:
    script = f"return parseFloat(getComputedStyle(document.querySelector({json.dumps(selector)})).fontSize);"

    return page_probe.make_case(template, {**data, "text_size": text_size}, events, script)


def test_every_one_of_the_seven_tools_writes_its_words_larger_or_smaller_when_the_text_size_is_asked_c5():
    # Defect: a teacher could not make the words of a gauge, funnel, heat map, pie, racing bars, sankey or bits larger for a
    # phone or smaller for a crowded picture. Fix: each page multiplies every size of its words by the text size of the
    # scene (small 0.85, normal 1, large 1.25), as the tools of round 17 do.
    tool_list = [("gauge", GAUGE_DIAL, GAUGE_DIAL_EVENTS, ".gauge-value"), ("funnel", FUNNEL, _show_and(), ".level-name"),
                 ("heat_map", HEAT_MAP, _show_and(), ".cell"), ("pie", PIE, _show_and(), ".slice-label"),
                 ("racing_bars", RACING, _show_and(), ".row-name"), ("sankey", SANKEY, _show_and(), ".node-name"),
                 ("bits", BITS, _show_and(), ".value")]
    case_list = [_text_size_case(template, data, events, selector, size) for template, data, events, selector in tool_list
                 for size in ("small", "normal", "large")]
    size_list = page_probe.probe(case_list)
    for position, (template, _, _, _) in enumerate(tool_list):
        small, normal, large = size_list[position * 3:position * 3 + 3]
        harness.check(f"the {template} writes its words at 0.85, 1 and 1.25 times its size",
                      all(isinstance(size, (int, float)) for size in (small, normal, large)) and _near(small / normal, 0.85, 0.03)
                      and _near(large / normal, 1.25, 0.03), f"{small}, {normal}, {large}")
