"""Measure the photo a quote card shows of the person who says the words, before the build: that it is large enough, for a
style whose every quote shows that photo large, and that a card standing under the person's chin does not cover the chin."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from services import photo_face_service

UNDER_CHIN_TOOLS = ("transcript_quote", "set_take")   # the tools that place a card or a board under the chin of `face`
CHIN_TOLERANCE_SHARE = 0.1               # a box may end this share of the face's height above the found chin: the found chin of a portrait whose card stood clear lay 0.054 too low
QUOTE_TOOL = "text_card"                 # the tool that draws a quote card
QUOTE_KIND = "quote"                     # its kind for a quote
RESOURCE_PREFIX = "resource:"            # a photo of the project, which can be measured now
TALL_PHOTO_SHARE = 0.53                  # text_card.html PHOTO_SHARE: the share of a tall frame's height the photo keeps
SIDE_PHOTO_SHARE = 0.44                  # text_card.html SIDE_PHOTO_SHARE: the share of a wide frame's width it keeps
MAX_FILL_SCALE = 2.0                     # page_kit.js MAX_FILL_SCALE: the most a photo may be enlarged to fill its part


def _find_needed_size(frame_width: int,
                      frame_height: int) -> tuple[int, int]:
    """Give me the least width and height a quote photo needs to fill its part of a frame of this size."""

    is_tall = frame_height > frame_width
    part_width = frame_width if is_tall else round(frame_width * SIDE_PHOTO_SHARE)
    part_height = round(frame_height * TALL_PHOTO_SHARE) if is_tall else frame_height

    return round(part_width / MAX_FILL_SCALE), round(part_height / MAX_FILL_SCALE)


def list_refusals(scene_list: list[dict],
                  media_dir: Path,
                  frame_width: int,
                  frame_height: int) -> list[str]:
    """Give me every quote card of `scene_list` that has no photo of its speaker, or a photo of the project in
    `media_dir` too small to fill its part of the frame, one sentence each."""

    needed_width, needed_height = _find_needed_size(frame_width=frame_width, frame_height=frame_height)
    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        if scene.get("template") != QUOTE_TOOL or data.get("kind") != QUOTE_KIND:
            continue
        face = data.get("face") or {}
        source = str(face.get("src") or "")
        if not source:
            refusal_list.append(f"the quote card {scene.get('id')!r} has no photo of the person who says the words, while "
                                "this style shows every quote with that person's photo large: add the card's `face` with "
                                f"a photo of them at least {needed_width} x {needed_height} pixels")
            continue
        if not source.startswith(RESOURCE_PREFIX):
            continue                                          # a photo still to be found: the photo search measures it
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it
        with Image.open(path) as image:
            width, height = image.size
        if width < needed_width or height < needed_height:
            refusal_list.append(f"the quote card {scene.get('id')!r} shows {name!r}, which is {width} x {height} pixels: "
                                f"to fill its part of the frame it needs at least {needed_width} x {needed_height}, and "
                                "smaller it stands as a small round face; choose a larger photo of the person")

    return refusal_list


def list_covered_chin_refusals(scene_list: list[dict],
                               media_dir: Path) -> list[str]:
    """Give me every scene whose card or board would lie over the person's chin, since the face box it stands under ends
    above the chin the program finds on the photo in `media_dir`, one sentence each."""

    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        box = data.get("face")
        if scene.get("template") not in UNDER_CHIN_TOOLS or not box or not source.startswith(RESOURCE_PREFIX):
            continue
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it

        # the face found on the photo that the box is drawn round: the one whose middle lies inside the box
        box_right, box_bottom = box["x"] + box["w"], box["y"] + box["h"]
        found_list = [found for found in photo_face_service.find_photo_faces(photo=path)
                      if box["x"] <= found["x"] + found["w"] / 2 <= box_right and box["y"] <= found["y"] + found["h"] / 2 <= box_bottom]
        if not found_list:
            continue
        found = found_list[0]
        chin = found["y"] + found["h"]
        if chin - box_bottom > CHIN_TOLERANCE_SHARE * found["h"]:
            refusal_list.append(f"the scene {scene.get('id')!r}: its face box ends at {box_bottom:.2f} of the height of {name!r} and "
                                f"the chin stands at about {chin:.2f}, so what comes up under the box would lie over the chin: "
                                f"look at the photo and end the box at the chin")

    return refusal_list
