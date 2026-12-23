"""How the pages of `sankey`, `funnel`, `racing_bars`, `stage_bar` and `set_take` draw and mark their things, so each is typed, pulled and read on the
picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

BUDGET = {"nodes": [{"id": "pay", "name": "Salary"}, {"id": "rent", "name": "Rent"}, {"id": "food", "name": "Food"}],
          "links": [{"from": "pay", "to": "rent", "value": 1200}, {"from": "pay", "to": "food", "value": 500}], "unit": "EUR"}
LONG_SONG = "Somewhere Over the Northern Lights"                    # 34 of the 36 letters the box takes
LONG_NAME = "Wilhelmina Vanderbilt-Oyelaran"                        # 30 of 30
MARKS = """
  const markOf = (element) => element && [element.closest("[data-field]")?.dataset.field ?? "", element.closest("[data-field]")?.dataset.fieldText ?? ""];
  const boxOf = (element) => { const {left, top, right, bottom, width, height} = element.getBoundingClientRect(); return {left, top, right, bottom, width, height}; };
"""


@lru_cache(maxsize=None)
def _write_photo(name: str) -> str:
    """Give me the path of a plain photo called `name`, wider than a tall frame, so it can move sideways in it."""

    path = Path(tempfile.mkdtemp()) / f"{name}.png"
    Image.new(mode="RGB", size=(1920, 1920), color=(120, 90, 160)).save(path)

    return str(path)


def _make_singer(song: str = "Summer Rain", name: str = "Ada Example", genre: str = "rock", shots: tuple[str, ...] = ("one", "two")) -> dict:
    """Give me a singer's opening with one stage photo for each name of `shots`."""

    shot_list = [{"src": _write_photo(shot), "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}} for shot in shots]

    return {"src": _write_photo("portrait"), "face": {"x": 0.4, "y": 0.1, "w": 0.2, "h": 0.2}, "genre": genre, "kicker": "Known for", "song": song, "name": name, "shots": shot_list}


SING = [(1, {"action": "bar"}), (1, {"action": "print", "targets": ["song"]}), (2, {"action": "print", "targets": ["name"]})]


def test_the_amount_of_a_box_is_typed_into_its_flow_defect():
    # Defect: "500 EUR" under Food could not be typed, and nothing said why. Fix: it is the box of the one flow that reaches Food; a sum says it is one.
    script = MARKS + """
      const values = [...document.querySelectorAll(".node-value")];
      return {marks: values.map(markOf), note: values[0].dataset.typingNote ?? ""};
    """
    [found] = probe([make_case("sankey", BUDGET, [(1, {"action": "show"})], script)])
    harness.check("the amounts of Rent and Food are their flows", found["marks"][1:] == [["nodes.1", "links.0.value"], ["nodes.2", "links.1.value"]], str(found["marks"]))
    harness.check("the sum says what it is", "sum of the flows of “Salary”" in found["note"], found["note"])


def test_every_flow_is_full_when_its_animation_ends_defect():
    # Defect: six flows one after another took longer than their animation, so the last ones stayed half drawn. Fix: they fill as much quicker.
    chain = {"nodes": [{"id": f"n{place}", "name": f"Step {place}"} for place in range(7)],
             "links": [{"from": f"n{place}", "to": f"n{place + 1}", "value": 90 - place} for place in range(6)]}
    script = "return [...document.querySelectorAll('path[data-field]')].map((path) => parseFloat(getComputedStyle(path).strokeDashoffset));"
    [found] = probe([make_case("sankey", chain, [(1, {"action": "show"}), (2, {"action": "flow"})], script, time=5.98)])
    harness.check("no flow has a part missing", found is not None and max(found) < 1, str(found))


def test_the_widest_level_of_a_funnel_stays_in_the_frame_defect():
    # Defect: a level larger than the first one ran out at both sides of the frame. Fix: the largest number is as wide as the shape.
    levels = {"shape": "funnel", "levels": [{"id": "a", "name": "Seen", "value": 1000}, {"id": "b", "name": "Bought", "value": 5000}]}
    script = MARKS + "return [...document.querySelectorAll('polygon')].map(boxOf);"
    for frame, found in zip((WIDE, TALL), probe([make_case("funnel", levels, [(1, {"action": "show"})], script, resolution=frame) for frame in (WIDE, TALL)])):
        harness.check(f"every level is inside a {frame[0]} px wide frame", all(box["left"] >= 0 and box["right"] <= frame[0] for box in found), str(found))


def test_the_year_of_a_race_is_a_thing_of_the_picture_and_few_bars_are_large_defect():
    # Defect: the year could not be typed, two bars stood small in a corner of a wide frame, and in a tall one small words stood at huge bars.
    # Fix: the year shown is marked with its period; few rows are drawn larger, their words with them.
    race = {"items": [{"id": "a", "name": "Apples"}, {"id": "b", "name": "Bananas"}],
            "periods": [{"label": 2000, "values": {"a": 5, "b": 3}}, {"label": 2020, "values": {"a": 4, "b": 9}}]}
    many = {"items": [{"id": f"i{place}", "name": f"Thing {place}"} for place in range(8)],
            "periods": [{"label": label, "values": {f"i{place}": place + 1 for place in range(8)}} for label in (1, 2)]}
    script = MARKS + """
      const fontOf = (name) => parseFloat(getComputedStyle(document.querySelector(name)).fontSize);
      return {year: markOf(document.querySelector(".period")), bar: document.querySelector(".row-bar").offsetHeight, name: fontOf(".row-name"), value: fontOf(".row-value"),
              boxes: [...document.querySelectorAll(".row-name, .row-value")].map(boxOf)};
    """
    events = [(1, {"action": "show"}), (2, {"action": "play"})]
    before, after, tall, full = probe([make_case("racing_bars", race, events, script, time=2), make_case("racing_bars", race, events, script),
                                       make_case("racing_bars", race, events, script, resolution=TALL), make_case("racing_bars", many, events, script)])
    harness.check("the year is its period's, before and after the race", [before["year"], after["year"]] == [["periods.0", "periods.0.label"], ["periods.1", "periods.1.label"]],
                  str([before["year"], after["year"]]))
    harness.check("two bars of a wide frame are thick, with large words", after["bar"] >= 90 and after["name"] >= 48 and after["value"] >= 44, str(after))
    harness.check("eight bars keep their size", full["bar"] == 52 and full["name"] == 32, str(full))
    harness.check("a tall frame's few rows have large words", tall["name"] >= 72 and tall["value"] >= 72, str(tall))
    for frame, found in ((WIDE, after), (TALL, tall), (WIDE, full)):
        harness.check(f"no word leaves a {frame[0]} px wide frame", all(box["left"] >= 0 and box["right"] <= frame[0] for box in found["boxes"]), str(found["boxes"]))


def test_a_long_song_and_name_stay_in_the_singers_bar_defect():
    # Defect: 34 letters of a song crossed the bar's upper line and the name fell under it. Fix: the words are written smaller until all of them fit.
    script = MARKS + """
      const bar = boxOf(document.getElementById("bar"));
      const range = (id) => { const found = document.createRange(); found.selectNodeContents(document.getElementById(id)); return boxOf(found); };
      return {bar, lines: ["kicker", "song", "name"].map(range), song: markOf(document.getElementById("song")), ground: document.getElementById("bar").dataset.fieldText ?? "",
              least: Math.min(...["song", "name"].map((id) => parseFloat(getComputedStyle(document.getElementById(id)).fontSize)))};
    """
    genre_list = ["rock", "metal", "pop", "soul", "country", "hiphop"]
    case_list = [make_case("stage_bar", _make_singer(song, name, genre), SING, script, resolution=TALL)
                 for genre in genre_list for song, name in ((LONG_SONG, LONG_NAME), ("Wolfeschlegelsteinhausen", "Wolfeschlegelstein"))]
    for number, found in enumerate(probe(case_list)):
        bar = found["bar"]
        is_inside = all(line["top"] >= bar["top"] + 8 and line["bottom"] <= bar["bottom"] and line["right"] <= TALL[0] - 100 for line in found["lines"])
        harness.check(f"every line is in the bar ({genre_list[number // 2]}, {number % 2})", is_inside, str(found))
        harness.check(f"the song is still read ({genre_list[number // 2]}, {number % 2})", found["least"] >= 24, str(found["least"]))
        harness.check("only the song's own words are marked as its text", found["song"] == ["song", "song"] and found["ground"] == "", str([found["song"], found["ground"]]))


def test_each_stage_photo_has_its_second_and_the_portrait_is_named_there_defect():
    # Defect: a stage photo opened in the form was not shown, and the portrait was taken for one without a word. Fix: the page names each photo's second and says so.
    script = """
      const seen = [];
      for (const moment of window.D2V.listFieldMoments().filter(({field}) => field.startsWith("shots."))) {
        await window.D2V.seek(moment.time);
        seen.push([moment.field, document.getElementById("window").dataset.field]);
      }
      return {seen, notes: window.D2V.listNotes()};
    """
    found, same = probe([make_case("stage_bar", _make_singer(), SING, script, resolution=TALL),
                         make_case("stage_bar", _make_singer(shots=("one", "portrait")), SING, script, resolution=TALL)])
    harness.check("each photo is in the window at its second", {field for field, _ in found["seen"]} == {"shots.0", "shots.1"} and all(field == shown for field, shown in found["seen"]), str(found))
    harness.check("the portrait in the window is said", found["notes"] == [] and any("portrait" in note for note in same["notes"]), str([found["notes"], same["notes"]]))


def test_the_photo_of_an_opening_is_pulled_sideways_defect():
    # Defect: a person at the side of a photo could be brought into the frame only by numbers of the form. Fix: the photo is pulled to the side.
    script = "return {left: window.D2V.readDrag('src', {dx: -80, dy: 0, x: 400, y: 300}), down: window.D2V.readDrag('src', {dx: 0, dy: 90, x: 500, y: 400})};"
    take = {"src": _write_photo("portrait"), "face": {"x": 0.4, "y": 0.1, "w": 0.2, "h": 0.2}, "rows": [{"id": "name", "text": "Ada Example"}]}
    for tool, found in zip(("stage_bar", "set_take"), probe([make_case("stage_bar", _make_singer(), SING, script, resolution=TALL),
                                                             make_case("set_take", take, [(1, {"action": "slate"})], script, resolution=TALL)])):
        harness.check(f"a pull to the left shows more of the right side ({tool})", (found["left"] or {}).get("face.x", 0) > 0.4, str(found["left"]))
        harness.check(f"a pull down says what the photo can do ({tool})", list(found["down"] or {}) == ["note"], str(found["down"]))


def test_a_large_row_of_the_clapperboard_is_larger_and_its_stripes_belong_to_it_defect():
    # Defect: a long text had the same small letters with "A large row" on and off, and a click on the stripes picked the photo behind them.
    # Fix: a large row's label stands over its words, which take the whole width; the stripes pick the first row.
    script = MARKS + """
      return {ink: parseFloat(getComputedStyle(document.querySelector(".ink")).fontSize), sticks: [...document.querySelectorAll(".stick")].map(markOf),
              words: boxOf(document.querySelector(".ink")), board: boxOf(document.getElementById("board"))};
    """
    text = "the captain of a very slow old ship"[:33]
    data_list = [{"src": _write_photo("portrait"), "face": {"x": 0.4, "y": 0.1, "w": 0.2, "h": 0.2}, "rows": [{"id": "role", "label": "Known as", "text": text, "big": big}]} for big in (False, True)]
    small, large = probe([make_case("set_take", data, [(1, {"action": "slate"}), (1, {"action": "write", "targets": ["role"]})], script, resolution=TALL) for data in data_list])
    harness.check("the large row's words are at least a fifth larger", large["ink"] >= 1.2 * small["ink"], str([small["ink"], large["ink"]]))
    harness.check("they stay on the board", large["words"]["right"] <= large["board"]["right"] and large["words"]["left"] >= large["board"]["left"], str(large))
    harness.check("both stripes belong to the first row", large["sticks"] == [["rows.0", "rows.0.text"]] * 2, str(large["sticks"]))
