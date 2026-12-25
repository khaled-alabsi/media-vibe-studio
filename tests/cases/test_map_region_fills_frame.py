"""The `map` page of a region (Germany): the land fills the frame, a place outside the region is not drawn, and a shaded country
does not hide the names on it. Each page is read from its own picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they
were to see each test fail on them."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, probe_results, theme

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


TALL_BOX_SCRIPT = """
  const stage = document.getElementById("stage");
  const readBox = (element) => { const box = element.getBoundingClientRect(); return [box.left, box.top, box.right, box.bottom]; };
  const header = stage.querySelector(".d2v-header");
  const locator = stage.querySelector('svg g[clip-path="url(#locator-box)"] > rect[rx="12"]');   // the corner map's border
  return {sea: readBox(stage.querySelector('svg g[clip-path="url(#map-box)"] > rect')),
          headerBottom: header && header.textContent ? readBox(header)[3] : 0,
          pins: [...stage.querySelectorAll("svg g[data-field] circle")].map(readBox),
          labels: [...stage.querySelectorAll(".place-label")].filter((element) => getComputedStyle(element).opacity !== "0").map(readBox),
          locator: locator ? readBox(locator) : null};
"""
SMALL_REGION = [12.2, 45.4, 15.3, 47.1]                     # a view a few degrees wide: a place and its nearest city
SMALL_PLACES = [{"id": "place", "label": "The place", "lon": 13.0, "lat": 46.5},
                {"id": "city", "label": "Nearest city", "lon": 14.5, "lat": 46.05}]
TALL_CAPTION_TOP_PX = 1674                                  # where a Short's burnt captions start (page_kit.js TALL_CAPTION_STRIP_TOP_PX)
TALL_SAFE_BOX = (120, 340, 960, 1500)                       # where a Short's words stay: 120 px from the sides, rows 340 to 1500 (page_kit.js contentArea)


def _is_overlapping(first: list[float],
                    second: list[float]) -> bool:
    return first[0] < second[2] and second[0] < first[2] and first[1] < second[3] and second[1] < first[3]


def test_a_region_map_in_a_tall_frame_fills_its_height_above_the_captions_defect():
    # Defect: in a Short, a region's map stood as a box at most 1.5 times as high as wide, about 800 x 1100 px, with about 370 px
    # of plain page above it and 450 px under it (constitution rule 4). Fix: the map runs from under the title down to the
    # captions, 120 px from each side, zoomed and centred on the pins and routes so they stay where a Short's words stay.
    for view, place_list in ((SMALL_REGION, SMALL_PLACES), (GERMANY, [PLACES[0], PLACES[2]])):
        data = {"view": view, "places": place_list, "routes": [{"id": "trip", "from": place_list[1]["id"], "to": place_list[0]["id"]}]}
        events = [(1, {"action": "mark", "targets": [place["id"] for place in place_list]}), (2, {"action": "route", "targets": ["trip"]})]
        found = probe([make_case("map", data, events, TALL_BOX_SCRIPT, resolution=TALL)])[0]
        if not found:
            continue
        left, top, right, bottom = found["sea"]
        harness.check(f"the map of {view} runs from under the title down to the captions",
                      top <= found["headerBottom"] + 60 and bottom >= TALL_CAPTION_TOP_PX - 20, str(found))
        harness.check(f"the map of {view} keeps 120 px from each side", 100 <= left <= 130 and 950 <= right <= 980, str(found["sea"]))
        safe_left, safe_top, safe_right, safe_bottom = TALL_SAFE_BOX
        outside_list = [box for box in found["pins"] + found["labels"]
                        if box[0] < safe_left - 1 or box[2] > safe_right + 1 or box[1] < safe_top - 1 or box[3] > safe_bottom + 1]
        harness.check(f"every pin and name of the map of {view} stays where a Short's words stay", outside_list == [], str(outside_list))
        if found["locator"]:
            covered_list = [box for box in found["pins"] + found["labels"] if _is_overlapping(box, found["locator"])]
            harness.check(f"no pin or name of the map of {view} lies on its corner map", covered_list == [], str(covered_list))
            locator_left, locator_top, locator_right, locator_bottom = found["locator"]
            harness.check(f"the corner map of {view}, with its country's name, stays where a Short's words stay",
                          locator_left >= safe_left - 2 and locator_right <= safe_right + 2 and locator_top >= safe_top - 2
                          and locator_bottom <= safe_bottom + 2, str(found["locator"]))


def test_a_region_map_in_a_wide_frame_runs_its_sea_to_every_edge_defect():
    # Defect: in a wide video a map of atolls in the open sea was a rounded blue box 110 px in from the sides, 150 px from the
    # top and 110 px from the bottom, on a darker page (constitution rule 4). Fix: a wide map's sea runs edge to edge, and its
    # pins and names stay in the box under the title.
    data = {"view": SMALL_REGION, "places": SMALL_PLACES, "routes": [{"id": "trip", "from": "city", "to": "place"}]}
    events = [(1, {"action": "mark", "targets": ["place", "city"]}), (2, {"action": "route", "targets": ["trip"]})]
    found = probe([make_case("map", data, events, TALL_BOX_SCRIPT, resolution=WIDE)])[0]
    if found:
        left, top, right, bottom = found["sea"]
        harness.check("the sea of a wide map reaches every edge of the 1920 x 1080 frame",
                      left <= 0 and top <= 0 and right >= 1920 and bottom >= 1080, str(found["sea"]))


def test_a_map_in_the_black_look_has_no_blue_sea_and_its_names_read_on_a_phone_defect():
    # Defect: in a video in the look `black`, whose colours hold no blue, every map came up as a blue sheet, and in a wide frame
    # the places' names were 30 px. Fix: the sea of that look is its own black, on the corner map too, and the names are 44 px.
    script = """
      const stage = document.getElementById("stage");
      const canvas = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
      const readColour = (element) => { canvas.fillStyle = getComputedStyle(element).fill; canvas.fillRect(0, 0, 1, 1);
        return [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      return {seas: [...stage.querySelectorAll('svg g[clip-path="url(#map-box)"] > rect, svg g[clip-path="url(#locator-box)"] > rect:first-of-type')].map(readColour),
              land: readColour(stage.querySelector('svg g[clip-path="url(#map-box)"] > path')),
              nameSize: parseFloat(getComputedStyle(stage.querySelector(".place-label")).fontSize)};"""
    data = {"view": SMALL_REGION, "places": SMALL_PLACES}
    events = [(1, {"action": "mark", "targets": ["place", "city"]})]
    black = {**theme.STYLES["black"], "NAME": "black"}
    found = probe([make_case("map", data, events, script, resolution=WIDE, style=black)])[0]
    if found:
        harness.check("both seas are read", len(found["seas"]) == 2, str(found))
        harness.check("no sea of the black look is blue", all(blue - red <= 4 for red, _, blue in found["seas"]), str(found))
        harness.check("the land stands out from the sea", found["land"][0] - found["seas"][0][0] >= 20, str(found))
        harness.check("a place's name is at least 44 px in a wide frame", found["nameSize"] >= 44, str(found))


def test_a_pin_lies_over_the_routes_that_end_at_it_defect():
    # Defect: a click on New York's pin picked the route to it, which was drawn over the pin. Fix: the routes are drawn under the pins.
    data = {"places": PLACES, "routes": ROUTES}
    script = """
      return [...document.querySelectorAll('svg g[data-field^="places."] circle')].map((pin) => { const box = pin.getBoundingClientRect();
        const top = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
        return top?.closest("[data-field]")?.getAttribute("data-field"); });"""
    for frame_name, found in zip(("wide", "tall"), read_frames(data, EVENTS, script)):
        if found:
            harness.check(f"{frame_name}: the thing at each pin is its place", found == ["places.0", "places.1", "places.2"], str(found))


def test_a_region_map_of_open_sea_is_refused_by_name_defect():
    # Defect: a map of Kili and Bikini, atolls in the open Pacific, drew a blue sheet with one dot and one line, and a long
    # video held it for 56 seconds. Fix: a region's view under 3% land is refused, saying to show the places' own photos.
    open_sea = [162.5, 4.5, 169.5, 13.5]
    place_list = [{"id": "bikini", "label": "Bikini", "lon": 165.38, "lat": 11.6},
                  {"id": "kili", "label": "Kili", "lon": 169.12, "lat": 5.64}]
    data = {"view": open_sea, "places": place_list, "routes": [{"id": "home", "from": "kili", "to": "bikini"}]}
    events = [(1, {"action": "mark", "targets": ["bikini", "kili"]})]
    result = probe_results([make_case("map", data, events, READ_SCRIPT, resolution=WIDE)])[0]
    harness.check("a map of open sea is refused, saying it is almost all open sea",
                  "almost all open sea" in str(result.get("error")), str(result)[:600])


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
        routes = sorted(entry["field"] for entry in found["marks"] if entry["tag"] == "path")       # its thin line, and the wide see-through one a click meets
        harness.check(f"the route drawn is marked by its number in the data, {frame_name} frame", routes == ["routes.0", "routes.0"], str(routes))
        harness.check(f"the map page does not use data-piece, {frame_name} frame", found["pieces"] == 0, str(found["pieces"]))


def test_a_shaded_country_keeps_the_names_on_it_readable_defect():
    # Defect: a shaded country was filled with the full colour, and the white names on it could hardly be read. Fix: the
    # colour covers the land at about half, and the names have a darker halo.
    data = {"view": GERMANY, "places": [PLACES[0], PLACES[2]], "routes": [], "shades": [{"country": "Germany", "style": "primary"}]}
    found = read_frames(data, SHADE_EVENTS, SHADE_SCRIPT)[0]
    if found:
        harness.check("a shade covers the land at 30% to 70%, so the land shows through it",
                      any(0.3 <= opacity <= 0.7 for opacity in found["shadeOpacities"]), str(found))
