"""Where the faces of a photo stand, so a photo tool knows when a face already fills the picture and the camera must not
zoom in on it any more. The faces are found on the CPU by YuNet, a 0.2 MB model kept in the repository (`assets/vision/`,
MIT licence), in a few hundredths of a second a photo."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import cv2

import config

__all__ = ["FACES_FIELD", "add_photo_faces", "find_photo_faces"]

MODEL_PATH = config.PLAYBOOK_ROOT / "assets" / "vision" / "face_detection_yunet_2023mar.onnx"   # YuNet as OpenCV's model zoo publishes it
FACES_FIELD = "photo_faces"                                    # the scene data's list of {src, faces}, read by the tool's page
SEARCH_SIDE_PX = 640                                           # the photo's longer side while faces are searched: the actor videos' portraits were all found at it
MIN_FACE_SCORE = 0.7                                           # the actor videos' real portraits score 0.89 to 0.95
PHOTO_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")            # the picture files a face is searched in
FACE_READING_TOOLS = ("spotlight_photo", "film_reel", "tour_photos", "stage_bar", "year_ruler", "footage_mix",
                      "comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell",
                      "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell",
                      "popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell",
                      "train_photo", "train_life", "train_quote", "train_farewell",
                      "poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote",
                      "sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote", "thread_quote", "thread_cloth",
                      "book_quote", "book_pages", "sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell",
                      "brush_photo", "role_run", "lobby_wall", "sketch_strip", "depth_photo", "face_tour",
                      "text_card")                             # the tools whose page reads `photo_faces`: they place a photo so its faces stay whole in the frame


@lru_cache(maxsize=256)
def _detect_faces(photo_file: str,
                  changed_at: float) -> tuple[dict, ...]:
    """Give me the faces of the photo as it was saved at `changed_at`; a photo saved again is searched again."""

    image = cv2.imread(photo_file)
    if image is None:                                          # a file OpenCV cannot read: the page reports a broken picture itself
        return ()

    # 1. The photo at the search's size.
    height, width = image.shape[:2]
    shrink = min(1.0, SEARCH_SIDE_PX / max(height, width))
    search_width, search_height = max(1, round(width * shrink)), max(1, round(height * shrink))
    small_image = cv2.resize(image, (search_width, search_height), interpolation=cv2.INTER_AREA)

    # 2. The search. OpenCV prints a warning about its graph engine for every detector it makes; an error still prints.
    log_level = cv2.utils.logging.getLogLevel()
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
    try:
        detector = cv2.FaceDetectorYN.create(str(MODEL_PATH), "", (search_width, search_height), MIN_FACE_SCORE)
        _, found = detector.detect(small_image)
    finally:
        cv2.utils.logging.setLogLevel(log_level)
    if found is None:
        return ()

    # 3. Each face as shares of the photo, the largest first.
    face_list = [{"x": round(float(face[0]) / search_width, 4), "y": round(float(face[1]) / search_height, 4),
                  "w": round(float(face[2]) / search_width, 4), "h": round(float(face[3]) / search_height, 4)} for face in found]

    return tuple(sorted(face_list, key=lambda face: face["h"], reverse=True))


def _list_photo_files(node) -> list[str]:
    """Give me every picture file the scene's data names in a `src`, each once, in the data's order."""

    if isinstance(node, dict):
        own_list = [node["src"]] if isinstance(node.get("src"), str) and node["src"].lower().endswith(PHOTO_SUFFIXES) else []
        found_list = own_list + [file for value in node.values() for file in _list_photo_files(value)]
    elif isinstance(node, list):
        found_list = [file for value in node for file in _list_photo_files(value)]
    else:
        found_list = []

    return list(dict.fromkeys(found_list))


def find_photo_faces(photo: Path) -> list[dict]:
    """Give me the faces of a photo, the largest first, each a box {x, y, w, h} in shares of the photo's width and height."""

    return [dict(face) for face in _detect_faces(photo_file=str(photo), changed_at=os.path.getmtime(photo))]


def add_photo_faces(template: str,
                    template_data: dict) -> dict:
    """Give me the scene's data with the faces of each of its photos in `photo_faces`, for a tool whose camera zooms to a part
    of a photo; any other tool's data, and a scene with no face, comes back as it is."""

    if template not in FACE_READING_TOOLS:
        return template_data
    photo_list = [Path(file) for file in _list_photo_files(template_data) if Path(file).is_file()]
    face_entry_list = [{"src": str(photo), "faces": find_photo_faces(photo=photo)} for photo in photo_list]
    face_entry_list = [entry for entry in face_entry_list if entry["faces"]]
    if not face_entry_list:
        return template_data

    return {**template_data, FACES_FIELD: face_entry_list}
