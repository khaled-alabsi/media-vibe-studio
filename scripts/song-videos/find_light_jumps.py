"""Finds the moments a filmed scene flashes: MiniMax H3 sometimes makes single frames much brighter or darker than their neighbours.

Usage: python3 find_light_jumps.py <clip.mp4> [<clip.mp4> ...]
Prints one line per clip: "STEADY <name>, largest jump 0.6" or "FLASHES <name> in 12 frames, largest jump 37.8, steady until second 1.1".
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

JUMP_LIMIT = 3.0            # steps of brightness (0 to 255) a frame may differ from its two neighbours: steady clips stay under 1.3, one that
                            # looks steady reached 2.9, clips that flash to the eye reach 21 to 38 (measured on 32 clips of five films)
FRAMES_PER_SECOND = 24      # the rate MiniMax H3 makes its films at
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"  # Homebrew's folder is not on the path of a background shell


class LightRecord(NamedTuple):
    """What the light of one clip does."""

    largest_jump: float
    flash_frames: list[int]


def _read_brightness(clip_path: Path) -> list[float]:
    """Give me the mean brightness of every frame of a clip."""

    filters = "scale=160:-1,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-"
    finished = subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-i", str(clip_path), "-vf", filters, "-f", "null", "-"],
                              capture_output=True, text=True, check=True)

    return [float(line.split("=")[1]) for line in finished.stdout.splitlines() if "YAVG=" in line]


def find_jumps(brightness: list[float]) -> LightRecord:
    """Give me the largest jump of brightness and the frames that jump more than the limit."""

    jumps = [abs(brightness[i] - (brightness[i - 1] + brightness[i + 1]) / 2) for i in range(1, len(brightness) - 1)]
    flash_frames = [i + 1 for i, jump in enumerate(jumps) if jump > JUMP_LIMIT]

    return LightRecord(largest_jump=max(jumps, default=0.0), flash_frames=flash_frames)


def measure_light(clip_path: Path) -> LightRecord:
    """Measure the light of one clip."""

    return find_jumps(brightness=_read_brightness(clip_path=clip_path))


def describe_light(clip_path: Path) -> str:
    """Tell me in one line whether a clip's light is steady, or where it flashes."""

    light = measure_light(clip_path=clip_path)
    if not light.flash_frames:
        return f"STEADY {clip_path.stem}, largest jump {light.largest_jump:.1f}"

    return (f"FLASHES {clip_path.stem} in {len(light.flash_frames)} frames, largest jump {light.largest_jump:.1f}, "
            f"steady until second {(light.flash_frames[0] - 1) / FRAMES_PER_SECOND:.1f}")


def main() -> None:
    """Describe the light of every clip named on the command line."""

    for clip in sys.argv[1:]:
        print(describe_light(clip_path=Path(clip)), flush=True)


if __name__ == "__main__":
    main()
