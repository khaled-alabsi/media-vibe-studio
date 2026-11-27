"""English spoken by Kokoro for the tests that speak real English animations: the default Chatterbox would load a speech
model onto the graphics card."""

from __future__ import annotations

import contextlib

import config
from support import model_server_fakes


@contextlib.contextmanager
def speak_english_with_kokoro():
    """English spoken by Kokoro af_heart while the block runs, the settings as they were after it. The program has no voice
    of its own, so a model server on a free port of this machine speaks it and `providers.speech.url` names that server."""

    narration = config.settings.narration
    old_engine, old_voice = narration.engines["en"], narration.voices["en"]
    narration.engines["en"], narration.voices["en"] = "kokoro", "af_heart"
    try:
        with model_server_fakes.serving_speech_engines():
            yield
    finally:
        narration.engines["en"], narration.voices["en"] = old_engine, old_voice
