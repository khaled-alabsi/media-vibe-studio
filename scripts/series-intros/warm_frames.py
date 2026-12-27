"""Turns the orange light of already drawn frames into warm white, so a change of the light's colour needs no new drawing.

    .venv/bin/python scripts/series-intros/warm_frames.py <drawn parts folder> <new parts folder>

A pixel that is bright and more saturated than the warm white, or strongly saturated though dimmer, is orange light:
it is brought to the warm white's colour at its own brightness. Brown stone in shadow and grey parts stay as they are.
The drawn frames are not changed.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

WARM_WHITE = np.array((1.0, 0.80, 0.56))          # as in desert.py
LUMA = np.array((0.2126, 0.7152, 0.0722))         # how bright the eye takes red, green and blue to be
# (saturation from, to) and (brightness from, to): a bright pixel counts from the warm white's own saturation on ...
BRIGHT_SATURATION, BRIGHT_VALUE = (0.44, 0.52), (0.36, 0.52)
# ... and a dimmer one only when it is far more saturated than the brown of the stone
DEEP_SATURATION, DEEP_VALUE = (0.60, 0.72), (0.16, 0.30)
EDGE_PX = 1.5                                     # how far the change is softened
# dim lit stone at the warm white's own hue reads olive beside the brown blocks, so it keeps the stone's redder hue and only
# loses saturation; the green share passes to the warm white's as the pixel gets brighter (from, to, of 255)
STONE_GREEN = 0.73
STONE_TO_LIGHT = (100.0, 200.0)


def ramp(values, ends):
    """Give me 0 below the first end, 1 above the second, and a soft passage between."""
    share = np.clip((values - ends[0]) / (ends[1] - ends[0]), 0.0, 1.0)

    return share * share * (3 - 2 * share)


def warm_frame(source, target):
    """Write the frame of `source` to `target` with its orange light turned warm white."""
    picture = np.asarray(a=Image.open(fp=source).convert(mode="RGBA"), dtype=float)
    colour_array = picture[..., :3]
    highest = colour_array.max(axis=-1)
    value = highest / 255
    saturation = (highest - colour_array.min(axis=-1)) / np.maximum(highest, 1)

    is_bright_orange = ramp(values=saturation, ends=BRIGHT_SATURATION) * ramp(values=value, ends=BRIGHT_VALUE)
    is_deep_orange = ramp(values=saturation, ends=DEEP_SATURATION) * ramp(values=value, ends=DEEP_VALUE)
    share_array = np.maximum(is_bright_orange, is_deep_orange)
    share_picture = Image.fromarray(obj=(share_array * 255).astype(np.uint8))
    softened = share_picture.filter(filter=ImageFilter.GaussianBlur(radius=EDGE_PX))
    share = np.asarray(a=softened, dtype=float)[..., None] / 255

    brightness = colour_array @ LUMA
    light_share = ramp(values=brightness, ends=STONE_TO_LIGHT)
    ratio_array = np.broadcast_to(array=WARM_WHITE, shape=colour_array.shape).copy()
    ratio_array[..., 1] = STONE_GREEN + (WARM_WHITE[1] - STONE_GREEN) * light_share
    ratio_brightness = ratio_array @ LUMA
    warm_array = np.minimum((brightness / ratio_brightness)[..., None] * ratio_array, 255)
    picture[..., :3] = colour_array * (1 - share) + warm_array * share
    Image.fromarray(obj=np.round(picture).astype(np.uint8)).save(fp=target)


def main():
    drawn, warmed = Path(sys.argv[1]), Path(sys.argv[2])
    warmed.mkdir(parents=True, exist_ok=True)
    for source in sorted(drawn.glob("desert-*.png")):
        warm_frame(source=source, target=warmed / source.name)


main()
