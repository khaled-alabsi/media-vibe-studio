"""Each filmed dance of a list is cut out, and the job says plainly when one of them went wrong."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "cut_out_filmed_dances.sh"
GOOD_STEP = 'echo "$(basename "$0") $2" >> "$CALLS"; echo DONE'
FAILING_STEP = 'echo "$(basename "$0") $2" >> "$CALLS"; echo "STOPPED: the PC made no frames"; exit 1'
PLENTY_OF_DISK = "5000"


def _write_program(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def _cut_out_one_dance(frames_step: str = GOOD_STEP,
                       free_megabytes: str = PLENTY_OF_DISK) -> tuple[str, list[str]]:
    """Give what the job prints for one dance and the steps it ran; `free_megabytes` holds the disk's free space at each reading."""

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        steps = root / "scripts" / "song-videos"
        steps.mkdir(parents=True)
        shutil.copy(src=SCRIPT_PATH, dst=steps / SCRIPT_PATH.name)
        _write_program(path=steps / "pause_drawing.sh", body="exit 0")
        _write_program(path=steps / "add_between_frames.sh", body=frames_step)
        _write_program(path=steps / "cut_out_dancer.sh", body=GOOD_STEP)

        # The disk answers the next number at each reading and stays at the last one; nobody waits in a test
        (root / "disk").write_text("\n".join(free_megabytes.split()) + "\n", encoding="utf-8")
        _write_program(path=root / "bin" / "df",
                       body=f'free=$(head -1 "{root}/disk"); [ "$(grep -c "" "{root}/disk")" -lt 2 ] || '
                            f'{{ tail -n +2 "{root}/disk" > "{root}/rest"; mv "{root}/rest" "{root}/disk"; }}\n'
                            'echo "Filesystem 1M-blocks Used Available Capacity Mounted"; echo "/dev/disk1 9000 1 $free 99% /"')
        _write_program(path=root / "bin" / "sleep", body=f'echo "sleep $1" >> "{root}/calls"')

        filmed = root / "temp" / "filming" / "filmed-scenes.txt"
        filmed.parent.mkdir(parents=True)
        filmed.write_text("small-film her-turn\n", encoding="utf-8")
        film = root / "internal" / "works" / "song-visualizer" / "sport-style" / "small-film.json"
        film.parent.mkdir(parents=True)
        film.write_text(json.dumps({"ref_dir": str(root), "scenes": [{"id": "her-turn", "size": "576x1024"}]}), encoding="utf-8")
        calls = root / "calls"
        calls.touch()

        environment = {**os.environ, "PATH": f"{root}/bin:{os.environ['PATH']}", "CALLS": str(calls)}
        answer = subprocess.run(args=["bash", str(steps / SCRIPT_PATH.name), "small-film", "her-turn"],
                                env=environment,
                                capture_output=True,
                                text=True,
                                timeout=60,
                                check=False)

        return answer.stdout, calls.read_text(encoding="utf-8").splitlines()


def test_a_filmed_dance_gets_its_frames_and_its_masks():
    printed, calls = _cut_out_one_dance()
    harness.check("both steps ran in order", calls == ["add_between_frames.sh her-turn", "cut_out_dancer.sh her-turn"], calls)
    harness.check("the dance is ready", "\nREADY her-turn " in printed, printed)
    harness.check("nothing failed", "FAILED" not in printed, printed)


def test_a_dance_without_its_frames_in_between_was_called_ready_defect():
    # Defect: the disk was full, no frames in between were drawn, and the job still cut the dance out and printed READY for it.
    # Fix: the job prints FAILED with the step's name, leaves the masks out, and goes on with the next dance.
    printed, calls = _cut_out_one_dance(frames_step=FAILING_STEP)
    harness.check("no masks of a clip without its frames", calls == ["add_between_frames.sh her-turn"], calls)
    harness.check("the dance is called failed", "\nFAILED her-turn " in printed, printed)
    harness.check("the dance is not called ready", "READY her-turn" not in printed, printed)


def test_a_dance_was_cut_out_onto_a_full_disk_defect():
    # Defect: with under 200 MB free the clip's copy and its masks could not be written, and the step broke in its middle.
    # Fix: the job waits, says so once, and begins when there is room again.
    printed, calls = _cut_out_one_dance(free_megabytes="120 130 900")
    harness.check("it waited twice before the first step", calls[:3] == ["sleep 60", "sleep 60", "add_between_frames.sh her-turn"], calls)
    harness.check("it says once why it waits", printed.count("waits for free disk") == 1, printed)
    harness.check("the dance is ready afterwards", "\nREADY her-turn " in printed, printed)
