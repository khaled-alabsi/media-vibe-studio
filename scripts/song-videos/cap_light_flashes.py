"""Takes the stray light out of a filmed scene: MiniMax H3 sometimes lets a light flare up in single frames, while the person in them is right.

Usage: python3 cap_light_flashes.py <clip.mp4> <mended.mp4>
In each flashing frame no spot may be brighter than the brightest spot near it in the calm frames before and after, so only the added light goes.
A frame that is lighter as a whole gets the tones of the calm frames.
Prints the frames it mended and the light of the mended clip. Look at the mended clip before you use it: a frame that is darker than its
neighbours, or a street whose colours change all the time, stays as it is.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import find_light_jumps
import numpy as np
from PIL import Image, ImageFilter

WINDOW = 4               # frames looked at before and after a frame to learn how bright the scene is there: a flash lasts one or two of them
CALM_PERCENT = 30        # of nine frames in the window up to six may flash, and this share of the darkest ones is still calm
FLASH_SHARE = 1.12       # a frame this much brighter than the calm ones flashes (h3-round of Four A.M. Animal: calm frames stay under 1.1)
FLASH_STEPS = 1.5        # and by this many steps of brightness more, so that a nearly black scene holds no false flash
SHRINK = 4               # the cap is worked out on a picture this many times smaller, since it is soft anyway
REACH = 11               # width of the spot searched for its brightest point, in pixels of the small picture: a runner moves less between two frames
SOFTNESS = 2             # blur of the cap, in pixels of the small picture, so that it leaves no edge
MARGIN = 6               # steps of brightness left above the cap, so that a calm spot is not touched


def find_flash_frames(brightness: list[float]) -> list[int]:
    """Give me the numbers of the frames that are much brighter than the calm frames around them."""

    flash_frames = []
    for number, value in enumerate(brightness):
        calm = np.percentile(brightness[max(0, number - WINDOW):number + WINDOW + 1], CALM_PERCENT)
        if value > calm * FLASH_SHARE + FLASH_STEPS:
            flash_frames.append(number)

    return flash_frames


def find_calm_neighbours(frame_number: int,
                         flash_frames: list[int],
                         frame_count: int) -> list[int]:
    """Give me the nearest frame before and the nearest frame after a flash that do not flash themselves."""

    before = next((number for number in range(frame_number - 1, -1, -1) if number not in flash_frames), None)
    after = next((number for number in range(frame_number + 1, frame_count) if number not in flash_frames), None)

    return [number for number in (before, after) if number is not None]


def _build_cap(calm_frame: np.ndarray) -> np.ndarray:
    """Tell me for every spot how bright the calm frame is near it."""

    height, width = calm_frame.shape[:2]
    rows, columns = height // SHRINK, width // SHRINK
    tiles = calm_frame[:rows * SHRINK, :columns * SHRINK].reshape(rows, SHRINK, columns, SHRINK, 3)
    small = Image.fromarray(tiles.max(axis=(1, 3)))  # the brightest pixel of each tile, so that fine bright detail counts in full
    brightest = small.filter(ImageFilter.MaxFilter(REACH)).filter(ImageFilter.GaussianBlur(SOFTNESS))
    cap = np.asarray(brightest.resize((width, height), Image.Resampling.BILINEAR)).astype(np.int16) + MARGIN

    return np.minimum(cap, 255).astype(np.uint8)


def _lower_tones(frame: np.ndarray, neighbour_list: list[np.ndarray]) -> np.ndarray:
    """Give me the frame with its light, red, green and blue apart, brought down to as much light as the calm frames hold, and nothing in it made lighter."""

    lowered = frame.copy()
    tone_array = np.arange(256)
    for channel in range(3):
        share_below = np.cumsum(np.bincount(frame[..., channel].ravel(), minlength=256)) / frame[..., channel].size
        calm_values = np.concatenate([neighbour[..., channel].ravel() for neighbour in neighbour_list])
        calm_share_below = np.cumsum(np.bincount(calm_values, minlength=256)) / calm_values.size
        calm_tone = np.searchsorted(calm_share_below, share_below - 1e-9)
        lowered[..., channel] = np.minimum(calm_tone, tone_array).astype(np.uint8)[frame[..., channel]]

    return lowered


def cap_frame(frame: np.ndarray, neighbour_list: list[np.ndarray]) -> np.ndarray:
    """Give me a flashing frame in which no spot is brighter than near it in each of the calm frames, and which holds no more light than they do."""

    capped = np.minimum.reduce([frame, *[_build_cap(calm_frame=neighbour) for neighbour in neighbour_list]])

    return _lower_tones(frame=capped, neighbour_list=neighbour_list)


def _read_frames(clip_path: Path) -> np.ndarray:
    """Give me all frames of a clip."""

    probe = Path(find_light_jumps.FFMPEG).with_name("ffprobe")
    described = subprocess.run([str(probe), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(clip_path)],
                               capture_output=True, text=True, check=True)
    stream = json.loads(described.stdout)["streams"][0]
    raw = subprocess.run([find_light_jumps.FFMPEG, "-nostdin", "-v", "error", "-i", str(clip_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout

    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, stream["height"], stream["width"], 3)


def _write_frames(frames: list[np.ndarray], clip_path: Path) -> None:
    """Write the frames as a clip that loses nearly nothing."""

    height, width = frames[0].shape[:2]
    command = [find_light_jumps.FFMPEG, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
               "-r", str(find_light_jumps.FRAMES_PER_SECOND), "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(clip_path)]
    writer = subprocess.Popen(command, stdin=subprocess.PIPE)
    for frame in frames:
        writer.stdin.write(frame.tobytes())
    writer.stdin.close()
    if writer.wait() != 0:
        raise SystemExit(f"STOPPED: {clip_path.name} could not be written")


def mend_clip(clip_path: Path, mended_path: Path) -> list[int]:
    """Write the clip without its stray light, and give me the numbers of the frames that were mended."""

    frames = _read_frames(clip_path=clip_path)
    brightness = [float(frame[::8, ::8].mean()) for frame in frames]
    flash_frames = find_flash_frames(brightness=brightness)
    mended = list(frames)
    for number in flash_frames:
        neighbours = find_calm_neighbours(frame_number=number, flash_frames=flash_frames, frame_count=len(frames))
        mended[number] = cap_frame(frame=frames[number], neighbour_list=[frames[neighbour] for neighbour in neighbours])
    _write_frames(frames=mended, clip_path=mended_path)

    return flash_frames


def main() -> None:
    """Mend the clip named on the command line."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clip", type=Path)
    parser.add_argument("mended", type=Path)
    arguments = parser.parse_args()
    if arguments.clip.resolve() == arguments.mended.resolve():
        parser.error("name another file for the mended clip")
    flash_frames = mend_clip(clip_path=arguments.clip, mended_path=arguments.mended)
    print(f"MENDED {len(flash_frames)} frames: {flash_frames}")
    print(find_light_jumps.describe_light(clip_path=arguments.mended))


if __name__ == "__main__":
    main()
