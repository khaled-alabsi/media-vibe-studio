"""Feature: the full video (way C). The server runs the program's build with the talking face as a child process and
tells the page how far it is from the lines it prints; a face that cannot be made fails the job with the machine's reason
and no video; a finished video answers byte ranges; the talking clips already made are kept for the next build. The
build itself is the stand-in `fake_full_build.py` here (`MVS_FULL_BUILD_SCRIPT`): the program's own build is tested in
`tests/cases/test_studio_build_talking.py`."""

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest

import fake_full_build
import full_video_service
import repo_paths
import config  # noqa: I001  found through the program's folder, which `full_video_service` adds to the search path
from fake_full_build import BUILD_LINES, UNREACHED_LINES
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers
from test_ways_server import _get, _make_project


HOLD_LIMIT_SECONDS = 60       # the longest a test waits for the held build to say so, or for the stopped job to end
NAMED_MACHINE_DICT = {"user@gpu-box": "GPU box"}   # `mac-box` is given no name, as a machine whose profile names none


@pytest.fixture(autouse=True)
def machine_names(monkeypatch):
    """The machine names of a made-up build profile, never the ones this computer's own local file gives."""

    monkeypatch.setattr(full_video_service, "MACHINE_NAME_DICT", NAMED_MACHINE_DICT)


@pytest.fixture
def fake_build(tmp_path, monkeypatch):
    """The stand-in build script in the place the server reads from, going through (`ok`) until a test names another end."""

    mode_file = tmp_path / "mode.txt"
    mode_file.write_text("ok", encoding="utf-8")
    monkeypatch.setenv(full_video_service.BUILD_SCRIPT_VARIABLE, fake_full_build.__file__)
    monkeypatch.setenv("FAKE_BUILD_MODE_FILE", str(mode_file))
    full_video_service.JOB_DICT.clear()
    full_video_service.THREAD_DICT.clear()

    return mode_file


def _project(scene_avatar_list: list[str]) -> dict:
    return {"folder": "demo", "scenes": [{"avatar": {"shape": shape}} for shape in scene_avatar_list]}


def test_the_command_is_the_talking_build_with_the_full_profile(monkeypatch):
    monkeypatch.delenv(full_video_service.BUILD_SCRIPT_VARIABLE, raising=False)

    command = full_video_service.build_command(project_file=Path("/p/project.json"), output_file=Path("/p/full/video-1.mp4"))

    assert command[:2] == [sys.executable, str(repo_paths.D2V_DIR / "main.py")]
    assert command[2:] == ["build", "--project", "/p/project.json", "--output", "/p/full/video-1.mp4", "--talking",
                           "--from-page", "--profile", "studio-full"]
    assert (repo_paths.D2V_DIR / "settings" / f"playbook.{full_video_service.BUILD_PROFILE}.json").is_file()


def test_a_refused_settings_entry_is_named_as_the_reason_not_the_checkers_help_link_defect():
    """Defect: the page said only "For further information visit https://errors.pydantic.dev/..." when a settings file
    held an entry the program refuses."""

    line_list = ["1 validation error for Settings", "presenter.hosts",
                 "  Extra inputs are not permitted [type=extra_forbidden, input_value=[...], input_type=list]",
                 "    For further information visit https://errors.pydantic.dev/2.13/v/extra_forbidden"]

    reason = full_video_service.find_failure_reason(line_list=line_list, exit_code=1)

    assert reason == "A settings file holds presenter.hosts, which the program refuses: Extra inputs are not permitted"


def test_the_full_video_speaks_through_the_voice_server_the_studio_started_defect():
    """Defect: the full video stopped at its voice with "no model server is named for speech", while the fast preview
    spoke through the voice server the studio had started beside itself."""

    built = full_video_service.build_environment(environment={"HOME": "/home/me"}, speech_url="http://127.0.0.1:8791/v1")
    named = full_video_service.build_environment(environment={"PB_PROVIDERS__SPEECH__URL": "http://pc:9000/v1"},
                                                 speech_url="http://127.0.0.1:8791/v1")
    without = full_video_service.build_environment(environment={}, speech_url="")
    checked = full_video_service.build_environment(environment={}, speech_url="http://127.0.0.1:8791/v1",
                                                   transcription_url="http://127.0.0.1:8791/v1")

    assert checked["PB_PROVIDERS__TRANSCRIPTION__URL"] == "http://127.0.0.1:8791/v1"
    assert built["PB_PROVIDERS__SPEECH__URL"] == "http://127.0.0.1:8791/v1"
    assert built["HOME"] == "/home/me" and built["PYTHONUNBUFFERED"] == "1"
    assert named["PB_PROVIDERS__SPEECH__URL"] == "http://pc:9000/v1"
    assert "PB_PROVIDERS__SPEECH__URL" not in without


def test_the_page_is_told_how_far_each_phase_is_from_the_lines_the_build_prints():
    faces = {"face_total": 1, "scene_total": 2}

    def progress(count: int) -> dict:
        return full_video_service.read_progress(line_list=BUILD_LINES[:count], **faces)

    assert progress(0) == {"phase": "voice", "done": 0, "total": 2, "message": "Speaking the scenes"}
    assert progress(6) == {"phase": "draw", "done": 0, "total": 2, "message": "Drawing scene 1 of 2"}
    assert progress(8) == {"phase": "draw", "done": 1, "total": 2, "message": "Drawing scene 2 of 2"}
    assert progress(11) == {"phase": "face", "done": 0, "total": 1, "message": "Making the talking face 1 of 1"}
    assert progress(13) == {"phase": "face", "done": 0, "total": 1,
                            "message": "Making the talking face 1 of 1 on the mac box"}
    assert progress(14) == {"phase": "join", "done": 0, "total": 1, "message": "Joining the video"}


def test_a_face_made_on_a_named_machine_is_called_by_its_name_in_the_progress_and_in_the_reason():
    line_list = [*BUILD_LINES[:11], "  presenter: s01-opening (on user@gpu-box)"]
    progress = full_video_service.read_progress(line_list=line_list, face_total=1, scene_total=2)

    assert progress["message"] == "Making the talking face 1 of 1 on the GPU box"

    reason = full_video_service.find_failure_reason(
        line_list=["phase 6 failed: the presenter's face was not made: here: no GPU; user@gpu-box: ssh: connect to host "
                   "gpu-box port 22: Operation timed out; mac-box: its folder was not made"], exit_code=1)

    assert "; the GPU box: ssh: connect to host gpu-box" in reason and "; mac-box: its folder was not made" in reason


def test_the_machine_names_come_from_the_build_profile_and_this_computers_local_file_on_top(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SETTINGS_DIR", tmp_path)
    shared = {"presenter": {"hosts": [{"ssh": "user@gpu-box", "python": "python"}]}, "image": {"hosts": []}}
    local = {"presenter": {"hosts": [{"ssh": "user@gpu-box", "name": "GPU box", "python": "python"}]},
             "image": {"hosts": [{"ssh": "mac-box", "name": "Mac box", "repo": "~/mvs", "python": "python"},
                                 {"ssh": "unnamed-box", "repo": "~/mvs", "python": "python"}]}}
    (tmp_path / "playbook.made-up.json").write_text(json.dumps(shared), encoding="utf-8")

    assert full_video_service.load_machine_name_dict(profile_name="made-up") == {}

    (tmp_path / "playbook.made-up.local.json").write_text(json.dumps(local), encoding="utf-8")

    assert full_video_service.load_machine_name_dict(profile_name="made-up") == {"user@gpu-box": "GPU box",
                                                                                 "mac-box": "Mac box"}


def test_a_video_with_no_scene_showing_an_avatar_goes_from_drawing_to_joining():
    assert full_video_service.count_talking_scenes(_project(["none", "none"])) == 0
    assert full_video_service.count_talking_scenes(_project(["circle", "none", "circle"])) == 2

    progress = full_video_service.read_progress(line_list=BUILD_LINES[:10], face_total=0, scene_total=2)

    assert progress["phase"] == "join"


def test_the_reason_a_build_failed_is_the_builds_own_line_in_the_owners_words():
    reason = full_video_service.find_failure_reason(line_list=UNREACHED_LINES, exit_code=1)

    assert reason == ("The presenter's face was not made, so no video was assembled: this Mac: another program's language "
                      "model holds this Mac's GPU; mac-box: its folder was not made: ssh: connect to host "
                      "mac-box port 22: Operation timed out")
    assert full_video_service.find_failure_reason(line_list=["x", "scene 2 (A), animation 1 has no words", ""], exit_code=2) \
        == "Scene 2 (A), animation 1 has no words"
    assert "code 3" in full_video_service.find_failure_reason(line_list=[], exit_code=3)


def test_a_video_waiting_for_another_one_speaks_its_voice_meanwhile_defect(fake_build, tmp_path, monkeypatch):
    """Defect: a Short started while its long video was still being made sat on "Waiting for the video made before this
    one" for the whole long video, though its voice is made on the voice server and needs none of the drawing."""

    voice_log = tmp_path / "voice.log"
    monkeypatch.setenv("FAKE_VOICE_LOG", str(voice_log))
    (tmp_path / "short").mkdir()
    project = {"folder": "short", "scenes": [{"avatar": {"shape": "none"}}]}
    voice_made = threading.Event()
    original_run_build = full_video_service._run_build

    def run_build_and_tell(**kwargs) -> bool:
        is_well = original_run_build(**kwargs)
        if kwargs.get("is_voice_only"):
            voice_made.set()
        return is_well

    monkeypatch.setattr(full_video_service, "_run_build", run_build_and_tell)
    full_video_service.RUN_LOCK.acquire()                      # the long video is being made
    try:
        full_video_service.start_full_video(project=project, projects_dir=tmp_path)
        is_voice_made = voice_made.wait(timeout=HOLD_LIMIT_SECONDS)
        message_while_waiting = full_video_service.JOB_DICT["short"]["message"]
        spoken = voice_log.read_text(encoding="utf-8") if voice_log.is_file() else ""
    finally:
        full_video_service.RUN_LOCK.release()                  # the long video is done
    full_video_service.wait_for_job("short")

    assert is_voice_made and spoken.strip().endswith("video-1.mp4")
    assert message_while_waiting == full_video_service.VOICE_READY_MESSAGE
    assert full_video_service.JOB_DICT["short"]["status"] == "done"


def test_a_voice_server_that_stopped_answering_is_said_in_plain_words_defect():
    """Defect: the page's failure line read "ModelEndpointError: http://127.0.0.1:8795/v1/audio/speech did not answer:
    Remote end closed connection without response", the program's class name and an address path."""

    lines = ["  File \"x.py\", line 3, in speak", "models.model_endpoint_errors.ModelEndpointError: "
             "http://127.0.0.1:8795/v1/audio/speech did not answer: Remote end closed connection without response"]

    reason = full_video_service.find_failure_reason(line_list=lines, exit_code=1)

    assert reason == "The voice server at 127.0.0.1:8795 stopped answering (remote end closed connection without response)"


def test_a_build_that_never_finished_is_gone_on_with_and_a_finished_video_is_never_written_over(tmp_path):
    full_dir = tmp_path / "full"

    assert full_video_service.choose_output_file(full_dir) == full_dir / "video-1.mp4"
    (full_dir / "video-1").mkdir()
    assert full_video_service.choose_output_file(full_dir) == full_dir / "video-1.mp4"      # its run folder, no video yet
    (full_dir / "video-1.mp4").write_bytes(b"done")
    assert full_video_service.choose_output_file(full_dir) == full_dir / "video-2.mp4"
    (full_dir / "video-2").mkdir()
    assert full_video_service.choose_output_file(full_dir) == full_dir / "video-2.mp4"


def test_the_newest_finished_video_is_the_one_the_page_gets(tmp_path):
    full_dir = tmp_path / "demo" / "full"
    full_dir.mkdir(parents=True)

    assert full_video_service.find_video(project_folder="demo", projects_dir=tmp_path) is None
    (full_dir / "video-1.mp4").write_bytes(b"first")
    (full_dir / "video-2.mp4").write_bytes(b"second")
    (full_dir / "video-2.log").write_text("a log is no video", encoding="utf-8")
    (full_dir / "video-10").mkdir()                                       # a run folder with no video yet

    assert full_video_service.find_video(project_folder="demo", projects_dir=tmp_path).name == "video-2.mp4"
    (full_dir / "video-10.mp4").write_bytes(b"tenth")
    assert full_video_service.find_video(project_folder="demo", projects_dir=tmp_path).name == "video-10.mp4"


def test_the_full_video_runs_in_the_background_and_ends_with_its_length_and_clips_kept(server_url, fake_build, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    idle_status, idle = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=cookie)
    no_file_status, _ = _call(url=f"{server_url}/api/projects/{folder}/full-video/file", cookie=cookie)
    start_status, started = _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    full_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=cookie)
    file_status, header_dict, payload = _get(url=f"{server_url}/api/projects/{folder}/full-video/file", cookie=cookie)
    part_status, _, part = _get(url=f"{server_url}/api/projects/{folder}/full-video/file", cookie=cookie,
                                header_dict={"Range": "bytes=0-99"})

    assert (idle_status, idle["status"]) == (200, "idle") and no_file_status == 400
    assert start_status == 200 and started["status"] == "running" and started["faceCount"] == 1
    assert job["status"] == "done" and job["videoSeconds"] == pytest.approx(2.0, abs=0.3) and job["video"] == "video-1.mp4"
    assert job["workPerVideoSecond"] > 0
    assert file_status == 200 and header_dict["Accept-Ranges"] == "bytes" and payload[4:8] == b"ftyp"
    assert (part_status, len(part)) == (206, 100)
    full_dir = tmp_path / "projects" / folder / "full"
    assert "phase 5: drawing the scenes" in (full_dir / "video-1.log").read_text(encoding="utf-8")
    assert [path.name for path in (full_dir / "cache").glob("*.mp4")] == [fake_full_build.CLIP_NAME]


def test_a_later_build_finds_the_talking_clips_the_earlier_one_made_so_they_are_not_made_again(server_url, fake_build, tmp_path):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    full_video_service.wait_for_job(project_folder=folder)

    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    full_video_service.wait_for_job(project_folder=folder)

    second_log = (tmp_path / "projects" / folder / "full" / "video-2.log").read_text(encoding="utf-8")
    assert f"seeded clips: {fake_full_build.CLIP_NAME}" in second_log


def test_a_face_that_cannot_be_made_fails_the_job_with_the_reason_and_leaves_no_video_defect(server_url, fake_build,
                                                                                            tmp_path):
    # Defect: the page offered no full video, and the CLI's build left the face out with a warning, so a video with no
    # talking face looked finished. Fix: the job fails with the machine's reason in the owner's words, no video file is
    # served, and a later build (the other machine back) goes on from the same run folder.
    fake_build.write_text("unreached", encoding="utf-8")
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    full_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=cookie)
    file_status, _ = _call(url=f"{server_url}/api/projects/{folder}/full-video/file", cookie=cookie)

    assert job["status"] == "failed"
    assert job["message"].startswith("The presenter's face was not made, so no video was assembled: this Mac:")
    assert "mac-box: " in job["message"] and "Operation timed out" in job["message"] and "phase 6" not in job["message"]
    assert file_status == 400
    assert not list((tmp_path / "projects" / folder / "full").glob("*.mp4"))


@pytest.fixture
def held_build(fake_build, tmp_path):
    """The stand-in build set to stop at the face with a helper beside it; I give the pipe that says it is held and the file
    that names its two process numbers. At the end of the test it is let go, so a failed test leaves no program waiting."""

    release_pipe, held_pipe, process_file = tmp_path / "release", tmp_path / "held", tmp_path / "processes.txt"
    os.mkfifo(release_pipe)
    os.mkfifo(held_pipe)
    fake_build.write_text(f"hold {release_pipe} {held_pipe} {process_file}", encoding="utf-8")

    yield held_pipe, process_file

    try:
        os.close(os.open(release_pipe, os.O_WRONLY | os.O_NONBLOCK))          # lets every program waiting on the pipe go
    except OSError:                                                         # none waits: the stop ended them
        pass


def _wait_until_held(held_pipe: Path) -> None:
    """Return when the stand-in build has written to the held pipe; fail when it does not within the limit."""

    answer: dict = {}
    reader = threading.Thread(target=lambda: answer.update(text=held_pipe.read_text(encoding="utf-8")), daemon=True)
    reader.start()
    reader.join(timeout=HOLD_LIMIT_SECONDS)

    assert answer.get("text") == "held", "the stand-in build never reached the face"


def _wait_for_job_to_end(project_folder: str) -> None:
    """Return when the job's thread has ended; fail when it does not within the limit (a build left running)."""

    thread = full_video_service.THREAD_DICT[project_folder]
    thread.join(timeout=HOLD_LIMIT_SECONDS)

    assert not thread.is_alive(), "the job is still running"


def _is_process_running(process_number: int) -> bool:
    """A process that has not ended: one that is gone, or ended and waiting to be collected, is not."""

    state = subprocess.run(["ps", "-o", "stat=", "-p", str(process_number)], capture_output=True, text=True).stdout.strip()

    return bool(state) and not state.startswith("Z")


def test_a_running_full_video_is_stopped_with_every_program_it_started_and_reads_stopped_defect(server_url, held_build,
                                                                                               tmp_path):
    # Defect: a full video of minutes of machine time could not be ended once started: no way to stop it, and its programs
    # went on. Fix: `POST .../full-video/stop` ends the build and everything it started, and the job reads "Stopped".
    held_pipe, process_file = held_build
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    _wait_until_held(held_pipe=held_pipe)
    build_number, helper_number = [int(number) for number in process_file.read_text(encoding="utf-8").split()]
    assert _is_process_running(build_number) and _is_process_running(helper_number)

    stop_status, stopping = _call(url=f"{server_url}/api/projects/{folder}/full-video/stop", method="POST", body={},
                                  cookie=cookie)
    _wait_for_job_to_end(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=cookie)

    assert stop_status == 200 and stopping["status"] == "running" and stopping["isStopRequested"] is True
    assert job["status"] == "stopped" and job["message"] == "Stopped"
    assert not _is_process_running(build_number) and not _is_process_running(helper_number)
    full_dir = tmp_path / "projects" / folder / "full"
    assert not list(full_dir.glob("*.mp4")), "a stopped build leaves no video"
    assert [path.name for path in (full_dir / "cache").glob("*.mp4")] == [fake_full_build.CLIP_NAME]


def test_a_video_started_again_after_a_stop_goes_on_from_the_run_folder_and_the_clips_it_made(server_url, fake_build,
                                                                                               held_build, tmp_path):
    held_pipe, _ = held_build
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    _wait_until_held(held_pipe=held_pipe)
    _call(url=f"{server_url}/api/projects/{folder}/full-video/stop", method="POST", body={}, cookie=cookie)
    _wait_for_job_to_end(project_folder=folder)
    fake_build.write_text("ok", encoding="utf-8")

    _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=cookie)
    full_video_service.wait_for_job(project_folder=folder)
    _, job = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=cookie)

    assert job["status"] == "done" and job["video"] == "video-1.mp4"
    log = (tmp_path / "projects" / folder / "full" / "video-1.log").read_text(encoding="utf-8")
    assert f"seeded clips: {fake_full_build.CLIP_NAME}" in log


def test_stopping_a_video_that_is_not_running_changes_nothing_and_is_the_owners_alone(server_url, fake_build):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    idle_status, idle = _call(url=f"{server_url}/api/projects/{folder}/full-video/stop", method="POST", body={},
                              cookie=admin_cookie)
    other_status, _ = _call(url=f"{server_url}/api/projects/{folder}/full-video/stop", method="POST", body={}, cookie=sara_cookie)

    assert (idle_status, idle["status"]) == (200, "idle") and other_status == 403


def test_another_users_project_has_no_full_video(server_url, fake_build):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    start_status, _ = _call(url=f"{server_url}/api/projects/{folder}/full-video", method="POST", body={}, cookie=sara_cookie)
    read_status, _ = _call(url=f"{server_url}/api/projects/{folder}/full-video", cookie=sara_cookie)

    assert (start_status, read_status) == (403, 403)


def test_the_run_folder_names_match_d2vs_own():
    source = (repo_paths.D2V_DIR / "src" / "models" / "output_contract.py").read_text(encoding="utf-8")
    finalize = (repo_paths.D2V_DIR / "src" / "graph" / "nodes" / "finalize_run_node.py").read_text(encoding="utf-8")

    assert re.search(rf'ASSEMBLY_DIR_NAME = "{full_video_service.RUN_FOLDER_WORK_DIR}"', source)
    assert re.search(rf'PRESENTER_DIR_NAME = "{full_video_service.RUN_FOLDER_CLIP_DIR}"', finalize)
    assert subprocess.run(["ffprobe", "-version"], capture_output=True).returncode == 0
