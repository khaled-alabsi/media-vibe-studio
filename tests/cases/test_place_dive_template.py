"""The `place_dive` page, in a tall and a wide frame: the earth, the map, each picture from space and the place's photo come up in
the order of their words; two pictures are on screen together only while one comes up over the other, and a picture on screen
always covers the whole frame; no picture is drawn over 2 screen pixels per picture pixel, and a scene whose next picture shows
too little ground is refused by name; the country's and the place's names stay in the part of a Short a phone shows, at 34 px or
more. These cases open pages in a browser, so the unit run stops them as integration cases: `--integration` runs them."""

import re
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image
from PIL import ImageDraw

from support import harness
from support import page_probe

from models.scene_plan_request import ScenePlanRequest
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import web_template_contract_service

SECONDS_PER_ANIMATION = 3.0
MAX_ENLARGE = 2.0                       # page_kit MAX_FILL_SCALE: the most screen pixels one picture pixel is drawn over
ENLARGE_TOLERANCE = 0.01
TALL_SAFE_BOX = (120, 240, 960, 1500)   # where a Short's words stay: 120 px from the sides, rows 240 to 1500 (constitution rule 8)
TAG_TOP_PX = 120                        # the place tag's top row in a tall frame (place_tag_kit.js)
MIN_WORD_PX = 34
COVER_TOLERANCE_PX = 1
# the pictures of each frame, widest first: (file, width, height, km across); each shows enough ground for the one before it
PICTURES = {"tall": [("region.png", 2700, 4800, 150), ("island.png", 1620, 2880, 34), ("close.png", 1620, 2880, 20)],
            "wide": [("region.png", 4096, 2304, 300), ("coast.png", 3840, 2160, 80), ("island.png", 1620, 2880, 34)]}
PHOTO = ("photo.png", 1600, 2400)
STEPS = [("country", []), ("map", []), ("zoom", None), ("name", []), ("photo", [])]
SANTORINI = {"name": "Santorini", "country": "Greece", "lat": 36.4, "lon": 25.43}
EMPTY_CORNER_SHARE = 0.15               # a tilted scene's black corners: triangles with legs this share of each side
BIKINI_ATOLL = {"name": "Bikini Atoll", "country": "Marshall Islands", "lat": 11.6018, "lon": 164.9975}   # in open sea
LAKE_NYOS = {"name": "Lake Nyos", "country": "Cameroon", "lat": 6.441, "lon": 10.298}   # inland, far from any coast
INLAND_PICTURE_KM = (48, 24, 12)        # the Lake Nyos Short's pictures from space: round the lake 48 km show Cameroon only
ARAL_SEA = {"name": "Moynaq", "country": "Kazakhstan and Uzbekistan", "lat": 45.0, "lon": 59.6}   # inland, on a border, no coast
ARAL_PICTURE_KM = (480, 290, 145)       # the Aral Sea Short's pictures from space (the third only fills the list's length)
MONTSERRAT = {"name": "Plymouth", "country": "Montserrat", "lat": 16.7064, "lon": -62.2158}   # a small island, other land in view
SMALL_ISLAND_PICTURE_KM = (24, 12, 6)   # the Plymouth Short's pictures from space
MARTINIQUE = {"name": "Saint-Pierre", "country": "Martinique", "lat": 14.742, "lon": -61.176}   # an island a tenth of its map's ground
MARTINIQUE_PICTURE_KM = (40, 20, 10)    # the Saint-Pierre Short's pictures from space (the third only fills the list's length)
HASHIMA = {"name": "Hashima", "country": "Japan", "lat": 32.6278, "lon": 129.7383}   # off a narrow, rugged peninsula
HASHIMA_PICTURE_KM = (22, 10, 5)        # the Hashima Short's pictures from space (the third only fills the list's length)
PENINSULA_TIP_KM = (1.5, 5.0)           # a spot inside the peninsula's tip, this far east and south of the island: sea in the coarse data
OPEN_SEA_KM = (-5.0, 0.0)               # a spot in the open sea, west of the island
NEAR_MAP_KM_ACROSS = 60                 # the drawn map is read at both spots once it shows less ground than this
SAMPLE_SECONDS = 0.25
SEA_ONLY_KM_ACROSS = 2000               # round Bikini Atoll the frame holds no land once it shows less ground than this
MAX_SEA_ALONE_SECONDS = 0.5             # how long the dive may show the earth's photo of empty sea before the first picture
RISE_ANIMATIONS = 4                     # a closing rise: a pause and its sentence, as long as a closing scene
RISE_HOLD_SECONDS = 2.0                 # the rise ends on the whole earth held still this long (constitution rule 17)
STILL_TOLERANCE = 0.005                 # the share the ground across the frame may change while the earth is held still
MIN_RISE_CHANGE_PER_SECOND = 0.05       # before its hold a rise changes the ground across the frame at least this share each second
MAX_FLAT_SEA_SHARE = 0.9                # under SEA_ONLY_KM_ACROSS the earth's empty sea is at most this share of what is seen
READ_SCRIPT = """
  const end = %(end)s;
  const states = [];
  const readBox = (element) => { const box = element.getBoundingClientRect(); return [box.left, box.top, box.right, box.bottom]; };
  for (let time = 0.05; time < end; time += %(step)s) {
    await window.D2V.seek(time);
    const state = window.placeDiveState;
    states.push({time, layers: state.layers, frame: state.frame, isOpenSea: state.isOpenSea, kmAcross: state.kmAcross, marker: state.marker,
                 words: [["country", "tag"], ["name", "name-tag"]].map(([name, id]) => {
                   const element = document.getElementById(id);
                   return {name, shown: Number(element.style.opacity), box: readBox(element), size: parseFloat(getComputedStyle(element).fontSize)}; })});
  }
  return states;
"""
READ_MAP_SPOT_SCRIPT = """
  const [eastKm, southKm] = %(spot)s;
  const colours = [];
  for (let time = 0.05; time < %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const state = window.placeDiveState;
    if (state.kmAcross < %(near)s && state.layers.some((layer) => layer.id === "map")) {
      const pixelsPerKm = state.frame.width / state.kmAcross;
      const context = document.getElementById("mapCanvas").getContext("2d");
      const [red, green, blue] = context.getImageData(Math.round(state.place.x + eastKm * pixelsPerKm),
                                                      Math.round(state.place.y + southKm * pixelsPerKm), 1, 1).data;
      colours.push({time, kmAcross: state.kmAcross, red, green, blue});
    }
  }
  return colours;
"""


@lru_cache(maxsize=None)
def _write_pictures(frame_name: str,
                    has_empty_corners: bool = False) -> Path:
    """Give me a folder holding the frame's pictures from space and the photo, each a plain colour of its own size; with
    `has_empty_corners` the first picture is a satellite scene tilted inside black no-data corners."""

    folder = Path(tempfile.mkdtemp())
    for number, (name, width, height, _) in enumerate(PICTURES[frame_name]):
        picture = Image.new(mode="RGB", size=(width, height), color=(30 + 40 * number, 60, 90))
        if has_empty_corners and number == 0:
            leg_x, leg_y = round(width * EMPTY_CORNER_SHARE), round(height * EMPTY_CORNER_SHARE)
            draw = ImageDraw.Draw(picture)
            for corner_x, corner_y, step_x, step_y in ((0, 0, 1, 1), (width, 0, -1, 1), (0, height, 1, -1), (width, height, -1, -1)):
                draw.polygon([(corner_x, corner_y), (corner_x + step_x * leg_x, corner_y), (corner_x, corner_y + step_y * leg_y)], fill=(0, 0, 0))
        picture.save(folder / name)
    Image.new(mode="RGB", size=PHOTO[1:], color=(200, 180, 150)).save(folder / PHOTO[0])

    return folder


def _build_scene(frame_name: str,
                 picture_list: list[dict],
                 where: dict = SANTORINI,
                 has_map: bool = True,
                 is_rising: bool = False) -> tuple[dict, list[list[dict]]]:
    """Give me the scene's data and its animations' events: one animation per step, a zoom for each picture; `where` is the
    place's name, country and point, and `has_map` leaves the `map` step out when false. With `is_rising` the scene is a
    closing rise: one `rise` step on the first of RISE_ANIMATIONS animations, no photo."""

    if is_rising:
        return {**where, "pictures": picture_list}, [[{"action": "rise", "targets": []}]] + [[] for _ in range(RISE_ANIMATIONS - 1)]
    data = {**where, "pictures": picture_list, "photo": {"src": f"resource:{PHOTO[0]}"}}
    animation_events = [[{"action": "country", "targets": []}]] + ([[{"action": "map", "targets": []}]] if has_map else [])
    animation_events += [[{"action": "zoom", "targets": [picture["id"]]}] for picture in picture_list]
    animation_events[-1].append({"action": "name", "targets": []})
    animation_events.append([{"action": "photo", "targets": []}])

    return data, animation_events


def _build_timeline(frame_name: str,
                    picture_list: list[dict],
                    where: dict = SANTORINI,
                    has_map: bool = True,
                    has_empty_corners: bool = False,
                    is_rising: bool = False) -> tuple[dict, dict, float]:
    """Compile the scene through the program's own step; give me its timeline with each event's start placed, the look the page
    is drawn in and the scene's length."""

    data, animation_events = _build_scene(frame_name=frame_name, picture_list=picture_list, where=where, has_map=has_map,
                                          is_rising=is_rising)
    animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                      for number in range(1, len(animation_events) + 1)]
    spec = {"template": "place_dive", "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(animation_events, start=1)]}
    plan = ScenePlanRequest(template="place_dive", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures(frame_name, has_empty_corners))
    duration = SECONDS_PER_ANIMATION * len(animation_events) + 0.6
    frame = page_probe.TALL if frame_name == "tall" else page_probe.WIDE
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-dive", "duration": duration, "animations": animation_list},
                                                                 frame, 15, plan)
    harness.check(f"{frame_name}: the dive scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style("whiteboard")
    look = dict(page_probe.theme.STYLES["whiteboard"])
    look["NAME"] = "whiteboard"
    look["HEADER"] = page_probe.theme.find_header_colour()

    return placed, look, duration


def _read_states(frame_name: str,
                 picture_list: list[dict],
                 where: dict = SANTORINI,
                 has_map: bool = True,
                 has_empty_corners: bool = False,
                 is_rising: bool = False) -> dict:
    """Open the scene's page and give me the page's answer: its state every SAMPLE_SECONDS under `value`, or its refusal under
    `error`."""

    placed, look, duration = _build_timeline(frame_name=frame_name, picture_list=picture_list, where=where, has_map=has_map,
                                             has_empty_corners=has_empty_corners, is_rising=is_rising)
    script = READ_SCRIPT % {"end": duration - 0.6, "step": SAMPLE_SECONDS}
    (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                           "expression": f"async () => {{{script}}}"}])

    return result


def _make_picture_list(frame_name: str) -> list[dict]:
    return [{"id": Path(name).stem, "src": f"resource:{name}", "width_km": km} for name, _, _, km in PICTURES[frame_name]]


def _read_both() -> dict[str, list[dict]]:
    found = {}
    for frame_name in ("tall", "wide"):
        result = _read_states(frame_name=frame_name, picture_list=_make_picture_list(frame_name))
        harness.check(f"{frame_name}: the dive page draws its scene", "value" in result, str(result.get("error"))[:600])
        if "value" in result:
            found[frame_name] = result["value"]

    return found


@lru_cache(maxsize=None)
def _cached_states() -> tuple[tuple[str, tuple], ...]:
    return tuple((name, tuple(states)) for name, states in _read_both().items())


def test_each_layer_comes_up_in_the_order_of_its_words():
    for frame_name, states in _cached_states():
        shown_order = []
        for state in states:
            top = state["layers"][-1]["id"] if state["layers"][-1]["alpha"] >= 0.999 else None
            if top and (not shown_order or shown_order[-1] != top):
                shown_order.append(top)
        # round Santorini the wide frame's first picture shows 300 km, 96.5 percent of it sea: there the drawn map is left out
        map_list = [] if frame_name == "wide" else ["map"]
        expected = ["earth", *map_list, *[Path(name).stem for name, _, _, _ in PICTURES[frame_name]], "photo"]
        harness.check(f"{frame_name}: the earth, the map, each picture and the photo fill the frame one after another, in order",
                      shown_order == expected, f"{shown_order} against {expected}")


def test_two_pictures_show_together_only_while_one_comes_up_and_a_picture_always_covers_the_frame():
    for frame_name, states in _cached_states():
        stacked = [state for state in states if len(state["layers"]) > 2
                   or (len(state["layers"]) == 2 and min(layer["alpha"] for layer in state["layers"]) >= 0.999)]
        harness.check(f"{frame_name}: at most two layers are drawn, the upper one coming up over the lower",
                      stacked == [], str([(state["time"], state["layers"]) for state in stacked][:3]))
        uncovered = []
        for state in states:
            width, height = state["frame"]["width"], state["frame"]["height"]
            for layer in state["layers"]:
                rect = layer["rect"]
                if rect and not (rect["left"] <= COVER_TOLERANCE_PX and rect["top"] <= COVER_TOLERANCE_PX
                                 and rect["left"] + rect["width"] >= width - COVER_TOLERANCE_PX
                                 and rect["top"] + rect["height"] >= height - COVER_TOLERANCE_PX):
                    uncovered.append((state["time"], layer["id"], rect))
        harness.check(f"{frame_name}: every picture on screen covers the whole frame", uncovered == [], str(uncovered[:3]))


def test_no_picture_is_drawn_over_two_screen_pixels_per_picture_pixel():
    for frame_name, states in _cached_states():
        blurred = [(state["time"], layer["id"], round(layer["enlargement"], 3)) for state in states for layer in state["layers"]
                   if layer["rect"] is not None and layer["id"] != "photo" and layer["enlargement"] > MAX_ENLARGE + ENLARGE_TOLERANCE]
        harness.check(f"{frame_name}: no picture from space is enlarged more than {MAX_ENLARGE} times", blurred == [], str(blurred[:3]))


def test_a_dive_onto_an_atoll_in_open_sea_goes_from_the_earth_straight_into_the_first_picture_defect():
    # Defect: a dive onto Bikini Atoll showed about 2 s of flat light-blue water with one dot between the earth and the first
    # picture from space, with a `map` step and without one: the fall crossed the drawn map, which over open sea is one colour.
    # Fix: where the ground round the place is sea, the earth's photo stays until the first picture covers the frame, and the
    # drawn map is never shown.
    for has_map in (True, False):
        result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall"), where=BIKINI_ATOLL, has_map=has_map)
        harness.check(f"the atoll dive draws its scene (map step: {has_map})", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        states = result["value"]
        harness.check(f"the atoll is taken for a place in open sea (map step: {has_map})", all(state.get("isOpenSea") for state in states), "")
        map_times = [round(state["time"], 2) for state in states if any(layer["id"] == "map" for layer in state["layers"])]
        harness.check(f"the flat drawn map is never shown (map step: {has_map})", map_times == [], str(map_times[:6]))
        first = Path(PICTURES["tall"][0][0]).stem
        before_first = [state for state in states if not any(layer["id"] == first and layer["alpha"] >= 0.999 for layer in state["layers"])
                        and not any(layer["id"] not in ("earth", first) for layer in state["layers"])]
        bare = [round(state["time"], 2) for state in before_first if not any(layer["id"] == "earth" and layer["alpha"] >= 0.999 for layer in state["layers"])]
        harness.check(f"until the first picture is fully up the earth's photo is drawn whole, never faded (map step: {has_map})",
                      bare == [], str(bare[:6]))


def test_a_dive_and_a_rise_onto_a_place_deep_in_one_country_never_show_the_flat_drawn_map_defect():
    # Defect: the Lake Nyos fall and its closing rise each showed about 1.5 s of flat beige with one dot, with no `map` step: the
    # page drew its own map between the earth and the first picture from space, and round the lake it is all one country.
    # Fix: where the drawn map would be one colour when the first picture takes over, the earth's photo stays until it covers.
    picture_list = _make_picture_list("tall")
    for picture, width_km in zip(picture_list, INLAND_PICTURE_KM):
        picture["width_km"] = width_km
    for has_map, is_rising in ((False, False), (True, False), (False, True)):
        result = _read_states(frame_name="tall", picture_list=picture_list, where=LAKE_NYOS, has_map=has_map, is_rising=is_rising)
        case = f"map step: {has_map}, rise: {is_rising}"
        harness.check(f"the inland dive draws its scene ({case})", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        states = result["value"]
        map_times = [round(state["time"], 2) for state in states if any(layer["id"] == "map" for layer in state["layers"])]
        harness.check(f"the flat drawn map is never shown ({case})", map_times == [], str(map_times[:6]))
        first = picture_list[0]["id"]
        before_first = [state for state in states if not any(layer["id"] == first and layer["alpha"] >= 0.999 for layer in state["layers"])
                        and not any(layer["id"] not in ("earth", first) for layer in state["layers"])]
        bare = [round(state["time"], 2) for state in before_first if not any(layer["id"] == "earth" and layer["alpha"] >= 0.999 for layer in state["layers"])]
        harness.check(f"until the first picture is fully up the earth's photo is drawn whole, never faded ({case})", bare == [], str(bare[:6]))


def test_a_dive_and_a_rise_onto_a_small_island_near_other_land_never_show_the_drawn_map_defect():
    # Defect: the Plymouth fall and its closing rise each showed about 2 s of a flat light blue screen with one small island and a
    # dot: Montserrat was not taken for open sea, since the open-sea test sampled only where the earth fades, and there other
    # islands and South America still filled the frame. Fix: the ground is also sampled where the drawn map would take over.
    # Defect: the Saint-Pierre fall and its rise showed Martinique as a crude beige outline in flat blue for about 1 s each: with
    # its neighbours it is a tenth of that map, over the open sea's 5 percent. Fix: the map needs 15 percent of land there.
    for where, width_list in ((MONTSERRAT, SMALL_ISLAND_PICTURE_KM), (MARTINIQUE, MARTINIQUE_PICTURE_KM)):
        picture_list = _make_picture_list("tall")
        for picture, width_km in zip(picture_list, width_list):
            picture["width_km"] = width_km
        for is_rising in (False, True):
            result = _read_states(frame_name="tall", picture_list=picture_list, where=where, has_map=False, is_rising=is_rising)
            case = f"{where['country']}, rise: {is_rising}"
            harness.check(f"the fall onto the small island draws its scene ({case})", "value" in result, str(result.get("error"))[:600])
            if "value" not in result:
                continue
            map_times = [round(state["time"], 2) for state in result["value"] if any(layer["id"] == "map" for layer in state["layers"])]
            harness.check(f"the flat drawn map is never shown ({case})", map_times == [], str(map_times[:6]))


def test_a_dive_and_a_rise_draw_a_rugged_coast_in_its_real_shape_near_the_ground_defect():
    # Defect: the Hashima fall and its closing rise each showed about 1.5 s of a crude beige kite in flat blue, since the map's
    # coarse coast has one point every few kilometres. Fix: near the ground the map is drawn from the finest coast data.
    # Defect: that data's smallest island, four points on one spot, was filled as the whole earth, so the sea was painted as land.
    # Fix: a piece of land larger than half the earth is left out.
    picture_list = _make_picture_list("tall")
    for picture, width_km in zip(picture_list, HASHIMA_PICTURE_KM):
        picture["width_km"] = width_km
    for is_rising in (False, True):
        placed, look, duration = _build_timeline(frame_name="tall", picture_list=picture_list, where=HASHIMA, is_rising=is_rising)
        for spot_name, spot, is_land in (("the peninsula's tip", PENINSULA_TIP_KM, True), ("the open sea", OPEN_SEA_KM, False)):
            script = READ_MAP_SPOT_SCRIPT % {"spot": list(spot), "end": duration - 0.6, "step": SAMPLE_SECONDS / 5, "near": NEAR_MAP_KM_ACROSS}
            (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                                   "expression": f"async () => {{{script}}}"}])
            colour_list = result.get("value") or []
            harness.check(f"the drawn map is seen near the ground at {spot_name} (rise: {is_rising})", colour_list != [],
                          str(result.get("error"))[:600])
            wrong_list = [colour for colour in colour_list if (colour["red"] > colour["blue"]) != is_land]
            harness.check(f"{spot_name} is drawn as {'land' if is_land else 'sea'} (rise: {is_rising})", wrong_list == [], str(wrong_list[:3]))


def test_a_dive_and_a_rise_onto_an_inland_place_on_a_border_never_show_the_drawn_map_defect():
    # Defect: the Aral Sea fall and its closing rise each showed about 1.5 s of two flat beige tones, a dashed border and one
    # dot: the map was taken for drawn because two countries share the frame there, though no sea or coast is in view.
    # Fix: the drawn map is left out wherever it shows no sea when the first picture takes over, whatever the countries.
    picture_list = _make_picture_list("tall")
    for picture, width_km in zip(picture_list, ARAL_PICTURE_KM):
        picture["width_km"] = width_km
    for has_map, is_rising in ((True, False), (False, True)):
        result = _read_states(frame_name="tall", picture_list=picture_list, where=ARAL_SEA, has_map=has_map, is_rising=is_rising)
        case = f"map step: {has_map}, rise: {is_rising}"
        harness.check(f"the border dive draws its scene ({case})", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        map_times = [round(state["time"], 2) for state in result["value"] if any(layer["id"] == "map" for layer in state["layers"])]
        harness.check(f"the drawn map with no sea is never shown ({case})", map_times == [], str(map_times[:6]))


def test_a_dive_onto_an_atoll_crosses_the_empty_sea_in_half_a_second_defect():
    # Defect: the Bikini Atoll dive showed about 1 s of almost empty dark ocean with a pin before the first picture from space,
    # because the zoom slowed down at its end, which over open sea is the stretch where the earth's photo shows only sea.
    # Fix: over open sea the zoom into the first picture eases in: slow while the land round it still shows, fast over the sea.
    # Defect, again: a long Bikini Atoll video whose dive had a `map` step showed about 5 s of that dark ocean with one pin, since
    # the map step's move fell to the map's scale over the sea and the camera sank there until the next word.
    # Fix: over open sea a `map` step moves nothing; the earth stays until the first zoom crosses the sea.
    for has_map in (False, True):
        result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall"), where=BIKINI_ATOLL, has_map=has_map)
        harness.check(f"the atoll dive draws its scene (map step: {has_map})", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        sea_alone = [round(state["time"], 2) for state in result["value"]
                     if [layer["id"] for layer in state["layers"]] == ["earth"] and state["kmAcross"] < SEA_ONLY_KM_ACROSS]
        harness.check(f"the earth's photo is shown alone under {SEA_ONLY_KM_ACROSS} km across for at most {MAX_SEA_ALONE_SECONDS} s "
                      f"(map step: {has_map})", len(sea_alone) * SAMPLE_SECONDS <= MAX_SEA_ALONE_SECONDS, str(sea_alone))


def test_a_closing_rise_opens_on_the_closest_picture_and_ends_on_the_whole_earth_held_still():
    # The owner asked for a new closing scene; one design runs the opening's fall backwards: the camera rises from the closest
    # picture from space, through each wider one, out to the whole earth with the pin on the place, and holds it still.
    result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall"), where=BIKINI_ATOLL, is_rising=True)
    harness.check("the closing rise draws its scene", "value" in result, str(result.get("error"))[:600])
    if "value" not in result:
        return
    states = result["value"]
    shown_order = []
    for state in states:
        top = state["layers"][-1]["id"] if state["layers"][-1]["alpha"] >= 0.999 else None
        if top and (not shown_order or shown_order[-1] != top):
            shown_order.append(top)
    expected = [*reversed([Path(name).stem for name, _, _, _ in PICTURES["tall"]]), "earth"]
    harness.check("the rise opens on the closest picture and shows each wider one, then the earth, in that order",
                  shown_order == expected, f"{shown_order} against {expected}")
    scene_end = SECONDS_PER_ANIMATION * RISE_ANIMATIONS + 0.6     # _build_timeline's scene length
    held = [state for state in states if state["time"] >= scene_end - RISE_HOLD_SECONDS]
    harness.check(f"the last {RISE_HOLD_SECONDS} s show the earth alone", all([layer["id"] for layer in state["layers"]] == ["earth"] for state in held),
                  str([(state["time"], [layer["id"] for layer in state["layers"]]) for state in held][:4]))
    widths = [state["kmAcross"] for state in held]
    harness.check(f"the earth holds still over its last {RISE_HOLD_SECONDS} s", bool(widths) and max(widths) <= min(widths) * (1 + STILL_TOLERANCE),
                  str([round(width) for width in widths]))
    harness.check("the pin stands on the place on the held earth", bool(held) and all(state["marker"] > 0.99 for state in held),
                  str([state["marker"] for state in held][:4]))
    harness.check("the earth at the end shows more ground than the frame's width of the widest picture",
                  bool(widths) and min(widths) > PICTURES["tall"][0][3], str(widths[:2]))


def test_a_closing_rise_moves_the_camera_from_its_first_second_defect():
    # Defect: the Bikini Atoll closing rise held the atoll from space still for 4.5 s, then rose to the earth in its last 2 s:
    # after the fall's last close-in the camera only sank 2.5 percent a second, and the rise played that stretch first.
    # Fix: in a rise the last picture's close-in lasts until the hold, at an even pace, so the camera pulls back all along.
    result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall")[:1], where=BIKINI_ATOLL, is_rising=True)
    harness.check("the one-picture rise draws its scene", "value" in result, str(result.get("error"))[:600])
    if "value" not in result:
        return
    states = result["value"]
    on_picture = [state for state in states if len(state["layers"]) == 1 and state["layers"][0]["rect"] is not None]
    per_second = round(1 / SAMPLE_SECONDS)
    changes = [(round(earlier["time"], 2), round(abs(later["kmAcross"] / earlier["kmAcross"] - 1), 3))
               for earlier, later in zip(on_picture, on_picture[per_second:]) if abs(later["time"] - earlier["time"] - 1) < 0.01]
    harness.check("the rise shows its picture alone for some seconds before it rises out of it", len(changes) >= 3, str(changes))
    slow = [change for change in changes if change[1] < MIN_RISE_CHANGE_PER_SECOND]
    harness.check(f"on the picture the ground across the frame changes at least {MIN_RISE_CHANGE_PER_SECOND:.0%} every second",
                  slow == [], str(slow[:6]))


def test_a_dive_and_a_rise_over_open_sea_never_show_the_earths_empty_sea_alone_defect():
    # Defect: the Bikini Atoll fall showed 0.4 s, and its closing rise 0.7 s, of a dark blue screen with one pin: over open sea the
    # first picture from space came up only once it covered the frame, while the earth's photo under it was already empty sea.
    # Fix: over open sea the first picture comes up while the earth still shows, drawn at the size where it covers the frame, and
    # settles to the camera's own size by the end of its zoom.
    for is_rising in (False, True):
        result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall"), where=BIKINI_ATOLL, has_map=False,
                              is_rising=is_rising)
        harness.check(f"the atoll scene draws (rise: {is_rising})", "value" in result, str(result.get("error"))[:600])
        if "value" not in result:
            continue
        flat = []
        for state in result["value"]:
            ids = [layer["id"] for layer in state["layers"]]
            if state["kmAcross"] >= SEA_ONLY_KM_ACROSS or "earth" not in ids:
                continue
            sea_share = 1.0
            for layer in state["layers"][ids.index("earth") + 1:]:
                sea_share *= 1 - layer["alpha"]
            if sea_share > MAX_FLAT_SEA_SHARE:
                flat.append((round(state["time"], 2), round(state["kmAcross"]), round(sea_share, 2)))
        harness.check(f"under {SEA_ONLY_KM_ACROSS} km across a picture from space is always coming up over the empty sea (rise: {is_rising})",
                      flat == [], str(flat[:6]))


def test_a_rise_mixed_with_the_falls_own_steps_is_refused_by_name():
    placed, look, _ = _build_timeline(frame_name="tall", picture_list=_make_picture_list("tall"), where=BIKINI_ATOLL)
    placed["events"].append({**placed["events"][0], "action": "rise", "targets": []})
    (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                           "expression": "async () => Boolean(window.placeDiveState)"}])
    error = str(result.get("error", ""))
    harness.check("the page refuses a rise beside the fall's own steps, naming the rise", "`rise`" in error and "no other step" in error,
                  error[:400] or str(result)[:200])


def test_a_dive_onto_a_place_with_land_round_it_still_crosses_its_map():
    for frame_name, states in _cached_states():
        harness.check(f"{frame_name}: Santorini is not taken for a place in open sea", not any(state.get("isOpenSea") for state in states), "")
    # round Santorini the tall frame's first picture shows 150 km, 6 percent of it land: the drawn map is not one colour there
    tall_states = dict(_cached_states()).get("tall", ())
    harness.check("tall: the drawn map round Santorini is not taken for one colour", bool(tall_states)
                  and not any(state.get("isMapBare") for state in tall_states), "")


def _draw_without_pictures(where: dict,
                           event_list: list[tuple[int, dict]],
                           resolution: tuple[int, int]) -> dict:
    """Give me the page's answer for a dive with no picture from space, late in its scene: its state, or its refusal."""

    (result,) = page_probe.probe_results([page_probe.make_case(template="place_dive", data={**where, "pictures": []}, event_list=event_list,
                                                               script="return window.placeDiveState;", resolution=resolution)])

    return result


def test_a_dive_with_no_picture_from_space_ends_on_the_map_round_its_place_defect():
    # Defect: the last picture from space could not be removed, so a dive onto another place still ended on the example's island.
    # Fix: the pictures may be none: the fall ends on the drawn map, or on the earth's photo where that map is one flat colour.
    lisbon = {"name": "Lisbon", "country": "Portugal", "lat": 38.72, "lon": -9.14}
    event_list = [(1, {"action": "country", "targets": []}), (2, {"action": "map", "targets": []}), (3, {"action": "name", "targets": []})]
    for resolution in (page_probe.TALL, page_probe.WIDE):
        result = _draw_without_pictures(where=lisbon, event_list=event_list, resolution=resolution)
        state = result.get("value") or {}
        layer_list = [layer["id"] for layer in state.get("layers", [])]
        harness.check(f"{resolution}: the fall onto Lisbon ends on the map, its marker standing", layer_list == ["map"] and state["marker"] == 1,
                      str(result)[:400])
        harness.check(f"{resolution}: the map shows 300 to 600 km across", 300 <= state.get("kmAcross", 0) <= 600, str(state.get("kmAcross")))
    at_sea = _draw_without_pictures(where=BIKINI_ATOLL, event_list=event_list, resolution=page_probe.TALL)
    state = at_sea.get("value") or {}
    harness.check("an atoll's fall ends on the earth's photo, drawn sharp", [layer["id"] for layer in state.get("layers", [])] == ["earth"]
                  and state["layers"][0]["enlargement"] <= 2, str(at_sea)[:400])


def test_a_rise_with_no_picture_from_space_is_refused_in_plain_words():
    result = _draw_without_pictures(where=SANTORINI, event_list=[(1, {"action": "rise", "targets": []})], resolution=page_probe.TALL)
    error = str(result.get("error", ""))
    harness.check("the refusal says what is missing", "rises out of a picture from space" in error and "has none" in error, str(result)[:400])


def test_the_picture_on_top_is_marked_as_a_thing_to_pick_defect():
    # Defect: a click on the picture from space picked nothing. Fix: the picture on top carries its own mark, over the whole frame.
    example = web_template_contract_service.load_web_template_contracts()["place_dive"].example
    event_list = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
    script = ("return [...document.querySelectorAll('[data-field^=\"pictures\"]')].map((one) => [one.dataset.field, one.dataset.fieldText]);")
    case_list = [page_probe.make_case(template="place_dive", data=example["data"], event_list=event_list, script=script, time=time,
                                      resolution=page_probe.TALL) for time in (0.1, page_probe.LATE)]
    mark_list = [result.get("value", result.get("error")) for result in page_probe.probe_results(case_list)]
    harness.check("no picture is marked over the earth, the island at the end is", mark_list == [[], [["pictures.1", "pictures.1.src"]]],
                  str(mark_list)[:400])


def test_a_picture_from_space_with_empty_corners_in_the_part_shown_is_refused_by_name_defect():
    # Defect: a whole satellite scene, tilted inside its black no-data corners, showed grey triangles in the fall for about 2 s.
    # Fix: the page samples the part of each picture the dive shows and refuses one with empty corners there, by its name.
    result = _read_states(frame_name="tall", picture_list=_make_picture_list("tall"), has_empty_corners=True)
    error = str(result.get("error", ""))
    harness.check("the page refuses the picture with empty corners, naming it and saying how to fix it",
                  "region.png" in error and "empty corners" in error and "cut the picture inside the scene" in error,
                  error[:400] or str(result)[:200])


def test_the_sample_pictures_from_space_with_dark_sea_pass_the_empty_corner_check():
    example = web_template_contract_service.load_web_template_contracts()["place_dive"].example
    event_list = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
    (result,) = page_probe.probe_results([page_probe.make_case(template="place_dive", data=example["data"], event_list=event_list,
                                                               script="return Boolean(window.placeDiveState);", resolution=page_probe.TALL)])
    harness.check("the example's real pictures, with dark sea round the island, are drawn", result.get("value") is True,
                  str(result.get("error"))[:400])


def test_a_next_picture_with_too_little_ground_is_refused_by_name():
    # the tall island picture asked for after a region whose 2700 px show 400 km: at the hand-over the region would be
    # enlarged about 5 times
    picture_list = _make_picture_list("tall")
    picture_list[0]["width_km"] = 400
    result = _read_states(frame_name="tall", picture_list=picture_list)
    error = str(result.get("error", ""))
    harness.check("the page refuses a picture it would enlarge more than 2 times, naming it and the next picture",
                  "region" in error and "enlarged" in error and "island" in error, error[:400] or str(result)[:200])


def test_the_ground_a_refusal_asks_for_is_enough_defect():
    # Defect: the refusal asked for the ground missing at the first moment over the limit, 40.3 km for a picture of 40 km, so each new
    # width was refused again. Fix: it counts the picture's largest enlargement and asks for a width that is taken.
    picture_list = _make_picture_list("wide")
    picture_list[1]["width_km"] = round(picture_list[1]["width_km"] / 2)
    error = str(_read_states(frame_name="wide", picture_list=picture_list).get("error", ""))
    asked = re.search(r"must show at least (\d+) km", error)
    harness.check("the refusal names the ground the next picture must show", asked is not None, error[:400])
    if asked:
        picture_list[1]["width_km"] = int(asked.group(1))
        result = _read_states(frame_name="wide", picture_list=picture_list)
        harness.check(f"a next picture of {asked.group(1)} km is drawn", "value" in result, str(result.get("error"))[:400])


YAOUNDE = {"name": "Yaoundé", "lat": 3.848, "lon": 11.502}   # Cameroon's capital, 315 km from Lake Nyos
YOLA = {"name": "Yola", "lat": 9.203, "lon": 12.495}          # a Nigerian city about 390 km northeast of Lake Nyos
NGAOUNDERE = {"name": "Ngaoundéré", "lat": 7.327, "lon": 13.584}  # a Cameroonian city about 375 km east of Lake Nyos
WUM = {"name": "Wum", "lat": 6.383, "lon": 10.067}            # the town 30 km west of the lake
KALAUPAPA = {"name": "Kalaupapa", "country": "United States", "lat": 21.19, "lon": -156.98}   # on an island in open sea
LOS_ANGELES = {"name": "Los Angeles", "lat": 34.05, "lon": -118.24}   # about 4,000 km from Kalaupapa, over the sea


def _build_city_timeline(city: dict, place: dict = LAKE_NYOS) -> tuple[dict, dict, float]:
    """Compile a tall dive onto the place with a `city` step after the country: country, city, the three pictures, the name."""

    picture_list = _make_picture_list("tall")
    for picture, width_km in zip(picture_list, INLAND_PICTURE_KM):
        picture["width_km"] = width_km
    data = {**place, "pictures": picture_list, "city": city}
    animation_events = [[{"action": "country", "targets": []}], [{"action": "city", "targets": []}]]
    animation_events += [[{"action": "zoom", "targets": [picture["id"]]}] for picture in picture_list]
    animation_events[-1].append({"action": "name", "targets": []})
    animation_list = [{"index": number, "start": SECONDS_PER_ANIMATION * (number - 1), "end": SECONDS_PER_ANIMATION * number}
                      for number in range(1, len(animation_events) + 1)]
    spec = {"template": "place_dive", "header": "", "web_data": data,
            "animations": [{"animation": number, "events": events} for number, events in enumerate(animation_events, start=1)]}
    plan = ScenePlanRequest(template="place_dive", cast_dict={}, on_screen_dict={}, resource_dir=_write_pictures("tall"))
    duration = SECONDS_PER_ANIMATION * len(animation_events) + 0.6
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-dive", "duration": duration, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check(f"the dive with the city {city['name']} compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style("whiteboard")
    look = dict(page_probe.theme.STYLES["whiteboard"])
    look["NAME"] = "whiteboard"
    look["HEADER"] = page_probe.theme.find_header_colour()

    return placed, look, duration


CITY_SCRIPT = """
  const states = [];
  for (let time = 0.05; time < %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const state = window.placeDiveState;
    states.push({time, city: state.city, tag: state.tag, layers: state.layers});
  }
  return states;
"""


def test_where_a_place_is_shows_the_nearest_city_a_viewer_knows_and_the_way_to_it_defect():
    # Defect: a place Short said only "the green hills of the country's northwest": the dive could show the country and the
    # place, never the city a viewer knows and how far it is, which the place style asks for. Fix: a `city` step closes in until
    # the city stands beside the place, lands a dot with its name on it and draws a dashed line to the place.
    placed, look, duration = _build_city_timeline(city=YAOUNDE)
    script = CITY_SCRIPT % {"end": duration - 0.6, "step": SAMPLE_SECONDS}
    (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                           "expression": f"async () => {{{script}}}"}])
    harness.check("the dive with a city draws its scene", "value" in result, str(result.get("error"))[:600])
    states = result.get("value", [])
    city_start = SECONDS_PER_ANIMATION
    shown = [state for state in states if state["city"] and state["city"]["shown"] > 0.99]
    # in a 3 s sentence before the next zoom; the build's reading-time check holds the name to its own limit in a real scene
    harness.check("the city's dot, line and name stand whole for at least 1.5 s", len(shown) * SAMPLE_SECONDS >= 1.5, str(len(shown)))
    harness.check("nothing of the city shows before its word", all(not state["city"] or state["city"]["shown"] == 0
                                                                     for state in states if state["time"] < city_start), "")
    harness.check("the city stands at least 90 px from the place while it shows", all(state["city"]["distancePx"] >= 90 for state in shown),
                  str([round(state["city"]["distancePx"]) for state in shown][:4]))
    safe_left, safe_top, safe_right, safe_bottom = TALL_SAFE_BOX
    outside = [(round(state["time"], 2), state["city"]["tagBox"]) for state in shown
               if state["city"]["tagBox"]["left"] < safe_left or state["city"]["tagBox"]["right"] > safe_right
               or state["city"]["tagBox"]["top"] < safe_top or state["city"]["tagBox"]["bottom"] > safe_bottom]
    harness.check("the city's name stays inside the part of a Short a phone shows", outside == [], str(outside[:3]))
    harness.check("the country's name has gone while the city's name stands", all(state["tag"] < 0.01 for state in shown),
                  str([round(state["tag"], 2) for state in shown][:4]))
    first = INLAND_PICTURE_KM and _make_picture_list("tall")[0]["id"]
    after_first = [round(state["time"], 2) for state in states
                   if any(layer["id"] == first and layer["alpha"] >= 0.999 for layer in state["layers"]) and state["city"]["shown"] > 0]
    harness.check("the city goes as the first picture from space is up", after_first == [], str(after_first[:4]))
    blurred = [(round(state["time"], 2), layer["id"]) for state in states for layer in state["layers"]
               if layer["rect"] is not None and layer["enlargement"] > MAX_ENLARGE + ENLARGE_TOLERANCE]
    harness.check("no picture from space is enlarged more than 2 times with the city step", blurred == [], str(blurred[:3]))
    findings = page_probe.find_scene_check_findings(timeline=placed, style=look)
    harness.check("the build's scene check finds nothing on the dive with a city", findings == [],
                  str([finding.as_dict() for finding in findings])[:900])


def test_a_city_far_over_the_sea_stands_inside_the_frame_and_goes_before_the_next_zoom_defect():
    # Defect: in the Kalaupapa Short the dot of Los Angeles lay outside the tall frame, and the zoom that followed carried its
    # name out over the frame's top. Fix: the earth starts small enough to hold a far city, and the city has gone when the next move starts.
    for place, city in ((KALAUPAPA, LOS_ANGELES), (LAKE_NYOS, YAOUNDE)):
        placed, look, duration = _build_city_timeline(city=city, place=place)
        script = CITY_SCRIPT % {"end": duration - 0.6, "step": 0.1}
        (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                               "expression": f"async () => {{{script}}}"}])
        states = result.get("value", [])
        whole = [state for state in states if state["city"]["shown"] > 0.99]
        harness.check(f"{city['name']} stands whole for at least 1.5 s", len(whole) * 0.1 >= 1.5, f"{len(whole)} {str(result.get('error'))[:400]}")
        width, height = page_probe.TALL
        outside = [(round(state["time"], 1), [round(side) for side in state["city"]["point"]]) for state in states if state["city"]["shown"] > 0
                   and not (0 < state["city"]["point"][0] < width and 0 < state["city"]["point"][1] < height)]
        harness.check(f"the dot of {city['name']} is inside the frame whenever it shows", outside == [], str(outside[:3]))
        carried = [(round(state["time"], 1), round(state["city"]["tagBox"]["top"])) for state in states if state["city"]["shown"] > 0
                   and not (0 <= state["city"]["tagBox"]["top"] and state["city"]["tagBox"]["bottom"] <= height)]
        harness.check(f"the name {city['name']} is inside the frame whenever it shows", carried == [], str(carried[:3]))
        next_move = 2 * SECONDS_PER_ANIMATION
        late = [round(state["time"], 1) for state in states if state["time"] > next_move + 0.05 and state["city"]["shown"] > 0]
        harness.check(f"{city['name']} has gone when the next zoom starts", late == [], str(late[:3]))
        back = [round(state["time"], 1) for state in states if whole and state["time"] > whole[0]["time"] and state["tag"] > 0.01]
        harness.check(f"the country's name does not come back after {city['name']}", back == [], str(back[:3]))


MARKER_OVERLAP_SCRIPT = """
  const overlaps = [];
  let shownCount = 0;
  for (let time = 0.05; time < %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const city = window.placeDiveState.city;
    if (!city || city.shown < 0.99) {
      continue;
    }
    shownCount += 1;
    const ring = document.querySelector("#marker .ring").getBoundingClientRect();
    if (city.tagBox.left < ring.right && city.tagBox.right > ring.left && city.tagBox.top < ring.bottom && city.tagBox.bottom > ring.top) {
      overlaps.push([Math.round(time * 100) / 100, Math.round(city.tagBox.top), Math.round(ring.top), Math.round(ring.bottom)]);
    }
  }
  return {shownCount, overlaps};
"""


def test_a_citys_name_never_covers_the_places_marker_defect():
    # Defect: in the Villa Epecuén Short the name "Buenos Aires" lay over the town's own marker and the line between them, since
    # the city lies north of the town. Fix: a city above the place has its name over its dot, and every name keeps clear of the marker.
    for city in (YOLA, YAOUNDE, NGAOUNDERE):
        placed, look, duration = _build_city_timeline(city=city)
        script = MARKER_OVERLAP_SCRIPT % {"end": duration - 0.6, "step": SAMPLE_SECONDS}
        (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                               "expression": f"async () => {{{script}}}"}])
        value = result.get("value", {"shownCount": 0, "overlaps": []})
        harness.check(f"the name {city['name']} stands on screen", value["shownCount"] > 0, str(result.get("error"))[:400])
        harness.check(f"the name {city['name']} never lies over the place's marker", value["overlaps"] == [], str(value["overlaps"][:3]))


def test_a_city_too_near_the_place_to_stand_apart_is_refused_by_name():
    placed, look, _ = _build_city_timeline(city=WUM)
    (result,) = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": 0.0,
                                           "expression": "async () => Boolean(window.placeDiveState)"}])
    error = str(result.get("error", ""))
    harness.check("the page refuses a city 30 km away, naming it", "Wum" in error and "too near" in error, error[:400] or str(result)[:200])


def test_the_builds_scene_check_finds_nothing_on_the_dive_tall_and_wide():
    for frame_name in ("tall", "wide"):
        placed, look, _ = _build_timeline(frame_name=frame_name, picture_list=_make_picture_list(frame_name))
        findings = page_probe.find_scene_check_findings(timeline=placed, style=look)
        harness.check(f"{frame_name}: the build's scene check finds nothing on the dive", findings == [],
                      str([finding.as_dict() for finding in findings])[:900])


def test_the_names_stay_where_a_short_shows_words_at_34_px_or_more():
    states = dict(_cached_states()).get("tall", ())
    safe_left, safe_top, safe_right, safe_bottom = TALL_SAFE_BOX
    # the place's name is the place tag, which constitution rule 8 lets stand from row 120, in the corner
    top_by_name = {"name": TAG_TOP_PX}
    outside = [(state["time"], word["name"], [round(side) for side in word["box"]]) for state in states for word in state["words"]
               if word["shown"] > 0.99 and (word["box"][0] < safe_left or word["box"][2] > safe_right
                                            or word["box"][1] < top_by_name.get(word["name"], safe_top) or word["box"][3] > safe_bottom)]
    harness.check("tall: the country's name stays between rows 240 and 1500, the place's tag from row 120, both 120 px from the sides",
                  outside == [], str(outside[:3]))
    small = sorted({(word["name"], word["size"]) for state in states for word in state["words"] if word["size"] < MIN_WORD_PX})
    harness.check(f"tall: the names are at least {MIN_WORD_PX} px", small == [], str(small))
    for name in ("country", "name"):
        harness.check(f"tall: the {name} label is shown at some moment of the scene",
                      any(word["shown"] > 0.99 for state in states for word in state["words"] if word["name"] == name), name)
