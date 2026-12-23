"""Feature: a finished video uploaded to YouTube from the studio. The check step runs the upload script with no
YT_CHECKED and gives back what it prints; the upload step runs it with YT_CHECKED=yes and keeps the link it prints; the
title, the tags and the publish time are refused by name before the script runs. The upload script is a stand-in here."""

import time

import pytest

import youtube_upload_job_service
from studio_errors import StudioRequestError

STAND_IN_SCRIPT = """import os, sys
if os.environ.get("YT_CHECKED") != "yes":
    raise SystemExit("TITLE\\n" + sys.argv[3] + "\\nTAGS " + os.environ["YT_TAGS"] + "\\nSTYLE " + os.environ["YT_STYLE"] + "\\nDESCRIPTION\\n" + open(sys.argv[4]).read())
print("uploaded 100 %")
print("https://www.youtube.com/watch?v=abc123_-X")
"""


@pytest.fixture
def stand_in_script(tmp_path, monkeypatch):
    script = tmp_path / "youtube_upload.py"
    script.write_text(STAND_IN_SCRIPT, encoding="utf-8")
    monkeypatch.setattr(youtube_upload_job_service, "UPLOAD_SCRIPT", script)
    youtube_upload_job_service.JOB_DICT.clear()

    return script


def _upload(tmp_path,
            is_checked: bool,
            tags: str = "Chuck Norris, martial arts",
            publish_at: str = "2026-12-10T21:00:00Z") -> dict:
    project_dir = tmp_path / "who-is-chuck-norris"

    return youtube_upload_job_service.upload_video(project_dir=project_dir, video=tmp_path / "video-1.mp4",
                                                   title="Who is Chuck Norris?", description="- Narrator voice: VelvetVoice",
                                                   tags=tags, publish_at=publish_at, is_checked=is_checked)


def test_the_check_shows_the_title_tags_and_description_and_sends_nothing(tmp_path, stand_in_script):
    answer = _upload(tmp_path=tmp_path, is_checked=False)

    assert answer["status"] == "checked"
    assert "Who is Chuck Norris?" in answer["text"] and "TAGS Chuck Norris, martial arts" in answer["text"]
    assert "- Narrator voice: VelvetVoice" in answer["text"]
    assert youtube_upload_job_service.read_upload(folder_name="who-is-chuck-norris")["status"] == "idle"


def test_the_upload_script_gets_the_style_of_the_project(tmp_path, stand_in_script):
    assert "STYLE other" in _upload(tmp_path=tmp_path, is_checked=False)["text"]

    project_file = tmp_path / "who-is-chuck-norris" / "project.json"
    project_file.write_text('{"videoStyle": "who-is-actor"}', encoding="utf-8")

    assert "STYLE who-is-actor" in _upload(tmp_path=tmp_path, is_checked=False)["text"]


def test_the_upload_keeps_the_link_the_script_prints(tmp_path, stand_in_script):
    _upload(tmp_path=tmp_path, is_checked=True)
    for _ in range(200):
        job = youtube_upload_job_service.read_upload(folder_name="who-is-chuck-norris")
        if job["status"] != "running":
            break
        time.sleep(0.05)

    assert job == {"status": "done", "link": "https://www.youtube.com/watch?v=abc123_-X",
                   "message": "https://www.youtube.com/watch?v=abc123_-X"}


@pytest.mark.parametrize(("tags", "publish_at", "words"), [("", "", "search words"),
                                                          ("Norris", "tomorrow at nine", "not a time in UTC")])
def test_no_tags_or_a_wrong_publish_time_is_refused_before_the_script_runs(tmp_path, stand_in_script, tags, publish_at, words):
    with pytest.raises(StudioRequestError, match=words):
        _upload(tmp_path=tmp_path, is_checked=True, tags=tags, publish_at=publish_at)
