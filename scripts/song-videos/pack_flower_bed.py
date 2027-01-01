"""Packs the plants of a flower bed for the song visualizer: drawn pictures of single plants before a plain wall, each cut out and cropped to its plant.

Usage, from the program folder, mostly through cut_out_bed_plants.sh, which asks the PC for the masks in between:
  .venv/bin/python scripts/song-videos/pack_flower_bed.py <list.json> lay     # every plant as one frame of the clip <ref_dir>/bed.mp4
  .venv/bin/python scripts/song-videos/pack_flower_bed.py <list.json> pack    # by the masks in <ref_dir>/bed-masks
The list is the one of a dream dance. Its plants are the `jobs` whose look is `bed` and whose picture lies in `ref_dir` as <id>.png.
It writes, into ~/projects/mvs-sp/song_visualizer/:
  assets/<effect>-<id>.webp     the plant alone, see-through round it
  kit/<effect>-bed.js           the size of each in pixels, and where its stem stands, in shares of its width
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import pack_moving_scenes

LOOK = "bed"                # the look of a plant of the bed in the list
SEEN = 24                   # a mask under this (of 255) is dust the cutter left beside the plant
PART_SHARE = 0.01           # of the largest part: a lantern on a thread has about 0.03, dust far less
MARGIN = 4                  # free pixels round a plant, so that its edge never touches the picture's edge
STEM_SHARE = 0.06           # of the plant's height: so much of its lower end says where it stands
QUALITY = 90                # WebP: no blocks seen at full size


def lay_on_frames(picture_list: list[np.ndarray]) -> tuple[list[np.ndarray], list[tuple[int, int]]]:
    """Give me every picture whole in a frame of one size, the free part filled with its own wall, and the left and top of each in it."""

    side = max(max(picture.shape[:2]) for picture in picture_list)
    side += side % 2
    frame_list, box_list = [], []
    for picture in picture_list:
        height, width = picture.shape[:2]
        left, top = (side - width) // 2, (side - height) // 2
        wall = np.median(a=np.concatenate([picture[:, :4].reshape(-1, 3), picture[:, -4:].reshape(-1, 3)]), axis=0)
        frame = np.full(shape=(side, side, 3), fill_value=wall.astype(np.uint8), dtype=np.uint8)
        frame[top:top + height, left:left + width] = picture
        frame_list.append(frame)
        box_list.append((left, top))

    return frame_list, box_list


def crop_plant(picture: np.ndarray,
               mask: np.ndarray) -> tuple[np.ndarray, float]:
    """Give me the plant alone with its see-through part, and where its stem stands in shares of its width."""

    # 1. the plant and what hangs apart from it, without dust
    _, label_array, stats, _ = cv2.connectedComponentsWithStats((mask > SEEN).astype(np.uint8))
    area_array = stats[:, cv2.CC_STAT_AREA].copy()
    area_array[0] = 0
    if area_array.max() == 0:
        raise SystemExit("STOPPED: the cutter found no plant")
    kept_array = np.where(area_array >= area_array.max() * PART_SHARE)[0]
    mask = np.where(np.isin(label_array, kept_array), mask, 0).astype(np.uint8)

    # 2. its own colours up to the edge, cropped to it
    row_array, column_array = np.where(mask.max(axis=1) > SEEN)[0], np.where(mask.max(axis=0) > SEEN)[0]
    top, bottom = max(0, row_array[0] - MARGIN), min(mask.shape[0], row_array[-1] + 1 + MARGIN)
    left, right = max(0, column_array[0] - MARGIN), min(mask.shape[1], column_array[-1] + 1 + MARGIN)
    plant = pack_moving_scenes.cut_out_person(frame=picture, mask=mask)[top:bottom, left:right]

    # 3. the middle of its lowest part
    lowest = plant[-max(1, round(plant.shape[0] * STEM_SHARE)) - MARGIN:, :, 3].astype(np.float32).sum(axis=0)
    stem = float((lowest * np.arange(plant.shape[1])).sum() / lowest.sum() / plant.shape[1])

    return plant, stem


def _read_plants(picture_list: dict,
                 folder: Path) -> tuple[list[str], list[np.ndarray]]:
    """Give me the ids and the pictures of the list's bed plants that are there."""

    id_list = [job["id"] for job in picture_list["jobs"] if job.get("look") == LOOK and (folder / f"{job['id']}.png").exists()]
    if not id_list:
        raise SystemExit(f"STOPPED: no plant of the bed lies in {folder}")
    plant_list = [np.asarray(Image.open(folder / f"{plant_id}.png").convert("RGB")) for plant_id in id_list]

    return id_list, plant_list


def lay_clip(folder: Path,
             plant_list: list[np.ndarray]) -> None:
    """Write every plant as one frame of the clip bed.mp4, without loss."""

    frame_list, _ = lay_on_frames(picture_list=plant_list)
    side = frame_list[0].shape[0]
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{side}x{side}", "-r", "1", "-i", "-", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p",
               str(folder / "bed.mp4")]
    subprocess.run(args=command, input=b"".join(frame.tobytes() for frame in frame_list), check=True)
    print(f"LAID: {len(frame_list)} plants in {folder / 'bed.mp4'}", flush=True)


def pack_plants(folder: Path,
                effect: str,
                id_list: list[str],
                plant_list: list[np.ndarray]) -> None:
    """Write each plant's picture and the file that names them all."""

    _, box_list = lay_on_frames(picture_list=plant_list)
    mask_list = pack_moving_scenes.read_masks(mask_folder=folder / "bed-masks", first=0, count=len(id_list))
    line_list = []
    for plant_id, picture, (left, top), mask in zip(id_list, plant_list, box_list, mask_list):
        height, width = picture.shape[:2]
        plant, stem = crop_plant(picture=picture, mask=mask[top:top + height, left:left + width])
        Image.fromarray(plant).save(fp=pack_moving_scenes.VISUALIZER / f"assets/{effect}-{plant_id}.webp", quality=QUALITY, exact=True)
        line_list.append(f'  "{plant_id}": {{size: [{plant.shape[1]}, {plant.shape[0]}], stem: {stem:.3f}}},\n')
        print(f"packed {plant_id}: {plant.shape[1]} x {plant.shape[0]}, stem at {stem:.2f}", flush=True)
    text = ("// Written by media-vibe-studio's scripts/song-videos/pack_flower_bed.py: the plants of the bed, the size of each in pixels, and where its stem stands in it\n"
            f"export const BED_DICT = {{\n{''.join(line_list)}}};\n")
    (pack_moving_scenes.VISUALIZER / f"kit/{effect}-bed.js").write_text(data=text, encoding="utf-8")
    print(f"BED PACKED: {len(id_list)} plants of {effect}", flush=True)


def main() -> None:
    """Read what is asked and do it."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list_path", type=Path)
    parser.add_argument("step", choices=["lay", "pack"])
    arguments = parser.parse_args()
    picture_list = json.loads(arguments.list_path.read_text(encoding="utf-8"))
    folder = Path(picture_list["ref_dir"])
    id_list, plant_list = _read_plants(picture_list=picture_list, folder=folder)
    if arguments.step == "lay":
        lay_clip(folder=folder, plant_list=plant_list)
    else:
        pack_plants(folder=folder, effect=picture_list["pack"]["effect"], id_list=id_list, plant_list=plant_list)


if __name__ == "__main__":
    main()
