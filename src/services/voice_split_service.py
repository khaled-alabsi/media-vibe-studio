"""Split a song into its singing voice and the rest with Demucs: the host side of `POST /v1/audio/separations`, run by
`mvs-sp serve-models`. A talking-face model hears the voice alone: fed the whole song, it barely opened the singer's mouth.

The model is Demucs `htdemucs` (Meta, MIT), whose one checkpoint file (84 MB) the setup downloads from Meta's file server
into the models folder. Demucs runs as a program of its own, `model_server/demucs_entry.py`, in the Python the setting
`voiceSplit.python` names (an environment that holds `demucs`), on the processor, so the graphics card and the server's own
packages are left alone. It reads its checkpoint from the models folder and reaches no network."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.server_model_spec import ServerModelSpec
from models.video_generation_errors import VoiceNotSplitError

__all__ = ["DEMUCS_MODEL", "STEM_LIST", "find_checkpoint_dir", "find_unavailable_reason", "split_voice"]

DEMUCS_SIGNATURE = "955717e8"                                 # what Demucs calls the htdemucs checkpoint
DEMUCS_FOLDER = "demucs"                                      # under the models folder: the checkpoint's own folder
CHECKPOINT_FILE = f"{DEMUCS_SIGNATURE}-8726e21a.th"           # the name carries the file's checksum, which Demucs checks
CHECKPOINT_ADDRESS = f"https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/{CHECKPOINT_FILE}"
ENTRY_PATH = config.PLAYBOOK_ROOT / "model_server" / "demucs_entry.py"
SPLIT_TIMEOUT_S = 1800                                        # a 3-minute song took under 2 minutes on the PC's processor
STEM_LIST = ("vocals", "drums", "bass", "other")              # the four parts htdemucs gives
DEMUCS_MODEL = ServerModelSpec(
    kind="audio-separation", name="htdemucs", repository="", file_patterns=(),
    does="Splits a song into its voice, drums, bass and the rest, on the processor; a 3-minute song takes under 2 minutes",
    helper_file_list=((CHECKPOINT_ADDRESS, f"{DEMUCS_FOLDER}/{CHECKPOINT_FILE}"),),
    full_name="Hybrid Transformer Demucs (htdemucs)", maker="Meta (Facebook Research)", licence="MIT")


def find_checkpoint_dir() -> Path:
    """Give me the folder of the models folder that holds Demucs's checkpoint."""

    return config.MODELS_DIR / DEMUCS_FOLDER


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why Demucs cannot split a song on this machine, or None when it can."""

    if not config.settings.voice_split.python:
        return "Demucs is not set up: name the Python of an environment that holds `demucs` in voiceSplit.python in playbook.local.json"

    return None


def split_voice(song_bytes: bytes,
                stem: str) -> bytes:
    """Give me the WAV of the part `stem` of the song in `song_bytes`; ValueError for a part Demucs does not give, and
    VoiceNotSplitError saying which setting or checkpoint is missing, or Demucs's last words when it fails."""

    if stem not in STEM_LIST:
        raise ValueError(f"no part {stem!r}: the parts are {list(STEM_LIST)}")
    unavailable_reason = find_unavailable_reason()
    if unavailable_reason is not None:
        raise VoiceNotSplitError(unavailable_reason)
    if not (find_checkpoint_dir() / CHECKPOINT_FILE).is_file():
        raise VoiceNotSplitError(f"the weights of {DEMUCS_MODEL.name} are not in the models folder: install them with "
                                 f"`mvs-sp setup-model-server`")
    with tempfile.TemporaryDirectory(prefix="mvs-split-") as work_name:
        song_path, part_path = Path(work_name) / "song", Path(work_name) / f"{stem}.wav"
        song_path.write_bytes(song_bytes)
        command = [config.settings.voice_split.python, str(ENTRY_PATH), "--checkpoints", str(find_checkpoint_dir()),
                   "--signature", DEMUCS_SIGNATURE, "--stem", stem, "--song", str(song_path), "--output", str(part_path)]
        try:
            finished = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                      timeout=SPLIT_TIMEOUT_S, check=False)
        except subprocess.TimeoutExpired as late:
            raise VoiceNotSplitError(f"Demucs ran for more than {SPLIT_TIMEOUT_S} s and was stopped") from late
        if finished.returncode != 0 or not part_path.is_file():
            raise VoiceNotSplitError(f"Demucs failed: {(finished.stderr or finished.stdout).strip()[-300:]}")

        return part_path.read_bytes()
