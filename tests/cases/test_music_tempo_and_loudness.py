"""A music track's tempo and bar lines, the loop that joins on a bar line, and the one loudness of the finished sound.

The first group needs no FFmpeg. The ones that start it (the loop heard, the loudness set) are integration cases: the unit
run stops them and `--integration` runs them."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from models.bar_grid_result import BarGridResult
from models.bar_loop_spec import BarLoopSpec
from models.loudness_measurement_result import LoudnessMeasurementResult
from models.loudness_target_spec import LoudnessTargetSpec
from models.music_mix_request import MusicMixRequest
from services import loudness_service
from services import music_bed_service
from services import music_tempo_service

TAG_SCRIPT_FILE = config.PLAYBOOK_ROOT / "scripts" / "tag_music_tempo.py"
TARGET = LoudnessTargetSpec(target_lufs=-14.0, true_peak_db=-1.5, rate=48000)

# what FFmpeg's first loudness pass prints: its own lines, then the numbers as JSON
FIRST_PASS_REPORT = """[Parsed_loudnorm_0 @ 0x600001f1c000]
{
\t"input_i" : "-23.54",
\t"input_tp" : "-6.10",
\t"input_lra" : "5.20",
\t"input_thresh" : "-34.10",
\t"output_i" : "-14.60",
\t"output_tp" : "-1.50",
\t"output_lra" : "4.90",
\t"output_thresh" : "-24.70",
\t"normalization_type" : "dynamic",
\t"target_offset" : "0.60"
}
"""

SILENT_FIRST_PASS_REPORT = FIRST_PASS_REPORT.replace('"-23.54"', '"-inf"').replace('"-34.10"', '"-70.00"')


def _list_non_commercial_sounds(sound_list: list[dict]) -> list[str]:
    """Give me the id of every sound whose licence allows no commercial use."""

    return [sound["id"] for sound in sound_list
            if "-nc" in str(sound.get("licence")).lower() or "non-commercial" in str(sound.get("licence")).lower()]


def test_no_sound_of_the_library_has_a_non_commercial_licence_defect():
    # Defect: the library held music made with MusicGen small (CC BY-NC 4.0), and a public video went out with it; the owner:
    # "never use the music gen, use the other one in the next videos".
    # Fix: the track is out of the library, and no sound with such a licence can come back into it.
    old_track = {"id": "old-track", "licence": "made new for this project; MusicGen small's weights are CC BY-NC 4.0"}
    harness.check("the old track's licence is recognised", _list_non_commercial_sounds([old_track]) == ["old-track"], "")
    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    found_list = _list_non_commercial_sounds(sound_list)
    harness.check("no sound of the library has a non-commercial licence", len(sound_list) > 0 and found_list == [], str(found_list))


def _beats(count: int,
           gap: float = 0.5,
           first: float = 0.25) -> list[float]:
    return [first + gap * number for number in range(count)]


def _accents(count: int,
             every: int,
             first_beat: int) -> list[float]:
    """Beat accents where each `every`-th beat from `first_beat` marks a bar start three times harder than the rest."""

    return [3.0 if number % every == first_beat % every else 1.0 for number in range(count)]


def test_a_steady_four_beat_track_gives_its_tempo_and_the_bars_from_its_marked_beats():
    beats = _beats(count=40)
    grid = music_tempo_service.calculate_bar_grid(beat_seconds=beats, beat_accent_list=_accents(count=40, every=4,
                                                                                                first_beat=2))
    harness.check("120 beats a minute", grid.tempo_bpm == 120.0, str(grid.tempo_bpm))
    harness.check("four beats a bar", grid.beats_per_bar == 4, str(grid.beats_per_bar))
    harness.check("the bars start on every fourth beat from the marked one", grid.bar_seconds == beats[2::4],
                  str(grid.bar_seconds[:4]))


def test_a_waltz_feel_gives_three_beats_a_bar():
    grid = music_tempo_service.calculate_bar_grid(beat_seconds=_beats(count=42, gap=0.8),
                                                  beat_accent_list=_accents(count=42, every=3, first_beat=1))
    harness.check("three beats a bar", grid.beats_per_bar == 3, str(grid.beats_per_bar))
    harness.check("75 beats a minute", grid.tempo_bpm == 75.0, str(grid.tempo_bpm))
    harness.check("the first bar starts on the second beat", grid.bar_seconds[0] == 0.25 + 0.8, str(grid.bar_seconds[:2]))


def test_a_beat_the_tracker_missed_does_not_slow_the_tempo():
    beats = _beats(count=40)
    del beats[10]                                                # one beat missed: a gap of a whole second
    grid = music_tempo_service.calculate_bar_grid(beat_seconds=beats,
                                                  beat_accent_list=_accents(count=39, every=4, first_beat=0))
    harness.check("still 120 beats a minute", grid.tempo_bpm == 120.0, str(grid.tempo_bpm))


def test_a_track_with_too_few_beats_gets_no_grid():
    try:
        music_tempo_service.calculate_bar_grid(beat_seconds=_beats(count=5), beat_accent_list=[1.0] * 5)
        harness.check("five beats are refused", False, "a grid was given")
    except music_tempo_service.TooFewBeatsError as refused:
        harness.check("five beats are refused by name", "at least" in str(refused), str(refused))


def _load_tag_script():
    """Give me the script that tags the library's tracks, loaded as a module."""

    spec = importlib.util.spec_from_file_location("tag_music_tempo_under_test", TAG_SCRIPT_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def test_a_beat_at_the_very_start_of_a_track_keeps_one_chord_change_for_each_beat_defect():
    # Defect: a track whose first beat fell on its first instant was left untagged ("shapes (229,) (228,)"): nothing sounds
    # before that beat, so the list of chord changes came out one short of the list of beats.
    # Fix: such a beat gets a chord change of 0, and every later beat keeps its own.
    if not harness.has_model_packages("librosa"):
        return
    rate = 22050
    second_array = np.arange(rate * 4) / rate
    # the note changes once, at 2 s: from A (440 Hz) to E flat (622 Hz)
    samples = np.sin(2 * np.pi * np.where(second_array < 2, 440.0, 622.25) * second_array).astype(np.float32)
    tag_script = _load_tag_script()
    for first_beat, name in ((0.0, "at the start"), (0.5, "after the start")):
        beat_seconds = np.arange(first_beat, 4.0, 0.5)
        change_array = tag_script._calculate_chord_change_accent(samples=samples, rate=rate, beat_seconds=beat_seconds)
        harness.check(f"first beat {name}: one chord change for each beat", len(change_array) == len(beat_seconds),
                      f"{len(change_array)} for {len(beat_seconds)}")
        harness.check(f"first beat {name}: the change is found on the beat at 2 s",
                      beat_seconds[int(np.argmax(change_array))] == 2.0, str(change_array.round(2)))


def test_tags_are_written_into_the_index_keeping_its_shape():
    index_text = ('{\n  "about": "x",\n  "sounds": [\n'
                  '    {"id": "a", "file": "music/a.mp3", "kind": "music", "seconds": 10.5, "mood": "calm", "credit": null},\n'
                  '    {"id": "b", "file": "music/b.mp3", "kind": "music", "seconds": 9.0, "tempo_bpm": 1.0, '
                  '"beats_per_bar": 3, "bar_seconds": [0.0], "mood": "Gymnopédie", "credit": null},\n'
                  '\n'
                  '    {"id": "pop", "file": "effects/pop.mp3", "kind": "effect", "seconds": 0.6, "credit": null}\n'
                  '  ]\n}\n')
    grid = BarGridResult(tempo_bpm=100.0, beats_per_bar=4, bar_seconds=[0.5, 3.5])
    tagged_text = music_tempo_service.add_tags_to_index_text(index_text=index_text, grid_by_id={"a": grid, "b": grid})
    tagged = json.loads(tagged_text)["sounds"]
    harness.check("the index is still JSON with the same three sounds", [sound["id"] for sound in tagged] == ["a", "b", "pop"])
    harness.check("track a holds its tempo, bar length and bars",
                  (tagged[0]["tempo_bpm"], tagged[0]["beats_per_bar"], tagged[0]["bar_seconds"]) == (100.0, 4, [0.5, 3.5]),
                  str(tagged[0]))
    harness.check("the fields sit right after `seconds`", list(tagged[0])[3:7] == ["seconds", "tempo_bpm", "beats_per_bar",
                                                                                  "bar_seconds"], str(list(tagged[0])))
    harness.check("old tags of track b are replaced, not doubled", tagged[1]["bar_seconds"] == [0.5, 3.5]
                  and tagged_text.count('"tempo_bpm"') == 2, tagged_text)
    harness.check("an effect is left as it was", "pop" in tagged_text and '"id": "pop", "file": "effects/pop.mp3", '
                  '"kind": "effect", "seconds": 0.6, "credit": null}' in tagged_text)
    harness.check("the lines around the entries are as they were: the blank line, the commas, the accent",
                  "\n\n" in tagged_text and tagged_text.count("},\n") == 2 and "Gymnopédie" in tagged_text, tagged_text)


def test_the_library_index_keeps_one_entry_to_a_line_and_tags_only_music():
    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    tagged = [sound for sound in sound_list if "bar_seconds" in sound]
    harness.check("a good number of tracks carry a grid", len(tagged) >= 10, str(len(tagged)))
    harness.check("only music is tagged", all(sound["kind"] == "music" for sound in tagged))
    harness.check("every tagged track has its tempo and bar length too",
                  all(sound["tempo_bpm"] > 30 and sound["beats_per_bar"] in (3, 4) for sound in tagged))
    harness.check("every bar starts inside the track and the bars rise",
                  all(0 <= first < second <= sound["seconds"] for sound in tagged
                      for first, second in zip(sound["bar_seconds"], sound["bar_seconds"][1:])))


def test_a_loop_runs_from_the_first_bar_line_to_the_last_bar_line_that_leaves_room_for_the_crossfade():
    bars = [1.0 + 2.0 * number for number in range(10)]          # 1, 3 ... 19
    loop = music_tempo_service.calculate_bar_loop(bar_seconds=bars, track_seconds=20.0)
    harness.check("from bar 1 to the bar at 19 s", loop == BarLoopSpec(start_seconds=1.0, end_seconds=19.0,
                                                                        crossfade_seconds=music_tempo_service.BAR_LOOP_CROSSFADE_S),
                  str(loop))
    tight = music_tempo_service.calculate_bar_loop(bar_seconds=[*bars, 19.97], track_seconds=20.0)
    harness.check("a bar line closer to the track's end than the crossfade is not used", tight.end_seconds == 19.0, str(tight))


def test_a_track_whose_bars_are_few_or_cover_little_keeps_the_old_loop():
    harness.check("one bar line is no loop", music_tempo_service.calculate_bar_loop(bar_seconds=[1.0], track_seconds=20.0) is None)
    harness.check("no bar lines is no loop", music_tempo_service.calculate_bar_loop(bar_seconds=[], track_seconds=20.0) is None)
    harness.check("bars that stop in the first third of the track are not trusted",
                  music_tempo_service.calculate_bar_loop(bar_seconds=[1.0, 3.0, 5.0, 7.0], track_seconds=40.0) is None)
    harness.check("a track with no tags and an unknown id both give no loop",
                  music_bed_service.find_music_bar_loop("whoosh-short") is None
                  and music_bed_service.find_music_bar_loop("no-such-track") is None)


def test_a_tagged_library_track_gives_its_loop_from_the_index():
    loop = music_bed_service.find_music_bar_loop("cyberpunk-synthwave-loop")
    harness.check("the synthwave loop repeats on its bars", loop is not None and loop.end_seconds > loop.start_seconds
                  and loop.end_seconds <= 18.5, str(loop))


def _command_text(command: list[str]) -> str:
    return " ".join(command)


def test_a_mix_with_a_bar_loop_repeats_the_bars_and_a_mix_without_reads_the_track_round():
    loop = BarLoopSpec(start_seconds=1.0, end_seconds=17.0, crossfade_seconds=0.08)
    common = {"narration_file": Path("voice.wav"), "track_file": Path("track.mp3"), "output_file": Path("out.wav")}
    plain = _command_text(music_bed_service.build_music_mix_command(request=MusicMixRequest(seconds=50.0, **common)))
    harness.check("without a loop the track is read round and round", "-stream_loop -1" in plain and "acrossfade" not in plain,
                  plain)
    looped = _command_text(music_bed_service.build_music_mix_command(
        request=MusicMixRequest(seconds=50.0, bar_loop=loop, **common)))
    # 17.08 s played once, then 16 s a repeat: 4 copies reach 50 s (17.08 + 3 x 16 = 65.08 s), so 3 crossfades
    harness.check("with a loop the track is cut into 4 copies joined by 3 crossfades",
                  looped.count("acrossfade") == 3 and "asplit=4" in looped and "-stream_loop" not in looped, looped)
    harness.check("the first copy starts at the track's start, the repeats at its first bar line",
                  "[source0]atrim=start=0:end=17.080" in looped and "[source1]atrim=start=1.000:end=17.080" in looped, looped)
    short = _command_text(music_bed_service.build_music_mix_command(
        request=MusicMixRequest(seconds=15.0, bar_loop=loop, **common)))
    harness.check("a video that ends inside the first pass needs no loop", short == _command_text(
        music_bed_service.build_music_mix_command(request=MusicMixRequest(seconds=15.0, **common))), short)


def test_the_first_loudness_pass_reads_the_numbers_out_of_ffmpegs_report():
    measurement = loudness_service.read_measurement(report_text=FIRST_PASS_REPORT)
    harness.check("the five numbers are read",
                  measurement == LoudnessMeasurementResult(integrated_lufs=-23.54, true_peak_db=-6.1, range_lu=5.2,
                                                           threshold_lufs=-34.1, offset_db=0.6), str(measurement))
    silent = loudness_service.read_measurement(report_text=SILENT_FIRST_PASS_REPORT)
    harness.check("a silent sound reads as minus infinity", silent.integrated_lufs == float("-inf"), str(silent))


def test_the_two_loudness_passes_carry_the_target_the_limit_and_the_first_pass_numbers():
    measure = _command_text(loudness_service.build_measure_command(input_file=Path("in.wav"), target=TARGET))
    harness.check("the first pass writes nothing and prints JSON",
                  "-f null" in measure and "print_format=json" in measure and "I=-14.0:TP=-1.5" in measure, measure)
    measurement = loudness_service.read_measurement(report_text=FIRST_PASS_REPORT)
    apply = _command_text(loudness_service.build_apply_command(input_file=Path("in.wav"), output_file=Path("out.wav"),
                                                               measurement=measurement, target=TARGET))
    harness.check("the second pass sets one steady gain from the measured numbers",
                  all(part in apply for part in ("I=-14.0:TP=-1.5", "measured_I=-23.54", "measured_TP=-6.1",
                                                 "measured_LRA=5.2", "measured_thresh=-34.1", "offset=0.6",
                                                 "linear=true", "-ar 48000", "out.wav")), apply)


def test_the_loudness_step_measures_first_and_applies_second_and_leaves_a_silent_sound_alone():
    real_run = subprocess.run
    commands: list[list[str]] = []

    def fake_run(command, **options):
        commands.append(list(command))
        report = FIRST_PASS_REPORT if "-f" in command else ""
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr=report)

    subprocess.run = fake_run
    try:
        measured = loudness_service.normalise_loudness(input_file=Path("in.wav"), output_file=Path("out.wav"),
                                                       target=TARGET)
    finally:
        subprocess.run = real_run
    harness.check("two ffmpeg runs: the measuring one, then the one that writes the file",
                  len(commands) == 2 and "print_format=json" in _command_text(commands[0])
                  and "measured_I=-23.54" in _command_text(commands[1]), str(commands))
    harness.check("the first pass's loudness is handed back", measured.integrated_lufs == -23.54, str(measured))

    commands.clear()

    def fake_silent_run(command, **options):
        commands.append(list(command))
        report = SILENT_FIRST_PASS_REPORT if "-f" in command else ""
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr=report)

    subprocess.run = fake_silent_run
    try:
        loudness_service.normalise_loudness(input_file=Path("in.wav"), output_file=Path("out.wav"), target=TARGET)
    finally:
        subprocess.run = real_run
    harness.check("a silent sound is written with no loudness gain",
                  len(commands) == 2 and "loudnorm" not in _command_text(commands[1]), str(commands))


def test_the_loudness_target_is_a_setting_with_the_streaming_level_as_its_default():
    video = config.settings.video
    harness.check("on, at -14 LUFS with a true peak of -1.5 dB",
                  (video.normalise_loudness, video.loudness_target_lufs, video.loudness_true_peak_db) == (True, -14.0, -1.5),
                  str(video))


# ---- integration cases: real FFmpeg ------------------------------------------------------------------------------------

def _find_loud_times(samples: np.ndarray,
                     rate: int,
                     start: float,
                     end: float) -> list[float]:
    """The seconds at which a loud click starts between `start` and `end`."""

    level = np.abs(samples[int(start * rate):int(end * rate)])
    hit_array = np.where(level > 0.8 * level.max())[0]
    seconds = []
    last = -10 * rate
    for hit in hit_array:
        if hit - last > 0.05 * rate:
            seconds.append(start + hit / rate)
        last = hit

    return seconds


def test_music_repeats_on_a_bar_line_so_every_bar_keeps_its_place_across_the_joins():
    rate = 24000
    folder = Path(tempfile.mkdtemp())
    # a 20 s track of clicks every half second, a loud one on each bar line (every 2 s, the first at 1 s) and one early
    # click at 0.25 s that only the first pass holds
    track = np.zeros(rate * 20, dtype=np.float32)
    bars = [1.0 + 2.0 * number for number in range(9)]
    for second in np.arange(0.0, 20.0, 0.5):
        track[int(second * rate):int(second * rate) + 48] = 0.9 if second in bars else 0.3
    soundfile.write(folder / "track.wav", track, rate)
    soundfile.write(folder / "voice.wav", np.zeros(rate * 60, dtype=np.float32), rate)
    loop = music_tempo_service.calculate_bar_loop(bar_seconds=bars, track_seconds=20.0)
    music_bed_service.build_music_bed(request=MusicMixRequest(
        narration_file=folder / "voice.wav", track_file=folder / "track.wav", seconds=50.0,
        output_file=folder / "mixed.wav", level_db=0, bar_loop=loop))
    mixed, mixed_rate = soundfile.read(folder / "mixed.wav", dtype="float32")
    harness.check("as long as the video", abs(len(mixed) / mixed_rate - 50.0) < 0.05, f"{len(mixed) / mixed_rate:.2f} s")
    gaps = np.diff(_find_loud_times(samples=mixed, rate=mixed_rate, start=5.0, end=45.0))
    harness.check("the bar lines stay 2 s apart across the joins at 17 s and 33 s",
                  len(gaps) >= 18 and bool(np.all(np.abs(gaps - 2.0) < 0.02)), str(np.round(gaps, 3)))


def test_the_loudness_step_brings_a_quiet_sound_to_the_target_under_the_peak_limit():
    rate = 24000
    folder = Path(tempfile.mkdtemp())
    noise = np.random.default_rng(3).normal(0, 0.02, rate * 12).astype(np.float32)        # about -34 dBFS: quiet
    soundfile.write(folder / "quiet.wav", noise, rate)
    before = loudness_service.normalise_loudness(input_file=folder / "quiet.wav", output_file=folder / "loud.wav",
                                                 target=TARGET)
    after = loudness_service.read_measurement(report_text=subprocess.run(
        loudness_service.build_measure_command(input_file=folder / "loud.wav", target=TARGET),
        capture_output=True, text=True, check=True).stderr)
    harness.check("it was quiet", before.integrated_lufs < -30, str(before))
    harness.check("it is now -14 LUFS, within 1 LU", abs(after.integrated_lufs + 14.0) < 1.0, str(after))
    harness.check("its true peak is not above -1.5 dB", after.true_peak_db <= -1.5 + 0.2, str(after))
    harness.check("it is written at 48 kHz", soundfile.info(folder / "loud.wav").samplerate == 48000)


def test_the_loudness_step_writes_a_silent_sound_unchanged():
    folder = Path(tempfile.mkdtemp())
    soundfile.write(folder / "silent.wav", np.zeros(24000 * 3, dtype=np.float32), 24000)
    measured = loudness_service.normalise_loudness(input_file=folder / "silent.wav", output_file=folder / "out.wav",
                                                   target=TARGET)
    samples, rate = soundfile.read(folder / "out.wav", dtype="float32")
    harness.check("silence is measured as silence", measured.integrated_lufs < loudness_service.SILENCE_LUFS, str(measured))
    harness.check("three seconds of silence come out", rate == 48000 and abs(len(samples) / rate - 3.0) < 0.05
                  and float(np.abs(samples).max()) == 0.0, f"{len(samples) / rate:.2f} s")
