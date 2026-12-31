"""Lay the subtitle places of a video beside those of its version in another language, to see whether anything of the old words is left.

Each place is shown shortly before an old subtitle ends, when the shorter new one is often gone and nothing hides what was painted there.
A second picture beside it, <name>-sheet.jpg, holds 15 whole frames of the new video.

Run it in the folder make_language_versions.py works in (english/, captions/, finished/):
  python tools/compare_subtitle_places.py <video> <language> <out.jpg>
"""
import sys
from pathlib import Path

import cv2
import numpy as np

SECONDS_BEFORE_THE_END = 0.25
SHORTEST, LONGEST = 0.4, 6.0    # seconds: a label that stays longer is seen on the sheet
MOST_PLACES = 16
PLACE_HEIGHT = 180
CHANGE_OF_A_WORD = 60           # colour steps


def read_subtitle_moments(subtitle_file: Path, length: float) -> list[float]:
    """Give me a moment shortly before the end of each subtitle, at most MOST_PLACES of them, spread over the whole video."""

    moment_list = []
    for line in subtitle_file.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("Dialogue"):
            continue
        start, end = [sum(float(part) * seconds for part, seconds in zip(clock.split(":"), (3600, 60, 1))) for clock in line.split(",")[1:3]]
        if SHORTEST < end - start < LONGEST and end < length:
            moment_list.append(round(end - SECONDS_BEFORE_THE_END, 1))
    moment_list = sorted(set(moment_list))
    chosen_list = np.linspace(0, len(moment_list) - 1, min(MOST_PLACES, len(moment_list))).round().astype(int)

    return [moment_list[number] for number in chosen_list]


def read_frame_at(capture: cv2.VideoCapture, second: float) -> np.ndarray:
    capture.set(cv2.CAP_PROP_POS_MSEC, second * 1000)

    return capture.read()[1]


def main() -> None:
    video, language, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    old_video = cv2.VideoCapture(f"english/{video}.mp4")
    new_video = cv2.VideoCapture(f"finished/{video}-{language}.mp4")
    length = new_video.get(cv2.CAP_PROP_FRAME_COUNT) / new_video.get(cv2.CAP_PROP_FPS)

    # 1. Cut each place out of both videos, where they differ in the lower half.
    pair_list = []
    for second in read_subtitle_moments(subtitle_file=Path(f"captions/{video}.ass"), length=length):
        old, new = read_frame_at(old_video, second), read_frame_at(new_video, second)
        height, half = old.shape[0], old.shape[0] // 2
        is_changed = cv2.absdiff(old, new).max(axis=2) > CHANGE_OF_A_WORD
        row_list = half + np.where(is_changed[half:].sum(axis=1) > 3)[0]
        middle = int(np.median(row_list)) if len(row_list) else int(height * 0.83)
        top = min(max(middle - PLACE_HEIGHT // 2, 0), height - PLACE_HEIGHT)
        pair = np.hstack([picture[top:top + PLACE_HEIGHT, 90:-90] for picture in (old, new)])
        cv2.putText(pair, f"{second}", (5, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        pair_list.append(pair)
    cv2.imwrite(str(out), cv2.resize(np.vstack(pair_list), None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA))

    # 2. Lay out whole frames of the new video.
    tile_list = [cv2.resize(read_frame_at(new_video, (number + 0.5) * length / 15), (360, 640), interpolation=cv2.INTER_AREA) for number in range(15)]
    sheet = np.vstack([np.hstack(tile_list[first:first + 5]) for first in (0, 5, 10)])
    cv2.imwrite(str(out.with_name(f"{out.stem}-sheet.jpg")), sheet)
    print(f"{video}: {length:.1f} s, {len(pair_list)} places")


if __name__ == "__main__":
    main()
