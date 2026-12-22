"""The page's way to take in a game recording: `POST /api/projects/<folder>/recording-import` starts it in the background (the recording's
folder or name, or the recorder's own folder when none is named), `GET` says how far it is and, when it is done, what was kept: the
second the game ends, the words and the files in the project's media folder. The speech-to-text server is a stand-in; the picture
and the sounds are small real files cut by FFmpeg."""

import json
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile

import recording_import_job_service                            # its import puts the program's `src/` on the path
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers
from test_ways_server import _make_project

from models.transcription_errors import TranscriptionHostError
from services import transcription_service

BASE = "game 2026-12-08 11-27-08"


@pytest.fixture(autouse=True)
def _forget_earlier_jobs():
    """The jobs are kept by project folder name, and every test's project has the same name."""

    recording_import_job_service.JOB_DICT.clear()
    recording_import_job_service.THREAD_DICT.clear()


def _make_recording(folder: Path,
                    game_seconds: int = 6,
                    desktop_seconds: int = 3) -> None:
    """Write a small recording the way the recorder splits it: a colourful moving test picture, then a white screen."""

    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=320x200:r=10:d={game_seconds}",
                    "-f", "lavfi", "-i", f"color=c=white:s=320x200:r=10:d={desktop_seconds}",
                    "-filter_complex", "concat=n=2:v=1:a=0,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
                    str(folder / f"{BASE} - game picture.mp4")], check=True, capture_output=True, timeout=60)
    for part, frequency in (("game sound", 330), ("my voice", 220)):
        times = np.arange(48000 * (game_seconds + desktop_seconds)) / 48000
        tone = (0.3 * np.sin(2 * np.pi * frequency * times)).astype(np.float32)
        soundfile.write(str(folder / f"{BASE} - {part}.wav"), np.stack([tone, tone], axis=1), 48000, subtype="PCM_16")


class _StandInTranscriber:
    def __init__(self) -> None:
        self.sent_list = []

    def __call__(self, audio_bytes: bytes, language: str) -> dict:
        self.sent_list.append((len(audio_bytes), language))
        return {"text": "Go snail go.", "language": "en", "duration": 6.0,
                "words": [{"word": "Go", "start": 0.5, "end": 0.8}, {"word": "snail", "start": 0.9, "end": 1.3},
                          {"word": "go.", "start": 1.4, "end": 1.9}],
                "segments": [{"id": 0, "text": "Go snail go.", "start": 0.5, "end": 1.9}]}


def _start_and_finish(server_url, cookie, folder, body) -> dict:
    status, started = _call(url=f"{server_url}/api/projects/{folder}/recording-import", method="POST", cookie=cookie, body=body)
    assert status == 200 and started["status"] == "running", started
    recording_import_job_service.wait_for_job(folder)
    status, job = _call(url=f"{server_url}/api/projects/{folder}/recording-import", cookie=cookie)
    assert status == 200

    return job


def test_a_recording_is_taken_into_the_project_in_the_background_and_the_result_is_read_back(server_url, tmp_path, monkeypatch):
    transcriber = _StandInTranscriber()
    monkeypatch.setattr(transcription_service, "transcribe_words", transcriber)
    _make_recording(tmp_path / "recordings")
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    job = _start_and_finish(server_url, cookie, folder, {"source": str(tmp_path / "recordings"), "language": "en"})

    assert job["status"] == "done" and job["phase"] == "done", job
    result = job["result"]
    assert abs(result["cutSeconds"] - 5.85) < 0.11 and abs(result["fullSeconds"] - 9.0) < 0.15
    assert (result["wordCount"], result["sentenceCount"], result["text"]) == (3, 1, "Go snail go.")
    assert result["files"] == ["game-picture.mp4", "game-sound.wav", "my-voice.wav", "words.json"]
    assert transcriber.sent_list[0][1] == "en"
    # the files are in the project's media folder, and the words are the ones the page reads
    media = tmp_path / "projects" / folder / "media"
    assert sorted(path.name for path in media.iterdir()) == result["files"]
    words = json.loads((media / "words.json").read_text(encoding="utf-8"))
    assert [word["word"] for word in words["words"]] == ["Go", "snail", "go."] and words["sentences"][0]["text"] == "Go snail go."


def test_a_project_with_no_import_yet_is_idle_and_one_made_earlier_is_still_done(server_url, tmp_path, monkeypatch):
    monkeypatch.setattr(transcription_service, "transcribe_words", _StandInTranscriber())
    _make_recording(tmp_path / "recordings")
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    _, idle = _call(url=f"{server_url}/api/projects/{folder}/recording-import", cookie=cookie)
    _start_and_finish(server_url, cookie, folder, {"source": str(tmp_path / "recordings" / BASE)})
    recording_import_job_service.JOB_DICT.clear()        # the studio was restarted: the words.json on disk is what is left
    _, later = _call(url=f"{server_url}/api/projects/{folder}/recording-import", cookie=cookie)

    assert idle["status"] == "idle"
    assert later["status"] == "done" and later["result"]["wordCount"] == 3 and abs(later["result"]["cutSeconds"] - 5.85) < 0.11


def test_a_recording_with_a_file_missing_fails_the_job_in_plain_words(server_url, tmp_path, monkeypatch):
    monkeypatch.setattr(transcription_service, "transcribe_words", _StandInTranscriber())
    _make_recording(tmp_path / "recordings")
    (tmp_path / "recordings" / f"{BASE} - game sound.wav").unlink()
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    job = _start_and_finish(server_url, cookie, folder, {"source": str(tmp_path / "recordings")})

    assert job["status"] == "failed" and "game sound" in job["message"], job


def test_no_voice_to_text_server_fails_the_job_naming_the_setting(server_url, tmp_path, monkeypatch):
    def refuse(audio_bytes, language):
        raise TranscriptionHostError("The recording's words cannot be written down: set providers.transcription.url")

    monkeypatch.setattr(transcription_service, "transcribe_words", refuse)
    _make_recording(tmp_path / "recordings")
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    job = _start_and_finish(server_url, cookie, folder, {"source": str(tmp_path / "recordings")})

    assert job["status"] == "failed" and "providers.transcription.url" in job["message"], job
    media = tmp_path / "projects" / folder / "media"
    assert not media.exists() or list(media.iterdir()) == [], "a failed import leaves no file in the project"


def test_nobody_else_can_take_a_recording_into_a_project_that_is_not_theirs(server_url, tmp_path):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    other_cookie = _log_in(server_url=server_url, user_name="sara")

    start_status, _ = _call(url=f"{server_url}/api/projects/{folder}/recording-import", method="POST", cookie=other_cookie,
                            body={"source": str(tmp_path)})
    read_status, _ = _call(url=f"{server_url}/api/projects/{folder}/recording-import", cookie=other_cookie)

    assert (start_status, read_status) == (403, 403)


def test_with_no_source_named_the_recorders_own_folder_is_used(monkeypatch):
    assert recording_import_job_service.DEFAULT_SOURCE == Path.home() / "Movies" / "game-recorder"
    assert recording_import_job_service.find_source(source="") == recording_import_job_service.DEFAULT_SOURCE
    assert recording_import_job_service.find_source(source="~/somewhere") == Path.home() / "somewhere"
