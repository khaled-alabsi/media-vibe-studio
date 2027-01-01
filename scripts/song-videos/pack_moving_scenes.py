"""Packs the moving scenes of a sport film (the clips make_moving_scenes.sh makes) for the song visualizer: their frames side by side in picture sheets.

Usage, from the program folder:
  nice -n 15 .venv/bin/python scripts/song-videos/pack_moving_scenes.py <list.json> [<scene id> ...]
Without an id it packs every scene of the list's `scenes` part whose clip is there. A scene's `keep` ([from, to] in seconds) leaves out the rest.
A scene's `clean` (a list of boxes, each [left, top, right, bottom] in shares of the frame) names the parts of the clothes on which the video model drew a
mark or a label: every bright spot that lies whole inside a box is painted out in every frame. `clean_dark` does the same for a dark or coloured mark on
light cloth, and `clean_streak` for a white streak on a coloured ground: a lightning that stands still behind a window.
`clean_moving` follows a bright mark that moves with the camera or the body: a list of {"size": [width, height], "path": [[second, x, y], ...]}, the size of
the box and its middle in shares of the frame, the seconds counted after `keep`. Between two places it moves evenly; before and after them it paints nothing.
`mirror` (boxes with a fifth number, the middle of the thing) covers a part by the mirror image of its other side, for a streak whose glow is too wide to paint out:
half a window by its clean half. A scene's `darken` (a list of such boxes) names parts of the
place that sink into darkness, softly at their edges: somebody the model put into an empty hall.
`even_grass` ([top, bottom] in shares of the frame's height) gives the grass between the two heights one even colour from far to near, for a field on which
the model left a patch with a hard edge; whoever runs before it keeps their own colours.
`hold_colours` (true) gives every frame the colours of the first one, for a clip whose camera stands still and whose colours drift: an orange shirt that turns red.
`cut_out` (true) makes everything but the person see-through, by the masks in the folder `<id>-masks` beside the clip: one picture for each frame of the whole
clip, 0000.png the first one, white where the person is. A dancer then stands on a stage the visualizer draws, which reads from the clip's record how tall the
dancer stands in the picture (`tall`) and how much of it lies below the shoes (`foot`, and `feet` at every half second), so that clips of different sizes show
the same person and the shoes stay on the floor. A dance filmed towards a last picture (`picture_end`), which mostly ends with lifted arms, is measured in
its first half second. `no_cord` (true) beside it leaves out a thin black cord or string that hangs at the dancer's back.
`keep_black` (true) puts all black cloth before the grey wall into the cut-out, for a flying black ribbon the masks lose; never for a clip with black bars. With --measure only these values are written again, for clips packed before.
It writes, into ~/projects/mvs-sp/song_visualizer/:
  assets/<effect>-<id>-<number>.webp   the frames, 3 beside each other and 5 below each other
  kit/<effect>-scenes.js               the number of frames, their speed and size, and how they lie in the sheets
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import find_dance_loops

VISUALIZER = Path.home() / "projects/mvs-sp/song_visualizer"  # where the effects live
LARGEST_SHEET = 4096                                          # the side every graphics card takes
QUALITY = 88                                                  # WebP: no blocks seen at full size
MARK_LIGHT = 45                                               # so much brighter (of 255) than the cloth round it: a yellow mark on dark red had about 150
MARK_WIDEST = 51                                              # pixels, an odd number: a mark takes less than half of a square this wide
MARK_EDGE = 4                                                # pixels painted out round a mark, its soft edge
STREAK_EDGE = 12                                              # pixels painted out round a streak, its glow: a lightning in a window glowed about so wide
MIRROR_EDGE = 10                                              # pixels in which a mirrored part passes into the picture round it
DARK_EDGE = 0.03                                          # of the frame's width: so softly a darkened part ends, tried on the seats of an arena
DARK_LIGHT = 0.06                                             # of its light is left in a darkened part, as in the black corners of these halls
GRASS_FAR = (92, 106, 68)                                     # red, green, blue of the far grass, read off the stadium at dusk of Last Lap
GRASS_NEAR = (51, 72, 29)                                     # and of the near grass there
GRASS_OVER_BLUE = 14                                          # so much more green than blue has grass (of 255): measured there, 24 to 50
GRASS_OVER_RED = -9                                           # and so much more green than red: dull grass had -9 to 21, the red track -60 and skin less than -20
GRASS_SMALLEST = 0.0015                                       # of the frame: a smaller green spot is no field
SOLID_MASK = 242                                              # of 255: from here on a pixel is all person and shows no ground; to be read off Eva's first clip
EDGE_REACHES = (2, 6, 18)                                     # pixels from which an edge pixel takes its colour, the nearest that hold some first
EDGE_WEIGHT = 0.01                                            # so much of a solid person must lie within that reach
HAIR_EDGE = 4                                                 # pixels round a far hair that take its colour too: the graphics card mixes neighbours
COLOUR_REACH = 4                                             # frames before and after one that are measured with it when the colours are held
CUT_SHARE = 0.01                                              # of the clip's height: a longer straight edge is seen; the lichen cups of the winter had 1.2 to 4.8 percent
CORD_WIDEST = 5                                               # pixels: the cord at her back in the winter's solo was 1 to 3 wide
CORD_SHORTEST = 14                                            # pixels: a shorter thin piece is an edge of the cloth
CORD_FAINTEST = 8                                             # of 255 in the mask: a cord is seen from here on
CORD_WARMTH = 24                                              # so much more red than blue (of 255) has a thing with a colour: skin, blond hair and a red dress have more
BLACK_WHOLE = 35                                              # of 255: the black ribbons of Ink River are darker than this in nine of ten pixels
BLACK_GONE = 70                                               # and the grey wall behind them, its shadows too, is lighter than this
BLACK_SMALLEST = 0.0005                                       # of the frame: a smaller black spot is none of the dancer's cloth
BLACK_EDGE = 6                                                # pixels from black cloth in which its soft edge lies, in clips of 768 x 768
GRASS_STREAK = 6                                        # how much lighter or darker (of 255) the grass's own streaks stay


def _read_frames(clip_path: Path,
                 keep: list[float] | None) -> tuple[list[np.ndarray], float]:
    """Give me the clip's frames, or those between the two seconds of `keep`, and how many it shows a second."""

    clip = cv2.VideoCapture(str(clip_path))
    fps = clip.get(cv2.CAP_PROP_FPS)
    first, last = (round(second * fps) for second in keep) if keep else (0, 10**9)
    frame_list, number = [], 0
    while number < last:
        is_read, frame = clip.read()
        if not is_read:
            break
        if number >= first:
            frame_list.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        number += 1
    clip.release()
    if not frame_list:
        raise SystemExit(f"STOPPED: {clip_path} holds no frame")

    return frame_list, fps


def _paint_out_marks(frame: np.ndarray,
                     box: list[float],
                     is_mark_dark: bool) -> np.ndarray:
    """Give me the frame without the bright spots, or the dark ones, that lie whole inside the box; what crosses the box's edge, such as an arm, stays."""

    height, width = frame.shape[:2]
    left, right = round(box[0] * width), round(box[2] * width)
    top, bottom = round(box[1] * height), round(box[3] * height)
    part = frame[top:bottom, left:right]
    # a red mark on white cloth is as bright as the cloth in its red, and dark in its green and blue
    brightness = 255 - part.min(axis=2) if is_mark_dark else part.max(axis=2)
    cloth = cv2.medianBlur(src=brightness, ksize=MARK_WIDEST)
    is_mark = (brightness.astype(np.int16) - cloth > MARK_LIGHT).astype(np.uint8)

    count, label_array, stats, _ = cv2.connectedComponentsWithStats(is_mark)
    mark = np.zeros((height, width), dtype=np.uint8)
    for number in range(1, count):
        x, y, wide, high = stats[number, :4]
        is_over_bottom = y + high == bottom - top and bottom < height       # at the frame's own edge a mark is only leaving the picture
        is_inside = x > 0 and y > 0 and x + wide < right - left and not is_over_bottom
        if is_inside:
            mark[top:bottom, left:right][label_array == number] = 255
    if not mark.any():
        return frame
    mark = cv2.dilate(src=mark, kernel=np.ones((2 * MARK_EDGE + 1, 2 * MARK_EDGE + 1), dtype=np.uint8))

    return cv2.inpaint(frame, mark, MARK_EDGE, cv2.INPAINT_TELEA)


def clean_moving_mark(frame_list: list[np.ndarray],
                      fps: float,
                      path: list[list[float]],
                      size: list[float]) -> list[np.ndarray]:
    """Give me the frames without a bright mark that moves; `path` says at which seconds its middle is where, and outside of them a frame stays as it is."""

    second_list, x_list, y_list = zip(*path)
    cleaned_list = []
    for number, frame in enumerate(frame_list):
        second = number / fps
        if second_list[0] <= second <= second_list[-1]:
            x, y = np.interp(second, second_list, x_list), np.interp(second, second_list, y_list)
            box = [max(0, x - size[0] / 2), max(0, y - size[1] / 2), min(1, x + size[0] / 2), min(1, y + size[1] / 2)]
            frame = _paint_out_marks(frame=frame, box=box, is_mark_dark=False)
        cleaned_list.append(frame)

    return cleaned_list


def _lay_mirror(frame: np.ndarray,
                box: list[float],
                centre: float) -> np.ndarray:
    """Give me the frame with the part in the box covered by the mirror image of the same part on the other side of `centre`, softly at its edges."""

    height, width = frame.shape[:2]
    left, right = round(box[0] * width), round(box[2] * width)
    top, bottom = round(box[1] * height), round(box[3] * height)
    other_right = round(2 * centre * width) - left
    mirror = frame[top:bottom, other_right - (right - left):other_right][:, ::-1].astype(np.float32)
    cover = np.zeros((height, width), dtype=np.float32)
    cover[top + MIRROR_EDGE:bottom - MIRROR_EDGE, left + MIRROR_EDGE:right - MIRROR_EDGE] = 1
    cover = cv2.GaussianBlur(src=cover, ksize=(0, 0), sigmaX=MIRROR_EDGE / 2)[top:bottom, left:right, None]
    covered = frame.copy()
    covered[top:bottom, left:right] = (frame[top:bottom, left:right] * (1 - cover) + mirror * cover).astype(np.uint8)

    return covered


def _paint_out_streak(frame: np.ndarray,
                      box: list[float]) -> np.ndarray:
    """Give me the frame without the white streak inside the box, such as a lightning that stands still behind a window; the streak may cross the box's edge."""

    height, width = frame.shape[:2]
    left, right = round(box[0] * width), round(box[2] * width)
    top, bottom = round(box[1] * height), round(box[3] * height)
    # a white streak on a blue window is as bright as the window in its blue, and brighter in its red
    whiteness = frame[top:bottom, left:right].min(axis=2)
    ground = cv2.medianBlur(src=whiteness, ksize=MARK_WIDEST)
    is_streak = whiteness.astype(np.int16) - ground > MARK_LIGHT
    streak = np.zeros((height, width), dtype=np.uint8)
    streak[top:bottom, left:right][is_streak] = 255
    if not streak.any():
        return frame
    streak = cv2.dilate(src=streak, kernel=np.ones((2 * STREAK_EDGE + 1, 2 * STREAK_EDGE + 1), dtype=np.uint8))

    return cv2.inpaint(frame, streak, MARK_EDGE, cv2.INPAINT_TELEA)


def _build_darkness(box_list: list[list[float]],
                    width: int,
                    height: int) -> np.ndarray:
    """Give me how much light each pixel of the frame keeps, 1 for all of it, where the parts in the boxes sink into darkness."""

    light = np.ones((height, width), dtype=np.float32)
    for left, top, right, bottom in box_list:
        light[round(top * height):round(bottom * height), round(left * width):round(right * width)] = DARK_LIGHT
    softness = DARK_EDGE * width / 2

    return cv2.GaussianBlur(src=light, ksize=(0, 0), sigmaX=softness, borderType=cv2.BORDER_REPLICATE)[..., None]


def _even_grass(frame: np.ndarray,
                top: float,
                bottom: float) -> np.ndarray:
    """Give me the frame with its grass between the two heights in one even colour from far to near, its fine streaks kept."""

    height, width = frame.shape[:2]

    # 1. where the grass is; blurred first, since the clip holds its colours in small squares
    red, green, blue = np.moveaxis(cv2.GaussianBlur(src=frame.astype(np.float32), ksize=(0, 0), sigmaX=1.5), -1, 0)
    is_green = ((green - blue > GRASS_OVER_BLUE) & (green - red > GRASS_OVER_RED)).astype(np.uint8)
    is_green[:round(top * height)] = 0
    is_green[round(bottom * height):] = 0
    count, label_array, stats, _ = cv2.connectedComponentsWithStats(is_green)
    field_list = [number for number in range(1, count) if stats[number, cv2.CC_STAT_AREA] > GRASS_SMALLEST * height * width]
    grass = np.isin(label_array, field_list).astype(np.uint8)
    if not grass.any():
        return frame
    grass = cv2.morphologyEx(src=grass, op=cv2.MORPH_CLOSE, kernel=np.ones((7, 7), dtype=np.uint8))

    # 2. its colour in each row
    row_array = np.flatnonzero(grass.any(axis=1))
    nearness = np.clip((np.arange(height) - row_array[0]) / max(1, row_array[-1] - row_array[0]), 0, 1)[:, None, None]
    colour = np.array(GRASS_FAR) + (np.array(GRASS_NEAR) - np.array(GRASS_FAR)) * np.sqrt(nearness)
    colour = np.broadcast_to(colour, frame.shape).astype(np.float32)

    # 3. the streaks: what differs from the patch round it, so that a patch's own edge goes
    only_grass = np.where(grass[..., None] > 0, frame, colour).astype(np.uint8)
    streaks = np.clip(only_grass.astype(np.float32) - cv2.medianBlur(src=only_grass, ksize=31), -GRASS_STREAK, GRASS_STREAK)
    cover = cv2.GaussianBlur(src=grass.astype(np.float32), ksize=(0, 0), sigmaX=2)[..., None]

    return np.clip(frame * (1 - cover) + (colour + streaks) * cover, 0, 255).astype(np.uint8)


def read_masks(mask_folder: Path,
               first: int,
               count: int) -> list[np.ndarray]:
    """Give me the masks of `count` frames of a clip from frame `first` on, white where the person is."""

    mask_list = []
    for number in range(first, first + count):
        mask_path = mask_folder / f"{number:04d}.png"
        if not mask_path.exists():
            raise SystemExit(f"STOPPED: the mask {mask_path} is missing")
        mask_list.append(np.asarray(Image.open(mask_path).convert("L")))

    return mask_list


def drop_cord(frame: np.ndarray,
              mask: np.ndarray) -> np.ndarray:
    """Give me the mask without a long thin cord that hangs at the dancer; fingers and strands of hair, which have a colour, stay."""

    # 1. what is thinner than a cord can be: all that a round brush a little wider than a cord does not reach inside the mask
    brush = cv2.getStructuringElement(shape=cv2.MORPH_ELLIPSE, ksize=(CORD_WIDEST + 2, CORD_WIDEST + 2))
    seen = (mask > CORD_FAINTEST).astype(np.uint8)
    body = cv2.dilate(src=cv2.morphologyEx(src=seen, op=cv2.MORPH_OPEN, kernel=brush), kernel=np.ones((3, 3), dtype=np.uint8))
    thin = seen * (1 - body)

    # 2. of that, each long piece without a colour
    count, label_array, stats, _ = cv2.connectedComponentsWithStats(thin)
    warmth = frame[..., 0].astype(np.int16) - frame[..., 2]
    cord = np.zeros(mask.shape, dtype=np.uint8)
    for number in range(1, count):
        x, y, wide, high = stats[number, :4]
        part = label_array[y:y + high, x:x + wide] == number
        if max(wide, high) >= CORD_SHORTEST and np.median(warmth[y:y + high, x:x + wide][part]) < CORD_WARMTH:
            cord[y:y + high, x:x + wide][part] = 1

    # 3. with its faint edge, and nothing of the body
    cord = cv2.dilate(src=cord, kernel=np.ones((7, 7), dtype=np.uint8)) * (1 - body)

    return np.where(cord > 0, 0, mask).astype(np.uint8)


def keep_black(frame: np.ndarray,
               mask: np.ndarray) -> np.ndarray:
    """Give me the mask with all black cloth in it that stands before the grey wall, such as a ribbon the mask lost while it flew fast."""

    # 1. the cloth itself
    brightness = frame.max(axis=2)
    count, label_array, stats, _ = cv2.connectedComponentsWithStats((brightness < BLACK_WHOLE).astype(np.uint8))
    cloth_list = [number for number in range(1, count) if stats[number, cv2.CC_STAT_AREA] > BLACK_SMALLEST * mask.size]
    cloth = np.isin(label_array, cloth_list).astype(np.uint8)

    # 2. its soft edge, and only that: a dark corner of the wall and a shadow on the floor are as dark as such an edge
    near = cv2.dilate(src=cloth, kernel=np.ones((2 * BLACK_EDGE + 1, 2 * BLACK_EDGE + 1), dtype=np.uint8))
    blackness = np.clip((BLACK_GONE - brightness.astype(np.float32)) / (BLACK_GONE - BLACK_WHOLE), 0, 1) * 255
    black = np.where(near > 0, blackness, 0).astype(np.uint8)

    return np.maximum(mask, black)


def cut_out_person(frame: np.ndarray,
                   mask: np.ndarray) -> np.ndarray:
    """Give me the frame with everything but the person see-through, and none of the old ground's colour left at the person's edge."""

    is_solid = (mask >= SOLID_MASK).astype(np.float32)
    colour = np.zeros(frame.shape, dtype=np.float32)
    is_found = np.zeros(mask.shape, dtype=bool)
    # the nearest solid colours first; a strand of hair farther out takes them from farther away
    for reach in EDGE_REACHES:
        weight = cv2.GaussianBlur(src=is_solid, ksize=(0, 0), sigmaX=reach)
        spread = cv2.GaussianBlur(src=frame * is_solid[..., None], ksize=(0, 0), sigmaX=reach)
        is_new = (weight > EDGE_WEIGHT) & ~is_found
        colour[is_new] = spread[is_new] / weight[is_new][:, None]
        is_found |= is_new
    # a long hair reaches farther still: there each pixel takes the colour of the nearest one that has one, or the hair would turn black
    near_hair = cv2.dilate(src=(mask > 0).astype(np.uint8), kernel=np.ones((2 * HAIR_EDGE + 1, 2 * HAIR_EDGE + 1), dtype=np.uint8))
    is_far = (near_hair > 0) & ~is_found
    if is_far.any() and is_found.any():
        is_missing = (~is_found).astype(np.uint8)
        _, nearest = cv2.distanceTransformWithLabels(src=is_missing, distanceType=cv2.DIST_L2, maskSize=5, labelType=cv2.DIST_LABEL_PIXEL)
        colour_of_label = np.zeros((nearest.max() + 1, 3), dtype=np.float32)
        colour_of_label[nearest[is_found]] = colour[is_found]
        colour[is_far] = colour_of_label[nearest[is_far]]
    colour[is_solid > 0] = frame[is_solid > 0]
    colour = np.clip(np.rint(colour), 0, 255).astype(np.uint8)

    return np.dstack([colour, mask])


def hold_colours(frame_list: list[np.ndarray]) -> list[np.ndarray]:
    """Give me the frames in the colours and the light of the first one."""

    level_array = np.arange(256)
    share_array = np.linspace(start=0, stop=100, num=65)
    step_list = [np.percentile(a=frame[::4, ::4], q=share_array, axis=(0, 1)) for frame in frame_list]     # how light each share of the frame is, for each colour
    held_list = []
    for number, frame in enumerate(frame_list):
        # a few frames together, so nobody sees a flicker when a hand or a shadow moves
        near = np.mean(step_list[max(0, number - COLOUR_REACH):number + COLOUR_REACH + 1], axis=0) + np.linspace(start=0, stop=0.01, num=65)[:, None]
        table = np.stack([np.interp(level_array, near[:, channel], step_list[0][:, channel]) for channel in range(3)], axis=1)
        held = np.dstack([table[frame[..., channel], channel] for channel in range(3)])
        held_list.append(held.round().astype(np.uint8))

    return held_list


def measure_dancer(mask_list: list[np.ndarray],
                   fps: float,
                   stands_only_at_start: bool = False) -> dict:
    """Give me how tall the dancer stands in the picture and how much of it lies below the shoes, or nothing for a near view that ends above the shoes.
    `stands_only_at_start`: the arms are low only in the first half second, so the height is measured there and not up to lifted hands."""

    is_dancer_array = np.stack(mask_list) > 127
    bottom_rows = max(1, is_dancer_array.shape[1] // 200)
    if is_dancer_array[:, -bottom_rows:].any(axis=(1, 2)).mean() > 0.5:
        return {}
    is_standing_array = is_dancer_array[:max(1, round(fps / 2))] if stands_only_at_start else is_dancer_array

    return {"tall": round(find_dance_loops.measure_height(mask_array=is_standing_array), 3),
            "foot": round(find_dance_loops.measure_foot(mask_array=is_dancer_array), 3),
            "feet": [round(foot, 3) for foot in find_dance_loops.measure_feet(mask_array=is_dancer_array, fps=fps)]}


def describe_cut_sides(mask_list: list[np.ndarray],
                       fps: float) -> list[str]:
    """Give me each side of the clip that cuts a cut-out dancer or plant off in a straight line, with the first and the last second in which it does."""

    description_list = []
    for side, column in (("left", 0), ("right", -1)):
        cut_list = [number for number, mask in enumerate(mask_list) if (mask[:, column] > 127).mean() > CUT_SHARE]
        if cut_list:
            description_list.append(f"the {side} side from {cut_list[0] / fps:.1f} to {cut_list[-1] / fps:.1f} s")

    return description_list


def _write_sheets(effect: str,
                  scene: dict,
                  folder: Path) -> dict:
    """Write one scene's sheets and give me what the visualizer needs to find a frame in them."""

    frame_list, fps = _read_frames(clip_path=folder / f"{scene['id']}.mp4", keep=scene.get("keep"))
    if scene.get("hold_colours"):
        frame_list = hold_colours(frame_list=frame_list)
    for field, is_mark_dark in (("clean", False), ("clean_dark", True)):
        for box in scene.get(field, []):
            frame_list = [_paint_out_marks(frame=frame, box=box, is_mark_dark=is_mark_dark) for frame in frame_list]
    for moving in scene.get("clean_moving", []):
        frame_list = clean_moving_mark(frame_list=frame_list, fps=fps, path=moving["path"], size=moving["size"])
    for box in scene.get("clean_streak", []):
        frame_list = [_paint_out_streak(frame=frame, box=box) for frame in frame_list]
    for *box, centre in scene.get("mirror", []):
        frame_list = [_lay_mirror(frame=frame, box=box, centre=centre) for frame in frame_list]
    if scene.get("even_grass"):
        top, bottom = scene["even_grass"]
        frame_list = [_even_grass(frame=frame, top=top, bottom=bottom) for frame in frame_list]
    height, width = frame_list[0].shape[:2]
    if scene.get("darken"):
        light = _build_darkness(box_list=scene["darken"], width=width, height=height)
        frame_list = [(frame * light).astype(np.uint8) for frame in frame_list]
    dancer = {}
    if scene.get("cut_out"):
        first =round(scene["keep"][0] * fps) if scene.get("keep") else 0
        mask_list = read_masks(mask_folder=folder / f"{scene['id']}-masks", first=first, count=len(frame_list))
        if scene.get("no_cord"):
            mask_list = [drop_cord(frame=frame, mask=mask) for frame, mask in zip(frame_list, mask_list)]
        if scene.get("keep_black"):
            mask_list = [keep_black(frame=frame, mask=mask) for frame, mask in zip(frame_list, mask_list)]
        frame_list = [cut_out_person(frame=frame, mask=mask) for frame, mask in zip(frame_list, mask_list)]
        dancer = measure_dancer(mask_list=mask_list, fps=fps, stands_only_at_start="picture_end" in scene)
        for description in describe_cut_sides(mask_list=mask_list, fps=fps):
            print(f"WARNING: {scene['id']} is cut off by {description}; play only the seconds without it", flush=True)
    columns, rows = LARGEST_SHEET // width, LARGEST_SHEET // height
    sheets = -(-len(frame_list) // (columns * rows))
    for number in range(sheets):
        sheet = np.zeros((rows * height, columns * width, frame_list[0].shape[2]), dtype=np.uint8)
        for place, frame in enumerate(frame_list[number * columns * rows:(number + 1) * columns * rows]):
            top, left = place // columns * height, place % columns * width
            sheet[top:top + height, left:left + width] = frame
        # exact: without it WebP throws away the colours under the see-through parts, and the edge gets dark
        Image.fromarray(sheet).save(VISUALIZER / f"assets/{effect}-{scene['id']}-{number}.webp", quality=QUALITY, exact=True)
    print(f"packed {scene['id']}: {len(frame_list)} frames of {width} x {height} in {sheets} sheets", flush=True)

    return {"frames": len(frame_list), "fps": round(fps, 3), "columns": columns, "rows": rows, "sheets": sheets, "size": [width, height], **dancer}


def main() -> None:
    """Pack the scenes asked for and write the file that names them all."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list_path", type=Path)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--measure", action="store_true", help="only measure the packed dancers again, and leave the sheets as they are")
    arguments = parser.parse_args()
    picture_list = json.loads(arguments.list_path.read_text(encoding="utf-8"))
    folder, effect = Path(picture_list["ref_dir"]), picture_list["pack"]["effect"]
    table_path = VISUALIZER / f"kit/{effect}-scenes.js"
    # a scene packed before stays in the table
    scene_dict = json.loads(table_path.read_text(encoding="utf-8").split("SCENE_DICT = ")[1].rstrip(";\n")) if table_path.exists() else {}
    for scene in picture_list["scenes"]:
        is_asked = not arguments.ids or scene["id"] in arguments.ids
        if is_asked and arguments.measure:
            if scene.get("cut_out") and scene["id"] in scene_dict:
                packed = scene_dict[scene["id"]]
                first = round(scene["keep"][0] * packed["fps"]) if scene.get("keep") else 0
                mask_list = read_masks(mask_folder=folder / f"{scene['id']}-masks", first=first, count=packed["frames"])
                packed.update(measure_dancer(mask_list=mask_list, fps=packed["fps"], stands_only_at_start="picture_end" in scene))
                print(f"measured {scene['id']}", flush=True)
        elif is_asked and (folder / f"{scene['id']}.mp4").exists():
            scene_dict[scene["id"]] = _write_sheets(effect=effect, scene=scene, folder=folder)

    lines = ",\n".join(f'  "{scene_id}": {json.dumps(scene)}' for scene_id, scene in scene_dict.items())
    text = ("// Written by media-vibe-studio's scripts/song-videos/pack_moving_scenes.py: the film's moving scenes, and how their frames lie in the sheets\n"
            f"export const SCENE_DICT = {{\n{lines}\n}};\n")
    table_path.write_text(data=text, encoding="utf-8")


if __name__ == "__main__":
    main()
