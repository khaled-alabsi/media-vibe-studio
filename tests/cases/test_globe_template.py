"""The `globe` template: the four faults a reviewer found on a tall scene of a trip London, Korea, home (the globe turned back
to Europe and left the Korea pin on the rim, the return home drew a second pin on London and an arc through its name, every
place was written on the globe and again in a list under it, and the globe filled only half the tall frame), each checked on
the drawn page.

Each case opens the page in a browser through `support/page_probe.py`, builds the scene, seeks through it, and reads what
the page drew. It starts a real browser, so a unit run lists these cases as integration cases and stops them. Set
`D2V_PAGES_UNDER_TEST` to a folder with the layout of `renderer_web/templates` to run the cases against the page as it was
before the fix, to see each defect case fail first."""

import functools

from support import harness
from support import page_probe

MAX_PIN_SHARE_OF_RADIUS = 0.8                 # a shown pin stands within this share of the way from the globe's centre to its rim (the rim is 1.0)
MIN_TALL_GLOBE_SHARE_OF_WIDTH = 0.75          # a tall frame's globe is at least this wide as the frame
MAX_EMPTY_BAND_SHARE = 1 / 3                  # no band of the tall frame above or below the globe is as large as a third of the frame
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
const [arcLayer, pinLayer] = stage.querySelectorAll('svg > g');
const sea = stage.querySelector('svg > circle');
const shown = (element) => Number(getComputedStyle(element).opacity) >= 0.99 && getComputedStyle(element).display !== 'none' && getComputedStyle(element).visibility !== 'hidden';
const samples = [];
for (let second = 0; second <= {TRIP_SECONDS}; second += {SAMPLE_STEP_SECONDS}) {{
  await D2V.seek(second);
  const arcPoints = [];
  for (const path of arcLayer.querySelectorAll('path')) {{
    const length = path.getTotalLength();
    for (let index = 0; length > 0 && index <= 200; index += 1) {{
      const point = path.getPointAtLength(length * index / 200);
      arcPoints.push([point.x, point.y]);
    }}
  }}
  samples.push({{
    second,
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
return {{sea: {{cx: Number(sea.getAttribute('cx')), cy: Number(sea.getAttribute('cy')), r: Number(sea.getAttribute('r'))}},
        frame: D2V.measureLayout().frame, samples}};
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
        sea = value["sea"]
        far_list = [(sample["second"], round(((x - sea["cx"]) ** 2 + (y - sea["cy"]) ** 2) ** 0.5 / sea["r"], 2))
                    for sample in value["samples"] for x, y in sample["pins"]
                    if ((x - sea["cx"]) ** 2 + (y - sea["cy"]) ** 2) ** 0.5 > MAX_PIN_SHARE_OF_RADIUS * sea["r"]]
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


def test_a_tall_globe_is_as_wide_as_the_frame_and_stands_in_the_middle_of_its_area_defect():
    # Defect: the globe and its list stood in the upper half of the tall frame, leaving the lower third empty. Fix: the globe is
    # as wide as the content area and stands in the middle of it.
    value = _read_trip(page_probe.TALL)
    sea = value["sea"]
    frame = value["frame"]
    top_band = sea["cy"] - sea["r"]
    bottom_band = frame["height"] - (sea["cy"] + sea["r"])
    harness.check(f"the globe is at least {MIN_TALL_GLOBE_SHARE_OF_WIDTH:.0%} as wide as the frame", 2 * sea["r"] >= MIN_TALL_GLOBE_SHARE_OF_WIDTH * frame["width"],
                  f"{2 * sea['r']} of {frame['width']}")
    harness.check("the globe stays inside the frame's sides", sea["cx"] - sea["r"] >= 0 and sea["cx"] + sea["r"] <= frame["width"], str(sea))
    harness.check("no band above or below the globe is a third of the frame", max(top_band, bottom_band) < MAX_EMPTY_BAND_SHARE * frame["height"],
                  f"above {top_band:.0f}, below {bottom_band:.0f} of {frame['height']}")
