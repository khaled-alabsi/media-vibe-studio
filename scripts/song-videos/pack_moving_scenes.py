"""Packs the moving scenes of a sport film (the clips make_moving_scenes.sh makes) for the song visualizer: their frames side by side in picture sheets.

Usage, from the program folder:
  nice -n 15 .venv/bin/python scripts/song-videos/pack_moving_scenes.py <list.json> [<scene id> ...]
Without an id it packs every scene of the list's `scenes` part whose clip is there. A scene's `keep` ([from, to] in seconds) leaves out the rest.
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

VISUALIZER = Path.home() / "projects/mvs-sp/song_visualizer"  # where the effects live
LARGEST_SHEET = 4096                                          # the side every graphics card takes
QUALITY = 88                                                  # WebP: no blocks seen at full size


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


def _write_sheets(effect: str,
                  scene: dict,
                  folder: Path) -> dict:
    """Write one scene's sheets and give me what the visualizer needs to find a frame in them."""

    frame_list, fps = _read_frames(clip_path=folder / f"{scene['id']}.mp4", keep=scene.get("keep"))
    height, width = frame_list[0].shape[:2]
    columns, rows = LARGEST_SHEET // width, LARGEST_SHEET // height
    sheets = -(-len(frame_list) // (columns * rows))
    for number in range(sheets):
        sheet = np.zeros((rows * height, columns * width, 3), dtype=np.uint8)
        for place, frame in enumerate(frame_list[number * columns * rows:(number + 1) * columns * rows]):
            top, left = place // columns * height, place % columns * width
            sheet[top:top + height, left:left + width] = frame
        Image.fromarray(sheet).save(VISUALIZER / f"assets/{effect}-{scene['id']}-{number}.webp", quality=QUALITY)
    print(f"packed {scene['id']}: {len(frame_list)} frames of {width} x {height} in {sheets} sheets", flush=True)

    return {"frames": len(frame_list), "fps": round(fps, 3), "columns": columns, "rows": rows, "sheets": sheets, "size": [width, height]}


def main() -> None:
    """Pack the scenes asked for and write the file that names them all."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("list_path", type=Path)
    parser.add_argument("ids", nargs="*")
    arguments = parser.parse_args()
    picture_list = json.loads(arguments.list_path.read_text(encoding="utf-8"))
    folder, effect = Path(picture_list["ref_dir"]), picture_list["pack"]["effect"]
    table_path = VISUALIZER / f"kit/{effect}-scenes.js"
    # a scene packed before stays in the table
    scene_dict = json.loads(table_path.read_text(encoding="utf-8").split("SCENE_DICT = ")[1].rstrip(";\n")) if table_path.exists() else {}
    for scene in picture_list["scenes"]:
        is_asked = not arguments.ids or scene["id"] in arguments.ids
        if is_asked and (folder / f"{scene['id']}.mp4").exists():
            scene_dict[scene["id"]] = _write_sheets(effect=effect, scene=scene, folder=folder)

    lines = ",\n".join(f'  "{scene_id}": {json.dumps(scene)}' for scene_id, scene in scene_dict.items())
    text = ("// Written by media-vibe-studio's scripts/song-videos/pack_moving_scenes.py: the film's moving scenes, and how their frames lie in the sheets\n"
            f"export const SCENE_DICT = {{\n{lines}\n}};\n")
    table_path.write_text(data=text, encoding="utf-8")


if __name__ == "__main__":
    main()
