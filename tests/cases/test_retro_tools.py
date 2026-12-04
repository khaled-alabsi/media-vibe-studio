"""The pixel-RPG menu skin of the `score_screen` page and the "Old screen" filter: the contract offers the skin, the page draws
its windows, status bars, pointing hand and dialogue arrow in a wide and a tall frame, the arcade skin stays as it was, and the
filter lays scanlines and darker corners over any scene video, for a scene or for the whole project."""

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness
from support.page_probe import ANIMATION_LIST, SCENE_SECONDS, TALL, WIDE, make_case, make_timeline, probe

import config
from schemas.direction_record import DirectionRecord
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import screen_filter_service
from services import timeline_compile_service
from services import web_template_contract_service

FILL_SHARE = 0.55                                             # the menu fills at least this share of the drawing area's height
SCORE_DATA = {"players": [{"id": "start", "name": "Where I started", "note": "IQ3_S, one card, 16 GB"},
                          {"id": "best", "name": "Best setup", "note": "Q2_0, one card, 48 GB"}],
              "rows": [{"id": "write", "label": "Writing, tokens a second",
                        "values": [{"text": "24.8", "fill": 0.2}, {"text": "72.6", "fill": 0.8, "best": True}]},
                       {"id": "read", "label": "Reading, tokens a second",
                        "values": [{"text": "202.2", "fill": 0.2}, {"text": "682.1", "fill": 0.9, "best": True}]}],
              "banner": {"id": "msg", "text": "Buy memory first. Keep one card."}}
SHOW_AND_RING = [(1, {"action": "show", "targets": ["start", "best", "write", "read", "msg"], "step": 0.1, "seconds": 0.5}),
                 (2, {"action": "highlight", "targets": ["read"]})]
MENU_SCRIPT = """
  const area = D2V.contentArea();
  const boxes = [...document.querySelectorAll(".ss-box, .ss-banner")].map((box) => box.getBoundingClientRect());
  const stage = document.getElementById("stage");
  const hands = [...document.querySelectorAll(".ss-hand")].map((hand) => Number(getComputedStyle(hand).opacity));
  const arrow = document.querySelector(".ss-more");
  return {area: {top: area.top, bottom: area.bottom, left: area.left, right: area.right},
          top: Math.min(...boxes.map((box) => box.top)), bottom: Math.max(...boxes.map((box) => box.bottom)),
          left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right)),
          isMenu: stage.classList.contains("ss-rpg"), hands, arrowShown: arrow ? getComputedStyle(arrow).visibility : "none",
          windowEdge: getComputedStyle(document.querySelector(".ss-box"), "::before").borderTopColor};
"""
FLAT_VIDEO_SIZE = (320, 180)
FILTER_FRAMES = 15
OUTPUT_FOLDER = config.PLAYBOOK_ROOT / "temp" / "retro-tools"


def _make_flat_video(folder: Path) -> Path:
    """Give me a one-second video of one flat grey, 320 x 180, so every change in it comes from the filter."""

    video_path = folder / "flat.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"color=c=0x808080:s={FLAT_VIDEO_SIZE[0]}x{FLAT_VIDEO_SIZE[1]}:r={FILTER_FRAMES}", "-frames:v", str(FILTER_FRAMES),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video_path)], check=True)

    return video_path


def _cut_frame(video_path: Path,
               second: float) -> np.ndarray:
    """Give me the picture of the video at `second`, as rows of red, green and blue."""

    frame_path = video_path.with_name(f"{video_path.stem}-{second:.2f}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{second:.3f}", "-i", str(video_path), "-frames:v", "1",
                    str(frame_path)], check=True)

    return np.asarray(Image.open(frame_path).convert("RGB")).astype(float)


def _read_video_shape(video_path: Path) -> tuple[int, int, int]:
    """Give me the video's width, height and number of frames."""

    probe_run = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                                "stream=width,height,nb_read_frames", "-of", "json", str(video_path)],
                               capture_output=True, text=True, check=True)
    stream = json.loads(probe_run.stdout)["streams"][0]

    return stream["width"], stream["height"], int(stream["nb_read_frames"])


def test_the_score_screen_contract_offers_the_menu_skin_and_the_director_can_pick_the_filter():
    contract = web_template_contract_service.load_web_template_contracts()["score_screen"]
    skin = contract.data_schema["properties"]["skin"]
    harness.check("the contract's skin is the arcade look or the pixel RPG menu", skin["enum"] == ["arcade", "rpg_menu"], str(skin))
    harness.check("each skin has a title the studio's form shows", set(skin["enum_titles"]) == {"arcade", "rpg_menu"}, str(skin))
    harness.check("the use-for text says when the menu skin fits",
                  "rpg_menu" in contract.use_for and "role-playing" in contract.use_for, contract.use_for[:200])
    record = DirectionRecord.model_validate({"cast": [], "scenes": [{"id": "s1", "template": "score_screen", "shots": [],
                                                                     "screen_filter": "off"}],
                                             "screen_filter": "old_screen"})
    harness.check("the director's answer can name the filter for the video and for one scene",
                  record.screen_filter == "old_screen" and record.scenes[0].screen_filter == "off", str(record))


def test_the_menu_skin_fills_a_wide_and_a_tall_frame_and_the_hand_points_at_the_ringed_row():
    data = {**SCORE_DATA, "skin": "rpg_menu"}
    wide, tall = probe([make_case("score_screen", data, SHOW_AND_RING, MENU_SCRIPT, resolution=WIDE),
                        make_case("score_screen", data, SHOW_AND_RING, MENU_SCRIPT, resolution=TALL)])
    if not (wide and tall):
        return
    for name, found in (("wide", wide), ("tall", tall)):
        area_height = found["area"]["bottom"] - found["area"]["top"]
        height = found["bottom"] - found["top"]
        harness.check(f"the menu fills the {name} frame's drawing area", height >= FILL_SHARE * area_height
                      and found["left"] >= found["area"]["left"] - 12 and found["right"] <= found["area"]["right"] + 12,
                      f"{height:.0f} px high of {area_height:.0f} px, left {found['left']:.0f}, right {found['right']:.0f}")
        harness.check(f"the {name} frame draws the menu skin", found["isMenu"] is True, str(found["isMenu"]))
        harness.check(f"only the ringed row's hand shows in the {name} frame (one hand a row, the second row's lit)",
                      found["hands"] == [0.0, 1.0] or found["hands"] == [0, 1], str(found["hands"]))
        harness.check(f"the {name} window's edge is the ink colour of the pixel RPG", found["windowEdge"] == "rgb(24, 20, 37)", found["windowEdge"])


def test_the_dialogue_arrow_of_the_menu_skin_blinks_once_the_line_is_typed():
    data = {**SCORE_DATA, "skin": "rpg_menu"}
    times = [0.2, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0]
    found_list = probe([make_case("score_screen", data, SHOW_AND_RING, MENU_SCRIPT, time=time, resolution=WIDE) for time in times])
    if not all(found_list):
        return
    states = [found["arrowShown"] for found in found_list]
    harness.check("the arrow is hidden while the line is still being typed", states[0] == "hidden", str(states))
    harness.check("after the line is typed the arrow shows and hides again", "visible" in states[1:] and "hidden" in states[1:], str(states))


def test_the_arcade_skin_stays_the_default_and_draws_no_hand():
    (plain,) = probe([make_case("score_screen", SCORE_DATA, SHOW_AND_RING, MENU_SCRIPT, resolution=WIDE)])
    if not plain:
        return
    harness.check("a score screen with no skin is the arcade one", plain["isMenu"] is False and plain["hands"] == [] and plain["arrowShown"] == "none",
                  str(plain))


def test_a_skin_the_contract_does_not_list_is_refused_at_compile():
    spec = VisualSpec.model_validate({"template": "score_screen", "header": "Round 19", "web_data": {**SCORE_DATA, "skin": "cartoon"},
                                      "animations": [{"animation": 1, "events": [SHOW_AND_RING[0][1]]}]})
    timeline, report = timeline_compile_service.compile_timeline(spec, {"slug": "s01-round19", "duration": SCENE_SECONDS,
                                                                        "animations": ANIMATION_LIST}, WIDE, 15)
    harness.check("an unknown skin is refused", timeline is None and not report.ok, str([finding.as_dict() for finding in report.findings]))


def test_the_studios_menu_example_scene_compiles_in_a_wide_and_a_tall_frame():
    template = json.loads((config.PLAYBOOK_ROOT / "studio" / "scene_templates" / "the-final-score-as-a-pixel-rpg-menu"
                           / "template.json").read_text(encoding="utf-8"))
    scene = template["scene"]
    animation_list = [{"index": number, "start": 2.5 * (number - 1), "end": 2.5 * number} for number in range(1, len(scene["animations"]) + 1)]
    spec = VisualSpec.model_validate({"template": scene["template"], "header": scene["title"], "web_data": scene["data"],
                                      "animations": [{"animation": number, "events": animation["events"]}
                                                     for number, animation in enumerate(scene["animations"], start=1)]})
    for name, size in (("wide", WIDE), ("tall", TALL)):
        timeline, report = timeline_compile_service.compile_timeline(spec, {"slug": "s01-menu", "duration": 10.5, "animations": animation_list}, size, 15)
        harness.check(f"the studio's menu example scene compiles in a {name} frame", timeline is not None and report.ok,
                      str([finding.as_dict() for finding in report.findings]))
    harness.check("the example scene uses the menu skin and the project look the pixel game suits", scene["data"]["skin"] == "rpg_menu" and scene["style"] == "neon",
                  str(scene["data"]["skin"]))


def test_the_projects_filter_and_a_scenes_own_choice_decide_which_scenes_are_filtered():
    pick = screen_filter_service.pick_filter
    harness.check("a scene with no filter of its own follows the project's", pick(project_filter="old_screen", scene_filter=None) == "old_screen")
    harness.check("a scene's own filter wins over a project with none", pick(project_filter=None, scene_filter="old_screen") == "old_screen")
    harness.check("a scene set to off stays plain in a filtered project", pick(project_filter="old_screen", scene_filter="off") == "")
    harness.check("a project with no filter leaves every scene plain", pick(project_filter=None, scene_filter="") == "")


def test_the_old_screen_filter_draws_scanlines_and_darker_corners_over_a_flat_grey_video():
    with tempfile.TemporaryDirectory() as folder:
        video_path = _make_flat_video(Path(folder))
        plain_frame = _cut_frame(video_path, 0.3)
        screen_filter_service.apply_filter(filter_name="old_screen", video_path=video_path, quality="preview")
        width, height, frame_count = _read_video_shape(video_path)
        filtered_frame = _cut_frame(video_path, 0.3)
    harness.check("the filtered video keeps its size and its number of frames", (width, height, frame_count) == (*FLAT_VIDEO_SIZE, FILTER_FRAMES),
                  str((width, height, frame_count)))
    row_means = filtered_frame[:, 100:220].mean(axis=(1, 2))
    harness.check("the flat picture now has lines: its rows differ in brightness by more than 3 of 255", float(row_means.std()) > 3.0,
                  f"rows' spread {row_means.std():.2f}, plain {plain_frame[:, 100:220].mean(axis=(1, 2)).std():.2f}")
    corner = filtered_frame[:12, :12].mean()
    centre = filtered_frame[84:96, 154:166].mean()
    harness.check("the corners are darker than the middle", corner < centre - 8, f"corner {corner:.1f}, middle {centre:.1f}")


def test_the_old_screen_filter_keeps_every_frame_in_order_when_the_frames_do_not_divide_among_its_pages():
    ramp_frames = 11                                              # more than the filter's pages, and not a multiple of them
    with tempfile.TemporaryDirectory() as folder:
        video_path = Path(folder) / "ramp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"color=c=black:s={FLAT_VIDEO_SIZE[0]}x{FLAT_VIDEO_SIZE[1]}:r={ramp_frames},geq=lum='30+N*18':cb=128:cr=128",
                        "-frames:v", str(ramp_frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video_path)], check=True)
        screen_filter_service.apply_filter(filter_name="old_screen", video_path=video_path, quality="preview")
        width, height, frame_count = _read_video_shape(video_path)
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video_path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True, check=True).stdout
    frame_means = np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width).astype(float).mean(axis=(1, 2))
    harness.check("the filtered ramp video keeps its size and all 11 frames", (width, height, frame_count) == (*FLAT_VIDEO_SIZE, ramp_frames),
                  str((width, height, frame_count)))
    harness.check("the frames come out in the order they went in: each is brighter than the one before", bool(np.all(np.diff(frame_means) > 0)),
                  str(frame_means.round(1).tolist()))


def test_a_filter_name_the_program_does_not_know_is_refused_and_no_filter_leaves_the_file_alone():
    with tempfile.TemporaryDirectory() as folder:
        video_path = _make_flat_video(Path(folder))
        before = video_path.read_bytes()
        screen_filter_service.apply_filter(filter_name="", video_path=video_path)
        harness.check("an empty filter name leaves the video byte for byte as it was", video_path.read_bytes() == before)
        try:
            screen_filter_service.apply_filter(filter_name="sepia", video_path=video_path)
        except ValueError as refused:
            harness.check("an unknown filter is refused by name", "sepia" in str(refused), str(refused))
            return
    harness.check("an unknown filter is refused by name", False, "no error")


def test_a_scene_with_the_filter_renders_the_same_length_and_a_different_picture():
    timeline = make_timeline("score_screen", {**SCORE_DATA, "skin": "rpg_menu"}, SHOW_AND_RING)
    timeline["duration"] = 2.0
    results = {}
    for name, screen_filter in (("plain", ""), ("filtered", "old_screen")):
        scene_dir = Path(tempfile.mkdtemp())
        (scene_dir / "timeline.json").write_text(json.dumps({**timeline, "fps": 10, "screenFilter": screen_filter}), encoding="utf-8")
        rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
        harness.check(f"the {name} scene renders", rendered["ok"], rendered["error"])
        if not rendered["ok"]:
            return
        results[name] = scene_dir / "video.mp4"
    plain_shape, filtered_shape = _read_video_shape(results["plain"]), _read_video_shape(results["filtered"])
    harness.check("the filtered scene has the plain scene's size and frame count", plain_shape == filtered_shape, f"{plain_shape} against {filtered_shape}")
    plain_frame, filtered_frame = _cut_frame(results["plain"], 1.5), _cut_frame(results["filtered"], 1.5)
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    Image.fromarray(filtered_frame.astype("uint8")).save(OUTPUT_FOLDER / "test-score-screen-old-screen.png")
    harness.check("the filtered picture differs from the plain one by more than 2 of 255 on average",
                  float(np.abs(plain_frame - filtered_frame).mean()) > 2.0, f"{np.abs(plain_frame - filtered_frame).mean():.2f}")
