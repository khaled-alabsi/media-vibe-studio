"""The owner's cloned voice (MOSS-TTS Nano) as a second voice of the studio: a project's voice `owner-nano` is spoken by the
Nano engine, its line comes back as mono 24 kHz like Kokoro's, and the `telephone` sound is one of the voice effects. The
Nano server is a stand-in that answers a 48 kHz stereo WAV; no model is loaded."""

from __future__ import annotations

import io
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from services import music_bed_service
from services import nano_speech_service
from services import tts_service


def _serve_stand_in_nano() -> tuple[ThreadingHTTPServer, list[dict]]:
    """A server that answers every speech request with 0.5 s of a 440 Hz tone, 48 kHz stereo, and keeps the bodies."""

    bodies: list[dict] = []
    tone = (0.3 * np.sin(2 * np.pi * 440 * np.arange(24000) / 48000)).astype(np.float32)
    buffer = io.BytesIO()
    soundfile.write(buffer, np.stack([tone, tone], axis=1), 48000, format="WAV", subtype="PCM_16")

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            import json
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


def test_the_owner_voice_is_spoken_by_the_nano_engine_and_the_kokoro_voices_are_not():
    owner = tts_service._build_speech_request(engine="kokoro", voice="owner-nano", speed=1.0, language="en", mood="calm",
                                              text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("the voice owner-nano is asked of the nano engine, am_puck of kokoro",
                  (owner.engine, puck.engine) == ("nano", "kokoro"), f"{owner.engine}, {puck.engine}")
    harness.check("the model server knows the nano engine", "nano" in tts_service.ENGINES)


def test_a_project_that_chose_the_owner_voice_narrates_in_it_whatever_the_language_engine_is():
    narrator = tts_service.find_narrator_voice(language="en", face_voice="owner-nano")
    other = tts_service.find_narrator_voice(language="de", face_voice="owner-nano")
    harness.check("the English narrator is owner-nano", narrator == "owner-nano", narrator)
    harness.check("a German video keeps its own German voice", other != "owner-nano", other)


def test_a_nano_line_comes_back_as_mono_24_kilohertz_and_names_the_voice():
    server, bodies = _serve_stand_in_nano()
    os.environ[nano_speech_service.NANO_URL_ENV] = f"http://127.0.0.1:{server.server_address[1]}/v1"
    try:
        samples, rate = tts_service.ENGINES["nano"](text="Hello.", voice="owner-nano", speed=1.0, language="en", mood="calm")
    finally:
        del os.environ[nano_speech_service.NANO_URL_ENV]
        server.shutdown()
    harness.check("the line is mono 24 kHz and as long as the stand-in's 0.5 s",
                  samples.ndim == 1 and rate == 24000 and abs(len(samples) / rate - 0.5) < 0.01,
                  f"{samples.shape} at {rate}")
    harness.check("the server was asked for the voice and the text",
                  bodies and bodies[0]["voice"] == "owner-nano" and bodies[0]["input"] == "Hello.", str(bodies))


def test_a_missing_nano_server_is_said_with_the_command_that_starts_it():
    os.environ[nano_speech_service.NANO_URL_ENV] = "http://127.0.0.1:1/v1"
    try:
        tts_service.ENGINES["nano"](text="Hello.", voice="owner-nano", speed=1.0, language="en", mood="calm")
        message = ""
    except tts_service.NarrationUnavailable as unavailable:
        message = str(unavailable)
    finally:
        del os.environ[nano_speech_service.NANO_URL_ENV]
    harness.check("the refusal names serve-nano", "serve-nano" in message, message)


def test_the_telephone_effect_is_offered_and_narrows_the_voice():
    offered = [effect["id"] for effect in music_bed_service.list_voice_effects()]
    harness.check("telephone is offered next to neon-radio", "telephone" in offered and "neon-radio" in offered, str(offered))
    with tempfile.TemporaryDirectory() as work:
        source, made = Path(work) / "in.wav", Path(work) / "out.wav"
        rate = 24000
        moment = np.arange(rate) / rate
        # a 100 Hz hum and a 1 kHz tone together: the loudness step levels the whole, so the telephone's cut shows as the
        # hum's share of what is left
        mixed = 0.15 * np.sin(2 * np.pi * 100 * moment) + 0.15 * np.sin(2 * np.pi * 1000 * moment)
        soundfile.write(source, mixed.astype(np.float32), rate)
        music_bed_service.apply_voice_effect(narration_file=source, effect_id="telephone", output_file=made)
        out, out_rate = soundfile.read(made, dtype="float32")
        spectrum = np.abs(np.fft.rfft(out))
        bins = np.fft.rfftfreq(len(out), 1 / out_rate)
        low_level = float(spectrum[np.argmin(np.abs(bins - 100))])
        high_level = float(spectrum[np.argmin(np.abs(bins - 1000))])
    harness.check("the 100 Hz hum is far weaker than the 1 kHz tone after the telephone effect", low_level < high_level / 5,
                  f"{low_level:.4f} vs {high_level:.4f}")
    harness.check("the effect gives the voice back at 24 kHz", out_rate == 24000, str(out_rate))
