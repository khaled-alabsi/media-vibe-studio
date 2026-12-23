"""Parts, marks and faces of a photo made and moved on the picture itself (`spotlight_photo`, `brush_photo`, `face_tour`, `depth_photo`), and how the page then
places the photo.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

from support import harness
from support.page_probe import LATE, TALL, WIDE, make_case, probe, probe_results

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


TOUR_PULL = """
  const world = document.getElementById("world").getBoundingClientRect();
  const at = (x, y) => ({x: world.left + x * world.width, y: world.top + y * world.height});
  const pull = (field, from, to) => D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y});
"""
ADA = {"id": "ada", "name": "Ada", **FACE}
BEN = {"id": "ben", "name": "Ben", "x": 0.6, "y": 0.2, "w": 0.084, "h": 0.147}


def test_a_card_pulled_onto_another_face_changes_places_with_it_defect():
    # Defect: a face of the tour could be chosen in the form only. Fix: a card pulled onto the face of another card exchanges the two places, and says so.
    script = TOUR_PULL + 'return {onBen: pull("faces.0", at(0.4, 0.2), at(0.64, 0.27)), onNone: pull("faces.0", at(0.4, 0.2), at(0.9, 0.9))};'
    [found] = probe([make_case("face_tour", {"src": FACE_PHOTO, "faces": [ADA, BEN]}, [(1, {"action": "visit", "targets": ["ada"]})], script, time=2.8)])
    swapped = found["onBen"]
    harness.check("Ada stands on Ben's face", [swapped[f"faces.0.{key}"] for key in "xywh"] == [BEN[key] for key in "xywh"], str(swapped))
    harness.check("Ben stands on Ada's face", [swapped[f"faces.1.{key}"] for key in "xywh"] == [ADA[key] for key in "xywh"], str(swapped))
    harness.check("the note names both", swapped["note"] == "Ada and Ben changed places", str(swapped))
    harness.check("let go beside every face nothing moves, and the note says where to pull it", list(found["onNone"]) == ["note"], str(found["onNone"]))


def test_a_frame_drawn_on_the_bare_photo_of_a_tour_makes_a_card_defect():
    # Defect: a new face could not be framed on the picture. Fix: a pull over the bare photo makes a card called New there, with its visit.
    script = TOUR_PULL + 'return pull("src", at(0.7, 0.4), at(0.8, 0.6));'
    [made] = probe([make_case("face_tour", {"src": FACE_PHOTO, "faces": [ADA, BEN]}, [(1, {"action": "visit", "targets": ["ada"]})], script, time=2.8)])
    card = made["faces"][-1]
    is_placed = all(abs(card[key] - wanted) < 0.004 for key, wanted in {"x": 0.7, "y": 0.4, "w": 0.1, "h": 0.2}.items())
    harness.check("the card has the place of the pull and the name New", is_placed and card["name"] == "New", str(card))
    harness.check("it is the picked thing", made["picks"] == "faces.2", str(made))


def test_the_named_face_is_lit_where_the_camera_comes_no_closer_defect():
    # Defect: on a small photo the tour changed only the card. Fix: the rest of the photo goes darker round the named face; a photo the camera comes closer to has no shade.
    read = 'return {shades: [...document.querySelectorAll(".ft-shade")].map((one) => Number(getComputedStyle(one).opacity)), isZoomOn: document.getElementById("world").dataset.isZoomOn};'
    small = str(config.PLAYBOOK_ROOT / "studio" / "samples" / "_media" / "1beb1a61fa0cebb46eede263.jpg")      # 800 x 470, a group
    large = str(config.PLAYBOOK_ROOT / "studio" / "samples" / "_media" / "e345181f83e9447a12caddcd.jpg")      # 2400 x 1594, so its pixels leave room for a zoom
    near = [{**ADA, "x": 0.12, "y": 0.1, "w": 0.05, "h": 0.1}, {**BEN, "x": 0.5, "y": 0.1, "w": 0.05, "h": 0.1}]
    cases = [make_case("face_tour", {"src": source, "faces": faces}, [(1, {"action": "visit", "targets": ["ada"]})], read, time=2.8)
             for source, faces in ((small, near), (large, near))]
    cases.append(make_case("face_tour", {"src": small, "faces": near}, [(1, {"action": "visit", "targets": ["ada"]})], read, time=2.8, resolution=TALL))
    dark, closer, hardly_closer = probe(cases)
    harness.check("a photo the camera comes only a little closer to is lit too", hardly_closer["isZoomOn"] == "true" and hardly_closer["shades"] == [1], str(hardly_closer))
    harness.check("the small photo goes dark round the face", dark["isZoomOn"] == "false" and dark["shades"] == [1], str(dark))
    harness.check("the large photo is zoomed and stays light", closer["isZoomOn"] == "true" and closer["shades"] == [], str(closer))


def test_a_tall_portrait_keeps_its_whole_head_in_a_wide_picture_defect():
    # Defect: a tall portrait in a wide picture was cut through the hair. Fix: the whole head stays in view, also once the person has come forward.
    portrait = str(config.PLAYBOOK_ROOT / "studio" / "samples" / "_media" / "056cf956353c0011e1dcbb5c.jpg")
    read = "return window.depthState;"
    face = {"x": 0.3, "y": 0.15, "w": 0.4, "h": 0.3}
    for moment in (0.1, 2.9, LATE):
        [state] = probe([make_case("depth_photo", {"src": portrait, "face": face}, [(1, {"action": "pop"})], read, time=moment)])
        head, part = state["head"], state["part"]
        harness.check(f"the head is whole at {moment} s", head["top"] >= part["top"] - 1 and head["bottom"] <= part["top"] + part["height"] + 1, str(state)[:500])


def test_the_background_of_a_depth_photo_holds_nobody_defect():
    # Defect: a soft second head stood beside the person who came forward. Fix: the place they stood in is filled with the colours round it.
    # the person is a red square on a blue wall, so any red left in the background is that second person
    script = """
      const draw = (paint) => { const canvas = document.createElement("canvas"); canvas.width = 400; canvas.height = 300; paint(canvas.getContext("2d")); return canvas; };
      const load = async (canvas) => { const image = new Image(); image.src = canvas.toDataURL(); await image.decode(); return image; };
      const square = (context) => { context.fillStyle = "#ff0000"; context.fillRect(150, 100, 100, 200); };
      const photo = await load(draw((context) => { context.fillStyle = "#0000ff"; context.fillRect(0, 0, 400, 300); square(context); }));
      const clean = buildCleanBackground(photo, await load(draw(square)));
      const pixels = clean.getContext("2d").getImageData(0, 0, 400, 300).data;
      let [mostRed, leastSolid] = [0, 255];
      for (let at = 0; at < pixels.length; at += 4) { mostRed = Math.max(mostRed, pixels[at]); leastSolid = Math.min(leastSolid, pixels[at + 3]); }
      return {mostRed, leastSolid};
    """
    [found] = probe([make_case("depth_photo", {"src": FACE_PHOTO, "face": FACE}, [(1, {"action": "pop"})], script, time=0.1)])
    harness.check("no red is left, and no hole", found["mostRed"] <= 10 and found["leastSolid"] >= 250, str(found))


def test_the_photo_of_a_depth_photo_is_pulled_in_its_frame_defect():
    # Defect: which part of the photo is shown was typed in the form only. Fix: the photo is pulled, as far as it still fills the picture.
    script = """
      const read = (dx, dy) => D2V.readDrag("src", {dx, dy, x: 500, y: 500});
      return {up: read(0, -60), across: read(-60, 0), rest: window.depthState};
    """
    [found] = probe([make_case("depth_photo", {"src": FACE_PHOTO, "face": {"x": 0.4, "y": 0.4, "w": 0.1, "h": 0.1}}, [(1, {"action": "pop"})], script, time=0.1, resolution=TALL)])
    harness.check("a pull to the left shows more of the right side", found["across"].get("face.x", 0) > 0.4, str(found["across"]))
    harness.check("a pull the photo has no room for says so", "face.x" in found["up"] or list(found["up"]) == ["note"], str(found["up"]))


def test_a_click_beside_a_photo_that_stands_in_a_frame_picks_nothing_defect():
    # Defect: a click on the black ground round a small photo picked the photo. Fix: only the photo's own rectangle is marked.
    small = str(config.PLAYBOOK_ROOT / "studio" / "samples" / "_media" / "1beb1a61fa0cebb46eede263.jpg")      # 800 x 470
    read = """
      const state = window.clippingState ?? window.depthState ?? window.roleRunState;
      const part = state.shownPart ?? state.part;
      const room = document.getElementById("room").getBoundingClientRect();
      const scale = room.width / document.getElementById("room").offsetWidth;
      const fieldAt = (x, y) => document.elementFromPoint(room.left + x * scale, room.top + y * scale)?.closest("[data-field]")?.dataset.field ?? "";
      return {inside: fieldAt(part.left + part.width / 2, part.top + part.height / 2), above: fieldAt(part.left + part.width / 2, part.top - 60), under: fieldAt(20, state.frame.height - 20)};
    """
    clipping = {"src": small, "face": FACE, "paper": "The Daily Example", "quote": "a newcomer nobody had heard of"}
    case_list = [("clipping_photo", clipping, {"action": "clip_in"}, "src"), ("depth_photo", {"src": small, "face": FACE}, {"action": "pop"}, "src"),
                 ("role_run", {"frames": [{"id": name, "src": small} for name in ("one", "two", "three")]}, {"action": "run"}, "frames.0")]
    found_list = probe([make_case(tool, data, [(1, event)], read, time=0.05, resolution=TALL) for tool, data, event, _ in case_list])
    for (tool, _, _, field), found in zip(case_list, found_list):
        harness.check(f"a click on the photo picks it ({tool})", found["inside"] == field, str(found))
        harness.check(f"a click beside it picks nothing ({tool})", found["above"] == "" and found["under"] == "", str(found))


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
