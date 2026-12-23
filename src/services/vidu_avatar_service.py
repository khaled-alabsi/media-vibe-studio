"""Vidu S3 Avatar, the model server's second talking presenter beside FlashHead: it makes a face speak a narration with
lip sync, expressions and small head moves. It runs inside Wan2GP, in Wan2GP's own Python environment, through the entry
script `presenter/vidu_avatar_entry.py`, with the 4-bit build of Vidu S3 Avatar Mini that fits an 8 GB NVIDIA card (part
of its layers stream from main memory). Its weights come from the models folder: `mvs-sp setup-model-server` installs them.

Its licence allows commercial and free use only outside the European Union, the United Kingdom, the United States and
South Korea; the owner chose to add it with that condition written in its record."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.presenter_errors import PresenterNotMade
from models.server_model_spec import ServerModelSpec
from services import models_folder_service

ENTRY_PATH = config.PLAYBOOK_ROOT / "presenter" / "vidu_avatar_entry.py"
WAN2GP_SCRIPT = "wgp.py"                                       # what Wan2GP's folder holds and the entry script runs
CLIP_TIMEOUT_S = 3600                                          # measured: 4 min 9 s for 7.6 s of narration on an RTX 3070 Ti
TEXT_ENCODER_FOLDER = "t5gemma-9b-9b-prefixlm-it"              # the text encoder's folder in DeepBeepMeep/Vidu-S3
# the files Wan2GP loads for Vidu S3 Avatar Mini W4A8 (its models/vidu_s3/vidu_s3_handler.py and
# defaults/vidu_s3_avatar_mini_w4a8.json): the 4-bit model and refiner, the voice and video coders of Vidu S3, and the
# 4-bit text encoder with its tokenizer; LICENSE and NOTICE come with them
VIDU_FILE_PATTERNS = ("LICENSE", "NOTICE",
                      "vidu_s3_avatar_mini_w4a8.safetensors", "vidu_s3_avatar_mini_refiner_w4a8.safetensors",
                      "vidu_s3/vidu_s3_dac_encoder_fp32.safetensors", "vidu_s3/vidu_s3_lightvae_decoder_bf16.safetensors",
                      f"{TEXT_ENCODER_FOLDER}/{TEXT_ENCODER_FOLDER}_w4a8.safetensors",
                      *(f"{TEXT_ENCODER_FOLDER}/{name}" for name in ("config.json", "generation_config.json",
                                                                       "special_tokens_map.json", "tokenizer.json",
                                                                       "tokenizer.model", "tokenizer_config.json")))
# the two other repositories Wan2GP reads for it: Wan 2.1's voice encoder and Wan 2.2's video decoder
WAV2VEC_FILES = tuple(f"wav2vec/{name}" for name in ("config.json", "feature_extractor_config.json", "model.safetensors",
                                                     "preprocessor_config.json", "special_tokens_map.json",
                                                     "tokenizer_config.json", "vocab.json"))
HELPER_REPOSITORY_LIST = (("DeepBeepMeep/Wan2.1", WAV2VEC_FILES), ("DeepBeepMeep/Wan2.2", ("Wan2.2_VAE.safetensors",)))
# from the LICENSE of DeepBeepMeep/Vidu-S3 (Vidu S3 Community Model License Agreement): sections II, IV.2, IV.5 and
# Exhibit A item 13
VIDU_AVATAR_CONDITIONS = ("no use at all, free use included, in the European Union, the United Kingdom, the United States "
                          "or South Korea without a written authorization from Beijing Shengshu Technology; elsewhere "
                          "commercial use is free until the yearly revenue from products using it passes USD 1,000,000, "
                          "then a written authorization is needed; a commercial product shows \"Vidu S3\" on its interface")

VIDU_AVATAR_MODEL = ServerModelSpec(
    kind="presenter", name="vidu-s3-avatar", repository="DeepBeepMeep/Vidu-S3", file_patterns=VIDU_FILE_PATTERNS,
    does="a talking presenter: makes a face speak a narration with lip sync and small head moves, through Wan2GP "
         "(an NVIDIA card)",
    helper_repository_list=HELPER_REPOSITORY_LIST,
    full_name="Vidu S3 Avatar Mini (4-bit W4A8, run by Wan2GP)", maker="Beijing Shengshu Technology (Vidu)",
    licence="Vidu S3 Community Model License", conditions=VIDU_AVATAR_CONDITIONS, credit_line="Vidu S3")

__all__ = ["VIDU_AVATAR_MODEL", "find_unavailable_reason", "make_clip"]


def _find_snapshot_dir(repository: str,
                       file_patterns: tuple[str, ...]) -> Path:
    """Give me the folder of `repository` in the models folders; PresenterNotMade when it is not there."""

    # host side only: the package comes with the model server's requirements
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        return models_folder_service.find_snapshot_dir(repository=repository, file_patterns=file_patterns)
    except not_found_error as missing:
        raise PresenterNotMade(f"the weights of {repository} are not in the models folder: install them with "
                               f"`mvs-sp setup-model-server`") from missing


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why Vidu S3 Avatar cannot make a clip on this machine with the settings the clip maker reads
    (`presenter.wan2gpDir` and `presenter.wan2gpPython`), or None when it can."""

    presenter = config.settings.presenter
    if not presenter.wan2gp_dir:
        return "Wan2GP is not set up: name its folder in presenter.wan2gpDir in playbook.local.json"
    wan2gp_dir = Path(presenter.wan2gp_dir).expanduser()
    if not (wan2gp_dir / WAN2GP_SCRIPT).is_file():
        return f"Wan2GP is not at {wan2gp_dir}: presenter.wan2gpDir must name the folder that holds {WAN2GP_SCRIPT}"
    if not presenter.wan2gp_python:
        return (f"Wan2GP is at {wan2gp_dir}, but presenter.wan2gpPython does not name the Python of its own "
                f"environment")

    return None


def make_clip(face_path: Path,
              audio_path: Path,
              clip_path: Path,
              prompt: str = "") -> None:
    """Make the face speak the narration into `clip_path` with Vidu S3 Avatar in Wan2GP's own process, doing what `prompt`
    says (empty: it talks to the camera with small nods; a song is sung with "She sings into the camera ..."); PresenterNotMade
    saying which setting or weights are missing, or Wan2GP's last words when it fails."""

    unavailable_reason = find_unavailable_reason()
    if unavailable_reason is not None:
        raise PresenterNotMade(unavailable_reason)
    presenter = config.settings.presenter
    repository_list = [(VIDU_AVATAR_MODEL.repository, VIDU_AVATAR_MODEL.file_patterns), *HELPER_REPOSITORY_LIST]
    checkpoint_dir_list = [str(_find_snapshot_dir(repository=repository, file_patterns=file_patterns))
                           for repository, file_patterns in repository_list]
    # the entry script needs only the standard library, so the server's own Python runs it
    command = [sys.executable, str(ENTRY_PATH), "--wan2gp-dir", str(Path(presenter.wan2gp_dir).expanduser()),
               "--wan2gp-python", presenter.wan2gp_python, "--checkpoints", *checkpoint_dir_list,
               "--face", str(face_path), "--audio", str(audio_path), "--output", str(clip_path)]
    if prompt:
        command.extend(["--prompt", prompt])
    # Wan2GP's words are UTF-8; Windows would read them with its own code page and lose them on the first odd character
    finished = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=CLIP_TIMEOUT_S, check=False)
    if finished.returncode != 0 or not clip_path.is_file():
        raise PresenterNotMade(f"Vidu S3 Avatar failed: {(finished.stderr or finished.stdout).strip()[-300:]}")
