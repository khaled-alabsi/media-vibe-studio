"""The upload script says whether YouTube blocks a video, so a claimed song is seen before the video's public day."""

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


def _build_video(upload_status: str,
                 restriction: dict | None = None,
                 reason: str = "") -> dict:
    """Give me a video as YouTube answers it."""

    status = {"uploadStatus": upload_status}
    if reason:
        status["rejectionReason"] = reason
    content_details = {}
    if restriction is not None:
        content_details["regionRestriction"] = restriction

    return {"status": status, "contentDetails": content_details}


def test_a_video_blocked_for_a_claimed_song_was_called_uploaded_defect():
    # Defect: a video with an old record a company claims was blocked in every country, and the upload script only said
    # that it was up; the owner learned of the block from YouTube's mail.
    # Fix: `blocked <id>` reads the countries YouTube blocks the video in.
    upload_script = _load_upload_script()
    answer = upload_script.describe_block(video=_build_video(upload_status="processed", restriction={"blocked": ["DE", "US", "EG"]}))
    harness.check("the number of blocked countries is said", answer == "BLOCKED in 3 countries", answer)


def test_a_video_allowed_in_some_countries_only_is_said_to_be_blocked_elsewhere():
    upload_script = _load_upload_script()
    answer = upload_script.describe_block(video=_build_video(upload_status="processed", restriction={"allowed": ["US"]}))
    harness.check("the rest of the world counts as blocked", answer == "BLOCKED everywhere but in 1 countries", answer)


def test_a_song_goes_to_youtube_as_a_black_video_of_its_own_length():
    upload_script = _load_upload_script()
    command = upload_script.build_sound_test_command(sound=Path("aria.mp3"), video=Path("test.mp4"))
    harness.check("the song's own sound is in it", "aria.mp3" in command and command[command.index("aria.mp3") - 1] == "-i", str(command))
    harness.check("the video ends with the song", "-shortest" in command and command[-1] == "test.mp4", str(command))


def test_a_video_youtube_still_reads_is_not_called_free():
    upload_script = _load_upload_script()
    answer = upload_script.describe_block(video=_build_video(upload_status="uploaded"))
    harness.check("no early all-clear is given", answer.startswith("not checked yet"), answer)


def test_a_rejected_and_a_free_video_are_told_apart():
    upload_script = _load_upload_script()
    rejected = upload_script.describe_block(video=_build_video(upload_status="rejected", reason="copyright"))
    free = upload_script.describe_block(video=_build_video(upload_status="processed"))
    harness.check("the reason of a rejection is said", rejected == "REJECTED: copyright", rejected)
    harness.check("a video with no restriction is not blocked", free == "not blocked", free)
