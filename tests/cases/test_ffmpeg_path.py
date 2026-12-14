"""A program started from a shell whose search path lacks the folder ffmpeg is installed in still finds ffmpeg."""

import os
import shutil
import tempfile
from pathlib import Path

from support import harness

from utils import ffmpeg_path_utils


def _make_ffmpeg_folder(parent: Path) -> Path:
    """A folder holding stand-in `ffmpeg` and `ffprobe` programs, as Homebrew's folder holds the real ones."""

    folder = parent / "bin"
    folder.mkdir()
    for name in ("ffmpeg", "ffprobe"):
        program = folder / name
        program.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        program.chmod(0o755)

    return folder


def _find_with_folders(search_path: str, folder_list: list[Path]) -> tuple[Path | None, str]:
    """Run the finder with this search path and these install folders, and give back what it found and the path after."""

    old_search_path = os.environ.get("PATH", "")
    old_folder_list = ffmpeg_path_utils.FFMPEG_FOLDER_LIST
    os.environ["PATH"] = search_path
    ffmpeg_path_utils.FFMPEG_FOLDER_LIST = folder_list
    try:
        found_folder = ffmpeg_path_utils.add_ffmpeg_folder_to_search_path()
        search_path_after = os.environ["PATH"]
    finally:
        os.environ["PATH"] = old_search_path
        ffmpeg_path_utils.FFMPEG_FOLDER_LIST = old_folder_list

    return found_folder, search_path_after


def test_a_shell_without_homebrews_folder_still_finds_ffprobe_defect():
    # Defect: a Studio, the watermark tool and the YouTube upload script started from an agent's background shell
    # stopped with "No such file or directory: 'ffprobe'", since Homebrew's folder was not on that shell's search path.
    # Fix: the finder puts the folder that holds ffmpeg and ffprobe on the search path before they are called.
    with tempfile.TemporaryDirectory() as temp_dir:
        empty_folder = Path(temp_dir) / "empty"
        empty_folder.mkdir()
        ffmpeg_folder = _make_ffmpeg_folder(parent=Path(temp_dir))
        found_folder, search_path_after = _find_with_folders(search_path=str(empty_folder),
                                                             folder_list=[ffmpeg_folder])
        found_ffprobe = shutil.which("ffprobe", path=search_path_after)
        harness.check("the install folder is found", found_folder == ffmpeg_folder, str(found_folder))
        harness.check("ffprobe is on the search path after",
                      found_ffprobe == str(ffmpeg_folder / "ffprobe"),
                      str(found_ffprobe))


def test_ffmpeg_already_on_the_search_path_leaves_the_path_as_it_was():
    with tempfile.TemporaryDirectory() as temp_dir:
        ffmpeg_folder = _make_ffmpeg_folder(parent=Path(temp_dir))
        found_folder, search_path_after = _find_with_folders(search_path=str(ffmpeg_folder), folder_list=[])
        harness.check("the folder on the path is given", found_folder == ffmpeg_folder, str(found_folder))
        harness.check("the path is unchanged", search_path_after == str(ffmpeg_folder), search_path_after)


def test_no_ffmpeg_anywhere_gives_nothing_and_leaves_the_path_as_it_was():
    with tempfile.TemporaryDirectory() as temp_dir:
        found_folder, search_path_after = _find_with_folders(search_path=temp_dir,
                                                             folder_list=[Path(temp_dir) / "missing"])
        harness.check("nothing is found", found_folder is None, str(found_folder))
        harness.check("the path is unchanged", search_path_after == temp_dir, search_path_after)
