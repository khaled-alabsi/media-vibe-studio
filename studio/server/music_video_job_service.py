"""The music video's jobs: each tool of `mvs music-video ACTION` the page offers, run as a child process of the program in the
background, so a job that takes minutes or an hour goes on while the user leaves the page and comes back. The page starts a job
(`POST .../jobs`), asks how every job is (`GET` of the music video), and stops one. The files a job reads are named by the
workspace's list, and the file it writes is named by the studio and put in the list when the job has ended well.

The program's own command is the one that runs, so the page and the command line do the same work, print the same lines (the
licence warning of Vidu S3 Avatar among them) and fail with the same reasons. `MVS_MUSIC_VIDEO_SCRIPT` names a script run in its
place, for the studio's own tests."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import music_video_workspace_service as workspace_service
import process_group_service
import repo_paths
from studio_errors import StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

from services import music_clip_spec_service  # noqa: E402  the spec's defaults and its check
from services import singer_mask_service  # noqa: E402  the mask's default sizes
from services import video_generation_service  # noqa: E402  the video models and their limits

SCRIPT_VARIABLE = "MVS_MUSIC_VIDEO_SCRIPT"                # a script run in place of the program's command, for the studio's own tests
JOBS_DIR_NAME = "jobs"                                    # under the workspace: one record and one log of lines for each job
WORK_DIR_NAME = "work"                                    # under the workspace: what the renderer keeps while it draws
JOB_TIMEOUT_SECONDS = 4 * 3600                            # a shot takes 13 minutes and a render a few; past this a job is stuck
STOP_GRACE_SECONDS = 5                                    # after the stop request a program that has not ended is killed
TAIL_LINE_COUNT = 12                                      # how many of a job's last lines the page gets
FRAME_SECONDS_LONGEST = 0.2                               # a frame takes 0.12 to 0.2 s at 1080 x 1920, measured on the owner's Mac (music_clip_render_service.py)
STILLS_MOST = 12                                          # the most pictures of single seconds a render writes
HEAVY_ACTION_LIST = ("mouth", "join", "render", "make")   # these load this computer's processor and browser: one at a time
STOPPED_MESSAGE = "Stopped"
RESTARTED_MESSAGE = "The studio was stopped while this job ran. Start it again."
TINT_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")           # the glass colour the spec's contract takes
ERROR_PREFIX = re.compile(r"^music-video [a-z-]+: ")      # how the program's command starts the line that says why it failed
RESULT_PATH_SUFFIX = re.compile(r"\s*->\s.*$")            # `... -> /the/computers/path`: the page shows the sentence, not the path
STEP_PATTERN = re.compile(r"^(\d)\. ")                    # `make` numbers its steps 1 to 5
MAKE_STEP_COUNT = 5                                       # beats, voice split, mouths, spec, render (music_video_command._run_make)

JOB_LOCK = threading.Lock()                               # guards JOB_DICT, CHILD_DICT and KILL_TIMER_DICT
HEAVY_LOCK = threading.Lock()                             # one heavy job at a time on this computer
JOB_DICT: dict[str, dict[str, dict]] = {}                 # workspace folder -> job id -> the job's state
THREAD_DICT: dict[tuple[str, str], threading.Thread] = {}   # (workspace folder, job id) -> its thread
CHILD_DICT: dict[tuple[str, str], subprocess.Popen] = {}
KILL_TIMER_DICT: dict[tuple[str, str], threading.Timer] = {}


def _build_path(workspace_dir: Path,
                name: str) -> str:
    """Give me the whole path of the workspace's file `name`, which the program's command is given."""

    return str(workspace_dir / workspace_service.FILES_DIR_NAME / name)


def _find_file(workspace_dir: Path,
               request: dict,
               key: str,
               kind_list: list[str],
               words: str) -> str:
    """Give me the name of the file the request names under `key`, which must be a file of the workspace of one of the kinds; the
    error says in `words` what the user has to pick."""

    name = str(request.get(key) or "")
    if not name:
        raise StudioRequestError(f"Pick {words} first.")
    entry = workspace_service.find_entry(workspace_dir=workspace_dir, name=name)
    if entry is None or entry["kind"] not in kind_list:
        raise StudioRequestError(f"\"{name}\" is not {words}. Pick one from the list.")

    return name


def _find_optional_file(workspace_dir: Path,
                        request: dict,
                        key: str,
                        kind_list: list[str],
                        words: str) -> str:
    """Give me the name of the file the request names under `key`, or "" when it names none."""

    if not request.get(key):
        return ""

    return _find_file(workspace_dir=workspace_dir, request=request, key=key, kind_list=kind_list, words=words)


def _find_file_list(workspace_dir: Path,
                    request: dict,
                    key: str,
                    kind_list: list[str],
                    words: str) -> list[str]:
    """Give me the names of the files the request lists under `key`, in its order, each a file of the workspace of one of the kinds."""

    name_list = request.get(key)
    if not isinstance(name_list, list) or not name_list:
        raise StudioRequestError(f"Pick {words} first.")

    return [_find_file(workspace_dir=workspace_dir, request={"name": name}, key="name", kind_list=kind_list, words=words)
            for name in name_list]


def _read_number(request: dict,
                 key: str,
                 words: str,
                 default: float,
                 low: float,
                 high: float,
                 is_whole: bool = False) -> float:
    """Give me the number the request gives under `key`, or `default` when it gives none; StudioRequestError saying what it must be."""

    value = request.get(key)
    if value is None or value == "":
        return default
    try:
        number = int(value) if is_whole else float(value)
    except (TypeError, ValueError) as not_a_number:
        raise StudioRequestError(f"{words} must be a number.") from not_a_number
    if not low <= number <= high:
        raise StudioRequestError(f"{words} must be between {low:g} and {high:g}.")

    return number


def _read_drops(request: dict) -> int:
    return int(_read_number(request=request, key="drops", words="The number of effects for the loudest jumps", is_whole=True,
                            default=music_clip_spec_service.MAX_DROP_COUNT, low=0, high=music_clip_spec_service.MAX_DROP_COUNT))


def _read_tint_list(request: dict) -> list[str]:
    tint_list = [str(tint) for tint in request.get("tints") or []]
    for tint in tint_list:
        if not TINT_PATTERN.match(tint):
            raise StudioRequestError(f"The glass colour \"{tint}\" is not a colour like the ones the colour box gives. Pick it again.")

    return tint_list


def _read_still_argument_list(request: dict) -> list[str]:
    """Give me `--stills` and the seconds the request asks a picture of, or nothing when it asks for none."""

    second_list = [_read_number(request={"second": second}, key="second", words="A second for a picture", default=0, low=0, high=36000)
                   for second in request.get("stills") or []]
    if len(second_list) > STILLS_MOST:
        raise StudioRequestError(f"A render writes at most {STILLS_MOST} pictures of single seconds. Ask for fewer.")

    return ["--stills", *[f"{second:g}" for second in second_list]] if second_list else []


def _plan_beats(workspace_dir: Path,
                request: dict) -> dict:
    song = _find_file(workspace_dir=workspace_dir, request=request, key="song", kind_list=[workspace_service.SONG], words="a song")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="beats", ending=".json")

    return {"title": f"Finding the beats and the loudest jumps of {song}", "output": output, "kind": workspace_service.BEATS,
            "uses": {"song": song},
            "argument_list": ["--song", _build_path(workspace_dir=workspace_dir, name=song), "--drops", str(_read_drops(request=request))]}


def _plan_split_voice(workspace_dir: Path,
                      request: dict) -> dict:
    song = _find_file(workspace_dir=workspace_dir, request=request, key="song", kind_list=[workspace_service.SONG], words="a song")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="voice", ending=".wav")

    return {"title": f"Splitting the voice of {song} from its music on the model server", "output": output,
            "kind": workspace_service.VOICE, "uses": {"song": song},
            "argument_list": ["--song", _build_path(workspace_dir=workspace_dir, name=song)]}


def _plan_sing(workspace_dir: Path,
               request: dict) -> dict:
    picture = _find_file(workspace_dir=workspace_dir, request=request, key="face", kind_list=[workspace_service.PICTURE],
                         words="the singer's picture")
    if request.get("listening"):
        output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="listening", ending=".mp4")

        return {"title": f"Making the singer listen with her mouth closed, from {picture}", "output": output,
                "kind": workspace_service.LISTENING_CLIP, "uses": {"picture": picture},
                "argument_list": ["--face", _build_path(workspace_dir=workspace_dir, name=picture), "--listening"]}
    voice = _find_file(workspace_dir=workspace_dir, request=request, key="voice", kind_list=[workspace_service.VOICE],
                       words="the song's voice")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="singing", ending=".mp4")

    return {"title": f"Making the singer sing {voice}, from {picture}", "output": output, "kind": workspace_service.SINGING_CLIP,
            "uses": {"picture": picture, "voice": voice},
            "argument_list": ["--face", _build_path(workspace_dir=workspace_dir, name=picture), "--voice",
                              _build_path(workspace_dir=workspace_dir, name=voice)]}


def _plan_mouth(workspace_dir: Path,
                request: dict) -> dict:
    singing = _find_file(workspace_dir=workspace_dir, request=request, key="singing", kind_list=[workspace_service.SINGING_CLIP],
                         words="the singing clip")
    listening = _find_file(workspace_dir=workspace_dir, request=request, key="listeningClip", kind_list=[workspace_service.LISTENING_CLIP],
                           words="the listening clip")
    voice = _find_file(workspace_dir=workspace_dir, request=request, key="voice", kind_list=[workspace_service.VOICE],
                       words="the song's voice")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="closed", ending=".mp4")

    return {"title": f"Closing the singer's mouth wherever the voice is silent in {singing}", "output": output,
            "kind": workspace_service.CLOSED_CLIP, "uses": {"singing": singing, "listening": listening, "voice": voice},
            "argument_list": ["--singing", _build_path(workspace_dir=workspace_dir, name=singing), "--listening-clip",
                              _build_path(workspace_dir=workspace_dir, name=listening), "--voice",
                              _build_path(workspace_dir=workspace_dir, name=voice)]}


def _plan_mask(workspace_dir: Path,
               request: dict) -> dict:
    picture = _find_file(workspace_dir=workspace_dir, request=request, key="picture", kind_list=[workspace_service.PICTURE],
                         words="the singer's picture")
    grow = int(_read_number(request=request, key="grow", words="How far the mask reaches past her", is_whole=True,
                            default=singer_mask_service.GROW_PIXELS, low=0, high=200))
    soften = int(_read_number(request=request, key="soften", words="How far the mask's edge fades", is_whole=True,
                              default=singer_mask_service.SOFTEN_PIXELS, low=0, high=100))
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="mask", ending=".png")

    return {"title": f"Making the grey mask of {picture}", "output": output, "kind": workspace_service.MASK, "uses": {"picture": picture},
            "argument_list": ["--picture", _build_path(workspace_dir=workspace_dir, name=picture), "--grow", str(grow), "--soften", str(soften)]}


def _read_shot_size(request: dict) -> str:
    size = str(request.get("size") or video_generation_service.DEFAULT_SIZE)
    try:
        video_generation_service.parse_size(size=size)
    except ValueError as refused:
        raise StudioRequestError(str(refused)) from refused

    return size


def _plan_shot(workspace_dir: Path,
               request: dict) -> dict:
    prompt = str(request.get("prompt") or "").strip()
    if not prompt:
        raise StudioRequestError("Write what the shot shows first.")
    model = str(request.get("model") or video_generation_service.VACE_MODEL.name)
    model_name_list = [spec.name for spec in video_generation_service.VIDEO_MODEL_LIST]
    if model not in model_name_list:
        raise StudioRequestError(f"\"{model}\" is not a video model of the studio. Pick {' or '.join(model_name_list)}.")
    argument_list = [f"--prompt={prompt}", f"--model={model}", f"--negative-prompt={str(request.get('negativePrompt') or '').strip()}"]
    uses = {}
    if model in video_generation_service.REFERENCE_MODEL_NAME_LIST:
        picture = _find_file(workspace_dir=workspace_dir, request=request, key="face", kind_list=[workspace_service.PICTURE],
                             words="the singer's picture, which this model needs")
        argument_list += ["--face", _build_path(workspace_dir=workspace_dir, name=picture)]
        uses["picture"] = picture
    seconds = _read_number(request=request, key="seconds", words="The shot's length in seconds", default=video_generation_service.MAX_SECONDS,
                           low=1, high=video_generation_service.MAX_SECONDS)
    seed = int(_read_number(request=request, key="seed", words="The seed", default=video_generation_service.DEFAULT_SEED, low=0,
                            high=2 ** 31 - 1, is_whole=True))
    argument_list += ["--seconds", f"{seconds:g}", "--size", _read_shot_size(request=request), "--seed", str(seed)]
    model_path = str(request.get("modelPath") or "").strip()
    if model_path:
        argument_list.append(f"--model-path={model_path}")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="shot", ending=".mp4")

    return {"title": f"Making a {seconds:g} s shot with {model} on the model server", "output": output, "kind": workspace_service.SHOT,
            "uses": uses, "argument_list": argument_list}


def _plan_join(workspace_dir: Path,
               request: dict) -> dict:
    song = _find_file(workspace_dir=workspace_dir, request=request, key="song", kind_list=[workspace_service.SONG], words="a song")
    shot_list = _find_file_list(workspace_dir=workspace_dir, request=request, key="shots",
                                kind_list=[workspace_service.SHOT, workspace_service.SINGING_CLIP, workspace_service.CLOSED_CLIP],
                                words="the shots to join")
    beats = _find_optional_file(workspace_dir=workspace_dir, request=request, key="beats", kind_list=[workspace_service.BEATS],
                                words="a beats file")
    song_start = _read_number(request=request, key="songStart", words="The second of the song the clip starts at", default=0, low=0, high=36000)
    argument_list = ["--song", _build_path(workspace_dir=workspace_dir, name=song), "--shots",
                     *[_build_path(workspace_dir=workspace_dir, name=shot) for shot in shot_list], "--song-start", f"{song_start:g}"]
    if beats:
        argument_list += ["--beats", _build_path(workspace_dir=workspace_dir, name=beats)]
    if request.get("maxSeconds"):
        longest = _read_number(request=request, key="maxSeconds", words="The longest the clip may last", default=0, low=1, high=36000)
        argument_list += ["--max-seconds", f"{longest:g}"]
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="joined", ending=".mp4")

    return {"title": f"Joining {len(shot_list)} shots on the strong beats of {song}", "output": output, "kind": workspace_service.JOINED_CLIP,
            "uses": {"song": song, "shots": shot_list}, "argument_list": argument_list}


def _read_face_argument_list(workspace_dir: Path,
                             request: dict) -> tuple[list[str], list[str]]:
    """Give me the singer's clips the request lists (the arguments and the names), with the glass colours when it gives them."""

    face_list = _find_file_list(workspace_dir=workspace_dir, request=request, key="faces",
                                kind_list=[workspace_service.SINGING_CLIP, workspace_service.CLOSED_CLIP], words="the singer's clips")
    argument_list = ["--faces", *[_build_path(workspace_dir=workspace_dir, name=face) for face in face_list]]
    tint_list = _read_tint_list(request=request)
    if tint_list:
        argument_list += ["--tints", *tint_list]

    return argument_list, face_list


def _read_picture_argument_list(workspace_dir: Path,
                                request: dict) -> list[str]:
    argument_list = []
    for key, flag, words in (("pictureBar", "--picture-bar", "the bar's picture"), ("pictureStreet", "--picture-street", "the street's picture")):
        picture = _find_optional_file(workspace_dir=workspace_dir, request=request, key=key, kind_list=[workspace_service.PICTURE],
                                      words=words)
        if picture:
            argument_list += [flag, _build_path(workspace_dir=workspace_dir, name=picture)]

    return argument_list


def _plan_plan(workspace_dir: Path,
               request: dict) -> dict:
    song = _find_file(workspace_dir=workspace_dir, request=request, key="song", kind_list=[workspace_service.SONG], words="a song")
    face_argument_list, face_list = _read_face_argument_list(workspace_dir=workspace_dir, request=request)
    beats = _find_optional_file(workspace_dir=workspace_dir, request=request, key="beats", kind_list=[workspace_service.BEATS],
                                words="a beats file")
    argument_list = ["--song", _build_path(workspace_dir=workspace_dir, name=song), *face_argument_list, "--drops",
                     str(_read_drops(request=request)), *_read_picture_argument_list(workspace_dir=workspace_dir, request=request)]
    if beats:
        argument_list += ["--beats", _build_path(workspace_dir=workspace_dir, name=beats)]
    folder_name = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="plan", ending="")

    return {"title": f"Planning the scenes of {song} from {len(face_list)} singer clip(s)", "output": f"{folder_name}/clip-spec.json",
            "kind": workspace_service.SPEC, "uses": {"song": song, "faces": face_list, "beats": beats}, "argument_list": argument_list}


def _count_spec_frames(workspace_dir: Path,
                       spec_name: str) -> float:
    """Give me how many frames a spec makes: its duration times its frames a second."""

    spec = json.loads(workspace_service.find_file_path(workspace_dir=workspace_dir, name=spec_name).read_text(encoding="utf-8-sig"))

    return float(spec["duration"] * spec["fps"])


def _plan_render(workspace_dir: Path,
                 request: dict) -> dict:
    spec = _find_file(workspace_dir=workspace_dir, request=request, key="spec", kind_list=[workspace_service.SPEC], words="the scenes' spec")
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="clip", ending=".mp4")
    work_name = output.removesuffix(".mp4")
    argument_list = ["--spec", _build_path(workspace_dir=workspace_dir, name=spec), "--work-dir",
                     str(workspace_dir / WORK_DIR_NAME / work_name), *_read_still_argument_list(request=request)]

    return {"title": f"Drawing the clip from {spec}", "output": output, "kind": workspace_service.CLIP, "uses": {"spec": spec},
            "expected_seconds": _count_spec_frames(workspace_dir=workspace_dir, spec_name=spec) * FRAME_SECONDS_LONGEST,
            "work_name": work_name, "argument_list": argument_list}


def _plan_make(workspace_dir: Path,
               request: dict) -> dict:
    song = _find_file(workspace_dir=workspace_dir, request=request, key="song", kind_list=[workspace_service.SONG], words="a song")
    face_argument_list, face_list = _read_face_argument_list(workspace_dir=workspace_dir, request=request)
    output = workspace_service.choose_output_name(workspace_dir=workspace_dir, prefix="clip", ending=".mp4")
    work_name = output.removesuffix(".mp4")
    argument_list = ["--song", _build_path(workspace_dir=workspace_dir, name=song), *face_argument_list, "--drops",
                     str(_read_drops(request=request)), "--work-dir", str(workspace_dir / WORK_DIR_NAME / work_name),
                     *_read_picture_argument_list(workspace_dir=workspace_dir, request=request)]
    optional_dict = {"--listening-clip": ("listeningClip", [workspace_service.LISTENING_CLIP], "the listening clip"),
                     "--voice": ("voice", [workspace_service.VOICE], "the song's voice"),
                     "--spec": ("spec", [workspace_service.SPEC], "the scenes' spec")}
    uses = {"song": song, "faces": face_list}
    for flag, (key, kind_list, words) in optional_dict.items():
        name = _find_optional_file(workspace_dir=workspace_dir, request=request, key=key, kind_list=kind_list, words=words)
        if name:
            argument_list += [flag, _build_path(workspace_dir=workspace_dir, name=name)]
            uses[key] = name
    argument_list += _read_still_argument_list(request=request)

    return {"title": f"Making the whole clip of {song} from {len(face_list)} singer clip(s)", "output": output,
            "kind": workspace_service.CLIP, "uses": uses, "work_name": work_name, "argument_list": argument_list}


ACTION_PLAN_DICT = {"beats": _plan_beats, "split-voice": _plan_split_voice, "sing": _plan_sing, "mouth": _plan_mouth, "mask": _plan_mask,
                    "shot": _plan_shot, "join": _plan_join, "plan": _plan_plan, "render": _plan_render, "make": _plan_make}


def build_command(action: str,
                  argument_list: list[str],
                  output_path: Path) -> list[str]:
    """Give me the command that runs the action: the program's `music-video` command, or the script the tests name."""

    script = os.environ.get(SCRIPT_VARIABLE)
    if script:
        return [sys.executable, script, action, *argument_list, "--output", str(output_path)]

    return [sys.executable, str(repo_paths.D2V_DIR / "main.py"), "music-video", action, *argument_list, "--output", str(output_path)]


def read_progress(line_list: list[str],
                  action: str) -> dict:
    """Give me how far the job is from the lines it printed: the last line as the message and, for the whole path (`make`), the step it is on."""

    shown_list = [line.strip() for line in line_list if line.strip()]
    progress = {"message": RESULT_PATH_SUFFIX.sub("", shown_list[-1]) if shown_list else "Starting"}
    if action == "make":
        step_list = [int(match.group(1)) for line in shown_list for match in [STEP_PATTERN.match(line)] if match]
        progress.update({"done": max(step_list, default=0), "total": MAKE_STEP_COUNT})

    return progress


def find_failure_reason(line_list: list[str],
                        exit_code: int) -> str:
    """Give me why the job failed in the words of the program's own line (`music-video sing: ...`), else its last line."""

    error_line = next((line.strip() for line in reversed(line_list) if ERROR_PREFIX.match(line.strip())), "")
    reason = ERROR_PREFIX.sub("", error_line) or next((line.strip() for line in reversed(line_list) if line.strip()), "")
    if not reason:
        return f"The tool ended with code {exit_code} and printed nothing."

    return reason[:1].upper() + reason[1:]


def _write_job_record(workspace_dir: Path,
                      job: dict) -> None:
    jobs_dir = workspace_dir / JOBS_DIR_NAME
    jobs_dir.mkdir(exist_ok=True)
    side_file = jobs_dir / f"{job['id']}.json.part"
    side_file.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(side_file, jobs_dir / f"{job['id']}.json")


def _keep_stills(workspace_dir: Path,
                 plan: dict) -> list[str]:
    """Copy the pictures of single seconds the renderer wrote into the work folder to the workspace's files, and give me their names."""

    work_dir = workspace_dir / WORK_DIR_NAME / plan["work_name"]
    stem = plan["output"].removesuffix(".mp4")
    still_dir = workspace_dir / workspace_service.FILES_DIR_NAME / f"{stem}-stills"
    name_list = []
    for still in sorted(work_dir.glob(f"{stem}-t*.png")):
        still_dir.mkdir(exist_ok=True)
        shutil.copyfile(still, still_dir / still.name)
        name_list.append(f"{still_dir.name}/{still.name}")

    return name_list


def _register_outputs(workspace_dir: Path,
                      plan: dict,
                      action: str) -> list[str]:
    """Put what the job made in the workspace's list and give me the names."""

    uses = {key: value for key, value in plan["uses"].items() if value}
    workspace_service.register_file(workspace_dir=workspace_dir, name=plan["output"], kind=plan["kind"], made_by=action, uses=uses)
    name_list = [plan["output"]]
    if "work_name" in plan:
        for still_name in _keep_stills(workspace_dir=workspace_dir, plan=plan):
            workspace_service.register_file(workspace_dir=workspace_dir, name=still_name, kind=workspace_service.STILL, made_by=action,
                                            uses={"clip": plan["output"]})
            name_list.append(still_name)

    return name_list


def _run_child(job: dict,
               workspace_dir: Path,
               plan: dict) -> int:
    """Run the command, keep the job's lines and progress up to date as it prints, and give me its exit code."""

    job_key = (job["folder"], job["id"])
    output_path = workspace_dir / workspace_service.FILES_DIR_NAME / plan["output"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = build_command(action=job["action"], argument_list=plan["argument_list"], output_path=output_path)
    log_path = workspace_dir / JOBS_DIR_NAME / f"{job['id']}.log"
    line_list: list[str] = []
    with log_path.open("a", encoding="utf-8") as log_file:
        child = subprocess.Popen(command, cwd=repo_paths.D2V_DIR, env={**os.environ, "PYTHONUNBUFFERED": "1"}, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                                 start_new_session=True)      # its own group, so a stop reaches every program it starts
        with JOB_LOCK:
            CHILD_DICT[job_key] = child
            if job.get("isStopRequested"):                    # the user pressed Stop while the job was starting
                KILL_TIMER_DICT[job_key] = process_group_service.schedule_kill(process_group=child.pid, grace_seconds=STOP_GRACE_SECONDS)
        deadline = threading.Timer(JOB_TIMEOUT_SECONDS, child.kill)
        deadline.start()
        try:
            for line in child.stdout:
                text = line.rstrip("\n")
                log_file.write(text + "\n")
                log_file.flush()
                line_list.append(text)
                with JOB_LOCK:
                    job.update(read_progress(line_list=line_list, action=job["action"]))
                    job["lineList"] = [shown for shown in line_list if shown.strip()][-TAIL_LINE_COUNT:]
            exit_code = child.wait()
        finally:
            deadline.cancel()
            with JOB_LOCK:
                CHILD_DICT.pop(job_key, None)
                kill_timer = KILL_TIMER_DICT.pop(job_key, None)
            if kill_timer is not None:
                kill_timer.cancel()
    job["failureReason"] = find_failure_reason(line_list=line_list, exit_code=exit_code) if exit_code != 0 else ""

    return exit_code


def _finish_job(job: dict,
                workspace_dir: Path,
                plan: dict,
                exit_code: int | None) -> None:
    """Give the job its last state: done with the files it made, stopped when the user stopped it, else failed with the reason."""

    with JOB_LOCK:
        is_stopped = bool(job.get("isStopRequested"))
    output_path = workspace_dir / workspace_service.FILES_DIR_NAME / plan["output"]
    if is_stopped:
        with JOB_LOCK:
            job.update({"status": "stopped", "message": STOPPED_MESSAGE})
    elif exit_code == 0 and output_path.is_file():
        output_list = _register_outputs(workspace_dir=workspace_dir, plan=plan, action=job["action"])
        with JOB_LOCK:
            job.update({"status": "done", "outputList": output_list})
    else:
        with JOB_LOCK:
            job.update({"status": "failed", "message": job["failureReason"] or "The tool wrote no file."})


def _run_job(job: dict,
             workspace_dir: Path,
             plan: dict) -> None:
    exit_code = None
    try:
        is_heavy = job["action"] in HEAVY_ACTION_LIST
        if is_heavy:
            with JOB_LOCK:
                if HEAVY_LOCK.locked():
                    job["message"] = "Waiting for the job before this one: it uses this computer's processor"
            HEAVY_LOCK.acquire()
        try:
            with JOB_LOCK:
                is_stopped = bool(job.get("isStopRequested"))
                if not is_stopped:
                    job.update({"startedAt": time.time(), "message": "Starting"})
            if not is_stopped:
                exit_code = _run_child(job=job, workspace_dir=workspace_dir, plan=plan)
        finally:
            if is_heavy:
                HEAVY_LOCK.release()
        _finish_job(job=job, workspace_dir=workspace_dir, plan=plan, exit_code=exit_code)
    except Exception as error:      # any failure is the user's to read, never a silent hang of the page's progress
        with JOB_LOCK:
            job.update({"status": "failed", "message": str(error) or error.__class__.__name__})
    with JOB_LOCK:
        job["endedAt"] = time.time()
        record = dict(job)
    _write_job_record(workspace_dir=workspace_dir, job=record)


def _make_job_id(workspace_dir: Path) -> str:
    """Give me the next number among the workspace's jobs, saved and running, as the id of the job about to start."""

    jobs_dir = workspace_dir / JOBS_DIR_NAME
    number_list = [int(path.stem) for path in jobs_dir.glob("*.json") if path.stem.isdigit()] if jobs_dir.is_dir() else []
    number_list += [int(job_id) for job_id in JOB_DICT.get(workspace_dir.name, {})]

    return str(max(number_list, default=0) + 1)


def start_job(workspace_dir: Path,
              request: dict) -> dict:
    """Start the tool the request names (`action` and what it needs) in the background and give me its job; StudioRequestError says what
    the request lacks, before anything starts."""

    action = str(request.get("action") or "")
    if action not in ACTION_PLAN_DICT:
        raise StudioRequestError(f"The studio has no tool \"{action}\" for a music video. Its tools are {', '.join(ACTION_PLAN_DICT)}.")
    plan = ACTION_PLAN_DICT[action](workspace_dir=workspace_dir, request=request)
    folder = workspace_dir.name
    with JOB_LOCK:
        job_id = _make_job_id(workspace_dir=workspace_dir)
        job = {"id": job_id, "folder": folder, "action": action, "title": plan["title"], "status": "running", "message": "Waiting to start",
               "startedAt": time.time(), "done": 0, "total": 0, "lineList": [], "outputList": [], "failureReason": "",
               "expectedSeconds": plan.get("expected_seconds")}
        JOB_DICT.setdefault(folder, {})[job_id] = job
    (workspace_dir / JOBS_DIR_NAME).mkdir(exist_ok=True)
    thread = threading.Thread(target=_run_job, args=(job, workspace_dir, plan), daemon=True)
    THREAD_DICT[(folder, job_id)] = thread
    thread.start()

    return dict(job)


def stop_job(workspace_dir: Path,
             job_id: str) -> dict:
    """Stop the job: its program and every program it started are ended, and it then reads `stopped`. A job that has ended is left as it is."""

    folder = workspace_dir.name
    with JOB_LOCK:
        job = JOB_DICT.get(folder, {}).get(job_id)
        if job is None:
            raise StudioRequestError("This job is not running any more. Reload the page.")
        if job["status"] == "running":
            job["isStopRequested"] = True
            child = CHILD_DICT.get((folder, job_id))
            if child is None:                                 # nothing started yet, or it waits its turn: there is nothing to end
                job.update({"status": "stopped", "message": STOPPED_MESSAGE})
            else:
                job["message"] = "Stopping"
                KILL_TIMER_DICT[(folder, job_id)] = process_group_service.schedule_kill(process_group=child.pid,
                                                                                         grace_seconds=STOP_GRACE_SECONDS)
        answer = dict(job)

    return answer


def wait_for_job(folder: str,
                 job_id: str) -> None:
    """Return when the job has ended; for the tests (the page asks how far it is instead)."""

    thread = THREAD_DICT.get((folder, job_id))
    if thread is not None:
        thread.join()


def _read_saved_job(job_file: Path) -> dict:
    job = json.loads(job_file.read_text(encoding="utf-8"))
    if job["status"] == "running":                            # written when it started, never finished: the studio ended with it
        job.update({"status": "stopped", "message": RESTARTED_MESSAGE})

    return job


def list_jobs(workspace_dir: Path) -> list[dict]:
    """Give me the workspace's jobs, the newest first, each with the seconds it has run; one still running keeps its lines and progress."""

    folder = workspace_dir.name
    with JOB_LOCK:
        live_dict = {job_id: dict(job) for job_id, job in JOB_DICT.get(folder, {}).items()}
    jobs_dir = workspace_dir / JOBS_DIR_NAME
    saved_dict = {path.stem: _read_saved_job(job_file=path) for path in jobs_dir.glob("*.json")} if jobs_dir.is_dir() else {}
    job_list = list({**saved_dict, **live_dict}.values())
    for job in job_list:
        if job["status"] == "running" and "startedAt" in job:
            job["elapsedSeconds"] = int(time.time() - job["startedAt"])
        elif "endedAt" in job:
            job["elapsedSeconds"] = int(job["endedAt"] - job["startedAt"])

    return sorted(job_list, key=lambda job: int(job["id"]), reverse=True)
