"""Gives the standing picture of a dancer more studio wall, so that open arms, a raised hand and a wide skirt stay inside the clip that is filmed from it.

The dancer stays as she is. Film the dance from it with "picture": "<id>-wide" or "<id>-wide-high" and "size": "832x1024".

Usage: .venv/bin/python scripts/song-videos/widen_start_picture.py <folder of the film> <id of the picture> [--shape 832x1024] [--above 0.16]
--above adds room over her head, as a share of the picture's height, for a dance in which a hand reaches up. The file is then <id>-wide-high.png.
It writes <id>-wide.png beside <id>.png and prints WIDER <file> <width>x<height>. It stops when the picture is as wide as that shape already.

The new wall must look like a real one. When it held the last points of the picture drawn out to stripes, the video model took it for a picture with a
stretched edge and drew the dancer's hand out along it.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

CELLS_ACROSS = 96     # the wall is painted small, with so many cells across the picture's width, and drawn large, since nothing in it is fine
EDGE_BLUR = 6         # how soft the light goes over along the edge of the picture, in cells
FAR_BLUR = 30         # how soft it is far outside, so that a shadow at the edge does not become a band
FADING_CELLS = 12     # after so many cells the soft light has nearly given way to the very soft one
WALL_BLUR = 2         # how soft the whole wall is, in cells
SLOPE_CELLS = 4       # the wall's darkening towards the edge is read over so many cells
STEEPEST = 0.8        # never darker by more than so many shades of 255 from one cell to the next
DARKENING_CELLS = 16  # after so many cells outside the picture the darkening has nearly ended
CLOUD_CELLS = 16      # how large a patch of uneven light is, in cells
CLOUD_DEPTH = 1.6     # how much lighter or darker such a patch is, of 255
GRAIN_DEPTH = 0.8     # the grain of the picture's own wall, measured on a start picture
SOFT_CELLS = 7        # over so many cells the picture goes over into the new wall


def soften(light: np.ndarray, blur: float) -> np.ndarray:
    """Give me this light without its fine changes along the first axis."""

    reach = round(blur * 3)
    weight = np.exp(-0.5 * (np.arange(-reach, reach + 1) / blur) ** 2)
    long_light = np.concatenate([np.repeat(light[:1], reach, axis=0), light, np.repeat(light[-1:], reach, axis=0)])
    soft_light = sum(share * long_light[start:start + len(light)] for start, share in enumerate(weight / weight.sum()))

    return soft_light


def read_darkening(inner_light: np.ndarray, edge_light: np.ndarray) -> float:
    """Give me by how many shades the wall gets darker with each cell towards this edge, and 0 when it does not."""

    slope = np.median(inner_light.mean(axis=1) - edge_light.mean(axis=1)) / SLOPE_CELLS

    return float(np.clip(slope, 0, STEEPEST))


def add_up_darkening(slope: float, cells_outside: np.ndarray) -> np.ndarray:
    """Give me how much darker the wall is so many cells outside the picture: first as at the edge, then less and less."""

    return slope * DARKENING_CELLS * (1 - np.exp(-cells_outside / DARKENING_CELLS))


def continue_light(small_picture: np.ndarray,
                   beside: int,
                   above: int,
                   blur: float) -> np.ndarray:
    """Give me the light of the picture's edges, so soft, drawn on outside the picture and across it, as if no dancer stood there."""

    height, width = small_picture.shape[:2]
    left, right, top = (soften(light=edge, blur=blur) for edge in (small_picture[:, 0], small_picture[:, -1], small_picture[0]))
    way = np.linspace(start=0.0, stop=1.0, num=width)[None, :, None]
    from_sides = left[:, None] * (1 - way) + right[:, None] * way
    top_share = np.exp(-np.arange(height) / FADING_CELLS)[:, None, None]
    inside = from_sides + (top[None] - from_sides[:1]) * top_share

    return np.pad(array=inside, pad_width=((above, 0), (beside, beside), (0, 0)), mode="edge")


def paint_light(small_picture: np.ndarray,
                beside: int,
                above: int) -> np.ndarray:
    """Give me the light of the wall, small, with so many new cells at each side and above. It goes on from the light at the picture's edges."""

    height, width = small_picture.shape[:2]
    across = np.arange(width + 2 * beside)
    down = np.arange(height + above)
    cells_outside = np.hypot(np.clip(np.maximum(beside - across, across - (beside + width - 1)), 0, None)[None, :],
                             np.clip(above - down, 0, None)[:, None])
    near_light = continue_light(small_picture=small_picture, beside=beside, above=above, blur=EDGE_BLUR)
    far_light = continue_light(small_picture=small_picture, beside=beside, above=above, blur=FAR_BLUR)
    far_share = 1 - np.exp(-cells_outside / FADING_CELLS)[:, :, None]
    light = near_light * (1 - far_share) + far_light * far_share

    left_slope = read_darkening(inner_light=small_picture[:, SLOPE_CELLS], edge_light=small_picture[:, 0])
    right_slope = read_darkening(inner_light=small_picture[:, -1 - SLOPE_CELLS], edge_light=small_picture[:, -1])
    top_slope = read_darkening(inner_light=small_picture[SLOPE_CELLS], edge_light=small_picture[0])
    left_dark = add_up_darkening(slope=left_slope, cells_outside=np.clip(beside - across, 0, None))
    right_dark = add_up_darkening(slope=right_slope, cells_outside=np.clip(across - (beside + width - 1), 0, None))
    top_dark = add_up_darkening(slope=top_slope, cells_outside=np.clip(above - down, 0, None))

    return light - (left_dark + right_dark)[None, :, None] - top_dark[:, None, None]


def draw_large(small: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Give me one channel of the small wall in this size, soft."""

    small_picture = Image.fromarray(small.astype(np.float32))

    return np.asarray(small_picture.resize(size=size, resample=Image.Resampling.BICUBIC), dtype=float)


def paint_wall(picture: Image.Image,
               size: tuple[int, int],
               above: int) -> Image.Image:
    """Give me an empty studio wall of this size, lit like the wall at the edges of the picture, with uneven light and grain."""

    cell = max(1, picture.width // CELLS_ACROSS)
    small_size = (picture.width // cell, picture.height // cell)
    small_picture = np.asarray(picture.resize(size=small_size, resample=Image.Resampling.BOX), dtype=float)
    beside = round((size[0] - picture.width) / 2 / cell)
    light = paint_light(small_picture=small_picture, beside=beside, above=round(above / cell))
    soft_down = soften(light=light, blur=WALL_BLUR)
    soft_light = soften(light=soft_down.swapaxes(0, 1), blur=WALL_BLUR).swapaxes(0, 1)
    wall = np.stack([draw_large(small=soft_light[:, :, channel], size=size) for channel in range(3)], axis=2)

    chance = np.random.default_rng(seed=7)
    cloud_size = (max(2, size[1] // (cell * CLOUD_CELLS)), max(2, size[0] // (cell * CLOUD_CELLS)))
    cloud = draw_large(small=chance.normal(scale=CLOUD_DEPTH, size=cloud_size), size=size)
    grain = chance.normal(scale=GRAIN_DEPTH, size=(size[1], size[0]))

    return Image.fromarray(np.clip(wall + (cloud + grain)[:, :, None], 0, 255).round().astype(np.uint8))


def build_soft_mask(size: tuple[int, int],
                    has_room_above: bool) -> Image.Image:
    """Give me the mask with which the picture goes over softly into the new wall at its sides, and at its top when there is room above."""

    width, height = size
    soft_edge = SOFT_CELLS * max(1, width // CELLS_ACROSS)
    across = np.clip(np.minimum(np.arange(width), np.arange(width)[::-1]) / soft_edge, 0, 1)
    down = np.clip(np.arange(height) / soft_edge, 0, 1) if has_room_above else np.ones(height)
    mask = np.minimum(across[None, :], down[:, None])

    return Image.fromarray((mask * mask * (3 - 2 * mask) * 255).round().astype(np.uint8))


def give_room(picture: Image.Image,
              shape: tuple[int, int],
              share_above: float = 0.0) -> Image.Image:
    """Give me the picture in this shape with new wall at both sides, and over her head so much as `share_above` of its height says."""

    width, height = picture.size
    above = round(height * share_above)
    high = height + above
    wide = round(high * shape[0] / shape[1])
    if wide <= width:
        raise SystemExit(f"STOPPED: the picture is {width}x{height}, as wide as {shape[0]}x{shape[1]} already")
    wall = paint_wall(picture=picture, size=(wide, high), above=above)
    wall.paste(im=picture, box=((wide - width) // 2, above), mask=build_soft_mask(size=(width, height), has_room_above=above > 0))

    return wall


def main() -> None:
    """Give the picture that the command names more wall."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("picture_id")
    parser.add_argument("--shape", default="832x1024")
    parser.add_argument("--above", type=float, default=0.0)
    options = parser.parse_args()
    shape_width, shape_height = (int(part) for part in options.shape.split("x"))
    picture = Image.open(options.folder / f"{options.picture_id}.png").convert("RGB")
    wide_picture = give_room(picture=picture, shape=(shape_width, shape_height), share_above=options.above)
    target_path = options.folder / f"{options.picture_id}-wide{'-high' if options.above > 0 else ''}.png"
    wide_picture.save(target_path)
    print(f"WIDER {target_path} {wide_picture.width}x{wide_picture.height}")


if __name__ == "__main__":
    main()
