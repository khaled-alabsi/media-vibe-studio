"""Kyutai's English Pocket TTS as a narrator voice: the studio's voice `pocket-jean` is spoken by the engine `pocket_en`, the
voice `pocket-copy` copies the recording the settings name, and a cloning model Hugging Face keeps locked is said in one plain
sentence. The model is a stand-in in the unit run; the case that speaks with the real model runs only with `--integration`."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import config
from model_server import http_server
from model_server.host_device import HostDevice
from model_server.host_handles import HostHandles
from services import pocket_english_speech_service
from services import tts_service


class _FakeModel:
    """A Pocket TTS model that holds no weights: it says whether it can copy a voice, and answers a tone for a line."""

    sample_rate = 24000

    def __init__(self,
                 has_voice_cloning: bool) -> None:
        self.has_voice_cloning = has_voice_cloning
        self.state_calls: list = []

    def get_state_for_audio_prompt(self,
                                   source,
                                   truncate: bool = False):
        self.state_calls.append(source)

        return {"voice": str(source)}

    def generate_audio(self,
                       voice_state,
                       text: str,
                       copy_state: bool = True):
        import torch

        return torch.from_numpy(model_server_fakes.build_tone(seconds=0.4))


class _Fakes:
    """The model, the list of built-in voices and the cloning recording a test replaces, put back by `restore`."""

    def __init__(self,
                 has_voice_cloning: bool,
                 recording: str = "") -> None:
        self.model = _FakeModel(has_voice_cloning=has_voice_cloning)
        self.saved = (pocket_english_speech_service._load_model, pocket_english_speech_service._find_builtin_names,
                      config.settings.narration)
        pocket_english_speech_service._load_model = lambda: self.model
        pocket_english_speech_service._find_builtin_names = lambda: ["alba", "jean", "marius"]
        pocket_english_speech_service._load_voice_state.cache_clear()
        config.settings.narration = self.saved[2].model_copy(update={"pocket_english": config.PocketEnglishSettings(
            clone_recording=recording)})
        self.saved_environment = os.environ.pop(pocket_english_speech_service.CLONE_RECORDING_ENV, None)

    def restore(self) -> None:
        pocket_english_speech_service._load_model, pocket_english_speech_service._find_builtin_names = self.saved[:2]
        pocket_english_speech_service._load_voice_state.cache_clear()
        config.settings.narration = self.saved[2]
        os.environ.pop(pocket_english_speech_service.CLONE_RECORDING_ENV, None)
        if self.saved_environment is not None:
            os.environ[pocket_english_speech_service.CLONE_RECORDING_ENV] = self.saved_environment


def _write_recording(folder: str) -> str:
    path = Path(folder) / "me.wav"
    soundfile.write(path, model_server_fakes.build_tone(seconds=0.5), 24000, subtype="PCM_16")

    return str(path)


def test_the_page_voices_are_spoken_by_the_pocket_english_engine_and_the_kokoro_voices_are_not():
    jean = tts_service._build_speech_request(engine="kokoro", voice="pocket-jean", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    copy = tts_service._build_speech_request(engine="kokoro", voice="pocket-copy", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("pocket-jean and pocket-copy are asked of pocket_en, am_puck of kokoro",
                  (jean.engine, copy.engine, puck.engine) == ("pocket_en", "pocket_en", "kokoro"),
                  f"{jean.engine}, {copy.engine}, {puck.engine}")
    harness.check("the model server knows the pocket_en engine, and the Turkish pocket engine is still there",
                  "pocket_en" in tts_service.ENGINES and "pocket" in tts_service.ENGINES)
    harness.check("the pocket_en request carries no mood: the voice has none", jean.mood == "",
                  repr(jean.mood))


def test_a_pocket_voice_is_given_its_numbers_as_words_defect():
    # Defect: the owner's cloned voice said "202" as "two" and "29.5" as "two nine": Pocket TTS reads digits wrong.
    # Fix: a line for a Pocket English voice has its numbers written as words before it is sent, so it says them right
    request = tts_service._build_speech_request(engine="kokoro", voice="pocket-copy", speed=1.0, language="en",
                                                mood="calm", text="It read 202 tokens a second and wrote 29.5; "
                                                                  "1,280 instead of 12,800, a 1M prompt, 48%.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="It read 202 tokens.")
    expected_text = ("It read two hundred and two tokens a second and wrote twenty-nine point five; one thousand two "
                     "hundred and eighty instead of twelve thousand eight hundred, a one M prompt, forty-eight percent.")
    harness.check("the Pocket voice is given every number as words", request.text == expected_text, request.text)
    harness.check("a Kokoro voice keeps its digits: it reads them right", puck.text == "It read 202 tokens.", puck.text)
    spelled_list = [pocket_english_speech_service.build_spoken_text(text=number) for number in
                    ("0", "7", "13", "40", "105", "1000", "250,000", "1000000", "3.05")]
    harness.check("whole numbers and decimals are said as words",
                  spelled_list == ["zero", "seven", "thirteen", "forty", "one hundred and five", "one thousand",
                                   "two hundred and fifty thousand", "one million", "three point zero five"],
                  str(spelled_list))
    harness.check("a number inside a name is left alone", pocket_english_speech_service.build_spoken_text(
        text="Q3_K_XL and v2.1") == "Q3_K_XL and v2.1")


def test_a_project_that_chose_jean_narrates_in_it_in_english_only():
    english = tts_service.find_narrator_voice(language="en", face_voice="pocket-jean")
    german = tts_service.find_narrator_voice(language="de", face_voice="pocket-jean")
    harness.check("the English narrator is pocket-jean", english == "pocket-jean", english)
    harness.check("a German video keeps its own German voice", german != "pocket-jean", german)


def test_a_built_in_voice_a_page_id_and_a_recording_path_each_name_what_pocket_tts_is_given():
    fakes = _Fakes(has_voice_cloning=True)
    try:
        with tempfile.TemporaryDirectory() as folder:
            recording = _write_recording(folder)
            sources = {voice: pocket_english_speech_service.find_voice_source(voice)
                       for voice in ("jean", "pocket-jean", recording)}
            harness.check("jean and pocket-jean both give the built-in name jean, a path gives itself",
                          sources == {"jean": "jean", "pocket-jean": "jean", recording: recording}, str(sources))
            try:
                pocket_english_speech_service.find_voice_source("pocket-nobody")
                message = ""
            except pocket_english_speech_service.PocketEnglishUnavailable as unavailable:
                message = str(unavailable)
            harness.check("a name Pocket TTS lacks is refused with the names it has", "alba, jean, marius" in message, message)
    finally:
        fakes.restore()


def test_pocket_copy_copies_the_recording_the_settings_or_the_environment_name_and_says_when_none_is_set():
    with tempfile.TemporaryDirectory() as folder:
        recording = _write_recording(folder)
        fakes = _Fakes(has_voice_cloning=True, recording=recording)
        try:
            harness.check("the settings' recording is the source",
                          pocket_english_speech_service.find_voice_source("pocket-copy") == recording)
            os.environ[pocket_english_speech_service.CLONE_RECORDING_ENV] = str(Path(folder) / "other.wav")
            soundfile.write(Path(folder) / "other.wav", model_server_fakes.build_tone(seconds=0.2), 24000)
            harness.check("the environment's recording wins over the settings'",
                          pocket_english_speech_service.find_voice_source("pocket-copy") == str(Path(folder) / "other.wav"))
        finally:
            fakes.restore()
        fakes = _Fakes(has_voice_cloning=True, recording="")
        try:
            for what, wanted in (("", "cloneRecording"), (str(Path(folder) / "gone.wav"), "gone.wav")):
                config.settings.narration = config.settings.narration.model_copy(update={
                    "pocket_english": config.PocketEnglishSettings(clone_recording=what)})
                try:
                    pocket_english_speech_service.find_voice_source("pocket-copy")
                    message = ""
                except pocket_english_speech_service.PocketEnglishUnavailable as unavailable:
                    message = str(unavailable)
                harness.check(f"no or a missing recording is said by name ({wanted})", wanted in message, message)
        finally:
            fakes.restore()


def test_a_line_is_spoken_as_mono_24_kilohertz_and_a_recording_is_copied_as_a_path():
    with tempfile.TemporaryDirectory() as folder:
        recording = _write_recording(folder)
        fakes = _Fakes(has_voice_cloning=True, recording=recording)
        try:
            samples, rate = tts_service.ENGINES["pocket_en"](text="Hello.", voice="pocket-jean", speed=1.0, language="en",
                                                             mood="calm")
            copied, copied_rate = tts_service.ENGINES["pocket_en"](text="Hello.", voice="pocket-copy@1.0", speed=1.0,
                                                                   language="en", mood="calm")
            harness.check("the line is mono 24 kHz and as long as the stand-in's 0.4 s",
                          samples.ndim == 1 and rate == 24000 and abs(len(samples) / rate - 0.4) < 0.01,
                          f"{samples.shape} at {rate}")
            harness.check("the built-in voice was given by name and the recording as a Path",
                          fakes.model.state_calls == ["jean", Path(recording)], str(fakes.model.state_calls))
            harness.check("the copied line has the same rate", copied_rate == 24000 and copied.ndim == 1)
            try:
                tts_service.ENGINES["pocket_en"](text="Hallo.", voice="pocket-jean", speed=1.0, language="de", mood="calm")
                message = ""
            except tts_service.NarrationUnavailable as unavailable:
                message = str(unavailable)
            harness.check("another language than English is refused by name", "only English" in message, message)
        finally:
            fakes.restore()


def test_a_locked_cloning_model_is_said_in_one_plain_sentence_through_the_server_and_the_client():
    # Defect guarded: a copy of a recording with a cloning model Hugging Face keeps locked answered the program with
    # "<url>/audio/speech answered HTTP 500: NarrationUnavailable: ..." and a trace in the server's log; the sentence alone
    # must reach the caller, which shows it on the page
    with tempfile.TemporaryDirectory() as folder:
        recording = _write_recording(folder)
        fakes = _Fakes(has_voice_cloning=False, recording=recording)
        messages: list[str] = []
        server = http_server.build_model_server(host="127.0.0.1", port=0, device=HostDevice("cpu", "cpu"),
                                                handles=HostHandles(
                                                    speech_engine_name_list=sorted(tts_service.ENGINES),
                                                    speak=tts_service.synthesize_speech))
        server.log = messages.append
        saved_cache, saved_providers = tts_service.CACHE_DIR, config.settings.providers
        tts_service.CACHE_DIR = Path(folder) / "cache"
        try:
            with model_server_fakes.serving(server):
                config.settings.providers = config.Settings(**{"providers": {"speech": {
                    "url": f"http://127.0.0.1:{server.server_address[1]}/v1"}}}).providers
                try:
                    tts_service.speak_with_engine(engine="kokoro", voice="pocket-copy", text="Hello there.", language="en")
                    message = ""
                except tts_service.NarrationUnavailable as unavailable:
                    message = str(unavailable)
                built_in = tts_service.speak_with_engine(engine="kokoro", voice="pocket-jean", text="Hello there.",
                                                         language="en")
                built_in_bytes = built_in.stat().st_size                 # read before the cache folder is removed
        finally:
            tts_service.CACHE_DIR, config.settings.providers = saved_cache, saved_providers
            fakes.restore()
    harness.check("the caller gets the locked-model sentence", pocket_english_speech_service.CLONE_LOCKED_SENTENCE == message,
                  message)
    harness.check("the sentence names Hugging Face and the gated models, with no URL, status or trace",
                  "locked on Hugging Face until your token may read gated models" in message and "http://" not in message
                  and "HTTP" not in message and "Traceback" not in message, message)
    harness.check("a built-in voice still speaks with the locked model", built_in_bytes > 1000, str(built_in_bytes))


def test_the_owner_voice_defaults_to_1_25_and_a_voice_can_carry_its_own_speed_that_multiplies_the_languages():
    asked: list[float] = []
    original = tts_service.chatterbox_speech_service.apply_speech_speed
    tts_service.chatterbox_speech_service.apply_speech_speed = lambda samples, sample_rate, speed: (asked.append(speed),
                                                                                                    samples)[1]
    with tempfile.TemporaryDirectory() as folder:
        fakes = _Fakes(has_voice_cloning=True, recording=_write_recording(folder))
        try:
            for voice, speed in (("pocket-jean", 1.0), ("pocket-copy", 1.0), ("pocket-copy@1.0", 1.0), ("pocket-jean@1.3", 1.0),
                                 ("pocket-copy@1.3", 0.9)):
                tts_service.ENGINES["pocket_en"](text="Hello.", voice=voice, speed=speed, language="en", mood="calm")
            try:
                tts_service.ENGINES["pocket_en"](text="Hello.", voice="pocket-jean@fast", speed=1.0, language="en", mood="calm")
                message = ""
            except tts_service.NarrationUnavailable as unavailable:
                message = str(unavailable)
        finally:
            fakes.restore()
            tts_service.chatterbox_speech_service.apply_speech_speed = original
    harness.check("Jean is not stretched, the owner's voice is stretched 1.25 by default, @1.0 leaves it unchanged, @1.3 sets 1.3 "
                  "and the language's 0.9 multiplies it", [round(speed, 3) for speed in asked] == [1.25, 1.3, 1.17],
                  str(asked))
    harness.check("a speed that is no number is refused by name", "pocket-jean@1.15" in message, message)


def test_a_line_at_speed_1_15_is_about_13_percent_shorter_with_the_pitch_kept():
    # the speed is FFmpeg's atempo: a unit run stops it (it starts a process), `--integration` runs it
    with tempfile.TemporaryDirectory() as folder:
        fakes = _Fakes(has_voice_cloning=True, recording=_write_recording(folder))
        try:
            plain, rate = tts_service.ENGINES["pocket_en"](text="Hello.", voice="pocket-copy@1.0", speed=1.0, language="en",
                                                           mood="calm")
            quick, _ = tts_service.ENGINES["pocket_en"](text="Hello.", voice="pocket-copy@1.15", speed=1.0, language="en",
                                                        mood="calm")
        finally:
            fakes.restore()
    shorter = 1 - len(quick) / len(plain)
    harness.check("a speed of 1.15 makes the same line about 13% shorter", 0.11 < shorter < 0.15, f"{shorter:.3f}")

    def dominant_frequency(samples: np.ndarray) -> float:
        return float(np.argmax(np.abs(np.fft.rfft(samples))) * rate / len(samples))

    harness.check("the pitch is kept: the 220 Hz tone is still about 220 Hz",
                  abs(dominant_frequency(quick) - 220) < 15 and abs(dominant_frequency(plain) - 220) < 15,
                  f"{dominant_frequency(plain):.0f} Hz, {dominant_frequency(quick):.0f} Hz")


def test_the_real_pocket_tts_speaks_jean_through_the_program_with_the_model_loaded():
    # loads the real model (about 0.5 GB of memory, a few seconds a sentence on the processor): only `--integration` runs it
    if "--integration" not in sys.argv:
        return
    pocket_english_speech_service._load_model.cache_clear()
    pocket_english_speech_service._load_voice_state.cache_clear()
    samples, rate = tts_service.ENGINES["pocket_en"](text="The river turns twice before it reaches the old bridge.",
                                                     voice="pocket-jean", speed=1.0, language="en", mood="calm")
    harness.check("Jean speaks a sentence of at least two seconds at 24 kHz, loud enough to hear",
                  rate == 24000 and len(samples) / rate > 2.0 and float(np.max(np.abs(samples))) > 0.05,
                  f"{len(samples) / rate:.2f} s, peak {float(np.max(np.abs(samples))):.3f}")
