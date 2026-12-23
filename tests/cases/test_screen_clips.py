"""The owner's screen recordings: an `.mp4` in a request folder's `resources/` is listed with its size and length, told to
the director and the scene designer, and played by a `motion` object whose `src` is `resource:<name>.mp4`: from its
start (or `clip_start`) for the scene's time, its last picture held when it ends before the scene does."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support.harness import check, codes

from models import request_sections
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from prompts import owner_request_messages
from schemas.visual_spec import VisualSpec
from services import media_probe_service
from services import picture_source_service
from services import request_folder_service
from services import scene_render_service
from services import screen_clip_service
from services import timeline_compile_service

CLIP_SECONDS = 2.0
CLIP_FPS = 30
SCENE_SECONDS = 3.0
SCENE_FPS = 15
BOX = {"width": 800, "height": 450, "x": 960, "y": 560}       # the recording's own 16 : 9 shape, centred below the title


def _make_clip(path: Path,
               seconds: float = CLIP_SECONDS) -> Path:
    """A moving test pattern, as a recording of a screen would be: every second it draws something else."""

    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    f"testsrc2=size=640x360:rate={CLIP_FPS}:duration={seconds}", "-pix_fmt", "yuv420p",
                    str(path)], check=True, timeout=120)

    return path


def _write_request_folder(clip_seconds: float = CLIP_SECONDS) -> Path:
    folder = Path(tempfile.mkdtemp()) / "app-request"
    resources = folder / request_sections.RESOURCES_DIR
    resources.mkdir(parents=True)
    (folder / request_sections.REQUEST_FILE).write_text(
        "# Video request\n\n## The video\n\nIdea: an app review\n\n## Scene designer\n\nUse the recording.\n",
        encoding="utf-8")
    Image.fromarray(np.full((8, 8), 200, dtype=np.uint8)).save(resources / "login-1-pc.png")
    _make_clip(resources / "login-2-pc.mp4", clip_seconds)
    (resources / "broken-3-pc.mp4").write_bytes(b"this is not a video")

    return folder


def test_a_recording_in_resources_is_listed_with_its_size_and_length_and_copied_with_the_pictures():
    folder = _write_request_folder()
    owner_request = request_folder_service.read_request(folder)
    check("the recording is listed beside the picture, the broken one is not",
          owner_request["resources"] == ["login-1-pc.png", "login-2-pc.mp4"]
          and owner_request["skippedFiles"] == ["broken-3-pc.mp4"], str(owner_request["resources"]))
    facts = owner_request["clips"]["login-2-pc.mp4"]
    check("its length and size come from the file", facts["width"] == 640 and facts["height"] == 360
          and abs(facts["seconds"] - CLIP_SECONDS) < 0.1, str(facts))
    check("a folder with only pictures has no clips", request_folder_service.read_request(
        _write_pictures_only_folder())["clips"] == {})
    output_root = Path(tempfile.mkdtemp())
    request_folder_service.copy_resources(folder, owner_request["resources"], output_root)
    check("the run keeps a copy of the recording", (output_root / request_sections.RUN_RESOURCES_DIR
                                                    / "login-2-pc.mp4").is_file())


def _write_pictures_only_folder() -> Path:
    folder = Path(tempfile.mkdtemp()) / "pictures-request"
    (folder / request_sections.RESOURCES_DIR).mkdir(parents=True)
    (folder / request_sections.REQUEST_FILE).write_text(
        "# Video request\n\n## The video\n\nIdea: a plain video\n", encoding="utf-8")

    return folder


def test_the_director_and_the_scene_designer_are_told_each_recording_by_name_with_its_size_and_length():
    owner_request = {"sections": {"scene_designer": "x"}, "resources": ["logo.png", "login-2-pc.mp4"],
                     "clips": {"login-2-pc.mp4": {"seconds": 12.4, "width": 1280, "height": 720}}}
    for worker in (request_sections.DIRECTOR_WORKER, request_sections.SCENE_DESIGNER_WORKER):
        text = owner_request_messages.render_owner_instructions(owner_request=owner_request, worker=worker)
        check(f"the {worker} reads the recording with its size and length",
              "`resource:login-2-pc.mp4` (1280 x 720, 12.4 s long)" in text, text)
        check(f"the {worker}'s picture line names the picture and not the recording",
              "`resource:logo.png`" in text and "`resource:logo.png`, `resource:login" not in text, text)
    designer_text = owner_request_messages.render_owner_instructions(
        owner_request=owner_request, worker=request_sections.SCENE_DESIGNER_WORKER)
    check("the scene designer is told `clip_start` and that the last picture stays",
          "clip_start" in designer_text and "last picture" in designer_text, designer_text)
    only_pictures = owner_request_messages.render_owner_instructions(
        owner_request={"sections": {}, "resources": ["logo.png"]}, worker=request_sections.SCENE_DESIGNER_WORKER)
    check("a request with only pictures says nothing of recordings", "recording" not in only_pictures, only_pictures)


def test_a_recording_resolves_to_the_runs_copy_with_its_length_and_only_a_motion_object_may_play_it():
    resource_dir = Path(tempfile.mkdtemp()) / request_sections.RUN_RESOURCES_DIR
    clip = _make_clip(resource_dir / "login-2-pc.mp4")
    _make_clip_unreadable(resource_dir / "broken-3-pc.mp4")
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "pc", "src": "resource:login-2-pc.mp4"}]}, report=report,
        resource_dir=resource_dir)
    item = (resolved or {}).get("objects", [{}])[0]
    check("the object's src is the run's copy and carries the recording's length",
          report.ok and item.get("src") == str(clip) and abs(item["clip"]["seconds"] - CLIP_SECONDS) < 0.1
          and item["clip"]["bytes"] == clip.stat().st_size, str(item))
    unreadable = ValidationReport("motion")
    picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "pc", "src": "resource:broken-3-pc.mp4"}]}, report=unreadable,
        resource_dir=resource_dir)
    check("a recording that cannot be read is refused by name", codes(unreadable) == {"CLIP_UNREADABLE"},
          str(unreadable.findings))
    for template, scene_data in (("motion", {"sceneries": [{"src": "resource:login-2-pc.mp4", "animation": 1}],
                                             "objects": []}),
                                 ("motion", {"objects": [{"id": "x", "src": "object:cup", "props": [
                                     {"src": "resource:login-2-pc.mp4", "on": "head"}]}]}),
                                 ("bullets", {"objects": [{"id": "x", "src": "resource:login-2-pc.mp4"}]})):
        misplaced = ValidationReport(template)
        picture_source_service.check_clip_places(scene_data=scene_data, template=template, report=misplaced)
        check(f"a recording outside a motion object is refused ({template})", codes(misplaced) == {"CLIP_PLACE"},
              str(misplaced.findings))
    allowed = ValidationReport("motion")
    picture_source_service.check_clip_places(
        scene_data={"objects": [{"id": "pc", "src": "resource:login-2-pc.mp4"}]}, template="motion", report=allowed)
    check("a motion object may play it", allowed.ok, str(allowed.findings))
    # Defect: two ready-made lineup scenes showed blank pictures in the Studio's picker, and adding one broke the preview:
    # the lineup tool plays a recording on each side, but the list of tools allowed to play one was kept by hand and
    # named only versus and screen_recording. Fix: every tool whose contract has a recording field may play one.
    for template in ("lineup", "versus", "screen_recording"):
        own = ValidationReport(template)
        picture_source_service.check_clip_places(
            scene_data={"sides": [{"id": "a", "src": "resource:login-2-pc.mp4"}]}, template=template, report=own)
        check(f"a tool that plays recordings by its own code may hold one ({template}) defect", own.ok, str(own.findings))


def _make_clip_unreadable(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"this is not a video")


def test_a_recording_is_cut_into_one_picture_per_scene_frame_and_stops_when_the_recording_ends():
    clip = _make_clip(Path(tempfile.mkdtemp()) / "a.mp4")
    frames_dir = Path(tempfile.mkdtemp()) / "frames"
    count = screen_clip_service.cut_clip_frames(clip_path=clip, frames_dir=frames_dir, start_s=0.0,
                                                length_s=SCENE_SECONDS, fps=SCENE_FPS, max_width=500, max_height=500)
    check("a 2 s recording gives 30 pictures at 15 a second even for a 3 s scene", count == 30, str(count))
    first = Image.open(frames_dir / "00001.jpg")
    check("a picture is no larger than the box and keeps the recording's shape", first.size == (500, 281), str(first.size))
    shorter = screen_clip_service.cut_clip_frames(clip_path=clip, frames_dir=frames_dir, start_s=1.0,
                                                  length_s=SCENE_SECONDS, fps=SCENE_FPS, max_width=500, max_height=500)
    check("starting at second 1 leaves one second of pictures", shorter == 15, str(shorter))
    small = screen_clip_service.cut_clip_frames(clip_path=clip, frames_dir=frames_dir, start_s=0.0, length_s=0.5,
                                                fps=SCENE_FPS, max_width=2000, max_height=2000)
    check("a picture is never scaled up past the recording's own size",
          Image.open(frames_dir / "00001.jpg").size == (640, 360) and small == 8, str(small))


def _render_clip_scene(clip_start: float | None) -> tuple[Path, dict]:
    """Compile a `motion` scene whose one object plays the recording and render it through the program's own steps."""

    resource_dir = Path(tempfile.mkdtemp()) / request_sections.RUN_RESOURCES_DIR
    _make_clip(resource_dir / "login-2-pc.mp4")
    item = {"id": "pc", "src": "resource:login-2-pc.mp4", "faces": "none", "label": "PC", **BOX}
    if clip_start is not None:
        item["clip_start"] = clip_start
    spec = {"template": "motion", "header": "Login, works",
            "web_data": {"look": "clean", "background": {"color": "#202020"}, "objects": [item]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    scene = {"slug": "s01-login", "duration": SCENE_SECONDS, "animations": [{"index": 1, "start": 0.0, "end": SCENE_SECONDS}]}
    plan = ScenePlanRequest(template="motion", cast_dict={}, on_screen_dict={1: []}, resource_dir=resource_dir)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (1920, 1080),
                                                                 SCENE_FPS, plan=plan)
    check("a motion scene with a recording compiles, clip_start included", timeline is not None and report.ok,
          str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    outcome = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    check("the scene with a recording renders", outcome["ok"], outcome["error"])

    return scene_dir, json.loads((scene_dir / "timeline.json").read_text(encoding="utf-8"))


def _crop_box(frame_path: Path) -> np.ndarray:
    left, top = BOX["x"] - BOX["width"] // 2, BOX["y"] - BOX["height"] // 2

    return np.asarray(Image.open(frame_path).convert("RGB")).astype(float)[top:top + BOX["height"],
                                                                         left:left + BOX["width"]]


def test_a_motion_object_plays_the_recording_for_the_scenes_time_and_holds_its_last_picture():
    scene_dir, timeline = _render_clip_scene(clip_start=None)
    frames = media_probe_service.extract_frames(scene_dir / "video.mp4", [0.2, 1.0, 1.8, 2.15, 2.4], scene_dir / "frames",
                                                width=1920)
    box_list = [_crop_box(path) for path in frames]
    check("the timeline says where the recording's pictures are",
          timeline["data"]["objects"][0]["clip"]["frames"]["count"] == 30, str(timeline["data"]["objects"][0]["clip"]))
    check("the box shows something that moves while the recording plays",
          np.abs(box_list[0] - box_list[1]).mean() > 3 and np.abs(box_list[1] - box_list[2]).mean() > 3,
          f"{np.abs(box_list[0] - box_list[1]).mean():.1f} {np.abs(box_list[1] - box_list[2]).mean():.1f}")
    check("after the recording ends (2 s) the last picture stays until the scene ends",
          np.abs(box_list[3] - box_list[4]).mean() < 2.0, f"{np.abs(box_list[3] - box_list[4]).mean():.2f}")
    check("the box is not empty background", box_list[1].std() > 20, f"{box_list[1].std():.1f}")


def test_clip_start_begins_the_recording_later_in_it():
    from_start, _ = _render_clip_scene(clip_start=None)
    from_one, timeline = _render_clip_scene(clip_start=1.0)
    start_frame = _crop_box(media_probe_service.extract_frames(from_start / "video.mp4", [1.0], from_start / "f", 1920)[0])
    # every scene fades in over its first half second, so the two are compared at a moment after it
    later_frame = _crop_box(media_probe_service.extract_frames(from_one / "video.mp4", [0.7], from_one / "f", 1920)[0])
    one_s_in = _crop_box(media_probe_service.extract_frames(from_start / "video.mp4", [1.7], from_start / "g", 1920)[0])
    check("with clip_start 1 the scene's first second shows what second 1 of the recording shows",
          np.abs(later_frame - one_s_in).mean() < np.abs(later_frame - start_frame).mean() + 1e-9
          and np.abs(later_frame - one_s_in).mean() < 6, f"{np.abs(later_frame - one_s_in).mean():.1f}")
    check("only the second half of the recording is cut", timeline["data"]["objects"][0]["clip"]["frames"]["count"] == 15,
          str(timeline["data"]["objects"][0]["clip"]))
