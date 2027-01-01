"""Lay the subtitle places of a video beside those of its version in another language, to see whether anything of the old words is left.

Each place is shown shortly before an old subtitle ends, when the shorter new one is often gone and nothing hides what was painted there.
A second picture beside it, <name>-titles.jpg, shows the titles and labels in the upper half of the frame the same way, in the middle and at the end of each.
A third one, <name>-sheet.jpg, holds 15 whole frames of the new video.

Run it in the folder make_language_versions.py works in (english/, captions/, finished/):
  python tools/compare_subtitle_places.py <video> <language> <out.jpg>
"""
import sys
from pathlib import Path

import cv2
import numpy as np

SECONDS_BEFORE_THE_END = 0.25
SHORTEST, LONGEST = 0.4, 6.0    # seconds: a label that stays longer is no subtitle
MOST_PLACES = 16
MOST_TITLE_PLACES = 24
PLACE_HEIGHT = 180
CHANGE_OF_A_WORD = 60           # colour steps


def read_times(subtitle_file: Path, length: float) -> list[tuple[float, float]]:
    """Give me the start and the end of each line of a subtitle file that is seen long enough to be read and ends inside the video."""

    time_list = []
    for line in subtitle_file.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("Dialogue"):
            continue
        start, end = [sum(float(part) * seconds for part, seconds in zip(clock.split(":"), (3600, 60, 1))) for clock in line.split(",")[1:3]]
        if end - start > SHORTEST and end < length:
            time_list.append((start, end))

    return time_list


def choose_spread(item_list: list, most: int) -> list:
    """Give me at most so many items of a list, spread over all of it."""

    chosen_list = np.linspace(0, len(item_list) - 1, min(most, len(item_list))).round().astype(int)

    return [item_list[number] for number in chosen_list]


def cut_place(old: np.ndarray, new: np.ndarray, row_list: np.ndarray, second: float) -> np.ndarray:
    """Give me the place around the middle of some rows out of both frames, side by side, with its second written on it."""

    height = old.shape[0]
    top = min(max(int(np.median(row_list)) - PLACE_HEIGHT // 2, 0), height - PLACE_HEIGHT)
    pair = np.hstack([picture[top:top + PLACE_HEIGHT, 90:-90] for picture in (old, new)])
    cv2.putText(pair, f"{second}", (5, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)

    return pair


def write_places(pair_list: list[np.ndarray], out: Path) -> None:
    cv2.imwrite(str(out), cv2.resize(np.vstack(pair_list), None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA))


def read_frame_at(capture: cv2.VideoCapture, second: float) -> np.ndarray:
    capture.set(cv2.CAP_PROP_POS_MSEC, second * 1000)

    return capture.read()[1]


def main() -> None:
    video, language, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    old_video = cv2.VideoCapture(f"english/{video}.mp4")
    new_video = cv2.VideoCapture(f"finished/{video}-{language}.mp4")
    length = new_video.get(cv2.CAP_PROP_FRAME_COUNT) / new_video.get(cv2.CAP_PROP_FPS)
    time_list = read_times(subtitle_file=Path(f"captions/{video}.ass"), length=length)

    # 1. Cut each subtitle's place out of both videos, where they differ in the lower half.
    moment_list = sorted({round(end - SECONDS_BEFORE_THE_END, 1) for start, end in time_list if end - start < LONGEST})
    pair_list = []
    for second in choose_spread(item_list=moment_list, most=MOST_PLACES):
        old, new = read_frame_at(old_video, second), read_frame_at(new_video, second)
        height, half = old.shape[0], old.shape[0] // 2
        is_changed = cv2.absdiff(old, new).max(axis=2) > CHANGE_OF_A_WORD
        row_list = half + np.where(is_changed[half:].sum(axis=1) > 3)[0]
        place = row_list if len(row_list) else np.array([height * 0.83])
        pair_list.append(cut_place(old=old, new=new, row_list=place, second=second))
    write_places(pair_list=pair_list, out=out)

    # 2. Cut the titles and labels of the upper half, each group of rows that stands apart by itself.
    title_moment_list = sorted({round(moment, 1) for start, end in time_list for moment in ((start + end) / 2, end - SECONDS_BEFORE_THE_END)})
    title_pair_list = []
    for second in title_moment_list:
        old, new = read_frame_at(old_video, second), read_frame_at(new_video, second)
        is_changed = cv2.absdiff(old, new).max(axis=2) > CHANGE_OF_A_WORD
        row_list = np.where(is_changed[:old.shape[0] // 2].sum(axis=1) > 3)[0]
        if len(row_list) == 0:
            continue
        for group in np.split(row_list, np.where(np.diff(row_list) > PLACE_HEIGHT // 2)[0] + 1):
            title_pair_list.append(cut_place(old=old, new=new, row_list=group, second=second))
    if title_pair_list:
        write_places(pair_list=choose_spread(item_list=title_pair_list, most=MOST_TITLE_PLACES), out=out.with_name(f"{out.stem}-titles.jpg"))

    # 3. Lay out whole frames of the new video.
    tile_list = [cv2.resize(read_frame_at(new_video, (number + 0.5) * length / 15), (360, 640), interpolation=cv2.INTER_AREA) for number in range(15)]
    sheet = np.vstack([np.hstack(tile_list[first:first + 5]) for first in (0, 5, 10)])
    cv2.imwrite(str(out.with_name(f"{out.stem}-sheet.jpg")), sheet)
    print(f"{video}: {length:.1f} s, {len(pair_list)} places, {len(title_pair_list)} titles")


if __name__ == "__main__":
    main()
