"""The owner's own voice copied by Chatterbox (`chatterbox-copy`): the page's voice is spoken by the engine `chatterbox`
from the owner's recording (the one Pocket TTS copies too), at 1.25 by default with no effect, as the owner heard it and
chose it for a video. Chatterbox is a stand-in here: no model is loaded."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from services import tts_service


def _with_recording(recording: str):
    """Set the recording the owner's copied voices copy; give me a function that puts the old settings back."""

    old_narration = config.settings.narration
    config.settings.narration = old_narration.model_copy(update={
        "pocket_english": config.PocketEnglishSettings(clone_recording=recording)})

    def restore() -> None:
        config.settings.narration = old_narration

    return restore


def test_the_chatterbox_copy_voice_is_spoken_by_chatterbox_whatever_engine_the_language_has():
    copy = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy", speed=1.0, language="en",
                                             mood="calm", text="Hello.")
    quick = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy@1.15", speed=1.0, language="en",
                                              mood="calm", text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("chatterbox-copy (with or without a speed) is asked of chatterbox, am_puck of kokoro",
                  (copy.engine, quick.engine, puck.engine) == ("chatterbox", "chatterbox", "kokoro"),
                  f"{copy.engine}, {quick.engine}, {puck.engine}")
    harness.check("the project's chatterbox-copy is the narrator's voice in English",
                  tts_service.find_narrator_voice(language="en", face_voice="chatterbox-copy") == "chatterbox-copy")


def test_chatterbox_copies_the_owners_recording_at_1_25_unless_the_voice_names_its_own_speed():
    asked: list[tuple[str, float]] = []
    original = tts_service.chatterbox_speech_service.speak_chatterbox

    def fake_speak(text, reference_clip, speed, language, delivery):
        asked.append((str(reference_clip), round(speed, 3)))
        return np.zeros(2400, dtype=np.float32), 24000

    tts_service.chatterbox_speech_service.speak_chatterbox = fake_speak
    with tempfile.TemporaryDirectory() as folder:
        recording = str(Path(folder) / "me.wav")
        soundfile.write(recording, np.zeros(2400, dtype=np.float32), 24000)
        restore = _with_recording(recording)
        try:
            tts_service.ENGINES["chatterbox"](text="Hello.", voice="chatterbox-copy", speed=1.0, language="en", mood="calm")
            tts_service.ENGINES["chatterbox"](text="Hello.", voice="chatterbox-copy@1.0", speed=0.9, language="en",
                                              mood="calm")
            request = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy", speed=1.0, language="en",
                                                        mood="calm", text="Hello.")
            tts_service.synthesize_speech(request)
        finally:
            restore()
            tts_service.chatterbox_speech_service.speak_chatterbox = original
    harness.check("every call copies the owner's recording", all(clip == recording for clip, _ in asked), str(asked))
    harness.check("the default speed is 1.25, @1.0 with the language's 0.9 gives 0.9, and the model server's path 1.25",
                  [speed for _, speed in asked] == [1.25, 0.9, 1.25], str(asked))


def test_no_recording_set_is_said_by_name():
    restore = _with_recording("")
    try:
        try:
            tts_service._make_reference_clip("chatterbox-copy")
            message = ""
        except tts_service.NarrationUnavailable as unavailable:
            message = str(unavailable)
    finally:
        restore()
    harness.check("a missing recording names the setting to set", "cloneRecording" in message, message)
