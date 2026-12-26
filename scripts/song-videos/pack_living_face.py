"""Packs a living face (the clip make_living_face_pc.cmd makes) for an effect of the song visualizer: its frames side by side in
picture sheets, and how far the head stands from its first place in every frame, so eyes that burn can follow it.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/pack_living_face.py <clip.mp4> <effect> [--seconds 8]
It writes, into ~/projects/mvs-sp/song_visualizer/:
  assets/<effect>-face-<number>.jpg   100 frames each, 10 beside each other
  kit/<effect>-face-track.js          the number of frames, their speed, and one move per frame, in shares of the frame's width
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

VISUALIZER = Path.home() / "projects/mvs-sp/song_visualizer"  # where the effects live
CELL = 400                                                    # a frame's width in a sheet: the face is about 440 px wide in a 1920 x 1080 picture
COLUMNS = 10                                                  # 10 x 400 = 4000 px, inside the 4096 px every graphics card takes
FRAMES_A_SHEET = COLUMNS * COLUMNS
FACE_BOX = (0.28, 0.2, 0.72, 0.8)                             # the share of the frame that holds the face alone, not the hood's edge
SMOOTHING_FRAMES = 5                                          # a head moves slowly: what is faster is the measurement's own jitter


def _read_frames(clip_path: Path,
                 seconds: float) -> tuple[list[np.ndarray], float]:
    """Give me the clip's frames, at most so many seconds, and how many it shows a second."""

    clip = cv2.VideoCapture(str(clip_path))
    fps = clip.get(cv2.CAP_PROP_FPS)
    frame_list = []
    while len(frame_list) < round(seconds * fps):
        is_read, frame = clip.read()
        if not is_read:
            break
        frame_list.append(frame)
    clip.release()
    if not frame_list:
        raise SystemExit(f"STOPPED: {clip_path} holds no frame")

    return frame_list, fps


def _measure_moves(frame_list: list[np.ndarray]) -> np.ndarray:
    """Give me how far the face stands from its place in the first frame, for every frame, in shares of the frame's width."""

    height, width = frame_list[0].shape[:2]
    left, top, right, bottom = (round(share * size) for share, size in zip(FACE_BOX, (width, height, width, height)))
    face_list = [cv2.cvtColor(frame[top:bottom, left:right], cv2.COLOR_BGR2GRAY).astype(np.float32) for frame in frame_list]
    window = cv2.createHanningWindow((right - left, bottom - top), cv2.CV_32F)
    move_array = np.array([cv2.phaseCorrelate(face_list[0], face, window)[0] for face in face_list])
    kernel = np.ones(SMOOTHING_FRAMES) / SMOOTHING_FRAMES
    edge = SMOOTHING_FRAMES // 2
    padded = np.pad(move_array, ((edge, edge), (0, 0)), mode="edge")
    smooth_array = np.stack([np.convolve(padded[:, axis], kernel, mode="valid") for axis in (0, 1)], axis=1)

    return smooth_array / width


def _write_sheets(frame_list: list[np.ndarray],
                  effect: str) -> int:
    """Write the frames into picture sheets and give me how many sheets there are."""

    sheet_count = -(-len(frame_list) // FRAMES_A_SHEET)
    for number in range(sheet_count):
        sheet = np.zeros((COLUMNS * CELL, COLUMNS * CELL, 3), dtype=np.uint8)
        for place, frame in enumerate(frame_list[number * FRAMES_A_SHEET:(number + 1) * FRAMES_A_SHEET]):
            row, column = divmod(place, COLUMNS)
            sheet[row * CELL:(row + 1) * CELL, column * CELL:(column + 1) * CELL] = cv2.resize(frame, (CELL, CELL), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(VISUALIZER / "assets" / f"{effect}-face-{number}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])

    return sheet_count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clip", type=Path)
    parser.add_argument("effect")
    parser.add_argument("--seconds", type=float, default=8.0, help="how much of the clip is packed (default 8)")
    options = parser.parse_args()

    # 1. The frames and the head's moves
    frame_list, fps = _read_frames(clip_path=options.clip, seconds=options.seconds)
    move_array = _measure_moves(frame_list)

    # 2. The sheets, and the track the effect loads as a module
    sheet_count = _write_sheets(frame_list=frame_list, effect=options.effect)
    track = {"frames": len(frame_list), "fps": fps, "columns": COLUMNS, "framesASheet": FRAMES_A_SHEET, "sheets": sheet_count,
             "moves": [[round(float(x), 4), round(float(y), 4)] for x, y in move_array]}
    track_path = VISUALIZER / "kit" / f"{options.effect}-face-track.js"
    track_path.write_text("// Written by media-vibe-studio's scripts/song-videos/pack_living_face.py; make it anew there, never by hand.\n"
                          f"export default {json.dumps(track)};\n", encoding="utf-8")
    farthest = np.abs(move_array).max(axis=0)
    print(f"PACKED {len(frame_list)} frames at {fps:g} a second in {sheet_count} sheets; the head moves at most {farthest[0]:.3f} sideways and "
          f"{farthest[1]:.3f} up or down, in shares of the frame")


if __name__ == "__main__":
    main()
