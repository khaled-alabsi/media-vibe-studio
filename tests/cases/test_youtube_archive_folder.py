"""Every uploaded video is copied into a folder of its own on the video drive, also when two videos carry the same title."""

import importlib.util
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_under_test", SCRIPTS_DIR / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def test_two_videos_with_one_title_and_day_get_two_folders_defect():
    # Defect: one film went up on two channels under one title; the second copy's metadata.json replaced the first one's.
    # Fix: the folder's name ends with the video's YouTube id.
    upload_script = _load_upload_script()
    name_list = [upload_script.build_archive_folder_name(video_id=video_id,
                                                         title="Who was he? The life",
                                                         published_at="2026-12-12T18:30:00Z") for video_id in ("abc_1", "xyz-2")]
    expected_list = ["2026-12-12-who-was-he-the-life-abc_1", "2026-12-12-who-was-he-the-life-xyz-2"]
    harness.check("each video has its own folder", name_list == expected_list, str(name_list))


def test_a_long_title_keeps_the_whole_youtube_id():
    upload_script = _load_upload_script()
    folder_name = upload_script.build_archive_folder_name(video_id="5FU7bOhPdek",
                                                          title="Sam Neill: the life behind Doctor Alan Grant " * 4,
                                                          published_at="2026-12-12T18:30:00Z")
    harness.check("the name ends with the whole YouTube id", folder_name.endswith("-5FU7bOhPdek"), folder_name)
    harness.check("the name stays short enough for a drive", len(folder_name) <= 110, str(len(folder_name)))


def test_an_arabic_title_still_gives_a_name():
    upload_script = _load_upload_script()
    folder_name = upload_script.build_archive_folder_name(video_id="5FU7bOhPdek", title="من هو", published_at="2026-12-12T18:30:00Z")
    harness.check("the day and the id are enough", folder_name == "2026-12-12-5FU7bOhPdek", folder_name)
