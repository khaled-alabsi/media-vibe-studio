"""Speak an animation with VelvetVoice (the `velvet_tts` package; its weights are CC-BY 4.0, so a video that uses it names
it in its credits): an English voice that runs on the processor, in one of its 27 preset voices or copying a saved sound,
and that makes a new voice from a sentence describing it ("a calm older man, slow, warm").

Its files, and the three helper models a described voice loads, are installed into the models folder by
`mvs-sp setup-model-server`, like the model server's other models; nothing is downloaded when a line is spoken or a voice
is made.

Host side: torch and velvet_tts are imported when the first line is spoken, so the program starts without them."""

from __future__ import annotations

import atexit
import importlib
import importlib.util
import io
import threading

import numpy as np
import soundfile

import config
from models.server_model_spec import ServerModelSpec
from services import memory_release_service
from services import models_folder_service
from services import saved_voice_service
from services import stock_voice_service

__all__ = ["CREDIT_LINE", "VELVET_ENGINE", "VELVET_PACKAGE", "VELVETVOICE_MODEL", "VelvetUnavailable",
           "find_unavailable_reason", "find_voice_source", "is_velvet_loaded", "load_velvet", "make_voice_from_description",
           "release_velvet", "speak_velvet"]

VELVET_ENGINE = "velvet"                                      # the engine name its voices are spoken under: `velvet:alba`
BUNDLE_FILE = "tts_backbone/velvet_small.pt"                  # the voice model, its 27 voices and its sound enhancer
NORMALIZER_FILE = "text_normalizer/text_normalizer.gguf"      # writes numbers and signs as words before they are spoken
REFERENCES_FILE = "voice_generator/references.pt"             # what a described voice is made from
TRANSFORMS_FILE = "voice_generator/transforms.pt"
# a described voice loads three helper models: a sentence reader (Apache 2.0) picks voices near the description, a sound
# coder (MIT) mixes them, and the coder reads sound with WavLM (MIT), which torch keeps under `checkpoints/` of its folder
SENTENCE_READER = ("ibm-granite/granite-embedding-small-english-r2", ("*.json", "model.safetensors"))
SOUND_CODER = ("Aratako/MioCodec-25Hz-24kHz", ("config.yaml", "model.safetensors"))
TORCH_FOLDER = "torch"                                        # under the models folder
WAVLM_FILE = ("https://download.pytorch.org/torchaudio/models/wavlm_base_plus.pth",
              f"{TORCH_FOLDER}/checkpoints/wavlm_base_plus.pth")
VELVETVOICE_MODEL = ServerModelSpec(
    kind="speech", name="velvetvoice", repository="YatharthS/VelvetVoice",
    file_patterns=(BUNDLE_FILE, NORMALIZER_FILE, REFERENCES_FILE, TRANSFORMS_FILE),
    does="Speaks English in 27 voices, or in a voice made from a sentence describing it; on the processor, about 0.18 s "
         "of work a second of speech on the owner's Mac",
    helper_repository_list=(SENTENCE_READER, SOUND_CODER), helper_file_list=(WAVLM_FILE,),
    full_name="VelvetVoice", maker="Yatharth Sharma", licence="CC BY 4.0 (the model); Apache 2.0 (the code)")
CREDIT_LINE = "Voice: VelvetVoice by Yatharth Sharma, CC-BY 4.0"
VELVET_PACKAGE = "velvet_tts"                                 # the package that speaks, pinned in requirements-host.txt
SEED = 101                                                    # the same line comes out the same, so the cache holds

_loaded: dict[str, object] = {}
_lock = threading.Lock()                                      # one line at a time: the model holds one voice


class VelvetUnavailable(RuntimeError):
    """VelvetVoice cannot speak this line or make this voice: the message says why in plain words."""


def _find_file(file_name: str) -> str:
    huggingface_hub = importlib.import_module("huggingface_hub")
    try:
        return models_folder_service.find_file_path(repository=VELVETVOICE_MODEL.repository, file_name=file_name)
    except huggingface_hub.errors.LocalEntryNotFoundError as missing:
        raise VelvetUnavailable(f"VelvetVoice is not installed on this machine ({file_name} is missing): "
                                f"`mvs-sp setup-model-server` installs it") from missing


def _load_speaker():
    """Give me VelvetVoice's speaker with its number reader, loaded from the models folder once."""

    if "speaker" not in _loaded:
        velvet_tts = importlib.import_module("velvet_tts")
        normalizer_module = importlib.import_module("velvet_tts.text_normalizer.model_cpp")
        bundle_path = _find_file(BUNDLE_FILE)
        normalizer_path = _find_file(NORMALIZER_FILE)
        speaker = velvet_tts.VelvetTTS(bundle=bundle_path, device="cpu", codec="48k")
        _loaded["speaker"] = (speaker, normalizer_module.SpeechTextNormalizer(normalizer_path))

    return _loaded["speaker"]


def _close_speaker() -> None:
    """Close VelvetVoice's number reader and drop its speaker: llama.cpp stops the program at exit with "Python quit
    unexpectedly" while the number reader still holds its graphics memory."""

    with _lock:
        loaded_speaker = _loaded.pop("speaker", None)
        if loaded_speaker is not None:
            _, normalizer = loaded_speaker
            normalizer.close()


atexit.register(_close_speaker)


def _load_voice_maker():
    """Give me VelvetVoice's maker of voices from a description, loaded once."""

    if "voice_maker" not in _loaded:
        controls = importlib.import_module("velvet_tts.controls")
        _loaded["voice_maker"] = controls.VoiceLibrary(device="cpu", index_path=_find_file(REFERENCES_FILE),
                                                       models_path=_find_file(TRANSFORMS_FILE))

    return _loaded["voice_maker"]


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why VelvetVoice cannot speak on this machine, or None when its package is installed."""

    if importlib.util.find_spec(VELVET_PACKAGE) is not None:
        return None

    return (f"VelvetVoice's package {VELVET_PACKAGE} is not installed in the server's Python: install the line of "
            f"requirements-host.txt that pins it, then start the server again")


def is_velvet_loaded() -> bool:
    """Is VelvetVoice's speaker in memory?"""

    return "speaker" in _loaded


def load_velvet() -> None:
    """Load VelvetVoice's speaker into memory now, so its next line starts at once; VelvetUnavailable when it is not
    installed. The maker of voices from a description is loaded only when one is asked for."""

    _load_speaker()


def release_velvet() -> None:
    """Free the memory VelvetVoice's speaker and its maker of voices hold."""

    _close_speaker()
    with _lock:
        _loaded.clear()
    memory_release_service.release_unused_memory()


def find_voice_source(voice: str) -> str:
    """Give me what VelvetVoice is given for `voice`: a preset voice's name (`alba`), or the path of the saved sound a
    `clone:<name>` voice copies. VelvetUnavailable naming the preset voices for any other name."""

    if saved_voice_service.is_clone_voice(voice):
        return str(saved_voice_service.find_saved_voice_path(voice))
    voice_id_list = [stock_voice["id"] for stock_voice in stock_voice_service.list_stock_voices(engine=VELVET_ENGINE)]
    if voice not in voice_id_list:
        raise VelvetUnavailable(f"VelvetVoice has no voice {voice!r}: its voices are {', '.join(voice_id_list)}, or "
                                f"{saved_voice_service.CLONE_PREFIX}<name> for a saved sound")

    return voice


def speak_velvet(text: str,
                 voice: str,
                 language: str,
                 seed: int | None = None) -> tuple[np.ndarray, int]:
    """Give me the samples and their rate of `text` spoken by VelvetVoice in `voice`, its numbers read as words. `seed` is the
    line's voice take: the same voice reads the line with other stress and pauses; None: the program's own take."""

    if language != "en":
        raise VelvetUnavailable(f"VelvetVoice speaks only English, not {language!r}: set another engine for it")
    source = find_voice_source(voice=voice)
    speaker, normalizer = _load_speaker()
    take_seed = SEED if seed is None else seed
    with _lock:
        speaker.use_voice(source)
        result = speaker.generate([normalizer.normalize(text)], seed=take_seed)

    return result.waveforms[0].detach().numpy().astype(np.float32), int(result.sample_rate)


def make_voice_from_description(description: str) -> bytes:
    """Give me a short WAV recording of a new voice that `description` describes ("a calm, warm male narrator"), to be
    saved as a sound and copied by `clone:<name>`. Takes about 2 minutes on the processor."""

    if not description.strip():
        raise VelvetUnavailable("a voice is made from a sentence describing it: the description is empty")
    torch = importlib.import_module("torch")
    voice_maker = _load_voice_maker()
    with _lock, torch.no_grad():
        # the sound coder is loaded at the first voice, and finds WavLM through torch's folder: the models folder's
        own_torch_folder = torch.hub.get_dir()
        torch.hub.set_dir(str(config.MODELS_DIR / TORCH_FOLDER))
        try:
            result = voice_maker.generate(description)
        finally:
            torch.hub.set_dir(own_torch_folder)
    buffer = io.BytesIO()
    soundfile.write(buffer, result.audio.detach().numpy().reshape(-1), result.sample_rate, format="WAV")

    return buffer.getvalue()
