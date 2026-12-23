"""The `function_plot` template as the studio edits it: a formula the page cannot read is reported by the curve's short name
and in plain words, and the axis numbers at the ends of the range never stand on the number beside them.

Each case opens the page in a browser through `support/page_probe.py`. Set `D2V_PAGES_UNDER_TEST` to a folder with the
layout of `renderer_web/templates` to run the cases against the page as it was, to see each defect case fail first."""

import json

from support import harness
from support import page_probe

GOOD_DATA = {"x_range": [-3, 3], "y_range": [-4, 8], "curves": [{"id": "f", "formula": "x^2 - 1"}]}
DRAW_F = [(1, {"action": "draw", "targets": ["f"]})]
SHOWN_OPACITY = 0.3                                           # a number with more opacity than this counts as shown
END_GAP_SHARE = 0.5                                      # a shown end number has this share of its own width, at least, to the next number


def _read_problems(curve_list: list[dict]) -> list[str]:
    """Give me, for each curve list, the sentence the page throws when it is asked to draw it (empty when it draws)."""

    case_list = []
    for curve in curve_list:
        bad_timeline = page_probe.make_timeline("function_plot", {**GOOD_DATA, "curves": [curve]}, [(1, {"action": "draw"})])
        script = ("try { await D2V.loadScene(" + json.dumps(bad_timeline) + ", " + "STYLE" + "); return ''; }"
                  " catch (error) { return error.message; }")
        case = page_probe.make_case("function_plot", GOOD_DATA, DRAW_F, "return '';")
        case["expression"] = "async () => {" + script.replace("STYLE", json.dumps(case["style"])) + "}"
        case_list.append(case)

    return page_probe.probe(case_list)


def test_a_formula_the_page_cannot_read_is_named_by_its_curve_and_says_what_to_fix_defect():
    # Defect: a formula the page could not read stopped the whole scene with the page's own sentence (`formula "2*sin(x":
    # a bracket is not closed`) that names no curve; the studio showed that, and a person with four curves did not know
    # which one to open. Fix: the sentence starts "Formula in x of curve f: cannot read `...`." with the curve's short name,
    # then says in plain words what is wrong and how to fix it.
    wanted_list = [
        ({"id": "f", "formula": "2*sin(x"}, "Formula in x of curve f: cannot read `2*sin(x`. sin( is not closed: add a `)`."),
        ({"id": "g", "formula": "xsin(x)"}, "Formula in x of curve g: cannot read `xsin(x)`. `xsin` is not known: put a `*` between x and sin."),
        ({"id": "h", "formula": "3*x +"}, "Formula in x of curve h: cannot read `3*x +`. The formula ends where a number, x or a bracket is expected."),
        ({"id": "k", "formula": "sin x"}, "Formula in x of curve k: cannot read `sin x`. Write sin(...) with brackets."),
        ({"id": "m", "formula": "x^2)"}, "Formula in x of curve m: cannot read `x^2)`. A `)` has no `(` before it."),
        ({"id": "p", "formula": "  "}, "Formula in x of curve p is empty. Write one such as `x^2`."),
        ({"id": "q", "pieces": [{"formula": "x", "to": 0}, {"formula": "2*(x", "from": 0}]},
         "Formula in x of part 2 of curve q: cannot read `2*(x`. A bracket is not closed: add a `)`."),
    ]
    problem_list = _read_problems([curve for curve, _ in wanted_list])
    for (curve, wanted), problem in zip(wanted_list, problem_list):
        harness.check(f"the page names curve {curve['id']} and says what is wrong with its formula", problem == wanted, f"got {problem!r}, wanted {wanted!r}")


def test_a_formula_the_page_can_read_is_not_reported_defect():
    # Defect guard for the fix above: a formula that reads (an implied product, a function, a minus sign) throws nothing.
    problem_list = _read_problems([{"id": "f", "formula": "2x^2 - sin(x)(x + 1)"}, {"id": "g", "formula": "−x²"}])
    harness.check("readable formulas draw with no sentence", problem_list == ["", ""], str(problem_list))


NUMBER_SCRIPT = """
const clip = document.querySelector('#fp-clip rect');
const plotLeft = Number(clip.getAttribute('x'));
const plotRight = plotLeft + Number(clip.getAttribute('width'));
const numbers = [...document.querySelectorAll('.fp-xtick')].filter((element) => getComputedStyle(element).display !== 'none'
                                                                  && Number(getComputedStyle(element).opacity) > 0.05)
  .map((element) => { const box = element.getBoundingClientRect(); return {text: element.textContent, left: box.left, right: box.right,
                                                                           width: box.width, opacity: Number(getComputedStyle(element).opacity)}; })
  .sort((first, second) => first.left - second.left);
const isEnd = (number) => Math.abs((number.left + number.right) / 2 - plotLeft) < 3 || Math.abs((number.left + number.right) / 2 - plotRight) < 3;
return numbers.map((number, index) => ({...number, isEnd: isEnd(number),
  gap: Math.min(index > 0 ? number.left - numbers[index - 1].right : Infinity, index < numbers.length - 1 ? numbers[index + 1].left - number.right : Infinity)}));
"""


def test_axis_numbers_at_the_ends_of_the_range_keep_clear_of_the_next_number_defect():
    # Defect: on a plot with a wide range ("-5 -4" and "4 5") the number at the end of the x axis touched the number of the
    # tick beside it. Fix: the number of an end tick is left out when it lies within one number's width of its neighbour's.
    range_list = [[-5, 5], [-10, 10], [0, 10], [-2.6, 2.6], [-7, 7], [-100, 100], [-0.5, 0.5]]
    spec_list = [(x_range, frame) for x_range in range_list for frame in (page_probe.WIDE, page_probe.TALL)]
    case_list = [page_probe.make_case("function_plot", {"x_range": x_range, "y_range": [-4, 4], "curves": [{"id": "f", "formula": "x^2 - 1"}]},
                                      DRAW_F, NUMBER_SCRIPT, resolution=frame) for x_range, frame in spec_list]
    for (x_range, frame), number_list in zip(spec_list, page_probe.probe(case_list)):
        if number_list is None:
            continue
        crowded = [number["text"] for number in number_list
                   if number["isEnd"] and number["opacity"] > SHOWN_OPACITY and number["gap"] < END_GAP_SHARE * number["width"]]
        harness.check(f"the end numbers of the x axis at {x_range} in a {frame[0]} wide frame keep one number's width from the next number",
                      crowded == [] and len(number_list) >= 3, f"crowded {crowded}, shown {[(number['text'], round(number['gap'])) for number in number_list]}")


# animation 1 draws f; animation 2 traces from -2 to 1 (its step 0) and puts a tangent at 2 (its step 1); animation 3 shades 0 to 2
STEP_DATA = {"x_range": [-3, 3], "y_range": [-4, 8], "curves": [{"id": "f", "formula": "x^2 - 1"}]}
STEP_EVENTS = [(1, {"action": "draw", "targets": ["f"]}), (2, {"action": "trace", "targets": ["f", -2, 1]}),
               (2, {"action": "tangent", "targets": ["f", 2]}), (3, {"action": "area", "targets": ["f", 0, 2]})]
STEP_SCRIPT = """
  const marked = [...document.querySelectorAll("[data-field^='animations.']")].map((element) => ({field: element.getAttribute("data-field"),
    textField: element.getAttribute("data-field-text"), tag: element.tagName}));
  const centreOf = (field) => { const box = document.querySelector(`circle[data-field='${field}']`).getBoundingClientRect();
                                return {x: box.left + box.width / 2, y: box.top + box.height / 2}; };
  const trace = centreOf("animations.1.events.0");     // the trace's dot rests at x = 1
  const tangent = centreOf("animations.1.events.1");   // the tangent's dot at x = 2
  const perX = tangent.x - trace.x;                    // page pixels for one unit of x
  const at = (x) => ({dx: 0, dy: 0, x: trace.x + (x - 1) * perX, y: trace.y});
  return {
    marked,
    traceTo: window.D2V.readDrag("animations.1.events.0", at(-0.52)),
    tangentTo: window.D2V.readDrag("animations.1.events.1", at(2.48)),
    outside: window.D2V.readDrag("animations.1.events.0", {dx: 0, dy: 0, x: 2, y: 2}),
    area: window.D2V.readDrag("animations.2.events.0", at(0.5)),
  };
"""


def test_a_step_s_point_on_the_plot_is_marked_and_moves_by_drag_defect():
    # Defect (function_plot F1b, F5): the point of a trace, the tangent's point and the area could not be tapped, and their
    # x was typed into a box far down the form. Fix: each is marked with its step's place in the animations, a tap opens
    # that step's x box, and the trace's or the tangent's point dragged along the plot takes the x under the drop. The area shows none of its
    # numbers, so no box is typed there: it is pulled by its edges (`test_curve_and_corner_pages`).
    for frame in (page_probe.WIDE, page_probe.TALL):
        (found,) = page_probe.probe([page_probe.make_case("function_plot", STEP_DATA, STEP_EVENTS, STEP_SCRIPT, resolution=frame)])
        if not found:
            continue
        fields = sorted({(entry["field"], entry["textField"]) for entry in found["marked"]})
        harness.check(f"the trace, the tangent and the area are marked by their step and open its x box, {frame[0]} wide frame",
                      fields == [("animations.1.events.0", "animations.1.events.0.targets.2"),
                                 ("animations.1.events.1", "animations.1.events.1.targets.1"),
                                 ("animations.2.events.0", None)], str(fields))
        harness.check(f"the trace's point dropped at about -0.5 ends the trace at -0.5, {frame[0]} wide frame",
                      found["traceTo"] == {"animations.1.events.0.targets.2": -0.5}, str(found["traceTo"]))
        harness.check(f"the tangent's point dropped at about 2.5 moves the tangent to 2.5, {frame[0]} wide frame",
                      found["tangentTo"] == {"animations.1.events.1.targets.1": 2.5}, str(found["tangentTo"]))
        harness.check(f"a drop outside the plot writes nothing, {frame[0]} wide frame", found["outside"] is None, str(found["outside"]))
        harness.check(f"the area is dragged too, {frame[0]} wide frame", (found["area"] or {}).get("animations.2.events.0.targets", [""])[0] == "f", str(found["area"]))
