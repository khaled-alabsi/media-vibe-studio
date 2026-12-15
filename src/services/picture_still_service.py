"""The pairs a picture check reads from a built video: each sentence of one scene, with the second of the video it ends
at, and the picture on screen just before that second, as a small JPEG. The command `mvs check-pictures` and the
Studio's "Check the pictures" both read their pairs here."""

from __future__ import annotations

import json
from pathlib import Path

import cv2

from models.picture_check_errors import PictureCheckInputError

TIMING_FILE_NAME = "03_timing.json"                       # a build's run folder keeps each sentence's start and end here
STILL_WIDTH = 960                                         # the pairs test: a still of this width costs the reader about 580 tokens
BEFORE_END_S = 0.3                                        # a still is cut this long before its sentence ends, so the next picture is not yet coming in
JPEG_QUALITY = 85                                         # the JPEG quality of a still, of 100; chosen, not measured against the reader's reading


def _read_still(capture: cv2.VideoCapture,
                second: float) -> bytes:
    """Give me the video's frame at `second` as a JPEG `STILL_WIDTH` pixels wide, or as wide as the video when it is narrower."""

    capture.set(cv2.CAP_PROP_POS_MSEC, max(0.0, second) * 1000)
    is_read, frame = capture.read()
    if not is_read:
        raise PictureCheckInputError(f"The video has no picture at second {second:.1f}.")
    height, width = frame.shape[:2]
    if width > STILL_WIDTH:
        frame = cv2.resize(frame, (STILL_WIDTH, round(height * STILL_WIDTH / width)), interpolation=cv2.INTER_AREA)
    is_encoded, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
    if not is_encoded:
        raise PictureCheckInputError(f"The picture at second {second:.1f} cannot be written as a JPEG.")

    return encoded.tobytes()


def list_scene_sentences(run_folder: Path,
                         scene_number: int,
                         first: int,
                         last: int) -> list[dict]:
    """Give me the scene's sentences from `first` to `last` (0 means up to the scene's end), each with its number, its
    words and the second of the video it ends at."""

    timing = json.loads((run_folder / TIMING_FILE_NAME).read_text(encoding="utf-8"))
    scene_list = timing["scenes"]
    if not 1 <= scene_number <= len(scene_list):
        raise PictureCheckInputError(f"The video has {len(scene_list)} scenes; there is no scene {scene_number}.")
    scene_start = sum(scene["duration"] for scene in scene_list[:scene_number - 1])
    sentence_list = []
    for animation in scene_list[scene_number - 1]["animations"]:
        if first <= animation["index"] <= (last or animation["index"]):
            sentence_list.append({"number": animation["index"], "words": animation["text"],
                                  "end": scene_start + animation["end"]})

    return sentence_list


def list_sentence_pictures(video_file: Path,
                           sentence_list: list[dict]) -> list[bytes]:
    """Give me, for each sentence, the picture on screen just before it ends."""

    capture = cv2.VideoCapture(str(video_file))
    if not capture.isOpened():
        raise PictureCheckInputError(f"The video {video_file} cannot be opened.")
    try:
        picture_list = [_read_still(capture=capture, second=sentence["end"] - BEFORE_END_S) for sentence in sentence_list]
    finally:
        capture.release()

    return picture_list
