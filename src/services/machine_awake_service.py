"""Keep the Mac awake while a run goes: macOS put an unattended Mac into its 'Maintenance Sleep' every 15 minutes,
froze the local model mid-answer, and every call ended 10 minutes later as 'predict stream timed out'."""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager

__all__ = ["keep_awake", "set_process_starter"]

# -i: no idle sleep, -s: no system sleep on mains power, -m: no disk sleep; -w: end when the run's process ends, also
# when it is killed and never reaches its own cleanup
CAFFEINATE_FLAGS = ["-i", "-s", "-m"]


def _start_process(arguments: list[str]) -> subprocess.Popen:
    return subprocess.Popen(arguments, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


_process_starter: Callable[[list[str]], subprocess.Popen] = _start_process


def set_process_starter(starter: Callable[[list[str]], subprocess.Popen]) -> Callable[[list[str]], subprocess.Popen]:
    """Start the awake process through `starter(arguments)` from now on (a test's fake); give me the one it replaces."""

    global _process_starter
    replaced = _process_starter
    _process_starter = starter

    return replaced


@contextmanager
def keep_awake() -> Iterator[bool]:
    """Keep this Mac from sleeping while the block runs; give me True when it is held, False on a machine with no
    `caffeinate` (another system's sleep is left as it is)."""

    caffeinate_path = shutil.which("caffeinate")
    if caffeinate_path is None:
        yield False
        return
    process = _process_starter([caffeinate_path, *CAFFEINATE_FLAGS, "-w", str(os.getpid())])
    try:
        yield True
    finally:
        process.terminate()
