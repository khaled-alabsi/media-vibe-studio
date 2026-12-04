"""The draft pace of an expensive final voice: the measure counts the seconds a voice speaks and leaves the long quiet out; a
voice with no entry in the file of draft paces is measured once, after its first full video, and the entry is written; the
fast preview's lookup (`tts_service.find_draft_voice`) reads that file. Sounds are made up here: no voice model is loaded."""

from __future__ import annotations

import contextlib
import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models.draft_voice import DraftVoiceSpec
from services import draft_pace_service
from services import draft_voice_file_service
from services import tts_service

RATE = 24000
KOKORO_SECONDS = 1.0                                          # what the made-up Kokoro says every line in
FINAL_SECONDS = 1.2                                           # what the made-up final voice says every line in: pace 1.2


class _Log:
    """The run's log, kept as lines."""

    def __init__(self) -> None:
        self.line_list: list[str] = []

    def info(self, line: str) -> None:
        self.line_list.append(line)

    def warning(self, line: str) -> None:
        self.line_list.append(line)


def _tone(seconds: float) -> np.ndarray:
    return np.full(int(seconds * RATE), 0.5, dtype=np.float32)


def _quiet(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * RATE), dtype=np.float32)


@contextlib.contextmanager
def _pace_file_in(folder: str, entry_list: list[DraftVoiceSpec] = ()):
    """Keep the file of draft paces in `folder`, holding `entry_list`, until the block ends."""

    old_file = draft_voice_file_service.DRAFT_PACE_FILE
    draft_voice_file_service.DRAFT_PACE_FILE = Path(folder) / "draft-paces.json"
    try:
        for entry in entry_list:
            draft_voice_file_service.save_entry(entry=entry)
        yield draft_voice_file_service.DRAFT_PACE_FILE
    finally:
        draft_voice_file_service.DRAFT_PACE_FILE = old_file


@contextlib.contextmanager
def _kokoro_saying_every_line_in_one_second(asked_list: list[str]):
    """Replace the Kokoro the measure asks, with a sound of KOKORO_SECONDS; `asked_list` collects the voice asked for each line."""

    old_speak = draft_pace_service._speak_kokoro

    def fake_speak(text: str,
                   voice: str) -> tuple[np.ndarray, int]:
        asked_list.append(voice)

        return _tone(KOKORO_SECONDS), RATE

    draft_pace_service._speak_kokoro = fake_speak
    try:
        yield
    finally:
        draft_pace_service._speak_kokoro = old_speak


def _make_run(folder: str, line_count: int = 3) -> Path:
    """A finished run's folder: `line_count` narrator lines spoken in FINAL_SECONDS each, a character's line, a repeated line and
    a line with a term, which the measure leaves out."""

    run_dir = Path(folder) / "run"
    animation_list = [{"text": f"Line number {number}.", "speaker": "narrator"} for number in range(1, line_count + 1)]
    animation_list += [{"text": "A character says this.", "speaker": "woman"},
                       {"text": "Said twice.", "speaker": "narrator", "repeat": 2},
                       {"text": "A new term.", "speaker": "narrator", "term": "term"}]
    (run_dir / "03_audio" / "s01").mkdir(parents=True)
    (run_dir / "02_script.json").write_text(json.dumps({"scenes": [{"id": "s01", "animations": animation_list}]}),
                                            encoding="utf-8")
    for number in range(1, len(animation_list) + 1):
        soundfile.write(run_dir / "03_audio" / "s01" / f"animation-{number:02d}.wav", _tone(FINAL_SECONDS), RATE)

    return run_dir


def _make_entry(voice: str = "chatterbox-copy",
                engine: str = "chatterbox",
                pace: float = 1.109,
                measured_speed: float = 1.25) -> DraftVoiceSpec:
    return DraftVoiceSpec(voice=voice, engine=engine, kokoro_voice="bf_isabella", pace=pace, measured_speed=measured_speed,
                          line_count=40, source_run="output/earlier-run")


def test_a_long_quiet_stretch_and_the_quiet_at_both_ends_are_not_counted_as_speech():
    # 1 s of quiet, 2 s of speech, 1 s of quiet, 3 s of speech, 1 s of quiet: 5 s are spoken
    sound = np.concatenate([_quiet(1.0), _tone(2.0), _quiet(1.0), _tone(3.0), _quiet(1.0)])

    seconds = draft_pace_service.measure_spoken_seconds(samples=sound, rate=RATE)

    harness.check("2 s and 3 s of speech around a 1 s pause count 5 s", abs(seconds - 5.0) < 0.05, str(seconds))


def test_a_short_quiet_stretch_between_two_words_stays_in_the_speech():
    # 2 s of speech, 0.2 s of quiet (a breath between words), 2 s of speech: 4.2 s are spoken
    sound = np.concatenate([_tone(2.0), _quiet(0.2), _tone(2.0)])

    seconds = draft_pace_service.measure_spoken_seconds(samples=sound, rate=RATE)

    harness.check("the 0.2 s breath is kept", abs(seconds - 4.2) < 0.05, str(seconds))


def test_a_sound_with_no_speech_and_a_sound_shorter_than_one_frame_count_zero_seconds():
    silent = draft_pace_service.measure_spoken_seconds(samples=_quiet(2.0), rate=RATE)
    tiny = draft_pace_service.measure_spoken_seconds(samples=np.full(10, 0.5, dtype=np.float32), rate=RATE)

    harness.check("2 s of quiet is 0 s of speech", silent == 0.0, str(silent))
    harness.check("10 samples are under one 20 ms frame: 0 s", tiny == 0.0, str(tiny))


def test_a_two_channel_sound_is_measured_like_one_channel():
    mono = np.concatenate([_tone(1.0), _quiet(1.0), _tone(1.0)])
    stereo = np.stack([mono, mono], axis=1)

    harness.check("both give the same seconds",
                  draft_pace_service.measure_spoken_seconds(samples=stereo, rate=RATE)
                  == draft_pace_service.measure_spoken_seconds(samples=mono, rate=RATE))


def test_a_new_voices_pace_is_measured_after_its_first_video_and_written_once():
    asked_list: list[str] = []
    log = _Log()
    with tempfile.TemporaryDirectory() as folder, _pace_file_in(folder) as pace_file, _kokoro_saying_every_line_in_one_second(asked_list):
        run_dir = _make_run(folder=folder)
        first = draft_pace_service.record_pace_if_new(narrator_voice="chatterbox-copy", language="en", run_dir=run_dir, log=log)
        written_text = pace_file.read_text(encoding="utf-8")
        second = draft_pace_service.record_pace_if_new(narrator_voice="chatterbox-copy", language="en", run_dir=run_dir, log=log)
        entry_list = draft_voice_file_service.read_entries()

        harness.check("the first video in a voice with no entry writes one", first is not None and len(entry_list) == 1,
                      str(entry_list))
        harness.check("the pace is the final voice's 1.2 s a line over Kokoro's 1.0 s, on the 3 plain narrator lines",
                      first.pace == 1.2 and first.line_count == 3 and len(asked_list) == 3, f"{first} {asked_list}")
        harness.check("the owner's recording is drafted in Isabella, speaks at 1.25 and the file names the run",
                      first.kokoro_voice == "bf_isabella" and first.measured_speed == 1.25 and first.source_run.endswith("run"),
                      str(first))
        harness.check("one console line says the voice, the pace and the line count",
                      log.line_list == ["  draft pace for chatterbox-copy: 1.2, measured on 3 lines"], str(log.line_list))
        harness.check("a voice that has an entry is not measured again: no result, no line, no Kokoro call, file unchanged",
                      second is None and len(log.line_list) == 1 and len(asked_list) == 3
                      and pace_file.read_text(encoding="utf-8") == written_text, f"{second} {log.line_list}")


def test_a_kokoro_voice_and_another_language_are_never_measured():
    asked_list: list[str] = []
    log = _Log()
    with tempfile.TemporaryDirectory() as folder, _pace_file_in(folder) as pace_file, _kokoro_saying_every_line_in_one_second(asked_list):
        run_dir = _make_run(folder=folder)
        old_engine = tts_service.config.settings.narration.engines["en"]
        tts_service.config.settings.narration.engines["en"] = "kokoro"
        try:
            kokoro = draft_pace_service.record_pace_if_new(narrator_voice="am_puck", language="en", run_dir=run_dir, log=log)
        finally:
            tts_service.config.settings.narration.engines["en"] = old_engine
        german = draft_pace_service.record_pace_if_new(narrator_voice="chatterbox-copy", language="de", run_dir=run_dir, log=log)

        harness.check("a Kokoro voice is its own draft and a German video has no Kokoro draft: nothing measured or written",
                      kokoro is None and german is None and not asked_list and not log.line_list and not pace_file.exists(),
                      f"{asked_list} {log.line_list}")


def test_a_new_clone_is_drafted_in_the_kokoro_voice_it_copies_else_in_isabella():
    harness.check("Chatterbox copying bf_emma drafts in bf_emma",
                  draft_pace_service.find_kokoro_stand_in(voice="bf_emma", engine="chatterbox") == "bf_emma")
    harness.check("the owner's recording under Chatterbox, Pocket TTS and Nano draft in bf_isabella",
                  [draft_pace_service.find_kokoro_stand_in(voice=voice, engine=engine)
                   for voice, engine in (("chatterbox-copy", "chatterbox"), ("pocket-copy", "pocket_en"),
                                         ("owner-nano", "nano"))] == ["bf_isabella"] * 3)


def test_saving_by_hand_replaces_the_voices_entry_and_keeps_the_others():
    with tempfile.TemporaryDirectory() as folder, _pace_file_in(folder, [_make_entry(), _make_entry(voice="pocket-copy", engine="pocket_en", pace=0.9)]):
        draft_voice_file_service.save_entry(entry=_make_entry(pace=1.3))
        entry_list = draft_voice_file_service.read_entries()

        harness.check("chatterbox-copy now holds 1.3 once, pocket-copy keeps 0.9",
                      sorted((entry.voice, entry.pace) for entry in entry_list) == [("chatterbox-copy", 1.3), ("pocket-copy", 0.9)],
                      str(entry_list))


def test_the_draft_reads_the_file_of_paces():
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as empty_folder:
        with _pace_file_in(folder, [_make_entry(pace=1.25)]):
            copy = tts_service.find_draft_voice(final_voice="chatterbox-copy", language="en")
            quick = tts_service.find_draft_voice(final_voice="chatterbox-copy@1.15", language="en")
            other = tts_service.find_draft_voice(final_voice="af_heart", language="en")
        with _pace_file_in(empty_folder):
            unmeasured = tts_service.find_draft_voice(final_voice="chatterbox-copy", language="en")

    harness.check("chatterbox-copy is drafted in bf_isabella at the file's 1.25", copy == ("bf_isabella", 1.25), str(copy))
    harness.check("at 1.15 instead of the measured 1.25 the final voice lasts 1.25 / 1.15 times as long",
                  quick[0] == "bf_isabella" and abs(quick[1] - 1.25 * 1.25 / 1.15) < 1e-9, str(quick))
    harness.check("a voice with no entry is drafted as it is at pace 1.0", other == ("af_heart", 1.0), str(other))
    harness.check("with the entry gone from the file the same voice is drafted as it is", unmeasured == ("chatterbox-copy", 1.0),
                  str(unmeasured))


def test_the_same_voice_name_under_another_engine_is_another_voice():
    old_engine = tts_service.config.settings.narration.engines["en"]
    with tempfile.TemporaryDirectory() as folder, _pace_file_in(folder, [_make_entry(voice="bf_emma", engine="chatterbox", measured_speed=1.0)]):
        chatterbox = tts_service.find_draft_voice(final_voice="bf_emma", language="en")
        tts_service.config.settings.narration.engines["en"] = "kokoro"
        try:
            kokoro = tts_service.find_draft_voice(final_voice="bf_emma", language="en")
        finally:
            tts_service.config.settings.narration.engines["en"] = old_engine

    harness.check("bf_emma spoken by Chatterbox has a pace; spoken by Kokoro itself it has none",
                  chatterbox[1] == 1.109 and kokoro == ("bf_emma", 1.0), f"{chatterbox} {kokoro}")
