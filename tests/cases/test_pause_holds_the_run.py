"""A pause written into the run's `control.json` holds the run between items and between attempts until it is cleared.

The work node once read the signal and acted only on `drain`, so a pause from the web page or from a watcher was
ignored and the next item started anyway.
"""

import tempfile
from pathlib import Path

from support import harness

from services import control_signal_service

RUN_COMMAND = Path(__file__).resolve().parents[2] / "src" / "cli" / "run_command.py"


def test_a_pause_is_waited_out_and_the_next_signal_returned():
    run_dir = Path(tempfile.mkdtemp())
    control_signal_service.request(run_dir, control_signal_service.PAUSE)
    waits = []

    def _clear_on_wait(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == 2:
            control_signal_service.clear(run_dir)

    previous_sleep = control_signal_service.time.sleep
    control_signal_service.time.sleep = _clear_on_wait
    try:
        signal = control_signal_service.check(run_dir)
    finally:
        control_signal_service.time.sleep = previous_sleep
    harness.check("the run waited while the pause stood, and went on once it was cleared",
                  len(waits) == 2 and signal is None, f"waits={waits} signal={signal}")


def test_the_run_s_control_check_is_the_one_that_waits_out_a_pause():
    source = RUN_COMMAND.read_text(encoding="utf-8")
    harness.check("run_command hands the nodes control_signal_service.check, never a bare read of the signal",
                  "control_check=lambda: control_signal_service.check(run_dir" in source
                  and "control_check=lambda: control_signal_service.read_signal" not in source)
