"""The talking presenter `--presenter` asks for: a face that speaks each scene's narration, made by FlashHead-Lite in
its own process (`presenter/flashhead_entry.py`) and laid in a corner of the screen by the assembly. When this machine
cannot make a clip now (another program's model holds its GPU, too little memory, no FlashHead here), another machine
makes it over SSH and the clip is copied back: first an NVIDIA machine of `presenter.hosts` (the upstream CUDA
FlashHead, `presenter/flashhead_cuda_entry.py`), then a Mac of `image.hosts` (`main.py make-presenter-clip` there).

The draft version of a video (`presenterStage` `draft`) has no such clip: each scene's clip is the face's still portrait
held as long as the narration (`build_still_clip`), made by FFmpeg alone, so no model, GPU or other machine is used."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

import soundfile

import config
from models import output_contract
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.run_errors import BadTarget
from services import chat_model_service
from services import image_generation_service
from services import language_model_host_service
from services import machine_host_service
from services import model_endpoint_client
from services import presenter_wire_service
from utils import json_store_utils

FACES_DIR = config.PLAYBOOK_ROOT / "assets" / "presenters"     # the faces a presenter is named by
FACE_SUFFIXES = (".png", ".jpg", ".jpeg")                      # the picture files a face may be
ENTRY = config.PLAYBOOK_ROOT / "presenter" / "flashhead_entry.py"
CUDA_ENTRY = config.PLAYBOOK_ROOT / "presenter" / "flashhead_cuda_entry.py"   # copied to an NVIDIA host with each clip
ANYTALKER_ENTRY = config.PLAYBOOK_ROOT / "presenter" / "anytalker_entry.py"    # the same, for a host whose engine is AnyTalker
ANYTALKER_CLIP_TIMEOUT_S = 10800                               # about 4 minutes a 3.4 s piece; a scene holds up to 10 or so
# run by the host's Python, so the folder is made the same way in Windows' cmd and in a POSIX shell
MAKE_FOLDER_CODE = "import os,sys;os.makedirs(sys.argv[1],exist_ok=True)"
NEEDED_GB = 10.0                                               # FlashHead-Lite measured 8.3 GB at its peak
CLIP_TIMEOUT_S = 3600                                          # about 15 s of work a second of narration
COPY_TIMEOUT_S = 300                                           # a face, a scene's narration or its clip over the network
RESULT_PREFIX = "clip: "                                       # make-presenter-clip's last line: the clip it made, as JSON
# on a host, inside its program folder (git-ignored): one folder per face and voice, holding the copied face, the
# narration and the clip
HOST_WORK_DIR = "temp/presenter-clips"
SSH_NOT_REACHED_EXIT = 255                                     # ssh's own exit when it cannot reach the machine
STILL_FPS = 25                                                 # the draft's still clip, as the talking clips
STILL_SIDE = 512                                               # its width, as the talking clips
STILL_CLIP_TIMEOUT_S = 120
STILL_LISTENING_SUFFIX = "-listening.mp4"                      # a face kept only as its listening clip: its first frame

# the machines that did not answer SSH in this run (asleep, unplugged): each later clip skips them, since every try
# waits for SSH to give up first (10 s to more than 4 minutes a clip)
_unreached_host_set: set[str] = set()

__all__ = ["find_face", "list_face_names", "list_face_menu", "list_character_face_menu", "find_face_voice_id",
           "find_face_sex", "choose_video_face",
           "read_video_face", "build_scene_clip", "build_still_clip", "find_draft_face", "make_clip_here", "set_clip_maker", "PresenterNotMade",
           "HostUnreachedError", "clear_unreached_hosts", "RESULT_PREFIX"]


class PresenterNotMade(RuntimeError):
    """No presenter clip could be made for a scene; the scene is shown without one."""


class HostUnreachedError(PresenterNotMade):
    """SSH could not reach the machine at all, so no later clip of this run is tried there."""


def clear_unreached_hosts() -> None:
    """Try every machine again, also those that did not answer earlier in this run."""

    _unreached_host_set.clear()


def list_face_names() -> list[str]:
    """The faces `--presenter` takes by name."""

    return sorted(path.stem for path in FACES_DIR.iterdir() if path.suffix.lower() in FACE_SUFFIXES)


def _read_face_credit(name: str) -> dict:
    """The entry of `credits.json` for the face `name` (its `fits` line, its `voice_id`); empty for a face without one,
    such as a photo's path."""

    credits_dict = json.loads((FACES_DIR / "credits.json").read_text(encoding="utf-8"))

    return next((entry for file_name, entry in credits_dict.items() if Path(file_name).stem == name), {})


def list_face_menu() -> list[tuple[str, str]]:
    """Every face the planner may choose, by name, with the line from the faces' credits saying when it fits. A face
    the owner marked `needs_enhancement` in its credits is left out until it is made again; `--presenter` still takes
    it by name."""

    face_menu = []
    for name in list_face_names():
        face_credit = _read_face_credit(name)
        if face_credit.get("needs_enhancement"):
            continue
        fits = face_credit.get("fits") or face_credit.get("title") or ""
        voice_id = str(face_credit.get("voice_id") or "")
        # Kokoro's voice ids say the speaker's sex in their second letter: `bm_lewis` is a man, `af_nova` a woman
        if voice_id:
            fits += f" (own voice: {'a man' if voice_id[1] == 'm' else 'a woman'})"
        face_menu.append((name, fits))

    return face_menu


def find_face_voice_id(face: str) -> str:
    """Give me the Kokoro voice the face speaks with (`bm_lewis` for Finn); "" for a face with none, which speaks with
    the narrator's usual voice."""

    return str(_read_face_credit(face).get("voice_id") or "")


def find_face_sex(face: str) -> str:
    """Give me `female` or `male`, whichever the face is: the `sex` its credits name, else the one its Kokoro voice says
    in its second letter (`bm_lewis` is a man); "" for a face that names neither."""

    face_credit = _read_face_credit(face)
    if face_credit.get("sex"):
        return str(face_credit["sex"])
    voice_id = str(face_credit.get("voice_id") or "")

    return {"f": "female", "m": "male"}.get(voice_id[1:2], "")


def find_face_looks(character_list: list[dict]) -> dict[str, dict[str, str]]:
    """Give me, for each face the script's characters name, its `sex` and its Kokoro `voice_id`: what the narration
    needs to speak each character in its face's voice."""

    face_name_list = {str(character.get("face") or "") for character in character_list} - {""}

    return {name: {"sex": find_face_sex(name), "voice_id": find_face_voice_id(name)} for name in face_name_list}


def list_character_face_menu(excluded_face: str) -> list[tuple[str, str]]:
    """Every face the scriptwriter may give a character, by name, with the line from the faces' credits saying when it
    fits and whether it is a man or a woman; the presenter's own face `excluded_face` is not offered."""

    return [(name, f"{fits} [{find_face_sex(name) or 'sex not named'}]")
            for name, fits in list_face_menu() if name != excluded_face]


def choose_video_face(run_input: dict,
                      outline: dict,
                      direction: dict) -> str:
    """Give me the face that speaks this video: the one the person named, else the planner's choice in the outline,
    else the director's choice in the plan of a run made before the planner chose, else the default face the run
    started with; "" for a video without a presenter."""

    presenter = run_input.get("presenter") or ""
    if not presenter or run_input.get("isPresenterGiven", True):
        return presenter
    face_name_list = list_face_names()
    chosen_face = next((str(record.get("presenter")) for record in (outline, direction)
                        if str(record.get("presenter") or "") in face_name_list), "")

    return chosen_face or presenter


def read_video_face(output_root: Path,
                    run_input: dict) -> str:
    """Give me the face that speaks the video of this run folder, with the planner's choice read from its outline and,
    for an older run, the director's from its plan."""

    outline_path = output_root / output_contract.LOOP_ITEMS_FILE
    outline = json.loads(outline_path.read_text(encoding="utf-8")) if outline_path.is_file() else {}
    direction_path = output_root / output_contract.DIRECTION_FILE
    direction = json_store_utils.read_json(direction_path) if direction_path.is_file() else {}

    return choose_video_face(run_input=run_input,
                             outline=outline,
                             direction=direction)


def find_face(presenter: str) -> Path:
    """The picture `--presenter` names: a face of the library by its name, or a photo by its path."""

    named = [FACES_DIR / f"{presenter}{suffix}" for suffix in FACE_SUFFIXES]
    found = next((path for path in named if path.is_file()), None)
    if found is not None:
        return found
    photo = Path(presenter).expanduser()
    if photo.suffix.lower() in FACE_SUFFIXES and photo.is_file():
        return photo.resolve()
    raise BadTarget(f"--presenter {presenter} names no face: give one of {', '.join(list_face_names())}, or the path "
                    f"of a photo of a real face, front on, head and shoulders")


def _run_flashhead(face_path: Path,
                   audio_path: Path,
                   output_path: Path) -> None:
    """Make the clip in FlashHead's own process."""

    flashhead_dir = Path(config.settings.presenter.flashhead_dir).expanduser()
    if not (flashhead_dir / "models" / "avatar").is_dir():
        raise PresenterNotMade(f"FlashHead-Lite is not at {flashhead_dir} (is the USB stick in?); set "
                               f"presenter.flashheadDir to the port's folder")
    command = [sys.executable, str(ENTRY), "--flashhead-dir", str(flashhead_dir), "--face", str(face_path),
               "--audio", str(audio_path), "--output", str(output_path)]
    finished = subprocess.run(command, capture_output=True, text=True, timeout=CLIP_TIMEOUT_S)
    if finished.returncode != 0 or not output_path.is_file():
        raise PresenterNotMade(f"FlashHead-Lite failed: {(finished.stderr or finished.stdout).strip()[-300:]}")


_clip_maker: Callable[[Path, Path, Path], None] = _run_flashhead


def set_clip_maker(maker: Callable[[Path, Path, Path], None]) -> Callable[[Path, Path, Path], None]:
    """Make clips with `maker(face_path, audio_path, output_path)` from now on (a test's fake); give me the one it
    replaces."""

    global _clip_maker
    previous, _clip_maker = _clip_maker, maker

    return previous


def _build_fingerprint(face_path: Path,
                 audio_path: Path) -> str:
    digest = hashlib.sha256(face_path.read_bytes())
    digest.update(audio_path.read_bytes())

    return digest.hexdigest()[:20]


def _take_gpu_for_presenter(may_free_gpu: bool | None):
    """The context the clip is made in: this machine's GPU freed of the program's own language model, which is loaded
    again after; nothing when no model is held. A model another program holds is never unloaded (`may_free_gpu`: the
    caller's word on it, None: this machine's workers decide), and with too little memory beside it the clip is not
    made."""

    state = image_generation_service.read_machine_state()
    if not state.is_language_model_loaded:
        if state.unused_memory_gb < NEEDED_GB:
            raise PresenterNotMade(f"only {state.unused_memory_gb:.1f} GB of memory is unused (0.0 where it cannot be "
                                   f"read, as on Windows), and FlashHead's Apple port needs about {NEEDED_GB:.0f} GB")
        return nullcontext(False)
    if may_free_gpu is None:
        may_free_gpu = chat_model_service.does_program_use_this_macs_models()
    if not may_free_gpu:
        raise PresenterNotMade("another program's language model holds this Mac's GPU")

    return language_model_host_service.free_gpu()


def make_clip_here(face_path: Path,
                   audio_path: Path,
                   clip_path: Path,
                   may_free_gpu: bool | None = None) -> None:
    """Make the face speaking the narration into `clip_path` on this machine; PresenterNotMade saying why it cannot be
    made here now."""

    with _take_gpu_for_presenter(may_free_gpu):
        _clip_maker(face_path, audio_path, clip_path)


def _make_clip_on_host(host: config.ImageHostSettings,
                       face_path: Path,
                       audio_path: Path,
                       clip_path: Path) -> None:
    """Copy the face and the narration to `host`, have it make the clip, and copy the clip into `clip_path`;
    PresenterNotMade saying why it did not."""

    # 1. one folder on the host per face and voice, named like the clip, so a clip made there before is found again
    remote_dir = f"{host.repo}/{HOST_WORK_DIR}/{clip_path.stem}"
    try:
        copied = machine_host_service.copy_to_host(host=host,
                                                   local_path_list=[face_path, audio_path],
                                                   remote_dir=remote_dir,
                                                   timeout_s=COPY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"the face and the narration were not copied there in {COPY_TIMEOUT_S} s") from None
    if copied.returncode != 0:
        raise PresenterNotMade(f"the face and the narration were not copied there: "
                               f"{machine_host_service.find_reason(copied)}")

    # 2. the command runs in the host's d2v folder, so the copied files are named from there
    work_dir = f"{HOST_WORK_DIR}/{clip_path.stem}"
    argument_list = ["make-presenter-clip", "--face", f"{work_dir}/{face_path.name}",
                     "--audio", f"{work_dir}/{audio_path.name}", "--output", f"{work_dir}/{clip_path.name}"]
    if machine_host_service.does_program_use_host_models(host):
        argument_list.append("--free-gpu")
    try:
        finished = machine_host_service.run_main_command(host=host,
                                                         argument_list=argument_list,
                                                         timeout_s=CLIP_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"no answer in {CLIP_TIMEOUT_S} s") from None
    result_lines = [line for line in (finished.stdout or "").splitlines() if line.startswith(RESULT_PREFIX)]
    if finished.returncode != 0 or not result_lines:
        raise PresenterNotMade(machine_host_service.find_reason(finished))
    made = json.loads(result_lines[-1][len(RESULT_PREFIX):])

    # 3. the clip comes back under this machine's name for it
    try:
        fetched = machine_host_service.copy_from_host(host=host,
                                                      remote_path=made["path"],
                                                      local_path=clip_path,
                                                      timeout_s=COPY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"the clip was not copied back in {COPY_TIMEOUT_S} s") from None
    if fetched.returncode != 0 or not clip_path.is_file():
        raise PresenterNotMade(f"the clip was not copied back: {machine_host_service.find_reason(fetched)}")


def _make_clip_on_nvidia_host(host: config.PresenterHostSettings,
                              face_path: Path,
                              audio_path: Path,
                              clip_path: Path) -> None:
    """Copy the CUDA entries, the face and the narration to `host`, have it make the clip with its engine (FlashHead or
    AnyTalker), and copy the clip into `clip_path`; PresenterNotMade saying why it did not."""

    # 1. one folder there per face and voice, named like the clip
    remote_dir = f"{host.work_dir}/{clip_path.stem}"
    try:
        made = machine_host_service.run_program_on_host(host=host,
                                                        argument_list=[host.python, "-c", MAKE_FOLDER_CODE, remote_dir],
                                                        timeout_s=COPY_TIMEOUT_S)
        if made.returncode == SSH_NOT_REACHED_EXIT:
            raise HostUnreachedError(f"its folder was not made: {machine_host_service.find_reason(made)}")
        if made.returncode != 0:
            raise PresenterNotMade(f"its folder was not made: {machine_host_service.find_reason(made)}")
        copied = machine_host_service.copy_into_host_folder(host=host,
                                                            local_path_list=[CUDA_ENTRY, ANYTALKER_ENTRY, face_path,
                                                                             audio_path],
                                                            remote_dir=remote_dir,
                                                            timeout_s=COPY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"the face and the narration were not copied there in {COPY_TIMEOUT_S} s") from None
    if copied.returncode != 0:
        raise PresenterNotMade(f"the face and the narration were not copied there: "
                               f"{machine_host_service.find_reason(copied)}")

    # 2. the entry prints what it took as its last line, and exits 0 only with the clip written
    remote_clip = f"{remote_dir}/{clip_path.name}"
    entry_path, model_dir_flag, model_dir, timeout_s = (
        (ANYTALKER_ENTRY, "--anytalker-dir", host.anytalker_dir, ANYTALKER_CLIP_TIMEOUT_S)
        if host.engine == "anytalker" else (CUDA_ENTRY, "--flashhead-dir", host.flashhead_dir, CLIP_TIMEOUT_S))
    argument_list = [host.python, f"{remote_dir}/{entry_path.name}", model_dir_flag, model_dir,
                     "--face", f"{remote_dir}/{face_path.name}", "--audio", f"{remote_dir}/{audio_path.name}",
                     "--output", remote_clip, "--ffmpeg", host.ffmpeg]
    try:
        finished = machine_host_service.run_program_on_host(host=host, argument_list=argument_list,
                                                            timeout_s=timeout_s)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"no answer in {timeout_s} s") from None
    if finished.returncode != 0:
        raise PresenterNotMade(machine_host_service.find_reason(finished))

    # 3. the clip comes back under this machine's name for it
    try:
        fetched = machine_host_service.copy_from_host(host=host, remote_path=remote_clip, local_path=clip_path,
                                                      timeout_s=COPY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        raise PresenterNotMade(f"the clip was not copied back in {COPY_TIMEOUT_S} s") from None
    if fetched.returncode != 0 or not clip_path.is_file():
        raise PresenterNotMade(f"the clip was not copied back: {machine_host_service.find_reason(fetched)}")


def _make_clip_on_hosts(face_path: Path,
                        audio_path: Path,
                        clip_path: Path,
                        local_reason: str) -> None:
    """Make the clip on the first machine that can make it now: the NVIDIA machines of `presenter.hosts`, then those of
    `image.hosts`; PresenterNotMade naming this machine's reason and each host's when none can."""

    reason_list = [f"here: {local_reason}"]
    host_list = [*config.settings.presenter.hosts, *config.settings.image.hosts]
    for host in host_list:
        if host.ssh in _unreached_host_set:
            reason_list.append(f"{host.ssh}: did not answer earlier in this run")
            continue
        print(f"  presenter: {audio_path.parent.name} (on {host.ssh})", flush=True)
        started = time.monotonic()
        try:
            if isinstance(host, config.PresenterHostSettings):
                _make_clip_on_nvidia_host(host=host, face_path=face_path, audio_path=audio_path, clip_path=clip_path)
            else:
                _make_clip_on_host(host=host, face_path=face_path, audio_path=audio_path, clip_path=clip_path)
        except HostUnreachedError as unreached:
            print(f"    not reached in {time.monotonic() - started:.1f} s, so not tried again in this run: {unreached}",
                  flush=True)
            _unreached_host_set.add(host.ssh)
            reason_list.append(f"{host.ssh}: {unreached}")
            continue
        except PresenterNotMade as failed:
            print(f"    not made there in {time.monotonic() - started:.1f} s: {failed}", flush=True)
            reason_list.append(f"{host.ssh}: {failed}")
            continue
        print(f"    made in {time.monotonic() - started:.0f} s on {host.ssh}", flush=True)
        return
    if len(reason_list) == 1:
        raise PresenterNotMade(local_reason)

    raise PresenterNotMade("; ".join(reason_list))


def _make_clip_through_servers(face_path: Path,
                               audio_path: Path,
                               clip_path: Path,
                               endpoint_list: list[ModelEndpointSpec]) -> None:
    """Make the clip on the first server of `providers.presenter.urls` that makes it, in the order they are named;
    PresenterNotMade naming every server's reason when none does."""

    reason_list = []
    for endpoint in endpoint_list:
        print(f"  presenter: {audio_path.parent.name} (on {endpoint.base_url})", flush=True)
        started = time.monotonic()
        try:
            presenter_wire_service.make_clip_through_server(endpoint=endpoint, face_path=face_path, audio_path=audio_path,
                                                            clip_path=clip_path)
        except ModelEndpointError as failed:
            print(f"    not made there in {time.monotonic() - started:.1f} s: {failed}", flush=True)
            reason_list.append(str(failed))
            continue
        print(f"    made in {time.monotonic() - started:.0f} s on {endpoint.base_url}", flush=True)
        return

    raise PresenterNotMade("; ".join(reason_list))


def find_scene_clip_path(face_path: Path,
                         audio_path: Path,
                         cache_dir: Path) -> Path:
    """Give me where the clip of this face speaking this voice is kept: named by the voice's folder, the face and the
    voice's bytes."""

    return cache_dir / f"{audio_path.parent.name}-{_build_fingerprint(face_path, audio_path)}.mp4"


def build_scene_clips_on_anytalker_host(job_list: list[tuple[Path, Path]],
                                        cache_dir: Path,
                                        steps: int) -> list[Path]:
    """Make every (face, voice) clip not yet kept in one run of AnyTalker on the first AnyTalker machine of
    `presenter.hosts`, so its model is loaded once for all of them; give me each job's clip, in order. PresenterNotMade
    saying why when they were not made."""

    # 1. the clips already kept are not made again
    clip_path_list = [find_scene_clip_path(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
                      for face_path, audio_path in job_list]
    missing_list = [(face_path, audio_path, clip_path) for (face_path, audio_path), clip_path
                    in zip(job_list, clip_path_list) if not clip_path.is_file()]
    if not missing_list:
        return clip_path_list
    host_list = [host for host in config.settings.presenter.hosts if host.engine == "anytalker"]
    if not host_list:
        raise PresenterNotMade("no machine of presenter.hosts has the engine anytalker")
    host = host_list[0]

    # 2. every voice under its clip's name and every face, staged here and copied into one folder there
    # a short folder name there: AnyTalker's own paths under it come near Windows' limit of 260 characters
    batch_name = f"batch-{_build_fingerprint(missing_list[0][0], missing_list[0][1])[:8]}-{len(missing_list)}"
    stage_dir = cache_dir / batch_name
    stage_dir.mkdir(parents=True, exist_ok=True)
    remote_dir = f"{host.work_dir}/{batch_name}"
    job_entry_list = []
    staged_path_set: set[Path] = {ANYTALKER_ENTRY}
    for face_path, audio_path, clip_path in missing_list:
        staged_audio = stage_dir / f"{clip_path.stem}.wav"
        shutil.copyfile(audio_path, staged_audio)
        staged_path_set.update({face_path, staged_audio})
        job_entry_list.append({"face": f"{remote_dir}/{face_path.name}", "audio": f"{remote_dir}/{staged_audio.name}",
                               "output": f"{remote_dir}/{clip_path.name}", "animate_all": False})
    jobs_path = stage_dir / "jobs.json"
    jobs_path.write_text(json.dumps(job_entry_list, indent=2), encoding="utf-8")
    staged_path_set.add(jobs_path)
    made = machine_host_service.run_program_on_host(host=host,
                                                    argument_list=[host.python, "-c", MAKE_FOLDER_CODE, remote_dir],
                                                    timeout_s=COPY_TIMEOUT_S)
    if made.returncode != 0:
        raise PresenterNotMade(f"its folder was not made: {machine_host_service.find_reason(made)}")
    staged_path_list = sorted(staged_path_set)
    copied = machine_host_service.copy_into_host_folder(host=host, local_path_list=staged_path_list,
                                                        remote_dir=remote_dir, timeout_s=COPY_TIMEOUT_S)
    if copied.returncode != 0:
        raise PresenterNotMade(f"the faces and voices were not copied there: {machine_host_service.find_reason(copied)}")

    # 3. one run there for every clip, each clip fetched back under its kept name
    print(f"  presenter: {len(missing_list)} clips in one AnyTalker run on {host.ssh}, {steps} steps", flush=True)
    started = time.monotonic()
    argument_list = [host.python, f"{remote_dir}/{ANYTALKER_ENTRY.name}", "--anytalker-dir", host.anytalker_dir,
                     "--jobs", f"{remote_dir}/{jobs_path.name}", "--ffmpeg", host.ffmpeg, "--steps", str(steps)]
    finished = machine_host_service.run_program_on_host(host=host, argument_list=argument_list,
                                                        timeout_s=ANYTALKER_CLIP_TIMEOUT_S * len(missing_list))
    if finished.returncode != 0:
        raise PresenterNotMade(machine_host_service.find_reason(finished))
    for _, _, clip_path in missing_list:
        fetched = machine_host_service.copy_from_host(host=host, remote_path=f"{remote_dir}/{clip_path.name}",
                                                      local_path=clip_path, timeout_s=COPY_TIMEOUT_S)
        if fetched.returncode != 0 or not clip_path.is_file():
            raise PresenterNotMade(f"the clip {clip_path.name} was not copied back: "
                                   f"{machine_host_service.find_reason(fetched)}")
    print(f"    made in {time.monotonic() - started:.0f} s on {host.ssh}", flush=True)

    return clip_path_list


def _run_ffmpeg(argument_list: list[str]) -> None:
    """Run FFmpeg on `argument_list`; PresenterNotMade with its own words when it fails."""

    try:
        finished = subprocess.run(["ffmpeg", "-v", "error", "-y", *argument_list], capture_output=True, text=True,
                                  timeout=STILL_CLIP_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as failed:
        raise PresenterNotMade(f"the still clip was not made: {failed}") from None
    if finished.returncode != 0:
        raise PresenterNotMade(f"the still clip was not made: {finished.stderr.strip()[-300:]}")


def find_draft_face(presenter: str) -> Path:
    """Give me the picture the draft holds still for the face `presenter` names: its portrait, else (a face the library
    keeps only as its listening clip) that clip, whose first frame is the portrait. BadTarget when it has neither."""

    try:
        return find_face(presenter)
    except BadTarget:
        listening_path = FACES_DIR / f"{presenter}{STILL_LISTENING_SUFFIX}"
        if listening_path.is_file():
            return listening_path
        raise


def find_still_clip_path(face_path: Path,
                         audio_path: Path,
                         cache_dir: Path) -> Path:
    """Give me where the still clip of this face over this voice is kept, beside (never in place of) the talking clip."""

    return cache_dir / f"{audio_path.parent.name}-{_build_fingerprint(face_path, audio_path)}-still.mp4"


def build_still_clip(face_path: Path,
                     audio_path: Path,
                     cache_dir: Path) -> Path:
    """The draft's clip of one scene: the face's still portrait held as long as the narration, laid where the talking
    clip will be. No presenter model is called and no GPU is used, so it is made in about a second on any machine;
    PresenterNotMade saying why it cannot be made (no FFmpeg, an unreadable picture or voice)."""

    clip_path = find_still_clip_path(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    if clip_path.is_file():
        return clip_path
    cache_dir.mkdir(parents=True, exist_ok=True)
    try:
        info = soundfile.info(str(audio_path))
    except (RuntimeError, OSError) as unreadable:
        raise PresenterNotMade(f"the narration {audio_path.name} cannot be read: {unreadable}") from None
    picture_path = face_path
    if face_path.suffix.lower() == ".mp4":                    # a listening clip: its first frame is the portrait
        picture_path = cache_dir / f"{face_path.stem}-first-frame.png"
        _run_ffmpeg(["-i", str(face_path), "-frames:v", "1", str(picture_path)])
    part_path = clip_path.with_name(f"{clip_path.stem}.part.mp4")
    try:
        _run_ffmpeg(["-loop", "1", "-framerate", str(STILL_FPS), "-i", str(picture_path),
                     "-t", f"{info.frames / info.samplerate:.3f}",
                     "-vf", f"scale={STILL_SIDE}:-2,format=yuv420p",
                     "-c:v", "libx264", "-crf", "18", "-tune", "stillimage", str(part_path)])
    except PresenterNotMade:
        part_path.unlink(missing_ok=True)
        raise
    part_path.replace(clip_path)

    return clip_path


def build_scene_clip(face_path: Path,
                     audio_path: Path,
                     cache_dir: Path,
                     is_still: bool = False) -> Path:
    """The face speaking one scene's narration, made once and kept by its face and voice: here when this machine can,
    else on a machine of `image.hosts`; PresenterNotMade naming every machine's reason when none can now. With
    `is_still` (the draft) the clip is the face's still portrait held as long as the narration, made by FFmpeg alone,
    unless the scene's talking clip is already made: then the draft shows her talking there."""

    clip_path = find_scene_clip_path(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    if clip_path.is_file():
        return clip_path
    if is_still:
        return build_still_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    endpoint_list = model_endpoint_client.find_endpoints(kind="presenter")
    if endpoint_list:
        _make_clip_through_servers(face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                   endpoint_list=endpoint_list)
        return clip_path
    started = time.monotonic()
    print(f"  presenter: {audio_path.parent.name} ({face_path.stem})", flush=True)
    try:
        make_clip_here(face_path=face_path, audio_path=audio_path, clip_path=clip_path)
    except PresenterNotMade as refused:
        print(f"    not made here: {refused}", flush=True)
        _make_clip_on_hosts(face_path=face_path, audio_path=audio_path, clip_path=clip_path, local_reason=str(refused))
        return clip_path
    print(f"    made in {time.monotonic() - started:.0f} s", flush=True)

    return clip_path
