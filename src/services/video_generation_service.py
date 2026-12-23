"""Make a video shot from words, and a reference picture of a person when the model takes one: the host side of
`POST /v1/videos` with a video model's name, run by `mvs-sp serve-models`. The request's `model` picks one of two:

- Wan 2.1 VACE 1.3B (`wan2.1-vace-1.3b`): a shot from a text prompt and, when given, a picture of the person who stays the
  same person in the shot. Wan2GP cuts the person out of the picture first.
- Wan 2.1 text-to-video 1.3B (`wan2.1-t2v-1.3b`): a shot from a text prompt alone.

Both run through Wan2GP, a program of its own with its own Python environment: `wgp.py --process <settings> --output-dir
<folder>`, started by `model_server/wan2gp_video_entry.py` for each shot, so the model's memory is freed when the shot is
done. Wan2GP's folder and Python are the settings `videoModels.wan2gpDir` and `videoModels.wan2gpPython` of the computer
that runs the server. The weights come from the models folder, which `mvs-sp setup-model-server` fills, or from the file or
folder a request names as its `model_path`; the program may not reach the network.

Measured on the owner's PC (an RTX 5060 Ti 16 GB): a 5 s VACE shot of 480 x 832 with 30 steps took 13 minutes. The licences
were read from the models' cards (Apache 2.0 for both)."""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.server_model_spec import ServerModelSpec
from models.video_generation_errors import VideoNotMadeError
from models.video_shot_request import VideoShotRequest
from services import models_folder_service

__all__ = ["DEFAULT_SEED", "DEFAULT_SIZE", "MAX_SECONDS", "REFERENCE_MODEL_NAME_LIST", "VACE_MODEL", "VIDEO_MODEL_LIST",
           "WAN_TEXT_TO_VIDEO_MODEL", "build_shot_settings", "calculate_frame_count", "find_unavailable_reason", "make_video",
           "parse_size"]

WAN2GP_REPOSITORY = "DeepBeepMeep/Wan2.1"                     # Wan2GP's own copy of Wan 2.1's weights
WAN2GP_SCRIPT = "wgp.py"                                       # what Wan2GP's folder holds and the entry script runs
ENTRY_PATH = config.PLAYBOOK_ROOT / "model_server" / "wan2gp_video_entry.py"
SHOT_TIMEOUT_S = 7200                                         # measured: 13 minutes for a 5 s shot on a 16 GB card
FRAMES_PER_SECOND = 16                                        # the rate Wan 2.1 makes its shots at
FRAME_STEP = 4                                                # Wan 2.1's frame count is a multiple of 4 plus 1
MAX_FRAMES = 81                                               # what the model was trained on: 5 seconds
MAX_SECONDS = (MAX_FRAMES - 1) / FRAMES_PER_SECOND
MIN_SIDE = 256
MAX_SIDE = 848                                                # the largest side Wan2GP offers for a 1.3B model
SIDE_STEP = 16                                                # a side is a multiple of 16
STEPS = 30                                                    # the steps and the guidance of the POC's shots
GUIDANCE = 5
DEFAULT_NEGATIVE_PROMPT = ("text, letters, logo, subtitles, watermark, blurry, deformed hands, extra limbs, extra fingers, "
                           "distorted face")
# what both models' cards ask beyond their licence's name (the Apache 2.0 text is on each card)
WAN_CONDITIONS = ("the card says the maker claims no rights over what the model makes, and that you answer for your use "
                  "of it: nothing that breaks the law, harms people, spreads personal data or false information, or "
                  "targets vulnerable groups")
WAN_TEXT_FILES = ("wan2.1_text2video_1.3B_mbf16.safetensors", "models_t5_umt5-xxl-enc-quanto_int8.safetensors",
                  "Wan2.1_VAE.safetensors",
                  *(f"umt5-xxl/{name}" for name in ("special_tokens_map.json", "spiece.model", "tokenizer.json",
                                                    "tokenizer_config.json")))

VACE_MODEL = ServerModelSpec(
    kind="video", name="wan2.1-vace-1.3b", repository=WAN2GP_REPOSITORY,
    file_patterns=(*WAN_TEXT_FILES, "wan2.1_Vace_1_3B_module.safetensors"),
    does="Makes a shot of up to 5 seconds from a text prompt and a picture of a person who stays the same person in it; "
         "through Wan2GP (an NVIDIA card); about 13 minutes for 5 s at 480 x 832 on a 16 GB card",
    full_name="Wan 2.1 VACE 1.3B (with the Wan 2.1 text-to-video 1.3B base, 16-bit, and the 8-bit text encoder)",
    maker="Alibaba (Wan-AI)", licence="Apache 2.0", conditions=WAN_CONDITIONS, seconds_per_item=780)
WAN_TEXT_TO_VIDEO_MODEL = ServerModelSpec(
    kind="video", name="wan2.1-t2v-1.3b", repository=WAN2GP_REPOSITORY, file_patterns=WAN_TEXT_FILES,
    does="Makes a shot of up to 5 seconds from a text prompt; through Wan2GP (an NVIDIA card)",
    full_name="Wan 2.1 text-to-video 1.3B (16-bit, with the 8-bit text encoder)", maker="Alibaba (Wan-AI)",
    licence="Apache 2.0", conditions=WAN_CONDITIONS)
VIDEO_MODEL_LIST = [VACE_MODEL, WAN_TEXT_TO_VIDEO_MODEL]
REFERENCE_MODEL_NAME_LIST = [VACE_MODEL.name]                  # the video models that take a reference picture
DEFAULT_SIZE = "480x832"                                      # a tall shot, the size of the POC's shots
DEFAULT_SEED = 7                                              # the same request makes the same shot
WAN2GP_MODEL_TYPE_DICT = {VACE_MODEL.name: "vace_1.3B", WAN_TEXT_TO_VIDEO_MODEL.name: "t2v_1.3B"}


def calculate_frame_count(seconds: float) -> int:
    """Give me the frames Wan 2.1 makes for a shot of `seconds`: the nearest count that is a multiple of 4 plus 1; ValueError
    when the shot is longer than the model makes or shorter than one frame."""

    if seconds <= 0 or seconds > MAX_SECONDS:
        raise ValueError(f"`seconds` must be more than 0 and at most {MAX_SECONDS:g}: the model makes {MAX_FRAMES} "
                         f"frames at {FRAMES_PER_SECOND} a second")
    steps = max(1, round(seconds * FRAMES_PER_SECOND / FRAME_STEP))

    return min(MAX_FRAMES, steps * FRAME_STEP + 1)


def parse_size(size: str) -> tuple[int, int]:
    """Give me `(width, height)` of a size written `480x832`; ValueError saying what is wrong when it is not a size the
    model makes."""

    width_text, separator, height_text = size.lower().partition("x")
    if not separator or not width_text.isdigit() or not height_text.isdigit():
        raise ValueError(f"`size` must be the width and the height as `480x832`, not {size!r}")
    width, height = int(width_text), int(height_text)
    for name, side in (("width", width), ("height", height)):
        if not MIN_SIDE <= side <= MAX_SIDE or side % SIDE_STEP:
            raise ValueError(f"the {name} {side} must be a multiple of {SIDE_STEP} from {MIN_SIDE} to {MAX_SIDE}")

    return width, height


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why a video model cannot make a shot on this machine with the settings the shot maker reads
    (`videoModels.wan2gpDir` and `videoModels.wan2gpPython`), or None when it can."""

    settings = config.settings.video_models
    if not settings.wan2gp_dir:
        return "Wan2GP is not set up: name its folder in videoModels.wan2gpDir in playbook.local.json"
    wan2gp_dir = Path(settings.wan2gp_dir).expanduser()
    if not (wan2gp_dir / WAN2GP_SCRIPT).is_file():
        return f"Wan2GP is not at {wan2gp_dir}: videoModels.wan2gpDir must name the folder that holds {WAN2GP_SCRIPT}"
    if not settings.wan2gp_python:
        return f"Wan2GP is at {wan2gp_dir}, but videoModels.wan2gpPython does not name the Python of its own environment"

    return None


def build_shot_settings(shot: VideoShotRequest) -> dict:
    """Give me Wan2GP's settings for one shot: the model's type, the words, the size, the frames and the seed; a VACE shot
    with a reference picture also names the picture, cut out of its background first."""

    settings = {"model_type": WAN2GP_MODEL_TYPE_DICT[shot.model], "prompt": shot.prompt,
                "negative_prompt": shot.negative_prompt or DEFAULT_NEGATIVE_PROMPT,
                "resolution": f"{shot.width}x{shot.height}", "video_length": calculate_frame_count(seconds=shot.seconds),
                "num_inference_steps": STEPS, "guidance_scale": GUIDANCE, "seed": shot.seed}
    if shot.reference_path is not None:
        settings.update({"video_prompt_type": "I", "image_refs": [str(shot.reference_path)],
                         "remove_background_images_ref": 1})

    return settings


def _list_checkpoint_dirs(shot: VideoShotRequest) -> list[str]:
    """Give me the folders Wan2GP looks for weights in: the folder of the `model_path` the request names, first, then the
    models folder's copy of Wan 2.1; VideoNotMadeError when no weights are anywhere."""

    model = VACE_MODEL if shot.model == VACE_MODEL.name else WAN_TEXT_TO_VIDEO_MODEL
    folder_list = []
    if shot.model_path is not None:
        folder_list.append(str(shot.model_path if shot.model_path.is_dir() else shot.model_path.parent))
    # host side only: the package comes with the model server's requirements
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        folder_list.append(str(models_folder_service.find_snapshot_dir(repository=model.repository,
                                                                       file_patterns=model.file_patterns)))
    except not_found_error as missing:
        if shot.model_path is None:
            raise VideoNotMadeError(f"the weights of {model.repository} are not in the models folder: install them with "
                                    f"`mvs-sp setup-model-server`") from missing

    return folder_list


def make_video(shot: VideoShotRequest,
               clip_path: Path) -> None:
    """Make `shot` into `clip_path` with its model in Wan2GP's own process; VideoNotMadeError saying which setting or
    weights are missing, or Wan2GP's last words when it fails."""

    unavailable_reason = find_unavailable_reason()
    if unavailable_reason is not None:
        raise VideoNotMadeError(unavailable_reason)
    settings = config.settings.video_models
    checkpoint_dir_list = _list_checkpoint_dirs(shot=shot)
    with tempfile.TemporaryDirectory(prefix="mvs-shot-") as work_name:
        settings_path = Path(work_name) / "settings.json"
        settings_path.write_text(json.dumps(build_shot_settings(shot=shot)), encoding="utf-8")
        # the entry script needs only the standard library, so the server's own Python runs it
        command = [sys.executable, str(ENTRY_PATH), "--wan2gp-dir", str(Path(settings.wan2gp_dir).expanduser()),
                   "--wan2gp-python", settings.wan2gp_python, "--checkpoints", *checkpoint_dir_list,
                   "--settings", str(settings_path), "--output", str(clip_path)]
        try:
            # Wan2GP's words are UTF-8; Windows would read them with its own code page and lose them
            finished = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                      timeout=SHOT_TIMEOUT_S, check=False)
        except subprocess.TimeoutExpired as late:
            raise VideoNotMadeError(f"Wan2GP ran for more than {SHOT_TIMEOUT_S} s and was stopped") from late
    if finished.returncode != 0 or not clip_path.is_file():
        raise VideoNotMadeError(f"{shot.model} failed: {(finished.stderr or finished.stdout).strip()[-300:]}")
