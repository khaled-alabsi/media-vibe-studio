"""Find old words that stayed on a cleaned picture: every frame is compared with the letters that stood there, three frames around their time too.

Run it after replace_drawn_text.py wrote a clean copy, in a work folder that holds captions/<video>.ass, fonts/ and work/<video>/clean.mkv:
  python tools/find_leftover_words.py <video> [<video> ...]
It prints one line for each leftover: its frames, its seconds, the row it stands at and how much it looks like the old words (1 is the same).
It ends with 1 when it found one.
"""
from __future__ import annotations

import argparse
import collections
import dataclasses
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np
import replace_drawn_text

FRAMES_AROUND = 3           # a word is looked for so many frames before and after its time
LEAST_LETTER = 60           # a pixel this bright, drawn on black, belongs to a letter
LINE_GAP = 6                # rows without a letter between two lines
ROOM = 8                    # pixels around a line that are compared with it
ALIKE = 0.5                 # from here on a place looks like the old words
SAME_ROW = 12               # rows by which one leftover may move from frame to frame


@dataclasses.dataclass
class LeftoverRun:
    """One line of old words that stayed from its first to its last frame."""

    first_frame: int
    last_frame: int
    row: int
    score: float


def find_leftover_lines(picture: np.ndarray, words: np.ndarray) -> list[tuple[int, float]]:
    """Give me the row and the likeness of each line of words that can still be seen in a grey picture."""

    row_list = np.where((words > LEAST_LETTER).any(axis=1))[0]
    if row_list.size == 0:
        return []

    found_list = []
    for group in np.split(row_list, np.where(np.diff(row_list) > LINE_GAP)[0] + 1):
        column_list = np.where((words[group[0]:group[-1] + 1] > LEAST_LETTER).any(axis=0))[0]
        box = (slice(max(group[0] - ROOM, 0), group[-1] + ROOM), slice(max(column_list[0] - ROOM, 0), column_list[-1] + ROOM))
        word_part, picture_part = words[box].astype(np.float32), picture[box].astype(np.float32)
        if picture_part.std() < 1 or word_part.std() < 1:
            continue
        score = float(np.corrcoef(word_part.ravel(), picture_part.ravel())[0, 1])
        if score > ALIKE:
            found_list.append((int(group.mean()), score))

    return found_list


def find_leftover_runs(frame_pairs: Iterator[tuple[np.ndarray, np.ndarray]]) -> list[LeftoverRun]:
    """Give me every leftover of a video from its grey pictures and the words drawn alone at the same times."""

    picture_list, words_list = collections.deque(), collections.deque()     # the frames around the one that is looked at
    run_list = []
    frame_count = 0
    has_more = True
    frame_number = 0
    while has_more or frame_number < frame_count:
        # 1. Read as far ahead as a word is looked for.
        while has_more and frame_count <= frame_number + FRAMES_AROUND:
            pair = next(frame_pairs, None)
            if pair is None:
                has_more = False
                break
            picture_list.append(pair[0])
            words_list.append(pair[1])
            frame_count += 1
        if frame_number >= frame_count:
            break

        # 2. Look for the words of this moment and of the frames around it, each different drawing once.
        first_kept = frame_count - len(picture_list)
        picture = picture_list[frame_number - first_kept]
        best_dict = {}
        earlier_words = None
        for words in words_list:
            if earlier_words is not None and np.array_equal(words, earlier_words):
                continue
            earlier_words = words
            for row, score in find_leftover_lines(picture=picture, words=words):
                best_dict[row] = max(score, best_dict.get(row, 0.0))

        # 3. Join it to the run it goes on with.
        for row, score in best_dict.items():
            for run in run_list:
                if run.last_frame >= frame_number - 1 and abs(run.row - row) <= SAME_ROW:
                    run.last_frame = frame_number
                    run.score = max(run.score, score)
                    break
            else:
                run_list.append(LeftoverRun(first_frame=frame_number, last_frame=frame_number, row=row, score=score))

        frame_number += 1
        while frame_count - len(picture_list) < frame_number - FRAMES_AROUND:
            picture_list.popleft()
            words_list.popleft()

    return run_list


def read_frame_pairs(video: Path, drawn_text: Path, font_dir: Path) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Give me every frame of a cleaned video in grey, with the old words of that moment alone on black."""

    width, height, _ = replace_drawn_text.read_video_shape(video)
    words_filter = replace_drawn_text.build_words_alone_filters(subtitle_file=drawn_text, font_dir=font_dir)[0]
    stream_list = []
    for picture_filter in ("format=bgr24", words_filter):
        stream_list.append(replace_drawn_text.open_frame_stream(video=video, picture_filter=picture_filter, first_second=0.0, length=None))
    for picture, words in replace_drawn_text.read_frame_lists(stream_list=stream_list, width=width, height=height):
        yield cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), cv2.cvtColor(words, cv2.COLOR_BGR2GRAY)
    for stream in stream_list:
        if stream.wait() != 0:
            raise SystemExit(f"a stream of {video} failed")


def main() -> None:
    """Read the command line and look through each video."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", nargs="+")
    arguments = parser.parse_args()

    has_leftover = False
    for video in arguments.video:
        clean_copy = Path("work") / video / "clean.mkv"
        frame_rate = replace_drawn_text.read_video_shape(clean_copy)[2]
        run_list = find_leftover_runs(frame_pairs=read_frame_pairs(video=clean_copy, drawn_text=Path(f"captions/{video}.ass"), font_dir=Path("fonts")))
        print(f"{video}: {len(run_list)} leftovers", flush=True)
        for run in run_list:
            print(f"  frames {run.first_frame} to {run.last_frame}, {run.first_frame / frame_rate:.2f} to {run.last_frame / frame_rate:.2f} s, "
                  f"row {run.row}, likeness {run.score:.2f}", flush=True)
        has_leftover = has_leftover or bool(run_list)
    if has_leftover:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
