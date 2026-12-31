"""A row of sleep videos is made from a mix plan: each gets a sound of its own, and a mistake in the plan is named before the first one is made."""

import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "make_planned_sleep_videos.sh"
PLAN_TEXT = "# the plan\nowl|songs/piano|white|61|62\nfox|songs/harp|fan|63|64\n"
# Stands in for the python of the program: writes the asked file, and says that every sound but the harp's is even
FAKE_PYTHON = """#!/bin/bash
echo "$@" >> calls.txt
case "$2" in
  mix) echo sound > "$5"; if [[ "$3" == *harp* ]]; then touch is-harp; fi ;;
  join) echo sound > "$5"; [ -e is-harp ] && echo "rise 9 dB: NOT EVEN, make it again" || echo "rise 1 dB: EVEN" ;;
esac
"""
FAKE_VIDEO_MAKER = """#!/bin/bash
[ -s "$3" ] || exit 1
mkdir -p temp/baby-sleep/video; touch temp/baby-sleep/video/$2-loop.mp4 temp/baby-sleep/video/$2-minute.mp4
echo "SLEEP VIDEO READY $2 12:00"
"""


def _build_folder(folder: Path) -> None:
    for name, text in (("scripts/song-videos/make_sleep_video.sh", FAKE_VIDEO_MAKER), (".venv/bin/python", FAKE_PYTHON), ("plan.txt", PLAN_TEXT),
                       ("looks.json", '{"owl": {}, "fox": {}, "cat": {}}'), ("temp/songs/piano.wav", "song"), ("temp/songs/harp.wav", "song")):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    os.chmod(folder / ".venv/bin/python", 0o755)


def _run(folder: Path, name_list: list[str]) -> str:
    result = subprocess.run(["bash", str(SCRIPT_PATH), "plan.txt", "looks.json", "sp", *name_list], cwd=folder, capture_output=True, text=True)

    return result.stdout


def test_each_video_gets_two_passes_with_its_own_seeds_and_a_bad_sound_stops_only_its_own_video():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        _build_folder(folder=folder)
        output = _run(folder=folder, name_list=["owl", "fox"])
        calls = (folder / "calls.txt").read_text()
        harness.check("the owl is made", "SLEEP VIDEO READY owl" in output, output)
        harness.check("the uneven fox is not", "NOT MADE fox" in output and "READY fox" not in output, output)
        harness.check("the row goes on to its end", output.rstrip().endswith("ROW ENDED"), output)
        harness.check("both passes have their seed", "--seed 61 --speed 0.94" in calls and "--seed 62 --speed 0.88" in calls, calls)
        left_list = sorted(path.name for path in (folder / "temp").rglob("*") if path.is_file() and "songs" not in path.parts)
        harness.check("only the minute to look at stays", left_list == ["owl-minute.mp4"], str(left_list))


def test_a_mistake_in_the_plan_is_named_before_anything_is_made():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        _build_folder(folder=folder)
        output = _run(folder=folder, name_list=["owl", "cat"])
        harness.check("the missing line is named", "STOPPED" in output and "cat" in output, output)
        harness.check("nothing was made", not (folder / "calls.txt").exists(), output)
        (folder / "temp/songs/harp.wav").unlink()
        output = _run(folder=folder, name_list=["fox"])
        harness.check("the missing song is named", "STOPPED" in output and "songs/harp.wav" in output, output)
