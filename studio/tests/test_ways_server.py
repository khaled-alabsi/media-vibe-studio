"""Features: the server's calls for way A (export for the agent) and way B (fast preview), and the video's byte ranges."""

import io
import json
import urllib.error
import urllib.request
import zipfile

import pytest

import pre_video_service
import preview_video_service
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers


@pytest.fixture(autouse=True)
def _no_old_jobs():
    preview_video_service.JOB_DICT.clear()
    preview_video_service.THREAD_DICT.clear()
    pre_video_service.JOB_DICT.clear()
    pre_video_service.THREAD_DICT.clear()


def _make_project(server_url, cookie) -> str:
    status, project = _call(url=f"{server_url}/api/projects", method="POST",
                            body={"name": "Visits by city", "kind": "short"}, cookie=cookie)
    assert status == 201

    return project["folder"]


def _get(url: str,
         cookie: str,
         header_dict: dict | None = None):
    request = urllib.request.Request(url=url, headers={"Cookie": cookie, **(header_dict or {})})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), error.read()


def test_the_export_call_writes_the_request_folder_and_the_zip_downloads(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    status, result = _call(url=f"{server_url}/api/projects/{folder}/export", method="POST", body={}, cookie=cookie)
    zip_status, header_dict, payload = _get(url=f"{server_url}/api/projects/{folder}/export/download", cookie=cookie)

    assert status == 200 and result["files"] == ["request.md", "studio-project.json"]
    assert result["sceneCount"] == 1 and result["command"].startswith("mvs run --request ")
    assert zip_status == 200 and "attachment" in header_dict["Content-Disposition"]
    assert f"{folder}/request.md" in zipfile.ZipFile(io.BytesIO(payload)).namelist()


def test_another_users_project_is_not_exported_or_previewed(server_url):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    export_status, _ = _call(url=f"{server_url}/api/projects/{folder}/export", method="POST", body={}, cookie=sara_cookie)
    preview_status, _ = _call(url=f"{server_url}/api/projects/{folder}/preview-video", method="POST", body={},
                              cookie=sara_cookie)

    assert (export_status, preview_status) == (403, 403)


def test_the_preview_call_runs_in_the_background_and_its_video_answers_byte_ranges(server_url, monkeypatch):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    video_bytes = bytes(range(256)) * 4                                   # 1024 bytes

    def fake_make_preview(project, projects_dir, report, video_name="preview.mp4", draft_engine="kokoro"):
        report("draw", 1, 1, "Drew scene 1 of 1")
        video = projects_dir / project["folder"] / "preview" / video_name
        video.parent.mkdir(parents=True, exist_ok=True)
        video.write_bytes(video_bytes)

        return {"videoSeconds": 10.0, "workSeconds": 5.0, "workPerVideoSecond": 0.5}

    monkeypatch.setattr(preview_video_service, "make_preview", fake_make_preview)

    start_status, started = _call(url=f"{server_url}/api/projects/{folder}/preview-video", method="POST", body={},
                                  cookie=cookie)
    preview_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/preview-video", cookie=cookie)
    file_url = f"{server_url}/api/projects/{folder}/preview-video/file"
    whole_status, whole_header, whole = _get(url=file_url, cookie=cookie)
    part_status, part_header, part = _get(url=file_url, cookie=cookie, header_dict={"Range": "bytes=100-199"})
    tail_status, _, tail = _get(url=file_url, cookie=cookie, header_dict={"Range": "bytes=-24"})
    beyond_status, _, _ = _get(url=file_url, cookie=cookie, header_dict={"Range": "bytes=5000-"})

    assert start_status == 200 and started["status"] == "running" and started["total"] == 1
    assert job["status"] == "done" and job["workPerVideoSecond"] == 0.5
    assert (whole_status, whole) == (200, video_bytes) and whole_header["Accept-Ranges"] == "bytes"
    assert (part_status, part) == (206, video_bytes[100:200]) and part_header["Content-Range"] == "bytes 100-199/1024"
    assert (tail_status, tail) == (206, video_bytes[-24:])
    assert beyond_status == 416


def _fake_build_pre_video(project_dir,
                          limit_seconds) -> object:
    """A pre-video page of one scene with one line of 2.5 s, written with no voice; the limit it was asked for is kept."""

    out_dir = project_dir / "pre-video"
    out_dir.mkdir(parents=True, exist_ok=True)
    data = {"title": "x", "limitSeconds": limit_seconds,
            "scenes": [{"id": "s1", "lines": [{"words": "one", "seconds": 2.5, "audio": "a.mp3", "pictures": []}]}]}
    (out_dir / "data.json").write_text(json.dumps(data), encoding="utf-8")
    (out_dir / "index.html").write_text("<!DOCTYPE html>", encoding="utf-8")

    return out_dir / "index.html"


def _fake_write_pre_video_mp4(out_dir,
                              resolution) -> object:
    """The pre-video's MP4 without ffmpeg."""

    target = out_dir / "pre-video.mp4"
    target.write_bytes(b"pre-video bytes")

    return target


def test_the_pre_video_call_runs_in_the_background_and_hands_out_its_mp4(server_url, monkeypatch):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    monkeypatch.setattr(pre_video_service, "build_pre_video", _fake_build_pre_video)
    monkeypatch.setattr(pre_video_service, "write_pre_video_mp4", _fake_write_pre_video_mp4)
    file_url = f"{server_url}/api/projects/{folder}/pre-video/file"

    no_file_status, _, _ = _get(url=file_url, cookie=cookie)
    start_status, started = _call(url=f"{server_url}/api/projects/{folder}/pre-video", method="POST", body={},
                                  cookie=cookie)
    pre_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/pre-video", cookie=cookie)
    file_status, _, payload = _get(url=file_url, cookie=cookie)
    sara_status, _ = _call(url=f"{server_url}/api/projects/{folder}/pre-video", method="POST", body={},
                           cookie=_log_in(server_url=server_url, user_name="sara"))

    assert no_file_status == 400
    assert start_status == 200 and started["status"] == "running"
    assert job["status"] == "done" and job["lineCount"] == 1 and job["seconds"] == 2.5, job
    assert (file_status, payload) == (200, b"pre-video bytes")
    assert sara_status == 403                                 # another user's project is not spoken


def test_the_preview_call_takes_the_draft_voice_and_refuses_one_the_studio_does_not_know(server_url, monkeypatch):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    draft_engine_list = []

    def fake_make_preview(project, projects_dir, report, video_name="preview.mp4", draft_engine="kokoro"):
        draft_engine_list.append(draft_engine)

        return {"videoSeconds": 1.0, "workSeconds": 1.0, "workPerVideoSecond": 1.0}

    monkeypatch.setattr(preview_video_service, "make_preview", fake_make_preview)
    url = f"{server_url}/api/projects/{folder}/preview-video"

    for body in ({}, {"draftVoice": "velvet"}, {"draftVoice": "kokoro"}):
        status, _ = _call(url=url, method="POST", body=body, cookie=cookie)
        preview_video_service.wait_for_job(project_folder=folder)
        assert status == 200
    unknown_status, unknown = _call(url=url, method="POST", body={"draftVoice": "piper"}, cookie=cookie)

    assert draft_engine_list == ["velvet", "velvet", "kokoro"]        # an English project drafts in Velvet's Jane by default
    assert unknown_status == 400 and "Kokoro or VelvetVoice" in unknown["error"]


def test_a_failed_preview_says_why_and_a_project_with_no_preview_has_no_file(server_url, monkeypatch):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    no_file_status, _ = _call(url=f"{server_url}/api/projects/{folder}/preview-video/file", cookie=cookie)

    def broken(project, projects_dir, report, video_name="preview.mp4", draft_engine="kokoro"):
        raise RuntimeError("the voice is missing")

    monkeypatch.setattr(preview_video_service, "make_preview", broken)
    _call(url=f"{server_url}/api/projects/{folder}/preview-video", method="POST", body={}, cookie=cookie)
    preview_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/preview-video", cookie=cookie)

    assert no_file_status == 400
    assert job["status"] == "failed" and job["message"] == "the voice is missing"
