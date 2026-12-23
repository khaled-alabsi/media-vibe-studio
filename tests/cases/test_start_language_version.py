"""A sample made again in another language knows which finished video it is a new version of."""

import importlib.util
import tempfile
import time
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_script_module():
    """Give me the language-version script loaded fresh."""

    spec = importlib.util.spec_from_file_location("start_language_version_under_test", SCRIPTS_DIR / "start_language_version.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def test_a_new_language_project_names_the_finished_video_it_is_a_version_of_defect():
    # The defect: a project made again in Arabic had no `flow/` files, and the build refused it at its first step for
    # the steps that left no file. The fix: the script writes `flow/version-of.md`, the sample's newest finished video.
    script_module = _load_script_module()
    with tempfile.TemporaryDirectory() as folder_name:
        projects_dir = Path(folder_name)
        (projects_dir / "the-sample" / "full").mkdir(parents=True)
        (projects_dir / "the-new-project").mkdir()
        older_video = projects_dir / "the-sample" / "full" / "video-1.mp4"
        newer_video = projects_dir / "the-sample" / "full" / "video-2.mp4"
        older_video.write_bytes(b"film")
        time.sleep(0.05)                                          # the newer file is written later, so its time is later
        newer_video.write_bytes(b"film")

        written_text = script_module.write_version_of_file(projects_dir=projects_dir, sample_folder="the-sample",
                                                           project_folder="the-new-project")
        file_text = (projects_dir / "the-new-project" / "flow" / "version-of.md").read_text(encoding="utf-8")

    harness.check("the file names the newest finished video, seen from the new project",
                  file_text == "../the-sample/full/video-2.mp4\n" and written_text == "../the-sample/full/video-2.mp4",
                  file_text)


def test_a_new_language_project_names_the_build_and_not_its_watermarked_copy_defect():
    # The defect: two Arabic projects named the copy with a watermark (`video-1-text-watermark.mp4`), the newest file of the
    # folder. The fix: the script looks only at the builds themselves, `video-N.mp4`.
    script_module = _load_script_module()
    with tempfile.TemporaryDirectory() as folder_name:
        projects_dir = Path(folder_name)
        (projects_dir / "the-sample" / "full").mkdir(parents=True)
        (projects_dir / "the-new-project").mkdir()
        for file_name in ("video-9.mp4", "video-10.mp4", "video-10-watermark.mp4", "video-10-text-watermark.mp4"):
            (projects_dir / "the-sample" / "full" / file_name).write_bytes(b"film")

        written_text = script_module.write_version_of_file(projects_dir=projects_dir, sample_folder="the-sample",
                                                           project_folder="the-new-project")

    harness.check("the file names the newest build and no copy of it", written_text == "../the-sample/full/video-10.mp4", written_text)


def test_a_sample_with_no_finished_video_writes_no_version_file():
    script_module = _load_script_module()
    with tempfile.TemporaryDirectory() as folder_name:
        projects_dir = Path(folder_name)
        (projects_dir / "the-sample").mkdir()
        (projects_dir / "the-new-project").mkdir()

        written_text = script_module.write_version_of_file(projects_dir=projects_dir, sample_folder="the-sample",
                                                           project_folder="the-new-project")
        is_file_there = (projects_dir / "the-new-project" / "flow" / "version-of.md").exists()

    harness.check("nothing is written and the answer is empty", written_text == "" and not is_file_there, written_text)
