"""Parts and marks of a photo made and moved on the picture itself (`spotlight_photo`, `brush_photo`), and how the brush places a photo round its marks.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, probe_results

import config

FACE_PHOTO = str(config.PLAYBOOK_ROOT / "assets" / "samples" / "example-group.jpg")      # 1600 x 1000, one face the program finds, from 144 to 292 px down
FACE = {"x": 0.363, "y": 0.144, "w": 0.084, "h": 0.147}
SIGN = {"id": "sign", "x": 0.4, "y": 0.6, "w": 0.2, "h": 0.1}
PULL = """
  const rect = (window.spotlightState ?? window.brushState).photoRect;
  const room = document.getElementById("room").getBoundingClientRect();
  const scale = room.width / document.getElementById("room").offsetWidth;
  const at = (x, y) => ({x: room.left + (rect.left + x * rect.width) * scale, y: room.top + (rect.top + y * rect.height) * scale});
  const pull = (field, from, to) => D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y});
"""


def _read_events(answer: dict) -> list:
    """Give me the actions a pull's answer writes, in the order of their paths."""

    return [answer[path] for path in sorted(key for key in answer if key.startswith("animations."))]


def test_a_pull_over_the_bare_photo_makes_a_part_or_a_mark_there_defect():
    # Defect: a pull over the photo of the spotlight threw an error, and parts and marks could be made in the form only.
    # Fix: the pull makes the part it frames, with the action that is about it, and picks it.
    script = PULL + 'return {made: pull("src", at(0.45, 0.4), at(0.55, 0.6)), tiny: pull("src", at(0.5, 0.5), at(0.505, 0.505)), isNew: D2V.makesNewPlace("src"), isOld: D2V.makesNewPlace("spots.0")};'
    data = {"src": FACE_PHOTO, "spots": [SIGN]}
    for tool, action in (("spotlight_photo", "focus"), ("brush_photo", "circle")):
        for frame_name, frame in (("wide", WIDE), ("tall", TALL)):
            [found] = probe([make_case(tool, data, [(1, {"action": "focus" if tool == "spotlight_photo" else "underline", "targets": ["sign"]})], script, time=2.5, resolution=frame)])
            made = found["made"]
            name = f"{tool}, {frame_name}"
            part = made["spots"][-1]
            is_placed = all(abs(part[key] - wanted) < 0.004 for key, wanted in {"x": 0.45, "y": 0.4, "w": 0.1, "h": 0.2}.items())
            harness.check(f"the part has the place and the size of the pull ({name})", is_placed and "person" not in part, str(part))
            harness.check(f"it comes with its action in the animation on the screen ({name})", made["animations.0.events.1"] == {"action": action, "targets": [part["id"]]}, str(made))
            harness.check(f"it is the picked thing ({name})", made["picks"] == "spots.1", str(made))
            harness.check(f"a pull too small to see says so ({name})", list(found["tiny"]) == ["note"], str(found["tiny"]))
            harness.check(f"only the photo makes new parts ({name})", found["isNew"] is True and found["isOld"] is False, str(found))


def test_a_new_part_is_shown_before_the_camera_goes_back_to_the_whole_photo():
    script = PULL + 'return pull("src", at(0.45, 0.4), at(0.55, 0.6));'
    [made] = probe([make_case("spotlight_photo", {"src": FACE_PHOTO, "spots": [SIGN]}, [(1, {"action": "focus", "targets": ["sign"]}), (2, {"action": "wide", "targets": [], "seconds": 2})], script, time=5.5)])
    harness.check("the closing animation gets no step: the studio gives the part one of its own before it, and shows it",
                  _read_events(made) == [] and made["show_animation"] == 2 and made["picks"] == "spots.1", str(made))


def test_a_frame_drawn_round_a_face_is_that_face():
    script = PULL + 'return pull("src", at(0.34, 0.12), at(0.48, 0.32));'
    [made] = probe([make_case("brush_photo", {"src": FACE_PHOTO, "spots": [SIGN]}, [(1, {"action": "underline", "targets": ["sign"]})], script, time=2.5)])
    part = made["spots"][-1]
    harness.check("the part is ticked as a face and has the found face's own height", part.get("person") is True and abs(part["h"] - FACE["h"]) < 0.03, json.dumps(made))


def test_a_pulled_face_stays_a_face_where_the_program_found_none_defect():
    # Defect: a face frame pulled a little to the side lost its tick, and the card then stood on the face. Fix: it is unticked only off the faces the program found.
    poster = {"src": "sample:example-poster.jpg", "spots": [{"id": "face", "x": 0.395, "y": 0.16, "w": 0.115, "h": 0.21, "person": True}]}
    script = PULL + 'return pull("spots.0", at(0.45, 0.25), at(0.6, 0.45));'
    case = make_case("spotlight_photo", poster, [(1, {"action": "focus", "targets": ["face"]})], script, time=2.5)
    unknown = {**case, "timeline": {**case["timeline"], "data": {**case["timeline"]["data"], "photo_faces": []}}}
    group = {"src": FACE_PHOTO, "spots": [{"id": "face", **FACE, "person": True}]}
    known = make_case("spotlight_photo", group, [(1, {"action": "focus", "targets": ["face"]})], script, time=2.5)
    [pulled, left] = probe([unknown, known])
    harness.check("the pulled face keeps its tick", "spots.0.x" in pulled and "spots.0.person" not in pulled, str(pulled))
    harness.check("pulled off the one face the program found, it is a face no more", left.get("spots.0.person") is False, str(left))


def test_a_ring_near_the_edge_is_drawn_closer_instead_of_stopping_the_scene_defect():
    # Defect: a ring round a face near the photo's top greyed the whole scene. Fix: the ring runs closer round the face; only one that is still cut is refused, by its name.
    read = "const state = window.brushState; return {ring: state.shown.find((one) => one.kind === 'circle').box, spot: Object.values(state.spotBoxList)[0], frame: state.frame};"
    near = {"src": FACE_PHOTO, "spots": [{"id": "face", "x": 0.47, "y": 0.075, "w": 0.06, "h": 0.11, "person": True}]}
    [found] = probe([make_case("brush_photo", near, [(1, {"action": "circle", "targets": ["face"]})], read, time=8.7)])
    ring, spot = found["ring"], found["spot"]
    harness.check("the ring is whole in the frame", ring["top"] >= 0 and ring["left"] >= 0 and ring["left"] + ring["width"] <= found["frame"]["width"], str(found))
    harness.check("and goes round the whole face", ring["top"] < spot["top"] and ring["top"] + ring["height"] > spot["top"] + spot["height"], str(found))
    edge = {"src": FACE_PHOTO, "spots": [{"id": "roof", "x": 0.4, "y": 0.0, "w": 0.2, "h": 0.1}]}
    refused = probe_results([make_case("brush_photo", edge, [(1, {"action": "circle", "targets": ["roof"]})], "return 1;")])[0]
    harness.check("a ring that is cut all the same is refused by its name", "mark of roof" in str(refused.get("error", "")), str(refused)[:300])


def test_the_face_on_the_photo_stays_whole_beside_a_mark_defect():
    # Defect: with a mark low on the photo the crop cut the head off. Fix: the heads the program found stay in the frame while the mark has its room.
    read = "return window.brushState.photoRect;"
    low = {"src": FACE_PHOTO, "spots": [{"id": "low", "x": 0.42, "y": 0.66, "w": 0.16, "h": 0.06}]}
    [wide] = probe([make_case("brush_photo", low, [(1, {"action": "underline", "targets": ["low"]})], read, time=8.7)])
    head_top = wide["top"] + (FACE["y"] - 0.12 * FACE["h"]) * wide["height"]
    harness.check("the top of the head is in the frame", head_top >= -2, f"{head_top} of {wide}")


def test_a_word_or_a_card_without_words_leaves_the_photo_standing_defect():
    # Defect: a mark whose word was taken away stopped the brush's scene, and the spotlight's card left a stray line. Fix: nothing is written, and the rest is drawn.
    # the program refuses such a scene before a video is built, so the word is emptied after the compile, as the studio's preview does while a person types
    cases = [make_case("brush_photo", {"src": FACE_PHOTO, "spots": [{**SIGN, "note": "1971"}]}, [(1, {"action": "scribble_note", "targets": ["sign"]})],
                       "return {shown: window.brushState.shown.length, rect: window.brushState.photoRect};"),
             make_case("spotlight_photo", {"src": FACE_PHOTO, "spots": [{**SIGN, "note": "1971"}]}, [(1, {"action": "label", "targets": ["sign"]})],
                       "return {card: window.spotlightState.card, rect: window.spotlightState.photoRect};")]
    for case in cases:
        case["timeline"]["data"]["spots"][0].pop("note")
    brush, spotlight = probe(cases)
    harness.check("the brush writes nothing and the photo stands", brush["shown"] == 0 and brush["rect"]["width"] >= WIDE[0], str(brush))
    harness.check("the spotlight shows no card", spotlight["card"] is None, str(spotlight))
