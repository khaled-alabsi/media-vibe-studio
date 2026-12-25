"""A photo whose face already fills the picture gets no zoom: the faces are found in the photo itself (`photo_face_service`), reach
the page in the scene's data, and the spotlight's camera draws back from such a face while only its light moves."""

import argparse
import contextlib
import io
import json
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from cli import face_find_command
from models.scene_plan_request import ScenePlanRequest
from schemas.visual_spec import VisualSpec
from services import photo_face_service
from services import timeline_compile_service

PHOTO_DIR = config.PLAYBOOK_ROOT / "studio" / "samples" / "who-is-sam-neill"
SAMPLE_MEDIA_STORE = config.PLAYBOOK_ROOT / "studio" / "samples" / "_media"   # a sample's pictures, each stored by its hash
CLOSE_PORTRAIT = "2022-knighthood-portrait.jpg"               # the face stands about half the tall frame high
FAR_PORTRAIT = "1989-nicole-kidman-2018-photo.jpg"            # head to waist, 2464 x 3752: the face stands under a third of the frame high
SCENE_SECONDS = 9.6


@lru_cache(maxsize=None)
def _photos() -> Path:
    """A folder with the sample's pictures under their own names, read from the store the samples keep them in."""

    names = json.loads((PHOTO_DIR / "media.json").read_text(encoding="utf-8"))
    folder = Path(tempfile.mkdtemp())
    for name, digest in names.items():
        shutil.copyfile(SAMPLE_MEDIA_STORE / digest, folder / name)

    return folder


ANIMATION_LIST = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 4)]
FACE_SPOT = {"id": "face", "x": 0.25, "y": 0.1, "w": 0.55, "h": 0.52, "person": True}
MOUTH_SPOT = {"id": "mouth", "x": 0.35, "y": 0.4, "w": 0.35, "h": 0.2}
EDGE_TOLERANCE = 0.002                                        # a drawn scale may differ by this much (rounding)


def _compile(template: str,
             web_data: dict,
             event_dict: dict[int, dict],
             resource_dir: Path | None = None) -> dict:
    """Compile a scene of three 3 second animations in a tall video; `event_dict` holds each animation's one event."""

    spec = {"template": template, "header": "Portrait", "web_data": web_data,
            "animations": [{"animation": number, "events": [event]} for number, event in event_dict.items()]}
    plan = ScenePlanRequest(template=template, cast_dict={}, on_screen_dict={}, resource_dir=resource_dir or _photos())
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec),
                                                                 scene={"slug": "s01-portrait", "duration": SCENE_SECONDS, "animations": ANIMATION_LIST},
                                                                 resolution=page_probe.TALL, fps=15, plan=plan)
    harness.check(f"the {template} scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))

    return timeline


def _read_states(timeline: dict,
                 expression: str,
                 time_list: list[float]) -> list[dict]:
    """Open the page on `timeline`, seek to each of `time_list` and give me what `expression` reads at each."""

    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{expression}}}"} for time in time_list])


def _compile_spotlight(photo: str,
                       spot_list: list[dict]) -> dict:
    """Compile a spotlight scene on `photo`: it lights up, the camera goes to the first spot, then to the second."""

    event_dict = {1: {"action": "light_up", "targets": []}, 2: {"action": "focus", "targets": [spot_list[0]["id"]]},
                  3: {"action": "focus", "targets": [spot_list[1]["id"]]}}

    return _compile(template="spotlight_photo", web_data={"src": f"resource:{photo}", "spots": spot_list}, event_dict=event_dict)


def test_a_face_is_found_where_it_stands_and_a_picture_with_none_gives_none():
    face_list = photo_face_service.find_photo_faces(photo=_photos() / CLOSE_PORTRAIT)
    harness.check("one face is found in the portrait", len(face_list) == 1, str(face_list))
    face = face_list[0]
    middle = (face["x"] + face["w"] / 2, face["y"] + face["h"] / 2)
    harness.check("its box lies on the face", 0.4 < middle[0] < 0.65 and 0.25 < middle[1] < 0.5 and 0.35 < face["h"] < 0.6, str(face))
    harness.check("a storm seen from space has no face", photo_face_service.find_photo_faces(photo=_photos() / "1992-hurricane-iniki-satellite.jpg") == [])


def test_a_face_that_lies_on_its_side_is_found_defect():
    # Defect: a name sign stood on the face of a baby sleeping on a shoulder, since only upright faces were found.
    # Fix: the photo is searched turned by 45 and 90 degrees too, and each face found there is given where it stands in the photo.
    upright = photo_face_service.find_photo_faces(photo=_photos() / CLOSE_PORTRAIT)[0]
    middle = (upright["x"] + upright["w"] / 2, upright["y"] + upright["h"] / 2)
    lying = Path(tempfile.mkdtemp()) / "lying.png"
    with Image.open(_photos() / CLOSE_PORTRAIT) as portrait:
        portrait.convert("RGB").transpose(Image.Transpose.ROTATE_90).save(lying)      # turned to the left: x becomes y, y becomes 1 - x
    face_list = photo_face_service.find_photo_faces(photo=lying)
    harness.check("the lying face is found once", len(face_list) == 1, str(face_list))
    face = face_list[0]
    lying_middle = (face["x"] + face["w"] / 2, face["y"] + face["h"] / 2)
    harness.check("its box stands where the turned face is", abs(lying_middle[0] - middle[1]) < 0.08 and abs(lying_middle[1] - (1 - middle[0])) < 0.08,
                  f"{lying_middle} for an upright {middle}")


def test_the_faces_of_several_photos_are_printed_as_one_json_object():
    wall = Path(tempfile.mkdtemp()) / "wall.png"
    Image.new(mode="RGB", size=(400, 300), color=(120, 90, 160)).save(wall)
    portrait = _photos() / CLOSE_PORTRAIT
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exit_code = face_find_command.cmd_find_faces(argparse.Namespace(paths=[portrait, wall]))
    found_dict = json.loads(printed.getvalue())
    harness.check("each photo has its own list of faces", exit_code == 0 and list(found_dict) == [str(portrait), str(wall)], str(found_dict))
    harness.check("the portrait's face is the one the photo tools find",
                  found_dict[str(portrait)] == photo_face_service.find_photo_faces(photo=portrait) and len(found_dict[str(portrait)]) == 1)
    harness.check("a wall has no face", found_dict[str(wall)] == [])
    with contextlib.redirect_stderr(io.StringIO()) as refused:
        exit_code = face_find_command.cmd_find_faces(argparse.Namespace(paths=[portrait, wall.with_name("lost.png")]))
    harness.check("a photo that is not there is named", exit_code == 2 and "lost.png" in refused.getvalue(), refused.getvalue())


def test_only_a_tool_that_zooms_on_a_photo_gets_the_faces_and_data_with_no_face_stays_as_it_is():
    data = {"src": str(_photos() / CLOSE_PORTRAIT)}
    marked = photo_face_service.add_photo_faces(template="spotlight_photo", template_data=data)
    harness.check("the spotlight's photo carries its face", [entry["src"] for entry in marked["photo_faces"]] == [data["src"]], json.dumps(marked))
    harness.check("the data given in is not changed", data == {"src": str(_photos() / CLOSE_PORTRAIT)}, str(data))
    harness.check("a tool that does not zoom keeps its data", photo_face_service.add_photo_faces(template="diagram", template_data=data) is data)
    storm = {"photos": [{"from_animation": 1, "src": str(_photos() / "1992-hurricane-iniki-satellite.jpg")}]}
    harness.check("photos with no face leave the data as it is", photo_face_service.add_photo_faces(template="spotlight_photo", template_data=storm) is storm)


def test_a_portrait_that_is_already_close_is_never_zoomed_to_the_mouth_defect():
    # Defect: the opening's portrait filled the screen with the face, and the camera still zoomed in and ended on the mouth.
    # The owner: "you cannot zoom in it because it already zoomed".
    # Fix: the program finds the face; when it already stands large in the frame, the light moves and the camera only draws back.
    timeline = _compile_spotlight(photo=CLOSE_PORTRAIT, spot_list=[FACE_SPOT, MOUTH_SPOT])
    state_list = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 2.9, 5.5, 9.0])
    scale_list = [state["scaleNow"] for state in state_list]
    harness.check("the camera never comes closer, from the first moment to the last", all(later <= earlier + EDGE_TOLERANCE for earlier, later in zip(scale_list, scale_list[1:])),
                  str(scale_list))
    harness.check("the picture still moves: it draws back slowly", scale_list[-1] < scale_list[0] - EDGE_TOLERANCE, str(scale_list))
    harness.check("the light still falls on the part the words name", [state["litSpot"] for state in state_list[2:]] == ["face", "mouth"], str(state_list))
    for state in state_list:
        rect = state["photoRect"]
        harness.check(f"at {state['time']} s the photo covers the frame", rect["left"] <= 0.5 and rect["top"] <= 0.5
                      and rect["left"] + rect["width"] >= state["frame"]["width"] - 0.5 and rect["top"] + rect["height"] >= state["frame"]["height"] - 0.5, str(rect))


def test_a_part_of_a_face_brings_the_camera_no_closer_than_the_whole_face():
    # A photo with room (head to waist) is still zoomed to the face, as the owner likes it; the mouth brings the light, never the camera.
    face = photo_face_service.find_photo_faces(photo=_photos() / FAR_PORTRAIT)[0]
    mouth = {"id": "mouth", "x": face["x"] + face["w"] * 0.3, "y": face["y"] + face["h"] * 0.65, "w": face["w"] * 0.4, "h": face["h"] * 0.2}
    timeline = _compile_spotlight(photo=FAR_PORTRAIT, spot_list=[{**face, "id": "face", "person": True}, mouth])
    start, on_face, on_mouth = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 5.5, 9.0])
    harness.check("the camera zooms in on the face of a photo with room", on_face["scaleNow"] > start["scaleNow"] * 1.1, f"{start['scaleNow']} {on_face['scaleNow']}")
    face_height = face["h"] * on_mouth["photoRect"]["height"]
    harness.check("on the mouth the whole face still stands in the picture, at most half the frame high", face_height <= 0.5 * on_mouth["frame"]["height"],
                  f"{face_height} of {on_mouth['frame']['height']}")


def test_a_light_on_a_face_covers_the_whole_face_not_the_box_written_on_the_forehead_defect():
    # The owner, on an actor Short: "the light spot effect is not covering the whole face, it is on forehead and nose,
    # it is very bad, this happened in multiple scenes". Fix: when the spot the scene wrote stands on a face the program
    # found, the light takes that face's box, with room for the hair, the chin and the sides.
    face = photo_face_service.find_photo_faces(photo=_photos() / FAR_PORTRAIT)[0]
    nose = {"id": "nose", "x": face["x"] + face["w"] * 0.4, "y": face["y"] + face["h"] * 0.1,
            "w": face["w"] * 0.2, "h": face["h"] * 0.3, "person": True}
    timeline = _compile(template="spotlight_photo", web_data={"src": f"resource:{FAR_PORTRAIT}", "spots": [nose]},
                        event_dict={1: {"action": "light_up", "targets": []}, 2: {"action": "focus", "targets": ["nose"]},
                                    3: {"action": "focus", "targets": ["nose"]}})
    state_list = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 5.5, 9.0])
    lit = [state for state in state_list if state["litSpot"] == "nose"]
    harness.check("the light falls on the face the words name", len(lit) == 2, str([state["litSpot"] for state in state_list]))
    for state in lit:
        rect, box = state["photoRect"], state["spotBoxList"]["nose"]
        shares = {"x": (box["left"] - rect["left"]) / rect["width"], "y": (box["top"] - rect["top"]) / rect["height"],
                  "w": box["width"] / rect["width"], "h": box["height"] / rect["height"]}
        harness.check("the lit box holds the whole face with room for the hair and the chin",
                      shares["x"] <= face["x"] and shares["y"] <= face["y"]
                      and shares["x"] + shares["w"] >= face["x"] + face["w"]
                      and shares["y"] + shares["h"] >= face["y"] + face["h"], json.dumps({"lit": shares, "face": face}))
        harness.check("and it is not the thin box the scene wrote", shares["h"] > nose["h"] * 1.5,
                      json.dumps({"lit": shares, "written": nose}))


def test_the_light_of_a_face_is_clear_from_its_hair_to_its_chin_defect():
    # The owner, twice on the actor Shorts: "the light spot effect is not covering the whole face, it is on forehead and
    # nose, it is very bad". The hole the light punches must be clear over the whole face the scene means, not only its
    # middle, and a box the scene wrote above the face (on the hair) still takes the face it was aimed at.
    face = photo_face_service.find_photo_faces(photo=_photos() / CLOSE_PORTRAIT)[0]
    hair = {"id": "face", "x": face["x"], "y": max(0.0, face["y"] - 0.08), "w": face["w"], "h": 0.06, "person": True}
    timeline = _compile(template="spotlight_photo", web_data={"src": f"resource:{CLOSE_PORTRAIT}", "spots": [hair]},
                        event_dict={1: {"action": "light_up", "targets": []}, 2: {"action": "focus", "targets": ["face"]},
                                    3: {"action": "focus", "targets": ["face"]}})
    probe = ("const state = window.spotlightState;"
             "const context = document.getElementById('photoCanvas').getContext('2d');"
             "const bright = (x, y) => { const [red, green, blue] = context.getImageData(Math.round(x), Math.round(y), 1, 1).data;"
             " return red + green + blue; };"
             "const box = Object.values(state.spotBoxList)[0];"
             "return {time: state.time, lit: box, atTop: bright(box.left + box.width / 2, box.top + 6),"
             " atChin: bright(box.left + box.width / 2, box.top + box.height - 6), atSide: bright(box.left + 6, box.top + box.height / 2),"
             " inCorner: bright(10, state.frame.height - 10)};")
    state_list = _read_states(timeline=timeline, expression=probe, time_list=[0.1, 5.5, 9.0])
    lit = [state for state in state_list if state and state["atChin"] >= 0]
    if not lit:
        harness.check("the page drew the lighted moments", False, str(state_list)[:200])
        return
    moment = lit[-1]
    for place, value in (("hair", moment["atTop"]), ("chin", moment["atChin"]), ("side", moment["atSide"])):
        harness.check(f"the light falls clear on the face's {place}", value > moment["inCorner"] + 60,
                      json.dumps({"at": {k: v for k, v in moment.items() if k != "lit"}}))


GROUP_PHOTO_SIZE = (5300, 3600)                               # a wide group photo, as large as the cart of evacuees in a place Short
GROUP_FACE_SHARES = (0.10, 0.23, 0.43, 0.48, 0.60, 0.77)      # where its faces' left edges stood across the photo, read by the face finder
GROUP_HEAD_SIZE = (530, 680)                                  # one head with its room, so each face is about 0.05 of the photo wide
FACE_EDGE_TOLERANCE_PX = 1.0                                  # a face may touch the frame's edge by this much (rounding)


@lru_cache(maxsize=None)
def _write_group_photo() -> Path:
    """Give me a folder that holds `group.jpg`: a wide photo with one sample head shown at each of `GROUP_FACE_SHARES`."""

    portrait = Image.open(_photos() / FAR_PORTRAIT).convert("RGB")
    face = photo_face_service.find_photo_faces(photo=_photos() / FAR_PORTRAIT)[0]
    width, height = portrait.size
    head_box = (round((face["x"] - 0.5 * face["w"]) * width), round((face["y"] - 0.5 * face["h"]) * height),
                round((face["x"] + 1.5 * face["w"]) * width), round((face["y"] + 1.5 * face["h"]) * height))
    head = portrait.crop(box=head_box).resize(size=GROUP_HEAD_SIZE)
    group = Image.new(mode="RGB", size=GROUP_PHOTO_SIZE, color=(110, 100, 90))
    face_offset_px = round(0.25 * GROUP_HEAD_SIZE[0])          # the face's left edge inside the head, which holds half a face of room each side
    for share in GROUP_FACE_SHARES:
        group.paste(im=head, box=(round(share * GROUP_PHOTO_SIZE[0]) - face_offset_px, 1100))
    folder = Path(tempfile.mkdtemp())
    group.save(folder / "group.jpg")

    return folder


def test_a_wide_group_photo_rests_with_each_face_whole_or_wholly_out_of_the_frame_defect():
    # Defect: a place Short's wide photo of evacuees on a cart rested on a band that kept its leftmost face and cut a girl's face
    # in half at the frame's right edge (constitution rule 12: a crop shows each face whole or leaves it wholly out).
    # Fix: the photo's resting band is placed where no face crosses its edge, with as many faces whole in it as can be.
    folder = _write_group_photo()
    face_list = photo_face_service.find_photo_faces(photo=folder / "group.jpg")
    harness.check("the face finder finds the six faces of the group photo", len(face_list) == len(GROUP_FACE_SHARES), str(face_list))
    timeline = _compile(template="spotlight_photo", web_data={"src": "resource:group.jpg", "light": "none", "spots": []},
                        event_dict={1: {"action": "light_up", "targets": []}}, resource_dir=folder)
    state_list = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 4.5, 8.5])
    for state in state_list:
        rect, frame_width = state["photoRect"], state["frame"]["width"]
        cut_list = []
        for face in face_list:
            left = rect["left"] + face["x"] * rect["width"]
            right = left + face["w"] * rect["width"]
            is_whole = left >= -FACE_EDGE_TOLERANCE_PX and right <= frame_width + FACE_EDGE_TOLERANCE_PX
            is_out = right <= FACE_EDGE_TOLERANCE_PX or left >= frame_width - FACE_EDGE_TOLERANCE_PX
            if not (is_whole or is_out):
                cut_list.append({"from": round(left), "to": round(right)})
        harness.check(f"at {state['time']} s no face is cut by the frame's edge", cut_list == [], json.dumps({"cut": cut_list, "frame": frame_width}))


PAIR_PHOTO_SIZE = (3000, 3600)       # a couple's photo a little taller than wide: a tall frame shows about two thirds of its width
PAIR_HEAD_SIZE = (1200, 1540)        # one head with its room, so each face is about 0.2 of the photo wide
PAIR_FACE_SHARES = (0.12, 0.47)      # the two faces' left edges, left of the middle: bare, both fit the frame's band; with their
                                     # full room they do not, and the band at the photo's middle cuts the left face itself


@lru_cache(maxsize=None)
def _write_pair_photo() -> Path:
    """Give me a folder that holds `pair.jpg`: two sample heads side by side, close together, as on a couple's photo."""

    portrait = Image.open(_photos() / FAR_PORTRAIT).convert("RGB")
    face = photo_face_service.find_photo_faces(photo=_photos() / FAR_PORTRAIT)[0]
    width, height = portrait.size
    head_box = (round((face["x"] - 0.5 * face["w"]) * width), round((face["y"] - 0.5 * face["h"]) * height),
                round((face["x"] + 1.5 * face["w"]) * width), round((face["y"] + 1.5 * face["h"]) * height))
    head = portrait.crop(box=head_box).resize(size=PAIR_HEAD_SIZE)
    pair = Image.new(mode="RGB", size=PAIR_PHOTO_SIZE, color=(110, 100, 90))
    face_offset_px = round(0.25 * PAIR_HEAD_SIZE[0])          # the face's left edge inside the head
    for share in PAIR_FACE_SHARES:
        pair.paste(im=head, box=(round(share * PAIR_PHOTO_SIZE[0]) - face_offset_px, 500))
    folder = Path(tempfile.mkdtemp())
    pair.save(folder / "pair.jpg")

    return folder


def test_a_couple_photo_whose_faces_fit_only_with_less_room_rests_with_both_faces_whole_defect():
    # Defect: a couple's photo in a quotation Short came in with the man's cheek and ear cut by the frame's left edge: with the full
    # room round each face, no band of the tall frame held both, so the resting band cut one. Fix: the band narrows the room round
    # the faces step by step before it accepts a cut face, so two faces that fit bare both stand whole.
    folder = _write_pair_photo()
    face_list = photo_face_service.find_photo_faces(photo=folder / "pair.jpg")
    harness.check("the face finder finds the two faces of the couple photo", len(face_list) == len(PAIR_FACE_SHARES), str(face_list))
    timeline = _compile(template="spotlight_photo", web_data={"src": "resource:pair.jpg", "light": "none", "spots": []},
                        event_dict={1: {"action": "light_up", "targets": []}}, resource_dir=folder)
    state_list = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 4.5, 8.5])
    for state in state_list:
        rect, frame_width = state["photoRect"], state["frame"]["width"]
        cut_list = []
        for face in face_list:
            left = rect["left"] + face["x"] * rect["width"]
            right = left + face["w"] * rect["width"]
            if left < -FACE_EDGE_TOLERANCE_PX or right > frame_width + FACE_EDGE_TOLERANCE_PX:
                cut_list.append({"from": round(left), "to": round(right)})
        harness.check(f"at {state['time']} s both faces stand whole in the frame", cut_list == [], json.dumps({"cut": cut_list, "frame": frame_width}))


def test_a_drawing_with_no_face_still_pushes_in():
    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(2400, 3000), color=(120, 90, 160)).save(folder / "wall.png")
    timeline = _compile(template="spotlight_photo", web_data={"src": "resource:wall.png", "spots": [{"id": "sign", "x": 0.4, "y": 0.4, "w": 0.2, "h": 0.1}]},
                        event_dict={1: {"action": "light_up", "targets": []}, 2: {"action": "focus", "targets": ["sign"]}}, resource_dir=folder)
    start, focused = _read_states(timeline=timeline, expression="return window.spotlightState;", time_list=[0.1, 5.5])
    harness.check("a part of a photo with no face is zoomed in on", focused["scaleNow"] > start["scaleNow"] * 1.1, f"{start['scaleNow']} {focused['scaleNow']}")
