"""Speak an animation with MOSS-TTS Nano in the owner's cloned voice, through the Nano voice server (`mvs serve-nano`,
port 8793): the server holds the model, this module sends the line and brings the answer to the mono 24 kHz the other
voices speak at."""

from __future__ import annotations

import io
import math
import os
import socket
import urllib.parse

import numpy as np
import soundfile

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import chatterbox_speech_service
from services import model_endpoint_client

NANO_ENGINE = "nano"                                          # the engine name a Nano voice is spoken under
NANO_VOICES = frozenset({"owner-nano"})                       # the voice names the Nano server knows (the owner's voice)
NANO_URL_ENV = "MVS_NANO_URL"                                 # overrides the server's address, up to and including `/v1`
DEFAULT_NANO_URL = "http://127.0.0.1:8793/v1"
SPEECH_PATH = "audio/speech"
TARGET_RATE = 24000                                           # the rate Kokoro's lines have; one voice gives one rate
ANSWER_TIMEOUT_S = 0.5                                        # how long the model list waits to learn whether Nano's server answers
REQUEST_TIMEOUT_S = 900                                      # about 18 s of work for 10 s of speech, a long line takes minutes


class NanoUnavailable(RuntimeError):
    """The Nano server does not answer or sent something that is not audio; the message says how to start it."""


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why Nano cannot speak now (nothing answers at its server's address within
    `ANSWER_TIMEOUT_S`), or None when its server answers."""

    server_url = os.environ.get(NANO_URL_ENV, DEFAULT_NANO_URL)
    address = urllib.parse.urlsplit(server_url)
    try:
        socket.create_connection(address=(address.hostname, address.port or 80), timeout=ANSWER_TIMEOUT_S).close()
    except OSError:                                           # nothing listens there, or the machine does not answer in time
        return f"the Nano voice server does not answer at {server_url}: start it with `python main.py serve-nano` (port 8793)"

    return None


def is_nano_voice(voice: str) -> bool:
    """Is `voice` one the Nano server speaks?"""

    return voice in NANO_VOICES


def bring_to_target_rate(samples: np.ndarray,
                         sample_rate: int) -> np.ndarray:
    """Give me `samples` as mono at TARGET_RATE."""

    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    if sample_rate == TARGET_RATE:
        return samples.astype(np.float32)
    import scipy.signal                                       # imported here: only a Nano line needs it

    divisor = math.gcd(TARGET_RATE, sample_rate)

    return scipy.signal.resample_poly(samples, TARGET_RATE // divisor, sample_rate // divisor).astype(np.float32)


def speak_nano(text: str,
               voice: str,
               speed: float) -> tuple[np.ndarray, int]:
    """Give me the animation spoken by Nano in `voice` as mono samples at TARGET_RATE; a speed other than 1.0 is applied
    afterwards, since the model has none."""

    endpoint = ModelEndpointSpec(base_url=os.environ.get(NANO_URL_ENV, DEFAULT_NANO_URL), api_key_env="",
                                 timeout_s=REQUEST_TIMEOUT_S)
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=SPEECH_PATH,
                                                        body={"model": NANO_ENGINE, "voice": voice, "input": text,
                                                              "response_format": "wav"})
        samples, rate = soundfile.read(io.BytesIO(wav), dtype="float32")
    except (ModelEndpointError, soundfile.LibsndfileError) as failed:
        raise NanoUnavailable(f"the Nano voice server did not speak the line: {failed}; start it with "
                              f"`python main.py serve-nano` (port 8793)") from failed
    samples = bring_to_target_rate(samples=samples, sample_rate=int(rate))
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=TARGET_RATE, speed=speed)

    return samples, TARGET_RATE
