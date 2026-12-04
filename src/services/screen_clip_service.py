"""Cut the owner's screen recordings into the still pictures a `motion` scene's page shows, one per video frame.

A recording is a `resource:<name>.mp4` object of a `motion` scene. The page cannot play it frame by frame itself (the
browser that renders scenes plays no H.264, and a scene is drawn by seeking to each frame), so before the render each
recording is cut into JPEG pictures at the video's frame rate, scaled to the object's box, and the page shows the
picture of the second it is seeking to."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from utils import json_store_utils

CLIP_FRAMES_DIR = "clip-frames"                               # the scene folder's pictures, one folder per object
FRAME_PATTERN = "%05d.jpg"                                    # the page builds the same names: 1-based, five digits
BOX_OVERSIZE = 1.25                                           # a picture is cut this much larger than its box, so a `scale` move stays sharp
CUT_TIMEOUT_S = 300                                           # a 60-second recording cuts in seconds
JPEG_QUALITY = 3                                              # FFmpeg's scale for JPEG: 2 is best, 31 worst
LAST_FRAME_MARGIN_S = 0.05                                    # a `clip_start` at or past the end shows the last picture


def _is_clip(item: dict) -> bool:
    return isinstance(item.get("src"), str) and item["src"].lower().endswith(".mp4") and "clip" in item


def cut_clip_frames(clip_path: Path,
                    frames_dir: Path,
                    start_s: float,
                    length_s: float,
                    fps: int,
                    max_width: int,
                    max_height: int) -> int:
    """Cut `length_s` seconds of the recording from `start_s`, `fps` pictures a second, none larger than the box;
    give me how many pictures were written (fewer than length times fps when the recording ends first)."""

    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    scale = f"scale=w=min(iw\\,{max_width}):h=min(ih\\,{max_height}):force_original_aspect_ratio=decrease"
    completed = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start_s:.3f}", "-i", str(clip_path),
                                "-t", f"{length_s:.3f}", "-an", "-vf", f"fps={fps},{scale}", "-q:v", str(JPEG_QUALITY),
                                "-start_number", "1", str(frames_dir / FRAME_PATTERN)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=CUT_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"cutting the recording {clip_path.name} into pictures failed: "
                           f"{completed.stderr.strip()[-400:]}")
    count = len(list(frames_dir.glob("*.jpg")))
    if count == 0:
        raise RuntimeError(f"the recording {clip_path.name} gave no pictures from second {start_s:.2f}")

    return count


def cut_timeline_clips(timeline_path: Path,
                       scene_dir: Path) -> int:
    """Cut the pictures of every recording an object of the timeline plays, and write where they are into that object's
    `clip` (`frames`: the folder, the count and the rate), in the timeline file itself; give me how many recordings
    were cut. A timeline with no recording is left untouched."""

    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    object_list = [item for item in (timeline.get("data") or {}).get("objects") or [] if _is_clip(item)]
    if not object_list:
        return 0
    fps = int(timeline["fps"])
    for item in object_list:
        clip_seconds = float(item["clip"]["seconds"])
        start_s = min(max(0.0, float(item.get("clip_start") or 0.0)), max(0.0, clip_seconds - LAST_FRAME_MARGIN_S))
        frames_dir = scene_dir / CLIP_FRAMES_DIR / str(item["id"])
        count = cut_clip_frames(clip_path=Path(item["src"]), frames_dir=frames_dir, start_s=start_s,
                                length_s=float(timeline["duration"]), fps=fps,
                                max_width=round(float(item["width"]) * BOX_OVERSIZE),
                                max_height=round(float(item["height"]) * BOX_OVERSIZE))
        item["clip"]["frames"] = {"dir": str(frames_dir.resolve()), "count": count, "fps": fps}
    json_store_utils.write_json(timeline_path, timeline)

    return len(object_list)
