"""The way a photo tool's camera takes to the part it moves in on (`year_ruler`, `spotlight_photo`, `footage_mix`): that part travels
across the screen one way only, never down and then up or right and then left, and the photo never changes its size at one blow. The
page cases open a browser, so the unit run stops them as integration cases: `--integration` runs them."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

TURN_TOLERANCE_PX = 4                         # the slow push-in and rounding may carry a part back by this much
JUMP_TOLERANCE_SHARE = 0.012                  # a gentle move changes the photo's width by less than this between two frames
SAMPLE_SECONDS = 0.04
FIRST_FOCUS_AT = 3.0                          # the second animation's start in `page_probe.ANIMATION_LIST`
SECOND_FOCUS_AT = 6.0                         # the third one's
MOVE_SECONDS = 2.8                            # long enough for every tool's focus to end
LOW_BOX = {"x": 0.12, "y": 0.62, "w": 0.3, "h": 0.18}    # low in the photo: its way starts at the photo's edge
SMALL_BOX = {"x": 0.62, "y": 0.6, "w": 0.12, "h": 0.07}  # small: the camera comes as close as the photo stays sharp
READ_SCRIPT = """
  const states = [];
  for (let time = %(start)s; time <= %(end)s; time += %(step)s) {
    await window.D2V.seek(time);
    const photo = %(photo)s;
    states.push({time, left: photo.left, top: photo.top, width: photo.width, height: photo.height});
  }
  return states;
"""
PHOTO_BY_TOOL = {"year_ruler": "window.yearRulerState.photo", "spotlight_photo": "window.spotlightState.photoRect",
                 "footage_mix": "window.footageMixState.layers.at(-1).rect"}


@lru_cache(maxsize=None)
def _write_photo() -> str:
    """Give me the path of a photo with room to come more than twice as close."""

    path = Path(tempfile.mkdtemp()) / "photo.png"
    Image.new(mode="RGB", size=(4000, 6000), color=(90, 120, 150)).save(path)

    return str(path)


def _build_scene(tool: str,
                 box: dict,
                 next_box: dict | None = None) -> tuple[dict, list[tuple[int, dict]]]:
    """Give me the data and the events of a scene of `tool` that shows one photo, moves in on `box` at the second animation and, when
    given, on to `next_box` at the third."""

    box_list = [{"id": "first", **box}] + ([{"id": "second", **next_box}] if next_box else [])
    if tool == "year_ruler":
        frame = {"id": "home", "src": _write_photo(), "year": 1989, "focus": box, **({"focus_next": next_box} if next_box else {})}
        data = {"frames": [frame, {"id": "later", "src": _write_photo(), "year": 1994}]}
        first_event = {"action": "show", "targets": ["home"]}
        target_list = ["home", "home"]
    elif tool == "spotlight_photo":
        data = {"src": _write_photo(), "spots": box_list}
        first_event = {"action": "light_up", "targets": []}
        target_list = ["first", "second"]
    else:
        data = {"footage": [{"id": "photo", "kind": "photo", "src": _write_photo(), "move": "push_in", "boxes": box_list}]}
        first_event = {"action": "show", "targets": ["photo"]}
        target_list = ["first", "second"]
    focus_list = [(number, {"action": "focus", "targets": [target]}) for number, target in enumerate(target_list[:len(box_list)], start=2)]

    return data, [(1, first_event), *focus_list]


def _read_photo_places(tool: str,
                       box: dict,
                       next_box: dict | None,
                       start: float) -> list[dict]:
    """Open the scene's page in a tall frame and give me the photo's place at every step of the move that begins at `start`."""

    data, event_list = _build_scene(tool=tool, box=box, next_box=next_box)
    script = READ_SCRIPT % {"start": start - SAMPLE_SECONDS, "end": start + MOVE_SECONDS, "step": SAMPLE_SECONDS, "photo": PHOTO_BY_TOOL[tool]}
    (place_list,) = page_probe.probe([page_probe.make_case(tool, data, event_list, script, resolution=page_probe.TALL)])
    harness.check(f"{tool}: the page draws the move", bool(place_list), str(place_list)[:200])

    return place_list or []


def _measure_way_back(value_list: list[float]) -> float:
    """Give me how many pixels a value went against its whole way from first to last."""

    direction = 1 if value_list[-1] >= value_list[0] else -1
    farthest = value_list[0] * direction
    way_back = 0.0
    for value in value_list:
        farthest = max(farthest, value * direction)
        way_back = max(way_back, farthest - value * direction)

    return way_back


def _check_one_way(tool: str,
                   name: str,
                   box: dict,
                   place_list: list[dict]) -> None:
    for axis, start_key, size_key, box_size in (("up and down", "top", "height", "h"), ("left and right", "left", "width", "w")):
        share = box["y" if size_key == "height" else "x"] + box[box_size] / 2
        value_list = [place[start_key] + share * place[size_key] for place in place_list]
        way_back = _measure_way_back(value_list=value_list)
        harness.check(f"{tool}, {name}: the part goes one way only, {axis}", way_back <= TURN_TOLERANCE_PX,
                      f"{way_back:.0f} px back on a way from {value_list[0]:.0f} to {value_list[-1]:.0f} px")


def test_a_part_the_camera_moves_in_on_never_goes_down_and_then_up_defect():
    # Defect: a zoom on the low part of a house's photo pulled the house down 74 px and then up 231 px within 1.2 s, since the zoom
    # and the middle were mixed apart while the photo was held at its edge; on a zoom of more than twice, a part first ran outward.
    # Fix: the photo's whole place is mixed between the two views, so each of its points travels in a straight line.
    for tool in PHOTO_BY_TOOL:
        for name, box in (("a low part", LOW_BOX), ("a small part", SMALL_BOX)):
            place_list = _read_photo_places(tool=tool, box=box, next_box=None, start=FIRST_FOCUS_AT)
            _check_one_way(tool=tool, name=name, box=box, place_list=place_list)
            if place_list:
                harness.check(f"{tool}, {name}: the camera comes closer", place_list[-1]["width"] > place_list[0]["width"] * 1.15,
                              f"{place_list[0]['width']:.0f} then {place_list[-1]['width']:.0f} px wide")


def test_a_second_move_starts_from_the_size_the_photo_has_defect():
    # Defect: in `footage_mix` the slow push after a first focus was dropped the moment a second one began, so the photo jumped back
    # to a smaller size in one frame. Fix: each view keeps its own slow push, and a move starts from the view on the screen.
    for tool in PHOTO_BY_TOOL:
        place_list = _read_photo_places(tool=tool, box=LOW_BOX, next_box=SMALL_BOX, start=SECOND_FOCUS_AT)
        jump_list = [f"{before['time']:.2f} s: {before['width']:.0f} to {after['width']:.0f} px"
                     for before, after in zip(place_list, place_list[1:])
                     if abs(after["width"] / before["width"] - 1) > JUMP_TOLERANCE_SHARE and before["time"] <= SECOND_FOCUS_AT]
        harness.check(f"{tool}: the photo keeps its size as the second move starts", jump_list == [], str(jump_list[:3]))
        _check_one_way(tool=tool, name="the second part", box=SMALL_BOX, place_list=place_list)
