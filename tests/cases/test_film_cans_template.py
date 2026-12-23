"""Checks the film cans page (`film_cans`): the open photo is picked as its can's, and a can needs no year."""

from support import harness
from support import page_probe

PHOTO = "sample:example-photo.jpg"
MARK_SCRIPT = """
const middle = (element) => { const box = element.getBoundingClientRect(); return [box.left + box.width / 2, box.top + box.height / 3]; };
const photo = document.querySelector('[data-field-text="cans.0.src"]');
const [x, y] = photo ? middle(photo) : [0, 0];
return {hasPhoto: photo !== null, top: document.elementFromPoint(x, y)?.closest("[data-field]")?.getAttribute("data-field-text") ?? "",
        words: document.body.innerText};
"""


def _read_open_can(can_list: list[dict]) -> dict | None:
    """Open the first of `can_list` in a tall frame, and give me what lies on top in the middle of its photo and the words drawn."""

    case = page_probe.make_case(template="film_cans", data={"cans": can_list}, event_list=[(1, {"action": "open", "targets": [can_list[0]["id"]]})],
                                script=MARK_SCRIPT, resolution=page_probe.TALL)

    return page_probe.probe([case])[0]


def test_the_open_photo_is_picked_as_its_cans_and_never_a_can_behind_it_defect():
    # Defect: a click on the open photo picked a can hidden behind it, or nothing. Fix: the photo carries its can's mark and lies on top.
    can_list = [{"id": f"can{number}", "role": f"Role {number}", "year": str(1960 + number), "src": PHOTO} for number in range(4)]
    result = _read_open_can(can_list=can_list)
    harness.check("the open photo is marked", result["hasPhoto"], str(result))
    harness.check("the photo itself takes the click", result["top"] == "cans.0.src", str(result))


def test_a_can_with_no_year_is_drawn_without_one_defect():
    # Defect: a can needed a year, so a new one took its neighbour's. Fix: the year may be left out, and nothing stands in its place.
    can_list = [{"id": "first", "role": "The Captain", "src": PHOTO}, {"id": "second", "role": "The Queen", "year": "1971", "src": PHOTO}]
    result = _read_open_can(can_list=can_list)
    harness.check("the page draws a can with no year", isinstance(result, dict) and result["hasPhoto"], str(result))
    harness.check("no word stands for the missing year", isinstance(result, dict) and "undefined" not in result["words"], str(result))
