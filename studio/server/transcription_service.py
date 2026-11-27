"""Push to talk: turns the sound the page recorded into text. The studio asks the model server `providers.transcription.url`
names (`transcribe_audio`); it has no Whisper of its own.

`transcribe_audio_here` is the other side: the code `mvs serve-models` runs on the machine that holds the model, answering
`POST /v1/audio/transcriptions`. The model is Whisper "small" (about 484 MB), read from the Hugging Face cache, on the
processor in 8-bit numbers, loaded on the first recording and kept for the next ones. The recording is decoded with PyAV and
handed to Whisper as numbers: faster-whisper's own reader passes PyAV an option the installed PyAV does not know. `av` and
`faster_whisper` are imported there, when the first recording comes, so the studio starts without them.
"""

from __future__ import annotations

import importlib
import io
import sys
import threading

import numpy as np

import repo_paths
from studio_errors import StudioHostError, StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

from models.model_endpoint_errors import ModelEndpointError  # noqa: E402  d2v's error for a model server that did not answer
from services import model_endpoint_client  # noqa: E402  d2v's client for a model server named in `providers.*.url`
from services import transcription_wire_service  # noqa: E402

MODEL_NAME = "small"                                      # Whisper small: reads English, German and Turkish well and starts in seconds
LANGUAGE_CODES = ("en", "de", "tr")                       # the languages the studio's projects have; any other value means "find out"
MAX_AUDIO_BYTES = 20 * 1024 * 1024                        # a recording of a few minutes; larger is refused before it is read
SAMPLE_RATE = 16000                                       # Whisper reads mono sound at 16,000 samples a second
TRANSCRIBE_LOCK = threading.Lock()                        # one recording is written down at a time
_model_cache: dict = {}                                   # the loaded Whisper, made on the first recording


def load_model():
    """Give me Whisper small, loaded on the first call and kept; tests replace this function with a stand-in."""

    if "model" not in _model_cache:
        faster_whisper = importlib.import_module("faster_whisper")      # host side only: the studio's own start needs no model package

        _model_cache["model"] = faster_whisper.WhisperModel(model_size_or_path=MODEL_NAME, device="cpu", compute_type="int8")

    return _model_cache["model"]


def decode_recording(audio_bytes: bytes) -> np.ndarray:
    """Give me the sound of a recording the browser made (webm, mp4, ogg or wav) as mono numbers between -1 and 1 at 16,000 a
    second; bytes that are no sound raise StudioRequestError."""

    av = importlib.import_module("av")                        # host side only: the studio's own start needs no model package
    importlib.import_module("av.audio.resampler")
    importlib.import_module("av.error")

    resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
    piece_list = []
    try:
        with av.open(io.BytesIO(audio_bytes), mode="r") as container:
            for frame in container.decode(audio=0):
                piece_list.extend(resampled.to_ndarray().reshape(-1) for resampled in resampler.resample(frame))
            piece_list.extend(resampled.to_ndarray().reshape(-1) for resampled in resampler.resample(None))
    except (av.error.FFmpegError, IndexError, ValueError) as error:    # the bytes are no sound the studio can read: say so, never crash
        raise StudioRequestError("The studio could not read this recording. Try again; if it fails again, "
                                 "the browser records in a form the studio does not know.") from error

    return np.concatenate(piece_list).astype(np.float32) / 32768.0 if piece_list else np.zeros(0, dtype=np.float32)


def _check_recording(audio_bytes: bytes) -> None:
    if not audio_bytes:
        raise StudioRequestError("The recording is empty. Hold the microphone button while you speak, then let go.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise StudioRequestError("The recording is too long to write down. Speak for a minute or two at a time.")


def transcribe_audio(audio_bytes: bytes,
                     language: str) -> str:
    """Give me the words spoken in a recording the browser made, in one line of text; `language` is "en", "de" or "tr", and
    anything else lets the model find the language out. The server of `providers.transcription.url` writes it down;
    StudioHostError naming that setting when none is named."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="transcription")
    if not endpoint_list:
        raise StudioHostError(f"Push to talk cannot write the recording down: "
                              f"{model_endpoint_client.describe_missing_url(kind='transcription')}.")
    _check_recording(audio_bytes=audio_bytes)
    try:
        return transcription_wire_service.get_transcription(endpoint=endpoint_list[0],
                                                            audio_bytes=audio_bytes,
                                                            language=language if language in LANGUAGE_CODES else "")
    except ModelEndpointError as failed:
        raise StudioHostError(f"The voice-to-text server did not write the recording down: {failed}") from failed


def transcribe_audio_here(audio_bytes: bytes,
                          language: str) -> str:
    """Give me the words of the recording as `transcribe_audio` does, always by Whisper on this machine: what a model
    server that answers `POST /v1/audio/transcriptions` runs."""

    _check_recording(audio_bytes=audio_bytes)
    sound = decode_recording(audio_bytes=audio_bytes)
    if sound.size == 0:
        raise StudioRequestError("The recording holds no sound. Hold the microphone button while you speak, then let go.")
    spoken_language = language if language in LANGUAGE_CODES else None
    with TRANSCRIBE_LOCK:
        segment_iterator, _ = load_model().transcribe(audio=sound, language=spoken_language, beam_size=1, vad_filter=True)
        segment_list = list(segment_iterator)

    return " ".join(segment.text.strip() for segment in segment_list if segment.text.strip())
