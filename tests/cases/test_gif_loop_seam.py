"""An animation's GIF plays again from its first picture: its last picture must match the first (no jump where it
starts again) and its last effect must have finished (not cut while it still moves). The unit cases write small GIFs
with Pillow and judge reports by hand; the integration case exports a real clip through FFmpeg."""

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

from models import output_contract
from models.run_paths import RunPaths
from services import single_scene_export_service
from validators import final_video_validator

WIDTH = 200
HEIGHT = 100
BACKGROUND = 30                                               # the scene's empty background
GIF_MEDIA = {"ok": True, "duration": 8.6, "audioStreams": [],
             "video": {"codec": "gif", "pixFmt": "bgra", "width": 960, "height": 540, "fps": 15.0, "frames": 129,
                       "duration": 8.6}}


def _draw_picture(background: int = BACKGROUND,
                  box_share: float = 0.0,
                  box_colour: int = 220) -> Image.Image:
    """Give me an empty background with a box over `box_share` of its width, the full height."""

    canvas = np.full((HEIGHT, WIDTH, 3), background, dtype=np.uint8)
    canvas[:, : round(WIDTH * box_share)] = box_colour

    return Image.fromarray(canvas)


def _write_gif(picture_list: list[Image.Image]) -> Path:
    path = Path(tempfile.mkdtemp()) / "loop.gif"
    picture_list[0].save(path, save_all=True, append_images=picture_list[1:], duration=100, loop=0)

    return path


def _judge_final(loop_seam: dict | None,
                 is_gif: bool = True) -> tuple[set[str], bool]:
    """The final check of a finished animation whose export measured `loop_seam`: its finding codes, and whether the
    file may stand."""

    root = Path(tempfile.mkdtemp())
    video = root / "v.gif"
    video.write_bytes(b"x")
    summary = {"video": str(video), "scenes": [{"seconds": 8.6}], "media": GIF_MEDIA, "decodeErrors": "",
               "kind": "animation", "format": "gif" if is_gif else "mp4"}
    if loop_seam is not None:
        summary["loopSeam"] = loop_seam
    (root / output_contract.SUMMARY_FILE).write_text(json.dumps(summary), encoding="utf-8")
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    report = final_video_validator.validate_final_video(paths, 1920, 1080, 30, 960)

    return harness.codes(report), report.is_acceptable


def test_a_gif_that_ends_where_it_starts_has_no_jump_and_no_motion_at_its_end():
    # the scene builds up and fades back to its empty background; the last picture is a hair above the background
    clean = _write_gif([_draw_picture(), _draw_picture(box_share=0.5), _draw_picture(background=BACKGROUND + 10),
                        _draw_picture()])
    seam = single_scene_export_service.measure_loop_seam(clean)
    harness.check("the last picture matches the first", seam["jumpShare"] == 0.0, str(seam))
    harness.check("the last picture matches the one before it", seam["endMotionShare"] == 0.0, str(seam))


def test_a_gif_that_ends_on_a_finished_picture_jumps_where_it_loops():
    # the scene builds a box over 40% of the picture and holds it to the end, then the GIF starts again on the empty one
    held = _write_gif([_draw_picture(), _draw_picture(box_share=0.2), _draw_picture(box_share=0.4)])
    seam = single_scene_export_service.measure_loop_seam(held)
    harness.check("the jump is the share of the picture that changes", abs(seam["jumpShare"] - 0.4) < 0.01, str(seam))
    harness.check("the last two pictures differ by the box's last growth", abs(seam["endMotionShare"] - 0.2) < 0.01, str(seam))


def test_a_gif_of_one_picture_is_measured_without_a_crash():
    seam = single_scene_export_service.measure_loop_seam(_write_gif([_draw_picture(box_share=0.3)]))
    harness.check("one picture is its own first and last", seam == {"jumpShare": 0.0, "endMotionShare": 0.0}, str(seam))


def test_the_final_check_refuses_a_gif_that_jumps_or_ends_while_moving_softly():
    codes, is_acceptable = _judge_final({"jumpShare": 0.4, "endMotionShare": 0.0})
    harness.check("a jump is its own code", codes == {"GIF_LOOP_JUMP"}, str(codes))
    harness.check("and leaves the finished file standing", is_acceptable)
    codes, is_acceptable = _judge_final({"jumpShare": 0.0, "endMotionShare": 0.2})
    harness.check("an effect cut at the end is its own code", codes == {"GIF_ENDS_MOVING"}, str(codes))
    harness.check("and leaves the finished file standing", is_acceptable)
    codes, _ = _judge_final({"jumpShare": 0.4, "endMotionShare": 0.2})
    harness.check("both can show at once", codes == {"GIF_LOOP_JUMP", "GIF_ENDS_MOVING"}, str(codes))


def test_the_final_check_passes_a_gif_that_loops_cleanly_and_one_with_no_measure():
    harness.check("no jump, nothing moving at the end", _judge_final({"jumpShare": 0.0, "endMotionShare": 0.0})[0] == set())
    harness.check("the limit itself passes", _judge_final({"jumpShare": 0.01, "endMotionShare": 0.01})[0] == set())
    harness.check("a report from before the seam was measured passes", _judge_final(None)[0] == set())
    harness.check("an MP4 is never judged for a loop", _judge_final({"jumpShare": 0.9, "endMotionShare": 0.9},
                                                                    is_gif=False)[0] != {"GIF_LOOP_JUMP"})


def test_a_real_clip_exported_as_a_gif_carries_its_loop_seam():
    """Integration: a clip that starts and ends on its empty background gives a GIF with no jump."""

    root = Path(tempfile.mkdtemp())
    clip = root / "scene" / "video.mp4"
    clip.parent.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x1e1e1e:s=640x360:r=30:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)], check=True, timeout=120)
    exported = single_scene_export_service.export_animation(clip, root / "empty.gif")
    harness.check("the export reports the seam of its GIF", exported["loopSeam"] == {"jumpShare": 0.0, "endMotionShare": 0.0},
                  str(exported))
    harness.check("an MP4 export reports no seam", "loopSeam" not in single_scene_export_service.export_animation(
        clip, root / "empty.mp4"))
