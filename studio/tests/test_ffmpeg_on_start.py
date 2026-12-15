"""Feature: the Studio finds ffmpeg when it starts. A Studio started from a shell whose search path lacks the folder ffmpeg is
installed in puts that folder on its search path before anything else, so every build can call ffmpeg and ffprobe."""

import shutil
from pathlib import Path

import pytest

import studio_server
from utils import ffmpeg_path_utils


def test_a_studio_started_without_homebrews_folder_on_its_path_still_finds_ffprobe_defect(tmp_path, monkeypatch):
    # Defect: a Studio started from an agent's background shell stopped every build at its first step with "No such file or
    # directory: 'ffmpeg'", since Homebrew's folder was not on that shell's search path. Fix: the Studio's start puts the
    # folder that holds ffmpeg on the search path before it reads its settings.
    ffmpeg_folder = tmp_path / "bin"
    ffmpeg_folder.mkdir()
    for name in ("ffmpeg", "ffprobe"):
        (ffmpeg_folder / name).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (ffmpeg_folder / name).chmod(0o755)
    empty_folder = tmp_path / "empty"
    empty_folder.mkdir()
    monkeypatch.setenv("PATH", str(empty_folder))
    monkeypatch.setattr(ffmpeg_path_utils, "FFMPEG_FOLDER_LIST", [ffmpeg_folder])
    found = {}

    def read_settings_and_stop(argument_list, environment):
        found["ffprobe"] = shutil.which("ffprobe")
        raise SystemExit(0)

    monkeypatch.setattr(studio_server, "read_settings", read_settings_and_stop)
    with pytest.raises(SystemExit):
        studio_server.main()

    assert found["ffprobe"] == str(Path(ffmpeg_folder) / "ffprobe")
