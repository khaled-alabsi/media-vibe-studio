"""The `mind_map` web page keeps every first-ring branch label clear of the centre label, with a branch line between
them that can be seen. Each case renders a mind map with a long centre label in the wide and the tall format and
measures the label boxes the page reports at its last animation."""

import json
import math
import subprocess
import tempfile
from pathlib import Path

from support import harness

from models import video_format
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from services import video_format_service

ANIMATION_S = 2.5                                                  # long enough for the last label to have faded in
LABEL_GAP = 10                                                # the page keeps two labels at least this far apart
MIN_BRANCH_PX = 40                                            # a branch line shorter than this reads as a stub
MIN_FULL_PILL_PX = 62                     # a tall video's label lower than this (in a 1920 frame) is hard to read
# The layout report boxes a label's words; its pill adds the page's padding and border (mind_map.html's CSS) around them,
# scaled by the zoom the page kit gives a tall scene: the centre label's drawn word box over its unscaled line height.
CENTRE_PILL_PAD = (38 + 3, 22 + 3)
BRANCH_PILL_PAD = (24 + 3, 12 + 3)
BEZIER_STEPS = 400
LONG_CENTRE_SPEC = {
    "template": "mind_map", "header": "Executive functions",
    "web_data": {"centre": {"id": "ef", "label": "Executive functions", "children": [
        {"id": "wm", "label": "Working memory", "children": [{"id": "room", "label": "Room number"},
                                                             {"id": "keys", "label": "Keys put where?"}]},
        {"id": "inhib", "label": "Inhibition", "children": [{"id": "phone", "label": "Phone stays down"}]},
        {"id": "flex", "label": "Flexibility", "children": [{"id": "bus", "label": "Take the bus"}]}]}},
    "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["ef", "wm", "inhib", "flex"]}]},
              {"animation": 2, "events": [{"action": "show", "targets": ["room", "keys", "phone", "bus"]}]}]}
FIRST_RING_ID_LIST = ["wm", "inhib", "flex"]
TWO_KINDS_SPEC = {
    "template": "mind_map", "header": "Two kinds of smart",
    "web_data": {"centre": {"id": "mind", "label": "A clever mind", "children": [
        {"id": "intel", "label": "Intelligence", "children": [{"id": "reason", "label": "reasoning"},
                                                             {"id": "know", "label": "knowledge"}]},
        {"id": "exec", "label": "Executive functions", "children": [{"id": "wm", "label": "working memory"},
                                                                    {"id": "plan", "label": "planning"},
                                                                    {"id": "selfc", "label": "self-control"},
                                                                    {"id": "switch", "label": "task switching"}]}]}},
    "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["mind", "intel", "exec"]}]},
              {"animation": 2, "events": [{"action": "show", "targets": ["reason", "know", "wm", "plan", "selfc",
                                                                    "switch"]}]}]}


def render_mind_map(spec: dict,
                    format_name: str,
                    work_dir: Path) -> tuple[dict[str, list[float]], Path]:
    """Render `spec` for `format_name` and give me each label's drawn pill box at the last animation, by idea id, and the
    still."""

    animation_count = len(spec["animations"])
    animations = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number}
             for number in range(1, animation_count + 1)]
    canvas = video_format_service.read_scene_canvas(format_name)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-mind", "animations": animations,
                                                                  "duration": ANIMATION_S * animation_count + 0.5},
                                                                 canvas, 15)
    harness.check(f"the mind map compiles for {format_name}", report.ok, report.render_summary())
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    harness.check(f"the mind map renders for {format_name}", rendered["ok"], (rendered.get("error") or "")[-300:])
    still = work_dir / f"mind-map-{format_name}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ANIMATION_S * animation_count - 0.2:.2f}", "-i",
                    str(work_dir / "video.mp4"), "-frames:v", "1", str(still)], check=True)
    layout = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    centre_id = spec["web_data"]["centre"]["id"]
    text_dict = {text["id"].removeprefix("node:"): text for text in layout["snapshots"][-1]["texts"]
                 if text["id"].startswith("node:")}
    centre_text = text_dict[centre_id]
    zoom = (centre_text["box"][3] - centre_text["box"][1]) / centre_text["lineHeightPx"]
    box_dict = {}
    for idea_id, text in text_dict.items():
        pad_x, pad_y = CENTRE_PILL_PAD if idea_id == centre_id else BRANCH_PILL_PAD
        left, top, right, bottom = text["box"]
        box_dict[idea_id] = [left - pad_x * zoom, top - pad_y * zoom, right + pad_x * zoom, bottom + pad_y * zoom]

    return box_dict, still


def _is_inside(box: list[float],
               x: float,
               y: float) -> bool:
    """Is the point (x, y) inside `box` ([left, top, right, bottom])?"""

    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def measure_visible_branch(centre_box: list[float],
                           label_box: list[float]) -> float:
    """Give me the length of the branch line from the centre label to `label_box` that neither label covers.

    The page draws it as a quadratic curve from the centre's middle to the label's middle, its control point half way
    across at the centre's height."""

    start = ((centre_box[0] + centre_box[2]) / 2, (centre_box[1] + centre_box[3]) / 2)
    end = ((label_box[0] + label_box[2]) / 2, (label_box[1] + label_box[3]) / 2)
    control = (start[0] + (end[0] - start[0]) * 0.5, start[1])
    visible_px = 0.0
    previous = start
    for step in range(1, BEZIER_STEPS + 1):
        t = step / BEZIER_STEPS
        point = ((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t ** 2 * end[0],
                 (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t ** 2 * end[1])
        if not _is_inside(centre_box, *point) and not _is_inside(label_box, *point):
            visible_px += math.dist(previous, point)
        previous = point

    return visible_px


def test_a_branch_label_stands_clear_of_a_long_centre_label_defect():
    # Defect: with the 19-character centre label "Executive functions", the page drew "Working memory" on the centre
    # label's top-right corner and its branch line was a stub hidden under the two labels, while the other branches
    # got clear lines. Fix: the first ring starts outside the centre label's measured box, so every branch label
    # stands clear of it with a visible line, in the wide and the tall format.
    for format_name in video_format.VIDEO_FORMATS:
        work_dir = Path(tempfile.mkdtemp())
        box_dict, still = render_mind_map(spec=LONG_CENTRE_SPEC, format_name=format_name, work_dir=work_dir)
        centre_box = box_dict["ef"]
        for idea_id in FIRST_RING_ID_LIST:
            label_box = box_dict[idea_id]
            room_x = max(label_box[0] - centre_box[2], centre_box[0] - label_box[2])
            room_y = max(label_box[1] - centre_box[3], centre_box[1] - label_box[3])
            harness.check(f"{format_name}: `{idea_id}` stands clear of the centre label",
                          max(room_x, room_y) >= LABEL_GAP - 1,
                          f"its box {label_box} is {max(room_x, room_y):.0f} px from the centre's {centre_box}; {still}")
            visible_px = measure_visible_branch(centre_box=centre_box, label_box=label_box)
            harness.check(f"{format_name}: `{idea_id}`'s branch line shows", visible_px >= MIN_BRANCH_PX,
                          f"{visible_px:.0f} px of it shows, at least {MIN_BRANCH_PX} wanted; {still}")


def test_a_map_of_two_branches_in_a_tall_video_keeps_each_smaller_branch_by_its_own_defect():
    # Defect: a tall map of two branches stood them left and right, where three names have no room beside each other, so
    # both branches were pushed to the bottom and their smaller branches to the top. Fix: the first branch stands above
    # the centre and the second under it, each smaller branch beyond its own.
    for kids in ([["tags"], ["layout"]], [["tags"], []], [[], []]):
        branches = [{"id": f"b{branch}", "label": label,
                     "children": [{"id": f"s{branch}{small}", "label": text} for small, text in enumerate(kids[branch])]}
                    for branch, label in enumerate(["HTML", "CSS"])]
        id_list = ["web"] + [idea["id"] for branch in branches for idea in [branch] + branch["children"]]
        spec = {"template": "mind_map", "header": "Two parts",
                "web_data": {"centre": {"id": "web", "label": "A web page", "children": branches}},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": id_list}]}]}
        box_dict, still = render_mind_map(spec=spec, format_name=video_format.SHORTS, work_dir=Path(tempfile.mkdtemp()))
        middle_of = {idea_id: (box[1] + box[3]) / 2 for idea_id, box in box_dict.items()}
        harness.check(f"{kids}: the first branch stands above the centre, the second under it",
                      middle_of["b0"] < middle_of["web"] < middle_of["b1"], f"{middle_of}; {still}")
        for idea_id in (idea_id for idea_id in middle_of if idea_id.startswith("s")):
            branch_id = f"b{idea_id[1]}"
            harness.check(f"{kids}: `{idea_id}` stands beyond its own branch",
                          (middle_of[idea_id] - middle_of[branch_id]) * (middle_of[branch_id] - middle_of["web"]) > 0,
                          f"{middle_of}; {still}")


def test_a_full_map_in_a_tall_video_keeps_every_label_apart_and_readable_defect():
    # Defect: a map filled to its limits (6 branches, 4 smaller ones each) in a tall video drew "Databases and storage"
    # over "JavaScript behaviour", and its smaller branches stood too small to read on a phone. Fix: a tall map that
    # cannot stand around its centre is drawn as an outline, one branch under the other with its smaller ones indented.
    branch_name_list = ["HTML structure basic", "CSS styles and looks", "JavaScript behaviour",
                        "Databases and stores", "Servers and hosting", "Testing and quality"]
    branch_list = [{"id": f"b{branch}", "label": name,
                    "children": [{"id": f"s{branch}{small}", "label": f"small idea {branch * 4 + small + 1}"}
                                 for small in range(4)]}
                   for branch, name in enumerate(branch_name_list)]
    id_list = ["web"] + [idea["id"] for branch in branch_list for idea in [branch] + branch["children"]]
    spec = {"template": "mind_map", "header": "A full map",
            "web_data": {"centre": {"id": "web", "label": "A web page", "children": branch_list}},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": id_list}]}]}
    box_dict, still = render_mind_map(spec=spec, format_name=video_format.SHORTS, work_dir=Path(tempfile.mkdtemp()))

    harness.check("all 31 ideas are drawn", len(box_dict) == 31, f"{sorted(box_dict)}; {still}")
    idea_list = sorted(box_dict)
    for first_index, first in enumerate(idea_list):
        one = box_dict[first]
        harness.check(f"`{first}` is readable on a phone", one[3] - one[1] >= MIN_FULL_PILL_PX,
                      f"its pill is {one[3] - one[1]:.0f} px high, at least {MIN_FULL_PILL_PX} wanted; {still}")
        for second in idea_list[first_index + 1:]:
            other = box_dict[second]
            overlap_x = min(one[2], other[2]) - max(one[0], other[0])
            overlap_y = min(one[3], other[3]) - max(one[1], other[1])
            harness.check(f"`{first}` and `{second}` stand apart",
                          overlap_x <= 0 or overlap_y <= 0, f"{one} and {other} overlap; {still}")


def test_a_branch_named_executive_functions_holds_its_four_skills_defect():
    # Defect: a video's map of "two kinds of smart" needed the branch "Executive functions" (19 characters) with its
    # four skills under it, but a branch name could hold 16 characters and 3 sub-ideas, so the four skills hung off the
    # centre beside "Intelligence" and the map never showed two kinds. Fix: a branch name holds 20 characters and 4
    # sub-ideas, and the page draws all of them clear of each other, in the wide and the tall format.
    for format_name in video_format.VIDEO_FORMATS:
        work_dir = Path(tempfile.mkdtemp())
        box_dict, still = render_mind_map(spec=TWO_KINDS_SPEC, format_name=format_name, work_dir=work_dir)
        idea_list = sorted(box_dict)
        harness.check(f"{format_name}: all nine ideas are drawn", len(idea_list) == 9, f"{idea_list}; {still}")
        for first_index, first in enumerate(idea_list):
            for second in idea_list[first_index + 1:]:
                one, other = box_dict[first], box_dict[second]
                overlap_x = min(one[2], other[2]) - max(one[0], other[0])
                overlap_y = min(one[3], other[3]) - max(one[1], other[1])
                harness.check(f"{format_name}: `{first}` and `{second}` stand apart",
                              overlap_x <= 0 or overlap_y <= 0, f"{one} and {other} overlap; {still}")
