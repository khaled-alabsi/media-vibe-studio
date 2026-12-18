"""Join video shots into one tall clip under a song, cutting from one shot to the next on the song's strong beats: the clip of the
style `video-model-clip`, whose every shot a video model made (`mvs music-video shot`). A shot plays from its start for as long
as the cut allows, never longer than it lasts; the next shot starts at the strong beat nearest the end of the last, the song is laid
under the whole clip as it is, and the picture fades out at the end (a song cut from its middle fades its sound in and out too).

A video model's shot starts and ends in its own light, so a hard cut between two shots jumps: each cut is a short crossfade."""

from __future__ import annotations

import subprocess
from pathlib import Path

from models.music_clip_errors import MusicClipRenderError
from services import media_probe_service

__all__ = ["CROSSFADE_SECONDS", "calculate_cut_list", "join_shots"]

CROSSFADE_SECONDS = 0.3                                       # one shot dissolves into the next over this long
FADE_OUT_SECONDS = 1.5                                        # the picture (and a cut song's sound) fades out over the last this long
FADE_IN_SECONDS = 0.5
MIN_SHOT_SECONDS = 1.0                                        # a shot is shown at least this long
WIDTH, HEIGHT, FPS = 1080, 1920, 25
JOIN_TIMEOUT_S = 1800


def calculate_cut_list(shot_second_list: list[float],
                       strong_beat_list: list[float],
                       end_second: float) -> list[float]:
    """Give me the second each shot but the first starts at, on the clip's own time from 0: the next shot starts at the latest
    strong beat that is not after the end of the shot playing (less the dissolve), and more than 1 s after its start; the end of
    the shot when no strong beat fits. A shot that would end after `end_second` ends there and no shot follows it."""

    cut_list = []
    start = 0.0
    for shot_seconds in shot_second_list[:-1]:
        shot_end = start + shot_seconds - CROSSFADE_SECONDS          # the shot plays on under the dissolve into the next
        beat_list = [beat for beat in strong_beat_list if start + MIN_SHOT_SECONDS < beat <= shot_end]
        cut = max(beat_list) if beat_list else shot_end
        if cut >= end_second:
            break
        cut_list.append(round(cut, 3))
        start = cut

    return cut_list


def _build_filter(shot_count: int,
                  played_list: list[float],
                  total_seconds: float) -> str:
    """Give me FFmpeg's filter graph: each shot trimmed to the seconds it plays, made a tall frame, and dissolved into the next."""

    part_list = [f"[{number}:v]trim=duration={played_list[number] + CROSSFADE_SECONDS:.3f},setpts=PTS-STARTPTS,"
                 f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},fps={FPS},setsar=1[v{number}]"
                 for number in range(shot_count)]
    joined = "v0"
    start = 0.0
    for number in range(1, shot_count):
        start += played_list[number - 1]
        part_list.append(f"[{joined}][v{number}]xfade=transition=fade:duration={CROSSFADE_SECONDS}:offset={start:.3f}[x{number}]")
        joined = f"x{number}"
    part_list.append(f"[{joined}]trim=duration={total_seconds:.3f},fade=t=out:st={max(0.0, total_seconds - FADE_OUT_SECONDS):.3f}:"
                     f"d={FADE_OUT_SECONDS}[out]")

    return ";".join(part_list)


def join_shots(shot_path_list: list[Path],
               song_path: Path,
               strong_beat_list: list[float],
               output_path: Path,
               start_second: float = 0.0,
               max_seconds: float | None = None) -> dict:
    """Write into `output_path` the shots joined into one tall clip with the song from `start_second` under it, and give me
    `{"seconds", "cut_list", "shots_used"}`. The clip lasts as long as the shots play and the song lasts after `start_second`
    (at most `max_seconds`). MusicClipRenderError when a shot or the song cannot be read or FFmpeg fails."""

    shot_second_list = []
    for shot_path in shot_path_list:
        facts = media_probe_service.probe_media(path=shot_path)
        if not facts["ok"] or "video" not in facts:
            raise MusicClipRenderError(f"the shot {shot_path} cannot be read: {facts.get('error', 'it holds no picture')}")
        shot_second_list.append(facts["duration"])
    song_facts = media_probe_service.probe_media(path=song_path)
    if not song_facts["ok"]:
        raise MusicClipRenderError(f"the song {song_path} cannot be read: {song_facts['error']}")
    song_seconds = song_facts["duration"] - start_second
    all_seconds = min(sum(shot_second_list), song_seconds, max_seconds or song_seconds)
    beat_list = [beat - start_second for beat in strong_beat_list if beat > start_second]
    cut_list = calculate_cut_list(shot_second_list=shot_second_list, strong_beat_list=beat_list, end_second=all_seconds)
    shot_count = len(cut_list) + 1
    last_cut = cut_list[-1] if cut_list else 0.0
    all_seconds = min(all_seconds, last_cut + shot_second_list[shot_count - 1])     # the last shot is not played past its end
    played_list = [cut_list[number] - (cut_list[number - 1] if number else 0.0) for number in range(len(cut_list))]
    played_list.append(all_seconds - (cut_list[-1] if cut_list else 0.0))
    is_whole_song = start_second == 0 and all_seconds >= song_facts["duration"] - 0.5
    audio_filter = [] if is_whole_song else ["-af", f"afade=t=in:d={FADE_IN_SECONDS},"
                                                    f"afade=t=out:st={max(0.0, all_seconds - FADE_OUT_SECONDS):.3f}:d={FADE_OUT_SECONDS}"]
    input_list = [item for path in shot_path_list[:shot_count] for item in ("-i", str(path))]
    command = ["ffmpeg", "-y", "-loglevel", "error", *input_list, "-ss", f"{start_second:g}", "-t", f"{all_seconds:.3f}",
               "-i", str(song_path), "-filter_complex", _build_filter(shot_count=shot_count, played_list=played_list,
                                                                      total_seconds=all_seconds),
               "-map", "[out]", "-map", f"{shot_count}:a", *audio_filter, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
               "-b:a", "192k", "-shortest", str(output_path)]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    finished = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=JOIN_TIMEOUT_S,
                              check=False)
    if finished.returncode != 0 or not output_path.is_file():
        raise MusicClipRenderError(f"FFmpeg could not join the shots: {finished.stderr.strip()[-400:]}")

    return {"seconds": round(all_seconds, 3), "cut_list": cut_list, "shots_used": shot_count}
