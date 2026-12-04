"""Way C, the full video: the whole project made by the program's own build on this machine, with the voice, every scene
drawn at full size, and each scene's presenter face TALKING (made on the first machine of the build profile's hosts
that answers, about 20 seconds of work for each second of video on an NVIDIA card), in the corner, shape and size the
project chose; a scene whose avatar is none shows no face. The build is
`mvs build --project <project.json> --talking --profile studio-full`, run as a child process whose printed lines say
how far it is. A face that cannot be made stops the build with the machine's reason and no video is made, never a still
photo in its place. A talking clip already made for the same face and voice is kept in the project and not made again.
The user can stop a running video: the build and every program it started are ended, the job reads `stopped`, and the
next build goes on in the same run folder from what was already drawn and made."""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import repo_paths

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
import config  # noqa: E402  (found through the program's `src/` folder added just above)

FULL_DIR_NAME = "full"                                    # under the project's folder: the videos, their run folders, the cache
CLIP_CACHE_NAME = "cache"                                 # under it: the talking clips kept for the next build
VIDEO_PATTERN = re.compile(r"^video-(\d+)\.mp4$")
BUILD_PROFILE_VARIABLE = "MVS_FULL_BUILD_PROFILE"         # names another settings file: `studio-full-here` makes the faces on the studio's own machine
BUILD_PROFILE = os.environ.get(BUILD_PROFILE_VARIABLE, "studio-full")   # the program's settings file `playbook.<name>.json`
BUILD_SCRIPT_VARIABLE = "MVS_FULL_BUILD_SCRIPT"           # a script run in place of the program's build, for the studio's own tests
BUILD_TIMEOUT_SECONDS = 4 * 3600                          # about 20 s of work per second of video; past this it is stuck
STOPPED_MESSAGE = "Stopped"                               # what a stopped job says; the page shows it as it is
STOP_GRACE_SECONDS = 5                                   # after the stop request a program that has not ended is killed (the studio's own choice)
RUN_FOLDER_WORK_DIR = "06_assembly"                       # the program's assembly folder inside a run folder (`output_contract`)
RUN_FOLDER_CLIP_DIR = "presenter"                         # inside it: the talking clips (`finalize_run_node.PRESENTER_DIR_NAME`)
NO_AVATAR = "none"
REASON_LINE_MARKERS = (" failed:", "refused by the checks")   # the build's own lines that say why it stopped
HELP_LINK_PREFIX = "For further information visit"           # the settings checker's last line: a link, never the reason
ERROR_CLASS_PATTERN = re.compile(r"^(?:[A-Za-z_][\w]*\.)*[A-Za-z_]\w*(?:Error|Exception|Unavailable): ")  # "a.b.SomeError: "
SERVER_DID_NOT_ANSWER_PATTERN = re.compile(r"https?://([^/\s]+)/v1/([\w/]+) did not answer: ?(.*)$")
SERVER_KIND_DICT = {"audio/speech": "The voice server", "audio/transcriptions": "The speech-to-text server",
                    "chat/completions": "The language model server", "images/generations": "The picture server"}

JOB_LOCK = threading.Lock()                               # guards JOB_DICT
JOB_DICT: dict[str, dict] = {}                            # project folder -> its newest full-video job's state
THREAD_DICT: dict[str, threading.Thread] = {}             # project folder -> the thread of its newest job
RUN_LOCK = threading.Lock()                               # one full video drawn at a time: Chromium and FFmpeg share this Mac
VOICE_ONLY_FLAG = "--voice-only"                          # the build speaks every animation and stops before the drawing
VOICE_WHILE_WAITING_MESSAGE = "Speaking the voice while the video before this one is made"
VOICE_READY_MESSAGE = "The voice is ready; waiting for the video before this one to finish"
SPEECH_URL_VARIABLE = "PB_PROVIDERS__SPEECH__URL"           # the build reads its speech server from this variable
TRANSCRIPTION_URL_VARIABLE = "PB_PROVIDERS__TRANSCRIPTION__URL"   # and the server that writes down what the voice said
CHILD_DICT: dict[str, subprocess.Popen] = {}              # project folder -> the build running now (guarded by JOB_LOCK)
KILL_TIMER_DICT: dict[str, threading.Timer] = {}          # project folder -> the timer that kills what a stop did not end (guarded by JOB_LOCK)

PHASE_SPEAK, PHASE_DRAW, PHASE_FACE, PHASE_JOIN, PHASE_DONE = "voice", "draw", "face", "join", "done"
_SCENE_LINE = re.compile(r"^\s*scene (\d+) of (\d+): ")
_PHASE_SIX_LINE = re.compile(r"^phase 6: ")
_FACE_START_LINE = re.compile(r"^\s*presenter: \S+ \((on )?([^)]+)\)")
_FACE_MADE_LINE = re.compile(r"^\s+made in \d+ s")
_SCENE_PHASE_LINE = "phase 5: drawing the scenes"


def build_command(project_file: Path,
                  output_file: Path,
                  is_voice_only: bool = False) -> list[str]:
    """Give me the command that makes the video: d2v's build with the talking face, or the script the tests name; with
    `is_voice_only`, the build speaks every animation and stops before the drawing."""

    voice_only = [VOICE_ONLY_FLAG] if is_voice_only else []
    script = os.environ.get(BUILD_SCRIPT_VARIABLE)
    if script:
        return [sys.executable, script, str(project_file), str(output_file), *voice_only]

    return [sys.executable, str(repo_paths.D2V_DIR / "main.py"), "build", "--project", str(project_file), "--output",
            str(output_file), "--talking", "--profile", BUILD_PROFILE, *voice_only]


def count_talking_scenes(project: dict) -> int:
    """Give me how many scenes show an avatar, so how many faces the build makes."""

    return sum(1 for scene in project["scenes"] if (scene.get("avatar") or {}).get("shape", NO_AVATAR) != NO_AVATAR)


def choose_output_file(full_dir: Path) -> Path:
    """Give me the video the next build writes: the newest `video-N.mp4` whose build never finished (its run folder is
    there, its video is not), so that build goes on with what it made; else the next number. A finished video is never
    written over."""

    full_dir.mkdir(parents=True, exist_ok=True)
    number_list = sorted({int(match.group(1)) for path in full_dir.iterdir()
                          for match in [re.match(r"^video-(\d+)(?:\.mp4)?$", path.name)] if match})
    if not number_list:
        return full_dir / "video-1.mp4"
    newest = number_list[-1]
    if (full_dir / f"video-{newest}.mp4").is_file():
        return full_dir / f"video-{newest + 1}.mp4"

    return full_dir / f"video-{newest}.mp4"


def find_video(project_folder: str,
               projects_dir: Path) -> Path | None:
    """Give me the project's newest finished full video, or None when none was made."""

    full_dir = projects_dir / project_folder / FULL_DIR_NAME
    if not full_dir.is_dir():
        return None
    found = sorted((int(match.group(1)), path) for path in full_dir.iterdir()
                   for match in [VIDEO_PATTERN.match(path.name)] if match and path.is_file())

    return found[-1][1] if found else None


def _seed_clip_cache(cache_dir: Path,
                     output_file: Path) -> None:
    """Put the talking clips already made for this project into the build's run folder, where the assembly looks for them
    by face and voice, so a face whose voice did not change is not made again."""

    if not cache_dir.is_dir():
        return
    target_dir = output_file.with_suffix("") / RUN_FOLDER_WORK_DIR / RUN_FOLDER_CLIP_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    for clip in cache_dir.glob("*.mp4"):
        if not (target_dir / clip.name).exists():
            shutil.copy2(clip, target_dir / clip.name)


def _keep_made_clips(cache_dir: Path,
                     output_file: Path) -> None:
    """Keep every talking clip the build made in the project, also when the build stopped part way."""

    made_dir = output_file.with_suffix("") / RUN_FOLDER_WORK_DIR / RUN_FOLDER_CLIP_DIR
    if not made_dir.is_dir():
        return
    cache_dir.mkdir(parents=True, exist_ok=True)
    for clip in made_dir.glob("*.mp4"):
        if not (cache_dir / clip.name).exists() and ".part" not in clip.name:
            shutil.copy2(clip, cache_dir / clip.name)


def read_progress(line_list: list[str],
                  face_total: int,
                  scene_total: int) -> dict:
    """Give me how far the build is from the lines it printed: the phase, how many of its parts are done of how many,
    and a sentence saying what it is doing."""

    phase, done, total, message = PHASE_SPEAK, 0, scene_total, "Speaking the scenes"
    face_done, face_machine, is_assembling = 0, "", False
    for line in line_list:
        if line.strip() == _SCENE_PHASE_LINE:
            phase, done, total, message = PHASE_DRAW, 0, scene_total, "Drawing the scenes"
        scene_match = _SCENE_LINE.match(line)
        if scene_match:
            phase, done, total = PHASE_DRAW, int(scene_match.group(1)) - 1, int(scene_match.group(2))
            message = f"Drawing scene {scene_match.group(1)} of {scene_match.group(2)}"
        if _PHASE_SIX_LINE.match(line):
            is_assembling = True
        face_match = _FACE_START_LINE.match(line)
        if face_match:
            face_machine = face_match.group(2) if face_match.group(1) else ""
        if _FACE_MADE_LINE.match(line):
            face_done += 1
        if is_assembling:
            if face_total and face_done < face_total:
                where = f" on the {_say_machine(face_machine)}" if face_machine else ""
                phase, done, total = PHASE_FACE, face_done, face_total
                message = f"Making the talking face {face_done + 1} of {face_total}{where}"
            else:
                phase, done, total, message = PHASE_JOIN, 0, 1, "Joining the video"

    return {"phase": phase, "done": done, "total": total, "message": message}


def build_environment(environment: dict[str, str],
                      speech_url: str,
                      transcription_url: str = "") -> dict[str, str]:
    """Give me the build's environment: this one, its output unbuffered, and the studio's voice server named for speech
    and for writing down what the voice said, so the full video speaks and checks its lines through the same server the
    preview does; a server the environment already names is kept."""

    built = {**environment, "PYTHONUNBUFFERED": "1"}
    for variable, url in ((SPEECH_URL_VARIABLE, speech_url), (TRANSCRIPTION_URL_VARIABLE, transcription_url)):
        if url and not built.get(variable):
            built[variable] = url

    return built


def load_machine_name_dict(profile_name: str) -> dict[str, str]:
    """Give me each host's SSH destination with the name the build profile gives it, read from `playbook.<name>.json`
    and this machine's `playbook.<name>.local.json` on top; a host with no name is left out."""

    profile_settings = config.merge_settings(base=config.read_settings_file(config.build_profile_path(profile_name)),
                                             overlay=config.read_settings_file(config.build_private_profile_path(profile_name)))
    host_list = [*profile_settings.get("presenter", {}).get("hosts", []),
                 *profile_settings.get("image", {}).get("hosts", [])]

    return {host["ssh"]: host["name"] for host in host_list if host.get("name")}


MACHINE_NAME_DICT = load_machine_name_dict(profile_name=BUILD_PROFILE)   # SSH destination -> the name the user gave the machine


def _say_machine(name: str) -> str:
    """The machine's name as the user gave it in the build profile; else its SSH destination with spaces for dashes."""

    return MACHINE_NAME_DICT.get(name, name.replace("-", " "))


def find_settings_error(line_list: list[str]) -> str:
    """Give me a settings file's refused entry in plain words ("A settings file holds presenter.hosts, which the program
    does not know: Extra inputs are not permitted"), read from the checker's own lines; "" when there is none."""

    for index, line in enumerate(line_list):
        if "validation error for Settings" in line and index + 2 < len(line_list):
            key = line_list[index + 1].strip()
            problem = line_list[index + 2].strip().split(" [type=")[0]
            return f"a settings file holds {key}, which the program refuses: {problem}"

    return ""


def find_failure_reason(line_list: list[str],
                        exit_code: int) -> str:
    """Give me why the build failed, in the words of the last of its lines that says so; its last lines when none does."""

    reason_line = next((line.strip() for line in reversed(line_list)
                        if any(marker in line for marker in REASON_LINE_MARKERS)), "")
    if not reason_line:
        reason_line = find_settings_error(line_list)
    if not reason_line:
        reason_line = next((line.strip() for line in reversed(line_list)
                            if line.strip() and not line.strip().startswith(HELP_LINK_PREFIX)), "")
    if not reason_line:
        return f"The build ended with code {exit_code} and printed nothing"
    reason = re.sub(r"^phase \d+ failed: ", "", reason_line)
    reason = ERROR_CLASS_PATTERN.sub("", reason)         # a traceback's last line: the program's class path is no reason
    reason = SERVER_DID_NOT_ANSWER_PATTERN.sub(
        lambda found: f"{SERVER_KIND_DICT.get(found.group(2), 'A model server')} at {found.group(1)} stopped answering"
                      + (f" ({found.group(3).rstrip('.')[:1].lower()}{found.group(3).rstrip('.')[1:]})"
                         if found.group(3) else ""), reason)
    reason = reason.replace("here: ", "this Mac: ")
    for address, name in MACHINE_NAME_DICT.items():                         # a machine's name, not the address ssh printed
        reason = re.sub(rf"(^|; ){re.escape(address)}: ", rf"\1the {name}: ", reason)

    return reason[:1].upper() + reason[1:]


def _end_programs(process_group: int,
                  signal_number: int) -> None:
    """Send the signal to every program of the build's group (the build, FFmpeg, the browser, ssh)."""

    if not hasattr(os, "killpg"):      # Windows has no process groups: end the build and every program it started
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process_group)], check=False, capture_output=True)
        return
    try:
        os.killpg(process_group, signal_number)
    except ProcessLookupError:          # every program of the group has already ended
        pass


def _end_build(project_folder: str,
               child: subprocess.Popen) -> None:
    """Ask every program of the build to end, and kill the ones that have not ended after the grace time. The caller holds
    JOB_LOCK."""

    _end_programs(process_group=child.pid, signal_number=signal.SIGTERM)
    kill_timer = threading.Timer(STOP_GRACE_SECONDS, _end_programs, args=(child.pid, signal.SIGKILL))
    kill_timer.daemon = True
    KILL_TIMER_DICT[project_folder] = kill_timer
    kill_timer.start()


def _run_build(job: dict,
               project: dict,
               projects_dir: Path,
               is_voice_only: bool = False) -> bool:
    """Run the build as a child process and keep the job's progress up to date from its lines; the job ends `done` with the
    video's length and how long it took, `failed` with the build's own reason, or `stopped` when the owner stopped it.
    With `is_voice_only` the build only speaks, and the job stays running with the voice ready. Give me whether the
    build ended well."""

    folder = project["folder"]
    project_dir = projects_dir / folder
    full_dir = project_dir / FULL_DIR_NAME
    cache_dir = full_dir / CLIP_CACHE_NAME
    face_total = count_talking_scenes(project)
    scene_total = len(project["scenes"])
    output_file = choose_output_file(full_dir)
    _seed_clip_cache(cache_dir=cache_dir, output_file=output_file)
    log_path = output_file.with_suffix(".log")
    line_list: list[str] = []
    started = time.monotonic()
    with JOB_LOCK:
        job.update({"startedAt": time.time(), "video": output_file.name})
    command = build_command(project_file=project_dir / "project.json", output_file=output_file,
                            is_voice_only=is_voice_only)
    environment = build_environment(environment=dict(os.environ), speech_url=config.settings.providers.speech.url,
                                    transcription_url=config.settings.providers.transcription.url)
    with log_path.open("a", encoding="utf-8") as log_file:
        child = subprocess.Popen(command, cwd=repo_paths.D2V_DIR, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                                 start_new_session=True)       # its own group, so a stop reaches every program it starts
        with JOB_LOCK:
            CHILD_DICT[folder] = child
            if job.get("isStopRequested"):                    # the owner pressed Stop while the build was starting
                _end_build(project_folder=folder, child=child)
        deadline = threading.Timer(BUILD_TIMEOUT_SECONDS, child.kill)
        deadline.start()
        try:
            for line in child.stdout:
                text = line.rstrip("\n")
                log_file.write(text + "\n")
                log_file.flush()
                line_list.append(text)
                progress = read_progress(line_list=line_list, face_total=face_total, scene_total=scene_total)
                with JOB_LOCK:
                    job.update(progress)
            exit_code = child.wait()
        finally:
            deadline.cancel()
            with JOB_LOCK:
                CHILD_DICT.pop(folder, None)
                kill_timer = KILL_TIMER_DICT.pop(folder, None)
            if kill_timer is not None:
                kill_timer.cancel()
    _keep_made_clips(cache_dir=cache_dir, output_file=output_file)
    if is_voice_only and exit_code == 0 and not job.get("isStopRequested"):
        with JOB_LOCK:
            job.update({"message": VOICE_READY_MESSAGE})
        return True
    if exit_code == 0 and output_file.is_file():
        seconds = measure_seconds(output_file)
        work_seconds = round(time.monotonic() - started, 1)
        with JOB_LOCK:
            job.update({"status": "done", "phase": PHASE_DONE, "done": 1, "total": 1, "message": "The video is ready",
                        "videoSeconds": seconds, "workSeconds": work_seconds, "faceCount": face_total,
                        "workPerVideoSecond": round(work_seconds / seconds, 2) if seconds else 0.0})
        return True
    with JOB_LOCK:
        if job.get("isStopRequested"):
            job.update({"status": "stopped", "message": STOPPED_MESSAGE})
            return False
        job.update({"status": "failed", "message": find_failure_reason(line_list=line_list, exit_code=exit_code)})
    return False


def measure_seconds(video: Path) -> float:
    """Give me the video's length in seconds, read by FFmpeg's own probe; 0.0 when it cannot be read."""

    shown = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                           capture_output=True, text=True)
    try:
        return round(float(shown.stdout.strip()), 2)
    except ValueError:
        return 0.0


def _run_job(job: dict,
             project: dict,
             projects_dir: Path) -> None:
    try:
        if RUN_LOCK.locked():       # another video is being made: speak this one's voice meanwhile (it runs on the voice
            with JOB_LOCK:          # server, not the drawing), so only the drawing waits its turn
                is_stopped = bool(job.get("isStopRequested"))
                if not is_stopped:
                    job.update({"message": VOICE_WHILE_WAITING_MESSAGE})
            if is_stopped or not _run_build(job=job, project=project, projects_dir=projects_dir, is_voice_only=True):
                return
        with JOB_LOCK:
            if not job.get("isStopRequested") and job.get("message") != VOICE_READY_MESSAGE:
                job.update({"message": "Waiting for the video made before this one"})
        with RUN_LOCK:
            with JOB_LOCK:
                is_stopped_while_waiting = bool(job.get("isStopRequested"))
            if not is_stopped_while_waiting:
                _run_build(job=job, project=project, projects_dir=projects_dir)
    except Exception as error:      # any failure is the owner's to read, never a silent hang of the page's progress
        with JOB_LOCK:
            job.update({"status": "failed", "message": str(error) or error.__class__.__name__})


def start_full_video(project: dict,
                     projects_dir: Path) -> dict:
    """Start the project's full video in the background and give back its job; one of this project that is still running
    is handed back as it is, never started twice."""

    with JOB_LOCK:
        running = JOB_DICT.get(project["folder"])
        if running and running["status"] == "running":
            return dict(running)
        faces = count_talking_scenes(project)
        job = {"status": "running", "phase": PHASE_SPEAK, "done": 0, "total": len(project["scenes"]),
               "message": "Starting", "sceneCount": len(project["scenes"]), "faceCount": faces}
        JOB_DICT[project["folder"]] = job
    thread = threading.Thread(target=_run_job, args=(job, project, projects_dir), daemon=True)
    THREAD_DICT[project["folder"]] = thread
    thread.start()

    return dict(job)


def stop_full_video(project_folder: str,
                    projects_dir: Path) -> dict:
    """Stop the project's running full video: the build and every program it started are ended and the job then reads
    `stopped`. A job that waits for the video made before it ends at once. With no video running, nothing changes."""

    with JOB_LOCK:
        job = JOB_DICT.get(project_folder)
        if job is None or job["status"] != "running":
            is_running = False
        else:
            is_running = True
            job["isStopRequested"] = True
            child = CHILD_DICT.get(project_folder)
            if child is None:                       # no build started yet: there is nothing to end, the job is stopped now
                job.update({"status": "stopped", "message": STOPPED_MESSAGE})
            else:
                job["message"] = "Stopping"
                _end_build(project_folder=project_folder, child=child)
        answer = dict(job) if is_running else None
    if answer is None:
        return read_job(project_folder=project_folder, projects_dir=projects_dir)

    return answer


def wait_for_job(project_folder: str) -> None:
    """Return when the project's newest full-video job has ended; for the tests (the page asks how far it is instead)."""

    thread = THREAD_DICT.get(project_folder)
    if thread is not None:
        thread.join()


def read_job(project_folder: str,
             projects_dir: Path) -> dict:
    """Give me the project's newest full-video job with the seconds it has run; with none since the server started, the
    video made earlier if one is on disk, else an idle job."""

    with JOB_LOCK:
        job = JOB_DICT.get(project_folder)
        if job:
            copy = dict(job)
            if copy["status"] == "running" and "startedAt" in copy:
                copy["elapsedSeconds"] = int(time.time() - copy["startedAt"])

            return copy
    video = find_video(project_folder=project_folder, projects_dir=projects_dir)
    if video is not None:
        return {"status": "done", "phase": PHASE_DONE, "done": 1, "total": 1, "message": "The last full video",
                "video": video.name}

    return {"status": "idle", "phase": "", "done": 0, "total": 0, "message": ""}
