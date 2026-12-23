"""The `racing_bars` page marks each racer's row with its place in the scene's data (`items.1`, its words `items.1.name`), so a
tap on a row opens that racer in the studio's form, and a bar dragged sideways grows or shrinks the racer's value in the
period the frame shows. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ANIMATION_LIST, TALL, WIDE, make_case, probe

RACE = {"items": [{"id": "a", "name": "Apples"}, {"id": "b", "name": "Bananas"}],
        "periods": [{"label": 2000, "values": {"a": 5, "b": 3}}, {"label": 2020, "values": {"a": 4, "b": 9}}]}
SHOW = [(1, {"action": "show"})]

# Bananas' bar stands for 3 of the largest value 9, so one value is a third of its width; the drag is two values long
SCRIPT = """
  const marks = [...document.querySelectorAll("[data-field]")].map((element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")]);
  const bar = document.querySelector('[data-field="items.1"] .row-bar').getBoundingClientRect();
  const oneValue = bar.width / 3;
  const drag = (dx) => (window.D2V.canDrag() ? window.D2V.readDrag("items.1", {dx, dy: 0, x: bar.right + dx, y: bar.top}) : "no drag");
  return {marks, longer: drag(2 * oneValue), past: drag(-10 * oneValue), nudge: drag(1)};
"""


LONG_RACE = {"items": RACE["items"],
             "periods": [{"label": "September", "values": {"a": 5, "b": 3}}, {"label": "October", "values": {"a": 7, "b": 6}},
                         {"label": "November", "values": {"a": 4, "b": 9}}]}
RUN_THROUGH = [(1, {"action": "show"}), (2, {"action": "play"})]
# each period's moments, with what the picture shows at that second and where a pulled bar writes
MOMENT_SCRIPT = """
  const seen = [];
  for (const moment of window.D2V.listFieldMoments()) {
    await window.D2V.seek(moment.time);
    const marks = [...document.querySelectorAll('[data-field="items.1"][data-field-text*="values"]')];
    seen.push({...moment, label: document.querySelector(".period").textContent,
               number: marks[0].textContent, box: marks[0].getAttribute("data-field-text")});
  }
  return seen;
"""


def test_the_second_each_period_is_on_the_picture_is_named_defect():
    # Defect: a period in the middle of a race ran by inside one animation, so the Studio, which shows an animation's end, never showed the
    # numbers typed for it. Fix: the page names the second each period stands on the picture, and the Studio goes there while its box is edited.
    for found in probe([make_case("racing_bars", LONG_RACE, RUN_THROUGH, MOMENT_SCRIPT)]):
        if not found:
            continue
        shown_list = [(moment["field"], moment["animation"], moment["label"], moment["number"], moment["box"]) for moment in found]
        harness.check("every period has its second, the first one in the animation before the race too",
                      shown_list == [("periods.0", 1, "September", "3", "periods.0.values.b"), ("periods.0", 2, "September", "3", "periods.0.values.b"),
                                     ("periods.1", 2, "October", "6", "periods.1.values.b"), ("periods.2", 2, "November", "9", "periods.2.values.b"),
                                     ("periods.2", 3, "November", "9", "periods.2.values.b")],
                      str(shown_list))
        span_dict = {animation["index"]: (animation["start"], animation["end"]) for animation in ANIMATION_LIST}
        harness.check("each second lies in its animation",
                      all(span_dict[moment["animation"]][0] <= moment["time"] <= span_dict[moment["animation"]][1] for moment in found), str(found))


def test_each_racer_is_marked_and_a_dragged_bar_sets_its_value_in_the_shown_period():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("racing_bars", RACE, SHOW, SCRIPT, time=2, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        marks = sorted(tuple(mark) for mark in found["marks"])
        harness.check(f"each racer's row is marked with its place and its name, its number with its box of the shown period, the year with its period, {frame_name} frame",
                      marks == [("items.0", "items.0.name"), ("items.0", "periods.0.values.a"),
                                ("items.1", "items.1.name"), ("items.1", "periods.0.values.b"), ("periods.0", "periods.0.label")], str(marks))
        harness.check(f"Bananas' bar dragged two values longer reads 5 in 2000, {frame_name} frame",
                      found["longer"] == {"periods.0.values.b": 5}, str(found["longer"]))
        harness.check(f"a bar dragged far to the left stops at 0, {frame_name} frame", found["past"] == {"periods.0.values.b": 0}, str(found["past"]))
        harness.check(f"a nudge of one pixel changes nothing, {frame_name} frame", found["nudge"] is None, str(found["nudge"]))
