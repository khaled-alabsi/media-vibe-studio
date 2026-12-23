"""The owner's cloned voice (MOSS-TTS Nano) as a second voice of the studio: a project's voice `owner-nano` is asked of the Nano
engine whatever engine the language has, and the `telephone` sound is one of the voice effects."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models import speech_engine_names
from services import music_bed_service
from services import tts_service


def test_the_owner_voice_is_spoken_by_the_nano_engine_and_the_kokoro_voices_are_not():
    owner = tts_service._build_speech_request(engine="kokoro", voice="owner-nano", speed=1.0, language="en", mood="calm",
                                              text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("the voice owner-nano is asked of the nano engine, am_puck of kokoro",
                  (owner.engine, puck.engine) == ("nano", "kokoro"), f"{owner.engine}, {puck.engine}")
    harness.check("a voice may name the nano engine", "nano" in speech_engine_names.ENGINE_NAMES)


def test_a_project_that_chose_the_owner_voice_narrates_in_it_whatever_the_language_engine_is():
    narrator = tts_service.find_narrator_voice(language="en", face_voice="owner-nano")
    other = tts_service.find_narrator_voice(language="de", face_voice="owner-nano")
    harness.check("the English narrator is owner-nano", narrator == "owner-nano", narrator)
    harness.check("a German video keeps its own German voice", other != "owner-nano", other)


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
