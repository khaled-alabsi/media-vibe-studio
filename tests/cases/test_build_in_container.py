"""The script that builds a video in a container on another machine: what it copies there, seen through stand-ins of ssh and rsync."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

import config

SCRIPT = config.PLAYBOOK_ROOT / "scripts" / "build_in_container.sh"
OLDER_VIDEO = "full/video-1.mp4"


def _write_stand_in(folder: Path,
                    name: str,
                    body: str) -> None:
    stand_in = folder / name
    stand_in.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8")
    stand_in.chmod(0o755)


def _find_copied_files(is_older_video_there: bool) -> str:
    """Start the script for the second version of a video, with no other machine; give me the lines of everything it copied."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        tools = folder / "tools"
        tools.mkdir()
        log = folder / "copied.txt"
        log.touch()
        _write_stand_in(folder=tools, name="rsync", body=f'echo "$*" >> "{log}"')
        answer = 0 if is_older_video_there else 1
        # The other machine refuses to build, so the script ends after its copies
        _write_stand_in(folder=tools, name="ssh", body=f'case "$*" in *"test -s"*) exit {answer};; *"docker build"*) exit 9;; esac')
        project = folder / "output" / "cave"
        (project / "flow").mkdir(parents=True)
        (project / "full").mkdir()
        (project / "project.json").write_text(json.dumps({"music": "calm"}), encoding="utf-8")
        (project / "flow" / "version-of.md").write_text(f"{OLDER_VIDEO}\n", encoding="utf-8")
        (project / OLDER_VIDEO).write_bytes(b"a video")
        music = folder / "assets" / "sound" / "music"
        music.mkdir(parents=True)
        (music / "calm.mp3").write_bytes(b"music")
        # The script puts Homebrew's folder first, which holds neither ssh nor rsync where this test runs
        subprocess.run(["bash", str(SCRIPT), "anna@home", "/data", "http://home/v1", "output/cave", "2"],
                       cwd=folder,
                       env={**os.environ, "PATH": f"{tools}:{os.environ['PATH']}"},
                       capture_output=True,
                       check=False)

        return log.read_text(encoding="utf-8")


def test_an_older_video_built_there_is_not_copied_again_defect():
    # Defect: a second version of a video built on the other machine stopped after its copies, since the first version lies there in a
    # folder that belongs to the container. Fix: a finished video that is there already is not copied.
    copied_text = _find_copied_files(is_older_video_there=True)

    harness.check("the project is copied", "output/cave/" in copied_text, copied_text)
    harness.check("the older video stays as it is there", OLDER_VIDEO not in copied_text, copied_text)


def test_an_older_video_built_elsewhere_is_sent_along():
    copied_text = _find_copied_files(is_older_video_there=False)

    harness.check("the older video goes there", OLDER_VIDEO in copied_text, copied_text)
