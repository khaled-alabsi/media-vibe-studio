"""Measure how many times as long a finished video's narrator speaks the same lines as a Kokoro voice at speed 1.0, and keep
the result in the file of draft paces, so the fast preview speaks Kokoro at the pace of the voice the full video gets
(`tts_service.find_draft_voice`). The pace of a voice is measured once, after the first full video in it, never again unless
asked for."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import soundfile

from models.draft_voice import DraftVoiceSpec
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from services import draft_voice_file_service
from services import model_endpoint_client
from services import tts_service
from utils import display_path_utils

FRAME_SECONDS = 0.02                                          # loudness is judged in 20 ms frames
LONG_GAP_SECONDS = 0.25                                       # a quiet stretch longer than this is a pause, not speech
LOUD_FLOOR = 0.01                                             # a frame is loud above this level ...
LOUD_SHARE_OF_PEAK = 0.06                                     # ... and above this share of the sound's loudest frame
MEASURED_LINE_COUNT = 40                                      # the lines of a run the pace is measured on
DEFAULT_KOKORO_VOICE = "bf_isabella"                          # the draft voice of a final voice that copies no Kokoro voice
KOKORO_ENGINE = "kokoro"
MEASURED_LANGUAGE = "en"                                      # the drafts are English: Kokoro has no other language here
NARRATOR = "narrator"


def _read_lines(run_dir: Path) -> list[tuple[str, str, Path]]:
    """Give me every plain line of the narrator that has a spoken file in the run: its label (`scene a1`), its words and its
    WAV. A line another speaker says, one that repeats and one that marks a term (spoken in another voice, with an effect)
    is not the narrator's pace."""

    script = json.loads((run_dir / "02_script.json").read_text(encoding="utf-8"))
    line_list = []
    for scene in script["scenes"]:
        for number, animation in enumerate(scene["animations"], start=1):
            wav = run_dir / "03_audio" / scene["id"] / f"animation-{number:02d}.wav"
            is_plain = ((animation.get("speaker") or NARRATOR) == NARRATOR and int(animation.get("repeat") or 1) == 1
                        and not animation.get("term"))
            if wav.exists() and is_plain and animation["text"].strip():
                line_list.append((f"{scene['id']} a{number}", animation["text"], wav))

    return line_list


def _speak_kokoro(text: str,
                  voice: str) -> tuple[np.ndarray, int]:
    """Give me `text` spoken by Kokoro `voice` at speed 1.0: through the speech model server when the settings name one (as the
    preview speaks it), else by Kokoro on this machine."""

    if model_endpoint_client.find_endpoints(kind="speech"):
        wav = tts_service.speak_with_engine(engine=KOKORO_ENGINE, voice=voice, text=text, language=MEASURED_LANGUAGE)
        samples, rate = soundfile.read(file=wav, dtype="float32")

        return samples, int(rate)
    request = SpeechRequest(engine=KOKORO_ENGINE, voice=voice, text=text, speed=1.0, language=MEASURED_LANGUAGE,
                            mood="calm")

    return tts_service.synthesize_speech(request=request)


def measure_spoken_seconds(samples: np.ndarray,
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
                 kokoro_voice: str,
                 limit: int,
                 report) -> tuple[int, float, float]:
    """Give me how many lines were measured (at most `limit`) and the spoken seconds of the run's narrator and of Kokoro
    `kokoro_voice` over them; `report(label, final_seconds, kokoro_seconds)` is called after each line."""

    final_sum, draft_sum, done = 0.0, 0.0, 0
    for label, text, wav in _read_lines(run_dir=run_dir)[:limit]:
        final_samples, final_rate = soundfile.read(file=wav, dtype="float32")
        final_seconds = measure_spoken_seconds(samples=final_samples, rate=final_rate)
        draft_samples, draft_rate = _speak_kokoro(text=text, voice=kokoro_voice)
        draft_seconds = measure_spoken_seconds(samples=draft_samples, rate=draft_rate)
        final_sum += final_seconds
        draft_sum += draft_seconds
        done += 1
        report(label, final_seconds, draft_seconds)

    return done, final_sum, draft_sum


def find_kokoro_stand_in(voice: str,
                         engine: str) -> str:
    """Give me the Kokoro voice that drafts a final voice: the Kokoro voice Chatterbox copies when the final voice is one
    (`bf_emma` spoken by Chatterbox), else Isabella (the owner's recording, a Pocket TTS voice, Nano)."""

    if engine == "chatterbox" and voice != tts_service.CHATTERBOX_COPY_VOICE:
        return voice

    return DEFAULT_KOKORO_VOICE


def measure_entry(narrator_voice: str,
                  run_dir: Path,
                  report,
                  limit: int = MEASURED_LINE_COUNT) -> DraftVoiceSpec | None:
    """Give me the pace of the narrator's final voice `narrator_voice` measured on the first `limit` lines of the run in
    `run_dir`, as an entry for the file of draft paces; None when the run has no plain narrator line. `report` is as in
    `measure_pace`."""

    engine = tts_service.find_final_engine(voice=narrator_voice, language=MEASURED_LANGUAGE)
    voice = narrator_voice.partition("@")[0]
    kokoro_voice = find_kokoro_stand_in(voice=voice, engine=engine)
    done, final_sum, draft_sum = measure_pace(run_dir=run_dir, kokoro_voice=kokoro_voice, limit=limit, report=report)
    if not done or not draft_sum:
        return None

    return DraftVoiceSpec(voice=voice, engine=engine, kokoro_voice=kokoro_voice, pace=round(final_sum / draft_sum, 3),
                          measured_speed=tts_service.find_voice_speed(voice=narrator_voice, engine=engine),
                          line_count=done, source_run=display_path_utils.render_path(run_dir))


def _ignore_line(label: str,
                 final_seconds: float,
                 kokoro_seconds: float) -> None:
    """A measure the program makes after a video prints nothing per line."""


def record_pace_if_new(narrator_voice: str,
                       language: str,
                       run_dir: Path,
                       log) -> DraftVoiceSpec | None:
    """After a full video's voice phase: when the narrator's final voice is an expensive one (not Kokoro) with no entry in
    the file of draft paces, measure its pace on the run's own `03_audio`, write the entry and say so in one line on `log`.
    A voice that has an entry is never measured again. Give me the entry written, or None when nothing was written."""

    if language != MEASURED_LANGUAGE:
        return None
    engine = tts_service.find_final_engine(voice=narrator_voice, language=language)
    voice = narrator_voice.partition("@")[0]
    if engine == KOKORO_ENGINE or draft_voice_file_service.find_entry(voice=voice, engine=engine) is not None:
        return None
    try:
        entry = measure_entry(narrator_voice=narrator_voice, run_dir=run_dir, report=_ignore_line)
    except (tts_service.NarrationUnavailable, ModelEndpointError, ImportError, OSError, KeyError, ValueError, RuntimeError) as unavailable:
        log.warning(f"  draft pace for {voice} not measured: {unavailable}")

        return None
    if entry is None:
        log.warning(f"  draft pace for {voice} not measured: the run has no plain line of the narrator")

        return None
    draft_voice_file_service.save_entry(entry=entry)
    log.info(f"  draft pace for {voice}: {entry.pace}, measured on {entry.line_count} lines")

    return entry
