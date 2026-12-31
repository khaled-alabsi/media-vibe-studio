"""Many files go to the PC in one connection, only the changed ones, and a lost connection does not throw the work away."""

import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "send_changed_files.sh"
# Stands in for the PC: the folder $FAR is its disk, and the calls whose number is named in $BROKEN lose their connection.
FAKE_SSH = """#!/bin/bash
calls=$(($(cat "$FAR.calls" 2>/dev/null || echo 0) + 1)); echo "$calls" > "$FAR.calls"
case " $BROKEN " in *" $calls "*) cat > /dev/null; exit 255 ;; esac
cd "$FAR" || exit 1
case "${!#}" in
  powershell*) while IFS= read -r file; do [ -f "$file" ] && shasum "$file" | tr -s ' '; done; echo END ;;
  tar*) tar -xf - ;;
esac
"""


def _send_files(folder: Path,
                broken_calls: str = "") -> subprocess.CompletedProcess:
    """Send the two files of the folder to the stand-in for the PC."""

    environment = {**os.environ, "PATH": f"{folder / 'bin'}:{os.environ['PATH']}", "FAR": str(folder / "far"), "BROKEN": broken_calls, "SEND_PAUSE_S": "0", "SEND_TRIES": "4"}
    command = f'set -u; source "{SCRIPT}"; send_changed_files "C:\\far" kit/one.js scene.js'

    return subprocess.run(["/bin/bash", "-c", command], cwd=folder / "near", env=environment, capture_output=True, text=True, check=False)


def _lay_folders(folder: Path) -> None:
    """Lay two files here, and the older copy of one of them on the stand-in for the PC."""

    for name in ("near/kit", "far/kit", "bin"):
        (folder / name).mkdir(parents=True)
    (folder / "near" / "kit" / "one.js").write_text("same", encoding="utf-8")
    (folder / "far" / "kit" / "one.js").write_text("same", encoding="utf-8")
    (folder / "near" / "scene.js").write_text("new", encoding="utf-8")
    (folder / "far" / "scene.js").write_text("old", encoding="utf-8")
    ssh = folder / "bin" / "ssh"
    ssh.write_text(FAKE_SSH, encoding="utf-8")
    ssh.chmod(0o755)


def test_only_the_changed_file_is_sent():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _lay_folders(folder=folder)
        answer = _send_files(folder=folder)
        there = (folder / "far" / "scene.js").read_text(encoding="utf-8")
    harness.check("it ends well", answer.returncode == 0, answer.stdout + answer.stderr)
    harness.check("one of two was sent", "sends 1 of 2 files" in answer.stdout and "2 files equal on the PC, 1 sent" in answer.stdout, answer.stdout)
    harness.check("the PC has the new file", there == "new", there)


def test_a_lost_connection_is_tried_again_defect():
    # What was wrong: 300 files went one by one, one lost connection after 20 minutes ended the job, and the next start sent all of them again.
    # What the fix changed: it asks for the hashes again and sends what is still missing.
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _lay_folders(folder=folder)
        answer = _send_files(folder=folder, broken_calls="1 3")
        there = (folder / "far" / "scene.js").read_text(encoding="utf-8")
    harness.check("it ends well", answer.returncode == 0, answer.stdout + answer.stderr)
    harness.check("the PC has the new file", there == "new", there)


def test_a_pc_that_never_answers_is_a_failure():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _lay_folders(folder=folder)
        answer = _send_files(folder=folder, broken_calls="1 2 3 4 5 6 7 8")
    harness.check("it fails", answer.returncode == 1, str(answer.returncode))
    harness.check("it does not say the files are equal", "files equal" not in answer.stdout, answer.stdout)
