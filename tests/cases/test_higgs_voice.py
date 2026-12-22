"""The Arabic Higgs voice as a voice of the studio: a project's voice `higgs:arabic-thaddeus` is spoken by the Higgs engine, its
line comes back as mono 24 kHz like Kokoro's, a missing server is said with the command that starts it, and the model server
lists the engine with its licence conditions and its credit. The Higgs server is a stand-in that answers a 22.05 kHz
stereo WAV; no model is loaded."""

from __future__ import annotations

import io
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import soundfile

from support import harness

from services import higgs_speech_service
from services import model_facts_service
from services import run_input_service
from services import tts_service
from services import voice_catalogue_service
from utils import spoken_word_match_utils


def _serve_stand_in_higgs() -> tuple[ThreadingHTTPServer, list[dict]]:
    """A server that answers every speech request with 0.5 s of a 440 Hz tone, 22.05 kHz stereo, and keeps the bodies."""

    bodies: list[dict] = []
    tone = (0.3 * np.sin(2 * np.pi * 440 * np.arange(11025) / 22050)).astype(np.float32)
    buffer = io.BytesIO()
    soundfile.write(buffer, np.stack([tone, tone], axis=1), 22050, format="WAV", subtype="PCM_16")

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            bodies.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(buffer.getvalue())))
            self.end_headers()
            self.wfile.write(buffer.getvalue())

        def log_message(self, format: str, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    return server, bodies


def test_a_voice_that_names_the_higgs_engine_is_asked_of_it_without_the_name():
    request = tts_service._build_speech_request(engine="kokoro", voice="higgs:arabic-thaddeus", speed=1.0, language="ar",
                                                mood="calm", text="مرحبا.")
    harness.check("the voice is asked of the higgs engine as arabic-thaddeus",
                  (request.engine, request.voice) == ("higgs", "arabic-thaddeus"), f"{request.engine}, {request.voice}")
    harness.check("the model server knows the higgs engine", "higgs" in tts_service.ENGINES)


def test_a_higgs_line_comes_back_as_mono_24_kilohertz_and_names_the_voice():
    server, bodies = _serve_stand_in_higgs()
    os.environ[higgs_speech_service.HIGGS_URL_ENV] = f"http://127.0.0.1:{server.server_address[1]}/v1"
    try:
        samples, rate = tts_service.ENGINES["higgs"](text="مرحبا.", voice="arabic-thaddeus", speed=1.0, language="ar",
                                                     mood="calm")
    finally:
        del os.environ[higgs_speech_service.HIGGS_URL_ENV]
        server.shutdown()
    harness.check("the line is mono 24 kHz and as long as the stand-in's 0.5 s",
                  samples.ndim == 1 and rate == 24000 and abs(len(samples) / rate - 0.5) < 0.01,
                  f"{samples.shape} at {rate}")
    harness.check("the server was asked for the voice and the text",
                  bodies and bodies[0]["voice"] == "arabic-thaddeus" and bodies[0]["input"] == "مرحبا.", str(bodies))


def test_a_missing_higgs_server_is_said_with_the_command_that_starts_it():
    os.environ[higgs_speech_service.HIGGS_URL_ENV] = "http://127.0.0.1:1/v1"
    try:
        tts_service.ENGINES["higgs"](text="مرحبا.", voice="arabic-thaddeus", speed=1.0, language="ar", mood="calm")
        message = ""
    except tts_service.NarrationUnavailable as unavailable:
        message = str(unavailable)
    finally:
        del os.environ[higgs_speech_service.HIGGS_URL_ENV]
    harness.check("the refusal names serve-higgs", "serve-higgs" in message, message)


def test_arabic_is_a_language_of_the_program_spoken_by_higgs_and_read_back_with_or_without_vowel_marks():
    engine, voice = tts_service.find_voice("ar")
    harness.check("an Arabic video is narrated by higgs in the Arabic voice", (engine, voice) == ("higgs", "arabic-thaddeus"),
                  f"{engine}, {voice}")
    harness.check("a run accepts the language ar", "ar" in run_input_service.SUPPORTED_LANGUAGES)
    marked = spoken_word_match_utils.build_word_list(text="فِي لَيْلَةٍ وَاحِدَةٍ، قَتَلَ غَازُ بُحَيْرَةِ", language="ar")
    plain = spoken_word_match_utils.build_word_list(text="في ليله واحده قتل غاز بحيره", language="ar")
    harness.check("the words of a line are the same with its vowel marks and with the letters a speech reader writes",
                  marked == plain and len(plain) == 6, f"{marked} against {plain}")


def test_the_model_server_lists_higgs_with_its_licence_conditions_and_its_credit():
    facts = model_facts_service.describe_model(model_id="higgs")
    harness.check("the model is known", facts is not None)
    details = facts["details"]
    harness.check("its licence is the research and non-commercial one", "Non-Commercial" in facts["licence"], facts["licence"])
    harness.check("its credit and its conditions are carried",
                  "Higgs Audio" in (details["credit_line"] or "") and "consent" in (details["conditions"] or ""), str(details))
    harness.check("the voice catalogue offers the Arabic voice",
                  any(voice["engine"] == "higgs" and voice["id"] == "arabic-thaddeus" and voice["language"] == "ar"
                      for voice in voice_catalogue_service.list_voices()), "no higgs voice listed")
