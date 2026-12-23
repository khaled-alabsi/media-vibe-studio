"""Recording import: the owner's OBS recorder writes `<base> - game picture.mp4`, `<base> - game sound.wav` and `<base> - my voice.wav`;
the import finds them, finds the second where the picture stops being the game (the macOS desktop shows), cuts all three there,
writes the words of the voice track with their times, and keeps picture, game sound, voice and `words.json` in a project's media
folder. The detector is tested on small synthetic pictures; the cases that cut real files with FFmpeg render for real, so a unit
run lists them as integration cases (`tests/run_tests.py test_recording_import --integration` runs them)."""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from cli import recording_import_command
from services import recording_import_service
from services import transcription_service

SAMPLES_PER_SECOND = 10
SAMPLE_SIZE = 64 * 40
BASE = "game 2026-12-08 11-27-08"


def _build_scene(seed: int) -> np.ndarray:
    """One picture of the game as a small grey sample: sky, ground, lines."""

    return np.random.default_rng(seed).uniform(60.0, 200.0, SAMPLE_SIZE).astype(np.float32)


def _build_game_samples(second_count: int,
                        scene_seed: int = 1,
                        change_every_seconds: int = 0) -> np.ndarray:
    """Give me `second_count` seconds of the game: a scene that moves a little from sample to sample (a snail at another place),
    and every `change_every_seconds` the card of the next scene, 12 steps away on average like the real game's menu to race."""

    scene = _build_scene(seed=scene_seed)
    sample_list = []
    rng = np.random.default_rng(99)
    for number in range(second_count * SAMPLES_PER_SECOND):
        if change_every_seconds and number and number % (change_every_seconds * SAMPLES_PER_SECOND) == 0:
            scene = np.clip(scene + rng.choice([-12.0, 12.0], SAMPLE_SIZE), 0, 255).astype(np.float32)
        sample_list.append(np.clip(scene + rng.normal(0.0, 0.4, SAMPLE_SIZE), 0, 255))

    return np.array(sample_list, dtype=np.float32)


def _build_desktop_samples(second_count: float,
                           with_swipe: bool = True) -> np.ndarray:
    """Give me the desktop of the Mac: white and light grey, far from every game picture, behind a swipe of two samples."""

    desktop = 255.0 - _build_scene(seed=1)
    sample_list = [0.5 * _build_scene(seed=1) + 0.5 * desktop, desktop] if with_swipe else []
    sample_list += [desktop + np.random.default_rng(5).normal(0.0, 0.4, SAMPLE_SIZE) for _ in range(int(second_count * SAMPLES_PER_SECOND))]

    return np.array(sample_list, dtype=np.float32)


def test_the_game_ends_where_the_picture_turns_to_the_desktop_and_stays_there():
    game = _build_game_samples(second_count=8, change_every_seconds=3)
    samples = np.concatenate([game, _build_desktop_samples(second_count=4)])

    end_index = recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND)

    harness.check("the first sample that is no game is the one after the game's 80", end_index == 80, str(end_index))
    harness.check("the game ends a moment before it, so no frame of the swipe is kept",
                  abs(recording_import_service.find_game_end_seconds(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND)
                      - (8.0 - recording_import_service.CUT_SAFETY_SECONDS)) < 1e-6,
                  str(recording_import_service.find_game_end_seconds(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND)))


def test_a_recording_that_stays_in_the_game_has_no_end():
    samples = _build_game_samples(second_count=12, change_every_seconds=4)

    harness.check("a menu changing to a race, 12 steps away, is no end",
                  recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND) is None)
    harness.check("the end in seconds is None too",
                  recording_import_service.find_game_end_seconds(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND) is None)


def test_a_desktop_that_shows_for_a_moment_and_goes_away_is_no_end():
    game = _build_game_samples(second_count=6)
    samples = np.concatenate([game, _build_desktop_samples(second_count=1), _build_game_samples(second_count=6)])

    harness.check("the game comes back, so the desktop moment is not the end",
                  recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND) is None)


def test_a_desktop_at_the_start_is_not_the_end_of_the_game():
    samples = np.concatenate([_build_desktop_samples(second_count=1, with_swipe=False), _build_game_samples(second_count=6)])

    harness.check("a recording that starts on the desktop and then shows the game has no end",
                  recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND) is None)


def test_the_end_is_found_when_the_recording_stops_a_moment_after_the_desktop_shows():
    samples = np.concatenate([_build_game_samples(second_count=5), _build_desktop_samples(second_count=0.3)])

    harness.check("a desktop that shows for 0.5 s before the recording stops still ends the game",
                  recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND) == 50,
                  str(recording_import_service.find_game_end_index(sample_array=samples, samples_per_second=SAMPLES_PER_SECOND)))


# ---------------------------------------------------------------- finding the files


def _touch_recording(folder: Path,
                     base: str,
                     parts: tuple[str, ...] = ("game picture.mp4", "game sound.wav", "my voice.wav")) -> None:
    for part in parts:
        (folder / f"{base} - {part}").write_bytes(b"x")


def test_a_folder_gives_its_newest_recording_with_all_three_files():
    with tempfile.TemporaryDirectory() as work_dir:
        folder = Path(work_dir)
        _touch_recording(folder, "game 2026-12-07 09-00-00")
        _touch_recording(folder, BASE)
        _touch_recording(folder, "game 2026-12-09 10-00-00", parts=("game picture.mp4", "my voice.wav"))   # a recording still being split
        (folder / f"{BASE}.mkv").write_bytes(b"x")
        found = recording_import_service.find_recording_files(source=folder)

    harness.check("the newest recording that has all three files is chosen", found.base_name == BASE, found.base_name)
    harness.check("its picture, game sound and voice are named", (found.picture.name, found.game_sound.name, found.voice.name)
                  == (f"{BASE} - game picture.mp4", f"{BASE} - game sound.wav", f"{BASE} - my voice.wav"),
                  str((found.picture.name, found.game_sound.name, found.voice.name)))


def test_a_base_name_with_or_without_its_ending_or_the_mkv_gives_the_same_recording():
    with tempfile.TemporaryDirectory() as work_dir:
        folder = Path(work_dir)
        _touch_recording(folder, BASE)
        _touch_recording(folder, "game 2026-12-07 09-00-00")
        (folder / f"{BASE}.mkv").write_bytes(b"x")
        found_list = [recording_import_service.find_recording_files(source=source) for source in
                      (folder / BASE, folder / f"{BASE}.mkv", folder / f"{BASE} - game picture.mp4", folder / f"{BASE} - my voice.wav")]

    harness.check("every way to name it finds the same base", {found.base_name for found in found_list} == {BASE},
                  str([found.base_name for found in found_list]))


def test_a_missing_file_is_named_in_the_error():
    with tempfile.TemporaryDirectory() as work_dir:
        folder = Path(work_dir)
        _touch_recording(folder, BASE, parts=("game picture.mp4", "my voice.wav"))
        for source in (folder / BASE, folder):
            try:
                recording_import_service.find_recording_files(source=source)
                harness.check("a recording with no game sound is refused", False, "it was found")
            except recording_import_service.RecordingImportError as refused:
                harness.check("the error names the missing game sound", "game sound" in str(refused), str(refused))
        try:
            recording_import_service.find_recording_files(source=folder / "nothing here")
            harness.check("a path that does not exist is refused", False, "it was found")
        except recording_import_service.RecordingImportError as refused:
            harness.check("the error says nothing is there", "nothing here" in str(refused), str(refused))


# ---------------------------------------------------------------- the words document


def test_the_words_document_has_words_sentences_and_segments_with_times():
    transcript = {"text": "Go snail go. Is it fast? Yes", "language": "en", "duration": 9.0,
                  "words": [{"word": "Go", "start": 0.5, "end": 0.8}, {"word": "snail", "start": 0.9, "end": 1.3},
                            {"word": "go.", "start": 1.4, "end": 1.9}, {"word": "Is", "start": 3.0, "end": 3.2},
                            {"word": "it", "start": 3.3, "end": 3.4}, {"word": "fast?", "start": 3.5, "end": 4.0},
                            {"word": "Yes", "start": 6.0, "end": 6.4}],
                  "segments": [{"id": 0, "text": "Go snail go.", "start": 0.5, "end": 1.9},
                               {"id": 1, "text": "Is it fast? Yes", "start": 3.0, "end": 6.4}]}

    document = recording_import_service.build_words_document(transcript=transcript, source_name=BASE, full_seconds=144.8,
                                                             cut_seconds=134.85)

    harness.check("the words keep their times", document["words"][0] == {"word": "Go", "start": 0.5, "end": 0.8}
                  and document["words"][-1] == {"word": "Yes", "start": 6.0, "end": 6.4}, str(document["words"]))
    harness.check("the sentences end at a full stop or a question mark, and the last one ends with the words",
                  [(sentence["text"], sentence["start"], sentence["end"]) for sentence in document["sentences"]]
                  == [("Go snail go.", 0.5, 1.9), ("Is it fast?", 3.0, 4.0), ("Yes", 6.0, 6.4)], str(document["sentences"]))
    harness.check("each sentence says which words it holds",
                  [(sentence["firstWord"], sentence["lastWord"]) for sentence in document["sentences"]]
                  == [(0, 2), (3, 5), (6, 6)], str(document["sentences"]))
    harness.check("the segments come as the model made them", document["segments"] == transcript["segments"], str(document["segments"]))
    harness.check("the recording's name, language, text and the cut are in the document",
                  (document["recording"], document["language"], document["text"], document["fullSeconds"], document["cutSeconds"])
                  == (BASE, "en", transcript["text"], 144.8, 134.85),
                  str({key: document[key] for key in ("recording", "language", "fullSeconds", "cutSeconds")}))


def test_a_recording_with_no_words_gives_a_document_with_empty_lists():
    document = recording_import_service.build_words_document(transcript={"text": "", "language": "", "words": [], "segments": []},
                                                             source_name=BASE, full_seconds=5.0, cut_seconds=None)

    harness.check("no words, no sentences, no cut", (document["words"], document["sentences"], document["cutSeconds"])
                  == ([], [], None), str(document))


# ---------------------------------------------------------------- real files, cut with FFmpeg


def _run(command: list[str]) -> None:
    subprocess.run(command, check=True, capture_output=True, timeout=120)


def _probe_seconds(path: Path) -> float:
    answer = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                            check=True, capture_output=True, text=True, timeout=60).stdout

    return float(json.loads(answer)["format"]["duration"])


def _make_recording(folder: Path,
                    game_seconds: int,
                    desktop_seconds: int) -> None:
    """Write a small recording the way the recorder splits it: a colourful moving test picture for the game, then a white screen
    for the desktop; game sound and voice as 48 kHz stereo WAV files as long as the picture."""

    total = game_seconds + desktop_seconds
    picture = folder / f"{BASE} - game picture.mp4"
    inputs = ["-f", "lavfi", "-i", f"testsrc=s=320x200:r=10:d={game_seconds}"]
    if desktop_seconds:
        inputs += ["-f", "lavfi", "-i", f"color=c=white:s=320x200:r=10:d={desktop_seconds}"]
        graph = ["-filter_complex", "concat=n=2:v=1:a=0,format=yuv420p"]
    else:
        graph = ["-vf", "format=yuv420p"]
    _run(["ffmpeg", "-v", "error", "-y", *inputs, *graph, "-c:v", "libx264", "-preset", "ultrafast", str(picture)])
    for part, frequency in (("game sound", 330), ("my voice", 220)):
        times = np.arange(int(48000 * total)) / 48000
        tone = (0.3 * np.sin(2 * np.pi * frequency * times)).astype(np.float32)
        soundfile.write(str(folder / f"{BASE} - {part}.wav"), np.stack([tone, tone], axis=1), 48000, subtype="PCM_16")


class _StandInTranscriber:
    """Whisper's stand-in: it keeps what it was sent and answers three words."""

    def __init__(self) -> None:
        self.sent_list: list[tuple[bytes, str]] = []

    def __call__(self,
                 audio_bytes: bytes,
                 language: str) -> dict:
        self.sent_list.append((audio_bytes, language))

        return {"text": "Go snail go.", "language": "en", "duration": 4.0,
                "words": [{"word": "Go", "start": 0.5, "end": 0.8}, {"word": "snail", "start": 0.9, "end": 1.3},
                          {"word": "go.", "start": 1.4, "end": 1.9}],
                "segments": [{"id": 0, "text": "Go snail go.", "start": 0.5, "end": 1.9}]}


def test_a_recording_is_cut_where_the_game_ends_and_kept_with_its_words():
    with tempfile.TemporaryDirectory() as work_dir:
        folder, media = Path(work_dir) / "recordings", Path(work_dir) / "project" / "media"
        folder.mkdir()
        _make_recording(folder, game_seconds=6, desktop_seconds=3)
        before_size = {path.name: path.stat().st_size for path in folder.iterdir()}
        transcriber = _StandInTranscriber()
        phase_list: list[str] = []

        result = recording_import_service.import_recording(source=folder, media_dir=media, transcribe=transcriber, language="en",
                                                           report=lambda phase, message: phase_list.append(phase))

        names = sorted(path.name for path in media.iterdir())
        words = json.loads((media / recording_import_service.WORDS_FILE).read_text(encoding="utf-8"))
        sent_sound, sent_rate = soundfile.read(io.BytesIO(transcriber.sent_list[0][0]))
        durations = {name: _probe_seconds(media / name) for name in names if name != recording_import_service.WORDS_FILE}
        untouched = {path.name: path.stat().st_size for path in folder.iterdir()} == before_size

    expected_end = 6.0 - recording_import_service.CUT_SAFETY_SECONDS
    harness.check("the media folder holds the picture, the game sound, the voice and the words, and nothing else",
                  names == sorted([recording_import_service.PICTURE_FILE, recording_import_service.GAME_SOUND_FILE,
                                   recording_import_service.VOICE_FILE, recording_import_service.WORDS_FILE]), str(names))
    harness.check("the cut second is the game's end", result.cut_seconds is not None and abs(result.cut_seconds - expected_end) < 0.11,
                  str(result.cut_seconds))
    harness.check("the picture, the game sound and the voice are all cut to it (the end of a video is a frame later, at most)",
                  all(abs(seconds - result.cut_seconds) < 0.15 for seconds in durations.values()), str(durations))
    harness.check("the recording's own files are untouched", untouched)
    harness.check("the words were written down from the cut voice, as 16 kHz mono sound, in English",
                  sent_rate == 16000 and sound_is_mono(sent_sound) and abs(len(sent_sound) / sent_rate - result.cut_seconds) < 0.15
                  and transcriber.sent_list[0][1] == "en", str((sent_rate, len(sent_sound), transcriber.sent_list[0][1])))
    harness.check("words.json holds the words, the sentences, the segments and the cut",
                  [word["word"] for word in words["words"]] == ["Go", "snail", "go."] and words["sentences"][0]["text"] == "Go snail go."
                  and words["segments"][0]["text"] == "Go snail go." and abs(words["cutSeconds"] - result.cut_seconds) < 1e-6
                  and abs(words["fullSeconds"] - 9.0) < 0.15 and words["recording"] == BASE, str(words)[:300])
    harness.check("the result says what was kept", (result.word_count, result.sentence_count) == (3, 1),
                  str((result.word_count, result.sentence_count)))
    harness.check("the phases are told in order", phase_list == ["finding", "looking", "cutting", "words", "done"], str(phase_list))


def sound_is_mono(sound: np.ndarray) -> bool:
    return sound.ndim == 1


def test_a_recording_that_never_leaves_the_game_is_kept_whole():
    with tempfile.TemporaryDirectory() as work_dir:
        folder, media = Path(work_dir) / "recordings", Path(work_dir) / "media"
        folder.mkdir()
        _make_recording(folder, game_seconds=4, desktop_seconds=0)

        result = recording_import_service.import_recording(source=folder / BASE, media_dir=media, transcribe=_StandInTranscriber())

        picture_seconds = _probe_seconds(media / recording_import_service.PICTURE_FILE)
        words = json.loads((media / recording_import_service.WORDS_FILE).read_text(encoding="utf-8"))

    harness.check("no end was found, so nothing is cut", result.cut_seconds is None and words["cutSeconds"] is None,
                  str((result.cut_seconds, words["cutSeconds"])))
    harness.check("the whole picture is kept", abs(picture_seconds - 4.0) < 0.15, str(picture_seconds))


def test_importing_again_replaces_the_files_and_leaves_no_half_written_one():
    with tempfile.TemporaryDirectory() as work_dir:
        folder, media = Path(work_dir) / "recordings", Path(work_dir) / "media"
        folder.mkdir()
        _make_recording(folder, game_seconds=4, desktop_seconds=2)
        recording_import_service.import_recording(source=folder, media_dir=media, transcribe=_StandInTranscriber())
        recording_import_service.import_recording(source=folder, media_dir=media, transcribe=_StandInTranscriber())
        names = sorted(path.name for path in media.iterdir())

    harness.check("the second import replaces the files of the first", len(names) == 4 and not any(name.endswith(".part") for name in names),
                  str(names))


def test_a_transcriber_that_fails_leaves_no_files_in_the_media_folder():
    def failing(audio_bytes: bytes,
                language: str) -> dict:
        raise RuntimeError("the voice-to-text server did not answer")

    with tempfile.TemporaryDirectory() as work_dir:
        folder, media = Path(work_dir) / "recordings", Path(work_dir) / "media"
        folder.mkdir()
        _make_recording(folder, game_seconds=4, desktop_seconds=2)
        try:
            recording_import_service.import_recording(source=folder, media_dir=media, transcribe=failing)
            harness.check("the failure is raised", False, "it went through")
        except RuntimeError as failed:
            harness.check("the failure says what the server said", "did not answer" in str(failed), str(failed))
        left = sorted(path.name for path in media.iterdir()) if media.exists() else []

    harness.check("nothing of a half import stays in the project", left == [], str(left))


# ---------------------------------------------------------------- the command


def test_the_import_recording_command_lets_the_transcription_server_write_the_words():
    real_transcribe = transcription_service.transcribe_words
    stand_in = _StandInTranscriber()
    transcription_service.transcribe_words = stand_in
    try:
        with tempfile.TemporaryDirectory() as work_dir:
            folder, media = Path(work_dir) / "recordings", Path(work_dir) / "media"
            folder.mkdir()
            _make_recording(folder, game_seconds=4, desktop_seconds=2)
            exit_code = recording_import_command.cmd_import_recording(argparse.Namespace(source=folder, into=media, language="en"))
            names = sorted(path.name for path in media.iterdir())
            missing_code = recording_import_command.cmd_import_recording(
                argparse.Namespace(source=Path(work_dir) / "none", into=media, language=""))
    finally:
        transcription_service.transcribe_words = real_transcribe

    harness.check("the command exits 0 and writes the four files", exit_code == 0 and len(names) == 4, str((exit_code, names)))
    harness.check("the voice was sent once, with its language", [language for _, language in stand_in.sent_list] == ["en"],
                  str([language for _, language in stand_in.sent_list]))
    harness.check("a source with no recording exits 2", missing_code == 2, str(missing_code))


def test_the_command_is_listed_in_the_command_line_with_its_arguments():
    import cli

    arguments = cli.build_parser().parse_args(["import-recording", "somewhere", "--into", "media", "--language", "de"])

    harness.check("the arguments are read", (arguments.command, str(arguments.source), str(arguments.into), arguments.language)
                  == ("import-recording", "somewhere", "media", "de"), str(arguments))
    harness.check("the command has a handler", "import-recording" in cli.HANDLERS)
