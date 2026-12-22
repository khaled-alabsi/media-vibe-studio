"""The `board_path` page: no name and no piece lies on the road's stops or on each other, with six stops too. Set `D2V_PAGES_UNDER_TEST` to a copy
of the pages as they were to see the tests fail on them."""

from support import harness
from support.page_probe import make_case, probe

STOPS = [{"id": f"s{number}", "label": label, "note": "a note under it"} for number, label in
         enumerate(["Read the task", "Find the files", "Write a change", "Run the tests", "Fix what fails", "Send it off"], start=1)]
PIECES = [{"id": f"p{number}", "name": name} for number, name in enumerate(["Ada", "Milo", "Zoe"], start=1)]
SHOW = (1, {"action": "show"})
WALK_START, WALK_SECONDS = 3, 1     # every piece walks to the second stop in animation 2 (it begins at second 3 of the probe's scene)
WALK = [(2, {"action": "move", "targets": [piece["id"], "s2"], "seconds": WALK_SECONDS, "at": 0}) for piece in PIECES]
ROAD_HALF_PX = 32                   # half of the road's width in the page
# how far each name's words are from the middle of the road at the least, the words that overlap each other, and the pieces' boxes
SCRIPT = """
  const road = [...document.querySelectorAll("path")].find((path) => path.getAttribute("stroke") === "#60a5fa");
  const length = road.getTotalLength();
  const spotList = Array.from({length: 600}, (_, at) => road.getPointAtLength(length * at / 599));
  const boxOf = (element) => { const {left, top, right, bottom} = element.getBoundingClientRect(); return {left, top, right, bottom}; };
  const wordList = [...document.querySelectorAll(".bp-label .name, .bp-note")].flatMap((element) => {
    const range = document.createRange();
    range.selectNodeContents(element);
    return element.textContent === "" ? [] : [{text: element.textContent, ...boxOf(range)}];
  });
  const awayFrom = (box, spot) => Math.hypot(Math.max(box.left - spot.x, 0, spot.x - box.right), Math.max(box.top - spot.y, 0, spot.y - box.bottom));
  const pieceList = [...document.querySelectorAll(".bp-piece")].map((element) => ({text: element.textContent, ...boxOf(element)}));
  const meet = (one, other) => one !== other && one.left < other.right - 1 && other.left < one.right - 1 && one.top < other.bottom - 1 && other.top < one.bottom - 1;
  const thingList = [...wordList, ...pieceList];
  return {nearest: Math.min(...wordList.map((box) => Math.min(...spotList.map((spot) => awayFrom(box, spot))))),
          meeting: thingList.flatMap((one, at) => thingList.slice(at + 1).filter((other) => meet(one, other)).map((other) => `${one.text} / ${other.text}`)),
          highest: Math.min(...thingList.map((box) => box.top)), lowest: Math.max(...thingList.map((box) => box.bottom))};
"""


def test_no_name_lies_on_the_road_with_six_stops_defect():
    # Defect: the name of an upper stop stood under it, where the road comes down, so with six stops the road ran through the words.
    # Three pieces on one stop covered each other's edges too. Fix: an upper stop has its name above it and its pieces under it, one clear of the next.
    data = {"stops": STOPS, "pieces": PIECES}
    moment_list = [("at the first stop", WALK_START - 0.2), ("half way", WALK_START + WALK_SECONDS / 2), ("at an upper stop", WALK_START + WALK_SECONDS + 1)]
    case_list = [make_case("board_path", data, [SHOW, *WALK], SCRIPT, time=moment) for _, moment in moment_list]
    for (moment_name, _), found in zip(moment_list, probe(case_list)):
        if found:
            harness.check(f"no name lies on the road, the pieces {moment_name}", found["nearest"] > ROAD_HALF_PX, f"{found['nearest']:.0f} px from its middle")
            harness.check(f"no name and no piece lie on each other, the pieces {moment_name}", found["meeting"] == [], str(found["meeting"]))
            harness.check(f"everything stays on the screen, the pieces {moment_name}", found["highest"] >= 0 and found["lowest"] <= 1080, str(found))
