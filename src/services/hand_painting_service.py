"""Paint a flat drawing made by code again as if by hand, in pencil or in watercolour, with no model: each shape of one colour
becomes a wash or a patch of hatching, and its edge a drawn line."""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from models.drawing_look_errors import UnpaintablePictureError

DESIGN_WIDTH = 1080                                           # the frame width every size below is written for
MAX_REGIONS = 6000                                            # a flat drawing has hundreds of shapes; soft edges make tens of thousands
PAPER_COLOUR = np.array([0.985, 0.970, 0.935])
PEN_COLOUR = np.array([0.20, 0.18, 0.22])


def _make_noise(chance: np.random.Generator,
                shape: tuple[int, int],
                size: float) -> np.ndarray:
    """Give me soft noise whose spots are about `size` pixels wide, mean 0 and spread 1."""

    height, width = shape
    small_array = chance.standard_normal((int(height / size) + 6, int(width / size) + 6))
    large_array = ndimage.zoom(input=small_array, zoom=size, order=3)[:height, :width]

    return (large_array - large_array.mean()) / large_array.std()


def _move_edges(picture: np.ndarray,
          chance: np.random.Generator,
          reach: float,
          scale: float,
          order: int = 1) -> np.ndarray:
    """Give me the picture with every edge moved by about `reach` pixels, as a hand draws it."""

    shape = picture.shape[:2]
    row_array, column_array = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
    row_array += reach * _make_noise(chance, shape, 90 * scale) + 0.35 * reach * _make_noise(chance, shape, 22 * scale)
    column_array += reach * _make_noise(chance, shape, 90 * scale) + 0.35 * reach * _make_noise(chance, shape, 22 * scale)
    if picture.ndim == 2:
        return ndimage.map_coordinates(input=picture, coordinates=[row_array, column_array], order=order, mode="nearest")
    channel_list = [ndimage.map_coordinates(input=picture[..., i], coordinates=[row_array, column_array], order=order, mode="nearest")
                    for i in range(picture.shape[2])]

    return np.stack(channel_list, axis=-1)


def _find_regions(flat: np.ndarray) -> tuple[np.ndarray, int]:
    """Give me the number, from 1, of the one-coloured shape each pixel lies in, and how many shapes there are."""

    code_array = (flat[..., 0].astype(int) << 16) + (flat[..., 1].astype(int) << 8) + flat[..., 2]
    colour_array = np.unique(code_array)
    if len(colour_array) > MAX_REGIONS:                       # a photo or a drawing with soft edges: labelling it takes minutes
        raise UnpaintablePictureError(f"the drawing has {len(colour_array)} colours: make it from flat colours with hard edges "
                                      "(`shape-rendering=\"crispEdges\"` in an SVG), with no shading and no blur")
    label_array, region_count = np.zeros(code_array.shape, int), 0
    for colour in colour_array:
        found_array, found_count = ndimage.label(code_array == colour)
        label_array[found_array > 0] = found_array[found_array > 0] + region_count
        region_count += found_count
        if region_count > MAX_REGIONS:
            raise UnpaintablePictureError(f"the drawing has more than {MAX_REGIONS} separate shapes: make it from flat colours with hard "
                                          "edges (`shape-rendering=\"crispEdges\"` in an SVG), with no shading and no blur")

    return label_array, region_count


def _build_region_shades(label_array: np.ndarray,
                   region_count: int,
                   chance: np.random.Generator,
                   strength: float) -> np.ndarray:
    """Give me a factor round 1 for each pixel: each shape runs from lighter to darker its own way, as one brush load does."""

    row_array, column_array = np.mgrid[0:label_array.shape[0], 0:label_array.shape[1]]
    pixel_counts = np.maximum(np.bincount(label_array.ravel(), minlength=region_count + 1), 1)
    middle_rows = np.bincount(label_array.ravel(), weights=row_array.ravel(), minlength=region_count + 1) / pixel_counts
    middle_columns = np.bincount(label_array.ravel(), weights=column_array.ravel(), minlength=region_count + 1) / pixel_counts
    down_array, across_array = chance.uniform(0.3, 1.0, region_count + 1), chance.uniform(-0.5, 0.8, region_count + 1)
    slope_array = (down_array[label_array] * (row_array - middle_rows[label_array])
                   + across_array[label_array] * (column_array - middle_columns[label_array])) / (np.sqrt(pixel_counts)[label_array] + 1)

    return 1 + strength * np.tanh(1.6 * slope_array) + 0.35 * strength * chance.standard_normal(region_count + 1)[label_array]


def _measure_edge_distance(label_array: np.ndarray) -> np.ndarray:
    """Give me how many pixels each pixel lies from the nearest edge between two shapes."""

    is_edge = np.zeros(label_array.shape, bool)
    is_edge[:-1] |= label_array[:-1] != label_array[1:]
    is_edge[:, :-1] |= label_array[:, :-1] != label_array[:, 1:]
    if not is_edge.any():                                     # one shape alone has no edge to be near
        return np.full(label_array.shape, float(max(label_array.shape)))

    return ndimage.distance_transform_edt(~is_edge)


def _draw_contour(distance_array: np.ndarray,
                  chance: np.random.Generator,
                  width: float,
                  reach: float,
                  scale: float) -> np.ndarray:
    """Give me the strength from 0 to 1 of a hand-drawn line along the edges, pressed harder in some places than in others."""

    line_array = _move_edges(picture=np.exp(-(distance_array / width) ** 2), chance=chance, reach=reach, scale=scale)

    return line_array * np.clip(0.72 + 0.3 * _make_noise(chance, distance_array.shape, 60 * scale), 0.15, 1)


def _make_strokes(chance: np.random.Generator,
                  shape: tuple[int, int],
                  angle: float,
                  width: float,
                  scale: float) -> np.ndarray:
    """Give me pencil strokes side by side at an angle, as a rank from 0 (drawn first) to 1 (drawn only in the darkest tone)."""

    height, frame_width = shape
    side = int(np.hypot(height, frame_width) + 60 * scale)
    stroke_array = ndimage.gaussian_filter(input=chance.standard_normal((side, side)), sigma=(width * scale, 46 * scale))
    row_array, column_array = np.mgrid[0:height, 0:frame_width].astype(float)
    bend_array = 9 * scale * _make_noise(chance, shape, 260 * scale)     # the strokes of a hand bow a little
    turn = np.deg2rad(angle)
    down_array, across_array = row_array - height / 2, column_array - frame_width / 2
    coordinate_list = [side / 2 + down_array * np.cos(turn) + across_array * np.sin(turn) + bend_array,
                       side / 2 - down_array * np.sin(turn) + across_array * np.cos(turn)]
    picked_array = ndimage.map_coordinates(input=stroke_array, coordinates=coordinate_list, order=1)

    return 0.5 * (1 + np.tanh(0.85 * picked_array / picked_array.std()))


def _draw_watercolour(flat: np.ndarray,
                       chance: np.random.Generator,
                       scale: float) -> np.ndarray:
    """Give me the drawing as transparent washes on rough paper with loose pen lines, each value from 0 to 1."""

    shape = flat.shape[:2]
    label_array, region_count = _find_regions(flat)
    distance_array = _measure_edge_distance(label_array)
    grain_array = 0.6 * _make_noise(chance, shape, 3 * scale) + 0.4 * _make_noise(chance, shape, 7 * scale)

    # 1. How much pigment lies where: thin inside a wash, piled up at its edge where the water dried
    pigment_array = -np.log(np.clip(flat / 255.0 / PAPER_COLOUR, 0.04, 1.0))
    amount_array = _build_region_shades(label_array, region_count, chance, 0.30)
    amount_array *= 0.86 + 0.20 * _make_noise(chance, shape, 170 * scale) + 0.11 * _make_noise(chance, shape, 45 * scale)
    amount_array += 0.42 * np.exp(-distance_array / (3.2 * scale)) - 0.10 * np.exp(-((distance_array / scale - 11) / 6) ** 2)
    pigment_array *= np.clip(amount_array, 0.28, 1.9)[..., None]

    # 2. Where the paper was still wet, one wash runs into the next
    wet_array = 0.85 * np.clip(0.9 * _make_noise(chance, shape, 130 * scale) - 0.55, 0, 1)[..., None]
    soft_array = np.stack([ndimage.gaussian_filter(input=pigment_array[..., i], sigma=13 * scale) for i in range(3)], axis=-1)
    pigment_array = pigment_array * (1 - wet_array) + soft_array * wet_array

    # 3. A back-run: water pushed the pigment outwards and left a pale spot with a dark, ragged rim
    spot_array = _make_noise(chance, shape, 105 * scale) + 0.22 * _make_noise(chance, shape, 14 * scale)
    pigment_array *= (1 - 0.30 * np.clip(3 * (spot_array - 1.75), 0, 1) + 0.30 * np.exp(-((spot_array - 1.72) / 0.07) ** 2))[..., None]

    # 4. The hand's wobble, the paper left dry between two washes, and the paper's grain
    pigment_array = _move_edges(picture=pigment_array, chance=chance, reach=3.4 * scale, scale=scale)
    gap_array = np.exp(-(_move_edges(picture=distance_array, chance=chance, reach=3.4 * scale, scale=scale) / (1.6 * scale)) ** 2)
    gap_array *= _make_noise(chance, shape, 50 * scale) > 0.75
    pigment_array *= (1 - 0.8 * gap_array)[..., None] * (1 + 0.17 * np.clip(grain_array, -2, 2))[..., None]
    painted_array = PAPER_COLOUR * (1 + 0.014 * grain_array)[..., None] * np.exp(-np.clip(pigment_array, 0, None))

    # 5. The pen's line along each edge
    line_array = 0.62 * _draw_contour(distance_array, chance, 1.25 * scale, 4.2 * scale, scale)[..., None]

    return painted_array * (1 - line_array) + PEN_COLOUR * line_array


def _draw_pencil(flat: np.ndarray,
                  chance: np.random.Generator,
                  scale: float) -> np.ndarray:
    """Give me the drawing in graphite, outlines drawn twice and tone made of hatching, no colour, each value from 0 to 1."""

    shape = flat.shape[:2]
    label_array, region_count = _find_regions(flat)
    distance_array = _measure_edge_distance(label_array)
    light_array = (flat / 255.0) @ np.array([0.30, 0.59, 0.11])
    tone_array = np.clip(1.12 * (0.97 - light_array), 0, 0.92) * _build_region_shades(label_array, region_count, chance, 0.30)
    tone_array = np.clip(_move_edges(picture=tone_array, chance=chance, reach=2.4 * scale, scale=scale) + 0.03, 0, 1)
    grain_array = 0.65 * _make_noise(chance, shape, 2.4 * scale) + 0.35 * _make_noise(chance, shape, 5 * scale)

    # 1. Each shape is hatched in one of four directions, and a dark one once more across
    direction_array = np.stack([_make_strokes(chance, shape, angle, 1.05, scale) for angle in (-52, -42, -60, -34)])
    choice_array = chance.integers(low=0, high=4, size=region_count + 1)[label_array]
    first_array = np.take_along_axis(arr=direction_array, indices=choice_array[None], axis=0)[0]
    second_array = _make_strokes(chance, shape, 38, 1.2, scale)
    press_array = np.clip(0.22 + 1.05 * tone_array, 0, 1)     # a light tone is drawn with a light hand
    graphite_array = 0.62 * press_array * np.clip((1.25 * tone_array + 0.12 - 0.95 * first_array) / 0.60, 0, 1)
    graphite_array += 0.40 * np.clip((1.35 * tone_array - 0.50 - 0.72 * second_array) / 0.50, 0, 1)
    graphite_array += 0.40 * ndimage.gaussian_filter(input=tone_array, sigma=3 * scale)                    # rubbed with a finger
    graphite_array *= np.clip(1 + 0.20 * grain_array, 0.4, 1.5)

    # 2. The outlines, drawn twice, the second time looser and lighter
    for reach, width, strength in ((2.4, 1.7, 0.80), (4.6, 1.1, 0.45)):
        line_array = strength * _draw_contour(distance_array, chance, width * scale, reach * scale, scale)
        graphite_array = np.maximum(graphite_array, line_array * np.clip(1 + 0.22 * grain_array, 0.3, 1.3)) + 0.12 * line_array
    graphite_array = np.clip(graphite_array, 0, 0.93)
    grey_array = (0.965 + 0.010 * grain_array) * (1 - graphite_array) + 0.16 * graphite_array

    return np.repeat(grey_array[..., None], repeats=3, axis=-1)


PAINTINGS = {"pencil": _draw_pencil, "watercolour": _draw_watercolour}
"""A look's `paint` in `drawing-looks.json` -> the function that paints it."""


def draw_by_hand(flat: np.ndarray,
                 paint_name: str,
                 seed: int) -> np.ndarray:
    """Give me the flat drawing painted by hand in `paint_name`, as red, green and blue from 0 to 255; the same seed paints the
    same picture."""

    if paint_name not in PAINTINGS:
        raise UnpaintablePictureError(f"there is no painting {paint_name!r}: there are {', '.join(PAINTINGS)}")
    scale = min(flat.shape[:2]) / DESIGN_WIDTH
    painted_array = PAINTINGS[paint_name](flat, np.random.default_rng(seed), scale)

    return (np.clip(painted_array, 0, 1) * 255).astype(np.uint8)
