"""The owner's own voice copied by Chatterbox (`chatterbox-copy`): the page's voice is asked of the engine `chatterbox`, with its
speed after the `@`, at 1.25 by default as the owner heard it and chose it for a video."""

from __future__ import annotations

from support import harness

from services import tts_service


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


def test_the_copied_voice_speaks_at_1_25_unless_the_voice_names_its_own_speed():
    speed_dict = {voice: tts_service.split_chatterbox_voice(voice)
                  for voice in ("chatterbox-copy", "chatterbox-copy@1.0", "Emily")}
    harness.check("the copied voice speaks at 1.25, @1.0 sets 1.0, and another voice speaks at 1.0",
                  speed_dict == {"chatterbox-copy": ("chatterbox-copy", 1.25), "chatterbox-copy@1.0": ("chatterbox-copy", 1.0),
                                 "Emily": ("Emily", 1.0)}, str(speed_dict))
    try:
        tts_service.split_chatterbox_voice("chatterbox-copy@fast")
        message = ""
    except tts_service.NarrationUnavailable as unavailable:
        message = str(unavailable)
    harness.check("a speed that is no number is refused by name", "chatterbox-copy@1.15" in message, message)
