"""Feature: the music video place. A user's music video is a workspace of files (the song, the singer's pictures and clips, the voice,
the beats, the scenes' spec, the clip); each tool of `mvs music-video ACTION` runs as a job in the background and its file joins the list
when it ended well; the scenes' spec is read, checked and saved with the program's own contract; each model's licence is shown with
whether a model server has it. The program's command is the stand-in `fake_music_video.py` here (`MVS_MUSIC_VIDEO_SCRIPT`), except in
the one test that runs the real `plan`, which needs no model."""

import json
import os
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import fake_music_video
import music_video_job_service
import music_video_workspace_service
import repo_paths
import config  # noqa: I001  found through the program's folder, which `music_video_job_service` adds to the search path
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers

HOLD_LIMIT_SECONDS = 60       # the longest a test waits for the held tool to say so, or for a stopped job to end
POSIX_ONLY = pytest.mark.skipif(sys.platform == "win32", reason="the hold uses named pipes, which Windows has not")


@pytest.fixture(autouse=True)
def fake_tool(tmp_path, monkeypatch):
    """The stand-in tool in the place the server reads from, going through (`ok`) until a test names another end; the jobs of the
    earlier test are forgotten, since every test's music video has the same folder name."""

    mode_file = tmp_path / "mode.txt"
    mode_file.write_text("ok", encoding="utf-8")
    monkeypatch.setenv(music_video_job_service.SCRIPT_VARIABLE, fake_music_video.__file__)
    monkeypatch.setenv("FAKE_MUSIC_VIDEO_MODE_FILE", str(mode_file))
    music_video_job_service.JOB_DICT.clear()
    music_video_job_service.THREAD_DICT.clear()

    return mode_file


def _make_music_video(server_url: str,
                      cookie: str,
                      name: str = "Neon night") -> str:
    status, workspace = _call(url=f"{server_url}/api/music-videos", method="POST", body={"name": name}, cookie=cookie)
    assert status == 201

    return workspace["folder"]


def _send_file(url: str,
               cookie: str,
               content: bytes) -> tuple[int, dict]:
    """Bring a file in the way the page does: the file is the request's body."""

    request = urllib.request.Request(url=url, data=content, method="POST", headers={"Cookie": cookie})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:       # a refusal is part of what is tested
        return error.code, json.loads(error.read())


def _get_file(url: str,
              cookie: str,
              header_dict: dict | None = None) -> tuple[int, dict, bytes]:
    request = urllib.request.Request(url=url, headers={"Cookie": cookie, **(header_dict or {})})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers), error.read()


def _song_bytes(tmp_path: Path) -> bytes:
    song_file = tmp_path / "made-song.wav"
    fake_music_video._write_wave(song_file)

    return song_file.read_bytes()


def _bring_song(server_url: str,
                cookie: str,
                folder: str,
                tmp_path: Path,
                file_name: str = "night drive.wav") -> str:
    status, entry = _send_file(url=f"{server_url}/api/music-videos/{folder}/upload/song/{urllib.request.quote(file_name)}", cookie=cookie,
                               content=_song_bytes(tmp_path=tmp_path))
    assert status == 201

    return entry["name"]


def _start_job(server_url: str,
               cookie: str,
               folder: str,
               request: dict) -> dict:
    status, job = _call(url=f"{server_url}/api/music-videos/{folder}/jobs", method="POST", body=request, cookie=cookie)
    assert status == 200, job

    return job


def _read_music_video(server_url: str,
                      cookie: str,
                      folder: str) -> dict:
    status, workspace = _call(url=f"{server_url}/api/music-videos/{folder}", cookie=cookie)
    assert status == 200

    return workspace


def _run_job(server_url: str,
             cookie: str,
             folder: str,
             request: dict) -> dict:
    """Start the tool, wait until its job has ended, and give me the job as the page reads it."""

    job = _start_job(server_url=server_url, cookie=cookie, folder=folder, request=request)
    music_video_job_service.wait_for_job(folder=folder, job_id=job["id"])
    workspace = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)

    return next(each for each in workspace["jobList"] if each["id"] == job["id"])


def _register_clip(folder: str,
                   tmp_path: Path,
                   kind: str,
                   name: str) -> None:
    """Put a small real clip in the workspace's list, as an upload or an earlier job would."""

    workspace_dir = tmp_path / "projects" / music_video_workspace_service.ROOT_DIR_NAME / folder
    fake_music_video._write_clip(workspace_dir / music_video_workspace_service.FILES_DIR_NAME / name)
    music_video_workspace_service.register_file(workspace_dir=workspace_dir, name=name, kind=kind, made_by="upload", uses={})


def test_a_music_video_is_made_listed_and_opened_only_by_its_owner(server_url):
    admin = _log_in(server_url=server_url, user_name="admin")
    sara = _log_in(server_url=server_url, user_name="sara")

    folder = _make_music_video(server_url=server_url, cookie=admin)
    _, admin_list = _call(url=f"{server_url}/api/music-videos", cookie=admin)
    _, sara_list = _call(url=f"{server_url}/api/music-videos", cookie=sara)
    own_status, own = _call(url=f"{server_url}/api/music-videos/{folder}", cookie=admin)
    other_status, other = _call(url=f"{server_url}/api/music-videos/{folder}", cookie=sara)
    twice_status, twice = _call(url=f"{server_url}/api/music-videos", method="POST", body={"name": "NEON night"}, cookie=sara)
    reserved_status, reserved = _call(url=f"{server_url}/api/music-videos", method="POST", body={"name": "Models"}, cookie=admin)
    _, project_list = _call(url=f"{server_url}/api/projects", cookie=admin)

    assert folder == "neon-night" and [entry["name"] for entry in admin_list] == ["Neon night"] and sara_list == []
    assert own_status == 200 and own["owner"] == "admin" and own["fileList"] == [] and own["jobList"] == []
    assert other_status == 403 and "belongs to someone else" in other["error"]
    assert twice_status == 400 and "already exists" in twice["error"], "a name another user made is refused, not shared"
    assert reserved_status == 400 and "keeps for itself" in reserved["error"]
    assert project_list == [], "a music video is no project of the scene editor"


def test_a_song_is_kept_served_by_ranges_and_never_written_over(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song_bytes = _song_bytes(tmp_path=tmp_path)

    first = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    second = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    whole_status, whole_header, whole = _get_file(url=f"{server_url}/api/music-videos/{folder}/files/{first}", cookie=cookie)
    part_status, part_header, part = _get_file(url=f"{server_url}/api/music-videos/{folder}/files/{first}", cookie=cookie,
                                               header_dict={"Range": "bytes=0-99"})
    entry_list = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["fileList"]

    assert (first, second) == ("night-drive.wav", "night-drive-2.wav"), "the name is made safe and a second song never replaces the first"
    assert whole_status == 200 and whole == song_bytes and whole_header["Content-Type"] == "audio/wav"
    assert part_status == 206 and part == song_bytes[:100] and part_header["Content-Range"] == f"bytes 0-99/{len(song_bytes)}"
    assert [(entry["name"], entry["kind"], entry["madeBy"]) for entry in entry_list] == [
        ("night-drive.wav", "song", "upload"), ("night-drive-2.wav", "song", "upload")]


def test_a_file_the_page_may_not_bring_or_ask_for_is_refused_in_plain_words(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    base = f"{server_url}/api/music-videos/{folder}"

    wrong_ending_status, wrong_ending = _send_file(url=f"{base}/upload/song/notes.txt", cookie=cookie, content=b"words")
    wrong_kind_status, wrong_kind = _send_file(url=f"{base}/upload/clip/a.mp4", cookie=cookie, content=b"x")
    empty_status, empty = _send_file(url=f"{base}/upload/picture/face.png", cookie=cookie, content=b"")
    outside_status, _, _ = _get_file(url=f"{base}/files/..%2Fworkspace.json", cookie=cookie)
    missing_status, _, _ = _get_file(url=f"{base}/files/nothing.wav", cookie=cookie)

    assert wrong_ending_status == 400 and "ending in .wav, .mp3, .flac, .m4a, .ogg" in wrong_ending["error"]
    assert wrong_kind_status == 400 and "takes a song, a picture, a voice, a singing clip, a listening clip or a shot" in wrong_kind["error"]
    assert empty_status == 400 and "is empty" in empty["error"]
    assert outside_status == 400 and missing_status == 400, "a name that leaves the music video's files, or names no file, is no file"


def test_the_beats_job_runs_the_tool_on_the_file_it_names_and_lists_the_file_it_made(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)

    job = _run_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "beats", "song": song, "drops": 2})
    entry_list = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["fileList"]
    _, _, beats_bytes = _get_file(url=f"{server_url}/api/music-videos/{folder}/files/beats-1.json", cookie=cookie)

    assert job["status"] == "done" and job["outputList"] == ["beats-1.json"] and job["title"].startswith("Finding the beats")
    assert job["message"] == "24 beats at 120.0 a minute over 12.0 s, 2 drops", "the page shows the sentence, never the computer's path"
    beats_entry = next(entry for entry in entry_list if entry["name"] == "beats-1.json")
    assert (beats_entry["kind"], beats_entry["madeBy"], beats_entry["uses"]) == ("beats", "beats", {"song": "night-drive.wav"})
    assert json.loads(beats_bytes)["strong_beats"][:3] == [0.0, 2.0, 4.0]
    assert (tmp_path / "projects" / ".music-videos" / folder / "jobs" / "1.log").read_text(encoding="utf-8").startswith("24 beats")


def test_a_job_that_names_the_wrong_kind_of_file_or_none_is_refused_before_it_starts(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    _send_file(url=f"{server_url}/api/music-videos/{folder}/upload/voice/solo.wav", cookie=cookie, content=_song_bytes(tmp_path=tmp_path))
    jobs_url = f"{server_url}/api/music-videos/{folder}/jobs"

    no_song_status, no_song = _call(url=jobs_url, method="POST", body={"action": "beats"}, cookie=cookie)
    voice_as_song_status, voice_as_song = _call(url=jobs_url, method="POST", body={"action": "beats", "song": "solo.wav"}, cookie=cookie)
    unknown_status, unknown = _call(url=jobs_url, method="POST", body={"action": "sing", "face": song}, cookie=cookie)
    no_tool_status, no_tool = _call(url=jobs_url, method="POST", body={"action": "delete-everything"}, cookie=cookie)
    outside_status, outside = _call(url=jobs_url, method="POST", body={"action": "beats", "song": "../../../etc/passwd"}, cookie=cookie)
    glass_status, glass = _call(url=jobs_url, method="POST", body={"action": "join", "song": song, "shots": []}, cookie=cookie)

    assert no_song_status == 400 and no_song["error"] == "Pick a song first."
    assert voice_as_song_status == 400 and voice_as_song["error"] == "\"solo.wav\" is not a song. Pick one from the list."
    assert unknown_status == 400 and "is not the singer's picture" in unknown["error"]
    assert no_tool_status == 400 and "has no tool \"delete-everything\"" in no_tool["error"]
    assert outside_status == 400 and "is not a song" in outside["error"], "only a file of the list can be named"
    assert glass_status == 400 and glass["error"] == "Pick the shots to join first."
    assert _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["jobList"] == [], "a refused request starts nothing"


def test_the_singing_job_prints_the_licence_and_the_models_card_gives_it_before_the_job_starts(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    _send_file(url=f"{server_url}/api/music-videos/{folder}/upload/picture/nova.png", cookie=cookie, content=b"png")
    _send_file(url=f"{server_url}/api/music-videos/{folder}/upload/voice/solo.wav", cookie=cookie, content=_song_bytes(tmp_path=tmp_path))

    _, card_list = _call(url=f"{server_url}/api/music-videos/models", cookie=cookie)
    job = _run_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "sing", "face": "nova.png", "voice": "solo.wav"})
    listening = _run_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "sing", "face": "nova.png", "listening": True})

    vidu = next(card for card in card_list if card["id"] == "vidu-s3-avatar")
    assert vidu["licence"] == "Vidu S3 Community Model License"
    assert "European Union, the United Kingdom, the United States or South Korea" in vidu["conditions"]
    assert job["status"] == "done" and job["outputList"] == ["singing-1.mp4"]
    assert any(line.startswith("Vidu S3 Avatar's licence: no use at all") for line in job["lineList"]), "the job's own lines carry the warning"
    assert listening["outputList"] == ["listening-1.mp4"]


def test_a_tool_that_fails_gives_the_programs_own_reason_and_no_file(server_url, fake_tool, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    fake_tool.write_text("fail", encoding="utf-8")

    job = _run_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "split-voice", "song": song})
    workspace = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)

    assert job["status"] == "failed"
    assert job["message"] == "The model server at http://127.0.0.1:1/v1 did not answer: Connection refused", "the reason, not the command's prefix"
    assert [entry["kind"] for entry in workspace["fileList"]] == ["song"], "a failed tool adds no file to the list"


def test_the_whole_path_says_which_of_its_five_steps_it_is_on_and_keeps_the_pictures_asked_for(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    _register_clip(folder=folder, tmp_path=tmp_path, kind="singing-clip", name="singing-1.mp4")

    job = _run_job(server_url=server_url, cookie=cookie, folder=folder,
                   request={"action": "make", "song": song, "faces": ["singing-1.mp4"], "tints": ["#00e5ff"], "stills": [4, 8]})
    workspace = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)

    assert job["status"] == "done" and (job["done"], job["total"]) == (5, 5)
    assert job["outputList"] == ["clip-1.mp4", "clip-1-stills/clip-1-t0004.png", "clip-1-stills/clip-1-t0008.png"]
    assert [(entry["name"], entry["kind"]) for entry in workspace["fileList"] if entry["kind"] in ("clip", "still")] == [
        ("clip-1.mp4", "clip"), ("clip-1-stills/clip-1-t0004.png", "still"), ("clip-1-stills/clip-1-t0008.png", "still")]
    status, header_dict, _ = _get_file(url=f"{server_url}/api/music-videos/{folder}/files/clip-1-stills/clip-1-t0004.png", cookie=cookie)
    assert status == 200 and header_dict["Content-Type"] == "image/png"


@pytest.fixture
def held_tool(fake_tool, tmp_path):
    """The stand-in tool set to stop before it writes anything; I give the pipe that says it is held and the file that names its process
    number. At the end of the test it is let go, so a failed test leaves no program waiting."""

    release_pipe, held_pipe, process_file = tmp_path / "release", tmp_path / "held", tmp_path / "process.txt"
    os.mkfifo(release_pipe)
    os.mkfifo(held_pipe)
    fake_tool.write_text(f"hold {release_pipe} {held_pipe} {process_file}", encoding="utf-8")

    yield held_pipe, process_file

    try:
        os.close(os.open(release_pipe, os.O_WRONLY | os.O_NONBLOCK))          # lets every program waiting on the pipe go
    except OSError:                                                         # none waits: the stop ended it
        pass


def _wait_until_held(held_pipe: Path) -> None:
    answer: dict = {}
    reader = threading.Thread(target=lambda: answer.update(text=held_pipe.read_text(encoding="utf-8")), daemon=True)
    reader.start()
    reader.join(timeout=HOLD_LIMIT_SECONDS)

    assert answer.get("text") == "held", "the stand-in tool never reached the hold"


def _is_process_running(process_number: int) -> bool:
    """A process that has not ended: one that is gone, or ended and waiting to be collected, is not."""

    state = subprocess.run(["ps", "-o", "stat=", "-p", str(process_number)], capture_output=True, text=True).stdout.strip()

    return bool(state) and not state.startswith("Z")


@POSIX_ONLY
def test_a_running_job_is_stopped_with_its_program_and_the_next_job_goes_on_defect(server_url, held_tool, fake_tool, tmp_path):
    # Defect (the first music video made on the command line): a shot of 13 minutes could not be ended once it was started. Fix: Stop on a
    # job ends its program and the job reads "Stopped", and a job started after it makes its file.
    held_pipe, process_file = held_tool
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    job = _start_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "split-voice", "song": song})
    _wait_until_held(held_pipe=held_pipe)
    tool_number = int(process_file.read_text(encoding="utf-8"))
    assert _is_process_running(tool_number)

    stop_status, stopping = _call(url=f"{server_url}/api/music-videos/{folder}/jobs/{job['id']}/stop", method="POST", body={}, cookie=cookie)
    music_video_job_service.THREAD_DICT[(folder, job["id"])].join(timeout=HOLD_LIMIT_SECONDS)
    stopped = next(each for each in _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["jobList"] if each["id"] == job["id"])
    fake_tool.write_text("ok", encoding="utf-8")
    next_job = _run_job(server_url=server_url, cookie=cookie, folder=folder, request={"action": "split-voice", "song": song})

    assert stop_status == 200 and stopping["status"] in ("running", "stopped")
    assert stopped["status"] == "stopped" and stopped["message"] == "Stopped" and stopped["outputList"] == []
    assert not _is_process_running(tool_number), "the program the job started has ended"
    assert next_job["status"] == "done" and next_job["id"] == "2" and next_job["outputList"] == ["voice-1.wav"]
    assert [entry["name"] for entry in _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["fileList"]
            if entry["kind"] == "voice"] == ["voice-1.wav"], "a stopped job left no file in the list"


def test_a_job_the_studio_never_saw_end_reads_stopped_with_the_reason_after_a_restart(server_url, tmp_path):
    # Second pass of the job's life: the studio was stopped while a job ran, and the page opened afterwards.
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    jobs_dir = tmp_path / "projects" / ".music-videos" / folder / "jobs"
    jobs_dir.mkdir()
    (jobs_dir / "1.json").write_text(json.dumps({"id": "1", "folder": folder, "action": "shot", "title": "Making a shot", "status": "running",
                                                 "message": "Starting", "startedAt": 1.0, "lineList": [], "outputList": []}), encoding="utf-8")

    job_list = _read_music_video(server_url=server_url, cookie=cookie, folder=folder)["jobList"]

    assert [(job["id"], job["status"], job["message"]) for job in job_list] == [("1", "stopped", music_video_job_service.RESTARTED_MESSAGE)]


def test_the_contract_the_page_offers_is_the_renderers_own(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    contract_file = json.loads((repo_paths.D2V_DIR / "renderer_web" / "music_clip" / "music_clip.contract.json").read_text(encoding="utf-8"))

    status, offered = _call(url=f"{server_url}/api/music-videos/contract", cookie=cookie)

    assert status == 200
    assert offered["sceneKindDict"] == contract_file["scene_kinds"] and offered["dropEffectDict"] == contract_file["drop_effects"]
    assert set(offered["bottleList"]) == {"flask", "tall", "jar", "lamp", "wine", "liquor"}
    assert offered["defaultTintList"] == ["#ff2d95", "#00e5ff", "#ffb000"] and offered["mostDrops"] == 5 and offered["shotMostSeconds"] == 5


def _make_spec(server_url: str,
               cookie: str,
               folder: str,
               tmp_path: Path) -> str:
    """Plan a spec with the stand-in tool and give me its name."""

    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    _register_clip(folder=folder, tmp_path=tmp_path, kind="singing-clip", name="singing-1.mp4")
    job = _run_job(server_url=server_url, cookie=cookie, folder=folder,
                   request={"action": "plan", "song": song, "faces": ["singing-1.mp4"], "tints": ["#00e5ff"]})
    assert job["status"] == "done"

    return job["outputList"][0]


def test_the_spec_is_read_with_the_beats_it_is_laid_on_and_saved_only_when_the_renderer_would_take_it(server_url, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    spec_name = _make_spec(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    spec_url = f"{server_url}/api/music-videos/{folder}/spec/{spec_name}"

    _, read = _call(url=spec_url, cookie=cookie)
    wrong = {**read["spec"], "scenes": [{"kind": "show", "start": 3, "face": 0}]}
    wrong_status, refused = _call(url=spec_url, method="PUT", body={"spec": wrong}, cookie=cookie)
    _, unchanged = _call(url=spec_url, cookie=cookie)
    better = {**read["spec"], "scenes": [{"kind": "rain", "start": 0, "face": 0}, {"kind": "show", "start": 4, "face": 0},
                                         {"kind": "space", "start": 8, "face": 0}]}
    better_status, saved = _call(url=spec_url, method="PUT", body={"spec": better}, cookie=cookie)
    _, reread = _call(url=spec_url, cookie=cookie)
    twice_status, twice = _call(url=f"{server_url}/api/music-videos/{folder}/spec-check", method="POST", cookie=cookie,
                                body={"spec": {**better, "scenes": [*better["scenes"], {"kind": "rain", "start": 10, "face": 0}]}})

    assert spec_name == "plan-1/clip-spec.json" and read["problemList"] == [] and read["beats"]["strong_beats"] == [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    assert read["spec"]["faces"][0]["tint"] == "#00e5ff" and [scene["kind"] for scene in read["spec"]["scenes"]] == ["show", "space"]
    assert wrong_status == 400 and "the first scene must start at second 0, not 3" in refused["error"]
    assert unchanged["spec"] == read["spec"], "a spec the renderer would refuse is never written"
    assert better_status == 200 and saved["spec"] == better and [scene["kind"] for scene in reread["spec"]["scenes"]] == ["rain", "show", "space"]
    assert twice_status == 200 and twice["repeatedKindList"] == ["rain"] and twice["problemList"] == []


def test_the_real_plan_command_takes_what_the_page_sends_and_writes_the_spec_the_page_reads(server_url, tmp_path, monkeypatch):
    # The page's request goes to the program's own `mvs music-video plan` (no model, no stand-in): the song, the singer's clips, the
    # glass colours, the beats file and the number of effects it sends are the command's own options.
    monkeypatch.delenv(music_video_job_service.SCRIPT_VARIABLE)
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_music_video(server_url=server_url, cookie=cookie)
    song = _bring_song(server_url=server_url, cookie=cookie, folder=folder, tmp_path=tmp_path)
    workspace_dir = tmp_path / "projects" / ".music-videos" / folder
    beats_path = workspace_dir / "files" / "beats-1.json"
    beats_path.write_text(json.dumps(fake_music_video._build_beats()), encoding="utf-8")
    music_video_workspace_service.register_file(workspace_dir=workspace_dir, name="beats-1.json", kind="beats", made_by="beats",
                                                uses={"song": song})
    _register_clip(folder=folder, tmp_path=tmp_path, kind="singing-clip", name="singing-1.mp4")
    _register_clip(folder=folder, tmp_path=tmp_path, kind="singing-clip", name="singing-2.mp4")

    job = _run_job(server_url=server_url, cookie=cookie, folder=folder,
                   request={"action": "plan", "song": song, "faces": ["singing-1.mp4", "singing-2.mp4"], "beats": "beats-1.json",
                            "tints": ["#00e5ff", "#ffb000"], "drops": 1})
    _, read = _call(url=f"{server_url}/api/music-videos/{folder}/spec/plan-1/clip-spec.json", cookie=cookie)

    assert job["status"] == "done", job["message"]
    assert [face["tint"] for face in read["spec"]["faces"]] == ["#00e5ff", "#ffb000"] and read["problemList"] == []
    assert read["spec"]["scenes"][0]["start"] == 0 and len(read["spec"]["drops"]) == 1
    assert read["beats"]["strong_beats"] == fake_music_video._build_beats()["strong_beats"]


class _ModelServerHandler(BaseHTTPRequestHandler):
    """A stand-in model server: it lists the video models and the singer's model, with one of them installed, one not and one it cannot run,
    and gives the record of the first."""

    ENTRY_LIST = [{"id": "wan2.1-vace-1.3b", "kind": "video", "installed": True, "available": True, "unavailable_reason": None},
                  {"id": "wan2.1-t2v-1.3b", "kind": "video", "installed": False, "available": False,
                   "unavailable_reason": "not installed: run `mvs-sp setup-model-server` on the machine that runs the server."},
                  {"id": "vidu-s3-avatar", "kind": "presenter", "installed": True, "available": False,
                   "unavailable_reason": "Wan2GP is not set up on this machine."}]

    def do_GET(self) -> None:
        if self.path == "/v1/models?installed=all":
            body = {"object": "list", "data": self.ENTRY_LIST}
        elif self.path == "/v1/models/wan2.1-vace-1.3b":
            body = {**self.ENTRY_LIST[0], "name": "Wan 2.1 VACE 1.3B", "maker": "Alibaba (Wan-AI)", "licence": "Apache 2.0",
                    "huggingface_url": "https://huggingface.co/example/wan", "seconds_per_item": 780, "details": {"conditions": "answer for your use"}}
        else:
            self.send_error(404)
            return
        payload = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args) -> None:
        return


@pytest.fixture
def model_server_settings():
    """Name the stand-in model server as the server of every kind a music video uses, until the test ends."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), _ModelServerHandler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/v1"
    saved = config.settings.providers
    config.settings.providers = config.Settings(**{"providers": {"video": {"url": url}, "voice_split": {"url": url},
                                                                  "presenter": {"urls": [url]}}}).providers
    try:
        yield url
    finally:
        config.settings.providers = saved
        server.shutdown()
        server.server_close()


def test_each_models_card_gives_its_licence_and_says_whether_a_model_server_has_it(server_url, model_server_settings):
    cookie = _log_in(server_url=server_url, user_name="admin")

    status, card_list = _call(url=f"{server_url}/api/music-videos/models", cookie=cookie)
    note_dict = {card["id"]: card["serverNote"] for card in card_list}
    card_dict = {card["id"]: card for card in card_list}
    url = model_server_settings

    assert status == 200 and list(card_dict) == ["vidu-s3-avatar", "wan2.1-vace-1.3b", "wan2.1-t2v-1.3b", "htdemucs"]
    assert note_dict["wan2.1-vace-1.3b"] == f"Ready on the model server at {url}." and card_dict["wan2.1-vace-1.3b"]["isReady"] is True
    assert note_dict["wan2.1-t2v-1.3b"].startswith(f"Not installed on the model server at {url}: not installed: run `mvs-sp setup-model-server`")
    assert note_dict["vidu-s3-avatar"] == f"The model server at {url} has it but cannot run it: Wan2GP is not set up on this machine."
    assert note_dict["htdemucs"] == f"The model server at {url} does not list this model."
    assert card_dict["wan2.1-vace-1.3b"]["conditions"] == "answer for your use", "the server's own record replaces the program's when it gives one"
    assert card_dict["wan2.1-vace-1.3b"]["huggingFaceUrl"] == "https://huggingface.co/example/wan"
    assert card_dict["wan2.1-t2v-1.3b"]["licence"] == "Apache 2.0" and "claims no rights" in card_dict["wan2.1-t2v-1.3b"]["conditions"]
    assert all(not card_dict[name]["isReady"] for name in ("wan2.1-t2v-1.3b", "vidu-s3-avatar", "htdemucs"))


def test_a_model_server_that_is_not_named_or_does_not_answer_changes_no_licence_and_is_said_in_words(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    _, no_server_list = _call(url=f"{server_url}/api/music-videos/models", cookie=cookie)
    with socket.socket() as closed:
        closed.bind(("127.0.0.1", 0))
        closed_url = f"http://127.0.0.1:{closed.getsockname()[1]}/v1"
    saved = config.settings.providers
    config.settings.providers = config.Settings(**{"providers": {"video": {"url": closed_url}}}).providers
    try:
        _, silent_list = _call(url=f"{server_url}/api/music-videos/models", cookie=cookie)
    finally:
        config.settings.providers = saved

    assert all(card["serverNote"] == "No model server is named for this model in this computer's settings, so it cannot be used yet."
               for card in no_server_list)
    vace = next(card for card in silent_list if card["id"] == "wan2.1-vace-1.3b")
    assert vace["serverNote"].startswith(f"The model server at {closed_url} does not answer: ") and not vace["isReady"]
    assert vace["licence"] == "Apache 2.0" and vace["conditions"], "the licence is the program's own, and stays when no server answers"
