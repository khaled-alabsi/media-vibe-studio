"""Measure how many times as long a finished video's voice speaks the same lines as a Kokoro voice at speed 1.0.

Usage: .venv/bin/python scripts/measure_voice_pace.py <run folder with 02_script.json and 03_audio/> <kokoro voice> [count]
Prints, per line, the spoken seconds (a silence over 0.25 s left out) of the video's voice and of Kokoro, then one last
line: the lines counted, both sums and `final / kokoro`, the pace to put in `src/models/draft_voice.py`. `count` is how many
lines to measure, 30 when left out. The first run needs the Kokoro files (`mvs fetch-assets`); nothing else is downloaded.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from models.speech_request import SpeechRequest  # noqa: E402
from services import tts_service  # noqa: E402

FRAME_SECONDS = 0.02                                          # loudness is judged in 20 ms frames
LONG_GAP_SECONDS = 0.25                                       # a quiet stretch longer than this is a pause, not speech
LOUD_FLOOR = 0.01                                             # a frame is loud above this level ...
LOUD_SHARE_OF_PEAK = 0.06                                     # ... and above this share of the sound's loudest frame
DEFAULT_COUNT = 30


def _read_lines(run_dir: Path) -> list[tuple[str, str, Path]]:
    """Give me every line of the run that has a spoken file: its label (`scene a1`), its words and its WAV."""

    script = json.loads((run_dir / "02_script.json").read_text(encoding="utf-8"))
    line_list = []
    for scene in script["scenes"]:
        for number, animation in enumerate(scene["animations"], start=1):
            wav = run_dir / "03_audio" / scene["id"] / f"animation-{number:02d}.wav"
            if wav.exists():
                line_list.append((f"{scene['id']} a{number}", animation["text"], wav))

    return line_list


def _speak_kokoro(text: str,
                  voice: str) -> tuple[np.ndarray, int]:
    request = SpeechRequest(engine="kokoro", voice=voice, text=text, speed=1.0, language="en", mood="calm")

    return tts_service.synthesize_speech(request=request)


def spoken_seconds(samples: np.ndarray,
                   rate: int) -> float:
    """Give me the seconds of a sound that are speech: the quiet before the first word and after the last one, and every
    quiet stretch longer than LONG_GAP_SECONDS, are left out; a shorter quiet stretch between two words stays in."""

    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    frame = int(rate * FRAME_SECONDS)
    count = len(samples) // frame
    if not count:
        return 0.0
    level = np.abs(samples[:count * frame]).reshape(count, frame).max(axis=1)
    loud = level > max(LOUD_FLOOR, LOUD_SHARE_OF_PEAK * float(level.max()))
    total, quiet_run = 0, 0
    started = False
    for is_loud in loud:
        if is_loud:
            if started and quiet_run * FRAME_SECONDS <= LONG_GAP_SECONDS:
                total += quiet_run
            total += 1
            quiet_run = 0
            started = True
        else:
            quiet_run += 1

    return total * FRAME_SECONDS


def measure_pace(run_dir: Path,
                 voice: str,
                 limit: int,
                 report) -> tuple[int, float, float]:
    """Give me how many lines were measured and the spoken seconds of the run's voice and of Kokoro `voice` over them;
    `report(label, final_seconds, kokoro_seconds)` is called after each line."""

    final_sum, draft_sum, done = 0.0, 0.0, 0
    for label, text, wav in _read_lines(run_dir=run_dir)[:limit]:
        final_samples, final_rate = soundfile.read(file=wav, dtype="float32")
        final_seconds = spoken_seconds(samples=final_samples, rate=final_rate)
        draft_samples, draft_rate = _speak_kokoro(text=text, voice=voice)
        draft_seconds = spoken_seconds(samples=draft_samples, rate=draft_rate)
        final_sum += final_seconds
        draft_sum += draft_seconds
        done += 1
        report(label, final_seconds, draft_seconds)

    return done, final_sum, draft_sum


def _print_line(label: str,
                final_seconds: float,
                kokoro_seconds: float) -> None:
    print(f"{label}: final {final_seconds:5.1f} s, kokoro {kokoro_seconds:5.1f} s, ratio {final_seconds / kokoro_seconds:4.2f}")


def main() -> None:
    run_dir, voice = Path(sys.argv[1]), sys.argv[2]
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_COUNT
    done, final_sum, draft_sum = measure_pace(run_dir=run_dir, voice=voice, limit=limit, report=_print_line)
    print(f"lines {done}: final {final_sum:.1f} s, kokoro {draft_sum:.1f} s, final / kokoro {final_sum / draft_sum:.3f}")


if __name__ == "__main__":
    main()
