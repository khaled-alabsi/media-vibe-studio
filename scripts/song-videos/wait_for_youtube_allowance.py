"""Holds a row of uploads while YouTube refuses every request because the day's allowance is used up: it opens again at midnight in California.

Usage, from the program folder, before an upload and before the thumbnail and the playlists that follow it:
  .venv/bin/python scripts/song-videos/wait_for_youtube_allowance.py [--refused]
It asks YouTube a few small questions. When YouTube answers them all, it ends at once with ALLOWANCE OPEN. When the allowance is used up, it waits until the next midnight
in California, asks again, and ends then. With --refused it waits for that midnight without asking: an upload was refused although small questions still pass.
Any other fault of YouTube or of the login ends it with that fault.
"""

import argparse
import sys
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from googleapiclient.errors import HttpError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import youtube_upload  # noqa: E402

CALIFORNIA = ZoneInfo("America/Los_Angeles")
AFTER_MIDNIGHT = timedelta(minutes=3)                  # YouTube's own clock may be a little behind this one
QUESTIONS = 8                                          # each costs one of the day's 10,000 units
LOOK_EVERY = 60                                       # seconds between two looks at the clock: a computer that slept meanwhile still wakes at the right time


def is_allowance_open() -> bool:
    """Tell me whether YouTube still answers today."""

    youtube = youtube_upload.build("youtube", "v3", credentials=youtube_upload.read_credentials())

    return has_answered_each_time(ask=lambda: youtube.channels().list(part="id", mine=True).execute(num_retries=5))


def has_answered_each_time(ask: Callable[[], object]) -> bool:
    """Tell me whether each of several questions was answered: once the allowance is used up, YouTube refuses most of them and still answers one now and then."""

    for _ in range(QUESTIONS):
        try:
            ask()
        except HttpError as error:
            if b"quotaExceeded" not in error.content:
                raise

            return False

    return True


def find_next_opening(now: datetime) -> datetime:
    """Give me the moment at which YouTube's allowance opens again."""

    tomorrow = now.astimezone(CALIFORNIA).date() + timedelta(days=1)

    return datetime(year=tomorrow.year, month=tomorrow.month, day=tomorrow.day, tzinfo=CALIFORNIA) + AFTER_MIDNIGHT


def wait_for_allowance(is_open: Callable[[], bool],
                       read_clock: Callable[[], datetime],
                       sleep: Callable[[float], None],
                       is_refused: bool = False) -> int:
    """Come back when YouTube takes requests again, and give me the number of midnights that took. `is_refused`: an upload was refused, so do not ask first."""

    nights = 0
    while is_refused or not is_open():
        was_told = is_refused
        is_refused = False
        opening = find_next_opening(now=read_clock())
        reason = "TOLD THAT YOUTUBE REFUSED AN UPLOAD, NOT ASKED AGAIN" if was_told else "YOUTUBE'S ALLOWANCE IS USED UP"
        print(f"{reason}: waits until {opening.astimezone():%Y-%m-%d %H:%M}", flush=True)
        while read_clock() < opening:
            sleep(LOOK_EVERY)
        nights += 1

    return nights


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refused", action="store_true", help="wait for the next midnight in California without asking YouTube first")
    options = parser.parse_args()
    wait_for_allowance(is_open=is_allowance_open,
                       read_clock=lambda: datetime.now(tz=CALIFORNIA),
                       sleep=time.sleep,
                       is_refused=options.refused)
    print("ALLOWANCE OPEN", flush=True)


if __name__ == "__main__":
    main()
