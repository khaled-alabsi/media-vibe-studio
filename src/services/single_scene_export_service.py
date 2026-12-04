"""Phase 6 for a run of one scene: its last settled picture saved as a PNG, or its clip written as an MP4 or a GIF."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

import config
from models import output_kind
from models import video_format
from services import media_probe_service
from services import scene_build_service
from services import video_assembly_service
from utils import json_store_utils
from validators import scene_validator

FFMPEG_TIMEOUT_S = 300                                        # one scene's clip turns into a GIF in seconds
GIF_PALETTE_FILE = "gif-palette.png"                          # the GIF's 256 colours, measured from the clip first
SEAM_COLOUR_STEP = 24                                       # a pixel changed when a colour channel moved this far of 255: a GIF's dither stays below it


def _run_ffmpeg(arguments: list[str]) -> None:
    completed = subprocess.run(["ffmpeg", "-v", "error", "-y", *arguments], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {completed.stderr.strip()[:600]}")


def _find_web_keyframe(scene_dir: Path,
                       last_animation: int) -> tuple[Path, float] | None:
    """The full-size still the web renderer saved at the last animation's settled moment, and its time; None for a Manim
    scene, or a web scene taken from the render cache, which keeps no stills."""

    timeline = json_store_utils.read_json(scene_dir / "timeline.json")
    if timeline.get("template") not in config.WEB_TEMPLATE_NAMES:
        return None
    layout = json_store_utils.read_json(scene_dir / scene_validator.LAYOUT_REPORT_FILE)
    times = [float(snapshot["time"]) for snapshot in layout.get("snapshots", []) if snapshot.get("animation") == last_animation]
    if not times:
        return None
    keyframe = scene_dir / scene_build_service.KEYFRAME_DIR / f"t{max(times):07.2f}.png"   # the web runner's own name

    return (keyframe, max(times)) if keyframe.is_file() else None


def _calculate_changed_share(first: Image.Image,
                             second: Image.Image) -> float:
    """Give me the share of the pixels, 0 to 1, whose colour differs visibly between two pictures of one size."""

    first_array = np.asarray(first.convert("RGB"), dtype=np.int16)
    second_array = np.asarray(second.convert("RGB"), dtype=np.int16)
    channel_move_array = np.abs(first_array - second_array)
    changed_array = channel_move_array.max(axis=2) > SEAM_COLOUR_STEP

    return float(changed_array.mean())


def measure_loop_seam(gif: Path) -> dict:
    """Give me how a looping GIF starts again: the share of its pixels that differ between its last and its first
    picture (`jumpShare`, a visible jump when it loops), and between its last picture and the one before it
    (`endMotionShare`, an effect still moving when the GIF ends)."""

    with Image.open(gif) as picture:
        frame_count = picture.n_frames
        picture.seek(0)
        first = picture.convert("RGB")
        picture.seek(max(0, frame_count - 2))                 # forward only: a GIF is read frame by frame
        before_last = picture.convert("RGB")
        picture.seek(frame_count - 1)
        last = picture.convert("RGB")

    return {"jumpShare": round(_calculate_changed_share(first=last, second=first), 4),
            "endMotionShare": round(_calculate_changed_share(first=last, second=before_last), 4)}


def export_still(scene_dir: Path,
                 scene_timing: dict,
                 output_png: Path) -> dict:
    """Give me what was exported: the scene's picture as its last animation settles, saved full size as `output_png`."""

    last_animation = scene_timing["animations"][-1]
    output_png.parent.mkdir(parents=True, exist_ok=True)
    keyframe = _find_web_keyframe(scene_dir, last_animation["index"])
    if keyframe is not None:
        keyframe_path, seconds = keyframe
        shutil.copyfile(keyframe_path, output_png)
        source = "web keyframe"
    else:
        # the reviewer's stills are cut this long before an animation ends, which is also before the closing fade begins
        seconds = max(0.0, last_animation["end"] - scene_build_service.KEYFRAME_LEAD_S)
        _run_ffmpeg(["-ss", f"{seconds:.3f}", "-i", str(scene_dir / "video.mp4"), "-frames:v", "1", str(output_png)])
        source = "clip"

    return {"kind": output_kind.IMAGE, "image": str(output_png), "source": source, "seconds": round(seconds, 3),
            "brightnessRange": media_probe_service.measure_brightness_range(output_png)}


def export_animation(clip: Path,
                     output_file: Path,
                     video_format_name: str = video_format.LANDSCAPE) -> dict:
    """Give me what was exported: the scene's clip copied untouched as an MP4, or turned into a looping GIF; a tall MP4
    is the scene (drawn for the tall frame) placed on the 1080 x 1920 canvas, as in a tall video."""

    facts = media_probe_service.probe_media(clip)
    clip_seconds = facts["video"]["frames"] / facts["video"]["fps"]
    output_file.parent.mkdir(parents=True, exist_ok=True)
    if output_file.suffix.lower() == ".gif":
        settings = config.settings.output_kinds
        scaled = f"fps={settings.gif_fps},scale={settings.gif_width}:-1:flags=lanczos"
        palette = clip.parent / GIF_PALETTE_FILE              # beside the clip in the run folder, never beside the GIF
        _run_ffmpeg(["-i", str(clip), "-vf", f"{scaled},palettegen", str(palette)])
        # the scene starts empty and closes with a fade to the empty background, so the loop restarts cleanly
        _run_ffmpeg(["-i", str(clip), "-i", str(palette), "-lavfi", f"{scaled}[frames];[frames][1:v]paletteuse",
                     "-loop", "0", str(output_file)])
        export_format = output_kind.GIF_FORMAT
    elif video_format_name == video_format.SHORTS and (facts["video"]["width"], facts["video"]["height"]) != (
            config.settings.video.shorts_width, config.settings.video.shorts_height):
        video = config.settings.video
        _run_ffmpeg(["-i", str(clip), "-filter_complex", video_assembly_service.build_tall_canvas_filter(video),
                     "-map", "[base]", "-c:v", "libx264", "-crf", str(video.crf), "-pix_fmt", "yuv420p",
                     "-maxrate", video.shorts_max_bitrate, "-bufsize", "20M", "-movflags", "+faststart",
                     str(output_file)])
        export_format = output_kind.MP4_FORMAT
    else:
        _run_ffmpeg(["-i", str(clip), "-c", "copy", "-movflags", "+faststart", str(output_file)])
        export_format = output_kind.MP4_FORMAT

    exported = {"kind": output_kind.ANIMATION, "video": str(output_file), "format": export_format,
                "totalSeconds": round(clip_seconds, 3)}
    # a GIF plays again from its first picture when it ends: how its last pictures meet it is judged by the final check
    if export_format == output_kind.GIF_FORMAT:
        exported["loopSeam"] = measure_loop_seam(output_file)

    return exported
