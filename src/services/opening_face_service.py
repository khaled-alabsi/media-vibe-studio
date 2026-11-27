"""The presenter's face for a tall video's opening, as the owner accepted it (demo 7): the pale wall behind her
replaced by the opening page's dark blue, so no white glow shows round her, and a thin white ring round her round
window. Made from her clip of the opening (the talking one or the draft's still one) before the assembly lays it."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

FPS = 25                                                      # as the talking clips
CRF = "18"
FFMPEG_TIMEOUT_S = 600
PAGE_COLOUR = np.array([22, 30, 52], dtype=np.float32)        # the dark blue the wall becomes: the grid page's top
# the wall is pale and has no colour; a pixel is wall when its channels differ by less than this and it is brighter
# than that (demo 7, `temp/split-opening/face_disc.py`, measured on the presenter's grey wall)
WALL_GREY_SPREAD = 28
WALL_MIN_BRIGHTNESS = 115
# an oval round the face is never taken as wall, whatever its colour (a pale cheek): its centre and half sizes as shares
# of the frame
FACE_CENTRE_DOWN_SHARE = 0.58
FACE_HALF_WIDTH_SHARE = 0.27
FACE_HALF_HEIGHT_SHARE = 0.42
WALL_GROW_PX = 5                                              # the wall's mask is grown, then softened, so no pale fringe stays
WALL_SOFTEN_PX = 3
MASK_CARRY = 0.4                                              # the share of the last frame's mask kept: steady edges
RING_WIDTH_SHARE = 6 / 540                                    # the white ring, as a share of the window's side
RING_COLOUR = np.array([255, 255, 255], dtype=np.float32)
SUFFIX = "-opening-face.mp4"


def _find_wall_mask(face_array: np.ndarray,
                    outside_face: np.ndarray) -> np.ndarray:
    """Give me, per pixel from 0 to 1, how much of it is the pale wall behind the face."""

    pixel_array = face_array.astype(np.float32)
    is_grey = pixel_array.max(axis=2) - pixel_array.min(axis=2) < WALL_GREY_SPREAD
    is_pale = pixel_array.mean(axis=2) > WALL_MIN_BRIGHTNESS
    wall = Image.fromarray(((is_grey & is_pale & outside_face) * 255).astype(np.uint8))
    wall = wall.filter(ImageFilter.MaxFilter(2 * WALL_GROW_PX + 1)).filter(ImageFilter.GaussianBlur(WALL_SOFTEN_PX))

    return np.asarray(wall, dtype=np.float32) / 255.0


def _build_outside_face(side: int) -> np.ndarray:
    """Give me the pixels outside the oval round the face, which alone may be taken as wall."""

    row_array, column_array = np.mgrid[0:side, 0:side]
    across = (column_array - side / 2) / (FACE_HALF_WIDTH_SHARE * side)
    down = (row_array - FACE_CENTRE_DOWN_SHARE * side) / (FACE_HALF_HEIGHT_SHARE * side)

    return across ** 2 + down ** 2 >= 1


def _build_ring(side: int) -> np.ndarray:
    """Give me, per pixel from 0 to 1, how much of it is the white ring along the round window's edge."""

    row_array, column_array = np.mgrid[0:side, 0:side]
    distance = np.hypot(column_array - side / 2 + 0.5, row_array - side / 2 + 0.5)
    outer = side / 2 - 1
    inner = outer - max(2.0, RING_WIDTH_SHARE * side)

    return np.clip(np.minimum(distance - inner + 0.5, outer - distance + 0.5), 0, 1)


def build_opening_face_clip(clip_path: Path,
                            side: int,
                            cache_dir: Path) -> Path:
    """Give me the opening's face clip at `side` pixels square: the wall behind her made the page's dark blue and a
    white ring round the window. Made once per clip and size, kept in `cache_dir`."""

    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{clip_path.resolve()}:{clip_path.stat().st_mtime_ns}:{side}".encode()).hexdigest()[:12]
    output_path = cache_dir / f"{clip_path.stem}-{key}{SUFFIX}"
    if output_path.exists():
        return output_path
    outside_face = _build_outside_face(side)
    ring = _build_ring(side)[..., None]
    reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(clip_path), "-vf", f"scale={side}:{side}",
                               "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    partial_path = output_path.with_suffix(".partial.mp4")
    # the clip's sound is kept: the assembly takes the voice from the scene, but a clip without its track would differ
    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{side}x{side}", "-r", str(FPS), "-i", "-", "-i", str(clip_path),
                               "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", CRF,
                               "-c:a", "aac", "-shortest", str(partial_path)], stdin=subprocess.PIPE)
    frame_bytes = side * side * 3
    previous_mask = None
    while True:
        raw = reader.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        face_array = np.frombuffer(raw, dtype=np.uint8).reshape(side, side, 3)
        mask = _find_wall_mask(face_array=face_array, outside_face=outside_face)
        if previous_mask is not None:
            mask = (1 - MASK_CARRY) * mask + MASK_CARRY * previous_mask
        previous_mask = mask
        frame = face_array * (1 - mask[..., None]) + PAGE_COLOUR * mask[..., None]
        frame = frame * (1 - ring) + RING_COLOUR * ring
        writer.stdin.write(frame.astype(np.uint8).tobytes())
    writer.stdin.close()
    reader.wait(timeout=FFMPEG_TIMEOUT_S)
    if writer.wait(timeout=FFMPEG_TIMEOUT_S) != 0 or reader.returncode != 0:
        raise RuntimeError(f"the opening face clip could not be made from {clip_path.name}")
    partial_path.replace(output_path)

    return output_path
