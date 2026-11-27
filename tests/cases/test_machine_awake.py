"""A run keeps the Mac awake while it goes. `caffeinate` is faked: no test changes the machine's sleep."""

import os
import shutil

from support import harness

from services import machine_awake_service


class _FakeProcess:
    """What the service starts in place of `caffeinate`: it records whether it was stopped."""

    def __init__(self, arguments: list[str]):
        self.arguments = arguments
        self.is_stopped = False

    def terminate(self) -> None:
        self.is_stopped = True


def test_a_run_holds_the_mac_awake_for_as_long_as_it_goes_defect():
    # Defect: an unattended Mac went into 'Maintenance Sleep' every 15 minutes during a run; the local model froze
    # mid-answer, and every call ended 10 minutes later as "predict stream timed out", six resumes in a row. Fix: a run
    # holds `caffeinate` for its whole length, tied to its own process so a killed run lets the Mac sleep again.
    started = []
    original_starter = machine_awake_service.set_process_starter(lambda arguments: started.append(
        _FakeProcess(arguments)) or started[-1])
    original_which = shutil.which
    try:
        shutil.which = lambda name: "/usr/bin/caffeinate" if name == "caffeinate" else original_which(name)
        with machine_awake_service.keep_awake() as is_held:
            harness.check("the Mac is held awake inside the run", is_held and len(started) == 1, str(started))
            arguments = started[0].arguments
            harness.check("no idle or system sleep, and it ends with the run's own process",
                          arguments[:4] == ["/usr/bin/caffeinate", "-i", "-s", "-m"]
                          and arguments[4:] == ["-w", str(os.getpid())], str(arguments))
            harness.check("still held while the run goes", not started[0].is_stopped)
        harness.check("let go when the run ends", started[0].is_stopped)

        shutil.which = lambda name: None
        with machine_awake_service.keep_awake() as is_held:
            harness.check("a machine with no caffeinate starts nothing", not is_held and len(started) == 1)
    finally:
        shutil.which = original_which
        machine_awake_service.set_process_starter(original_starter)
