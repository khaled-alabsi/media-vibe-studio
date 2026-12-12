"""Every uploaded video is copied into a Nextcloud folder of its own, also when two videos carry the same title."""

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
    folder_list = [upload_script.build_archive_folder(video_id=video_id,
                                                      title="Who was he? The life",
                                                      published_at="2026-12-12T18:30:00Z") for video_id in ("abc_1", "xyz-2")]
    expected_list = ["media archive/youtube/2026-12-12-who-was-he-the-life-abc_1",
                     "media archive/youtube/2026-12-12-who-was-he-the-life-xyz-2"]
    harness.check("each video has its own folder", folder_list == expected_list, str(folder_list))
