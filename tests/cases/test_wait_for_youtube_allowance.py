"""A row of uploads waits for the next midnight in California when YouTube's allowance for the day is used up, by `scripts/song-videos/wait_for_youtube_allowance.py`,
and both scripts that upload sleep videos ask it before the upload and before what follows it."""

import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import httplib2

from support import harness

SCRIPT_FOLDER = Path(__file__).resolve().parents[2] / "scripts" / "song-videos"


def _load_script():
    """Give me the script loaded as a module."""

    spec = importlib.util.spec_from_file_location("wait_for_youtube_allowance_under_test", SCRIPT_FOLDER / "wait_for_youtube_allowance.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _wait(answer_list: list[bool], is_refused: bool = False) -> tuple[int, datetime, list[bool]]:
    """Give me the nights the script waited, the moment it came back, and the answers of YouTube it did not ask for. It starts at 8 in the morning in California."""

    script = _load_script()
    clock = [datetime(year=2026, month=12, day=31, hour=8, tzinfo=script.CALIFORNIA)]

    def pass_time(seconds: float) -> None:
        clock[0] += timedelta(seconds=seconds)

    nights = script.wait_for_allowance(is_open=lambda: answer_list.pop(0),
                                       read_clock=lambda: clock[0],
                                       sleep=pass_time,
                                       is_refused=is_refused)

    return nights, clock[0], answer_list


def test_an_open_allowance_holds_nothing() -> None:
    nights, end, _ = _wait(answer_list=[True])

    harness.check(name="the upload goes on at once", is_ok=nights == 0 and end.hour == 8, detail=f"{nights} nights, {end}")


def test_a_used_up_allowance_holds_the_row_until_midnight_in_california_defect() -> None:
    # The defect: a row of 23 uploads stopped for good at the first video after YouTube's allowance was used up, and nobody looked at it before the morning.
    # The fix: the row waits until the allowance opens again, and goes on by itself.
    nights, end, _ = _wait(answer_list=[False, True])

    harness.check(name="it goes on right after midnight", is_ok=nights == 1 and (end.year, end.month, end.day, end.hour, end.minute) == (2027, 1, 1, 0, 3), detail=str(end))


def test_a_refused_upload_waits_without_asking() -> None:
    nights, end, left_list = _wait(answer_list=[True], is_refused=True)

    is_ok = nights == 1 and end.day == 1 and left_list == []
    harness.check(name="it waits for midnight first, then asks", is_ok=is_ok, detail=f"{nights} nights, {end}, {left_list}")


def test_a_waiter_that_did_not_ask_never_says_the_allowance_is_used_up_defect() -> None:
    # The defect: a waiter started with --refused said that the allowance was used up, though nobody had asked YouTube, and uploads were put off by a day.
    # The fix: it says that it was told so and did not ask, and keeps the other words for a refusal it saw itself.
    for is_refused, wanted, other in ((True, "NOT ASKED AGAIN", "USED UP"), (False, "USED UP", "NOT ASKED AGAIN")):
        printed = io.StringIO()
        answer_list = [True] if is_refused else [False, True]
        with contextlib.redirect_stdout(printed):
            _wait(answer_list=answer_list, is_refused=is_refused)
        text = printed.getvalue()
        harness.check(name=f"told {is_refused}: it says {wanted}", is_ok=wanted in text and other not in text, detail=text)


def test_one_answer_among_refusals_is_no_open_allowance_defect() -> None:
    # The defect: YouTube answered one question and refused the next ones for the same reason, so the waiter let an upload go that was then refused.
    # The fix: it asks several times, and one refusal is enough to wait.
    script = _load_script()
    refusal = script.HttpError(resp=httplib2.Response({"status": 403}), content=b'{"error": {"errors": [{"reason": "quotaExceeded"}]}}')
    for name, reply_list, is_open in (("eight answers", [None] * 8, True), ("a refusal after two answers", [None, None, refusal], False)):
        def ask(left_list: list = reply_list) -> None:
            reply = left_list.pop(0)
            if reply is not None:
                raise reply

        harness.check(name=f"{name}: open is {is_open}", is_ok=script.has_answered_each_time(ask=ask) is is_open, detail=str(reply_list))


def _run_step(fault_list: list[str]) -> tuple[int, str, int]:
    """Run a small YouTube step that fails with these faults, one each time, and then works. Give me how it ended, what was printed, and how often somebody waited."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        fault_path, wait_path = folder / "faults.txt", folder / "waits.txt"
        fault_path.write_text(data="".join(f"{fault}\n" for fault in fault_list), encoding="utf-8")
        wait_path.write_text(data="", encoding="utf-8")
        waiter_path, step_path = folder / "waiter.sh", folder / "step.sh"
        waiter_path.write_text(data=f"echo waited >> {wait_path}\n", encoding="utf-8")
        step_path.write_text(data=f"fault=$(head -1 {fault_path}); tail -n +2 {fault_path} > {folder}/left; mv {folder}/left {fault_path}; [ -z \"$fault\" ] && echo \"thumbnail set\" || {{ echo \"$fault\"; exit 1; }}\n", encoding="utf-8")
        run = subprocess.run(args=["bash", str(SCRIPT_FOLDER / "when_youtube_allows.sh"), "bash", str(step_path)],
                             env={**os.environ, "YOUTUBE_WAITER": f"bash {waiter_path}"},
                             capture_output=True,
                             text=True,
                             check=False)
        wait_count = len(wait_path.read_text(encoding="utf-8").splitlines())

    return run.returncode, run.stdout, wait_count


def test_a_refused_thumbnail_is_set_after_midnight_defect() -> None:
    # The defect: a little of the allowance was left, the small questions passed, and the thumbnail behind them was refused: the row ended with "ALL UPLOADED" and
    # the video had no thumbnail and no playlist.
    # The fix: a refused step waits until the allowance opens again and runs once more (when_youtube_allows.sh).
    for fault_list, wanted in (([], (0, "thumbnail set", 0)), (["quotaExceeded"], (0, "thumbnail set", 1)), (["quotaExceeded", "quotaExceeded"], (1, "WARNING", 1)), (["no such video"], (1, "WARNING", 0))):
        code, printed, wait_count = _run_step(fault_list=fault_list)
        is_ok = code == wanted[0] and wanted[1] in printed and wait_count == wanted[2]
        harness.check(name=f"faults {fault_list} end with {wanted[1]}", is_ok=is_ok, detail=f"{code}, {printed}, {wait_count}")


def test_both_sleep_upload_scripts_wait_before_the_upload_and_after_it() -> None:
    for name in ("upload_long_song.sh", "upload_translated_sleep_video.sh"):
        text = (SCRIPT_FOLDER / name).read_text(encoding="utf-8")
        is_before = 0 < text.index("wait_for_allowance") < text.index("youtube_upload.py upload")
        step_list = [line.strip() for line in text.splitlines() if any(step in line for step in ("youtube_upload.py thumbnail", "youtube_upload.py playlist", "song_playlists.py place", "upload_schedule.py refresh"))]
        is_after = len(step_list) == 3 and all(line.startswith('bash "$folder/when_youtube_allows.sh"') for line in step_list)
        harness.check(name=f"{name} waits before the upload and repeats each step after it", is_ok=is_before and is_after, detail=str(step_list))
