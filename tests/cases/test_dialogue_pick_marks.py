"""The `dialogue` page marks each person (the figure and its name) and each line's bubble with its place in the scene's data
(`characters.1`, `lines.0`, list numbers counted from 0), so a tap on them opens that person or line in the studio's form,
and a person dragged across the middle of the frame stands on that side. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages
as they were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

TALK = {"characters": [{"id": "mia", "name": "Mia", "side": "left"}, {"id": "sam", "name": "Sam", "side": "right"}],
        "lines": [{"id": "q", "by": "mia", "text": "Why is it slow?"}, {"id": "a", "by": "sam", "text": "Everyone logs in at nine."}]}
EVENTS = [(1, {"action": "enter", "targets": ["mia", "sam"]}), (2, {"action": "say", "targets": ["q"]}), (3, {"action": "say", "targets": ["a"]})]

MARKS_SCRIPT = """
  const marks = [...document.querySelectorAll("[data-field]")].map((element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")]);
  const middleOf = (field) => {
    const box = document.querySelector(`[data-field="${field}"]`).getBoundingClientRect();
    return {x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drag = (field, toX) => {
    const from = middleOf(field);
    return window.D2V.canDrag() ? window.D2V.readDrag(field, {dx: toX - from.x, dy: 0, x: toX, y: from.y}) : "no drag";
  };
  const width = document.documentElement.clientWidth;
  return {marks, pieceCount: document.querySelectorAll("[data-piece]").length,
          miaRight: drag("characters.0", width * 0.8), miaStays: drag("characters.0", width * 0.3), samLeft: drag("characters.1", width * 0.2)};
"""


def test_the_dialogue_marks_its_people_and_bubbles_and_a_person_changes_side_by_drag():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("dialogue", TALK, EVENTS, MARKS_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        marks = sorted({tuple(mark) for mark in found["marks"]})
        wanted = [("characters.0", "characters.0.name"), ("characters.1", "characters.1.name"), ("lines.0", "lines.0.text"), ("lines.1", "lines.1.text")]
        harness.check(f"each person and each bubble is marked with its place and its words, {frame_name} frame", marks == wanted, str(marks))
        harness.check(f"the dialogue does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))
        harness.check(f"Mia dragged to the right half stands on the right, {frame_name} frame",
                      found["miaRight"] == {"characters.0.side": "right"}, str(found["miaRight"]))
        harness.check(f"Mia dragged within her own half changes nothing, {frame_name} frame", found["miaStays"] is None, str(found["miaStays"]))
        harness.check(f"Sam dragged to the left half stands on the left, {frame_name} frame",
                      found["samLeft"] == {"characters.1.side": "left"}, str(found["samLeft"]))
