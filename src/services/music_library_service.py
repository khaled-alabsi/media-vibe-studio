"""Make a new music track on a model server and put it into the sound library (`assets/sound/`): the music follows a
story's feeling, is even in loudness, has no silent stretch, and carries its licence and credit. New music is made for each
video, so no video plays the track of another one."""

from __future__ import annotations

import dataclasses
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from models.library_track_spec import LibraryTrackSpec
from models.model_endpoint import ModelEndpointSpec
from models.server_model_spec import ServerModelSpec
from services import model_endpoint_client
from services import music_bed_service

MUSIC_PATH = "audio/music"                                    # where a model server makes music, under `/v1`
# the playbook's music model (who-is.md, "Voice"): the name the server knows it by, and what a track's entry says of its licence
MUSIC_MODEL = ServerModelSpec(
    kind="music", name="stable-audio-3-small-music", repository="stabilityai/stable-audio-3-small-music", file_patterns=(),
    does="Makes up to 2 minutes of new instrumental music from a description", full_name="Stable Audio 3 small-music",
    maker="Stability AI", licence="Stability AI Community License",
    conditions="free commercial use only while you and your affiliates stay under USD 1,000,000 a year in revenue; register "
               "with Stability AI; the model may not train another foundation model; the weights are gated and also come "
               "under the Gemma Terms of Use",
    credit_line="Powered by Stability AI")
TRACK_ID_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")      # small letters, digits and dashes: a file name on every system
# what every request ends on: without it the model made gaps, a loud swell or an ending inside the track
EVEN_TRACK_WORDS = ("its own melody, even and steady loudness from start to end, no silence, no ending, no vocals, "
                    "no loud peaks")
# evens the loud and quiet parts, then brings the track to -20 LUFS, the level the library's tracks were made at (2026-12-22)
EVEN_LOUDNESS_FILTER = "dynaudnorm=f=800:g=31:p=0.5:m=12:r=0.09,loudnorm=I=-20:TP=-2:LRA=7"
SAMPLE_RATE = 44100                                           # the rate Stable Audio 3 makes and the library's files have
MP3_BITRATE = "192k"                                          # as the library's own tracks
SILENT_WINDOW_S = 2.0                                       # a gap this long is heard as the music stopping under a voice
SILENT_STEP_S = 0.25                                          # how far the window moves on, so a gap is found wherever it starts
SILENT_BELOW_DB = -45.0                                       # the quietest 2 s of the library's good tracks measured -43 dB and up, a gap -47 and down
STOPPED_WINDOW_S = 1.0                                        # a whole second with no sound at all is heard as the music stopping
STOPPED_BELOW_DB = -60.0                                      # no sound at all: the held pauses of the library's piano tracks measured -51 dB and up
MIN_KEPT_SHARE = 0.75                                        # a track that loses more than a quarter to its silent ends is made again; a choice, not measured
MAX_TRIES = 3                                               # each try makes other music from the same words; a choice, not measured
FFMPEG_TIMEOUT_S = 600


class SilentTrackError(RuntimeError):
    """Every try gave music with a silent stretch; the message says where the last one is silent."""


def find_refusal(track: LibraryTrackSpec) -> str | None:
    """Give me why the library cannot take a track of this name, or None when it can."""

    if not TRACK_ID_PATTERN.fullmatch(track.track_id):
        return f"the track's id {track.track_id!r} must be small letters, digits and single dashes, such as `ann-lee-longing-cello`"
    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    if any(sound["id"] == track.track_id for sound in sound_list):
        return f"the library has a sound {track.track_id!r} already: give the new track another id"

    return None


def build_model_words(track: LibraryTrackSpec) -> str:
    """Give me what the music model is told: the feeling first, then the music, then that it goes on evenly."""

    return f"{track.feeling}: {track.description.strip().rstrip('.,')}, {EVEN_TRACK_WORDS}"


def add_entry_to_index_text(index_text: str,
                            track: LibraryTrackSpec) -> str:
    """Give me the text of the library's index with the track as its last entry, on a line of its own; every other line stays."""

    entry = {"id": track.track_id, "file": f"music/{track.track_id}.mp3", "kind": "music", "title": track.title,
             "author": f"this project, made new by {MUSIC_MODEL.full_name} ({MUSIC_MODEL.maker})",
             "licence": f"made new for this project; {MUSIC_MODEL.licence}, {MUSIC_MODEL.conditions}",
             "licence_url": f"https://huggingface.co/{MUSIC_MODEL.repository}",
             "source_url": f"POST /v1/{MUSIC_PATH} model {MUSIC_MODEL.name}: {build_model_words(track=track)}",
             "seconds": track.seconds, "mood": f"{track.feeling}: {track.mood}", "credit": MUSIC_MODEL.credit_line}
    line_list = index_text.split("\n")
    last_number = max(number for number, line in enumerate(line_list) if line.strip().startswith('{"id": '))
    last_entry = line_list[last_number].strip()
    _, entry_end = json.JSONDecoder().raw_decode(last_entry)
    text_behind = last_entry[entry_end:].strip().removeprefix(",").strip()    # a hand edit can leave the list's bracket on the entry's line
    new_line_list = ["    " + last_entry[:entry_end] + ",", "    " + json.dumps(entry, ensure_ascii=False)]
    if text_behind:
        new_line_list.append("  " + text_behind)
    added_text = "\n".join(line_list[:last_number] + new_line_list + line_list[last_number + 1:])
    json.loads(added_text)                                    # a list that no longer reads stops here, before it is written: every build reads it

    return added_text


def _is_silent(samples: np.ndarray,
               below_db: float = SILENT_BELOW_DB) -> bool:
    """Tell me whether this piece of the sound is quieter than `below_db`, so that it is heard as no music."""

    loudness = float(np.sqrt(np.mean(samples ** 2)))          # the piece's mean loudness, 1.0 the loudest a file holds

    return 20 * np.log10(max(loudness, 1e-9)) < below_db


def _cut_silent_ends(sound_file: Path) -> float:
    """Cut the silence before the music's first sound and after its last one off the file: give me the seconds that are left."""

    samples, rate = soundfile.read(file=str(sound_file), dtype="float32", always_2d=True)
    step_length = int(SILENT_STEP_S * rate)
    sounding_start_list = [start for start in range(0, len(samples), step_length)
                           if not _is_silent(samples=samples[start:start + step_length])]
    if not sounding_start_list:
        return 0.0
    kept_samples = samples[sounding_start_list[0]:sounding_start_list[-1] + step_length]
    if len(kept_samples) < len(samples):
        soundfile.write(file=str(sound_file), data=kept_samples, samplerate=rate)

    return len(kept_samples) / rate


def _find_silent_second(sound_file: Path) -> float | None:
    """Give me the second a silent stretch of the sound starts at, two quiet seconds or one with no sound at all, or None."""

    samples, rate = soundfile.read(file=str(sound_file), dtype="float32", always_2d=True)
    for window_seconds, below_db in ((SILENT_WINDOW_S, SILENT_BELOW_DB), (STOPPED_WINDOW_S, STOPPED_BELOW_DB)):
        window_length = int(window_seconds * rate)
        for start in range(0, len(samples) - window_length + 1, int(SILENT_STEP_S * rate)):
            if _is_silent(samples=samples[start:start + window_length], below_db=below_db):
                return start / rate

    return None


def _write_even_track(raw_file: Path,
                      track_file: Path) -> None:
    """Write the music of `raw_file` at one even loudness as the library's MP3."""

    command = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(raw_file), "-af", EVEN_LOUDNESS_FILTER,
               "-ar", str(SAMPLE_RATE), "-b:a", MP3_BITRATE, str(track_file)]
    finished = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if finished.returncode != 0:
        raise RuntimeError(f"ffmpeg could not write the track: {finished.stderr.strip()[-600:]}")


def make_track(endpoint: ModelEndpointSpec,
               track: LibraryTrackSpec) -> Path:
    """Make the track on the server and put it into the library, its silent start and end cut off: give me its file. A try
    with a silent stretch inside, or that keeps too little of its length, is made again, MAX_TRIES times in all; then
    SilentTrackError. ModelEndpointError when the server cannot make music."""

    body = {"model": MUSIC_MODEL.name, "input": build_model_words(track=track), "seconds": track.seconds}
    track_file = music_bed_service.SOUND_DIR / "music" / f"{track.track_id}.mp3"
    with tempfile.TemporaryDirectory() as work_name:
        # 1. Music with no silent stretch, judged as the model made it: the even loudness would lift a gap's noise
        raw_file = Path(work_name) / "raw.wav"
        for _ in range(MAX_TRIES):
            raw_file.write_bytes(model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=MUSIC_PATH, body=body))
            kept_seconds = _cut_silent_ends(sound_file=raw_file)
            silent_second = _find_silent_second(sound_file=raw_file)
            if silent_second is None and kept_seconds >= MIN_KEPT_SHARE * track.seconds:
                break
        else:
            fault = (f"held only {kept_seconds:.0f} seconds of music" if silent_second is None
                     else f"had a silent stretch from second {silent_second:.0f}")
            raise SilentTrackError(f"{MAX_TRIES} tries each fell silent for too long, the last one {fault}: "
                                   "ask for a sound that is held, such as strings, a pad or an organ under the melody")
        kept_track = dataclasses.replace(track, seconds=round(kept_seconds, 2))    # the bed counts the repeats from this length

        # 2. The file first, then its entry, so the library never names a file that is not there
        _write_even_track(raw_file=raw_file, track_file=track_file)
    index_file = music_bed_service.INDEX_FILE
    half_written = index_file.with_name(index_file.name + ".part")
    half_written.write_text(add_entry_to_index_text(index_text=index_file.read_text(encoding="utf-8"), track=kept_track), encoding="utf-8")
    os.replace(half_written, index_file)                      # every video reads the index: it is never left half written

    return track_file
