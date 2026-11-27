"""English spoken by Kokoro for the tests that speak real English animations: the default Chatterbox would load a speech
model onto the graphics card."""

from __future__ import annotations

import contextlib

import config


@contextlib.contextmanager
def speak_english_with_kokoro():
    """English spoken by Kokoro af_heart while the block runs, the settings as they were after it."""

    narration = config.settings.narration
    old_engine, old_voice = narration.engines["en"], narration.voices["en"]
    narration.engines["en"], narration.voices["en"] = "kokoro", "af_heart"
    try:
        yield
    finally:
        narration.engines["en"], narration.voices["en"] = old_engine, old_voice
