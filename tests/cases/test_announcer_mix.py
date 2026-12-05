"""The announcer mix: the spoken lines one after the other with the style's pauses, each sound laid on the moment its cue
names, the music ducked under the voice, the whole set to one loudness. The unit cases stand in for FFmpeg's pitch and loudness
steps; the integration case at the end runs them for real."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

from models.announcer_mix_result import AnnouncerMixResult
from models.announcer_spoken_line import AnnouncerSpokenLineSpec
from models.announcer_style_errors import AnnouncerOpeningRefused
from services import announcer_mix_service
from services import announcer_style_service
from services import loudness_service
from models.loudness_target_spec import LoudnessTargetSpec

STYLE_ID = "arena-model-showdown"
KIND_ORDER = ("hush", "rising", "louder", "corner", "name", "corner", "name")
MIX_RATE = announcer_mix_service.MIX_RATE
TOLERANCE_S = 0.01


def _build_line(kind: str,
                seconds: float = 1.0) -> AnnouncerSpokenLineSpec:
    return AnnouncerSpokenLineSpec(kind=kind, samples=model_server_fakes.build_tone(seconds=seconds),
                               sample_rate=model_server_fakes.SAMPLE_RATE)


def _mix_with_stand_ins(kind_list: tuple[str, ...]):
    """Mix the lines of `kind_list` with the pitch and loudness steps replaced by ones that need no FFmpeg."""

    saved_pitch, saved_loudness = announcer_mix_service.apply_pitch_and_tempo, announcer_mix_service.set_loudness
    announcer_mix_service.apply_pitch_and_tempo = lambda samples, rate, semitones, tempo: samples
    announcer_mix_service.set_loudness = lambda samples, rate, target_lufs, work_dir: (samples, None)
    try:
        return announcer_mix_service.build_opening_mix(style=announcer_style_service.load_style(STYLE_ID),
                                                 line_list=[_build_line(kind) for kind in kind_list], rate=MIX_RATE,
                                                 work_dir=Path(tempfile.mkdtemp()))
    finally:
        announcer_mix_service.apply_pitch_and_tempo, announcer_mix_service.set_loudness = saved_pitch, saved_loudness


def _find_placed(result, sound: str) -> list:
    return [placed for placed in result.sound_list if placed.sound == sound]


def test_the_lines_come_one_after_the_other_with_the_pause_of_their_kind_and_the_tail_after_the_last():
    style = announcer_style_service.load_style(STYLE_ID)
    result = _mix_with_stand_ins(KIND_ORDER)
    harness.check("the mix is the result carrier with a span for each of the 7 lines",
                  isinstance(result, AnnouncerMixResult) and len(result.line_span_list) == 7, str(type(result)))
    harness.check("the first line starts after the style's quiet",
                  abs(result.line_span_list[0][0] - style.first_line_at_s) < TOLERANCE_S, str(result.line_span_list[0]))
    for position in range(1, len(KIND_ORDER)):
        pause = announcer_style_service.find_kind(style, KIND_ORDER[position - 1]).pause_after_s
        gap = result.line_span_list[position][0] - result.line_span_list[position - 1][1]
        harness.check(f"line {position + 1} starts {pause} s after line {position} ends", abs(gap - pause) < TOLERANCE_S, f"{gap:.3f}")
    last_end = result.line_span_list[-1][1]
    harness.check("the opening lasts the last line's words plus the style's tail",
                  abs(result.total_seconds - (last_end + style.tail_after_last_line_s)) < TOLERANCE_S, str(result.total_seconds))
    harness.check("the samples are as long as the opening", abs(len(result.samples) / result.rate - result.total_seconds) < TOLERANCE_S,
                  str(len(result.samples)))
    harness.check("the sound is one channel", result.samples.ndim == 1, str(result.samples.shape))


def test_each_sound_lands_on_the_moment_its_cue_names():
    result = _mix_with_stand_ins(KIND_ORDER)
    span_list = result.line_span_list
    corner_start, first_name_start, second_name_start = span_list[3][0], span_list[4][0], span_list[6][0]
    voice_end = span_list[-1][1]
    slam = _find_placed(result, "announcer-slam")
    harness.check("the slam starts where the first name starts", len(slam) == 1 and abs(slam[0].starts_s - first_name_start) < TOLERANCE_S,
                  str(slam))
    roll = _find_placed(result, "announcer-drum-roll-rising")
    harness.check("the drum roll ENDS where the first name starts (its cue says align end)",
                  len(roll) == 1 and abs(roll[0].ends_s - first_name_start) < TOLERANCE_S, str(roll))
    bell = _find_placed(result, "announcer-ring-bell-one")
    harness.check("the first bell rings 0.6 s before the first corner call",
                  len(bell) == 1 and abs(bell[0].starts_s - (corner_start - 0.6)) < TOLERANCE_S, str(bell))
    deep = _find_placed(result, "announcer-slam-deep")
    harness.check("the deep slam starts where the second name starts",
                  len(deep) == 1 and abs(deep[0].starts_s - second_name_start) < TOLERANCE_S, str(deep))
    cymbal = _find_placed(result, "announcer-cymbal-crash")
    harness.check("a cymbal crashes on each of the two names",
                  [round(placed.starts_s, 2) for placed in cymbal] == [round(first_name_start, 2), round(second_name_start, 2)],
                  str(cymbal))
    closing = _find_placed(result, "announcer-ring-bell-three")
    harness.check("the closing bell rings 0.1 s after the last line ends",
                  len(closing) == 1 and abs(closing[0].starts_s - (voice_end + 0.1)) < TOLERANCE_S, str(closing))
    harness.check("no sound was left out when every line it names is there", result.skipped_cue_list == [], str(result.skipped_cue_list))


def test_a_cue_that_names_a_line_the_opening_does_not_have_is_left_out_and_listed():
    result = _mix_with_stand_ins(("hush", "name"))
    harness.check("the second name's deep slam is not laid", _find_placed(result, "announcer-slam-deep") == [], str(result.sound_list))
    harness.check("the first corner's bell is not laid", _find_placed(result, "announcer-ring-bell-one") == [], str(result.sound_list))
    harness.check("the slam of the one name is laid", len(_find_placed(result, "announcer-slam")) == 1, str(result.sound_list))
    harness.check("the left-out cues are listed by sound and moment",
                  "announcer-slam-deep at name#2.start" in result.skipped_cue_list
                  and "announcer-ring-bell-one at corner#1.start" in result.skipped_cue_list, str(result.skipped_cue_list))


def test_the_music_starts_on_the_first_name_and_fades_out_at_the_end_of_the_opening():
    result = _mix_with_stand_ins(KIND_ORDER)
    harness.check("the music is laid", result.music is not None and result.music.sound == "announcer-entrance-rock-96bpm", str(result.music))
    harness.check("the music starts where the first name starts", abs(result.music.starts_s - result.line_span_list[4][0]) < TOLERANCE_S,
                  str(result.music))
    harness.check("the music ends with the opening", abs(result.music.ends_s - result.total_seconds) < 0.05, str(result.music))
    without_name = _mix_with_stand_ins(("hush", "rising"))
    harness.check("an opening with no name has no music", without_name.music is None, str(without_name.music))


def test_the_music_is_pulled_down_while_the_voice_speaks_and_comes_back_after():
    rate = MIX_RATE
    voice = np.zeros(rate * 8, dtype=np.float32)
    voice[rate * 2:rate * 5] = 0.3 * np.sin(2 * np.pi * 220 * np.arange(rate * 3) / rate)
    gain = announcer_mix_service.build_duck_gain(voice_samples=voice, duck_db=-7.0, rate=rate)
    ducked = 10 ** (-7.0 / 20)
    harness.check("the music is at full level before the voice", abs(float(gain[rate])) > 0.999 and abs(float(gain[rate]) - 1.0) < 0.001,
                  str(gain[rate]))
    harness.check("the music is 7 dB down in the middle of the voice", abs(float(gain[int(rate * 4.5)]) - ducked) < 0.01,
                  f"{float(gain[int(rate * 4.5)]):.3f} against {ducked:.3f}")
    harness.check("the music is back near full level 3 s after the voice stopped", float(gain[int(rate * 8) - 1]) > 0.97,
                  str(gain[-1]))


def test_a_line_of_a_kind_the_style_does_not_have_is_refused_by_name():
    try:
        _mix_with_stand_ins(("hush", "whisper-shout"))
        harness.check("the unknown kind is refused", False, "it was mixed")
    except AnnouncerOpeningRefused as refused:
        harness.check("the unknown kind is refused and named", "whisper-shout" in str(refused), str(refused))


def test_the_real_pitch_and_loudness_steps_give_one_channel_at_the_rate_and_the_loudness_the_style_asks_for():
    style = announcer_style_service.load_style(STYLE_ID)
    rate = 22050
    with tempfile.TemporaryDirectory() as folder:
        result = announcer_mix_service.build_opening_mix(style=style, line_list=[_build_line(kind, seconds=0.6) for kind in KIND_ORDER],
                                                   rate=rate, work_dir=Path(folder))
        written = Path(folder) / "opening.wav"
        soundfile.write(written, result.samples, result.rate, subtype="PCM_16")
        report = subprocess.run(loudness_service.build_measure_command(
            input_file=written, target=LoudnessTargetSpec(target_lufs=style.loudness_lufs, true_peak_db=-2.0, rate=rate)),
            capture_output=True, text=True, timeout=120).stderr
    measured = loudness_service.read_measurement(report_text=report)
    harness.check("the mix is at the asked rate", result.rate == rate, str(result.rate))
    harness.check("the mix is one channel", result.samples.ndim == 1, str(result.samples.shape))
    harness.check("the mix is as loud as the style asks, within 1 LUFS", abs(measured.integrated_lufs - style.loudness_lufs) < 1.0,
                  f"{measured.integrated_lufs} against {style.loudness_lufs}")
    harness.check("no peak is above the true-peak limit", measured.true_peak_db <= -1.5, str(measured.true_peak_db))
    harness.check("the mix before it was set was measured", result.lufs_before is not None, str(result.lufs_before))
