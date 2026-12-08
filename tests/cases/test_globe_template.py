"""The `globe` template: the four faults a reviewer found on a tall scene of a trip London, Korea, home (the globe turned back
to Europe and left the Korea pin on the rim, the return home drew a second pin on London and an arc through its name, every
place was written on the globe and again in a list under it, and the globe filled only half the tall frame), and the three
that a second reviewer found after that (the whole globe stood 44% of the frame's height, the globe stood still, the two
arcs looked alike and a name sat on the rim), each checked on the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene, seeks through it, and reads what
the page drew. It starts a real browser, so a unit run lists these cases as integration cases and stops them. Set
`D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against the page as it was
before the fix, to see each defect case fail first."""

import functools
import math
import re

from support import harness
from support import page_probe

MAX_PIN_SHARE_OF_RADIUS = 0.8                 # a shown pin stands within this share of the way from the globe's centre to its rim (the rim is 1.0)
MIN_CLOSE_UP_WIDTHS = 1.4                     # a tall close-up is 1.4 to 1.85 frame widths wide (the owner asked for about 1.5 to 1.8)
MAX_CLOSE_UP_WIDTHS = 1.85
MIN_EASED_WIDTHS = 0.9                        # while the globe eases out for a far pin it is at least this many frame widths wide
EASING_FROM_SECOND, EASING_UNTIL_SECOND = 3.0, 5.0   # the probe's scene turns to Korea and shows its pin between these seconds
MIN_FILLED_HEIGHT_SHARE = 2 / 3              # of the tall frame's height the globe covers at least this share
CONTENT_LEFT, CONTENT_RIGHT, CONTENT_TOP, CONTENT_BOTTOM = 120, 960, 340, 1500   # the tall frame's content area
MIN_STILL_GAP_SECONDS = 2.7                   # two stills this far apart differ
PIN_CLEAR_PX = 12                             # an arc's head stands further than this from the pin it lands on
MAX_HEAD_GAP_PX = 70                          # and nearer than this
TRIP_SECONDS = 8.7                            # the moment after every animation of the probe's scene has settled
SAMPLE_STEP_SECONDS = 0.3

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
    heads: [...arcLayer.querySelectorAll('.arc-head')].filter((head) => Number(head.getAttribute('opacity')) > 0).map((head) => head.getAttribute('d')),
    allPins: [...pinLayer.children].map((pin) => [Number(pin.getAttribute('cx')), Number(pin.getAttribute('cy'))]),
    pins: [...pinLayer.children].filter((pin) => Number(pin.getAttribute('opacity')) >= 0.99).map((pin) => [Number(pin.getAttribute('cx')), Number(pin.getAttribute('cy'))]),
    labels: [...stage.querySelectorAll('.place-label')].filter(shown).map((label) => {{
      const box = label.getBoundingClientRect();
      const lineList = [...label.querySelectorAll('.place-line')];
      return {{box: [box.left, box.top, box.right, box.bottom],
              lines: lineList.length > 0 ? lineList.filter(shown).map((line) => line.textContent) : [label.textContent]}};
    }}).filter((label) => label.lines.length > 0),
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


def test_a_pin_never_stands_on_the_rim_while_the_globe_turns_back_defect():
    # Defect: after the trip out and the turn back to Europe, the Korea pin stood on the rim over Siberia and Korea could not
    # be recognised. Fix: the view stops short of a turn that would carry a shown pin towards the rim, so both ends stay in.
    for name, resolution in (("tall", page_probe.TALL), ("wide", page_probe.WIDE)):
        value = _read_trip(resolution)
        far_list = [(sample["second"], round(((x - sample["sea"]["cx"]) ** 2 + (y - sample["sea"]["cy"]) ** 2) ** 0.5 / sample["sea"]["r"], 2))
                    for sample in value["samples"] for x, y in sample["pins"]
                    if ((x - sample["sea"]["cx"]) ** 2 + (y - sample["sea"]["cy"]) ** 2) ** 0.5 > MAX_PIN_SHARE_OF_RADIUS * sample["sea"]["r"]]
        last = value["samples"][-1]
        harness.check(f"{name}: both places have a pin at the end", len(last["pins"]) == 2, str(last["pins"]))
        harness.check(f"{name}: no shown pin stands past {MAX_PIN_SHARE_OF_RADIUS:.0%} of the way to the rim at any moment", far_list == [], str(far_list))


def test_a_stop_back_at_a_pinned_place_reuses_its_pin_and_adds_a_line_to_its_label_defect():
    # Defect: "Home, 1953" at London's coordinates drew a second pin on the first and a second label beside it.
    # Fix: places at about the same coordinates share one pin, and the pin's label gains a line for the new name.
    value = _read_trip(page_probe.TALL)
    last = value["samples"][-1]
    harness.check("three places at two spots draw two pins", len(last["pins"]) == 2, str(last["pins"]))
    harness.check("one label holds both names of the spot, London first", ["London", "Home, 1953"] in [label["lines"] for label in last["labels"]],
                  str(last["labels"]))
    before_home = [sample for sample in value["samples"] if 4.0 < sample["second"] < 6.0][-1]
    harness.check("before the stop at home, the label holds only London", ["London"] in [label["lines"] for label in before_home["labels"]],
                  str(before_home["labels"]))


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
        # while a far pin appears the globe eases out and back (the zoom easing toward a new pin): it never gets smaller than the frame
        harness.check(f"{moment} the globe is at least {MIN_EASED_WIDTHS} frame widths wide", width_share >= MIN_EASED_WIDTHS, f"{width_share:.2f}")
        if not EASING_FROM_SECOND < sample["second"] < EASING_UNTIL_SECOND:
            harness.check(f"{moment} the globe is {MIN_CLOSE_UP_WIDTHS} to {MAX_CLOSE_UP_WIDTHS} frame widths wide", MIN_CLOSE_UP_WIDTHS <= width_share <= MAX_CLOSE_UP_WIDTHS, f"{width_share:.2f}")
            harness.check(f"{moment} the globe's edge leaves the frame at both sides", sea["cx"] - sea["r"] < 0 and sea["cx"] + sea["r"] > frame["width"], str(sea))
            harness.check(f"{moment} the globe fills two thirds of the frame's height", visible_height >= MIN_FILLED_HEIGHT_SHARE * frame["height"], f"{visible_height:.0f} of {frame['height']}")
        outside_pins = [pin for pin in sample["pins"] if not CONTENT_LEFT <= pin[0] <= CONTENT_RIGHT or not CONTENT_TOP <= pin[1] <= CONTENT_BOTTOM]
        harness.check(f"{moment} every shown pin is inside the content area", outside_pins == [], str(outside_pins))
        outside_labels = [label["lines"] for label in sample["labels"]
                          if label["box"][0] < CONTENT_LEFT - 1 or label["box"][2] > CONTENT_RIGHT + 1 or label["box"][1] < CONTENT_TOP - 1 or label["box"][3] > CONTENT_BOTTOM + 1]
        harness.check(f"{moment} every name is inside the content area", outside_labels == [], str(outside_labels))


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


def test_each_arc_shows_which_way_it_goes_defect():
    # Defect: the outbound and the return arc looked the same, so a viewer could not tell which way each went. Fix: a small
    # soft head stands at the end each arc has reached, clear of the pin it lands on, pointing along the arc.
    last = _read_trip(page_probe.TALL)["samples"][-1]
    destination_list = [last["allPins"][1], last["allPins"][0]]       # the arc `go` lands on Korea, the arc `back` on London
    harness.check("both arcs have a head", len(last["heads"]) == 2, str(last["heads"]))
    for head_path, destination in zip(last["heads"], destination_list):
        numbers = [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", head_path)]
        tip, base_a, base_b = numbers[0:2], numbers[2:4], numbers[4:6]
        base = [(base_a[0] + base_b[0]) / 2, (base_a[1] + base_b[1]) / 2]
        tip_gap = math.dist(tip, destination)
        harness.check("the head's tip is near the pin the arc lands on, not on it", PIN_CLEAR_PX < tip_gap < MAX_HEAD_GAP_PX, f"{tip_gap:.0f} from {destination}")
        harness.check("the head points at the pin: its base is further from it than its tip", math.dist(base, destination) > tip_gap, f"{head_path}")
