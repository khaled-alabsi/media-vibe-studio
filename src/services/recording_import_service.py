"""Take in the owner's own game recording: the picture, the game sound and the voice track of one recording, cut to the part where
the game is on screen, with the words of the voice track and the second each was said.

The OBS recorder (`scripts/game_recorder_obs.py split`) writes three files that start together: `<base> - game picture.mp4`,
`<base> - game sound.wav` and `<base> - my voice.wav`. The picture is a screen recording, so it ends with the macOS desktop and
an editor when the owner stops the recording. `find_game_end_index` finds that moment from the picture alone: the picture is read
as small grey samples, ten a second, and the game ends at the first jump to a picture that looks like none the game showed
before and never comes back to one. Measured on the first recording (144.8 s), a game picture is at most 12.9 grey steps from the
sample before it and at most 12.2 from the nearest sample at least 5 s earlier, while the desktop is 48.7 and 43.6; the limits sit
between.

`import_recording` cuts all three files at that second (the voice track too: its words after it belong to the desktop), writes the
words with `transcribe` (a function that takes 16 kHz mono WAV bytes and the language and gives the verbose JSON a transcription
server answers, `services/transcription_wire_service.py`), and puts the four files in a project's media folder: the picture, the game
sound, the voice track (kept as input only, never played in a video) and `words.json`. Every time is a second from the start of the
recording, and the start is not cut, so the three files and the words stay in step.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

__all__ = ["RecordingImportError", "RecordingFiles", "RecordingImportResult", "find_recording_files", "find_game_end_index",
           "find_game_end_seconds", "build_words_document", "import_recording"]

PICTURE_ENDING = " - game picture.mp4"                        # what the recorder adds to the base name
GAME_SOUND_ENDING = " - game sound.wav"
VOICE_ENDING = " - my voice.wav"
PICTURE_FILE = "game-picture.mp4"                             # the names in the project's media folder
GAME_SOUND_FILE = "game-sound.wav"
VOICE_FILE = "my-voice.wav"
WORDS_FILE = "words.json"
SAMPLES_PER_SECOND = 10                                       # the picture is looked at ten times a second
SAMPLE_WIDTH = 64                                             # as a grey picture 64 x 40: small and still shows a window from a desktop
SAMPLE_HEIGHT = 40
CUT_MIN_DISTANCE = 25.0                                       # a jump to the next sample of at least this many grey steps (of 255) may be the end
FAR_MIN_DISTANCE = 25.0                                       # a picture at least this far from every game picture is not the game
MIN_GAME_SECONDS = 2.0                                        # a recording ends in the game's first 2 seconds only for a recording with no game
SETTLE_SECONDS = 2.0                                          # the swipe to the desktop takes a second: the pictures from 2 s after the jump must be far
REFERENCE_STEP = 5                                            # the game pictures are compared with every 5th sample: neighbours are alike
CUT_SAFETY_SECONDS = 0.15                                     # the cut is this long before the first jump: the swipe starts a sample before it
SENTENCE_ENDINGS = (".", "?", "!", "…")
READ_TIMEOUT_S = 900                                          # reading a 10-minute picture
CUT_TIMEOUT_S = 900
PROBE_TIMEOUT_S = 60
MEDIA_FILE_NAMES = (PICTURE_FILE, GAME_SOUND_FILE, VOICE_FILE, WORDS_FILE)


class RecordingImportError(RuntimeError):
    """A recording that cannot be taken in, in words the owner reads: which file is missing, or which program failed."""


@dataclass(frozen=True)
class RecordingFiles:
    base_name: str                                            # `game 2026-12-08 11-27-08`
    picture: Path
    game_sound: Path
    voice: Path


@dataclass(frozen=True)
class RecordingImportResult:
    base_name: str
    full_seconds: float                                       # the recording's length
    cut_seconds: float | None                                 # where the game ends and all three were cut; None: it never ends, nothing was cut
    kept_seconds: float                                       # the length of what was kept
    word_count: int
    sentence_count: int
    text: str                                                 # the words as one text
    file_names: tuple[str, ...]                               # what was written into the media folder


# ---------------------------------------------------------------- finding the files


def _build_recording_files(folder: Path,
                           base_name: str) -> RecordingFiles:
    return RecordingFiles(base_name=base_name, picture=folder / f"{base_name}{PICTURE_ENDING}",
                          game_sound=folder / f"{base_name}{GAME_SOUND_ENDING}", voice=folder / f"{base_name}{VOICE_ENDING}")


def _list_missing(files: RecordingFiles) -> list[str]:
    return [label for label, path in (("game picture", files.picture), ("game sound", files.game_sound), ("my voice", files.voice))
            if not path.is_file()]


def find_recording_files(source: Path) -> RecordingFiles:
    """Give me the three files of a recording from a folder (its newest recording that has all three), or from a name: the base
    name, the `.mkv`, or any of the three files. RecordingImportError names the file that is missing."""

    if source.is_dir():
        base_list = sorted((path.name.removesuffix(PICTURE_ENDING) for path in source.glob(f"*{PICTURE_ENDING}")), reverse=True)
        if not base_list:
            raise RecordingImportError(f"{source} holds no recording: there is no file ending in \"{PICTURE_ENDING.strip(' -')}\".")
        for base_name in base_list:
            files = _build_recording_files(folder=source, base_name=base_name)
            if not _list_missing(files):
                return files
        raise RecordingImportError(f"The newest recording in {source}, \"{base_list[0]}\", has no "
                                   f"{' and no '.join(_list_missing(_build_recording_files(source, base_list[0])))} file.")
    base_name = source.name
    for ending in (PICTURE_ENDING, GAME_SOUND_ENDING, VOICE_ENDING, ".mkv"):
        base_name = base_name.removesuffix(ending)
    files = _build_recording_files(folder=source.parent, base_name=base_name)
    missing_list = _list_missing(files)
    if len(missing_list) == 3:
        raise RecordingImportError(f"There is no recording \"{base_name}\" in {source.parent}: nothing at {source}.")
    if missing_list:
        raise RecordingImportError(f"The recording \"{base_name}\" has no {' and no '.join(missing_list)} file in {source.parent}.")

    return files


# ---------------------------------------------------------------- finding where the game ends


def _find_distance_to_nearest(reference_array: np.ndarray,
                              sample_array: np.ndarray) -> np.ndarray:
    """Give me, for each sample, the mean grey steps to the most alike picture of `reference_array`."""

    distance_list = [np.abs(reference_array - sample).mean(axis=1).min() for sample in sample_array]

    return np.array(distance_list, dtype=np.float32)


def find_game_end_index(sample_array: np.ndarray,
                        samples_per_second: float) -> int | None:
    """Give me the number of the first sample that is no longer the game, or None when the picture stays in the game. A sample is
    the game's end when the picture jumps by at least CUT_MIN_DISTANCE grey steps, after at least MIN_GAME_SECONDS of game, and
    from SETTLE_SECONDS later on every picture is at least FAR_MIN_DISTANCE steps from every picture of the game before: a desktop
    that shows for a moment and goes away, or the game's own change from menu to race, is no end."""

    sample_count = len(sample_array)
    if sample_count < 2:
        return None
    jump_array = np.abs(np.diff(sample_array, axis=0)).mean(axis=1)
    first_game_count = int(MIN_GAME_SECONDS * samples_per_second)
    settle_count = int(SETTLE_SECONDS * samples_per_second)
    for index in (int(found) + 1 for found in np.nonzero(jump_array >= CUT_MIN_DISTANCE)[0]):
        if index < first_game_count:
            continue
        reference_array = sample_array[:index:REFERENCE_STEP]
        # the last picture first: one comparison turns a game that goes on away from every candidate
        if _find_distance_to_nearest(reference_array, sample_array[-1:])[0] < FAR_MIN_DISTANCE:
            continue
        settled_array = sample_array[min(index + settle_count, sample_count - 1):]
        if _find_distance_to_nearest(reference_array, settled_array).min() >= FAR_MIN_DISTANCE:
            return index

    return None


def find_game_end_seconds(sample_array: np.ndarray,
                          samples_per_second: float) -> float | None:
    """Give me the second where the game ends, CUT_SAFETY_SECONDS before the first jump to the desktop, or None when it never ends."""

    index = find_game_end_index(sample_array=sample_array, samples_per_second=samples_per_second)

    return None if index is None else max(0.0, index / samples_per_second - CUT_SAFETY_SECONDS)


def _run_ffmpeg(arguments: list[str],
                timeout_s: int) -> subprocess.CompletedProcess:
    try:
        completed = subprocess.run(["ffmpeg", "-v", "error", "-y", *arguments], capture_output=True, timeout=timeout_s)
    except FileNotFoundError as error:
        raise RecordingImportError("FFmpeg is not installed on this machine, so the recording cannot be read or cut.") from error
    if completed.returncode != 0:
        raise RecordingImportError(f"FFmpeg failed on {arguments[arguments.index('-i') + 1]}: "
                                   f"{completed.stderr.decode('utf-8', errors='replace').strip()[-300:]}")

    return completed


def read_picture_samples(picture: Path) -> np.ndarray:
    """Give me the picture as grey samples, SAMPLES_PER_SECOND a second, one row of SAMPLE_WIDTH x SAMPLE_HEIGHT numbers each."""

    completed = _run_ffmpeg(["-i", str(picture), "-vf", f"fps={SAMPLES_PER_SECOND},scale={SAMPLE_WIDTH}:{SAMPLE_HEIGHT}:flags=area,format=gray",
                             "-f", "rawvideo", "-"], timeout_s=READ_TIMEOUT_S)

    return np.frombuffer(completed.stdout, dtype=np.uint8).reshape(-1, SAMPLE_WIDTH * SAMPLE_HEIGHT).astype(np.float32)


def probe_seconds(media_file: Path) -> float:
    """Give me how long a picture or a sound is, in seconds."""

    try:
        completed = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(media_file)],
                                   capture_output=True, text=True, timeout=PROBE_TIMEOUT_S)
        return float(json.loads(completed.stdout)["format"]["duration"])
    except (FileNotFoundError, ValueError, KeyError) as error:
        raise RecordingImportError(f"{media_file.name} has no length FFmpeg can read.") from error


# ---------------------------------------------------------------- the words


def build_words_document(transcript: dict,
                         source_name: str,
                         full_seconds: float,
                         cut_seconds: float | None) -> dict:
    """Give me `words.json` from a transcription server's verbose JSON: the words with their `start` and `end` second, the
    sentences (each ends at a full stop, question mark or exclamation mark, and names the first and last word it holds by
    their place in `words`), the segments as the model made them, and the recording they come from and where it was cut."""

    word_list = [{"word": str(word["word"]).strip(), "start": float(word["start"]), "end": float(word["end"])}
                 for word in transcript.get("words", []) if str(word["word"]).strip()]
    sentence_list = []
    first_index = 0
    for index, word in enumerate(word_list):
        if word["word"].endswith(SENTENCE_ENDINGS) or index == len(word_list) - 1:
            held_list = word_list[first_index:index + 1]
            sentence_list.append({"text": " ".join(held["word"] for held in held_list), "start": held_list[0]["start"],
                                  "end": held_list[-1]["end"], "firstWord": first_index, "lastWord": index})
            first_index = index + 1

    return {"recording": source_name, "language": transcript.get("language", ""), "text": str(transcript.get("text", "")).strip(),
            "fullSeconds": full_seconds, "cutSeconds": cut_seconds, "words": word_list, "sentences": sentence_list,
            "segments": transcript.get("segments", [])}


# ---------------------------------------------------------------- taking the recording in


def _write_part(source: Path,
                target: Path,
                cut_seconds: float | None,
                is_picture: bool) -> None:
    """Write `target` as `source` up to `cut_seconds` (as it is, with no re-encoding), or a plain copy when there is no cut."""

    if cut_seconds is None:
        shutil.copyfile(source, target)
        return
    stream_arguments = ["-map", "0:v:0"] if is_picture else ["-map", "0:a:0"]
    _run_ffmpeg(["-i", str(source), "-t", f"{cut_seconds:.3f}", *stream_arguments, "-c", "copy", str(target)], timeout_s=CUT_TIMEOUT_S)


def import_recording(source: Path,
                     media_dir: Path,
                     transcribe: Callable[[bytes, str], dict],
                     language: str = "",
                     report: Callable[[str, str], None] | None = None) -> RecordingImportResult:
    """Take in the recording `source` names (a folder, a base name or one of its files) into the project's `media_dir`: the picture,
    the game sound and the voice track cut to the game's end, and `words.json`. `transcribe` writes the voice track down; it is
    given 16 kHz mono WAV bytes of the cut voice and the language ("" lets it find the language out). The files are made beside
    the media folder and moved in at the end, so a failure leaves the project as it was. `report(phase, message)` is told
    "finding", "looking", "cutting", "words" and "done" as they begin."""

    def tell(phase: str,
             message: str) -> None:
        if report is not None:
            report(phase, message)

    tell("finding", "Finding the picture, the game sound and the voice")
    files = find_recording_files(source=source)
    full_seconds = probe_seconds(files.picture)
    tell("looking", "Looking for the second the game ends")
    cut_seconds = find_game_end_seconds(sample_array=read_picture_samples(files.picture), samples_per_second=SAMPLES_PER_SECOND)
    media_dir.parent.mkdir(parents=True, exist_ok=True)
    stage_dir = Path(tempfile.mkdtemp(prefix=".recording-import-", dir=media_dir.parent))
    try:
        tell("cutting", "Cutting the picture, the game sound and the voice" if cut_seconds is not None
             else "The picture never leaves the game: keeping all of it")
        _write_part(source=files.picture, target=stage_dir / PICTURE_FILE, cut_seconds=cut_seconds, is_picture=True)
        _write_part(source=files.game_sound, target=stage_dir / GAME_SOUND_FILE, cut_seconds=cut_seconds, is_picture=False)
        _write_part(source=files.voice, target=stage_dir / VOICE_FILE, cut_seconds=cut_seconds, is_picture=False)
        kept_seconds = probe_seconds(stage_dir / PICTURE_FILE)
        tell("words", "Writing down the words of the voice")
        # the voice as 16 kHz mono sound: Whisper reads nothing else, and a 2.5-minute 48 kHz stereo file is 28 MB
        mono_file = stage_dir / "voice-16k-mono.wav"
        _run_ffmpeg(["-i", str(stage_dir / VOICE_FILE), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(mono_file)], timeout_s=CUT_TIMEOUT_S)
        transcript = transcribe(mono_file.read_bytes(), language)
        mono_file.unlink()
        document = build_words_document(transcript=transcript, source_name=files.base_name, full_seconds=full_seconds,
                                        cut_seconds=cut_seconds)
        (stage_dir / WORDS_FILE).write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        media_dir.mkdir(parents=True, exist_ok=True)
        for file_name in MEDIA_FILE_NAMES:
            (stage_dir / file_name).replace(media_dir / file_name)
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)
    tell("done", f"{len(document['words'])} words, {len(document['sentences'])} sentences")

    return RecordingImportResult(base_name=files.base_name, full_seconds=full_seconds, cut_seconds=cut_seconds,
                                 kept_seconds=kept_seconds, word_count=len(document["words"]),
                                 sentence_count=len(document["sentences"]), text=document["text"], file_names=MEDIA_FILE_NAMES)
