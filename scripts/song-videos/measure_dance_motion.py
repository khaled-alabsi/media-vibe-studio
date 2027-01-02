"""Measures when a filmed dancer moves and when she stands still, to find a dance that ends before its clip does.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/measure_dance_motion.py <clip.mp4> [<clip.mp4> ...]

It compares pictures a quarter of a second apart, small and grey, and prints for each clip how much of the picture changes in each half second,
in thousandths, and the share of the clip in which she moves. Lay a clip with STANDS STILL beside its sheet before you pack it.
"""

import subprocess
import sys
from pathlib import Path

import numpy

WIDTH, HEIGHT = 104, 128      # small enough that grain and cloth do not count, large enough that a hand does
STEPS_A_SECOND = 4            # a slow arm moves its own width in a quarter of a second
CHANGED_GREY = 18             # of 255: more than the grain of the studio wall, less than the step from cloth to wall
STILL_SHARE = 0.020           # below it only an arm settles into its last pose
LEAST_MOVING_SHARE = 0.75     # measured on 11 clips: nine dances moved in 80 % and more, the two that were given a last picture in 40 and 50 %


def read_frames(clip_path: Path) -> numpy.ndarray:
    command = ["ffmpeg", "-v", "error", "-i", str(clip_path), "-vf", f"fps={STEPS_A_SECOND},scale={WIDTH}:{HEIGHT},format=gray", "-f", "rawvideo", "-"]
    raw_bytes = subprocess.run(command, check=True, capture_output=True).stdout

    return numpy.frombuffer(raw_bytes, dtype=numpy.uint8).reshape(-1, HEIGHT, WIDTH).astype(numpy.int16)


def calculate_changed_shares(frame_array: numpy.ndarray) -> numpy.ndarray:
    return (numpy.abs(numpy.diff(frame_array, axis=0)) > CHANGED_GREY).mean(axis=(1, 2))


def main() -> None:
    for clip_name in sys.argv[1:]:
        share_array = calculate_changed_shares(read_frames(Path(clip_name)))
        moving_share = float((share_array > STILL_SHARE).mean())
        half_second_list = [round(1000 * float(share_array[start:start + 2].mean())) for start in range(0, len(share_array), 2)]
        state = "MOVES" if moving_share >= LEAST_MOVING_SHARE else "STANDS STILL"
        print(f"{state} {Path(clip_name).stem}: moves in {moving_share:.0%} of the clip, half seconds {half_second_list}")


if __name__ == "__main__":
    main()
