"""Where the faces of a photo stand, so a photo tool knows when a face already fills the picture and the camera must not
zoom in on it any more. The faces are found on the CPU by YuNet, a 0.2 MB model kept in the repository (`assets/vision/`,
MIT licence), in a few hundredths of a second a photo."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

import config

__all__ = ["FACES_FIELD", "add_photo_faces", "find_photo_faces"]

MODEL_PATH = config.PLAYBOOK_ROOT / "assets" / "vision" / "face_detection_yunet_2023mar.onnx"   # YuNet as OpenCV's model zoo publishes it
FACES_FIELD = "photo_faces"                                    # the scene data's list of {src, faces}, read by the tool's page
SEARCH_SIDE_PX = 640                                           # the photo's longer side while faces are searched: the actor videos' portraits were all found at it
MIN_FACE_SCORE = 0.7                                           # the actor videos' real portraits score 0.89 to 0.95
TURNED_SEARCH_DEGREES = (45, -45, 90, -90)                     # the photo is searched turned too: the model misses a face that lies on its side
PHOTO_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")            # the picture files a face is searched in
FACE_READING_TOOLS = ("spotlight_photo", "film_reel", "tour_photos", "stage_bar", "year_ruler", "footage_mix",
                      "comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell",
                      "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell",
                      "popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell",
                      "train_photo", "train_life", "train_quote", "train_farewell",
                      "poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote",
                      "sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote", "thread_quote", "thread_cloth",
                      "book_quote", "book_pages", "card_quote", "card_table", "gramophone_quote", "gramophone_table", "boardgame_quote", "medal_quote", "hands_quote", "hands_wall", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote",
                      "sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell",
                      "march_rise", "march_walk", "march_quote", "march_farewell", "sheet_secret", "sheet_quote", "sheet_farewell",
                      "cell_wall", "cell_quote", "cell_farewell",
                      "hall_doors", "hall_quote", "hall_farewell", "recital_opening", "recital_quote", "recital_farewell",
                      "highway_photo", "highway_life", "highway_quote", "highway_farewell",
                      "poker_photo", "poker_place", "poker_bet", "poker_quote", "poker_farewell",
                      "brush_photo", "role_run", "lobby_wall", "sketch_strip", "depth_photo", "face_tour",
                      "text_card")                             # the tools whose page reads `photo_faces`: they place a photo so its faces stay whole in the frame


def _search_faces(image: np.ndarray) -> list[tuple[tuple[float, float, float, float], float]]:
    """Give me every upright face of the picture as its box (left, top, width, height) in pixels, with its score."""

    height, width = image.shape[:2]
    log_level = cv2.utils.logging.getLogLevel()                # OpenCV prints a warning about its graph engine for every detector it makes; an error still prints
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
    try:
        detector = cv2.FaceDetectorYN.create(str(MODEL_PATH), "", (width, height), MIN_FACE_SCORE)
        _, found = detector.detect(image)
    finally:
        cv2.utils.logging.setLogLevel(log_level)
    if found is None:
        return []

    return [((float(face[0]), float(face[1]), float(face[2]), float(face[3])), float(face[-1])) for face in found]


def _search_turned_faces(image: np.ndarray,
                         degrees: int) -> list[tuple[tuple[float, float, float, float], float]]:
    """Give me the faces that stand upright once the picture is turned by `degrees`, each as its box in the unturned picture."""

    # 1. The picture turned round its middle, on a sheet that holds all of it.
    height, width = image.shape[:2]
    turn = cv2.getRotationMatrix2D((width / 2, height / 2), degrees, 1.0)
    cosine, sine = abs(turn[0, 0]), abs(turn[0, 1])
    sheet_width, sheet_height = round(height * sine + width * cosine), round(height * cosine + width * sine)
    turn[0, 2] += (sheet_width - width) / 2
    turn[1, 2] += (sheet_height - height) / 2
    turned_image = cv2.warpAffine(image, turn, (sheet_width, sheet_height))

    # 2. Each face's middle turned back; a tilted face gets a square box, since its height lies across the picture.
    turn_back = cv2.invertAffineTransform(turn)
    face_list = []
    for (left, top, wide, high), score in _search_faces(image=turned_image):
        middle_x, middle_y = turn_back @ np.array([left + wide / 2, top + high / 2, 1.0])
        side = (wide + high) / 2
        face_list.append(((float(middle_x) - side / 2, float(middle_y) - side / 2, side, side), score))

    return face_list


def _is_same_face(first: tuple[float, float, float, float],
                  second: tuple[float, float, float, float]) -> bool:
    """Give me whether the two boxes hold one face: the middle of one lies in the other."""

    for (left, top, wide, high), (other_left, other_top, other_wide, other_high) in ((first, second), (second, first)):
        middle_x, middle_y = left + wide / 2, top + high / 2
        if other_left <= middle_x <= other_left + other_wide and other_top <= middle_y <= other_top + other_high:
            return True

    return False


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

    # 2. The upright faces, then the ones the photo shows only once it is turned: a sleeping baby, a head on a shoulder.
    box_list = [box for box, _ in _search_faces(image=small_image)]
    turned_list = [found for degrees in TURNED_SEARCH_DEGREES for found in _search_turned_faces(image=small_image, degrees=degrees)]
    for box, _ in sorted(turned_list, key=lambda found: found[1], reverse=True):
        if not any(_is_same_face(first=box, second=known) for known in box_list):
            box_list.append(box)

    # 3. Each face as shares of the photo, the largest first.
    face_list = [{"x": round(left / search_width, 4), "y": round(top / search_height, 4),
                  "w": round(wide / search_width, 4), "h": round(high / search_height, 4)} for left, top, wide, high in box_list]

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
