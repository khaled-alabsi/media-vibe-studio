"""A video already on YouTube can be moved to another publish day without uploading it again."""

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


def test_a_scheduled_video_cannot_be_moved_to_another_day_defect():
    # Defect: two videos of one channel were scheduled for the same hour and the upload script had no command to move
    # one of them; the only way was to upload it again.
    # Fix: `privacy <id> private <time>` keeps the video private and sets the time YouTube makes it public.
    upload_script = _load_upload_script()
    old_status = {"privacyStatus": "private", "publishAt": "2027-01-11T00:00:00Z", "selfDeclaredMadeForKids": False}
    new_status = upload_script.build_privacy_status(status=old_status,
                                                    privacy="private",
                                                    publish_at="2027-01-12T00:00:00Z")
    expected_status = {"privacyStatus": "private", "publishAt": "2027-01-12T00:00:00Z", "selfDeclaredMadeForKids": False}
    harness.check("the video keeps its other fields and gets the new time", new_status == expected_status, str(new_status))


def test_a_privacy_change_with_no_time_keeps_the_status_fields():
    upload_script = _load_upload_script()
    old_status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False}
    new_status = upload_script.build_privacy_status(status=old_status, privacy="unlisted")
    expected_status = {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False}
    harness.check("only the privacy changes", new_status == expected_status, str(new_status))
    harness.check("the given status is not changed", old_status == {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
                  str(old_status))
