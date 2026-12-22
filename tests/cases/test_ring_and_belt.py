"""The `cycle` and `conveyor` pages in the studio: each word and each part a person points at is marked with its own place, long
names stay in their boxes, a queue stays on the belt, and the ring's marker is seen wherever it stands. Set
`D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import CROSS, TALL, WIDE, make_case, probe, rgb

FRAMES = (("wide", WIDE), ("tall", TALL))
RING = {"stages": [{"id": "plan", "name": "Plan", "note": "two days"}, {"id": "do", "name": "Do"}, {"id": "check", "name": "Check"}, {"id": "act", "name": "Act"}],
        "centre": "Improve a little each lap"}
LONG_RING = {"stages": [{"id": f"s{number}", "name": "Implementation", "note": "with a review by two"} for number in range(1, 7)]}
RING_EVENTS = [(1, {"action": "show"}), (2, {"action": "start", "targets": ["plan"]}), (3, {"action": "advance", "targets": [3]})]
LINE = {"stations": [{"id": "build", "label": "Build", "seconds": 0.2}, {"id": "test", "label": "Test", "seconds": 5}], "item_every": 0.2, "item_count": 30,
        "item_label": "orders", "done_label": "shipped"}
LONG_LINE = {"stations": [{"id": f"s{number}", "label": label, "seconds": 1, "time_label": "about three days"}
                          for number, label in enumerate(("Quality inspection", "Fermentation", "Packaging machines", "Customer deliveries"[:18], "Test"), start=1)]}
LINE_EVENTS = [(1, {"action": "start"})]

MARKS_SCRIPT = """
  const marks = {};
  for (const element of document.querySelectorAll("[data-field]")) {
    const field = element.getAttribute("data-field-text") || element.getAttribute("data-field");
    marks[field] = marks[field] ?? element.textContent;
  }
  return marks;
"""
SPILL_SCRIPT = """
  const spills = [];
  for (const [boxSelector, wordSelector] of %s) {
    const boxList = [...document.querySelectorAll(boxSelector)].map((element) => element.getBoundingClientRect());
    for (const word of document.querySelectorAll(wordSelector)) {
      if (!word.textContent) { continue; }
      const range = document.createRange();
      range.selectNodeContents(word);
      const place = range.getBoundingClientRect();
      const isHeld = boxList.some((box) => place.left >= box.left && place.right <= box.right && place.top >= box.top && place.bottom <= box.bottom);
      if (!isHeld) { spills.push(word.textContent); }
    }
  }
  return {spills, notePx: parseFloat(getComputedStyle(document.querySelector(".stage-note") || document.body).fontSize)};
"""
RING_WORDS = '[[".stage", ".stage-name, .stage-note"]]'
LINE_WORDS = '[["svg > rect[rx=\\"18\\"]", ".station-label .name, .station-label .station-time"]]'
QUEUE_SCRIPT = """
  const [firstBox, secondBox] = [...document.querySelectorAll('svg > rect[rx="18"]')].map((box) => box.getBoundingClientRect());
  const itemList = [...document.querySelectorAll('svg > rect[rx="8"]')].filter((item) => item.getAttribute("opacity") !== "0").map((item) => item.getBoundingClientRect());
  const middleOf = (box) => (innerWidth < innerHeight ? box.top + box.height / 2 : box.left + box.width / 2);
  const placeList = itemList.map(middleOf).sort((a, b) => a - b);
  const gapList = placeList.slice(1).map((place, index) => place - placeList[index]);
  const more = [...document.querySelectorAll(".queue-more")].filter((element) => getComputedStyle(element).visibility !== "hidden").map((element) => element.textContent);
  return {shown: placeList.length, least: Math.min(...gapList), first: placeList[0], station: middleOf(firstBox), more};
"""
TOKEN_SCRIPT = """
  const token = document.querySelector("#ring circle");
  const boxList = [...document.querySelectorAll(".stage")];
  const placeList = [];
  let hidden = 0;
  for (let time = 3.5; time < 9; time += 1 / 30) {
    await window.D2V.seek(time);
    const drawn = token.getBoundingClientRect();          // on the screen: the page may be drawn smaller to fit
    const x = drawn.left + drawn.width / 2;
    const y = drawn.top + drawn.height / 2;
    const isUnder = boxList.some((box) => { const place = box.getBoundingClientRect(); return x > place.left && x < place.right && y > place.top && y < place.bottom; });
    hidden += isUnder ? 1 : 0;
    placeList.push([x, y]);
  }
  const jump = Math.max(...placeList.slice(1).map(([x, y], index) => Math.hypot(x - placeList[index][0], y - placeList[index][1])));
  return {hidden, jump, first: placeList[0], last: placeList.at(-1)};
"""
ARROWS_SCRIPT = """
  const arrowList = [...document.querySelectorAll("#ring > path")];
  const startOf = {};
  for (let time = 0; time < 3; time += 0.05) {
    await window.D2V.seek(time);
    arrowList.forEach((arrow, index) => {
      if (startOf[index] === undefined && Number(getComputedStyle(arrow).opacity) > 0) { startOf[index] = time; }
    });
  }
  return arrowList.map((_, index) => startOf[index]);
"""


def test_each_word_and_part_of_the_line_has_its_own_place_defect():
    # Defect: the items and the belt were marked nowhere, and the counter's whole line was the box "Word for finished items", so a double-click on
    # "orders" typed over "shipped". Fix: each word, the number of items and the belt are marked on their own.
    for (frame_name, _), marks in zip(FRAMES, probe([make_case("conveyor", LINE, LINE_EVENTS, MARKS_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        read = {field: marks.get(field) for field in ("item_label", "done_label")}
        harness.check(f"the counter's words are marked each on its own, {frame_name} frame", read == {"item_label": "orders", "done_label": "shipped"}, str(read))
        harness.check(f"the items and the belt are marked, {frame_name} frame", {"item_count", "item_every"} <= set(marks), str(sorted(marks)))


def test_the_middle_words_and_a_note_of_the_ring_are_marked_defect():
    # Defect: a double-click on the words in the middle said they cannot be typed, and one on a note opened the stage's name.
    for (frame_name, _), marks in zip(FRAMES, probe([make_case("cycle", RING, RING_EVENTS, MARKS_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        read = {field: marks.get(field) for field in ("centre", "stages.0.note")}
        harness.check(f"the middle's words and the note have their own places, {frame_name} frame",
                      read == {"centre": "Improve a little each lap", "stages.0.note": "two days"}, str(read))


def test_long_names_stay_inside_their_boxes_defect():
    # Defect: a station's name took 12 letters and still ran past its box, and a note stood 21 px high. Fix: a name goes on in a second line, a long
    # word is written smaller, and a note is 28 px.
    cases = [(f"{tool}, {frame_name} frame", make_case(tool, data, event_list, SPILL_SCRIPT % words, resolution=frame))
             for tool, data, event_list, words in (("conveyor", LONG_LINE, LINE_EVENTS, LINE_WORDS), ("cycle", LONG_RING, RING_EVENTS[:1], RING_WORDS))
             for frame_name, frame in FRAMES]
    page_cases = [case for _, case in cases]
    for (name, _), found in zip(cases, probe(page_cases)):
        harness.check(f"no name or note runs past its box: {name}", found["spills"] == [], str(found["spills"]))
    note = probe([make_case("cycle", RING, RING_EVENTS, SPILL_SCRIPT % RING_WORDS)])[0]
    harness.check("a note is 28 px high in a wide frame", note["notePx"] == 28, str(note["notePx"]))


def test_a_long_queue_stays_on_the_belt_with_the_number_of_the_rest_defect():
    # Defect: a long queue was drawn through the station before it and off the screen. Fix: the places up to the station before hold items, and the rest is a number.
    for (frame_name, _), found in zip(FRAMES, probe([make_case("conveyor", LINE, LINE_EVENTS, QUEUE_SCRIPT, resolution=frame) for _, frame in FRAMES])):
        harness.check(f"no two items stand on each other, {frame_name} frame", found["least"] > 70, str(found))
        harness.check(f"no waiting item stands before the first station, {frame_name} frame", found["first"] >= found["station"] - 1, str(found))
        harness.check(f"the items that do not fit are a number, {frame_name} frame", len(found["more"]) == 1 and found["more"][0].startswith("+"), str(found["more"]))
        if found["more"]:
            harness.check(f"no item is lost, {frame_name} frame", found["shown"] + int(found["more"][0][1:]) >= 28, str(found))


def test_the_ring_marker_is_seen_at_every_moment_defect():
    # Defect: the marker lay under the stage's box wherever it rested, so it was seen only on its way. Fix: it goes round the outer edge of each box.
    eight = {"stages": [{"id": f"s{number}", "name": f"Step {number}", "note": "a short note"} for number in range(1, 9)]}
    events = [(1, {"action": "show"}), (2, {"action": "start", "targets": ["plan"]}), (3, {"action": "spin", "targets": [1]})]
    eight_events = [(1, {"action": "show"}), (2, {"action": "start", "targets": ["s1"]}), (3, {"action": "spin", "targets": [1]})]
    cases = [(f"{len(data['stages'])} stages, {frame_name} frame", make_case("cycle", data, event_list, TOKEN_SCRIPT, resolution=frame))
             for data, event_list in ((RING, events), (eight, eight_events)) for frame_name, frame in FRAMES]
    page_cases = [case for _, case in cases]
    for (name, _), found in zip(cases, probe(page_cases)):
        harness.check(f"the marker never lies under a box: {name}", found["hidden"] == 0, str(found))
        harness.check(f"the marker moves without a jump: {name}", 0 < found["jump"] < 200, str(found))


def test_the_words_in_the_middle_stay_between_the_arrows_defect():
    # Defect: in a tall frame the words in the middle were as wide as the boxes' outer edges, so the arrows at both sides ran through them.
    script = """
      const range = document.createRange();
      range.selectNodeContents(document.querySelector(".centre"));
      const words = range.getBoundingClientRect();
      let crossed = 0;
      for (const arrow of document.querySelectorAll("#ring > path")) {
        const toScreen = arrow.getScreenCTM();
        for (let at = 0; at <= arrow.getTotalLength(); at += 5) {
          const point = arrow.getPointAtLength(at).matrixTransform(toScreen);
          crossed += point.x > words.left - 8 && point.x < words.right + 8 && point.y > words.top && point.y < words.bottom ? 1 : 0;
        }
      }
      return crossed;
    """
    longest = {**RING, "centre": "Improve a little with each lap you ride"}
    for (frame_name, _), crossed in zip(FRAMES, probe([make_case("cycle", longest, RING_EVENTS, script, resolution=frame) for _, frame in FRAMES])):
        harness.check(f"no arrow runs through the words, {frame_name} frame", crossed == 0, str(crossed))


def test_the_arrow_back_to_the_first_stage_comes_last_defect():
    # Defect: the first arrow drawn was the one from the last stage, which was not on the picture yet.
    starts = probe([make_case("cycle", RING, RING_EVENTS, ARROWS_SCRIPT)])[0]
    harness.check("the arrows come in the order of the stages, the closing one last", None not in starts and starts == sorted(starts) and len(set(starts)) == 4, str(starts))


def test_a_stage_takes_a_colour_of_its_own():
    coloured = {**RING, "stages": [{**RING["stages"][0], "style": "#ff8800"}, {**RING["stages"][1], "style": "danger"}, *RING["stages"][2:]]}
    script = "return [...document.querySelectorAll('.stage')].map((box) => getComputedStyle(box).borderTopColor);"
    colours = probe([make_case("cycle", coloured, RING_EVENTS[:1], script)])[0]
    harness.check("a stage's border has the colour given", colours[0] == "rgb(255, 136, 0)", str(colours))
    harness.check("a named colour is the look's own", colours[1] not in (colours[2], "rgb(255, 136, 0)"), f"{colours}, the look's red is {rgb(CROSS)}")
