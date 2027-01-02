"""Make the one thing of a photo in one colour: a see-through picture of the photo's own size that holds only the thing, in its exact
shape and with its light and dark kept. `footage_mix` lays it over the photo in grey (`thing`, `colour_thing`, `natural_colours`).

    .venv/bin/python scripts/one-colour/make_thing.py <photo> <thing.png> --outline "0.28,0.52 0.89,0.50 0.89,1 0.24,1"
    .venv/bin/python scripts/one-colour/make_thing.py <photo> <thing.png> --darker-than 0.3 --outline "..."
    .venv/bin/python scripts/one-colour/make_thing.py <photo> <thing.png> --cut-out <cut-out.png>

Places are shares of the photo's width and height. The thing is what lies inside every `--outline` group, outside every `--without`, and
fits `--darker-than`, `--lighter-than` and `--cut-out`, those that are given. Look at the picture `--preview` writes before you use it.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import ImageDraw
from PIL import ImageFilter

THING_COLOUR = (255, 96, 26)           # the orange every discovery video keeps for its one thing
GREY_BRIGHTNESS = 0.78                 # as footage_mix draws the grey photo
BRIGHTNESS_RAMP = 0.08                 # a brightness limit is no hard step: the edge of the thing goes over this much of it
DARKEST_SHARE = 0.16                   # the thing's blackest spot keeps this much of the colour, so that it never turns into a hole
EDGE_BLUR_SHARE = 0.0008               # the outline's edge is softened by this share of the photo's width


def _read_outline(text: str) -> list[tuple[float, float]]:
    """Give me the corners written as `x,y x,y x,y`."""

    corner_list = [tuple(float(part) for part in corner.split(",")) for corner in text.split()]
    if len(corner_list) < 3 or any(len(corner) != 2 for corner in corner_list):
        raise argparse.ArgumentTypeError(f"`{text}` is no outline: write three corners or more as `x,y x,y x,y`")

    return corner_list


def _draw_outline_mask(size: tuple[int, int],
                       outline_list: list[list[tuple[float, float]]]) -> np.ndarray:
    """Give me how much of each pixel lies inside one of the outlines, 0 to 1."""

    width, height = size
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    for outline in outline_list:
        corner_list = [(x * width, y * height) for x, y in outline]
        draw.polygon(corner_list, fill=255)
    softened = mask.filter(ImageFilter.GaussianBlur(max(0.6, width * EDGE_BLUR_SHARE)))

    return np.asarray(softened, dtype=float) / 255


def build_thing(photo: Image.Image,
                outline_list: list[list[tuple[float, float]]],
                left_out_list: list[list[tuple[float, float]]],
                darker_than: float | None = None,
                lighter_than: float | None = None,
                cut_out: Image.Image | None = None,
                light: float = 1.0) -> Image.Image:
    """Give me the thing of `photo` in the one colour, see-through everywhere else. `light` above 1 lights up a dark thing."""

    brightness = np.asarray(photo.convert("L"), dtype=float) / 255
    share = _draw_outline_mask(size=photo.size, outline_list=outline_list) if outline_list else np.ones_like(brightness)
    if left_out_list:
        share = share * (1 - _draw_outline_mask(size=photo.size, outline_list=left_out_list))
    smooth_photo = photo.convert("L").filter(ImageFilter.GaussianBlur(max(1.0, photo.width * EDGE_BLUR_SHARE * 2)))   # single bright grains stay in the thing
    smooth_brightness = np.asarray(smooth_photo, dtype=float) / 255
    if darker_than is not None:
        share = share * np.clip((darker_than - smooth_brightness) / BRIGHTNESS_RAMP, 0, 1)
    if lighter_than is not None:
        share = share * np.clip((smooth_brightness - lighter_than) / BRIGHTNESS_RAMP, 0, 1)
    if cut_out is not None:
        if cut_out.size != photo.size:
            raise ValueError(f"the cut-out is {cut_out.size}, the photo {photo.size}: give a cut-out of the whole photo's size")
        share = share * np.asarray(cut_out.convert("RGBA").getchannel("A"), dtype=float) / 255
    covered = share > 0.5
    if not covered.any():
        raise ValueError("nothing of the photo is left as the thing: widen the outline or the brightness limits")
    brightest = np.percentile(brightness[covered], 97)
    lit_share = DARKEST_SHARE + (1 - DARKEST_SHARE) * np.clip(brightness / max(0.05, brightest) * light, 0, 1.25)
    picture = np.zeros((*brightness.shape, 4), dtype=np.uint8)
    for channel, value in enumerate(THING_COLOUR):
        picture[..., channel] = np.clip(value * lit_share, 0, 255)
    picture[..., 3] = np.clip(share * 255, 0, 255)

    return Image.fromarray(picture, mode="RGBA")


def build_preview(photo: Image.Image,
                  thing: Image.Image) -> Image.Image:
    """Give me the photo in grey with the thing over it, as `footage_mix` shows it."""

    grey = photo.convert("L").point(lambda value: round(value * GREY_BRIGHTNESS)).convert("RGBA")

    return Image.alpha_composite(grey, thing).convert("RGB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("photo", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--outline", type=_read_outline, action="append", default=[])
    parser.add_argument("--without", type=_read_outline, action="append", default=[])
    parser.add_argument("--darker-than", type=float)
    parser.add_argument("--lighter-than", type=float)
    parser.add_argument("--cut-out", type=Path)
    parser.add_argument("--light", type=float, default=1.0)
    parser.add_argument("--preview", type=Path)
    arguments = parser.parse_args()
    if not (arguments.outline or arguments.cut_out or arguments.darker_than or arguments.lighter_than):
        parser.error("say what the thing is: --outline, --cut-out, --darker-than or --lighter-than")
    photo = Image.open(arguments.photo).convert("RGB")
    cut_out = Image.open(arguments.cut_out) if arguments.cut_out else None
    thing = build_thing(photo=photo,
                        outline_list=arguments.outline,
                        left_out_list=arguments.without,
                        darker_than=arguments.darker_than,
                        lighter_than=arguments.lighter_than,
                        cut_out=cut_out,
                        light=arguments.light)
    thing.save(arguments.target)
    covered_share = (np.asarray(thing.getchannel("A")) > 127).mean()
    print(f"{arguments.target}: {thing.width} x {thing.height}, the thing covers {covered_share:.1%} of the photo")
    if arguments.preview:
        build_preview(photo=photo, thing=thing).save(arguments.preview)


if __name__ == "__main__":
    main()
