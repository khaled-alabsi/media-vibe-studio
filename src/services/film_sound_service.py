"""Play a recording's own sound (a game's music and effects) in a video instead of the background music.

A `screen_recording` scene whose content says `film_sound: true` plays the sound of its recording for as long as the scene
shows that recording: from its start second, at the scene's speed, silent while a `pause` holds it, jumping where a `play`
jumps, and the sound of a clip that slid in `next` once that clip is on screen. The background music is off from half a
second before such a scene to half a second after it. The voice stays on top: the recording's sound is levelled to sit a
little under the voice and ducks under the voice with the curve the announcer mix uses for its music."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

import config
from models.film_sound_plan import FilmSoundPlanSpec
from models.film_sound_plan import FilmSoundSegmentSpec
from services import announcer_mix_service
from services import music_bed_service
from services import record_player_sound_service
from utils import json_store_utils

if str(config.PLAYBOOK_ROOT / "renderer") not in sys.path:
    sys.path.append(str(config.PLAYBOOK_ROOT / "renderer"))      # the renderer's own placing of each event's start second
import event_timing  # noqa: E402

FILM_SOUND_TOOL = "screen_recording"                          # the tool whose scenes can play their recording's sound
SOUND_EVENT_TOOLS = (FILM_SOUND_TOOL, *record_player_sound_service.GRAMOPHONE_TOOLS)   # the tools whose events change the video's sound
OPENING_PICTURE_S = 0.15                                      # the page shows the scene's opening picture from here at the latest: `OPENING_PICTURE_SECONDS` in renderer_web/kit/page_kit.js
FILM_UNDER_VOICE_DB = -3.0                                    # the recording's loudness against the voice's while the voice speaks: clearly heard, not louder (owner's request)
FILM_DUCK_DB = -10.0                                          # how far the recording's sound goes down while the voice speaks
FILM_MAX_GAIN_DB = 30.0                                       # a recording is never brought up more than this: a game filmed with its sound nearly off stays quiet
ACTIVE_LEVEL = 0.003                                          # samples quieter than this (-50 dBFS) are silence between a game's sounds, left out of its loudness
FALLBACK_VOICE_RMS = 0.1                                      # the voice's level when the video has no voice to measure (-20 dBFS, a usual narration)
FALLBACK_VOICE_PEAK = 1.0                                     # the loudest the recording may be when the video has no voice to measure
DECODE_TIMEOUT_S = 300                                        # decoding a few minutes of a recording's sound takes seconds
PROBE_TIMEOUT_S = 60
# a recording on a TV (`layout` tv): its sound rises over the first seconds of its first play while the TV's volume bar
# fills, and goes down to silent while the bar empties, before the scene's own closing fade (`TV_VOLUME_RAMP_S` and
# `TV_CLOSING_FADE_S` in renderer_web/templates/screen_recording.html, which draws the bar)
TV_LAYOUT = "tv"
TV_VOLUME_RAMP_S = 1.5
TV_CLOSING_FADE_S = 0.5
# a recording that stood paused on the TV before its first play starts with its play button pressed, not with the volume
# going up: its sound comes in at once (`TV_PAUSED_START_S` and `TV_PLAY_PRESS_FADE_S` in screen_recording.html too)
TV_PAUSED_START_S = 0.05
TV_PLAY_PRESS_FADE_S = 0.15


def has_audio_track(film_file: Path) -> bool:
    """Say whether the recording has a sound; a file ffprobe cannot read is refused by name."""

    completed = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                                str(film_file)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=PROBE_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"the recording {film_file} cannot be read to find its sound: {completed.stderr.strip()[-300:]}")

    return completed.stdout.strip() != ""


def decode_film_samples(film_file: Path,
                        start_s: float,
                        seconds: float,
                        rate: int) -> np.ndarray:
    """Give me `seconds` of the recording's sound from `start_s`, as one channel at `rate`; shorter when the recording ends first.

    A game film records sound only while the game makes one, so its sound track has gaps; `aresample=async=1` fills
    each gap with silence by the sound's own timestamps, so every sound stays at its own second.
    """

    completed = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start_s:.3f}", "-i", str(film_file), "-t",
                                f"{seconds:.3f}", "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"],
                               capture_output=True, timeout=DECODE_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not read the sound of {film_file}: "
                           f"{completed.stderr.decode('utf-8', errors='replace').strip()[-300:]}")

    return np.frombuffer(completed.stdout, dtype=np.float32)


def _find_event_start_s(timeline: dict,
                        event: dict) -> float:
    """Give me the second of the scene an event starts at, as the page counts it: an opening first sentence that the voice
    starts late has its picture from OPENING_PICTURE_S."""

    animation = next(candidate for candidate in timeline["animations"] if candidate["index"] == event["animation"])
    start = float(event["start"])
    first_index = min(candidate["index"] for candidate in timeline["animations"])
    is_opening = animation["index"] == first_index and abs(start - animation["start"]) < 0.001
    if is_opening and animation["start"] > OPENING_PICTURE_S:
        return OPENING_PICTURE_S

    return start


def _is_number(candidate: object) -> bool:
    return isinstance(candidate, (int, float)) and not isinstance(candidate, bool)


def _list_play_changes(timeline: dict,
                       first_event_index: int = 0) -> list[tuple[float, dict]]:
    """Give me (scene second, event) for the `play` and `pause` events from `first_event_index` on, in the order of the seconds."""

    return sorted(((_find_event_start_s(timeline=timeline, event=event), event) for event in timeline["events"][first_event_index:]
                   if event["action"] in ("play", "pause")), key=lambda change: change[0])


def _list_playing_stretches(film: dict,
                            change_list: list[tuple[float, dict]],
                            end_s: float) -> list[tuple[float, float, float]]:
    """Give me (scene second it starts, scene second it ends, the recording's second at its start) for every stretch the
    recording `film` (the scene's own or a clip) plays, the way the page's recording clock follows its plays and pauses; it
    stands at `clip_start` until the first play, and runs at `speed` while it plays."""

    speed = float(film.get("speed") or 1.0)
    position = float(film.get("clip_start") or 0.0)
    playing_since = None
    piece_list = []                                           # (scene second, the recording's second there, whether it plays)
    for start, event in change_list:
        if playing_since is not None:
            position += (start - playing_since) * speed
        if event["action"] == "play":
            position = float(event["jump_to"]) if _is_number(event.get("jump_to")) else position
            playing_since = start
        else:
            playing_since = None
        piece_list.append((start, position, playing_since is not None))
    stretch_list = []
    for index, (start, film_second, is_playing) in enumerate(piece_list):
        stretch_end = min(end_s, piece_list[index + 1][0] if index + 1 < len(piece_list) else end_s)
        if is_playing and stretch_end > start:
            stretch_list.append((start, stretch_end, film_second))

    return stretch_list


def _list_clip_arrivals(timeline: dict) -> list[tuple[float, str, int]]:
    """Give me (scene second, id of the clip on top then, the event's place in the list) for every `next` event in the order
    of the seconds, the way the page counts `next` with and without a target."""

    clip_list = timeline["data"].get("clips") or []
    clip_id_list = [clip["id"] for clip in clip_list]
    next_index = 0
    arrival_list: list[tuple[float, str, int]] = []
    for event_index, event in enumerate(timeline["events"]):
        if event["action"] != "next":
            continue
        start = _find_event_start_s(timeline=timeline, event=event)
        if event.get("targets"):
            shown_list = [target for target in event["targets"] if target in clip_id_list]
        else:
            shown_list = clip_id_list[next_index:next_index + 1]
        for clip_id in shown_list:
            next_index = max(next_index, clip_id_list.index(clip_id) + 1)
        if shown_list:
            arrival_list.append((start, shown_list[-1], event_index))

    return sorted(arrival_list, key=lambda arrival: arrival[0])


def find_scene_segment_list(timeline: dict,
                            scene_start_s: float,
                            scene_seconds: float) -> list[FilmSoundSegmentSpec]:
    """Give me the stretches of recording sound a scene plays, in the video's seconds; none for a scene that is not a
    `screen_recording` or does not ask for its recording's sound (`film_sound` is not true)."""

    data = timeline.get("data") or {}
    if timeline.get("template") != FILM_SOUND_TOOL or data.get("film_sound") is not True or not data.get("src"):
        return []
    level_db = float(data.get("film_sound_level_db") or 0.0)
    arrival_list = _list_clip_arrivals(timeline=timeline)
    first_clip_s = arrival_list[0][0] if arrival_list else scene_seconds
    is_tv = data.get("layout") == TV_LAYOUT
    sound_end_s = scene_seconds - TV_CLOSING_FADE_S if is_tv else scene_seconds
    segment_list = []
    # 1. the scene's own recording, until the first clip slides in over it; on a TV it rises at its first play and goes
    # down to silent by the scene's closing fade
    stretch_list = _list_playing_stretches(film=data, change_list=_list_play_changes(timeline=timeline),
                                           end_s=min(sound_end_s, first_clip_s))
    for index, (start, end, film_second) in enumerate(stretch_list):
        stood_paused = start > TV_PAUSED_START_S
        fade_in_s = (TV_PLAY_PRESS_FADE_S if stood_paused else TV_VOLUME_RAMP_S) if is_tv and index == 0 else 0.0
        fade_out_s = TV_VOLUME_RAMP_S if is_tv and index == len(stretch_list) - 1 else 0.0
        segment_list.append(FilmSoundSegmentSpec(video_start_s=scene_start_s + start, video_end_s=scene_start_s + end,
                                                 film_file=Path(data["src"]), film_start_s=film_second,
                                                 speed=float(data.get("speed") or 1.0), level_db=level_db,
                                                 fade_in_s=fade_in_s, fade_out_s=fade_out_s))

    # 2. each clip from its slide-in until the next one slides in, or the scene ends; it plays at once, and the plays and
    # pauses after its `next` hold it and let it go on; on a TV its sound comes in and goes down as the first recording's does
    clip_by_id = {clip["id"]: clip for clip in data.get("clips") or []}
    for arrival_index, (arrival, clip_id, event_index) in enumerate(arrival_list):
        is_last_clip = arrival_index + 1 == len(arrival_list)
        clip_end = sound_end_s if is_last_clip else arrival_list[arrival_index + 1][0]
        clip = clip_by_id[clip_id]
        change_list = [(arrival, {"action": "play"}), *_list_play_changes(timeline=timeline, first_event_index=event_index)]
        stretch_list = _list_playing_stretches(film=clip, change_list=change_list, end_s=clip_end)
        for index, (start, end, film_second) in enumerate(stretch_list):
            segment_list.append(FilmSoundSegmentSpec(
                video_start_s=scene_start_s + start, video_end_s=scene_start_s + end, film_file=Path(clip["src"]),
                film_start_s=film_second, speed=float(clip.get("speed") or 1.0), level_db=level_db,
                fade_in_s=TV_PLAY_PRESS_FADE_S if is_tv else 0.0,
                fade_out_s=TV_VOLUME_RAMP_S if is_tv and is_last_clip and index == len(stretch_list) - 1 else 0.0))

    return segment_list


def _merge_windows(window_list: list[tuple[float, float]]) -> tuple[tuple[float, float], ...]:
    """Give me the windows in order, those closer than the music's fade out and fade in together made one."""

    merged: list[tuple[float, float]] = []
    for start, end in sorted(window_list):
        if merged and start - merged[-1][1] < 2 * music_bed_service.QUIET_FADE_S:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    return tuple(merged)


def build_film_sound_plan(scene_list: list[dict]) -> FilmSoundPlanSpec | None:
    """Give me the plan of the video's recording sound: every stretch, and the windows (a scene's whole length) where the
    music is off; None when no scene plays its recording's sound, so such a video's sound is not touched. A scene whose
    recording has no sound is left out, since the music then stays. `scene_list` holds each scene's `start` and `seconds`
    in the video and its `timeline` with every event's start placed."""

    has_audio_by_file: dict[Path, bool] = {}
    segment_list: list[FilmSoundSegmentSpec] = []
    window_list: list[tuple[float, float]] = []
    for scene in scene_list:
        scene_segment_list = find_scene_segment_list(timeline=scene["timeline"], scene_start_s=scene["start"],
                                                     scene_seconds=scene["seconds"])
        for segment in scene_segment_list:
            if segment.film_file not in has_audio_by_file:
                has_audio_by_file[segment.film_file] = has_audio_track(film_file=segment.film_file)
        heard_list = [segment for segment in scene_segment_list if has_audio_by_file[segment.film_file]]
        if heard_list:
            segment_list += heard_list
            window_list.append((scene["start"], scene["start"] + scene["seconds"]))
    if not window_list:
        return None

    return FilmSoundPlanSpec(segment_list=tuple(segment_list), quiet_window_list=_merge_windows(window_list=window_list))


def read_scene_list(scene_clips: list[dict],
                    placed: list[dict]) -> list[dict]:
    """Give me what `build_film_sound_plan` and `record_player_sound_service` read for the finished scene clips: each scene's
    `start`, `seconds` and its timeline (from the `timeline.json` beside its clip), with every event's start placed for a tool of
    SOUND_EVENT_TOOLS, the only ones whose events are read; an empty timeline for a clip with none (an agenda's return)."""

    scene_list = []
    for clip, scene in zip(scene_clips, placed):
        timeline_file = Path(clip["path"]).parent / "timeline.json"
        timeline = json_store_utils.read_json(timeline_file) if timeline_file.is_file() else {}
        if timeline.get("template") in SOUND_EVENT_TOOLS:
            timeline = event_timing.place_event_starts(timeline=timeline)
        scene_list.append({"start": scene["start"], "seconds": scene["seconds"], "timeline": timeline})

    return scene_list


def _read_segment_samples(segment: FilmSoundSegmentSpec,
                          length: int,
                          rate: int) -> np.ndarray:
    """Give me the stretch's sound, `length` samples at `rate`: a recording read faster is stretched back to the video's
    seconds, and one that ends early or is stretched short is filled with silence."""

    raw = decode_film_samples(film_file=segment.film_file, start_s=segment.film_start_s,
                              seconds=length / rate * segment.speed, rate=rate)
    if segment.speed != 1.0:
        raw = announcer_mix_service.apply_pitch_and_tempo(samples=raw, rate=rate, semitones=0.0, tempo=segment.speed)
    fitted = np.zeros(length, dtype=np.float32)
    fitted[:min(length, len(raw))] = raw[:length]
    fade_in_length = min(length, int(round(segment.fade_in_s * rate)))
    if fade_in_length > 0:
        fitted[:fade_in_length] *= np.linspace(0.0, 1.0, fade_in_length, dtype=np.float32)
    fade_out_length = min(length, int(round(segment.fade_out_s * rate)))
    if fade_out_length > 0:
        fitted[length - fade_out_length:] *= np.linspace(1.0, 0.0, fade_out_length, dtype=np.float32)

    return fitted


def _calculate_gain_by_file(sample_list_by_file: dict[Path, list[np.ndarray]],
                            voice_samples: np.ndarray) -> dict[Path, float]:
    """Give me, for each recording, how many times louder it is made: to FILM_UNDER_VOICE_DB under the voice's own level
    while it speaks, by what the recording's sound holds between its silences, and at most FILM_MAX_GAIN_DB."""

    speech = voice_samples[np.abs(voice_samples) > announcer_mix_service.DUCK_SPEECH_LEVEL]
    voice_rms = float(np.sqrt(np.mean(speech.astype(np.float64) ** 2))) if len(speech) else FALLBACK_VOICE_RMS
    target_rms = voice_rms * 10.0 ** (FILM_UNDER_VOICE_DB / 20.0)
    gain_by_file = {}
    for film_file, sample_list in sample_list_by_file.items():
        joined = np.concatenate(sample_list)
        active = joined[np.abs(joined) > ACTIVE_LEVEL]
        gain_by_file[film_file] = (min(target_rms / float(np.sqrt(np.mean(active.astype(np.float64) ** 2))),
                                       10.0 ** (FILM_MAX_GAIN_DB / 20.0)) if len(active) else 0.0)

    return gain_by_file


def build_film_track(plan: FilmSoundPlanSpec,
                     voice_samples: np.ndarray,
                     rate: int) -> np.ndarray:
    """Give me the recording sound of the whole video as one channel at `rate`, as long as `voice_samples`: each stretch
    where the plan puts it, levelled to a little under the voice and never past the voice's own peak, and down by
    FILM_DUCK_DB while the voice speaks. Silent where no stretch plays, a pause included."""

    # 1. each stretch's sound, as the video's samples
    placed_list = []
    sample_list_by_file: dict[Path, list[np.ndarray]] = {}
    for segment in plan.segment_list:
        first = min(len(voice_samples), int(round(segment.video_start_s * rate)))
        last = min(len(voice_samples), int(round(segment.video_end_s * rate)))
        if last <= first:
            continue
        samples = _read_segment_samples(segment=segment, length=last - first, rate=rate)
        placed_list.append((first, last, segment, samples))
        sample_list_by_file.setdefault(segment.film_file, []).append(samples)

    # 2. levelled by recording, then the scene's own level, never past the voice's peak
    gain_by_file = _calculate_gain_by_file(sample_list_by_file=sample_list_by_file, voice_samples=voice_samples)
    measured_peak = float(np.abs(voice_samples).max()) if len(voice_samples) else 0.0
    voice_peak = measured_peak if measured_peak > 0 else FALLBACK_VOICE_PEAK
    film_peak_by_file = {film_file: float(np.abs(np.concatenate(sample_list)).max())
                         for film_file, sample_list in sample_list_by_file.items()}
    track = np.zeros(len(voice_samples), dtype=np.float32)
    for first, last, segment, samples in placed_list:
        film_peak = film_peak_by_file[segment.film_file]
        gain = gain_by_file[segment.film_file] * 10.0 ** (segment.level_db / 20.0)
        gain = min(gain, voice_peak / film_peak) if film_peak > 0 else 0.0
        track[first:last] += samples * gain

    # 3. down under the voice
    duck = announcer_mix_service.build_duck_gain(voice_samples=voice_samples, duck_db=FILM_DUCK_DB, rate=rate)

    return (track * duck).astype(np.float32)


def _convert_sample_rate(samples: np.ndarray,
                         from_rate: int,
                         to_rate: int) -> np.ndarray:
    """Give me `samples` changed from `from_rate` to `to_rate`, or as they are when the rates match."""

    if from_rate == to_rate or not len(samples):
        return samples
    common = int(np.gcd(from_rate, to_rate))

    return scipy.signal.resample_poly(samples, to_rate // common, from_rate // common).astype(np.float32)


def add_film_sound(mix_file: Path,
                   output_file: Path,
                   plan: FilmSoundPlanSpec,
                   voice_samples: np.ndarray,
                   voice_rate: int) -> Path:
    """Give me `output_file`: the sound in `mix_file` (the voice with its effects and the music, one channel) with the
    plan's recording sound laid into it. `voice_samples` is the narration alone at `voice_rate`, which the recording's
    sound ducks under."""

    mix, mix_rate = soundfile.read(mix_file, dtype="float32")
    film = _convert_sample_rate(samples=build_film_track(plan=plan, voice_samples=voice_samples, rate=voice_rate),
                     from_rate=voice_rate, to_rate=int(mix_rate))
    fitted = np.zeros(len(mix), dtype=np.float32)
    fitted[:min(len(mix), len(film))] = film[:len(mix)]
    laid = np.clip(mix + (fitted[:, None] if mix.ndim == 2 else fitted), -1.0, 1.0)
    soundfile.write(output_file, laid, int(mix_rate), subtype="FLOAT")

    return output_file
