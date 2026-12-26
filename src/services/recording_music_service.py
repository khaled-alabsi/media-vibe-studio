"""The person's own recordings as a video's background music. A project names them in `musicRecordings` (`resource:<file>`
each): one recording is played at full sound by its line, then goes on quietly from there to the video's end; two or more,
one after the other, are the music of the whole video in place of the library's track. The owner: "the first time you play it in the
video, just leave it and make it converted to background music", and "where there is more than one, you can make the whole
video background music from this audio"."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import soundfile

from services import music_bed_service
from services import music_library_service

RECORDING_PREFIX = "resource:"                                # how a project names a file of its own media
TRACK_RATE = 48000                                            # the made track's samples a second, as FFmpeg's AAC takes them
JOIN_FADE_S = 3.0                                             # one recording fades into the next over this long
GOES_ON_FADE_S = music_bed_service.RECORDING_TAIL_S           # the background rises while the line's own sound fades out under the next words
LIBRARY_FADE_S = 1.0                                          # the library's music fades out this long before the recording's line
DECODE_TIMEOUT_S = 600                                        # an old record of a few minutes decodes in seconds


def read_file_name(recording: str) -> str:
    """Give me the file a project's `resource:<file>` or a line's `resource:<file>@<from>-<to>` names."""

    return recording[len(RECORDING_PREFIX):].rpartition("@")[0] or recording[len(RECORDING_PREFIX):]


def list_refusals(project: dict) -> list[str]:
    """Give me what is wrong with the project's `musicRecordings`, one sentence each: an entry that is no file of the
    project's media, and one recording alone that no line plays, since it goes on from the line that plays it."""

    recording_list = project.get("musicRecordings") or []
    refusal_list = [f"the background recording {recording!r} is no file of the project: write it as `resource:<file>`"
                    for recording in recording_list if not str(recording).startswith(RECORDING_PREFIX)]
    if len(recording_list) != 1 or refusal_list:
        return refusal_list
    file_name = read_file_name(recording_list[0])
    is_played = any(read_file_name(str(animation.get("recording") or "")) == file_name
                    for scene in project["scenes"] for animation in scene.get("animations", []))
    if not is_played:
        refusal_list.append(f"the recording {file_name!r} is to go on as background music, and no line plays it: give a line "
                            f"`recording: resource:{file_name}@<from>-<to>`, or name two recordings or more for the whole video")

    return refusal_list


def find_first_play(file_name: str,
                    scene_list: list[dict]) -> tuple[float, float, float] | None:
    """Give me (the video's second a line first plays the file, the file's second it starts at, the file's second it ends at),
    or None when no line plays it. `scene_list` holds each scene's `start` in the video and `animations`, its spoken timing."""

    for scene in scene_list:
        for animation in scene["animations"]:
            recording = str(animation.get("recording") or "")
            if recording and read_file_name(recording) == file_name:
                from_text, to_text = recording.rpartition("@")[2].split("-", 1)
                return scene["start"] + animation["start"], float(from_text), float(to_text)

    return None


def find_line_window_list(scene_list: list[dict]) -> tuple[tuple[float, float], ...]:
    """Give me the seconds of the video in which a line plays a recording: the songs of the whole video are silent there, so
    a song never sings over another one or over the person's own words. `scene_list` is the one `find_first_play` reads."""

    window_list = []
    for scene in scene_list:
        for animation in scene["animations"]:
            recording = str(animation.get("recording") or "")
            if recording:
                from_text, to_text = recording.rpartition("@")[2].split("-", 1)
                start = scene["start"] + animation["start"]
                window_list.append((start, start + float(to_text) - float(from_text)))

    return tuple(window_list)


def _build_repeated_sound(samples: np.ndarray,
                          length: int) -> np.ndarray:
    """Give me the sound played round and round until it is `length` samples long."""

    return np.tile(samples, 1 + length // max(1, len(samples)))[:length]


def build_whole_video_music(recording_list: list[np.ndarray],
                           seconds: float,
                           rate: int) -> np.ndarray:
    """Give me a track of `seconds`: the recordings one after the other, from the first again when the last has ended, each
    fading into the next over JOIN_FADE_S."""

    length = int(round(seconds * rate))
    track = np.zeros(length, dtype=np.float32)
    position, number = 0, 0
    while position < length:
        recording = recording_list[number % len(recording_list)].astype(np.float32)
        fade = min(int(JOIN_FADE_S * rate), len(recording) // 3)     # a very short recording still plays a third of itself unfaded
        rise = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        level = np.ones(len(recording), dtype=np.float32)
        if number:
            level[:fade] = rise
        level[len(level) - fade:] = 1.0 - rise
        room = min(len(recording), length - position)
        track[position:position + room] += (recording * level)[:room]
        position += max(1, len(recording) - fade)
        number += 1

    return track


def build_going_on_music(recording: np.ndarray,
                         library: np.ndarray | None,
                         first_play: tuple[float, float, float],
                         seconds: float,
                         rate: int) -> np.ndarray:
    """Give me a track of `seconds`: the library's music, when there is one, until the line that plays the recording
    (`first_play`, from `find_first_play`), silence while that line plays it, then the recording from the second that line
    ended at, rising over GOES_ON_FADE_S."""

    video_start, file_start, file_end = first_play
    length = int(round(seconds * rate))
    play_from = min(length, int(round(video_start * rate)))
    play_to = min(length, int(round((video_start + file_end - file_start) * rate)))
    track = np.zeros(length, dtype=np.float32)

    # 1. the library's music before the song, faded out where the song begins
    if library is not None and play_from:
        fade = min(int(LIBRARY_FADE_S * rate), play_from)
        track[:play_from] = _build_repeated_sound(samples=library, length=play_from)
        track[play_from - fade:play_from] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)

    # 2. the song goes on where its line stopped, then plays again from its start
    rest = recording[int(round(file_end * rate)):]
    room = length - play_to
    if room:
        going_on = build_whole_video_music(recording_list=[rest, recording] if len(rest) else [recording], seconds=room / rate, rate=rate)
        fade = min(int(GOES_ON_FADE_S * rate), room)
        going_on[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        track[play_to:] = going_on

    return track


def _read_even_sound(sound_file: Path) -> np.ndarray:
    """Give me the file as one channel at TRACK_RATE, evened to the level the library's tracks were made at."""

    audio_filter = f"{music_library_service.EVEN_LOUDNESS_FILTER},aresample={TRACK_RATE}"
    completed = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(sound_file), "-vn", "-af", audio_filter, "-ac", "1",
                                "-f", "f32le", "-"], capture_output=True, timeout=DECODE_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not read the background recording {sound_file.name}: "
                           f"{completed.stderr.decode(errors='replace').strip()[:600]}")

    return np.frombuffer(completed.stdout, dtype=np.float32)


def build_track(file_name_list: list[str],
                media_dir: Path,
                library_track_id: str,
                scene_list: list[dict],
                seconds: float,
                output_file: Path) -> Path:
    """Give me the video's background music made of the person's recordings, `seconds` long, written to `output_file`; it goes
    under the voice at the library's standard level. A library track named beside one recording plays until the recording's line,
    at that track's own level."""

    recording_list = [_read_even_sound(media_dir / file_name) for file_name in file_name_list]
    if len(recording_list) > 1:
        track = build_whole_video_music(recording_list=recording_list, seconds=seconds, rate=TRACK_RATE)
    else:
        first_play = find_first_play(file_name=file_name_list[0], scene_list=scene_list)
        if first_play is None:
            raise ValueError(f"no line plays the recording {file_name_list[0]!r}, so nothing says where it goes on as background music")
        library = None
        if library_track_id:
            samples, rate = soundfile.read(music_bed_service.find_music_track(library_track_id), dtype="float32", always_2d=True)
            own_gain = 10 ** ((music_bed_service.find_music_level(library_track_id) - music_bed_service.MUSIC_UNDER_SPEECH_DB) / 20)
            positions = np.arange(int(len(samples) * TRACK_RATE / rate)) * rate / TRACK_RATE
            library = (np.interp(positions, np.arange(len(samples)), samples.mean(axis=1)) * own_gain).astype(np.float32)
        track = build_going_on_music(recording=recording_list[0], library=library, first_play=first_play, seconds=seconds, rate=TRACK_RATE)
    soundfile.write(output_file, track, TRACK_RATE, subtype="PCM_16")

    return output_file
