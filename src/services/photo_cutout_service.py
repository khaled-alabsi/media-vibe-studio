"""The person of a scene's photo, cut out of that very photo by the program, so a scene that brings the person forward names only the photo.
The cut-out is made once for each photo and kept: by the model server's background remover when one is named and answers, else by the
program's own small model (`image_cutout_service`)."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np
import scipy.ndimage
from PIL import Image
from PIL import ImageOps

import config
from services import image_cutout_service

__all__ = ["CUTOUT_DIR", "CUTOUT_TOOLS", "UNANSWERED_KEY_SET", "add_person_cutout", "list_broken_cutout_refusals", "make_solid_cutout"]

CUTOUT_DIR = config.PLAYBOOK_ROOT / ".cache" / "cutouts"      # one PNG for each photo and remover, named by the photo's content
CUTOUT_TOOLS = ("depth_photo",)                                # the tools whose page draws the person over the photo it was cut out of
SHAPE_TOLERANCE = 0.02                                         # a cut-out has its photo's shape, but for a pixel lost in rounding
SUBJECT_ALPHA = 127                                            # an alpha over this is the person, as `image_cutout_service` reads it
SOFT_EDGE_SHARE = 0.01                                         # of the photo's width: about three pixels of the own model's 320 px mask, its soft edge
RESOURCE_PREFIX = "resource:"                                  # a photo of the project, which can be cut out before the build
LEAST_BODY_SHARE = 0.35                                        # of 14 closing photos, the 12 with a body held 0.62 or more, the two floating heads 0.09 or less
LEAST_ROOM_SHARE = 0.25                                        # a photo that ends sooner than this share of the face's height under it shows no body
LEAST_HEAD_SHARE = 0.3                                         # of 75 photos, the 74 with a head held 0.53 or more of the face's box, the headless one 0.01
SERVER_WAY_OUT = ("the program's own small model loses what has nearly the background's colour (dark clothes on a dark stage, a white head "
                  "before a pale wall), so first name a model server that serves a background remover "
                  "(`PB_PROVIDERS__BACKGROUND_REMOVAL__URL=<its address>/v1`) for this check and for the build; when the part is still missing, ")
HOLE_RING_PX = 6                                             # the person's colour round a hole is read this many pixels wide
PLAIN_BACKGROUND_SHARE, PLAIN_BACKGROUND_SPREAD = 0.9, 30.0  # a background is plain when this share of it lies this near its own colour (0 to 441)
OTHER_COLOUR_DISTANCE = 120.0                                # so far from a plain background's colour, a pixel is no shade of it
CUTOUT_WAY = b"clothes filled, edges too"                             # how a cut-out is made: another word here makes every kept one anew
KEY_CHARS = 20                                               # of the content's hash: enough that no two photos share a name
UNANSWERED_KEY_SET: set[str] = set()                           # photos the server gave nothing for: this process does not ask it again at each drawing


def _build_solid_alpha(alpha_array: np.ndarray) -> Image.Image:
    """Give me the person's alpha with everything inside the soft edge fully solid, so the background never shows through the clothes."""

    distance_array = scipy.ndimage.distance_transform_edt(alpha_array > SUBJECT_ALPHA)      # how far each pixel of the person is from the background
    is_inside_array = distance_array > SOFT_EDGE_SHARE * alpha_array.shape[1]
    solid_array = np.where(is_inside_array, 255, alpha_array).astype(np.uint8)

    return Image.fromarray(solid_array)


def _fill_lost_clothes(cutout: Image.Image,
                       photo: Image.Image) -> Image.Image:
    """Give me the cut-out with every hole filled from the photo whose colour there is the person's and not the background's: a remover loses white
    cloth, and the background shows through it as dark spots. A gap between an arm and the body has the background's colour and stays."""

    # 1. The clear parts, the largest of them the background round the person.
    is_clear_array = np.asarray(cutout.getchannel("A")) <= SUBJECT_ALPHA
    part_array, part_count = scipy.ndimage.label(is_clear_array)
    if part_count == 0:
        return cutout
    size_array = np.bincount(part_array.ravel())
    size_array[0] = 0
    background_part = int(size_array.argmax())
    photo_array = np.asarray(photo.convert("RGB").resize(cutout.size)).astype(float)
    is_background_array = part_array == background_part
    background_colour = np.median(photo_array[is_background_array], axis=0)

    # 2. On a plain background, what touches the person and has clearly another colour is the person's too, also at the picture's edge.
    is_filled_array = np.zeros_like(is_clear_array)
    distance_array = np.linalg.norm(photo_array - background_colour, axis=2)
    if np.quantile(distance_array[is_background_array], PLAIN_BACKGROUND_SHARE) < PLAIN_BACKGROUND_SPREAD:
        is_other_array = is_background_array & (distance_array > OTHER_COLOUR_DISTANCE)
        other_part_array, _ = scipy.ndimage.label(is_other_array | ~is_clear_array)
        person_part = int(np.bincount(other_part_array[~is_clear_array]).argmax())
        is_filled_array |= is_other_array & (other_part_array == person_part)

    # 3. Each other part, against the person's colour right round it.
    for part, (row_slice, column_slice) in enumerate(scipy.ndimage.find_objects(part_array), start=1):
        if part == background_part:
            continue
        rows = slice(max(0, row_slice.start - HOLE_RING_PX), row_slice.stop + HOLE_RING_PX)
        columns = slice(max(0, column_slice.start - HOLE_RING_PX), column_slice.stop + HOLE_RING_PX)
        is_part_array = part_array[rows, columns] == part
        is_ring_array = scipy.ndimage.binary_dilation(is_part_array, iterations=HOLE_RING_PX) & ~is_clear_array[rows, columns]
        if not is_ring_array.any():
            continue
        near_array = photo_array[rows, columns]
        part_colour, person_colour = np.median(near_array[is_part_array], axis=0), np.median(near_array[is_ring_array], axis=0)
        if np.linalg.norm(part_colour - person_colour) < np.linalg.norm(part_colour - background_colour):
            is_filled_array[rows, columns] |= is_part_array

    # 4. The photo's own pixels in the filled parts.
    picture_array = np.array(cutout)
    picture_array[is_filled_array, :3] = photo_array[is_filled_array]
    picture_array[is_filled_array, 3] = 255

    return Image.fromarray(picture_array)


def _make_solid(cutout: Image.Image | None,
                photo: Image.Image) -> Image.Image | None:
    """Give me the cut-out with a solid inside; None when it holds no person."""

    if cutout is None or not (np.asarray(cutout.getchannel("A")) > SUBJECT_ALPHA).any():
        return None
    filled_cutout = _fill_lost_clothes(cutout=cutout, photo=photo)
    filled_cutout.putalpha(_build_solid_alpha(alpha_array=np.asarray(filled_cutout.getchannel("A"))))

    return filled_cutout


def _keep_cutout(cutout: Image.Image | None,
                 photo: Image.Image,
                 target: Path) -> Path | None:
    """Write the cut-out whole under its name; None, and nothing written, when it holds no person."""

    cutout = _make_solid(cutout=cutout, photo=photo)
    if cutout is None:
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, half_written = tempfile.mkstemp(suffix=".png", dir=target.parent)      # a name of its own: two drawings can make the same cut-out at once
    os.close(handle)
    cutout.save(half_written, format="PNG")
    os.replace(half_written, target)

    return target


def make_solid_cutout(image: Image.Image) -> Image.Image | None:
    """Give me the picture's person on a clear ground, cut out by the program's own small model; None when it finds nobody."""

    return _make_solid(cutout=image_cutout_service.build_cutout_image(image=image, is_cropped=False), photo=image)


def _find_person_cutout(photo: Path) -> Path | None:
    """Give me the photo's person on a clear background, at the photo's own size, made once; None when nothing can cut the photo out."""

    key = hashlib.sha256(CUTOUT_WAY + photo.read_bytes()).hexdigest()[:KEY_CHARS]
    server_file = CUTOUT_DIR / f"{key}-server.png"
    own_file = CUTOUT_DIR / f"{key}-own.png"
    if server_file.is_file():
        return server_file
    is_server_asked = image_cutout_service.is_server_named() and key not in UNANSWERED_KEY_SET
    if not is_server_asked and own_file.is_file():
        return own_file
    with Image.open(photo) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")      # turned as a browser turns it

    # 1. The model server's remover, which keeps hair and fine edges.
    if is_server_asked:
        kept = _keep_cutout(cutout=image_cutout_service.build_server_cutout(image=image), photo=image, target=server_file)
        if kept is not None:
            return kept
        UNANSWERED_KEY_SET.add(key)

    # 2. The program's own small model.
    if own_file.is_file():
        return own_file
    if not image_cutout_service.is_available():
        return None

    return _keep_cutout(cutout=image_cutout_service.build_cutout_image(image=image, is_cropped=False), photo=image, target=own_file)


def _has_shape_of_photo(cutout: Path,
                        photo: Path) -> bool:
    with Image.open(cutout) as cutout_image, Image.open(photo) as photo_image:
        cutout_width, cutout_height = ImageOps.exif_transpose(cutout_image).size
        photo_width, photo_height = ImageOps.exif_transpose(photo_image).size

    return abs(cutout_width / cutout_height / (photo_width / photo_height) - 1) < SHAPE_TOLERANCE


def add_person_cutout(template: str,
                      template_data: dict) -> dict:
    """Give me the scene's data with the person of its photo cut out in `cutout`, for a tool that draws the person over the photo. A cut-out the
    scene names stays when it has the photo's shape. The data has no `cutout` when the person cannot be cut out."""

    if template not in CUTOUT_TOOLS:
        return template_data
    photo = Path(template_data["src"])
    named = (template_data.get("cutout") or {}).get("src")
    if named and _has_shape_of_photo(cutout=Path(named), photo=photo):
        return template_data
    cutout_file = _find_person_cutout(photo=photo)
    data_without_cutout = {key: value for key, value in template_data.items() if key != "cutout"}

    return data_without_cutout if cutout_file is None else {**data_without_cutout, "cutout": {"src": str(cutout_file)}}


def _calculate_head_share(cutout: Path,
                          face: dict) -> float | None:
    """Give me how much of the face's box the cut-out holds, from 0 to 1; None when the box holds no pixel of the photo."""

    with Image.open(cutout) as cutout_image:
        is_person_array = np.asarray(cutout_image.getchannel("A")) > SUBJECT_ALPHA
    height, width = is_person_array.shape
    top, bottom = round(face["y"] * height), round((face["y"] + face["h"]) * height)
    left, right = round(face["x"] * width), round((face["x"] + face["w"]) * width)
    head_array = is_person_array[top:bottom, left:right]

    return float(head_array.mean()) if head_array.size else None


def _calculate_body_share(cutout: Path,
                          face: dict) -> float | None:
    """Give me how much of the place right under the face, as wide and as high as the face, the cut-out holds, from 0 to 1; None when the photo
    ends too soon under the face to show a body."""

    with Image.open(cutout) as cutout_image:
        is_person_array = np.asarray(cutout_image.getchannel("A")) > SUBJECT_ALPHA
    height, width = is_person_array.shape
    chin = round((face["y"] + face["h"]) * height)
    face_height = round(face["h"] * height)
    left, right = max(0, round(face["x"] * width)), round((face["x"] + face["w"]) * width)
    body_array = is_person_array[chin:chin + face_height, left:right]
    if body_array.size == 0 or len(body_array) < LEAST_ROOM_SHARE * face_height:
        return None

    return float(body_array.mean())


def list_broken_cutout_refusals(scene_list: list[dict],
                                media_dir: Path) -> list[str]:
    """Give me every scene whose person is cut out of the photo in `media_dir` without the head, or as a head with no body under it, one
    sentence each."""

    way_out = "" if image_cutout_service.is_server_named() else SERVER_WAY_OUT
    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source, face = str(data.get("src") or ""), data.get("face")
        name = source.removeprefix(RESOURCE_PREFIX)
        if scene.get("template") not in CUTOUT_TOOLS or not face or not source.startswith(RESOURCE_PREFIX) or data.get("cutout"):
            continue                                          # a cut-out the scene names is its maker's own choice
        photo = media_dir / name
        if not photo.is_file():
            continue                                          # the check that names missing files refuses it
        cutout = _find_person_cutout(photo=photo)
        if cutout is None:
            continue                                          # nobody was cut out: the page stays flat and says so
        head_share = _calculate_head_share(cutout=cutout, face=face)
        if head_share is not None and head_share < LEAST_HEAD_SHARE:
            refusal_list.append(f"the scene {scene.get('id')!r}: the head is missing in what is cut out of {name!r}, so a body with no head would "
                                f"come forward (the cut-out {cutout} holds {head_share:.0%} of the face's box, and needs "
                                f"{LEAST_HEAD_SHARE:.0%}): look whether `face` lies on the head; when it does, {way_out}choose a photo whose head "
                                f"stands out from the background")
            continue
        body_share = _calculate_body_share(cutout=cutout, face=face)
        if body_share is not None and body_share < LEAST_BODY_SHARE:
            refusal_list.append(f"the scene {scene.get('id')!r}: only the head is cut out of {name!r}, so it would float over the photo "
                                f"with no body (the cut-out {cutout} holds {body_share:.0%} of the place under the face, and needs "
                                f"{LEAST_BODY_SHARE:.0%}): {way_out}choose a photo whose clothes stand out from the background")

    return refusal_list
