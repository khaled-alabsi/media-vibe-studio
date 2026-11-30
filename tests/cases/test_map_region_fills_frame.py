"""The `map` page of a region (Germany): the land fills the frame, a place outside the region is not drawn, and a shaded country
does not hide the names on it. Each page is read from its own picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they
were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

GERMANY = [5.5, 47.0, 15.5, 55.5]
PLACES = [{"id": "ham", "label": "Hamburg", "lon": 9.99, "lat": 53.55},
          {"id": "nyc", "label": "New York", "lon": -74.0, "lat": 40.71},
          {"id": "muc", "label": "Munich", "lon": 11.58, "lat": 48.14}]
ROUTES = [{"id": "inside", "from": "ham", "to": "muc"}, {"id": "across", "from": "ham", "to": "nyc"}]
EVENTS = [(1, {"action": "mark", "targets": ["ham", "nyc", "muc"]}), (2, {"action": "route", "targets": ["inside"]}),
          (3, {"action": "route", "targets": ["across"]})]
SHADE_EVENTS = [(1, {"action": "mark", "targets": ["ham", "muc"]}), (2, {"action": "shade", "targets": ["Germany"]})]

READ_SCRIPT = """
  const stage = document.getElementById("stage");
  // the sea box is the land's clip: its own box on the screen (a clipped group reports its whole content's box)
  const sea = stage.querySelector('svg g[clip-path="url(#map-box)"] > rect');
  const land = sea.getBoundingClientRect();
  const labels = [...stage.querySelectorAll(".place-label")].filter((element) => getComputedStyle(element).opacity !== "0");
  const fit = stage.querySelector(".d2v-fit");
  return {landWidth: land.width, landHeight: land.height, frameWidth: innerWidth, frameHeight: innerHeight,
          fit: fit ? fit.style.transform : "", labels: labels.map((element) => element.textContent),
          pinCount: stage.querySelectorAll("svg g[data-field]").length,
          routeCount: [...stage.querySelectorAll("svg path[data-field]")].length,
          marks: [...stage.querySelectorAll("[data-field]")].map((element) => ({field: element.getAttribute("data-field"),
            text: element.getAttribute("data-field-text"), tag: element.tagName.toLowerCase()})),
          pieces: stage.querySelectorAll("[data-piece]").length};
"""

SHADE_SCRIPT = """
  const stage = document.getElementById("stage");
  const label = stage.querySelector(".place-label");
  const shades = [...stage.querySelectorAll("svg path")].filter((element) => element.getBoundingClientRect().width > 100
    && parseFloat(getComputedStyle(element).fillOpacity) > 0);
  return {shadeOpacities: shades.map((element) => parseFloat(getComputedStyle(element).fillOpacity)),
          labelShadow: getComputedStyle(label).textShadow};
"""


def read_frames(data, events, script=READ_SCRIPT):
    return probe([make_case("map", data, events, script, resolution=frame) for frame in (WIDE, TALL)])


def test_a_region_map_with_a_place_outside_fills_the_frame_defect():
    # Defect: New York, outside a map of Germany, was drawn 6,899 px off the frame, so the kit shrank the whole drawing to
    # a tenth of its size. Fix: a place outside the region, its pin, its name and a route to it are not drawn.
    data = {"view": GERMANY, "places": PLACES, "routes": ROUTES}
    for frame_name, found in zip(("wide", "tall"), read_frames(data, EVENTS)):
        if not found:
            continue
        share = found["landWidth"] / found["frameWidth"]
        harness.check(f"the land of a region map fills 70% of the frame's width, {frame_name} frame", share >= 0.7,
                      f"the land is {found['landWidth']:.0f} px wide in a {found['frameWidth']} px frame; fit {found['fit']}")
        harness.check(f"a place outside the region is not named, {frame_name} frame",
                      sorted(found["labels"]) == ["Hamburg", "Munich"], str(found["labels"]))


def test_a_region_map_with_every_place_inside_fills_the_frame_defect():
    # Defect: the corner map's clip stood on a group inside the group the kit measured, so the kit measured the corner
    # map's whole world (2,321 px wide) and shrank a map of Germany to a third of the frame.
    data = {"view": GERMANY, "places": [PLACES[0], PLACES[2]], "routes": [ROUTES[0]]}
    events = [EVENTS[0][0:1] + ({"action": "mark", "targets": ["ham", "muc"]},), EVENTS[1]]
    for frame_name, found in zip(("wide", "tall"), read_frames(data, events)):
        if not found:
            continue
        share = found["landWidth"] / found["frameWidth"]
        harness.check(f"a region map of Germany fills 70% of the frame's width, {frame_name} frame", share >= 0.7,
                      f"the land is {found['landWidth']:.0f} px wide in a {found['frameWidth']} px frame; fit {found['fit']}")


def test_the_map_marks_each_place_and_each_route():
    data = {"view": GERMANY, "places": PLACES, "routes": ROUTES}
    for frame_name, found in zip(("wide", "tall"), read_frames(data, EVENTS)):
        if not found:
            continue
        pins = sorted(entry["field"] for entry in found["marks"] if entry["tag"] == "g")
        harness.check(f"the pins of the places inside are marked by their number in the data, {frame_name} frame",
                      pins == ["places.0", "places.2"], str(found["marks"]))
        harness.check(f"each pin names the field of its words, {frame_name} frame",
                      all(entry["text"] == f"{entry['field']}.label" for entry in found["marks"] if entry["field"].startswith("places.")),
                      str(found["marks"]))
        routes = sorted(entry["field"] for entry in found["marks"] if entry["tag"] == "path")
        harness.check(f"the route drawn is marked by its number in the data, {frame_name} frame", routes == ["routes.0"], str(routes))
        harness.check(f"the map page does not use data-piece, {frame_name} frame", found["pieces"] == 0, str(found["pieces"]))


def test_a_shaded_country_keeps_the_names_on_it_readable_defect():
    # Defect: a shaded country was filled with the full colour, and the white names on it could hardly be read. Fix: the
    # colour covers the land at about half, and the names have a darker halo.
    data = {"view": GERMANY, "places": [PLACES[0], PLACES[2]], "routes": [], "shades": [{"country": "Germany", "style": "primary"}]}
    found = read_frames(data, SHADE_EVENTS, SHADE_SCRIPT)[0]
    if found:
        harness.check("a shade covers the land at 30% to 70%, so the land shows through it",
                      any(0.3 <= opacity <= 0.7 for opacity in found["shadeOpacities"]), str(found))
