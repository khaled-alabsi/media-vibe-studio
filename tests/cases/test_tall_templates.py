"""Every template draws a picture that fills a short video's 9:16 screen: each template's own example (the catalogue's for
a Manim template, the contract's for a web one) is rendered for the tall scene, put on the 1080 x 1920 screen as the
assembly does, and its last animation is measured by the tall check. It renders every template: about 20 minutes, so it
runs in the background. `motion` and `custom` are left out: a worker draws them for the frame it is told, so a real
video's frames check them (`mvs check-tall`)."""

import copy
import json
import re
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import avatar_look_service
from services import image_search_service
from services import route_map_service
from services import scene_render_service
from services import tall_check_service
from services import timeline_compile_service
from services import video_assembly_service
from services import video_format_service
from services import web_template_contract_service
from models import video_format

WORKER_DRAWN_TEMPLATES = {"motion", "custom"}                 # laid out by a worker for the frame it is told
ANIMATION_S = 2.0
TITLE_ROWS_PX = 90                                            # a one-line title takes this much from the top of the free space
FULL_REACH_SHARE = 0.8                                        # a drawing that reaches this far across or down the free space cannot grow much more ...
LEAST_DEPTH_SHARE = 0.55                                      # ... and one that reaches across is no band while it is at least this deep
CATALOGUE = config.PLAYBOOK_ROOT / "agent-context" / "contracts" / "template-catalogue.md"
WEB_TEMPLATES = config.PLAYBOOK_ROOT / "renderer_web" / "templates"
EXAMPLE_PHOTO = config.PLAYBOOK_ROOT / "assets" / "sceneries" / "stormy-sky.jpg"


def _measure_reach(screen: Path) -> tuple[float, float]:
    """Give me how far the drawing under the title reaches across and down the space a phone's player leaves free, each from 0 to 1."""

    video = config.settings.video
    pixels = np.asarray(Image.open(screen).convert("RGB")).astype(float)
    top, bottom = video.shorts_safe_top_px + TITLE_ROWS_PX, pixels.shape[0] - video.shorts_safe_bottom_px
    left, right = video.shorts_safe_side_px, pixels.shape[1] - video.shorts_safe_side_px
    background = pixels[top:bottom, :tall_check_service.EDGE_COLUMNS].reshape(-1, 3).mean(axis=0)
    is_content = np.linalg.norm(pixels[top:bottom, left:right] - background, axis=2) > tall_check_service.CONTENT_COLOUR_DISTANCE
    row_list = np.flatnonzero(is_content.any(axis=1))
    column_list = np.flatnonzero(is_content.any(axis=0))
    if row_list.size == 0:
        return 0.0, 0.0

    return (float((column_list[-1] - column_list[0] + 1) / (right - left)), float((row_list[-1] - row_list[0] + 1) / (bottom - top)))


def _read_catalogue_examples() -> dict[str, dict]:
    """Each Manim template's example spec, the first JSON block under its `## \\`name\\`` heading."""

    example_dict = {}
    for section in re.split(r"^## `", CATALOGUE.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        name = section.split("`", 1)[0]
        block = re.search(r"```json\n(.*?)\n```", section, flags=re.DOTALL)
        if block:
            example_dict[name] = json.loads(block.group(1))

    return example_dict


def _read_web_examples() -> dict[str, dict]:
    """Each web template's example spec, built from its contract's example data and events."""

    example_dict = {}
    for path in sorted(WEB_TEMPLATES.glob("*.contract.json")):
        name = path.name.removesuffix(".contract.json")
        example = json.loads(path.read_text(encoding="utf-8"))["example"]
        animation_number_list = sorted({event["animation"] for event in example["events"]})
        animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                      for event in example["events"] if event["animation"] == number]}
                          for number in animation_number_list]
        example_dict[name] = {"template": name, "header": name.replace("_", " ").capitalize(),
                              "web_data": example["data"], "animations": animation_spec_list}

    return example_dict


def _render_on_tall_screen(spec: dict,
                           work_dir: Path,
                           avatar_corner: str | None = None,
                           language: str | None = None,
                           with_video: bool = False) -> Path | str:
    """Render `spec` for the tall scene, put its last animation on the tall screen, and give me that screen's still, or
    why it could not be made. With `avatar_corner`, a small avatar stands in that corner, as a studio scene's
    avatar does, and the drawing keeps clear of it. With `language`, the scene is the video's in that language, as the
    scene build writes it into the timeline. With `with_video`, a web template makes its video too, for a test that
    cuts frames inside an animation."""

    animation_count = len(spec["animations"])
    animations = [{"index": number, "start": ANIMATION_S * (number - 1), "end": ANIMATION_S * number}
             for number in range(1, animation_count + 1)]
    canvas = video_format_service.read_scene_canvas(video_format.SHORTS)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-tall", "animations": animations,
                                                                  "duration": ANIMATION_S * animation_count + 0.5},
                                                                 canvas, 15)
    if not report.ok:
        return f"does not compile: {report.render_summary()}"
    if avatar_corner:
        place = avatar_look_service.find_avatar_place(is_tall=True, corner=avatar_corner, size="small")
        timeline["presenterBox"] = avatar_look_service.find_scene_avatar_box(
            format_name=video_format.SHORTS, kind_name="video", place=place)
    if language:
        timeline["language"] = language
    # A web template's last keyframe is the still these checks read, taken as its last animation settles: it is
    # rendered with no video, about five times sooner. Every template made a whole video here for one frame, and this
    # file's tests took about nine minutes of the suite. The Manim templates still make their video.
    is_web = spec["template"] in config.WEB_TEMPLATE_NAMES and not with_video
    if is_web:
        timeline["layoutOnly"] = True
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    if not rendered["ok"]:
        return f"does not render: {(rendered.get('error') or '')[-200:]}"
    if is_web:
        last_keyframe = sorted((work_dir / "keyframes").glob("*.png"))[-1]
        return _put_on_tall_screen(work_dir=work_dir, scene_still=last_keyframe)

    return _cut_tall_screen(work_dir=work_dir, second=ANIMATION_S * animation_count - 0.2)


def _cut_tall_screen(work_dir: Path,
                     second: float) -> Path:
    """Cut the rendered scene's frame at `second` out of `work_dir`'s video, put it on the tall screen as the assembly
    does, and give me that screen's still."""

    scene_still = work_dir / f"scene-{second:.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.2f}", "-i",
                    str(work_dir / "video.mp4"), "-frames:v", "1", str(scene_still)], check=True)

    return _put_on_tall_screen(work_dir=work_dir, scene_still=scene_still)


def _put_on_tall_screen(work_dir: Path,
                        scene_still: Path) -> Path:
    """Put a still of the rendered scene on the tall screen as the assembly does, and give me that screen's still."""

    screen_still = work_dir / f"screen-{scene_still.stem}.png"
    canvas_filter = video_assembly_service.build_tall_canvas_filter(config.settings.video)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(scene_still), "-filter_complex", canvas_filter,
                    "-map", "[base]", "-frames:v", "1", str(screen_still)], check=True)

    return screen_still


def _render_web_example_on_tall_screen(name: str) -> tuple[tall_check_service.TallFrameResult, dict]:
    """Render the web template `name`'s own example on the tall screen and give me the screen's measure and its layout
    report."""

    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=_read_web_examples()[name], work_dir=work_dir)
    harness.check(f"`{name}` renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))

    return tall_check_service.measure_frame(Image.open(screen)), report


def test_a_tall_room_of_four_places_fills_the_screen_and_draws_no_credit_defect():
    # Defect: a tall unit chart of four places drew a 2 x 2 room of squares that filled 52% of the screen's height, and
    # its credit line ("Fluent Emoji by Microsoft, MIT") stood on the screen's bottom rows, under the captions. Fix: a
    # tall room's places are taller than wide, so the room reaches 60% of the height and more, and no credit is drawn
    # at all: the owner wants credits only in the video's description.
    frame, report = _render_web_example_on_tall_screen(name="unit_chart")
    harness.check("the room of four places fills the tall screen", frame.is_filled,
                  f"fills {frame.largest_share:.0%} of the height; {frame.block_list}")
    credit_id_list = [text["id"] for snapshot in report["snapshots"] for text in snapshot["texts"]
                      if text["id"] == "credits"]
    harness.check("no credit line is on the screen", credit_id_list == [], str(credit_id_list))


def test_a_tall_flowchart_hangs_under_its_title_and_fills_the_screen_defect():
    # Defect: a tall flowchart was centred in the free space under its title, which left 126 px of empty screen between
    # the title and the chart; the picture then filled 59.6% of the screen's height, short of the 60% a viewer needs.
    # Fix: a tall frame's drawing starts at most 80 px under the top of its content area, so title and drawing are one
    # picture of 65% of the height.
    frame, _ = _render_web_example_on_tall_screen(name="flowchart")
    harness.check("the flowchart fills the tall screen", frame.is_filled,
                  f"fills {frame.largest_share:.0%} of the height; {frame.block_list}")


def test_a_room_thing_that_grows_past_the_rooms_end_is_shoved_out_and_the_scene_draws_defect():
    # Defect: in a room of 4 places holding umbrella, call, gift and worry (one place each), growing the worry to 3
    # places left it with no room, and shoving it out read places 4 and 5, which the room does not have: "Cannot read
    # properties of undefined (reading 'y')", and the scene's clip could not be drawn. Fix: a thing that no longer fits
    # is shoved out in the places it held before.
    spec = _read_web_examples()["unit_chart"]
    spec["animations"] = [
        {"animation": 1, "events": [{"action": "show"}]},
        {"animation": 2, "events": [{"action": "put", "targets": [name]} for name in ("umbrella", "call", "gift", "worry")]},
        {"animation": 3, "events": [{"action": "grow", "targets": ["worry", 3]}]},
    ]
    screen = _render_on_tall_screen(spec=spec, work_dir=Path(tempfile.mkdtemp()))
    harness.check("a room whose last thing grows past its end draws", isinstance(screen, Path), str(screen))


def test_a_tall_memory_arrow_ends_at_its_object_defect():
    # Defect: a tall memory scene drew the arrow from a variable to its object in the screen's own units inside the
    # scaled picture, so it left from the screen's right edge instead of from the variable and ended nowhere near the
    # object. Fix: the arrow is drawn in the picture's units; its head stands at the object's right side.
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=_read_web_examples()["memory"], work_dir=work_dir)
    harness.check("`memory` renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    text_box = {text["id"]: text["box"] for text in report["snapshots"][-1]["texts"]}
    harness.check("the example's variable and heap object are on the screen",
                  "slot:user" in text_box and "object:u1" in text_box, str(sorted(text_box)))
    slot_middle = round((text_box["slot:user"][1] + text_box["slot:user"][3]) / 2)
    object_middle = round((text_box["object:u1"][1] + text_box["object:u1"][3]) / 2)
    # the arrow runs down the right side of the picture (right of column 850) from the variable's row to the object's
    right_side = np.asarray(Image.open(screen).convert("L").crop((850, slot_middle, 1080, object_middle)))
    covered_row_share = float((right_side > 100).any(axis=1).mean())
    harness.check("the arrow runs from the variable's row down to the object's row", covered_row_share >= 0.8,
                  f"the arrow is drawn in {covered_row_share:.0%} of the rows between rows {slot_middle} and {object_middle}")


def test_a_tall_linked_list_keeps_its_null_above_the_captions_defect():
    # Defect: a tall linked list that gains a node (an insert) was longer at that moment than at the scene's end, the
    # picture was scaled by the shorter list, and the longer list's "null" stood under the captions (rows 1729 to 1792).
    # Fix: a tall list spreads over the whole room whatever its length, so every moment's list fits.
    _, report = _render_web_example_on_tall_screen(name="linked_list")
    caption_top = config.settings.video.shorts_caption_top_px
    null_bottom_list = [text["box"][3] for snapshot in report["snapshots"] for text in snapshot["texts"]
                        if text["id"] == "null" and text["box"][3] > text["box"][1]]
    harness.check("the list's null is on the screen", len(null_bottom_list) > 0, str(null_bottom_list))
    harness.check("the list's null stays above the captions", max(null_bottom_list) <= caption_top,
                  f"lowest at row {max(null_bottom_list):.0f}, the captions start at {caption_top}")


def test_a_tall_linked_list_whose_head_node_is_removed_keeps_its_head_pointer_in_the_frame_defect():
    # Defect: in a tall linked list with a studio avatar in a corner, whose "head" pointer stood on the first node,
    # removing that node made the node slide to the right and the pointer follow it, and the pointer stayed to the
    # right of the list after the node had faded. The kit measured that pointer as part of the list, shrank the list
    # and moved it into the left third (its middle at column 360 of 1080), and the pointer's name stood at column -33,
    # cut at the frame's left edge. Fix: a pointer on a removed node moves on to the node that takes its place, and a
    # pointer stands on the side its node rests on, whatever the node does while it slides.
    spec = _read_web_examples()["linked_list"]
    spec["animations"] = [{"animation": 1, "events": [{"action": "show"}, {"action": "point", "targets": ["head", 0]}]},
                     {"animation": 2, "events": [{"action": "insert", "targets": [1, 9]}]},
                     {"animation": 3, "events": [{"action": "remove", "targets": [0]}]}]
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir, avatar_corner="bottom-left")
    harness.check("the list with a removed head node renders for the tall scene", isinstance(screen, Path), str(screen))
    width = Image.open(screen).size[0]
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    pointer_box_list = [text["box"] for snapshot in report["snapshots"] for text in snapshot["texts"]
                        if text["id"] == "pointer:head" and text["box"][3] > text["box"][1]]
    harness.check("the head pointer is on the screen", len(pointer_box_list) > 0, str(pointer_box_list))
    harness.check("the head pointer's name stays inside the frame at every moment",
                  min(box[0] for box in pointer_box_list) >= 0 and max(box[2] for box in pointer_box_list) <= width,
                  f"the name runs from column {min(box[0] for box in pointer_box_list):.0f} to column "
                  f"{max(box[2] for box in pointer_box_list):.0f} of {width}")
    last_text_list = report["snapshots"][-1]["texts"]
    pointer_box = [text["box"] for text in last_text_list if text["id"] == "pointer:head"][0]
    node_box_list = [text["box"] for text in last_text_list if text["id"].startswith("node:") and text["box"][3] > text["box"][1]]
    first_node_box = min(node_box_list, key=lambda box: box[1])
    harness.check("at the end the head pointer stands beside the list's first node, on its left",
                  pointer_box[2] <= first_node_box[0] and first_node_box[0] - pointer_box[2] <= 400
                  and abs((pointer_box[1] + pointer_box[3]) / 2 - (first_node_box[1] + first_node_box[3]) / 2) <= 60,
                  f"the pointer's name covers columns {pointer_box[0]:.0f} to {pointer_box[2]:.0f}, rows "
                  f"{pointer_box[1]:.0f} to {pointer_box[3]:.0f}; the first node's value covers columns "
                  f"{first_node_box[0]:.0f} to {first_node_box[2]:.0f}, rows {first_node_box[1]:.0f} to {first_node_box[3]:.0f}")
    pixels = np.asarray(Image.open(screen).convert("RGB")).astype(int)
    painted_columns = np.where((np.abs(pixels[300:1650] - pixels[5, 5]).sum(axis=2) > 60).sum(axis=0) >= 4)[0]
    picture_middle = (painted_columns.min() + painted_columns.max()) / 2
    harness.check("the list and its pointer stand in the middle of the screen", abs(picture_middle - width / 2) <= 60,
                  f"the picture's middle is column {picture_middle:.0f}, the screen's middle column {width / 2:.0f}")
    harness.check("the list stays inside the screen", painted_columns.min() >= 40 and painted_columns.max() <= width - 40,
                  f"the picture runs from column {painted_columns.min()} to column {painted_columns.max()} of {width}")


def test_a_tall_map_of_the_whole_world_fills_the_screen_defect():
    # Defect: a tall map with the view "world" was twice as wide as high, so the land stood 25% of the screen's height
    # near the top and the rest of the screen was empty. Fix: a tall frame draws the world upright as a Mercator map,
    # which is as high as wide: the land stands 40% of the screen's height or more, in the middle of a sea box as high
    # as the content area; the names of the places stay above the captions.
    spec = _read_web_examples()["map"]
    spec["web_data"] = {**spec["web_data"], "view": "world"}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the whole-world map renders for the tall scene", isinstance(screen, Path), str(screen))
    frame = tall_check_service.measure_frame(Image.open(screen))
    harness.check("the whole-world map fills the tall screen", frame.is_filled,
                  f"fills {frame.largest_share:.0%} of the height; {frame.block_list}")
    pixels = np.asarray(Image.open(screen).convert("RGB")).astype(int)
    box_end = frame.block_list[0][1]
    sea = pixels[box_end - 40, 540]                          # the sea box's colour, in its bottom part
    is_sea_row = np.abs(pixels[:, 540] - sea).sum(axis=1) < 10
    box_top = int(np.argmax(is_sea_row))                      # the first row that is the sea box's
    land_row_list = np.where((np.abs(pixels[:, 150:930] - sea).sum(axis=2) > 25).sum(axis=1) >= 30)[0]
    land_row_list = land_row_list[(land_row_list > box_top) & (land_row_list < box_end)]
    land_top, land_bottom = int(land_row_list.min()), int(land_row_list.max())
    land_share = (land_bottom - land_top) / pixels.shape[0]
    harness.check("the land stands 40% of the screen's height or more", land_share >= 0.4,
                  f"the land runs from row {land_top} to row {land_bottom}, {land_share:.0%} of the height")
    box_middle = (box_top + box_end) / 2
    land_middle = (land_top + land_bottom) / 2
    harness.check("the land stands in the middle of the sea box", abs(land_middle - box_middle) <= 50,
                  f"the land's middle is row {land_middle:.0f}, the box's middle row {box_middle:.0f}")
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    caption_top = config.settings.video.shorts_caption_top_px
    place_box_list = [text["box"] for text in report["snapshots"][-1]["texts"] if text["id"].startswith("place:")]
    harness.check("the map names its two places", len(place_box_list) == 2, str(place_box_list))
    harness.check("the places' names end above the captions", max(box[3] for box in place_box_list) <= caption_top,
                  f"lowest name ends at row {max(box[3] for box in place_box_list):.0f}, the captions start at {caption_top}")


def test_a_tall_physics_world_fills_the_screen_with_sky_and_ground_defect():
    # Defect: a tall physics scene laid out for a wide frame (a ball, boxes and a ramp; a pendulum and a bouncing
    # ball) drew its bodies in a band at the top and an empty ground block under them: the ramp scene filled 52% of
    # the screen's height and the pendulum scene 34%, with a gap of sky between its parts. Fix: a tall frame draws the
    # world as one tall panel, sky above and a thin ground slab at the bottom, so the bodies stand on the ground.
    scene_list = {
        "ball, boxes and a ramp": {
            "data": {"gravity": 1, "ramps": [{"x": 700, "y": 620, "length": 500, "angle": 35}],
                     "bodies": [{"id": "ball", "shape": "ball", "x": 560, "y": 330, "size": 100, "label": "1 kg",
                                 "held": True},
                                {"id": "box", "shape": "box", "x": 1100, "y": 900, "size": 110, "mass": 20,
                                 "label": "20 kg"},
                                {"id": "crate", "shape": "box", "x": 1300, "y": 900, "size": 100, "style": "secondary",
                                 "bounce": 0.2}]},
            "animations": [{"animation": 1, "events": [{"action": "highlight", "targets": ["ball"]}]},
                      {"animation": 2, "events": [{"action": "release", "targets": ["ball"]}]},
                      {"animation": 3, "events": [{"action": "push", "targets": ["crate", -6, 0]}]}]},
        "pendulum and a bouncing ball": {
            "data": {"gravity": 1.2,
                     "bodies": [{"id": "bob", "shape": "ball", "x": 1230, "y": 140, "size": 80, "style": "secondary"},
                                {"id": "drop", "shape": "ball", "x": 600, "y": 300, "size": 90, "held": True,
                                 "bounce": 0.8, "style": "success", "label": "bounce"}],
                     "pendulums": [{"id": "swing", "pivot": [1000, 140], "body": "bob"}]},
            "animations": [{"animation": 1, "events": [{"action": "highlight", "targets": ["bob"]}]},
                      {"animation": 2, "events": [{"action": "release", "targets": ["drop"]}]},
                      {"animation": 3, "events": [{"action": "push", "targets": ["bob", 4, 0]}]}]}}
    for scene_name, scene in scene_list.items():
        spec = {"template": "physics", "header": scene_name.capitalize(), "web_data": scene["data"],
                "animations": scene["animations"]}
        screen = _render_on_tall_screen(spec=spec, work_dir=Path(tempfile.mkdtemp()))
        harness.check(f"the {scene_name} renders for the tall scene", isinstance(screen, Path), str(screen))
        frame = tall_check_service.measure_frame(Image.open(screen))
        harness.check(f"the {scene_name} fills the tall screen", frame.is_filled,
                      f"fills {frame.largest_share:.0%} of the height; {frame.block_list}")


def test_a_gauge_writes_a_space_between_its_number_and_a_word_unit_defect():
    # Defect: a gauge dial with the unit "EUR" wrote its reading "600EUR", the number and the unit run together. Fix: a
    # unit that starts with a letter stands after a space ("600 EUR"); a symbol unit keeps hugging the number ("92%").
    percent_spec = _read_web_examples()["gauge"]
    money_spec = {"template": "gauge", "header": "Price",
                  "web_data": {"kind": "dial", "min": 0, "max": 1000, "unit": "EUR", "caption": "Price"},
                  "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "set", "targets": [250]}]},
                            {"animation": 2, "events": [{"action": "set", "targets": [600]}]}]}
    for spec, expected_text in ((money_spec, "600 EUR"), (percent_spec, "92%")):
        work_dir = Path(tempfile.mkdtemp())
        screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
        harness.check(f"the gauge reading {expected_text!r} renders for the tall scene", isinstance(screen, Path), str(screen))
        report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
        value_text_list = [text["text"] for text in report["snapshots"][-1]["texts"] if text["id"] == "value"]
        harness.check(f"the dial writes its reading as {expected_text!r}", value_text_list == [expected_text],
                      f"the dial's value text is {value_text_list}")


def test_a_tall_gauge_reading_with_a_long_unit_stays_on_one_line_above_the_caption_defect():
    # Defect: a tall gauge dial reading "30000 C" is wider than the reading's 800 px box at 200 px, so it broke after
    # the number and its second line stood on the caption. Fix: the reading never breaks and is centred on the hub.
    spec = {"template": "gauge", "header": "Heat",
            "web_data": {"kind": "dial", "min": 0, "max": 30000, "unit": "C", "caption": "Heat of a bolt"},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "set", "targets": [5500]}]},
                      {"animation": 2, "events": [{"action": "set", "targets": [30000]}]}]}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the gauge with a long reading renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    box_dict = {text["id"]: text["box"] for text in report["snapshots"][-1]["texts"] if text["id"] in ("value", "caption")}
    harness.check("the reading ends above the caption", box_dict["value"][3] <= box_dict["caption"][1],
                  f"reading box {box_dict['value']}, caption box {box_dict['caption']}")


def test_a_tall_gauge_reading_of_seven_digits_and_a_long_unit_fits_between_the_players_sides_defect():
    # Defect: a tall gauge reading "1234567 km/h" was cut at both edges of the frame.
    # Fix: the reading shrinks until its longest value fits between the sides the player covers.
    spec = {"template": "gauge", "header": "Speed",
            "web_data": {"kind": "dial", "min": 0, "max": 2000000, "unit": "km/h", "caption": "Speed of light"},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "set", "targets": [1234567]}]}]}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the gauge with a seven-digit reading renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    box = [text["box"] for text in report["snapshots"][-1]["texts"] if text["id"] == "value"][0]
    harness.check("the reading is no wider than the frame between the player's sides (840 px)", box[2] - box[0] <= 841,
                  f"reading box {box}")


def test_a_tall_process_path_with_side_paths_stands_its_steps_in_a_column_with_the_side_paths_beside_them_defect():
    # Defect: a tall process path with side paths kept the wide row in 840 px, so each step card was about 140 px wide and its
    # words touched the card's edges. Fix: the steps stand in a column and each side path stands to the right of its step.
    example = web_template_contract_service.load_web_template_contracts()["process_path"].example
    spec = {"template": "process_path", "header": "Process",
            "web_data": copy.deepcopy(example["data"]),
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": [step["id"] for step in example["data"]["steps"]]
                                                        + [branch["id"] for branch in example["data"]["branches"]]}]}]}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the process path with side paths renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    box_of = {text["id"]: text["box"] for text in report["snapshots"][-1]["texts"] if text["id"].startswith("card:")}
    step_ids = [f"card:{step['id']}" for step in example["data"]["steps"]]
    branch_box = {f"card:{branch['id']}": (f"card:{branch['from']}") for branch in example["data"]["branches"]}
    harness.check("the steps stand one under the other", all(box_of[a][1] < box_of[b][1] for a, b in zip(step_ids, step_ids[1:])
                                                             if a in box_of and b in box_of), str(box_of))
    harness.check("each side path stands to the right of its step",
                  all(box_of[branch][0] > box_of[step][2] for branch, step in branch_box.items() if branch in box_of and step in box_of),
                  str(box_of))
    harness.check("every word box is inside the frame", all(box[0] >= 0 and box[2] <= 1080 for box in box_of.values()), str(box_of))


def test_a_tall_chapter_title_of_one_long_word_stands_on_one_line_defect():
    # Defect: a tall chapter card titled "Thunderstorm" broke the word in two lines ("Thunderstor", "m"): only the card's
    # height was fitted, and its width was measured before the bold font loaded. Fix: the title waits for the font and is
    # shrunk until its longest word fits the card's width.
    spec = {"template": "chapter", "header": "Storm",
            "web_data": {"label": "Weather", "title": "Thunderstorm", "subtitle": "from warm air to a flash"},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": [{"action": "show", "targets": ["subtitle"]}]}]}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the chapter card renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    title = [text for text in report["snapshots"][-1]["texts"] if text["id"] == "title"][0]
    line_count = round((title["box"][3] - title["box"][1]) / title["lineHeightPx"])
    harness.check("the one-word title stands on one line", line_count == 1, f"title box {title['box']}, line height {title['lineHeightPx']}")


def test_a_kinetic_text_comma_stays_on_the_word_before_it_defect():
    # Defect: a phrase "**Erzeugen**, durch das Netz" drew the comma as a word of its own, alone on a line between two
    # words of the tall scene, where each word has its own line. Fix: punctuation written against a marked word stays on it.
    template_text = (WEB_TEMPLATES / "kinetic_text.html").read_text(encoding="utf-8")
    function_text = template_text[template_text.index("function splitPhrase"):template_text.index("D2V.defineTemplate")]
    script = (f"{function_text}\nconst phrase = process.argv[1];"
              "console.log(JSON.stringify(splitPhrase(phrase).map((entry) => entry.word)));")
    words = {}
    for phrase in ["**Erzeugen**, durch das Netz **leiten**, **nutzen**", "(**a b**) and *c*.", "5*3 is **x**"]:
        done = subprocess.run(["node", "-e", script, phrase], capture_output=True, text=True, check=True)
        words[phrase] = json.loads(done.stdout)
    harness.check("a comma after a marked word is written on that word",
                  words["**Erzeugen**, durch das Netz **leiten**, **nutzen**"]
                  == ["Erzeugen,", "durch", "das", "Netz", "leiten,", "nutzen"],
                  str(words))
    harness.check("brackets and a full stop stay on the marked words they touch",
                  words["(**a b**) and *c*."] == ["(a", "b)", "and", "c."], str(words))
    harness.check("a star inside a plain word is no mark", words["5*3 is **x**"] == ["5*3", "is", "x"], str(words))


def test_a_quiz_option_that_starts_with_the_word_a_does_not_read_as_its_letter_written_twice_defect():
    # Defect: a quiz option "A pie chart" in the first place was drawn "A  A pie chart": the option's letter and the
    # option's own first word looked like one letter written twice. Fix: the letter is written "A)", and a letter
    # label a worker already put in front of its option ("B) A bell curve") is not written a second time.
    spec = {"template": "text_card", "header": "Quiz",
            "web_data": {"kind": "quiz", "question": "Which picture shows how values spread around an average?",
                         "choices": ["A pie chart", "B) A bell curve", "A flow chart", "(D) A map"], "answer": 1},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": [{"action": "think"}]},
                      {"animation": 3, "events": [{"action": "reveal"}]}]}
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir)
    harness.check("the quiz card renders for the tall scene", isinstance(screen, Path), str(screen))
    report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
    choice_text_list = [text["text"] for text in report["snapshots"][-1]["texts"] if text["id"].startswith("choice:")]
    expected_list = ["A) A pie chart", "B) A bell curve", "C) A flow chart", "D) A map"]
    harness.check("each quiz option is its own letter, a bracket and the option's words, the letter once",
                  sorted(choice_text_list) == sorted(expected_list), f"the options read {choice_text_list}")


def test_a_myth_and_fact_card_writes_its_stamp_and_label_in_the_videos_language_defect():
    # Defect: a German video's myth-and-fact card stamped "MYTH" and labelled the true statement "FACT", English words
    # fixed in the page. Fix: the stamp and the label are written in the video's language (English "MYTH" and "FACT",
    # German "MYTHOS" and "FAKT"), and the card's data can name them (myth_word, fact_word) for any other language.
    base_spec = _read_web_examples()["text_card"]
    named_spec = {**base_spec, "web_data": {**base_spec["web_data"], "myth_word": "FALSCH", "fact_word": "RICHTIG"}}
    case_list = ((base_spec, "de", ["MYTHOS", "FAKT"]), (base_spec, "en", ["MYTH", "FACT"]),
                 (base_spec, "tr", ["EFSANE", "GERÇEK"]), (named_spec, "de", ["FALSCH", "RICHTIG"]))
    for spec, language, expected_list in case_list:
        work_dir = Path(tempfile.mkdtemp())
        screen = _render_on_tall_screen(spec=spec, work_dir=work_dir, language=language)
        harness.check(f"the {language} myth-and-fact card renders for the tall scene", isinstance(screen, Path), str(screen))
        report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
        text_dict = {text["id"]: text["text"] for text in report["snapshots"][-1]["texts"]}
        written_list = [text_dict.get("stamp"), text_dict.get("fact-label")]
        harness.check(f"the {language} card writes its stamp and label as {expected_list}", written_list == expected_list,
                      f"the card writes {written_list}")


def test_a_tall_funnels_leaving_dots_stay_beside_the_band_they_left_defect():
    # Defect: on a tall frame the red dots of the people who drop out of a funnel slid out to the frame's side edges
    # (500 px from the middle), far from the narrow lower bands they left, and fell down the screen's sides. Fix: a
    # leaving dot slides out of the gap just beside the band it left and falls a short way while it fades.
    spec = _read_web_examples()["funnel"]
    spec["animations"] = [{"animation": 1, "events": [{"action": "show"}]}, {"animation": 2, "events": [{"action": "pour"}]},
                     {"animation": 3, "events": [{"action": "highlight", "targets": ["cart"]}]}]
    work_dir = Path(tempfile.mkdtemp())
    screen = _render_on_tall_screen(spec=spec, work_dir=work_dir, with_video=True)
    harness.check("the funnel renders for the tall scene", isinstance(screen, Path), str(screen))
    farthest_column_list = []
    red_pixel_count = 0
    for second in (2.7, 2.9, 3.1):
        pixels = np.asarray(Image.open(_cut_tall_screen(work_dir=work_dir, second=second)).convert("RGB")).astype(int)
        red_mask = ((pixels[:, :, 0] - pixels[:, :, 1] > 90) & (np.abs(pixels[:, :, 1] - pixels[:, :, 2]) < 25)
                    & (pixels[:, :, 0] > 200))
        red_column_list = np.where(red_mask.sum(axis=0) > 0)[0]
        red_pixel_count += int(red_mask.sum())
        if len(red_column_list) > 0:
            farthest_column_list.append(int(np.abs(red_column_list - pixels.shape[1] / 2).max()))
    harness.check("the pour shows red dots of people leaving", red_pixel_count >= 200, f"{red_pixel_count} red pixels")
    harness.check("the leaving dots stay within 230 px of the funnel's middle line",
                  len(farthest_column_list) > 0 and max(farthest_column_list) <= 230,
                  f"the farthest red dot is {farthest_column_list} px from the middle at 2.7 s, 2.9 s and 3.1 s")


def test_every_template_fills_the_tall_screen_defect():
    # Defect: every template was reported to the owner as tall because it fit its 1080 x 1040 scene box, while on the
    # 1080 x 1920 screen that box is a band in the middle: round 14's scenes filled 21% to 47% of the screen's height,
    # and the owner had to say "not tall" again and again. Fix: this test measures each template on the screen.
    original_find_picture = image_search_service.find_picture
    original_build_credit = image_search_service.build_credit
    image_search_service.find_picture = lambda query, **kwargs: SimpleNamespace(path=str(EXAMPLE_PHOTO))
    image_search_service.build_credit = lambda picture: "Photo: Example Author, CC BY-SA 4.0"
    try:
        example_dict = {**_read_catalogue_examples(), **_read_web_examples()}
        # only the tools a tall video offers: the Studio and a run leave the others out of it
        offered_names = set(config.TEMPLATE_NAMES) & set(config.settings.render.tall_templates)
        # a page that keeps the whole frame paints it from edge to edge (a photo, a map, a film), with its year or its tag at the very top:
        # it has no band to measure, and `test_new_scenes_draw` draws each of them tall
        whole_frame_names = {path.stem for path in WEB_TEMPLATES.glob("*.html") if "keepWholeFrame()" in path.read_text(encoding="utf-8")}
        for name in sorted(offered_names - WORKER_DRAWN_TEMPLATES - whole_frame_names):
            if name not in example_dict:
                harness.check(f"`{name}` has an example to render", False, "no example in its catalogue or contract")
                continue
            work_dir = Path(tempfile.mkdtemp())
            screen = _render_on_tall_screen(spec=example_dict[name], work_dir=work_dir)
            if isinstance(screen, str):
                harness.check(f"`{name}` renders for the tall scene", False, screen)
                continue
            frame = tall_check_service.measure_frame(Image.open(screen))
            # a clock or a triangle is as wide as it is tall: it fills the free space when it reaches across it, though the bottom 420 px a
            # player covers and the title's rows leave it less than 60% of the whole screen
            across, down = _measure_reach(screen=screen)
            is_as_large_as_can_be = down >= FULL_REACH_SHARE or (across >= FULL_REACH_SHARE and down >= LEAST_DEPTH_SHARE)
            harness.check(f"`{name}` fills the tall screen", frame.is_filled or is_as_large_as_can_be,
                          f"its picture fills {frame.largest_share:.0%} of the height, {across:.0%} across and {down:.0%} down the free space; "
                          f"{frame.block_list}; {screen}")
            # Defect: on the whole tall screen a four-line title ended at row 1579 and a chart's unit words at row
            # 1591, under the captions that start at row 1540. Fix: every template keeps its words between the route
            # strip and the captions (a backdrop drawn over the whole screen may lie under both).
            strip_bottom = route_map_service.BAND_TOP + route_map_service.BAND_HEIGHT
            caption_top = config.settings.video.shorts_caption_top_px
            report = json.loads((work_dir / "layout-report.json").read_text(encoding="utf-8"))
            covered = sorted({f"{text['id']} rows {round(text['box'][1])}-{round(text['box'][3])}"
                              for snapshot in report["snapshots"] for text in snapshot["texts"]
                              if text["box"][3] > text["box"][1]          # an empty field has no box to cover
                              and (text["box"][1] < strip_bottom or text["box"][3] > caption_top)})
            harness.check(f"`{name}` keeps its words clear of the route strip and the captions", not covered,
                          f"{covered}; the strip ends at {strip_bottom}, the captions start at {caption_top}; {screen}")
    finally:
        image_search_service.find_picture = original_find_picture
        image_search_service.build_credit = original_build_credit
