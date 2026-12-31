"""Makes a guide clip out of any dance: one dancer, whole, on plain light grey, in the tall size the video model reads.

Everybody else and the place disappear, the dancer keeps one size and stays in the middle also when the dance wanders sideways.

Usage: .venv/bin/python scripts/song-videos/lay_guide_on_grey.py <folder> <raw clip> <guide> [--near | --waist] [--steady-size] [--light] [--keep-from 0.0] [--keep-to 1.0]
It reads <folder>/<raw clip>.mp4 and its masks from cut_out_dancer.sh in <folder>/<raw clip>-masks/, and writes <folder>/<guide>.mp4.
--near shows the dancer from the hair to the shins. --waist is for a raw clip that itself ends at the hips or the skirt: a square picture, 768 x 768, whose lower
edge is where the clip ends. --steady-size keeps a dancer who walks to the camera or away from it at one size, the feet on one line. --light shows dark clothes and hair light on a darker wall: for a dancer in clothes
of any other colour, who else comes back in the guide's black clothes. --keep-from and --keep-to are shares of the width: a neighbour beyond them is left out.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np

GUIDE_SIZE = (576, 1024)                                       # width and height the video model films a dance in
FRAMES_PER_SECOND = 24
GREY = 205                                                     # the light grey of the dancer's own standing photo
DARK_GREY = 120                                                # the wall behind a dancer whose dark clothes are shown light
LIGHTEST_BLACK = 165                                          # what black becomes then
WHOLE_HEIGHT, WHOLE_FOOT = 0.72, 0.93                          # share of the picture the dancer fills, and where the shoes stand
NEAR_HEIGHT, NEAR_FOOT = 1.05, 1.17                            # the same for a near view, whose shoes lie below the picture
WAIST_SIZE = (768, 768)                                        # a near view with both arms spread wide needs a square
WAIST_HEIGHT, WAIST_FOOT = 0.84, 1.01                          # the same for it, whose clip ends at the lower edge
SIDE_MARGIN = 0.03                                            # share of the width that stays free beside the widest pose
SMOOTH_FRAMES = 25                                           # how slowly the picture follows a dancer who wanders: about a second
SIZE_FRAMES = 49                                               # over how many frames the dancer's size is measured
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"  # Homebrew's folder is not on the path of a background shell


class DancerBox(NamedTuple):
    """Where the dancer is in one frame, in pixels of the raw clip."""

    middle: float
    top: int
    bottom: int
    left: int
    right: int


def keep_one_dancer(mask: np.ndarray, keep_from: float, keep_to: float) -> np.ndarray:
    """Give me the mask with only the largest person between two shares of the width."""

    width = mask.shape[1]
    kept_mask = mask.copy()
    kept_mask[:, :int(width * keep_from)] = 0
    kept_mask[:, int(np.ceil(width * keep_to)):] = 0
    count, label_array, stat_array, _ = cv2.connectedComponentsWithStats((kept_mask > 40).astype(np.uint8))
    if count < 2:
        return np.zeros_like(mask)
    largest = 1 + int(np.argmax(stat_array[1:, cv2.CC_STAT_AREA]))

    return np.where(label_array == largest, kept_mask, 0).astype(np.uint8)


def find_dancer(mask: np.ndarray) -> DancerBox | None:
    """Tell me where the dancer is, or None when the mask is empty."""

    row_list, column_list = np.nonzero(mask > 127)
    if not len(row_list):
        return None

    return DancerBox(middle=float(np.median(column_list)),
                     top=int(row_list.min()),
                     bottom=int(row_list.max()),
                     left=int(column_list.min()),
                     right=int(column_list.max()))


def smooth_middles(middle_list: list[float]) -> np.ndarray:
    """Give me the dancer's place in every frame, without the quick moves of the dance itself."""

    half = SMOOTH_FRAMES // 2
    padded = np.pad(np.asarray(middle_list), half, mode="edge")

    return np.convolve(padded, np.ones(SMOOTH_FRAMES) / SMOOTH_FRAMES, mode="valid")


def find_growth(mask_list: list[np.ndarray]) -> np.ndarray:
    """Give me for every frame how many times larger the dancer must be shown so that the size stays the largest one of the clip."""

    high_list = []
    for mask in mask_list:
        box = find_dancer(mask=mask)
        middle = int(box.middle)
        # the height above the body's own middle: an arm held out to the side does not count
        row_list = np.nonzero(mask[:, max(0, middle - 2):middle + 3].max(axis=1) > 127)[0]
        high_list.append(float(box.bottom - row_list.min()))
    # the middle value of two seconds leaves out the moments with both arms above the head, and a bent knee
    half = SIZE_FRAMES // 2
    padded = np.pad(np.asarray(high_list), half, mode="edge")
    steady_list = [float(np.median(padded[number:number + SIZE_FRAMES])) for number in range(len(high_list))]
    slow_size_array = smooth_middles(middle_list=steady_list)

    return slow_size_array.max() / slow_size_array


def grow_box(box: DancerBox, middle: float, growth: float) -> DancerBox:
    """Give me the dancer's place as it is once the dancer is shown `growth` times larger, from the shoes and the middle outward."""

    return DancerBox(middle=middle + (box.middle - middle) * growth,
                     top=int(box.bottom - (box.bottom - box.top) * growth),
                     bottom=box.bottom,
                     left=int(middle - (middle - box.left) * growth),
                     right=int(middle + (box.right - middle) * growth))


def fit_widest_pose(box_list: list[DancerBox],
                    middle_array: np.ndarray,
                    scale: float,
                    width: int = GUIDE_SIZE[0]) -> tuple[np.ndarray, float]:
    """Give me the places and the size at which no hand and no shoe leaves the picture: moved sideways first, then smaller where that is not enough."""

    left_reach = max(middle - box.left for box, middle in zip(box_list, middle_array))
    right_reach = max(box.right - middle for box, middle in zip(box_list, middle_array))
    fitting_scale = width * (1 - 2 * SIDE_MARGIN) / (left_reach + right_reach)
    chosen_scale = min(scale, fitting_scale)
    # only so far to the side as the longer reach needs, so that a dancer who fits stays in the middle
    half_width = width * (0.5 - SIDE_MARGIN) / chosen_scale
    shift = max(0.0, right_reach - half_width) - max(0.0, left_reach - half_width)

    return middle_array + shift, chosen_scale


def lay_on_grey(frame: np.ndarray,
                mask: np.ndarray,
                scale: float,
                middle: float,
                ground: float,
                foot: float,
                is_light: bool = False,
                size: tuple[int, int] = GUIDE_SIZE) -> np.ndarray:
    """Give me one picture of the guide: the dancer on plain grey, `ground` being the raw clip's row the shoes stand on; `is_light` shows dark clothes light."""

    width, height = size
    placement = np.float32([[scale, 0, width / 2 - scale * middle], [0, scale, height * foot - scale * ground]])
    cover = cv2.warpAffine(mask, placement, size, flags=cv2.INTER_CUBIC, borderValue=0)[:, :, None] / 255.0
    dancer = cv2.warpAffine(frame, placement, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    wall = GREY
    if is_light:
        dancer = LIGHTEST_BLACK + (255 - LIGHTEST_BLACK) * np.sqrt(dancer / 255.0)      # the root keeps the folds of dark cloth apart
        wall = DARK_GREY

    return np.clip(dancer * cover + wall * (1 - cover), 0, 255).astype(np.uint8)


def _read_frames(clip_path: Path) -> list[np.ndarray]:
    """Give me every frame of a clip."""

    clip, frame_list = cv2.VideoCapture(str(clip_path)), []
    while True:
        is_read, frame = clip.read()
        if not is_read:
            break
        frame_list.append(frame)
    clip.release()

    return frame_list


def make_guide(folder: Path,
               raw_name: str,
               guide_name: str,
               is_near: bool,
               keep_from: float,
               keep_to: float,
               is_light: bool = False,
               is_waist: bool = False,
               is_steady: bool = False) -> str:
    """Write the guide clip, and tell me in one line what it holds."""

    # 1. the frames, and the one dancer in each
    frame_list = _read_frames(clip_path=folder / f"{raw_name}.mp4")
    mask_paths = sorted((folder / f"{raw_name}-masks").glob("*.png"))
    if not frame_list or len(frame_list) != len(mask_paths):
        raise SystemExit(f"STOPPED: {raw_name} has {len(frame_list)} frames and {len(mask_paths)} masks")
    mask_list = [keep_one_dancer(mask=cv2.imread(str(path), cv2.IMREAD_GRAYSCALE), keep_from=keep_from, keep_to=keep_to) for path in mask_paths]
    box_list = [find_dancer(mask=mask) for mask in mask_list]
    if None in box_list:
        raise SystemExit(f"STOPPED: nobody is in frame {box_list.index(None)} of {raw_name}")

    # 2. one size and one ground for the whole clip, so that a jump stays a jump. A dancer who walks to the camera gets a size and a ground for each frame
    size = WAIST_SIZE if is_waist else GUIDE_SIZE
    height_share, foot = (WAIST_HEIGHT, WAIST_FOOT) if is_waist else (NEAR_HEIGHT, NEAR_FOOT) if is_near else (WHOLE_HEIGHT, WHOLE_FOOT)
    middle_array = smooth_middles(middle_list=[box.middle for box in box_list])
    growth_array, ground_array = np.ones(len(box_list)), np.full(len(box_list), float(np.percentile([box.bottom for box in box_list], 90)))
    if is_steady:
        growth_array = find_growth(mask_list=mask_list)
        ground_array = smooth_middles(middle_list=[float(box.bottom) for box in box_list])
    grown_box_list = [grow_box(box=box, middle=middle, growth=growth) for box, middle, growth in zip(box_list, middle_array, growth_array)]
    standing_high = float(np.percentile([box.bottom - box.top for box in grown_box_list], 90))
    wanted_scale = height_share * size[1] / standing_high
    moved_middle_array, scale = fit_widest_pose(box_list=grown_box_list,
                                                middle_array=middle_array,
                                                scale=wanted_scale,
                                                width=size[0])
    middle_array = middle_array + (moved_middle_array - middle_array) / growth_array
    if is_near:
        foot -= NEAR_HEIGHT * (1 - scale / wanted_scale)      # a smaller dancer keeps the head where it is, and shows more of the legs

    # 3. the pictures, joined into a clip without sound
    command = [FFMPEG, "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "{}x{}".format(*size),
               "-r", str(FRAMES_PER_SECOND), "-i", "-", "-an", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(folder / f"{guide_name}.mp4")]
    picture_list = [lay_on_grey(frame=frame, mask=mask, scale=scale * growth, middle=middle, ground=ground, foot=foot, is_light=is_light, size=size)
                    for frame, mask, middle, growth, ground in zip(frame_list, mask_list, middle_array, growth_array, ground_array)]
    subprocess.run(command, input=b"".join(picture.tobytes() for picture in picture_list), check=True)

    return (f"GUIDE {guide_name}: {len(frame_list)} frames, the dancer enlarged {scale:.2f} times, "
            f"{scale / wanted_scale:.0%} of the usual size so that the widest pose fits")


def main() -> None:
    """Read the command line and make the guide."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("raw_name")
    parser.add_argument("guide_name")
    parser.add_argument("--near", action="store_true")
    parser.add_argument("--waist", action="store_true")
    parser.add_argument("--steady-size", action="store_true")
    parser.add_argument("--keep-from", type=float, default=0.0)
    parser.add_argument("--keep-to", type=float, default=1.0)
    parser.add_argument("--light", action="store_true")
    asked = parser.parse_args()
    print(make_guide(folder=asked.folder,
                     raw_name=asked.raw_name,
                     guide_name=asked.guide_name,
                     is_near=asked.near,
                     keep_from=asked.keep_from,
                     keep_to=asked.keep_to,
                     is_light=asked.light,
                     is_waist=asked.waist,
                     is_steady=asked.steady_size))


if __name__ == "__main__":
    main()
