"""Stand-ins for the announcer opening's tests: a voice server that answers every line with a tone and notes what it was asked, a
speech reader that answers the sentences it is given, and the pitch and loudness steps (FFmpeg) replaced by ones that need none."""

from __future__ import annotations

import contextlib
import tempfile
from pathlib import Path

import numpy as np

from support import model_server_fakes

import config
from model_server import http_server
from model_server.host_device import HostDeviceSpec
from model_server.host_handles import HostHandles
from models.speech_request import SpeechRequest
from services import announcer_mix_service
from services import announcer_opening_service
from services import transcription_wire_service
from services import tts_service


class Transcriber:
    """The speech reader: it answers the sentences it is given in the order the recordings come, the last one for every
    recording after them (or, cycling, starting again from the first)."""

    def __init__(self,
                 answer_list: list[str],
                 is_cycling: bool = False) -> None:
        self.answer_list = answer_list
        self.is_cycling = is_cycling
        self.call_count = 0

    def __call__(self,
                 audio_bytes: bytes,
                 language: str) -> str:
        position = self.call_count % len(self.answer_list) if self.is_cycling else min(self.call_count, len(self.answer_list) - 1)
        self.call_count += 1

        return self.answer_list[position]


@contextlib.contextmanager
def serving_announcer_voice(answer_list: list[str] | None,
                            rate: int,
                            is_cycling: bool = False,
                            engine_name_list: tuple[str, ...] = ("zonos3",)):
    """Run a voice server on a free port whose engines of `engine_name_list` each answer with a tone (a line with a seed gets a
    tone of its own), and a speech reader that answers `answer_list` (None: no speech reader named), with the program's two
    caches in a new folder and the pitch and loudness steps replaced; give me the requests the voice was asked for and the
    reader. All of it is put back at the end of the block."""

    request_list: list[SpeechRequest] = []

    def speak(request: SpeechRequest):
        request_list.append(request)

        return model_server_fakes.build_tone(seconds=0.8, frequency=200.0 + (request.seed or 0)), model_server_fakes.SAMPLE_RATE

    def set_loudness_unchanged(samples: np.ndarray,
                               rate: int,
                               target_lufs: float,
                               work_dir: Path):
        return announcer_mix_service._to_rate(samples=samples, from_rate=announcer_mix_service.MIX_RATE, to_rate=rate), None

    transcriber = Transcriber(answer_list or [""], is_cycling=is_cycling)
    handles = HostHandles(speech_engine_name_list=list(engine_name_list), speak=speak, transcribe=transcriber,
                          transcription_model_name=transcription_wire_service.TRANSCRIPTION_MODEL)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None
    saved_providers, saved_cache, saved_opening_cache = config.settings.providers, tts_service.CACHE_DIR, announcer_opening_service.CACHE_DIR
    saved_pitch, saved_loudness = announcer_mix_service.apply_pitch_and_tempo, announcer_mix_service.set_loudness
    cache_root = Path(tempfile.mkdtemp())
    tts_service.CACHE_DIR, announcer_opening_service.CACHE_DIR = cache_root / "tts", cache_root / "announcer"
    url = f"http://127.0.0.1:{server.server_address[1]}/v1"
    named = {**saved_providers.model_dump(exclude_unset=True), "speech": {"url": url},
             "transcription": {"url": url if answer_list is not None else ""}}
    with model_server_fakes.serving(server):
        config.settings.providers = config.Settings(**{"providers": named}).providers
        announcer_mix_service.apply_pitch_and_tempo = lambda samples, rate, semitones, tempo: samples
        announcer_mix_service.set_loudness = set_loudness_unchanged
        try:
            yield request_list, transcriber
        finally:
            config.settings.providers = saved_providers
            tts_service.CACHE_DIR, announcer_opening_service.CACHE_DIR = saved_cache, saved_opening_cache
            announcer_mix_service.apply_pitch_and_tempo, announcer_mix_service.set_loudness = saved_pitch, saved_loudness
