"""The `retro_dialogue` page marks the words in its box as the line they are, and the tab over them as their speaker, so a click on
them in the studio picks that line or that person; and a long name stands on one line in its frame."""

from support import harness
from support.page_probe import LATE, WIDE, make_case, probe

TALK = {"characters": [{"id": "mia", "name": "Mia", "look": "hacker"}, {"id": "sam", "name": "Bartholomew Jo", "look": "android"}],
        "lines": [{"id": "q", "by": "mia", "text": "Why is it slow?"}, {"id": "a", "by": "sam", "text": "Everyone logs in at nine."}]}
EVENTS = [(1, {"action": "enter", "targets": ["mia", "sam"]}), (2, {"action": "say", "targets": ["q"]}), (3, {"action": "say", "targets": ["a"]})]

READ_SCRIPT = """
  const readMark = (element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")];
  const box = document.querySelector(".rd-box");
  const names = [...document.querySelectorAll(".rd-name")].map((name) => ({
    lineCount: Math.round((name.clientHeight - 16) / parseFloat(getComputedStyle(name).fontSize)), width: name.offsetWidth, frameWidth: name.parentElement.offsetWidth}));
  const isTabShown = getComputedStyle(box.querySelector(".rd-tab")).visibility === "visible";
  const isArrowShown = Number(getComputedStyle(box.querySelector(".rd-more")).opacity) > 0;
  return {words: readMark(box.children[1]), tab: readMark(box.querySelector(".rd-tab")), isTabShown, isArrowShown, names};
"""


def test_the_spoken_words_are_marked_as_their_line_defect():
    # Defect: a click on the words in the box picked nothing, so the speaker, the order and the removal of a line were in the form only.
    # Fix: the box carries the mark of the line it types, and the tab the one of its speaker.
    found_list = probe([make_case("retro_dialogue", TALK, EVENTS, READ_SCRIPT, time=time, resolution=WIDE) for time in (0.5, 3.5, LATE)])
    if not all(found_list):
        return
    before, question, last = found_list
    harness.check("before anyone speaks the box is no line", before["words"] == [None, None], str(before["words"]))
    harness.check("the first words are the first line's", question["words"] == ["lines.0", "lines.0.text"], str(question["words"]))
    harness.check("the tab is its speaker's", question["tab"] == ["characters.0", "characters.0.name"], str(question["tab"]))
    harness.check("then the box is the second line's", last["words"] == ["lines.1", "lines.1.text"], str(last["words"]))


def test_the_box_holds_no_empty_tab_before_anyone_speaks_defect():
    # Defect: before the first line an empty tab and the arrow for "more" stood on the empty box. Fix: both come with the first words.
    before, speaking = probe([make_case("retro_dialogue", TALK, EVENTS, READ_SCRIPT, time=time, resolution=WIDE) for time in (0.5, 3.5)])
    if not before or not speaking:
        return
    harness.check("no tab and no arrow at first", not before["isTabShown"] and not before["isArrowShown"], str(before))
    harness.check("the tab stands over the words", speaking["isTabShown"], str(speaking))


def test_a_long_name_stands_on_one_line_in_its_frame_defect():
    # Defect: a name of 14 letters broke into two lines on its tag. Fix: its letters get smaller until it stands on one line in the frame.
    found = probe([make_case("retro_dialogue", TALK, EVENTS, READ_SCRIPT, time=6, resolution=WIDE)])[0]
    if not found:
        return
    long_name = found["names"][1]
    harness.check("one line", long_name["lineCount"] == 1, str(long_name))
    harness.check("no wider than its frame", long_name["width"] <= long_name["frameWidth"], str(long_name))
