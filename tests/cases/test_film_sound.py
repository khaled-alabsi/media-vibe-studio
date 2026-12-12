"""A `screen_recording` scene can play the recording's own sound (a game's music and effects) instead of the project's
background music: `film_sound` on the scene's content. The sound follows the recording (its start second, its speed, a
`play` jump, a `pause`, the clips that slide in), the background music fades out round the scene and comes back after
it, the voice stays on top, and the recording's sound is levelled to sit a little under the voice.

The cases build a scene's timeline the way the compile step and the renderer's event placing leave it, and give the
decoder of a recording's sound a stand-in, so no case starts FFmpeg. The last four cases decode, mix and assemble real
sound and are integration cases: the unit run stops them and `--integration` runs them."""

from __future__ import annotations

import copy
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from models.assembly_settings import AssemblySettings
from models.film_sound_plan import FilmSoundPlanSpec
from models.film_sound_plan import FilmSoundSegmentSpec
from models.music_mix_request import MusicMixRequest
from models.validation_report import ValidationReport
from services import announcer_mix_service
from services import film_sound_service
from services import music_bed_service
from services import video_assembly_service
from services import web_template_catalogue_service
from services import web_template_contract_service

RATE = 8000
FILM = "/films/game.mp4"
OTHER_FILM = "/films/other.mp4"
CLIP_FILM = "/films/clip.mp4"


def _build_timeline(event_list: list[dict],
                    data: dict | None = None,
                    seconds: float = 10.0,
                    first_animation_start: float = 0.0) -> dict:
    """A `screen_recording` scene's timeline with its events placed, three animations of three seconds."""

    animation_list = [{"index": 1, "start": first_animation_start, "end": 3.0},
                      {"index": 2, "start": 3.0, "end": 6.0}, {"index": 3, "start": 6.0, "end": 9.0}]
    scene_data = {"src": FILM, "film_sound": True, **(data or {})}

    return {"scene": "s01-game", "template": "screen_recording", "duration": seconds, "animations": animation_list,
            "data": scene_data, "events": copy.deepcopy(event_list)}


def _segment_tuples(segment_list: list) -> list[tuple]:
    return [(str(segment.film_file), round(segment.video_start_s, 3), round(segment.video_end_s, 3),
             round(segment.film_start_s, 3), segment.speed) for segment in segment_list]


def _with_audio(has_audio_by_file: dict[str, bool] | None = None):
    """Give the check of a recording's sound a stand-in: every recording has sound unless the dict says it has none."""

    saved = film_sound_service.has_audio_track
    film_sound_service.has_audio_track = lambda film_file: (has_audio_by_file or {}).get(str(film_file), True)

    return saved


def test_a_scene_that_asks_for_the_recordings_sound_plays_it_from_its_start_second_while_it_plays():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"clip_start": 4.0})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=100.0, scene_seconds=10.0)
    harness.check("the recording plays from its start second for the whole scene, in the video's own seconds",
                  _segment_tuples(segment_list) == [(FILM, 100.0, 110.0, 4.0, 1.0)], str(_segment_tuples(segment_list)))


def test_the_sound_stands_still_on_a_pause_and_a_play_can_jump():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0},
                                {"animation": 2, "action": "pause", "start": 3.0},
                                {"animation": 3, "action": "play", "start": 6.0, "jump_to": 20.0}],
                               data={"clip_start": 4.0})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("silence between the pause and the next play, and the jump starts at its second",
                  _segment_tuples(segment_list) == [(FILM, 0.0, 3.0, 4.0, 1.0), (FILM, 6.0, 10.0, 20.0, 1.0)],
                  str(_segment_tuples(segment_list)))
    resumed = _build_timeline([{"animation": 1, "action": "play", "start": 0.0},
                               {"animation": 2, "action": "pause", "start": 3.0},
                               {"animation": 3, "action": "play", "start": 6.0}], data={"clip_start": 4.0})
    resumed_list = film_sound_service.find_scene_segment_list(timeline=resumed, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("a play after a pause goes on from where the recording stopped",
                  _segment_tuples(resumed_list) == [(FILM, 0.0, 3.0, 4.0, 1.0), (FILM, 6.0, 10.0, 7.0, 1.0)],
                  str(_segment_tuples(resumed_list)))


def test_before_the_first_play_the_recording_is_silent_and_a_late_first_word_starts_the_picture_at_once():
    late = _build_timeline([{"animation": 2, "action": "play", "start": 3.0}])
    late_list = film_sound_service.find_scene_segment_list(timeline=late, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("nothing sounds before the first play", _segment_tuples(late_list) == [(FILM, 3.0, 10.0, 0.0, 1.0)],
                  str(_segment_tuples(late_list)))
    # the page shows the scene's opening picture from 0.15 s, however late the voice starts: the sound follows the page
    opening = _build_timeline([{"animation": 1, "action": "play", "start": 2.2}], first_animation_start=2.2)
    opening_list = film_sound_service.find_scene_segment_list(timeline=opening, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("the first event of a late first animation starts at the page's opening picture, 0.15 s",
                  _segment_tuples(opening_list) == [(FILM, 0.15, 10.0, 0.0, 1.0)], str(_segment_tuples(opening_list)))


def test_the_sound_is_stretched_to_the_scenes_speed_and_the_recording_is_read_that_much_faster():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"speed": 2.0, "clip_start": 1.0})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("a speed of 2 is kept on the segment, so 10 s of the video play 20 s of the recording",
                  _segment_tuples(segment_list) == [(FILM, 0.0, 10.0, 1.0, 2.0)], str(_segment_tuples(segment_list)))


def test_a_clip_that_slides_in_brings_its_own_sound_and_takes_the_recordings_over():
    data = {"clips": [{"id": "b", "src": CLIP_FILM, "clip_start": 1.0}, {"id": "c", "src": OTHER_FILM, "speed": 2.0}]}
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0},
                                {"animation": 2, "action": "next", "start": 5.0},
                                {"animation": 3, "action": "next", "start": 8.0, "targets": ["c"]}], data=data)
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("the first recording until the first clip, each clip from its slide-in until the next one",
                  _segment_tuples(segment_list) == [(FILM, 0.0, 5.0, 0.0, 1.0), (CLIP_FILM, 5.0, 8.0, 1.0, 1.0),
                                                    (OTHER_FILM, 8.0, 10.0, 0.0, 2.0)], str(_segment_tuples(segment_list)))


def test_a_pause_holds_the_sound_of_the_recording_that_follows_until_the_next_play_defect():
    # The defect: the sound of a film brought in by `next` ran on through a `pause`, as its picture did. The fix: the plays and
    # pauses after the `next` move that film's sound as they move its picture.
    data = {"clips": [{"id": "b", "src": CLIP_FILM, "clip_start": 1.0}]}
    timeline = _build_timeline([{"animation": 1, "action": "pause", "start": 0.0},
                                {"animation": 2, "action": "next", "start": 4.0},
                                {"animation": 2, "action": "pause", "start": 4.0},
                                {"animation": 3, "action": "play", "start": 7.0}], data=data)
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("the film that follows is heard from the play on, from its start second",
                  _segment_tuples(segment_list) == [(CLIP_FILM, 7.0, 10.0, 1.0, 1.0)], str(_segment_tuples(segment_list)))


def test_a_recording_that_follows_on_a_tv_goes_quiet_with_the_tvs_volume_bar_defect():
    # The defect: only the first film of a TV scene rose and went down with the TV's volume; one that followed stopped at full
    # sound as the scene ended. The fix fades it in at its play button and down to silent before the scene's closing fade.
    data = {"layout": "tv", "clips": [{"id": "b", "src": CLIP_FILM}]}
    timeline = _build_timeline([{"animation": 2, "action": "next", "start": 4.0}, {"animation": 2, "action": "pause", "start": 4.0},
                                {"animation": 3, "action": "play", "start": 7.0}], data=data)
    segment = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)[-1]
    harness.check("it ends with the bar, half a second before the scene", segment.video_end_s == 9.5, str(segment))
    harness.check("it comes in with the play button and goes down over 1.5 s",
                  (segment.fade_in_s, segment.fade_out_s) == (0.15, 1.5), str(segment))


def test_the_other_scenes_and_a_scene_that_does_not_ask_have_no_segment():
    off = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"film_sound": False})
    absent = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}])
    del absent["data"]["film_sound"]
    other = {**_build_timeline([{"animation": 1, "action": "play", "start": 0.0}]), "template": "game_cabinet"}
    for name, timeline in (("film_sound off", off), ("film_sound left out", absent), ("another tool", other)):
        harness.check(f"{name}: no segment",
                      film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0) == [])


def test_the_plan_holds_every_scenes_segments_and_one_quiet_window_for_the_music_per_scene():
    first = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}])
    plain = {"scene": "s02-card", "template": "card", "duration": 4.0, "animations": [], "data": {}, "events": []}
    saved = _with_audio()
    try:
        plan = film_sound_service.build_film_sound_plan(scene_list=[
            {"start": 0.0, "seconds": 4.0, "timeline": plain}, {"start": 4.0, "seconds": 10.0, "timeline": first}])
    finally:
        film_sound_service.has_audio_track = saved
    harness.check("the segment is placed in the video", [(s.video_start_s, s.video_end_s) for s in plan.segment_list] == [(4.0, 14.0)],
                  str(plan))
    harness.check("the music is quiet from the scene's start to its end", plan.quiet_window_list == ((4.0, 14.0),),
                  str(plan.quiet_window_list))
    saved = _with_audio()
    try:
        none = film_sound_service.build_film_sound_plan(scene_list=[{"start": 0.0, "seconds": 4.0, "timeline": plain}])
    finally:
        film_sound_service.has_audio_track = saved
    harness.check("a video with no such scene has no plan, so nothing about its sound changes", none is None, str(none))


def test_scenes_that_follow_each_other_keep_the_music_off_between_them_and_far_apart_ones_bring_it_back():
    scene = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], seconds=5.0)
    saved = _with_audio()
    try:
        near = film_sound_service.build_film_sound_plan(scene_list=[
            {"start": 0.0, "seconds": 5.0, "timeline": scene}, {"start": 5.0, "seconds": 5.0, "timeline": scene}])
        gap = film_sound_service.build_film_sound_plan(scene_list=[
            {"start": 0.0, "seconds": 5.0, "timeline": scene}, {"start": 5.4, "seconds": 5.0, "timeline": scene}])
        far = film_sound_service.build_film_sound_plan(scene_list=[
            {"start": 0.0, "seconds": 5.0, "timeline": scene}, {"start": 8.0, "seconds": 5.0, "timeline": scene}])
    finally:
        film_sound_service.has_audio_track = saved
    harness.check("two scenes one after the other: one window", near.quiet_window_list == ((0.0, 10.0),), str(near.quiet_window_list))
    harness.check("a gap shorter than the music's fade out and back in: one window", gap.quiet_window_list == ((0.0, 10.4),),
                  str(gap.quiet_window_list))
    harness.check("scenes 3 s apart: two windows, the music comes back between them",
                  far.quiet_window_list == ((0.0, 5.0), (8.0, 13.0)), str(far.quiet_window_list))


def test_a_recording_with_no_sound_changes_nothing_so_the_music_goes_on():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}])
    saved = _with_audio({FILM: False})
    try:
        plan = film_sound_service.build_film_sound_plan(scene_list=[{"start": 0.0, "seconds": 10.0, "timeline": timeline}])
    finally:
        film_sound_service.has_audio_track = saved
    harness.check("no plan for a recording that has no audio track", plan is None, str(plan))


def test_the_scenes_level_is_kept_on_its_segments():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"film_sound_level_db": -6})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("the level the form gives is on the segment", [segment.level_db for segment in segment_list] == [-6.0],
                  str([segment.level_db for segment in segment_list]))


def _square(seconds: float,
            amplitude: float) -> np.ndarray:
    """A steady square wave: its level is exactly its amplitude."""

    return (amplitude * np.where(np.arange(int(seconds * RATE)) // 20 % 2 == 0, 1.0, -1.0)).astype(np.float32)


def _build_voice(speaking_seconds: float,
                 total_seconds: float,
                 amplitude: float = 0.2) -> np.ndarray:
    voice = np.zeros(int(total_seconds * RATE), dtype=np.float32)
    voice[:int(speaking_seconds * RATE)] = _square(seconds=speaking_seconds, amplitude=amplitude)

    return voice


def _build_plan(video_start_s: float,
                video_end_s: float,
                level_db: float = 0.0) -> FilmSoundPlanSpec:
    segment = FilmSoundSegmentSpec(video_start_s=video_start_s, video_end_s=video_end_s, film_file=Path(FILM),
                                   film_start_s=0.0, speed=1.0, level_db=level_db)

    return FilmSoundPlanSpec(segment_list=(segment,), quiet_window_list=((video_start_s, video_end_s),))


def _build_track_with_film(film_amplitude: float,
                           plan: FilmSoundPlanSpec,
                           voice: np.ndarray) -> np.ndarray:
    saved = film_sound_service.decode_film_samples
    asked: list[tuple] = []

    def decode(film_file, start_s, seconds, rate):
        asked.append((str(film_file), start_s, seconds, rate))
        return _square(seconds=seconds, amplitude=film_amplitude)

    film_sound_service.decode_film_samples = decode
    try:
        return film_sound_service.build_film_track(plan=plan, voice_samples=voice, rate=RATE)
    finally:
        film_sound_service.decode_film_samples = saved


def _rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))


def test_a_quiet_game_is_brought_up_to_a_little_under_the_voice_and_never_above_it():
    voice = _build_voice(speaking_seconds=2.0, total_seconds=8.0)
    plan = _build_plan(video_start_s=4.0, video_end_s=7.0)
    track = _build_track_with_film(film_amplitude=0.01, plan=plan, voice=voice)
    film_rms = _rms(track[int(4.5 * RATE):int(6.5 * RATE)])
    target = 0.2 * 10 ** (film_sound_service.FILM_UNDER_VOICE_DB / 20)
    harness.check("a film 26 dB under the voice is brought to the level under the voice",
                  abs(film_rms - target) < 0.1 * target, f"{film_rms:.4f} against {target:.4f}")
    harness.check("the track is as long as the voice and silent where the film is not", len(track) == len(voice)
                  and float(np.abs(track[:int(3.5 * RATE)]).max()) == 0.0)
    loud_plan = _build_plan(video_start_s=4.0, video_end_s=7.0, level_db=20.0)
    loud = _build_track_with_film(film_amplitude=1.0, plan=loud_plan, voice=voice)
    harness.check("a loud film raised by 20 dB more is still never louder than the voice's own peak",
                  float(np.abs(loud).max()) <= 0.2 * 1.001, f"{float(np.abs(loud).max()):.4f}")
    quieter = _build_track_with_film(film_amplitude=0.01, plan=_build_plan(video_start_s=4.0, video_end_s=7.0, level_db=-6.0),
                                     voice=voice)
    ratio = _rms(quieter[int(4.5 * RATE):int(6.5 * RATE)]) / film_rms
    harness.check("the scene's level of -6 dB makes it half as loud", abs(ratio - 10 ** (-6 / 20)) < 0.03, f"{ratio:.3f}")


def test_the_recordings_sound_ducks_under_the_voice_and_comes_back_after_it():
    voice = _build_voice(speaking_seconds=3.0, total_seconds=8.0)
    plan = _build_plan(video_start_s=0.0, video_end_s=8.0)
    track = _build_track_with_film(film_amplitude=0.05, plan=plan, voice=voice)
    while_speaking = _rms(track[int(1.0 * RATE):int(2.5 * RATE)])
    alone = _rms(track[int(5.0 * RATE):int(7.5 * RATE)])
    drop_db = 20 * np.log10(while_speaking / alone)
    harness.check("while the voice speaks the film is about 10 dB lower than when it is alone",
                  abs(drop_db - film_sound_service.FILM_DUCK_DB) < 1.5, f"{drop_db:.1f} dB")


def test_a_recording_played_faster_is_read_that_much_longer_and_stretched_to_the_scene_defect():
    # The defect to avoid: a scene at speed 2 plays 2 s of the recording each second; the sound read only the scene's
    # seconds and so went out of step with the picture. The segment asks the decoder for speed times the seconds.
    segment = FilmSoundSegmentSpec(video_start_s=0.0, video_end_s=4.0, film_file=Path(FILM), film_start_s=1.0, speed=2.0,
                                   level_db=0.0)
    plan = FilmSoundPlanSpec(segment_list=(segment,), quiet_window_list=((0.0, 4.0),))
    asked: list[tuple] = []
    saved_decode, saved_stretch = film_sound_service.decode_film_samples, announcer_mix_service.apply_pitch_and_tempo

    def decode(film_file, start_s, seconds, rate):
        asked.append((start_s, seconds))
        return _square(seconds=seconds, amplitude=0.1)

    film_sound_service.decode_film_samples = decode
    announcer_mix_service.apply_pitch_and_tempo = lambda samples, rate, semitones, tempo: samples[::2]   # a stand-in: half the samples
    try:
        track = film_sound_service.build_film_track(plan=plan, voice_samples=_build_voice(1.0, 4.0), rate=RATE)
    finally:
        film_sound_service.decode_film_samples, announcer_mix_service.apply_pitch_and_tempo = saved_decode, saved_stretch
    harness.check("the decoder is asked for 8 s of the recording from second 1 for 4 s of video", asked == [(1.0, 8.0)], str(asked))
    harness.check("the stretched sound fills the 4 s of video", len(track) == 4 * RATE and float(np.abs(track[-RATE:]).max()) > 0.0)


def test_a_clip_on_a_tv_that_stood_paused_comes_in_at_once_with_its_play_button():
    # the owner: "it was paused and then the volume turned up but we didn't unpause it ... we don't need the volume up in
    # this case, we just need to unpause it and press play button"
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 3.0}], data={"layout": "tv"})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("a TV clip first played at second 3 comes in at once, as its play button is pressed, and still goes down at the end",
                  [(segment.video_start_s, segment.fade_in_s, segment.fade_out_s) for segment in segment_list]
                  == [(3.0, film_sound_service.TV_PLAY_PRESS_FADE_S, film_sound_service.TV_VOLUME_RAMP_S)], str(segment_list))
    page_text = (config.WEB_TEMPLATES_DIR / "screen_recording.html").read_text(encoding="utf-8")
    harness.check("the page presses the play button at the same second the sound comes in",
                  f"const TV_PAUSED_START_S = {film_sound_service.TV_PAUSED_START_S};" in page_text
                  and "animateTvPlayPress(masterTimeline, tvSet, firstPlay.start)" in page_text)


def test_a_clip_on_a_tv_is_turned_up_at_its_first_play_and_down_to_silent_before_the_scenes_closing_fade():
    timeline = _build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"layout": "tv"})
    segment_list = film_sound_service.find_scene_segment_list(timeline=timeline, scene_start_s=0.0, scene_seconds=10.0)
    ramp_s = film_sound_service.TV_VOLUME_RAMP_S
    harness.check("on a TV the sound ends before the scene's closing fade, rising at its start and falling at its end",
                  [(round(segment.video_end_s, 3), segment.fade_in_s, segment.fade_out_s) for segment in segment_list]
                  == [(10.0 - film_sound_service.TV_CLOSING_FADE_S, ramp_s, ramp_s)], str(segment_list))
    framed = _build_timeline([{"animation": 1, "action": "play", "start": 1.0}], data={"layout": "framed"})
    framed_list = film_sound_service.find_scene_segment_list(timeline=framed, scene_start_s=0.0, scene_seconds=10.0)
    harness.check("in a frame the sound plays to the scene's end at once at full volume",
                  [(segment.video_end_s, segment.fade_in_s, segment.fade_out_s) for segment in framed_list] == [(10.0, 0.0, 0.0)],
                  str(framed_list))
    plan = FilmSoundPlanSpec(segment_list=tuple(segment_list), quiet_window_list=((0.0, 10.0),))
    track = _build_track_with_film(film_amplitude=0.05, plan=plan, voice=np.zeros(10 * RATE, dtype=np.float32))
    turning_up = _rms(track[int(0.0 * RATE):int(0.3 * RATE)])
    full = _rms(track[int(4.0 * RATE):int(6.0 * RATE)])
    turning_down = _rms(track[int(9.2 * RATE):int(9.5 * RATE)])
    harness.check("the sound is low while the TV is turned up, full after, low again while it is turned down, then silent",
                  turning_up < 0.3 * full and turning_down < 0.3 * full and float(np.abs(track[int(9.5 * RATE):]).max()) == 0.0,
                  f"up {turning_up:.4f}, full {full:.4f}, down {turning_down:.4f}")


def _build_mix_command_text(window_list: tuple) -> str:
    request = MusicMixRequest(narration_file=Path("n.wav"), track_file=Path("t.wav"), seconds=30.0, output_file=Path("o.wav"),
                              quiet_window_list=window_list)

    return " ".join(music_bed_service.build_music_mix_command(request=request))


def test_the_music_is_quiet_while_the_window_lasts_with_a_half_second_fade_each_way():
    harness.check("no window, no filter: the music's command is as it was", music_bed_service.build_quiet_filter(window_list=()) == "")
    plain = _build_mix_command_text(window_list=())
    quiet = _build_mix_command_text(window_list=((10.0, 20.0),))
    harness.check("without a window the mix command has no quiet filter", "clip(" not in plain, plain)
    harness.check("with a window the music has a quiet filter before the duck, and the voice has none",
                  "clip(" in quiet and quiet.index("clip(") < quiet.index("sidechaincompress"), quiet)
    harness.check("the fade out ends where the window starts and the fade in starts where it ends",
                  "(t-9.5)/0.5" in quiet and "(t-20)/0.5" in quiet, quiet)


def test_the_tools_contract_takes_the_two_fields_and_the_catalogue_shows_them():
    contract = web_template_contract_service.load_web_template_contracts()["screen_recording"]
    property_dict = contract.data_schema["properties"]
    harness.check("film_sound is a yes or no that is off when left out",
                  property_dict["film_sound"]["type"] == "boolean" and "default" not in property_dict["film_sound"],
                  str(property_dict.get("film_sound")))
    harness.check("its level is a number of dB between -20 and 10",
                  property_dict["film_sound_level_db"]["type"] == "number" and property_dict["film_sound_level_db"]["minimum"] == -20
                  and property_dict["film_sound_level_db"]["maximum"] == 10,
                  str(property_dict.get("film_sound_level_db")))
    scene_data = {**contract.example["data"], "film_sound": True, "film_sound_level_db": -3}
    report = ValidationReport(subject="film-sound")
    web_template_contract_service.check_scene(template="screen_recording", scene_data=scene_data,
                                              events=contract.example["events"], report=report)
    harness.check("a scene with both fields passes the contract", report.ok, report.render_summary())
    entry = web_template_catalogue_service.render_catalogue().split("## `screen_recording`")[1].split("\n## `")[0]
    harness.check("the catalogue entry names the field", "film_sound" in entry, entry[:200])
    notes = web_template_catalogue_service.render_design_notes().split("## `screen_recording`")[1].split("\n## `")[0]
    harness.check("the design notes say what the field does to the music", "film_sound" in notes and "background music" in notes,
                  notes[:300])


def _make_film(path: Path,
               seconds: float,
               frequency: int) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=64x64:d={seconds}:r=10", "-f", "lavfi",
                    "-i", f"sine=frequency={frequency}:duration={seconds}:sample_rate=44100", "-c:v", "libx264", "-c:a", "aac",
                    "-shortest", str(path)], check=True, timeout=120)


def test_the_decoder_reads_the_second_a_segment_starts_at_and_a_film_with_no_sound_has_none():
    folder = Path(tempfile.mkdtemp())
    film = folder / "film.mp4"
    _make_film(path=film, seconds=3.0, frequency=1000)
    silent = folder / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1:r=10", "-c:v", "libx264",
                    str(silent)], check=True, timeout=120)
    samples = film_sound_service.decode_film_samples(film_file=film, start_s=1.0, seconds=1.5, rate=RATE)
    harness.check("1.5 s of sound at the asked rate", abs(len(samples) - 1.5 * RATE) < 0.05 * RATE, str(len(samples)))
    harness.check("it is the tone the film holds", _rms(samples) > 0.05, f"{_rms(samples):.4f}")
    harness.check("a film with an audio track says so", film_sound_service.has_audio_track(film_file=film) is True)
    harness.check("a film with none says so", film_sound_service.has_audio_track(film_file=silent) is False)


def test_a_film_whose_sound_has_gaps_keeps_each_sound_at_its_own_second_defect():
    # Defect: a game film records sound only while the game makes one, so its sound track has gaps; the reader joined
    # the pieces end to end, and the video's game sound fell silent a second into every play stretch.
    # Fix: the reader fills each gap with silence by the sound's own timestamps, so a stretch is as long as asked.
    folder = Path(tempfile.mkdtemp())
    film = folder / "gaps.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=6:r=10", "-f", "lavfi",
                    "-i", "sine=frequency=1000:duration=6:sample_rate=44100", "-af", "aselect='not(between(t,1,4))'",
                    "-c:v", "libx264", "-c:a", "aac", str(film)], check=True, timeout=120)
    samples = film_sound_service.decode_film_samples(film_file=film, start_s=0.5, seconds=5.0, rate=RATE)
    harness.check("5 s of sound, the gap included", abs(len(samples) - 5.0 * RATE) < 0.05 * RATE, str(len(samples)))
    gap_rms = _rms(samples[int(1.5 * RATE):int(3.0 * RATE)])
    harness.check("the film's silent seconds 2 to 3.5 stay silent", gap_rms < 0.01, f"{gap_rms:.4f}")
    tone_rms = _rms(samples[int(4.0 * RATE):int(4.8 * RATE)])
    harness.check("the tone after the gap sounds at film seconds 4.5 to 5.3", tone_rms > 0.05, f"{tone_rms:.4f}")


def test_the_music_fades_out_round_the_window_and_the_film_sound_is_laid_in_a_real_mix():
    folder = Path(tempfile.mkdtemp())
    seconds = 30                                              # the music's own fade out starts after every reading below
    rate = 24000
    voice = np.zeros(seconds * rate, dtype=np.float32)
    voice_file = folder / "voice.wav"
    soundfile.write(voice_file, voice + 1e-4, rate, subtype="PCM_16")
    track_file = folder / "music.wav"
    soundfile.write(track_file, (0.3 * np.sin(2 * np.pi * 440 * np.arange(seconds * rate) / rate)).astype(np.float32), rate)
    film = folder / "film.mp4"
    _make_film(path=film, seconds=6.0, frequency=1000)
    request = MusicMixRequest(narration_file=voice_file, track_file=track_file, seconds=float(seconds),
                              output_file=folder / "mix.wav", level_db=0.0, quiet_window_list=((5.0, 9.0),))
    mixed_file = music_bed_service.build_music_bed(request=request)
    mixed, mixed_rate = soundfile.read(mixed_file, dtype="float32")
    before = _rms(mixed[int(3.0 * mixed_rate):int(4.0 * mixed_rate)])
    inside = _rms(mixed[int(5.5 * mixed_rate):int(8.5 * mixed_rate)])
    after = _rms(mixed[int(10.5 * mixed_rate):int(11.5 * mixed_rate)])
    harness.check("the music is there before the window", before > 0.01, f"{before:.4f}")
    harness.check("it is gone inside the window", inside < 0.1 * before, f"{inside:.5f} against {before:.4f}")
    harness.check("and back after it", after > 0.5 * before, f"{after:.4f} against {before:.4f}")
    plan = FilmSoundPlanSpec(segment_list=film_sound_service.find_scene_segment_list(
        timeline=_build_timeline([{"animation": 1, "action": "play", "start": 0.0}], data={"src": str(film)}, seconds=4.0),
        scene_start_s=5.0, scene_seconds=4.0), quiet_window_list=((5.0, 9.0),))
    laid_file = film_sound_service.add_film_sound(mix_file=mixed_file, output_file=folder / "laid.wav", plan=plan,
                                                   voice_samples=voice, voice_rate=rate)
    laid, laid_rate = soundfile.read(laid_file, dtype="float32")
    film_part = _rms(laid[int(5.5 * laid_rate):int(8.5 * laid_rate)])
    harness.check("the film's sound is in the mix where the scene plays", film_part > 0.02, f"{film_part:.4f}")
    harness.check("and the mix keeps its length", abs(len(laid) - len(mixed)) <= 1, f"{len(laid)} against {len(mixed)}")


def _assemble_two_scenes(root: Path,
                         is_film_sound_on: bool) -> np.ndarray:
    """Make a video of a plain scene and a game scene under the library's music, and give me its sound at 24 kHz."""

    film = root / "game.mp4"
    _make_film(path=film, seconds=4.0, frequency=1000)
    scene_list = []
    for slug, seconds in (("s01-a", 3.0), ("s02-game", 4.0)):
        scene_dir = root / "05_scenes" / slug
        scene_dir.mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=320x180:r=30:d={seconds}", "-c:v",
                        "libx264", "-pix_fmt", "yuv420p", str(scene_dir / "video.mp4")], check=True, timeout=120)
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * (seconds - 0.01)), dtype=np.float32), 24000)
        scene_list.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                           "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.2, "text": f"Scene {slug}."}]})
    game_timeline = _build_timeline([{"animation": 1, "action": "play"}], data={"src": str(film), "film_sound": is_film_sound_on},
                                    seconds=4.0)
    game_timeline["animations"] = [{"index": 1, "start": 0.0, "end": 3.8}]
    (root / "05_scenes" / "s02-game" / "timeline.json").write_text(json.dumps(game_timeline), encoding="utf-8")
    (root / "04_direction.json").write_text(json.dumps({"music": "calm-ambient-pad-loop"}), encoding="utf-8")
    clip_list = [{"slug": scene["slug"], "path": str(root / "05_scenes" / scene["slug"] / "video.mp4")} for scene in scene_list]
    video_assembly_service.assemble_video(clip_list, {"language": "en", "voice": "kokoro", "scenes": scene_list}, root,
                                          root / "out.mp4", AssemblySettings(is_burning_captions=False))
    wav_file = root / "out.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(root / "out.mp4"), "-vn", "-ac", "1", "-ar", "24000", str(wav_file)],
                   check=True, timeout=120)

    return soundfile.read(wav_file, dtype="float32")[0]


def test_the_music_goes_out_with_the_last_picture_and_not_before_it_defect():
    # Defect: the music faded out over the 8 seconds before the last scene's end, so a video was silent under a second after its
    # last word while its last picture still stood: the end felt like a hard cut.
    # Fix: the music lasts until the picture is black, and the two go out together; its slow fade of 8 seconds stays.
    samples = _assemble_two_scenes(root=Path(tempfile.mkdtemp()), is_film_sound_on=False)
    scenes_end_s = 7.0
    video_end_s = scenes_end_s + video_assembly_service.ENDING_HOLD_S
    middle = _rms(samples[int(4.0 * 24000):int(5.0 * 24000)])
    held = _rms(samples[int(scenes_end_s * 24000):int((scenes_end_s + 0.6) * 24000)])
    closing = _rms(samples[int((video_end_s - 0.15) * 24000):int(video_end_s * 24000)])
    harness.check("the music is still heard while the last picture is held", held > 0.1 * middle, f"{held:.5f} against {middle:.5f}")
    harness.check("it is gone as the picture is black", closing < 0.05 * middle, f"{closing:.5f} against {middle:.5f}")
    harness.check("the sound is as long as the picture", abs(len(samples) / 24000 - video_end_s) < 0.1, f"{len(samples) / 24000:.2f}")


def _find_tone_share(samples: np.ndarray,
                     from_s: float,
                     to_s: float) -> float:
    """Give me the share of the window's sound energy that lies within 50 Hz of 1000 Hz."""

    window = samples[int(from_s * 24000):int(to_s * 24000)]
    spectrum = np.abs(np.fft.rfft(window * np.hanning(len(window)))) ** 2
    frequency = np.fft.rfftfreq(len(window), 1 / 24000)

    return float(spectrum[(frequency > 950) & (frequency < 1050)].sum() / spectrum.sum())


def test_the_full_video_plays_the_game_scenes_own_sound_and_not_the_music_while_it_lasts():
    with_film = _assemble_two_scenes(root=Path(tempfile.mkdtemp()), is_film_sound_on=True)
    without = _assemble_two_scenes(root=Path(tempfile.mkdtemp()), is_film_sound_on=False)
    share_with = _find_tone_share(samples=with_film, from_s=4.0, to_s=6.5)
    share_without = _find_tone_share(samples=without, from_s=4.0, to_s=6.5)
    harness.check("a game scene with film_sound is the recording's tone", share_with > 0.5, f"{share_with:.3f}")
    harness.check("the same scene without it is the music, not that tone", share_without < 0.1, f"{share_without:.3f}")
    # the video's one loudness pass sets the whole sound, so the music's level differs between the two videos; it is there in both
    music_with = _rms(with_film[int(1.0 * 24000):int(2.5 * 24000)])
    music_without = _rms(without[int(1.0 * 24000):int(2.5 * 24000)])
    harness.check("the scene before is the music in both videos", music_with > 0.001 and music_without > 0.001,
                  f"{music_with:.4f} against {music_without:.4f}")
