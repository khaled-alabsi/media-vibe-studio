"""Ending a job's child process with every program it started (FFmpeg, the browser, ssh): the full video and the music video's
jobs each start the program in a group of its own, so one stop reaches all of them."""

from __future__ import annotations

import os
import signal
import subprocess
import threading

__all__ = ["schedule_kill", "end_programs"]


def end_programs(process_group: int,
                 signal_number: int) -> None:
    """Send the signal to every program of the process group, the first of which is `process_group`."""

    if not hasattr(os, "killpg"):      # Windows has no process groups: end the program and every program it started
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process_group)], check=False, capture_output=True)
        return
    try:
        os.killpg(process_group, signal_number)
    except ProcessLookupError:          # every program of the group has already ended
        pass


def schedule_kill(process_group: int,
                  grace_seconds: float) -> threading.Timer:
    """Ask every program of the group to end now, and start the timer that kills the ones still running after
    `grace_seconds`; give me the started timer, which the caller cancels when the programs have ended."""

    end_programs(process_group=process_group, signal_number=signal.SIGTERM)
    kill_timer = threading.Timer(grace_seconds, end_programs, args=(process_group, signal.SIGKILL))
    kill_timer.daemon = True
    kill_timer.start()

    return kill_timer
