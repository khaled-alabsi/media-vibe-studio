"""Speak an animation with Higgs TTS 3 in the Arabic reference voice, through the Higgs voice server (`mvs serve-higgs`,
port 8794): the server holds the model on an NVIDIA card, this module sends the line and brings the answer to the mono
24 kHz the other voices speak at."""

from __future__ import annotations

import io
import os
import socket
import urllib.parse

import numpy as np
import soundfile

from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from services import chatterbox_speech_service
from services import model_endpoint_client
from services import nano_speech_service

HIGGS_ENGINE = "higgs"                                        # the engine name a Higgs voice is spoken under (`higgs:arabic-thaddeus`)
HIGGS_VOICES = frozenset({"arabic-thaddeus"})                 # the voice names the Higgs server knows (its reference recordings)
HIGGS_URL_ENV = "MVS_HIGGS_URL"                               # overrides the server's address, up to and including `/v1`
DEFAULT_HIGGS_URL = "http://127.0.0.1:8794/v1"
SPEECH_PATH = "audio/speech"
ANSWER_TIMEOUT_S = 0.5                                        # how long the model list waits to learn whether Higgs's server answers
REQUEST_TIMEOUT_S = 900                                       # about 1.2 s of work for 1 s of speech on the PC's card, a long line takes minutes


class HiggsUnavailable(RuntimeError):
    """The Higgs server does not answer or sent something that is not audio; the message says how to start it."""


def find_unavailable_reason() -> str | None:
    """Give me, in plain words, why Higgs cannot speak now (nothing answers at its server's address within
    `ANSWER_TIMEOUT_S`), or None when its server answers."""

    server_url = os.environ.get(HIGGS_URL_ENV, DEFAULT_HIGGS_URL)
    address = urllib.parse.urlsplit(server_url)
    try:
        socket.create_connection(address=(address.hostname, address.port or 80), timeout=ANSWER_TIMEOUT_S).close()
    except OSError:                                           # nothing listens there, or the machine does not answer in time
        return f"the Higgs voice server does not answer at {server_url}: start it with `python main.py serve-higgs` (port 8794)"

    return None


def speak_higgs(text: str,
                voice: str,
                speed: float) -> tuple[np.ndarray, int]:
    """Give me the animation spoken by Higgs in `voice` as mono samples at 24 kHz; a speed other than 1.0 is applied
    afterwards, since the model has none."""

    endpoint = ModelEndpointSpec(base_url=os.environ.get(HIGGS_URL_ENV, DEFAULT_HIGGS_URL), api_key_env="",
                                 timeout_s=REQUEST_TIMEOUT_S)
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=SPEECH_PATH,
                                                        body={"model": HIGGS_ENGINE, "voice": voice, "input": text,
                                                              "response_format": "wav"})
        samples, rate = soundfile.read(io.BytesIO(wav), dtype="float32")
    except (ModelEndpointError, soundfile.LibsndfileError) as failed:
        raise HiggsUnavailable(f"the Higgs voice server did not speak the line: {failed}; start it with "
                               f"`python main.py serve-higgs` (port 8794)") from failed
    samples = nano_speech_service.bring_to_target_rate(samples=samples, sample_rate=int(rate))
    if speed != 1.0:
        samples = chatterbox_speech_service.apply_speech_speed(samples=samples, sample_rate=nano_speech_service.TARGET_RATE,
                                                               speed=speed)

    return samples, nano_speech_service.TARGET_RATE
