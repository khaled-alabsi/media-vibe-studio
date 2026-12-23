"""The talking presenter `--presenter` asks for: a face that speaks each scene's narration and is laid in a corner of
the screen by the assembly. The clip is made by the first model server of `providers.presenter.urls` that makes it. The
host side, what `mvs-sp serve-models` runs for a request (`make_clip_here`), is the model the request names, in its own
process: FlashHead-Lite, as the Apple-GPU port (`presenter/flashhead_entry.py`) on a Mac or upstream FlashHead in its own
environment (`presenter/flashhead_cuda_entry.py`) on a computer with an NVIDIA card; or Vidu S3 Avatar in Wan2GP
(`vidu_avatar_service`) on a computer with an NVIDIA card.

A face whose credits carry a `crop` box is made the crop-and-paste-back way (`face_crop_service`): the server is given the
square of the picture where the head fills about 60% of the width, and the talking frames are pasted back into the whole
picture here, so the clip is as big as the face's picture. Every other face is given to the server whole.

The draft version of a video (`presenterStage` `draft`) has no such clip: each scene's clip is the face's still portrait
held as long as the narration (`build_still_clip`), made by FFmpeg alone, so no model, GPU or other machine is used."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import soundfile

import config
from models import output_contract
from models.face_crop_errors import FaceCropError
from models.face_crop_spec import FaceCropSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.presenter_errors import PresenterNotMade
from models.run_errors import BadTarget
from services import face_crop_service
from services import model_endpoint_client
from services import presenter_wire_service
from services import vidu_avatar_service
from utils import json_store_utils

FACES_DIR = config.PLAYBOOK_ROOT / "assets" / "presenters"     # the faces a presenter is named by
LOCAL_FACES_FOLDER = "local"                                   # under FACES_DIR: the faces of this machine's owner, with their own credits.json; the repository's .gitignore keeps it out of git
FACE_SUFFIXES = (".png", ".jpg", ".jpeg")                      # the picture files a face may be
ENTRY = config.PLAYBOOK_ROOT / "presenter" / "flashhead_entry.py"            # the Apple-GPU port, on a Mac
NVIDIA_ENTRY = config.PLAYBOOK_ROOT / "presenter" / "flashhead_cuda_entry.py"  # upstream FlashHead, on an NVIDIA card
APPLE_MODEL_FOLDER = "avatar"                                  # under `models/` of the Apple port's folder
NVIDIA_MODEL_FOLDER = "SoulX-FlashHead-1_3B"                   # under `models/` of the upstream folder
CLIP_TIMEOUT_S = 3600                                          # about 15 s of work a second of narration
STILL_FPS = 25                                                 # the draft's still clip, as the talking clips
STILL_SIDE = 512                                               # its width, as the talking clips
STILL_CLIP_TIMEOUT_S = 120
STILL_LISTENING_SUFFIX = "-listening.mp4"                      # a face kept only as its listening clip: its first frame
# the presenter models a model server can run, the first one when a request names none
PRESENTER_MODEL_NAME_LIST = [presenter_wire_service.PRESENTER_MODEL, vidu_avatar_service.VIDU_AVATAR_MODEL.name]

__all__ = ["find_face", "find_face_crop", "list_face_names", "list_face_menu", "list_character_face_menu",
           "find_face_voice_id", "find_face_sex", "choose_video_face",
           "read_video_face", "build_scene_clip", "build_still_clip", "find_draft_face", "make_clip_here", "set_clip_maker",
           "build_flashhead_command", "find_flashhead_unavailable_reason", "PresenterNotMade", "PRESENTER_MODEL_NAME_LIST"]


def _list_face_dirs() -> list[Path]:
    """The folders the faces are in: the library's, then this machine's own `local/` folder when it has one."""

    local_dir = FACES_DIR / LOCAL_FACES_FOLDER

    return [FACES_DIR, local_dir] if local_dir.is_dir() else [FACES_DIR]


def list_face_names() -> list[str]:
    """The faces `--presenter` takes by name."""

    name_set = {path.stem for faces_dir in _list_face_dirs() for path in faces_dir.iterdir()
                if path.suffix.lower() in FACE_SUFFIXES}

    return sorted(name_set)


def _read_face_credit(name: str) -> dict:
    """The entry of `credits.json` for the face `name` (its `fits` line, its `voice_id`, its `crop` box), from the
    library's file, else from the local folder's; empty for a face without one, such as a photo's path."""

    for faces_dir in _list_face_dirs():
        credits_path = faces_dir / "credits.json"
        if not credits_path.is_file():
            continue
        credits_dict = json.loads(credits_path.read_text(encoding="utf-8"))
        credit = next((entry for file_name, entry in credits_dict.items() if Path(file_name).stem == name), None)
        if credit is not None:
            return credit

    return {}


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

    named = [faces_dir / f"{presenter}{suffix}" for faces_dir in _list_face_dirs() for suffix in FACE_SUFFIXES]
    found = next((path for path in named if path.is_file()), None)
    if found is not None:
        return found
    photo = Path(presenter).expanduser()
    if photo.suffix.lower() in FACE_SUFFIXES and photo.is_file():
        return photo.resolve()
    raise BadTarget(f"--presenter {presenter} names no face: give one of {', '.join(list_face_names())}, or the path "
                    f"of a photo of a real face, front on, head and shoulders")


def find_face_crop(face_path: Path) -> FaceCropSpec | None:
    """Give me the crop box of the face in `face_path`: the square FlashHead is fed and the ellipse its frames are pasted
    back through, as the face's `crop` entry in the credits says; none for a face with no such entry and for a photo given
    by its path, which FlashHead is fed whole."""

    face_dir = face_path.resolve().parent
    if face_dir not in [faces_dir.resolve() for faces_dir in _list_face_dirs()]:
        return None

    return face_crop_service.read_face_crop(credit=_read_face_credit(face_path.stem))


def find_flashhead_unavailable_reason() -> str | None:
    """Give me, in plain words, why FlashHead cannot make a clip on this machine with the settings the clip maker reads
    (`presenter.flashheadDir`, and `presenter.flashheadPython` for the NVIDIA folder), or None when it can."""

    presenter = config.settings.presenter
    if not presenter.flashhead_dir:
        return "FlashHead-Lite is not set up: name its folder in presenter.flashheadDir in playbook.local.json"
    flashhead_dir = Path(presenter.flashhead_dir).expanduser()
    if (flashhead_dir / "models" / APPLE_MODEL_FOLDER).is_dir():
        return None
    if (flashhead_dir / "models" / NVIDIA_MODEL_FOLDER).is_dir():
        if presenter.flashhead_python:
            return None

        return (f"FlashHead for NVIDIA is at {flashhead_dir}, but presenter.flashheadPython does not name the Python of "
                f"its own environment")

    return (f"FlashHead-Lite is not at {flashhead_dir}: set presenter.flashheadDir to the Apple port's folder "
            f"(models/{APPLE_MODEL_FOLDER}) or the upstream SoulX-FlashHead folder (models/{NVIDIA_MODEL_FOLDER})")


def build_flashhead_command(face_path: Path,
                            audio_path: Path,
                            output_path: Path) -> list[str]:
    """Give me the command that makes the clip, chosen by what `presenter.flashheadDir` holds: the Apple port runs in
    the program's own Python, the upstream NVIDIA folder in the Python of its own environment. PresenterNotMade saying
    which setting is missing."""

    unavailable_reason = find_flashhead_unavailable_reason()
    if unavailable_reason is not None:
        raise PresenterNotMade(unavailable_reason)
    presenter = config.settings.presenter
    flashhead_dir = Path(presenter.flashhead_dir).expanduser()
    if (flashhead_dir / "models" / APPLE_MODEL_FOLDER).is_dir():
        program = [sys.executable, str(ENTRY)]
    else:
        program = [presenter.flashhead_python, str(NVIDIA_ENTRY)]

    return [*program, "--flashhead-dir", str(flashhead_dir), "--face", str(face_path), "--audio", str(audio_path),
            "--output", str(output_path)]


def _run_flashhead(face_path: Path,
                   audio_path: Path,
                   output_path: Path) -> None:
    """Make the clip in FlashHead's own process."""

    command = build_flashhead_command(face_path=face_path, audio_path=audio_path, output_path=output_path)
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
    """Give me what names a clip: the face picture's bytes, the voice's bytes and, for a face with a crop box, the box and
    the ellipse (a face with none keeps the name it always had)."""

    digest = hashlib.sha256(face_path.read_bytes())
    digest.update(audio_path.read_bytes())
    face_crop = find_face_crop(face_path=face_path)
    if face_crop is not None:
        digest.update(json.dumps(dataclasses.asdict(face_crop), sort_keys=True).encode("utf-8"))

    return digest.hexdigest()[:20]


def make_clip_here(model: str,
                   face_path: Path,
                   audio_path: Path,
                   clip_path: Path,
                   prompt: str) -> None:
    """Make the face speaking the narration into `clip_path` on this machine with the presenter model `model`, never
    through a server: what a model server that answers the presenter's request runs. `prompt` says what the face does
    (Vidu S3 Avatar reads it, to sing for example; FlashHead has none; empty: the model's own words). PresenterNotMade
    saying why it cannot be made here."""

    if model == vidu_avatar_service.VIDU_AVATAR_MODEL.name:
        vidu_avatar_service.make_clip(face_path=face_path, audio_path=audio_path, clip_path=clip_path, prompt=prompt)
        return
    if model == presenter_wire_service.PRESENTER_MODEL:
        _clip_maker(face_path, audio_path, clip_path)
        return
    raise PresenterNotMade(f"no presenter model {model!r}: the presenter models are {PRESENTER_MODEL_NAME_LIST}")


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


def _make_pasted_clip_through_servers(face_path: Path,
                                      face_crop: FaceCropSpec,
                                      audio_path: Path,
                                      clip_path: Path,
                                      endpoint_list: list[ModelEndpointSpec]) -> None:
    """Make the clip of a face with a crop box: FlashHead is given the face's square, and its frames are pasted back into
    the whole picture. The square and FlashHead's own clip are kept beside `clip_path`, so a failed paste-back does not
    cost FlashHead's minutes again. PresenterNotMade saying why the square or the paste cannot be made."""

    square_path = clip_path.with_name(f"{clip_path.stem}-face.png")
    flashhead_clip_path = clip_path.with_name(f"{clip_path.stem}-flashhead.mp4")
    try:
        face_crop_service.write_face_square(picture_path=face_path, face_crop=face_crop, square_path=square_path)
    except FaceCropError as failed:
        raise PresenterNotMade(f"the face {face_path.stem} cannot be cut to its crop box: {failed}") from None
    flashhead_started = time.monotonic()
    if not flashhead_clip_path.is_file():
        _make_clip_through_servers(face_path=square_path, audio_path=audio_path, clip_path=flashhead_clip_path,
                                   endpoint_list=endpoint_list)
    flashhead_seconds = time.monotonic() - flashhead_started
    paste_started = time.monotonic()
    try:
        frame_count = face_crop_service.write_pasted_clip(flashhead_clip_path=flashhead_clip_path, picture_path=face_path,
                                                        face_crop=face_crop, clip_path=clip_path)
    except FaceCropError as failed:
        raise PresenterNotMade(f"the clip of the face {face_path.stem} cannot be pasted back into its picture: "
                               f"{failed}") from None
    paste_seconds = time.monotonic() - paste_started
    print(f"  presenter: {audio_path.parent.name}: {frame_count} frames pasted back into the picture in "
          f"{paste_seconds:.1f} s; FlashHead {flashhead_seconds:.1f} s, whole clip {flashhead_seconds + paste_seconds:.1f} s",
          flush=True)


def find_scene_clip_path(face_path: Path,
                         audio_path: Path,
                         cache_dir: Path) -> Path:
    """Give me where the clip of this face speaking this voice is kept: named by the voice's folder, the face and the
    voice's bytes."""

    return cache_dir / f"{audio_path.parent.name}-{_build_fingerprint(face_path, audio_path)}.mp4"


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
    """The face speaking one scene's narration, made once and kept by its face and voice, by the first server of
    `providers.presenter.urls` that makes it; PresenterNotMade naming the missing setting or every server's reason. With
    `is_still` (the draft) the clip is the face's still portrait held as long as the narration, made by FFmpeg alone,
    unless the scene's talking clip is already made: then the draft shows her talking there."""

    clip_path = find_scene_clip_path(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    if clip_path.is_file():
        return clip_path
    if is_still:
        return build_still_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    endpoint_list = model_endpoint_client.find_endpoints(kind="presenter")
    if not endpoint_list:
        raise PresenterNotMade(model_endpoint_client.describe_missing_url(kind="presenter"))
    face_crop = find_face_crop(face_path=face_path)
    if face_crop is None:
        _make_clip_through_servers(face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                   endpoint_list=endpoint_list)
    else:
        _make_pasted_clip_through_servers(face_path=face_path, face_crop=face_crop, audio_path=audio_path,
                                          clip_path=clip_path, endpoint_list=endpoint_list)

    return clip_path
