"""Finds a film clip whose own picture carries empty bands at two opposite sides: an old 4:3 film saved inside a wide
file, or a wide film saved inside a tall one. A scene shows such a clip with those bands beside the picture, which the
constitution's rule 4 forbids (no empty band above, below or beside the picture)."""

from pathlib import Path

import cv2
import numpy as np

CLIP_SUFFIXES = (".mp4", ".webm", ".mov")   # the files measured; a photo's bands are the photo tools' own check
SAMPLE_SHARES = (0.2, 0.5, 0.8)             # where in the clip a frame is measured: a band is there in every one of them
FLAT_SPREAD = 3.0                           # a row or column whose brightness spreads less than this (of 255) is flat; the bands of the two clips that showed the defect measured under 1, their picture over 10
MIN_BAND_SHARE = 0.03                       # a band narrower than this share of the frame is a film's own edge: a newsreel that filled its frame measured 6 to 8 px of 1920
MAX_SHAPE_DIFFERENCE = 0.02                 # a film whose shape differs from the video's by less than this share fills it: a 1229:691 film in a 16:9 video differs by 0.05%
MAX_SIDE_DIFFERENCE = 0.02                 # the two bands differ by less than this share of the frame: a film set in the middle of a wider file; the defect's bands were 224 and 225 px of 1920


def _count_flat_lines(spread_array: np.ndarray) -> tuple[int, int]:
    """Give me how many flat rows or columns stand at the start and at the end of `spread_array`."""

    is_flat_array = spread_array < FLAT_SPREAD
    if is_flat_array.all():
        return 0, 0                         # a frame that is flat all over (a fade to black) has no band
    start_count = int(np.argmin(is_flat_array))
    end_count = int(np.argmin(is_flat_array[::-1]))

    return start_count, end_count


def _measure_band_share(frame: np.ndarray,
                        axis: int) -> float:
    """Give me the share of the frame one band takes when two alike bands stand at opposite sides, else 0; `axis` 0
    measures the left and right, 1 the top and bottom."""

    grey_array = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(float)
    start_count, end_count = _count_flat_lines(spread_array=grey_array.std(axis=axis))
    length = grey_array.shape[1 - axis]
    if abs(start_count - end_count) > MAX_SIDE_DIFFERENCE * length:
        return 0.0

    return min(start_count, end_count) / length


def _calculate_hidden_share(clip_aspect: float,
                            frame_aspect: float,
                            axis: int) -> float:
    """Give me the share of the clip a frame of `frame_aspect` cuts off at each of two opposite sides when the clip covers
    it; `axis` 0 is the left and right, 1 the top and bottom."""

    if axis == 0 and frame_aspect < clip_aspect:
        return (1 - frame_aspect / clip_aspect) / 2     # a narrower frame cuts the clip's sides
    if axis == 1 and frame_aspect > clip_aspect:
        return (1 - clip_aspect / frame_aspect) / 2     # a wider frame cuts its top and bottom

    return 0.0


def _find_bands(clip_path: Path,
                frame_aspect: float) -> str:
    """Give me where the clip's bands show in a frame of `frame_aspect` ("left and right", "top and bottom") and their
    size in words, or an empty text when none shows."""

    capture = cv2.VideoCapture(str(clip_path))
    try:
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_list = []
        for share in SAMPLE_SHARES:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame_count * share))
            is_read, frame = capture.read()
            if is_read:
                frame_list.append(frame)
    finally:
        capture.release()
    if not frame_list:
        return ""
    clip_height, clip_width = frame_list[0].shape[:2]
    for axis, side_words in ((0, "left and right"), (1, "top and bottom")):
        share = min(_measure_band_share(frame=frame, axis=axis) for frame in frame_list)
        hidden_share = _calculate_hidden_share(clip_aspect=clip_width / clip_height, frame_aspect=frame_aspect, axis=axis)
        if share - hidden_share >= MIN_BAND_SHARE:
            return f"{side_words}, each {round(share * 100)}% of the clip"

    return ""


def find_shape_fault(clip_path: Path,
                     crop: dict | None,
                     frame_aspect: float) -> str:
    """Give me in words how the film's shape differs from a video of `frame_aspect` ("narrower than the video, 1.58 to 1
    against 1.78 to 1"), or an empty text when it has the video's shape or is no clip that can be read. The shape is the
    one a player shows: the stored pixels times their own shape, and of that only the `crop` part (shares `width` and
    `height`) when one is set."""

    if not clip_path.name.lower().endswith(CLIP_SUFFIXES) or not clip_path.is_file():
        return ""
    capture = cv2.VideoCapture(str(clip_path))
    try:
        width = capture.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        pixel_width = capture.get(cv2.CAP_PROP_SAR_NUM)
        pixel_height = capture.get(cv2.CAP_PROP_SAR_DEN)
    finally:
        capture.release()
    if not width or not height:
        return ""
    pixel_aspect = pixel_width / pixel_height if pixel_width > 0 and pixel_height > 0 else 1.0
    crop = crop or {}
    film_aspect = width * pixel_aspect * float(crop.get("width", 1)) / (height * float(crop.get("height", 1)))
    if abs(film_aspect - frame_aspect) <= MAX_SHAPE_DIFFERENCE * frame_aspect:
        return ""
    side_word = "narrower" if film_aspect < frame_aspect else "wider"

    return f"{side_word} than the video, {film_aspect:.2f} to 1 against {frame_aspect:.2f} to 1"


def list_refusals(used_file_list: list[str],
                  media_dir: Path,
                  frame_aspect: float) -> list[str]:
    """Give me every clip whose own picture carries bands at two opposite sides that show in a video of `frame_aspect`
    (its width over its height), one sentence each; `media_dir` holds the project's files."""

    refusal_list = []
    for name in dict.fromkeys(used_file_list):
        clip_path = media_dir / name
        if not name.lower().endswith(CLIP_SUFFIXES) or not clip_path.is_file():
            continue
        band_words = _find_bands(clip_path=clip_path, frame_aspect=frame_aspect)
        if band_words:
            refusal_list.append(f"the clip {name!r} carries empty bands inside its own picture ({band_words}), so every "
                                "scene shows it with a band beside the picture: cut the bands off, so the picture fills "
                                "the clip's frame (constitution rule 4)")

    return refusal_list
