"""The listening clip of a face: a short silent clip of the face alive while someone else speaks, played forward and then
backward in a loop by `live_compositor_service`. FlashHead keeps a face still over silence, so a face that is on the
screen while another speaks needs its own clip. A clip the library already holds for a face (made by a model that moves
over silence, such as AnyTalker) is used as it is; a face without one gets the clip this module makes from its picture:
a slow breathing lean, a small tilt and a slow sway of the head over the still shoulders, and never a movement of the
mouth."""

from __future__ import annotations

import hashlib
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

from services import presenter_service

LISTENING_SUFFIX = "-listening.mp4"                           # `young-woman.png` is listened with by `young-woman-listening.mp4`
SECONDS = 3.375                                               # one way through the loop; the loop is twice that
FPS = 25                                                      # as the talking clips
SIDE = 512                                                    # the width of the face's clip, as the talking clips
# the top of the head moves about 14 px of the 512, about 6 px in a 220 px circle on the board: at 0.7 degrees and 2 px
# it moved under half a pixel there, and a viewer saw the face frozen
BREATH_SCALE = 0.012                                          # how much bigger the face is at the middle of the clip
TILT_DEGREES = 1.5                                            # how far the head tilts to each side
SWAY_SHARE = 0.008                                            # how far the head moves sideways, over the picture's width
NOD_SHARE = 0.010                                             # how far the head dips, over the picture's height
PIVOT_HEIGHT_SHARE = 0.88                                     # where the head turns about: below the chin, so the shoulders stay
CRF = "18"
FFMPEG_TIMEOUT_S = 120


def _read_face_picture(face_path: Path) -> np.ndarray:
    """Give me the face's picture as `SIDE` pixels wide and an even number of pixels high."""

    picture = cv2.imread(str(face_path), cv2.IMREAD_COLOR)
    if picture is None:
        raise RuntimeError(f"the face picture {face_path} cannot be read")
    height, width = picture.shape[:2]
    scaled_height = max(2, round(height * SIDE / width / 2) * 2)

    return cv2.resize(picture, (SIDE, scaled_height), interpolation=cv2.INTER_AREA)


def _build_pose_matrix(width: int,
                       height: int,
                       progress: float) -> np.ndarray:
    """Give me how the face is moved `progress` of the way (0 to 1) through the clip, as a 2 x 3 matrix: it stands still
    at 0 and at 1, so the loop has no jump where it turns."""

    half_wave = math.sin(math.pi * progress)                  # 0, up to 1, back to 0
    full_wave = math.sin(2 * math.pi * progress)              # 0, 1, 0, -1, 0
    pivot = (width / 2, height * PIVOT_HEIGHT_SHARE)
    matrix = cv2.getRotationMatrix2D(center=pivot, angle=TILT_DEGREES * full_wave,
                                     scale=1 + BREATH_SCALE * half_wave)
    matrix[0, 2] -= width * SWAY_SHARE * full_wave             # the way the tilt takes the top of the head, never against it
    matrix[1, 2] += height * NOD_SHARE * half_wave

    return matrix


def _write_clip(picture: np.ndarray,
                clip_path: Path) -> None:
    """Write the clip of `picture` moving as `_build_pose_matrix` says into `clip_path`, through one FFmpeg."""

    height, width = picture.shape[:2]
    frame_count = round(SECONDS * FPS) + 1
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}",
               "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", CRF, "-pix_fmt", "yuv420p", str(clip_path)]
    writer = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for number in range(frame_count):
            matrix = _build_pose_matrix(width=width, height=height, progress=number / (frame_count - 1))
            frame = cv2.warpAffine(picture, matrix, (width, height), flags=cv2.INTER_CUBIC,
                                   borderMode=cv2.BORDER_REPLICATE)
            writer.stdin.write(frame.tobytes())
        writer.stdin.close()
        error_text = writer.stderr.read().decode(errors="replace").strip()
    except BaseException:
        writer.kill()
        raise
    finally:
        writer.stderr.close()
        return_code = writer.wait(timeout=FFMPEG_TIMEOUT_S)
    if return_code != 0:
        raise RuntimeError(f"ffmpeg could not write the listening clip: {error_text[:600]}")


def make_listening_clip(face_path: Path,
                        clip_path: Path) -> None:
    """Make the face's listening clip from its picture into `clip_path`; the file is there whole or not at all."""

    clip_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = clip_path.with_name(f"{clip_path.stem}.part.mp4")
    try:
        _write_clip(picture=_read_face_picture(face_path), clip_path=part_path)
        os.replace(part_path, clip_path)
    finally:
        part_path.unlink(missing_ok=True)


def find_listening_clip(face_path: Path,
                        cache_dir: Path) -> Path:
    """Give me the listening clip of the face in `face_path`, made now when it is missing: a face of the library keeps it
    beside its picture (`young-woman-listening.mp4`), so every video reuses it; a photo given by its path keeps it in
    `cache_dir`, named by the photo's bytes."""

    if face_path.resolve().parent == presenter_service.FACES_DIR.resolve():
        clip_path = presenter_service.FACES_DIR / f"{face_path.stem}{LISTENING_SUFFIX}"
    else:
        fingerprint = hashlib.sha256(face_path.read_bytes()).hexdigest()[:20]
        clip_path = cache_dir / f"{face_path.stem}-{fingerprint}{LISTENING_SUFFIX}"
    if not clip_path.is_file():
        make_listening_clip(face_path=face_path, clip_path=clip_path)

    return clip_path
