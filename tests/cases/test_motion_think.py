"""The motion scene's `think` bubble (a cloud with small circles down to the head, holding words, a picture or both),
and two people talking each in their own `say` bubble."""

import json
import tempfile
from pathlib import Path

import numpy as np
from scipy import ndimage

from support.harness import check

import config
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from services import web_template_contract_service
from validators import scene_validator

from cases.test_web_template_contracts import _read_frame, _render_web_scene

FRAME_WIDTH, FRAME_HEIGHT = 1920, 1080
PERSON = {"width": 300, "height": 450, "y": 700}              # a person stands with the centre of its picture at y 700
WHITE = np.array([255, 255, 255], dtype=float)
HEAD_TOP_ROW = 566                                            # the first row of the person's hair is 568: the picture is
#                                                               drawn smaller than its 450 px box, so its top shows lower
THOUGHT_SECONDS = 1.5                                        # inside the animation, after the bubble opened (0.3 s)


def _person(person_id: str,
            x: int) -> dict:
    return {"id": person_id, "src": "object:man technologist medium skin", "x": x, **PERSON}


def _spec(objects: list[dict],
          moves: list[dict]) -> dict:
    return {"template": "motion", "header": "Thinking",
            "web_data": {"background": {"color": "#202020"}, "objects": objects, "moves": moves},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}


def _render(spec: dict):
    scene_dir = _render_web_scene(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 4.0}], duration=4.6)
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))

    return scene_dir, layout


def _white_blobs(pixels: np.ndarray,
                 left: int,
                 right: int,
                 bottom: int) -> list[tuple[int, int, int]]:
    """Give me, as (area, top row, bottom row), each separate white shape between x `left` and `right` above row
    `bottom`, the biggest first."""

    region = pixels[:bottom, left:right]
    labels, count = ndimage.label(np.sqrt(((region - WHITE) ** 2).sum(axis=2)) < 30)
    found = []
    for number in range(1, count + 1):
        rows = np.where((labels == number).any(axis=1))[0]
        found.append((int((labels == number).sum()), int(rows[0]), int(rows[-1])))

    return sorted(found, reverse=True)


def test_a_thinking_person_gets_a_cloud_with_a_picture_and_circles_down_to_the_head_defect():
    # Defect: a motion scene had only a `say` speech bubble, so a person thinking to themselves ("no, I have an idea")
    # could not be drawn. Fix: the move kind `think` draws a cloud with two or three small circles trailing down to
    # the person's head, holding the move's `text`, its `src` picture, or both; it stays inside the frame, is
    # registered like a `say` bubble (so it never covers another name), and fades after its animation's share.
    check("think is one of a motion scene's move kinds", "think" in web_template_contract_service.MOVE_KINDS)
    moves = [{"object": "thinker", "animation": 1, "kind": "think", "text": "An idea!", "src": "object:light bulb",
              "start": 0.1}]
    scene_dir, layout = _render(_spec(objects=[_person("thinker", 900)], moves=moves))
    report = scene_validator.validate_layout_file(scene_dir=scene_dir, min_text_px=24.0)
    bad = [finding for finding in report.findings if finding.code in ("TEXT_OVERLAP", "TEXT_OFF_FRAME",
                                                                      "MOTION_CROSSES_TEXT")]
    check("nothing about the thought is refused", not bad, str([finding.detail for finding in report.findings]))
    thoughts = [text for snapshot in layout["snapshots"] + layout.get("eventSnapshots", []) for text in snapshot["texts"]
                if text["id"].startswith("think:thinker")]
    box = thoughts[0]["box"] if thoughts else [0, 0, 0, 0]
    check("its words are in the layout report and lie inside the frame",
          bool(thoughts) and 0 <= box[0] and box[2] <= FRAME_WIDTH and 0 <= box[1] and box[3] <= FRAME_HEIGHT, str(thoughts))
    before, during = _read_frame(scene_dir=scene_dir, second=0.0), _read_frame(scene_dir=scene_dir, second=THOUGHT_SECONDS)
    blobs = _white_blobs(during, left=900 - 300, right=900 + 300, bottom=HEAD_TOP_ROW)
    check("a white cloud is drawn above the head, and nothing white stood there before",
          bool(blobs) and blobs[0][0] > 15000 and not _white_blobs(before, 600, 1200, HEAD_TOP_ROW), str(blobs[:4]))
    circles = [blob for blob in blobs[1:] if blob[0] >= 100 and blob[1] >= 400]       # the letters' holes lie above 400
    check("two or three small circles stand between the cloud and the head", 2 <= len(circles) <= 3, str(blobs[:6]))
    cloud_box = (int(box[0]), int(box[1]), int(box[2]), int(box[3]))
    inside = during[cloud_box[1]:cloud_box[3], cloud_box[0]:cloud_box[2]]
    saturation = inside.max(axis=2) - inside.min(axis=2)
    check("the light bulb's colours are drawn inside the cloud", float((saturation > 90).mean()) > 0.03,
          f"{float((saturation > 90).mean()):.3f}")


def test_a_thought_holds_only_words_or_only_a_picture_defect():
    # Defect: the same one as above; a `think` with only a `text` or only a `src` must still be drawn whole.
    # Fix: each part is optional.
    for name, extra in (("words only", {"text": "Hmm, no"}), ("picture only", {"src": "object:light bulb"})):
        moves = [{"object": "thinker", "animation": 1, "kind": "think", "start": 0.1, **extra}]
        scene_dir, layout = _render(_spec(objects=[_person("thinker", 900)], moves=moves))
        blobs = _white_blobs(_read_frame(scene_dir=scene_dir, second=THOUGHT_SECONDS), left=600, right=1200,
                             bottom=HEAD_TOP_ROW)
        check(f"a thought with {name} is drawn as a cloud", bool(blobs) and blobs[0][0] > 8000, str(blobs[:3]))


def test_two_people_talking_each_get_their_own_bubble_and_none_overlaps_defect():
    # Defect: no test showed that two people speaking in the same animation are given a bubble each; this one keeps the
    # claim, and a thought beside a speech bubble must not overlap it either.
    # Fix: none needed for the speech bubbles; the test pins it, and the thought bubble is registered the same way.
    moves = [{"object": "anna", "animation": 1, "kind": "say", "text": "Shall we begin?", "start": 0.05},
             {"object": "ben", "animation": 1, "kind": "say", "text": "Yes, let us start", "start": 0.3},
             {"object": "cleo", "animation": 1, "kind": "think", "text": "Not again", "start": 0.4}]
    objects = [_person("anna", 450), _person("ben", 950), _person("cleo", 1450)]
    scene_dir, layout = _render(_spec(objects=objects, moves=moves))
    report = scene_validator.validate_layout_file(scene_dir=scene_dir, min_text_px=24.0)
    refused = [finding.detail for finding in report.findings
               if finding.code in ("TEXT_OVERLAP", "TEXT_OFF_FRAME", "MOTION_CROSSES_TEXT")]
    check("two speech bubbles and a thought stand together without a refusal", not refused, str(refused))
    seen = {text["id"]: text["box"] for snapshot in layout.get("eventSnapshots", []) + layout["snapshots"]
            for text in snapshot["texts"]}
    anna, ben = seen.get("say:anna:1"), seen.get("say:ben:1")
    check("each speaker's bubble is registered above its own speaker",
          anna is not None and ben is not None and anna[2] < ben[0] and anna[0] < 450 < anna[2] and ben[0] < 950 < ben[2],
          str((anna, ben)))


def test_a_thought_or_a_speech_bubble_of_a_person_near_a_side_edge_stays_inside_the_frame_defect():
    # Defect: a `think` cloud holding a picture and words is about 600 px wide and was centred on its person; with the
    # person at x 800 of a 1080 px wide tall frame its right side ran off the picture, and a long `say` bubble did the
    # same. Fix: the bubble or cloud slides sideways until it is inside the frame (a cloud's small circles still lead
    # down to the head), and when it is still too wide the picture goes above the words, and the words wrap.
    long_words = "Shall we begin the journey?"                                # 27 of the 28 characters a move's text may hold
    for width, height in ((1920, 1080), (1080, 1920)):
        for side, x in (("left", 150), ("right", width - 150)):
            for kind in ("think", "say"):
                move = {"object": "p", "animation": 1, "kind": kind, "text": long_words if kind == "say" else "An idea!",
                        "start": 0.1}
                if kind == "think":
                    move["src"] = "object:light bulb"
                spec = _spec(objects=[_person("p", x)], moves=[move])
                if height > width:                                      # a tall scene asks for a picture of its place
                    spec["web_data"]["sceneries"] = [{"src": str(config.PLAYBOOK_ROOT / "assets" / "sceneries" /
                                                                 "clear-sky.jpg"), "animation": 1}]
                scene_dir = _render_web_scene(spec=spec,
                                              animations=[{"index": 1, "start": 0.0, "end": 4.0}], duration=4.6,
                                              resolution=(width, height))
                layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
                seen = [text["box"] for snapshot in layout.get("eventSnapshots", []) + layout["snapshots"]
                        for text in snapshot["texts"] if text["id"].startswith(f"{kind}:p")]
                box = seen[0] if seen else [0, 0, 0, 0]
                name = f"a {kind} bubble of a person at the {side} edge of a {width} px wide frame"
                check(f"{name} is drawn and lies inside the frame", bool(seen) and box[0] >= 0 and box[2] <= width,
                      str(box))
                check(f"{name} still stands over the person", box[0] < x < box[2], f"{box} over x {x}")


def test_a_thought_too_wide_for_the_frame_lays_its_picture_above_its_words_and_wraps_them_defect():
    # Defect: the same one as above, for a cloud too wide for the whole frame, not only one standing too near a side: a
    # long sentence beside a picture made a cloud wider than the 1080 px tall frame, and no sliding can bring that inside.
    # Fix: the picture goes above the words, the words wrap inside the frame's width, and the cloud then slides over.
    # A move's `text` is limited to 28 characters, so the long sentence is put into the compiled timeline, as a page
    # written by hand or by an older version of the program could hold it.
    sentence = "Maybe we should check the numbers again before we send the report to the whole team"
    move = {"object": "p", "animation": 1, "kind": "think", "text": "An idea!", "src": "object:light bulb", "start": 0.1}
    spec = _spec(objects=[_person("p", 800)], moves=[move])
    spec["web_data"]["sceneries"] = [{"src": str(config.PLAYBOOK_ROOT / "assets" / "sceneries" / "clear-sky.jpg"),
                                      "animation": 1}]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-web", "duration": 4.6, "animations": [{"index": 1, "start": 0.0,
                                                                                         "end": 4.0}]}, (1080, 1920), 15)
    check("the short thought compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    timeline["data"]["moves"][0]["text"] = sentence
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    check("the long thought renders", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    thoughts = [text for snapshot in layout.get("eventSnapshots", []) + layout["snapshots"] for text in snapshot["texts"]
                if text["id"].startswith("think:p")]
    box = thoughts[0]["box"] if thoughts else [0, 0, 0, 0]
    line_px = thoughts[0]["screenLineHeightPx"] if thoughts else 0
    check("the long cloud lies inside the 1080 px frame", bool(thoughts) and box[0] >= 0 and box[2] <= 1080, str(box))
    # a cloud of one row of picture and one line would be about 170 px high; a picture above wrapped words is taller
    check("its picture stands above its words and the words wrap onto several lines",
          bool(thoughts) and box[3] - box[1] >= 120 + 2 * line_px, f"{box}, a line is {line_px} px")
