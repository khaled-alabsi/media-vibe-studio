"""The score screen is whole when its animation ends, each value can be picked and typed on the picture, and a player's column comes and goes
with the player."""

from support import harness
from support.page_probe import WIDE, make_case, probe

PLAYERS = [{"id": f"p{at}", "name": name} for at, name in enumerate(("Ana", "Ben", "Cleo", "Dan"))]
ROWS = [{"id": f"r{at}", "label": f"Round {at + 1}", "values": [{"text": f"{at + place} / 10", "fill": 0.4} for place in range(4)]} for at in range(5)]
DATA = {"players": PLAYERS, "rows": ROWS}
EVERYTHING = [player["id"] for player in PLAYERS] + [row["id"] for row in ROWS]
READ_SCRIPT = """
  const boxList = [...document.querySelectorAll(".ss-box")];
  const cellList = boxList.filter((box) => box.querySelector(".ss-value"));
  return {faded: boxList.filter((box) => Number(getComputedStyle(box).opacity) < 0.99).map((box) => box.textContent),
          columns: [0, 1, 2, 3].map((place) => cellList.filter((_, at) => at % 4 === place).map((cell) => Number(getComputedStyle(cell).opacity))),
          marks: cellList.slice(0, 5).map((cell) => [cell.getAttribute("data-field"), cell.getAttribute("data-field-text")])};
"""


def test_a_full_screen_is_whole_when_its_animation_ends_defect():
    # Defect: with 4 players and 5 rows the last values were still faded or missing when the only animation of the scene ended.
    # Fix: the time of a row holds the coming in of all of its values.
    found = probe([make_case("score_screen", DATA, [(1, {"action": "show", "targets": EVERYTHING})], READ_SCRIPT, time=2.98, resolution=WIDE)])[0]
    harness.check("every name, label and value is there at the animation's end", found["faded"] == [], str(found["faded"]))


def test_each_value_carries_its_own_box_defect():
    # Defect: a double-click on a value of "-" named no box, since every new row starts with the same "-" for each player.
    # Fix: each value is marked with its own place in the data.
    found = probe([make_case("score_screen", DATA, [(1, {"action": "show", "targets": EVERYTHING})], READ_SCRIPT, resolution=WIDE)])[0]
    wanted = [[f"rows.0.values.{place}", f"rows.0.values.{place}.text"] for place in range(4)] + [["rows.1.values.0", "rows.1.values.0.text"]]
    harness.check("the values of a row are marked one by one", found["marks"] == wanted, str(found["marks"]))


def test_a_player_that_is_not_shown_takes_the_column_along_defect():
    # Defect: "Show it" taken from a player left the player's values and the BEST tag in a column with no name.
    # Fix: a value comes in with its row, never before its player.
    without_cleo = [name for name in EVERYTHING if name != "p2"]
    cases = [make_case("score_screen", DATA, event_list, READ_SCRIPT, time=time, resolution=WIDE)
             for event_list, time in (([(1, {"action": "show", "targets": without_cleo})], 8.7),
                                      ([(1, {"action": "show", "targets": without_cleo}), (2, {"action": "show", "targets": ["p2"]})], 2.98),
                                      ([(1, {"action": "show", "targets": without_cleo}), (2, {"action": "show", "targets": ["p2"]})], 8.7),
                                      ([(1, {"action": "show", "targets": [row["id"] for row in ROWS]})], 8.7))]
    never, before, after, no_players = probe(cases)
    harness.check("the column of a player that never comes stays away", never["columns"][2] == [0] * 5 and never["columns"][1] == [1] * 5, str(never["columns"]))
    harness.check("the column waits for a player that comes later", before["columns"][2] == [0] * 5, str(before["columns"]))
    harness.check("and stands once the player is there", after["columns"][2] == [1] * 5, str(after["columns"]))
    harness.check("a scene that shows no player at all keeps its values", no_players["columns"][2] == [1] * 5, str(no_players["columns"]))
