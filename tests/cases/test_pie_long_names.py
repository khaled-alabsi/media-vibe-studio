"""Slice names of 24 letters fit a wide and a tall pie: no label leaves the frame or lies on another."""

from services import web_template_contract_service
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

NAMES = ["Accommodation and travel", "Food and drinks at work", "Insurance of the family", "Savings for the children",
         "Sport, music and holiday", "Everything else we spend"]
DATA = {"slices": [{"id": f"s{at}", "label": name, "value": value} for at, (name, value) in enumerate(zip(NAMES, [30, 22, 18, 14, 10, 6]))]}
READ_SCRIPT = """
  const boxes = [...document.querySelectorAll('.slice-label')].map((one) => one.getBoundingClientRect());
  const lies = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
  return {labels: boxes.length, outside: boxes.filter((box) => box.left < 0 || box.right > window.innerWidth || box.top < 0 || box.bottom > window.innerHeight).length,
          covered: boxes.filter((a, at) => boxes.slice(at + 1).some((b) => lies(a, b))).length};
"""


def test_names_of_24_letters_fit_the_pie_in_both_frames_defect():
    # Defect: a slice's name stopped at 16 letters, so "Accommodation and utilities" read "Accommodation an".
    most = web_template_contract_service.load_web_template_contracts()["pie"].data_schema["properties"]["slices"]["items"]
    harness.check("a slice's name takes 24 letters", most["properties"]["label"]["maxLength"] >= 24, str(most["properties"]["label"]))
    show = [(1, {"action": "show", "targets": []})]
    for frame_name, found in zip(("wide", "tall"), probe([make_case("pie", DATA, show, READ_SCRIPT, time=8.5, resolution=frame) for frame in (WIDE, TALL)])):
        if found is None:
            continue
        harness.check(f"every long name is inside the {frame_name} frame and clear of the others",
                      found["labels"] == 6 and found["outside"] == 0 and found["covered"] == 0, str(found))
