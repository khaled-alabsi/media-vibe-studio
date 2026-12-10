"""Speak an animation with Ming-3.0-tts (MIT, inclusionAI) in a voice it designs from a written description.

Ming runs in its own Python environment through its repository's `infer.py`, so its pinned packages never meet this
program's. Every animation is designed from the description with Ming's fixed seed: an animation copied from a designed
reference clip came out flatter and grainier to the owner's ear, and no drift between animations was heard."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

MING_ENGINE = "ming"                                          # the engine name this voice is spoken under
MING_TIMEOUT_S = 900                                        # a Ming run that takes longer has hung
ERROR_LINES_SHOWN = 5                                         # the last lines of Ming's own output a failure shows


def find_unavailable_reason(ming_settings) -> str | None:
    """Give me, in plain words, why Ming cannot speak on this machine (`ming_settings` is `config.settings.narration.ming`
    and names no program for it), or None when it can."""

    if ming_settings.python and ming_settings.repository_dir:
        return None

    return ("Ming-3.0-tts is not set up on this machine: set `narration.ming.python` (the Python of its environment) and "
            "`narration.ming.repositoryDir` in playbook.local.json")


def speak_ming(ming_settings,
               text: str,
               voice_description: str) -> tuple[np.ndarray, int]:
    """Give me the animation spoken in the voice `voice_description` describes. `ming_settings` is
    `config.settings.narration.ming`."""

    with tempfile.TemporaryDirectory() as spoken_folder:
        spoken_path = Path(spoken_folder) / "animation.wav"
        command = [ming_settings.python, "infer.py", "--model_path", ming_settings.model, "--language_id", "English",
                   "--no_text_normalization", "--task", "VOICE_DESIGN", "--use_zero_spk_emb",
                   "--style", voice_description, "--text", text, "--output", str(spoken_path)]
        try:
            completed_process = subprocess.run(args=command, cwd=ming_settings.repository_dir, capture_output=True,
                                               text=True, timeout=MING_TIMEOUT_S)
        except subprocess.TimeoutExpired as hung:
            raise RuntimeError(f"Ming-3.0-tts did not finish within {MING_TIMEOUT_S} s") from hung
        if completed_process.returncode != 0:
            last_error_lines = "\n".join(completed_process.stderr.strip().splitlines()[-ERROR_LINES_SHOWN:])
            raise RuntimeError(f"Ming-3.0-tts stopped with exit code {completed_process.returncode}:\n"
                               f"{last_error_lines}")
        samples, sample_rate = soundfile.read(spoken_path, dtype="float32")

    return samples, int(sample_rate)
