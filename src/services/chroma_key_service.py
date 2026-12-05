"""A made picture's subject cut out of the flat green or magenta screen it was drawn on (a chroma key): each pixel is
judged by how much of the screen's own colour it carries against its other channels, measured on the picture's
border, so the pale, shaded green an image model draws still separates. Measured against the program's cut-out model:
no white halo and no green ring in curly hair, in 0.12 s with no model.

A subject of the screen's own colour (a leaf on green) is cut away with it; the caller then draws it on the other
screen.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

__all__ = ["KEY_COLOUR_LIST", "build_key_cutout", "measure_screen_share"]

KEY_COLOUR_LIST = ("green", "magenta")           # green first; a green subject is drawn on magenta instead
BORDER_PX = 8                                    # the frame of pixels the screen's colour is measured on
SCREEN_SHARE_LOW = 0.05                          # below this share of the screen's own colour strength: subject
SCREEN_SHARE_HIGH = 0.60                         # above it: screen; between: a mixed edge, partly see-through
SOLID_ALPHA = 0.95                               # from this alpha a pixel is solid subject and keeps its colour
MIN_PIECE_SHARE = 0.002                          # an opaque piece smaller than this share of the picture is a speck
KEEP_AROUND_SUBJECT_PX = 24                      # soft edges this close to a kept piece stay; spots further away go
# a half-see-through piece whose outline touches solid subject this much is the subject's own surface, tinted by the
# screen's light (a grey cash box drawn greenish); a shadow on the screen touched it 46%, a glass's top 38%
ENCLOSED_CONTACT_SHARE = 0.75
HOLE_SCREEN_SHARE = 0.85                         # an enclosed clear piece weaker than this is a tinted speck, no hole
CROP_MARGIN_PX = 12
CUTOUT_SUFFIX = "-cut.png"


def _measure_key_strength(rgb_array: np.ndarray,
                          key_colour: str) -> np.ndarray:
    red_array = rgb_array[..., 0]
    green_array = rgb_array[..., 1]
    blue_array = rgb_array[..., 2]
    if key_colour == "green":
        return green_array - np.maximum(red_array, blue_array)                    # k = G - max(R, B)
    if key_colour == "magenta":
        return np.minimum(red_array, blue_array) - green_array                    # k = min(R, B) - G
    raise ValueError(f"no key for `{key_colour}`; known: {', '.join(KEY_COLOUR_LIST)}")


def _remove_screen_tint(rgb_array: np.ndarray,
                        key_colour: str) -> np.ndarray:
    red_array = rgb_array[..., 0]
    green_array = rgb_array[..., 1]
    blue_array = rgb_array[..., 2]
    if key_colour == "green":
        tint_free_green_array = np.minimum(green_array, np.maximum(red_array, blue_array))       # G' = min(G, max(R, B))
        return np.dstack([red_array, tint_free_green_array, blue_array])
    tint_free_red_array = np.minimum(red_array, np.maximum(green_array, blue_array))             # R' = min(R, max(G, B))
    tint_free_blue_array = np.minimum(blue_array, np.maximum(red_array, green_array))            # B' = min(B, max(R, G))

    return np.dstack([tint_free_red_array, green_array, tint_free_blue_array])


def _measure_screen_strength(strength_array: np.ndarray) -> float:
    border_value_array = np.concatenate([strength_array[:BORDER_PX].ravel(),
                                         strength_array[-BORDER_PX:].ravel(),
                                         strength_array[:, :BORDER_PX].ravel(),
                                         strength_array[:, -BORDER_PX:].ravel()])

    return float(np.median(border_value_array))


def _keep_subject_pieces(alpha_array: np.ndarray) -> np.ndarray:
    # 1. Every connected piece of clearly opaque pixels is part of the subject unless it is a speck: a subject can be
    #    in several pieces (two things, a hand apart from the body).
    opaque_mask = alpha_array > 0.5
    label_array, label_count = ndimage.label(opaque_mask)
    if label_count == 0:
        return alpha_array
    piece_size_array = ndimage.sum(opaque_mask, label_array, index=range(1, label_count + 1))
    min_piece_px = MIN_PIECE_SHARE * alpha_array.size
    kept_label_array = np.flatnonzero(piece_size_array >= min_piece_px) + 1
    subject_mask = np.isin(label_array, kept_label_array)

    # 2. Soft edges and fine strands near a kept piece stay; spots further away go.
    near_subject_mask = ndimage.binary_dilation(subject_mask, iterations=KEEP_AROUND_SUBJECT_PX)

    return np.where(near_subject_mask, alpha_array, 0.0)


def _find_piece_outline(label_array: np.ndarray,
                        label: int,
                        window: tuple[slice, slice]) -> tuple[tuple[slice, slice], np.ndarray, np.ndarray]:
    """Give me the piece's window grown by one pixel, the piece's mask in it and the pixels just around it."""

    rows, columns = window
    grown_window = (slice(max(0, rows.start - 1), rows.stop + 1), slice(max(0, columns.start - 1), columns.stop + 1))
    piece_mask = label_array[grown_window] == label
    outline_mask = ndimage.binary_dilation(piece_mask) & ~piece_mask

    return grown_window, piece_mask, outline_mask


def _fill_tinted_surface(alpha_array: np.ndarray,
                         strength_array: np.ndarray,
                         screen_strength: float) -> np.ndarray:
    """Give me the alpha with the subject's own tinted surface made solid: a grey box an image model drew greenish
    lost a see-through patch in its front, while a shadow on the screen, a glass and a real hole stay as keyed."""

    filled_array = alpha_array.copy()
    solid_mask = alpha_array >= SOLID_ALPHA
    clear_mask = alpha_array <= 0.0

    # 1. A piece of half-see-through pixels mostly enclosed by solid subject is the subject's surface.
    part_label_array, _ = ndimage.label(~solid_mask & ~clear_mask)
    for label, window in enumerate(ndimage.find_objects(part_label_array), start=1):
        grown_window, piece_mask, outline_mask = _find_piece_outline(label_array=part_label_array, label=label,
                                                                     window=window)
        solid_contact = int((outline_mask & solid_mask[grown_window]).sum())
        clear_contact = int((outline_mask & clear_mask[grown_window]).sum())
        if solid_contact >= ENCLOSED_CONTACT_SHARE * (solid_contact + clear_contact):
            filled_array[grown_window][piece_mask] = 1.0

    # 2. A clear speck that solid subject encloses and that is weaker than the open screen is the surface too; a
    #    hole the screen shows through (a cup's handle) is as strong as the screen and stays clear.
    clear_label_array, _ = ndimage.label(filled_array <= 0.0)
    open_label_set = (set(np.unique(clear_label_array[[0, -1], :])) | set(np.unique(clear_label_array[:, [0, -1]])))
    for label, window in enumerate(ndimage.find_objects(clear_label_array), start=1):
        if label in open_label_set:
            continue
        grown_window, piece_mask, outline_mask = _find_piece_outline(label_array=clear_label_array, label=label,
                                                                     window=window)
        is_enclosed = bool((filled_array[grown_window][outline_mask] >= SOLID_ALPHA).all())
        is_weaker_than_screen = float(np.median(strength_array[grown_window][piece_mask])) < (HOLE_SCREEN_SHARE
                                                                                               * screen_strength)
        if is_enclosed and is_weaker_than_screen:
            filled_array[grown_window][piece_mask] = 1.0

    return filled_array


def _build_key_alpha(rgb_array: np.ndarray,
                     key_colour: str) -> np.ndarray | None:
    strength_array = _measure_key_strength(rgb_array=rgb_array, key_colour=key_colour)
    screen_strength = _measure_screen_strength(strength_array=strength_array)
    if screen_strength <= 0:
        return None                              # the border is not this screen's colour: nothing to key away
    low = SCREEN_SHARE_LOW * screen_strength
    high = SCREEN_SHARE_HIGH * screen_strength
    alpha_array = 1.0 - np.clip((strength_array - low) / (high - low), 0.0, 1.0)
    alpha_array = _keep_subject_pieces(alpha_array=alpha_array)

    return _fill_tinted_surface(alpha_array=alpha_array, strength_array=strength_array,
                                screen_strength=screen_strength)


def measure_screen_share(picture: Image.Image,
                         subject_mask: np.ndarray,
                         key_colour: str) -> float:
    """Give me the share of `subject_mask`'s pixels the key makes see-through: near 0 for a subject unlike the screen,
    high for a subject of the screen's own colour."""

    rgb_array = np.asarray(picture.convert("RGB"), dtype=float)
    alpha_array = _build_key_alpha(rgb_array=rgb_array, key_colour=key_colour)
    subject_pixel_count = int(subject_mask.sum())
    if alpha_array is None or subject_pixel_count == 0:
        return 1.0

    return float((alpha_array[subject_mask] < 0.5).sum()) / subject_pixel_count


def build_key_cutout(picture_path: str,
                     key_colour: str) -> str | None:
    """Give me the PNG of the picture's subject on a clear background, cropped to it, made once and kept beside the
    picture; None when the border is not the screen's colour or nothing is left."""

    target = Path(picture_path).with_name(Path(picture_path).stem + CUTOUT_SUFFIX)
    if target.is_file():
        return str(target)
    rgb_array = np.asarray(Image.open(picture_path).convert("RGB"), dtype=float)
    alpha_array = _build_key_alpha(rgb_array=rgb_array, key_colour=key_colour)
    if alpha_array is None:
        return None

    # 1. The screen's tint is taken out of every pixel; a pixel without that tint keeps its colour.
    colour_array = _remove_screen_tint(rgb_array=rgb_array, key_colour=key_colour)

    # 2. A half-see-through edge pixel is a mix of subject and screen; it takes the nearest solid pixel's colour.
    solid_mask = alpha_array >= SOLID_ALPHA
    if solid_mask.any():
        _, nearest_index_array = ndimage.distance_transform_edt(~solid_mask, return_indices=True)
        nearest_row_array, nearest_column_array = nearest_index_array
        edge_colour_array = colour_array[nearest_row_array, nearest_column_array]
        colour_array = np.where(solid_mask[..., None], colour_array, edge_colour_array)

    # 3. Colour and alpha together, cropped to the subject.
    rows, columns = np.nonzero(alpha_array > 0.5)
    if rows.size == 0:
        return None
    rgba_array = np.dstack([colour_array, alpha_array * 255.0]).astype(np.uint8)
    cutout = Image.fromarray(rgba_array, mode="RGBA")
    box = (max(0, int(columns.min()) - CROP_MARGIN_PX), max(0, int(rows.min()) - CROP_MARGIN_PX),
           min(cutout.width, int(columns.max()) + CROP_MARGIN_PX + 1),
           min(cutout.height, int(rows.max()) + CROP_MARGIN_PX + 1))
    half_written = target.with_name(target.stem + ".part.png")
    cutout.crop(box).save(half_written, format="PNG")
    os.replace(half_written, target)        # a killed run never leaves a cut picture that looks finished

    return str(target)
