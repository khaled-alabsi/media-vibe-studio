"""Checks the film shelf page (`film_archive`) in a wide frame: the shelf fills the frame, never a tall column in its middle."""

from support import harness
from support import page_probe

from services import web_template_contract_service

CAN_LIST = [{"id": "tng", "name": "Star Trek: The Next Generation", "year": "1987"},
            {"id": "xmen", "name": "X-Men", "year": "2000"},
            {"id": "logan", "name": "Logan", "year": "2017"}]
EDGE_PX = 2                                                   # a box may stand this far inside the frame's edge (anti-aliasing)
ROW_WIDTH_SHARE = 0.6                                         # a row of three cans spans at least this share of the frame's width
READ_SCRIPT = """
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
const canList = [...document.querySelectorAll(".can")].map(rect);
return {design: rect(document.getElementById("design")), cans: canList, width: innerWidth, height: innerHeight};
"""


def _read_wide_page(time: float) -> dict:
    """Open the shelf page in a wide frame on a scene that visits the first row, and give me what it drew at `time`."""

    case = page_probe.make_case(template="film_archive", data={"cans": CAN_LIST},
                                event_list=[(1, {"action": "visit", "targets": ["tng"]})], script=READ_SCRIPT, time=time,
                                resolution=page_probe.WIDE)

    return page_probe.probe([case])[0]


def test_a_wide_frame_has_no_dark_block_over_its_lower_left_part_defect():
    # Defect: the dark ground under the tall shelf, 1080 pixels wide, lay over the lower left of a wide picture as a black rectangle.
    # Fix: a wide frame has no such ground.
    case = page_probe.make_case(template="film_archive", data={"cans": CAN_LIST}, event_list=[(1, {"action": "visit", "targets": ["tng"]})],
                                script="return {ground: document.getElementById('bottom') !== null, cans: document.querySelectorAll('.can').length};",
                                time=2.9, resolution=page_probe.WIDE)
    result = page_probe.probe([case])[0]
    harness.check("the shelf is drawn without the tall frame's dark ground", result == {"ground": False, "cans": 3}, str(result))


def test_the_tape_covers_no_letter_of_a_label_defect():
    # Defect: the strip of tape on a can's paper label lay over the first letter of its name, so "Tinker Tailor" read as "inker Tailor".
    # Fix: the tape holds the label at its lower left corner, where no line of words reaches.
    can_list = [{"id": "one", "name": "Logan", "year": "2017"}, {"id": "two", "name": "Tinker Tailor Soldier Spy", "year": "1979"},
                {"id": "three", "name": "Star Trek: The Next Generation Movie", "year": "1987"}]
    script = """
return [...document.querySelectorAll(".can")].map((can) => {
  const tape = can.querySelector(".label-tape").getBBox();
  const covered = [...can.querySelectorAll(".label-text")].flatMap((text) => [...Array(text.getNumberOfChars()).keys()]
    .map((place) => text.getExtentOfChar(place))
    .filter((box) => box.x < tape.x + tape.width && box.x + box.width > tape.x && box.y < tape.y + tape.height && box.y + box.height > tape.y));
  return {letters: can.querySelector(".t1").textContent.length, covered: covered.length};
});"""
    case = page_probe.make_case(template="film_archive", data={"cans": can_list}, event_list=[(1, {"action": "visit", "targets": ["one"]})],
                                script=script, time=2.9, resolution=page_probe.WIDE)
    for can, found in zip(can_list, page_probe.probe([case])[0]):
        harness.check(f"{can['name']}: the label has letters and none lies under the tape", found["letters"] > 0 and found["covered"] == 0, str(found))


def test_every_animation_of_the_example_is_shown_with_its_picture_defect():
    # Defect: the example's first animation was shown at second 0, an empty picture (also as the tool's small picture), and its second one
    # before any photo had risen, since two cans opened in one short animation.
    # Fix: only a visit that opens a can names the second it is shown at, each can has an animation of its own, and a visit has time to end.
    contract = web_template_contract_service.load_web_template_contracts()["film_archive"]
    event_list = contract.example["events"]
    opened_by_animation = {}
    for event in event_list:
        opened_by_animation.setdefault(event["animation"], []).append(event)
    harness.check("each animation of the example does one thing", all(len(done) == 1 for done in opened_by_animation.values()), str(event_list))
    visit = contract.actions["visit"]
    needed = visit.get("silent_seconds", {}).get("rest", 0) + visit["event_fields"]["seconds"]["default"]
    harness.check("a silent visit lasts until its photo stands", needed >= 3.4, str(needed))
    script = "return {moments: [1, 2].map((number) => window.D2V.findAnimationMoment(number, 60))};"
    case = page_probe.make_case(template="film_archive", data=contract.example["data"],
                                event_list=[(event["animation"], {"action": event["action"], "targets": event["targets"]}) for event in event_list[:2]],
                                script=script, resolution=page_probe.WIDE)
    moments = page_probe.probe([case])[0]["moments"]
    harness.check("the portrait's animation is shown at its end", moments[0] == 60, str(moments))
    harness.check("the can's animation is shown once its photo has risen", 2.6 <= moments[1] < 60, str(moments))


def test_a_wide_frame_shows_the_shelf_across_the_whole_frame_not_as_a_tall_column_defect():
    # Defect: the shelf is a tall page of 1080 x 1920; in a wide video it was shrunk to the frame's height and stood as a column
    # 607 pixels wide in the middle of a black frame (constitution rule 4), in a long actor video's closing scene.
    # Fix: in a wide frame the page is as wide as the frame, and its camera frames a row of cans to span most of the width.
    result = _read_wide_page(time=2.9)
    harness.check("the page reads in a wide frame", isinstance(result, dict) and "design" in result, str(result))
    design = result["design"]
    harness.check("the shelf's page reaches the frame's left and right edges",
                  design["left"] <= EDGE_PX and design["right"] >= result["width"] - EDGE_PX, str(design))
    row_left = min(can["left"] for can in result["cans"])
    row_right = max(can["right"] for can in result["cans"])
    harness.check("a row of three cans spans most of the frame's width",
                  row_right - row_left >= ROW_WIDTH_SHARE * result["width"], f"{row_left:.0f} to {row_right:.0f} of {result['width']}")
    harness.check("the row stands inside the frame", row_left >= -EDGE_PX and row_right <= result["width"] + EDGE_PX,
                  f"{row_left:.0f} to {row_right:.0f}")
    harness.check("the cans stand inside the frame's height",
                  all(can["top"] >= -EDGE_PX and can["bottom"] <= result["height"] + EDGE_PX for can in result["cans"]), str(result["cans"]))
