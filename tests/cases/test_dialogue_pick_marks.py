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
          miaRight: drag("characters.0", width * 0.8), miaStays: drag("characters.0", width * 0.3), samLeft: drag("characters.1", width * 0.2),
          bubbleToSam: drag("lines.0", width * 0.8), bubbleStays: drag("lines.0", width * 0.2)};
"""

# in a tall frame, what of the talk reaches into the 120 px a phone's player cuts off at each side
BAND_SCRIPT = """
  const sidesOf = (elementList) => {
    const boxes = elementList.map((element) => element.getBoundingClientRect());
    return [Math.round(Math.min(...boxes.map((box) => box.left))), Math.round(Math.max(...boxes.map((box) => box.right)))];
  };
  const shownList = [...document.querySelectorAll(".bubble")].filter((bubble) => Number(getComputedStyle(bubble).opacity) > 0.5);
  const [left, right] = sidesOf(shownList);
  const [allLeft, allRight] = sidesOf([...document.querySelectorAll(".name-tag, [data-field^=characters] .head, [data-field^=characters] rect")]);
  return {left, right, allLeft, allRight, shownCount: shownList.length};
"""


def test_a_bubble_pulled_onto_the_other_person_is_said_by_them_defect():
    # Defect: a bubble pulled over the other person was still said by the first one, and a person pulled to the other side stood on the one
    # there. Fix: the bubble's new speaker is the one whose half it is let go over, and two people change sides.
    found = probe([make_case("dialogue", {**TALK, "camera_zoom": 0}, EVENTS, MARKS_SCRIPT, time=6, resolution=WIDE)])[0]
    if not found:
        return
    harness.check("Mia's bubble over Sam's half is Sam's", found["bubbleToSam"] == {"lines.0.by": "sam"}, str(found["bubbleToSam"]))
    harness.check("over her own half it stays hers", found["bubbleStays"] is None, str(found["bubbleStays"]))


def test_a_tall_talk_stays_inside_the_side_bands_defect():
    # Defect: in a tall video a long bubble ran into the 120 px a phone cuts off at each side. Fix: bubbles and people stay inside them.
    long_talk = {**TALK, "lines": [{"id": "q", "by": "mia", "text": "Then we need two more ovens and one more baker before six every day"},
                                   {"id": "a", "by": "sam", "text": "Then we need two more ovens and one more baker before six every day"}]}
    talk_dict = {"with the camera still": {**long_talk, "camera_zoom": 0}, "with the camera on the speaker": long_talk}
    case_list = [make_case("dialogue", talk, EVENTS, BAND_SCRIPT, time=6, resolution=TALL) for talk in talk_dict.values()]
    for camera_name, found in zip(talk_dict, probe(case_list)):
        if not found:
            continue
        harness.check(f"a bubble stands on the screen, {camera_name}", found["shownCount"] == 1, str(found))
        harness.check(f"its bubble stands between 118 and 962 px, {camera_name}", found["left"] >= 118 and found["right"] <= 962, str(found))
        if "camera_zoom" in talk_dict[camera_name]:
            harness.check("so do the names and the people", found["allLeft"] >= 118 and found["allRight"] <= 962, str(found))


def test_the_dialogue_marks_its_people_and_bubbles_and_a_person_changes_side_by_drag():
    still_talk = {**TALK, "camera_zoom": 0}         # both halves stand on the screen where the frame has them
    for frame_name, found in zip(("wide", "tall"), probe([make_case("dialogue", still_talk, EVENTS, MARKS_SCRIPT, time=6, resolution=frame)
                                                          for frame in (WIDE, TALL)])):
        if not found:
            continue
        marks = sorted({tuple(mark) for mark in found["marks"]})
        wanted = [("characters.0", "characters.0.name"), ("characters.1", "characters.1.name"), ("lines.0", "lines.0.text"), ("lines.1", "lines.1.text")]
        harness.check(f"each person and each bubble is marked with its place and its words, {frame_name} frame", marks == wanted, str(marks))
        harness.check(f"the dialogue does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))
        harness.check(f"Mia dragged to the right half changes sides with Sam, {frame_name} frame",
                      found["miaRight"] == {"characters.0.side": "right", "characters.1.side": "left"}, str(found["miaRight"]))
        harness.check(f"Mia dragged within her own half changes nothing, {frame_name} frame", found["miaStays"] is None, str(found["miaStays"]))
        harness.check(f"Sam dragged to the left half changes sides with Mia, {frame_name} frame",
                      found["samLeft"] == {"characters.1.side": "left", "characters.0.side": "right"}, str(found["samLeft"]))
