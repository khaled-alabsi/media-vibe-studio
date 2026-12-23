"""The `globe` template: the four faults a reviewer found on a tall scene of a trip London, Korea, home (the globe turned back
to Europe and left the Korea pin on the rim, the return home drew a second pin on London and an arc through its name, every
place was written on the globe and again in a list under it, and the globe filled only half the tall frame), and the three
that a second reviewer found after that (the whole globe stood 44% of the frame's height, the globe stood still, the two
arcs looked alike and a name sat on the rim), and the one a third look found (the roll that stacked London over Korea turned
the world about 90 degrees, so Europe and Asia could not be recognised), each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene, seeks through it, and reads what
the page drew. It starts a real browser, so a unit run lists these cases as integration cases and stops them. Set
`D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against the page as it was
before the fix, to see each defect case fail first."""

import functools
import json
import math
import re

from support import harness
from support import page_probe

import config

def test_a_pull_of_the_globe_turns_its_start_and_an_arc_is_picked_defect():
    # Defect: a pull over the globe did nothing, its two start boxes stood for nothing on the picture, and a click on an arc picked nothing.
    # Fix: the globe is marked as its start and turns with the pull, which fills both boxes; an arc is marked as its own item. A tall
    # close-up, whose camera follows the trip, says so instead.
    script = """
      const arc = document.querySelector('path[data-field="arcs.0"]');
      const move = {dx: 200, dy: 60, x: 960, y: 600};
      const values = window.D2V.canDragField("start_lon") ? window.D2V.readDrag("start_lon", move) : "not pulled";
      const before = document.querySelector('g[data-field="start_lon"]')?.innerHTML;
      const isDrawn = values?.start_lon === undefined ? false : window.D2V.drawDrag("start_lon", values);
      const isTurned = before !== document.querySelector('g[data-field="start_lon"]')?.innerHTML;
      return {arcLength: arc ? arc.getTotalLength() : 0, values, isDrawn, isTurned, again: values?.start_lon === undefined ? values : window.D2V.readDrag("start_lon", move)};"""
    data = {"start_lon": 20, "start_lat": 30, "places": [{"id": "a", "label": "Here", "lon": 10, "lat": 40}, {"id": "b", "label": "There", "lon": 35, "lat": 52}],
            "arcs": [{"id": "trip", "from": "a", "to": "b"}]}
    events = [(1, {"action": "mark", "targets": ["a", "b"]}), (2, {"action": "arc", "targets": ["trip"]})]
    wide, close_up, whole = page_probe.probe([
        page_probe.make_case("globe", data, events, script, time=8.7, resolution=page_probe.WIDE),
        page_probe.make_case("globe", data, events, script, time=8.7, resolution=page_probe.TALL),
        page_probe.make_case("globe", {**data, "tall_view": "whole"}, events, script, time=8.7, resolution=page_probe.TALL)])
    for name, found in (("wide", wide), ("tall and whole", whole)):
        if not found:
            continue
        values = found["values"] if isinstance(found["values"], dict) else {}
        harness.check(f"{name}: the arc is marked", found["arcLength"] > 50, str(found))
        harness.check(f"{name}: a pull to the right and down turns the globe west and north, seen in the first animation",
                      values.get("start_lon", 99) < 5 and values.get("start_lat", 0) > 33 and values.get("show_animation") == 1, str(found))
        harness.check(f"{name}: the globe turns while it is pulled, and the answer stays the same", found["isDrawn"] and found["isTurned"]
                      and found["again"] == found["values"], str(found))
    if close_up:
        harness.check("a close-up says that its camera follows the trip", "note" in close_up["values"] and "start_lon" not in close_up["values"], str(close_up))


def test_a_tall_globe_shows_both_ends_of_a_trip_when_the_whole_globe_is_chosen_defect():
    # Defect: in a tall video Frankfurt and Tokyo were never seen together, and nothing in the form changed that. Fix: "What a tall
    # video shows" offers the whole globe, as wide as the content area, turned to keep every shown place in sight.
    example = json.loads((config.WEB_TEMPLATES_DIR / "globe.contract.json").read_text(encoding="utf-8"))["example"]
    events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
    found = page_probe.probe([page_probe.make_case("globe", {**example["data"], "tall_view": "whole"}, events, READ_EVERY_MOMENT, resolution=page_probe.TALL)])[0]
    if not found:
        return
    rest = _sample_at(found, HOME_SECOND)
    harness.check("both pins stand in the content area at the end", len(rest["pins"]) == 2
                  and all(CONTENT_LEFT <= x <= CONTENT_RIGHT and CONTENT_TOP <= y <= CONTENT_BOTTOM for x, y in rest["pins"]), str(rest["pins"]))
    harness.check("both names stand beside them, in no list", len(rest["labels"]) == 2 and rest["legend"] == [], str((rest["labels"], rest["legend"])))
    harness.check("the globe is as wide as the content area", abs(2 * found["sea"]["r"] - (CONTENT_RIGHT - CONTENT_LEFT)) < 2, str(found["sea"]))


MAX_PIN_SHARE_OF_RADIUS = 0.8               # a shown pin stands within this share of the way from the globe's centre to its rim (the rim is 1.0)
MIN_CLOSE_UP_WIDTHS = 1.4                     # a tall close-up is 1.4 to 1.85 frame widths wide (the owner asked for about 1.5 to 1.8)
MAX_CLOSE_UP_WIDTHS = 1.85
MAX_ROLL_DEGREES = 10                         # north stays up within this many degrees
MAX_NAME_FROM_PIN_PX = 60                     # a visible name's nearest edge is this near its pin (the first two rings of places are 20 and 52 px out; the third, 84, is too far)
MAX_NAME_JUMP_PX = 60                         # between two samples a name moves this much relative to its pin at most: it does not jump to another side
LONDON_SECOND, FLYING_OUT_SECOND, KOREA_SECOND, FLYING_BACK_SECOND, HOME_SECOND = 3.0, 4.75, 6.0, 7.75, 8.7   # the probe's scene: on London, mid outbound arc, on Korea, mid return arc, home again
MAX_SUBJECT_OFF_CENTRE_PX = 200               # the place the camera rests on stands this near the middle of the content area
MIN_FILLED_HEIGHT_SHARE = 2 / 3              # of the tall frame's height the globe covers at least this share
CONTENT_LEFT, CONTENT_RIGHT, CONTENT_TOP, CONTENT_BOTTOM = 120, 960, 340, 1500   # the tall frame's content area
MIN_STILL_GAP_SECONDS = 2.7                   # two stills this far apart differ
PIN_CLEAR_PX = 12                             # an arc's head stands further than this from the pin it lands on
MAX_HEAD_GAP_PX = 70                          # and nearer than this
TRIP_SECONDS = 8.7                            # the moment after every animation of the probe's scene has settled
SAMPLE_STEP_SECONDS = 0.1

TRIP_DATA = {"start_lon": 0, "start_lat": 45,
             "places": [{"id": "london", "label": "London", "lon": -0.13, "lat": 51.51},
                        {"id": "korea", "label": "Korea, 1952", "lon": 127.0, "lat": 37.9},
                        {"id": "home", "label": "Home, 1953", "lon": -0.13, "lat": 51.51}],
             "arcs": [{"id": "go", "from": "london", "to": "korea"}, {"id": "back", "from": "korea", "to": "home"}]}
TRIP_EVENTS = [(1, {"action": "mark", "targets": ["london"]}),
               (2, {"action": "turn", "targets": ["korea"]}), (2, {"action": "arc", "targets": ["go"]}), (2, {"action": "mark", "targets": ["korea"]}),
               (3, {"action": "turn", "targets": ["home"]}), (3, {"action": "arc", "targets": ["back"]}), (3, {"action": "mark", "targets": ["home"]})]

# six places a few degrees apart with the longest names the contract allows: no clear side for every name on the globe
CROWDED_DATA = {"start_lon": 2, "start_lat": 48,
                "places": [{"id": f"place{index}", "label": f"Place number {index:02d} abcd"[:18], "lon": 2 + 2.5 * (index % 3), "lat": 47 + 2.5 * (index // 3)}
                           for index in range(6)],
                "arcs": [{"id": "ring", "from": "place0", "to": "place5"}]}
CROWDED_EVENTS = [(1, {"action": "mark", "targets": [f"place{index}" for index in range(6)]}), (2, {"action": "arc", "targets": ["ring"]})]

READ_EVERY_MOMENT = f"""
const stage = document.getElementById('stage');
const groupList = [...stage.querySelectorAll('svg > g')];
const [arcLayer, pinLayer] = groupList.slice(-2);
const landGroup = groupList.length === 3 ? groupList[0] : null;
const sea = stage.querySelector('svg circle');
const readSea = () => ({{cx: Number(sea.getAttribute('cx')), cy: Number(sea.getAttribute('cy')), r: Number(sea.getAttribute('r'))}});
const shown = (element) => Number(getComputedStyle(element).opacity) >= 0.99 && getComputedStyle(element).display !== 'none' && getComputedStyle(element).visibility !== 'hidden';
const hashText = (text) => {{ let hash = 0; for (let index = 0; index < text.length; index += 1) {{ hash = (hash * 31 + text.charCodeAt(index)) | 0; }} return hash; }};
const samples = [];
for (let second = 0; second <= {TRIP_SECONDS}; second += {SAMPLE_STEP_SECONDS}) {{
  await D2V.seek(second);
  const arcPoints = [];
  for (const path of arcLayer.querySelectorAll('path:not(.arc-head)')) {{
    const length = path.getTotalLength();
    for (let index = 0; length > 0 && index <= 200; index += 1) {{
      const point = path.getPointAtLength(length * index / 200);
      arcPoints.push([point.x, point.y]);
    }}
  }}
  samples.push({{
    second,
    sea: readSea(),
    landHash: landGroup ? hashText(landGroup.querySelectorAll('path')[1].getAttribute('d') + landGroup.getAttribute('transform')) : 0,
    rollDegrees: landGroup ? Number((landGroup.getAttribute('transform').match(/rotate\\((-?[\\d.e-]+)/) || [0, 0])[1]) : 0,
    dots: [...arcLayer.querySelectorAll('circle')].filter((dot) => Number(dot.getAttribute('opacity')) > 0).map((dot) => [Number(dot.getAttribute('cx')), Number(dot.getAttribute('cy'))]),
    heads: [...arcLayer.querySelectorAll('.arc-head')].filter((head) => Number(head.getAttribute('opacity')) > 0).map((head) => head.getAttribute('d')),
    allPins: [...pinLayer.children].map((pin) => [Number(pin.getAttribute('cx')), Number(pin.getAttribute('cy'))]),
    pins: [...pinLayer.children].filter((pin) => Number(pin.getAttribute('opacity')) >= 0.99).map((pin) => [Number(pin.getAttribute('cx')), Number(pin.getAttribute('cy'))]),
    labels: [...stage.querySelectorAll('.place-label')].filter(shown).map((label) => {{
      const box = label.getBoundingClientRect();
      const lineList = [...label.querySelectorAll('.place-line')];
      return {{box: [box.left, box.top, box.right, box.bottom],
              lines: lineList.length > 0 ? lineList.filter(shown).map((line) => line.textContent) : [label.textContent]}};
    }}).filter((label) => label.lines.length > 0),
    seenLabels: [...stage.querySelectorAll('.place-label')].map((label, spot) => ({{label, spot}}))
      .filter(({{label}}) => Number(getComputedStyle(label).opacity) > 0 && getComputedStyle(label).visibility !== 'hidden'
                             && [...label.querySelectorAll('.place-line')].some((line) => getComputedStyle(line).display !== 'none'))
      .map(({{label, spot}}) => {{ const box = label.getBoundingClientRect(); return {{spot, box: [box.left, box.top, box.right, box.bottom]}}; }}),
    legend: [...stage.querySelectorAll('.globe-legend')].filter(shown).map((legend) => legend.textContent),
    arcPoints,
  }});
}}
return {{sea: readSea(), frame: D2V.measureLayout().frame, samples}};
"""


@functools.cache
def _read_trip(resolution: tuple[int, int]) -> dict:
    return page_probe.probe([page_probe.make_case("globe", TRIP_DATA, TRIP_EVENTS, READ_EVERY_MOMENT, resolution=resolution)])[0]


@functools.cache
def _read_crowded() -> dict:
    return page_probe.probe([page_probe.make_case("globe", CROWDED_DATA, CROWDED_EVENTS, READ_EVERY_MOMENT, resolution=page_probe.TALL)])[0]


def _sample_at(value: dict, second: float) -> dict:
    return min(value["samples"], key=lambda sample: abs(sample["second"] - second))


def test_a_pin_never_stands_on_the_rim_while_the_globe_turns_back_defect():
    # Defect: after the trip out and the turn back to Europe, the Korea pin stood on the rim over Siberia and Korea could not
    # be recognised. Fix: a wide globe stops short of a turn that would carry a shown pin towards the rim, so both ends stay
    # in; a tall close-up has the camera on the place it shows, so a pin it shows (whole, not fading out) is near the middle.
    for name, resolution in (("tall", page_probe.TALL), ("wide", page_probe.WIDE)):
        value = _read_trip(resolution)
        far_list = [(sample["second"], round(((x - sample["sea"]["cx"]) ** 2 + (y - sample["sea"]["cy"]) ** 2) ** 0.5 / sample["sea"]["r"], 2))
                    for sample in value["samples"] for x, y in sample["pins"]
                    if ((x - sample["sea"]["cx"]) ** 2 + (y - sample["sea"]["cy"]) ** 2) ** 0.5 > MAX_PIN_SHARE_OF_RADIUS * sample["sea"]["r"]]
        last = value["samples"][-1]
        harness.check(f"{name}: {2 if name == 'wide' else 1} pin(s) shown at the end", len(last["pins"]) == (2 if name == "wide" else 1), str(last["pins"]))
        harness.check(f"{name}: no shown pin stands past {MAX_PIN_SHARE_OF_RADIUS:.0%} of the way to the rim at any moment", far_list == [], str(far_list))


def test_a_stop_back_at_a_pinned_place_reuses_its_pin_and_adds_a_line_to_its_label_defect():
    # Defect: "Home, 1953" at London's coordinates drew a second pin on the first and a second label beside it.
    # Fix: places at about the same coordinates share one pin, and the pin's label gains a line for the new name.
    value = _read_trip(page_probe.TALL)
    last = value["samples"][-1]
    harness.check("three places at two spots draw two pins", len(last["allPins"]) == 2, str(last["allPins"]))
    harness.check("one label holds both names of the spot, London first", ["London", "Home, 1953"] in [label["lines"] for label in last["labels"]],
                  str(last["labels"]))
    harness.check("on London before the trip, the label holds only London", ["London"] in [label["lines"] for label in _sample_at(value, LONDON_SECOND)["labels"]],
                  str(_sample_at(value, LONDON_SECOND)["labels"]))
    early_home = [(sample["second"], label["lines"]) for sample in value["samples"] if sample["second"] < 7.9
                  for label in sample["labels"] if "Home, 1953" in label["lines"]]
    harness.check("before the stop at home no label holds its name", early_home == [], str(early_home))


def test_no_place_is_written_twice_defect():
    # Defect: each place was written on the globe and again in a list under it. Fix: the names stand on the globe, and the
    # list appears only for a scene whose names have no room on it, and then instead of them.
    value = _read_trip(page_probe.TALL)
    for sample in value["samples"]:
        written = [line for label in sample["labels"] for line in label["lines"]] + sample["legend"]
        harness.check(f"at {sample['second']:.1f} s no name is written twice", len(written) == len(set(written)), str(written))
        harness.check(f"at {sample['second']:.1f} s the roomy trip has no list under the globe", sample["legend"] == [], str(sample["legend"]))
    crowded = _read_crowded()
    for sample in crowded["samples"]:
        harness.check(f"crowded, at {sample['second']:.1f} s the names are written once: on the globe or in the list, not both",
                      not (sample["legend"] and sample["labels"]), str(sample["legend"]) + str(sample["labels"]))
    harness.check("the crowded scene lists its six places at the end", len(crowded["samples"][-1]["legend"]) == 6, str(crowded["samples"][-1]["legend"]))


def test_an_arc_never_crosses_a_name_defect():
    # Defect: the arc home ran through the word "London". Fix: a name stands on the first side of its pin that no arc, pin or
    # other name touches.
    value = _read_trip(page_probe.TALL)
    crossed = []
    for sample in value["samples"]:
        for label in sample["labels"]:
            left, top, right, bottom = label["box"]
            if any(left < x < right and top < y < bottom for x, y in sample["arcPoints"]):
                crossed.append((sample["second"], label["lines"]))
    harness.check("no arc passes through a name at any moment", crossed == [], str(crossed))


def test_a_tall_globe_is_a_close_up_that_fills_the_frame_defect():
    # Defect: the whole globe stood 44% of the tall frame's height, with bands of 440 px empty above and below. Fix: the tall
    # globe is a close-up 1.4 to 1.85 times the frame's width, its curved edge leaving the frame at the sides, filling at
    # least two thirds of the height, while every pin and name stays inside the content area.
    value = _read_trip(page_probe.TALL)
    frame = value["frame"]
    for sample in value["samples"]:
        sea = sample["sea"]
        width_share = 2 * sea["r"] / frame["width"]
        visible_height = min(frame["height"], sea["cy"] + sea["r"]) - max(0, sea["cy"] - sea["r"])
        moment = f"at {sample['second']:.1f} s"
        harness.check(f"{moment} the globe is {MIN_CLOSE_UP_WIDTHS} to {MAX_CLOSE_UP_WIDTHS} frame widths wide", MIN_CLOSE_UP_WIDTHS <= width_share <= MAX_CLOSE_UP_WIDTHS, f"{width_share:.2f}")
        harness.check(f"{moment} the globe's edge leaves the frame at both sides", sea["cx"] - sea["r"] < 0 and sea["cx"] + sea["r"] > frame["width"], str(sea))
        harness.check(f"{moment} the globe fills two thirds of the frame's height", visible_height >= MIN_FILLED_HEIGHT_SHARE * frame["height"], f"{visible_height:.0f} of {frame['height']}")
        # the pins and names the camera is on are shown whole (a place it has left fades out as it leaves the content area)
        outside_pins = [pin for pin in sample["pins"] if not CONTENT_LEFT <= pin[0] <= CONTENT_RIGHT or not CONTENT_TOP <= pin[1] <= CONTENT_BOTTOM]
        harness.check(f"{moment} every shown pin is inside the content area", outside_pins == [], str(outside_pins))
        outside_labels = [label["lines"] for label in sample["labels"]
                          if label["box"][0] < CONTENT_LEFT - 1 or label["box"][2] > CONTENT_RIGHT + 1 or label["box"][1] < CONTENT_TOP - 1 or label["box"][3] > CONTENT_BOTTOM + 1]
        harness.check(f"{moment} every name is inside the content area", outside_labels == [], str(outside_labels))
        outside_dots = [dot for dot in sample["dots"] if not CONTENT_LEFT <= dot[0] <= CONTENT_RIGHT or not CONTENT_TOP <= dot[1] <= CONTENT_BOTTOM]
        harness.check(f"{moment} the dot riding an arc is inside the content area", outside_dots == [], str(outside_dots))


def test_the_camera_travels_with_the_arcs_defect():
    # Defect (a close-up that backed out and rolled to fit both ends, which also turned the world 90 degrees): the globe cannot
    # be a close-up and show a trip of 8,800 km whole. Fix: the camera starts on London, rides the dot along the outbound arc,
    # settles on Korea, and rides the return arc back to London. The place it is on stands near the middle of the content area.
    value = _read_trip(page_probe.TALL)
    middle_x, middle_y = (CONTENT_LEFT + CONTENT_RIGHT) / 2, (CONTENT_TOP + CONTENT_BOTTOM) / 2
    for moment, second, place_index, name in (("at the start", LONDON_SECOND, 0, "London"), ("after the outbound arc", KOREA_SECOND, 1, "Korea"),
                                              ("back home", HOME_SECOND, 0, "London")):
        sample = _sample_at(value, second)
        harness.check(f"{moment} the {name} pin is shown", len(sample["pins"]) == 1, str(sample["pins"]))
        if sample["pins"]:
            x, y = sample["pins"][0]
            harness.check(f"{moment} the {name} pin stands near the middle of the content area", math.hypot(x - middle_x, y - middle_y) <= MAX_SUBJECT_OFF_CENTRE_PX, f"{x:.0f}, {y:.0f}")
        harness.check(f"{moment} the pin's name is written", len(sample["labels"]) == 1, str(sample["labels"]))
    for moment, second in (("outbound", FLYING_OUT_SECOND), ("return", FLYING_BACK_SECOND)):
        sample = _sample_at(value, second)
        harness.check(f"mid {moment} arc the dot is shown", len(sample["dots"]) == 1, str(sample["dots"]))
        harness.check(f"mid {moment} arc no pin is on the screen", sample["pins"] == [], str(sample["pins"]))
    before, middle = _sample_at(value, LONDON_SECOND), _sample_at(value, FLYING_OUT_SECOND)
    harness.check("the land under the camera moved between London and mid arc", before["landHash"] != middle["landHash"])


def test_north_stays_up_while_the_camera_travels_defect():
    # Defect: a roll that stood London over Korea turned the world about 90 degrees (Scandinavia at the top, the Arctic on
    # the right), so Europe and Asia could not be recognised. Fix: the globe rolls by the drift only, a few degrees.
    value = _read_trip(page_probe.TALL)
    rolls = [(sample["second"], sample["rollDegrees"]) for sample in value["samples"] if abs(sample["rollDegrees"]) > MAX_ROLL_DEGREES]
    harness.check(f"the globe never rolls more than {MAX_ROLL_DEGREES} degrees", rolls == [], str(rolls))
    # with Korea under the camera, Europe lies to the left of it and above it, as on a map with north up
    korea = _sample_at(value, KOREA_SECOND)
    london, korea_pin = korea["allPins"][0], korea["allPins"][1]
    harness.check("on Korea, London lies to its left", london[0] < korea_pin[0], f"{london} {korea_pin}")
    harness.check("on Korea, London lies above it", london[1] < korea_pin[1], f"{london} {korea_pin}")


def test_a_name_stays_beside_its_pin_and_on_its_side_defect():
    # Defect: while the camera left London the faint name "London" stood about 120 px below and right of its pin, over
    # Germany, and read as the name of another place. Fix: a name moves with its pin at every moment, also while it fades in
    # or out, and keeps the side it had when it appeared unless an arc would cross it there.
    value = _read_trip(page_probe.TALL)
    far, jumped, previous = [], [], {}
    for sample in value["samples"]:
        seen = {}
        for label in sample["seenLabels"]:
            left, top, right, bottom = label["box"]
            pin_x, pin_y = sample["allPins"][label["spot"]]
            nearest = math.hypot(min(max(pin_x, left), right) - pin_x, min(max(pin_y, top), bottom) - pin_y)
            if nearest > MAX_NAME_FROM_PIN_PX:
                far.append((sample["second"], label["spot"], round(nearest)))
            seen[label["spot"]] = ((left + right) / 2 - pin_x, (top + bottom) / 2 - pin_y)
            if label["spot"] in previous and math.dist(previous[label["spot"]], seen[label["spot"]]) > MAX_NAME_JUMP_PX:
                jumped.append((sample["second"], label["spot"], previous[label["spot"]], seen[label["spot"]]))
        previous = seen
    harness.check(f"a name's nearest edge is within {MAX_NAME_FROM_PIN_PX} px of its pin at every sampled moment", far == [], str(far))
    harness.check(f"a name moves at most {MAX_NAME_JUMP_PX} px against its pin between two samples", jumped == [], str(jumped))
    harness.check("the probe's scene shows names at several moments", sum(len(sample["seenLabels"]) for sample in value["samples"]) > 10)


def test_no_name_sits_on_the_globes_rim_defect():
    # Defect: the label "London" stood on the globe's rim, half on the sea and half on the dark. Fix: a name stands on the
    # first side of its pin where the rim does not pass through it.
    for name, resolution in (("tall", page_probe.TALL), ("wide", page_probe.WIDE)):
        on_rim = []
        for sample in _read_trip(resolution)["samples"]:
            sea = sample["sea"]
            for label in sample["labels"]:
                left, top, right, bottom = label["box"]
                nearest = ((min(max(sea["cx"], left), right) - sea["cx"]) ** 2 + (min(max(sea["cy"], top), bottom) - sea["cy"]) ** 2) ** 0.5
                farthest = max(((x - sea["cx"]) ** 2 + (y - sea["cy"]) ** 2) ** 0.5 for x in (left, right) for y in (top, bottom))
                if nearest <= sea["r"] <= farthest:
                    on_rim.append((sample["second"], label["lines"]))
        harness.check(f"{name}: the rim passes through no name at any moment", on_rim == [], str(on_rim))


def test_the_wide_globe_keeps_its_size_and_place():
    sea = _read_trip(page_probe.WIDE)["sea"]
    harness.check("the wide globe is 380 px in radius at the frame's middle, as before", (sea["cx"], sea["cy"], sea["r"]) == (960, 570, 380), str(sea))


def test_a_globe_never_stands_still_defect():
    # Defect: the halfway still and the end still of the scene were identical, so nothing moved. Fix: the tall globe drifts and
    # rolls a little all through the scene, so two stills a few seconds apart always differ.
    samples = _read_trip(page_probe.TALL)["samples"]
    for earlier in samples:
        for later in samples:
            if later["second"] - earlier["second"] >= MIN_STILL_GAP_SECONDS:
                harness.check(f"the stills at {earlier['second']:.1f} s and {later['second']:.1f} s differ", earlier["landHash"] != later["landHash"], str(earlier["landHash"]))
    halfway = min(samples, key=lambda sample: abs(sample["second"] - TRIP_SECONDS / 2))
    harness.check("the halfway and the end still differ", halfway["landHash"] != samples[-1]["landHash"], str(halfway["landHash"]))


def test_a_pin_pulled_over_the_globe_takes_the_place_it_is_let_go_on_defect():
    # Defect: a pin of the globe could not be pulled, while a pin of the flat map can, and a click on it picked nothing. Fix: the
    # pin is marked as its place, and a pull gives the longitude and latitude under the point where it is let go; beside the
    # globe there is no place, so the pull is refused.
    data = {"start_lon": 20, "start_lat": 45, "places": [{"id": "a", "label": "Here", "lon": 10, "lat": 40}, {"id": "b", "label": "There", "lon": 35, "lat": 52}]}
    script = """
      const pinList = [...document.querySelectorAll('circle[data-field^="places."]')];
      if (pinList.length !== 2) { return {marks: pinList.length}; }
      const [from, to] = pinList.map((pin) => { const box = pin.getBoundingClientRect(); return {x: box.left + box.width / 2, y: box.top + box.height / 2}; });
      const read = (point) => window.D2V.readDrag("places.0", {dx: point.x - from.x, dy: point.y - from.y, x: point.x, y: point.y});
      return {marks: pinList.map((pin) => pin.dataset.field), canPull: window.D2V.canDragField("places.0"), there: read(to), beside: read({x: from.x, y: -4000})};"""
    case_list = [page_probe.make_case("globe", data, [(1, {"action": "mark", "targets": ["a", "b"]})], script, time=8.7, resolution=resolution)
                 for resolution in (page_probe.WIDE, page_probe.TALL)]
    for frame_name, found in zip(("wide", "tall"), page_probe.probe(case_list)):
        if found is None:
            continue
        harness.check(f"{frame_name}: each pin is marked as its place", found["marks"] == ["places.0", "places.1"], str(found))
        if "there" not in found:
            continue
        place = found["there"] or {}
        harness.check(f"{frame_name}: the pin takes the place it was let go on",
                      found["canPull"] and abs(place.get("places.0.lon", 0) - 35) < 0.3 and abs(place.get("places.0.lat", 0) - 52) < 0.3, str(found))
        harness.check(f"{frame_name}: beside the globe there is no place", found["beside"] is None, str(found))


def test_each_arc_shows_which_way_it_goes_defect():
    # Defect: the outbound and the return arc looked the same, so a viewer could not tell which way each went. Fix: a small
    # soft head stands at the end each arc has reached, clear of the pin it lands on, pointing along the arc.
    value = _read_trip(page_probe.TALL)
    landed, last = _sample_at(value, KOREA_SECOND), value["samples"][-1]
    harness.check("the outbound arc has a head once it has landed on Korea", len(landed["heads"]) == 1, str(landed["heads"]))
    harness.check("both arcs have a head at the end", len(last["heads"]) == 2, str(last["heads"]))
    # the arc `go` lands on Korea (the second pin), the arc `back` on London (the first); the heads are listed in the arcs' order
    for head_path, destination in ((landed["heads"][0], landed["allPins"][1]), (last["heads"][-1], last["allPins"][0])):
        numbers = [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", head_path)]
        tip, base_a, base_b = numbers[0:2], numbers[2:4], numbers[4:6]
        base = [(base_a[0] + base_b[0]) / 2, (base_a[1] + base_b[1]) / 2]
        tip_gap = math.dist(tip, destination)
        harness.check("the head's tip is near the pin the arc lands on, not on it", PIN_CLEAR_PX < tip_gap < MAX_HEAD_GAP_PX, f"{tip_gap:.0f} from {destination}")
        harness.check("the head points at the pin: its base is further from it than its tip", math.dist(base, destination) > tip_gap, f"{head_path}")
