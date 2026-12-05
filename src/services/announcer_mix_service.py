"""Mix an announcer opening: the spoken lines one after the other, each shaped by its kind's numbers (pitch, speed, loudness,
compression, hall and echo), the style's sound cues laid on the moments they name, the music ducked under the voice, and the
whole set to one loudness.

A moment of a cue is `start`, `end` (where the last line's words end), or `<kind>#<number>.start` / `<kind>#<number>.end`:
the line of that kind counted from 1 among the lines of its kind, so an opening with any number of lines is laid by the same
style. A cue whose line the opening does not have is left out and listed. A sound whose `align` is `end` is laid so that its
END lands on the moment, which puts a rising crowd or a drum roll's peak on the name."""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from scipy import signal as scipy_signal

from models.announcer_mix_result import AnnouncerMixResult
from models.announcer_mix_result import AnnouncerPlacedSoundSpec
from models.announcer_spoken_line import AnnouncerSpokenLineSpec
from models.announcer_style import AnnouncerShapeSpec
from models.announcer_style import AnnouncerSoundCueSpec
from models.announcer_style import AnnouncerStyleSpec
from models.loudness_target_spec import LoudnessTargetSpec
from services import announcer_style_service
from services import loudness_service

MIX_RATE = 44100                                              # the rate the mix is made at; the finished sound is brought to the scene's
SILENCE_DB = -42.0                                            # quieter than this at the edges of a spoken line is cut away
EDGE_MARGIN_S = 0.03                                          # kept at each edge of a spoken line when its silence is cut
HALL_SECONDS = 2.4
HALL_SEED = 7                                                 # the same hall every time, so a kept opening can be made again
LOW_CUT_HZ = 75                                               # rumble taken out of every line
COMPRESS_RELEASE_S = 0.12
TRUE_PEAK_DB = -2.0                                           # the opening's peaks stay this far under full scale; the video's own loudness pass follows
FFMPEG_TIMEOUT_S = 120
FADE_IN_S, FADE_OUT_S = 0.01, 0.05                            # the opening's own edges, so it starts and ends with no click
DUCK_SPEECH_LEVEL = 0.01                                      # the voice counts as speaking above this level
DUCK_SPEECH_SMOOTH_S = 0.02
DUCK_RELEASE_S = 0.4                                          # the music eases back this long after the voice stops


def _convert_db_to_gain(decibel: float) -> float:
    return 10.0 ** (decibel / 20.0)


def _to_rate(samples: np.ndarray,
             from_rate: int,
             to_rate: int) -> np.ndarray:
    if from_rate == to_rate or not len(samples):
        return samples.astype(np.float32)
    common = math.gcd(from_rate, to_rate)

    return scipy_signal.resample_poly(samples, to_rate // common, from_rate // common).astype(np.float32)


def _build_envelope(sample_count: int,
                    attack_s: float,
                    release_s: float,
                    rate: int) -> np.ndarray:
    """Give me a curve that rises in `attack_s`, holds, and falls in the last `release_s`."""

    envelope = np.ones(sample_count, dtype=np.float32)
    attack_count, release_count = min(int(attack_s * rate), sample_count), min(int(release_s * rate), sample_count)
    if attack_count > 0:
        envelope[:attack_count] = np.linspace(0.0, 1.0, attack_count)
    if release_count > 0:
        envelope[sample_count - release_count:] *= np.linspace(1.0, 0.0, release_count)

    return envelope


def _add_signal(track: np.ndarray,
                  signal: np.ndarray,
                  start_s: float) -> None:
    """Add `signal` into `track` from `start_s`, cut off where the track ends."""

    start = int(start_s * MIX_RATE)
    if start >= len(track):
        return
    end = min(len(track), start + len(signal))
    track[start:end] += signal[:end - start]


def _trim_silence(samples: np.ndarray) -> np.ndarray:
    """Give me the line without the quiet stretch before its first word and after its last, keeping 30 ms."""

    loud_index = np.flatnonzero(np.abs(samples) > _convert_db_to_gain(SILENCE_DB))
    if len(loud_index) == 0:
        return samples
    margin = int(EDGE_MARGIN_S * MIX_RATE)

    return samples[max(0, int(loud_index[0]) - margin):min(len(samples), int(loud_index[-1]) + margin)]


def _build_tempo_chain(tempo: float) -> str:
    """Give me FFmpeg's filter text for a speed change; one filter reaches only 0.5 to 2, so a bigger change is chained."""

    if tempo <= 0:
        raise ValueError(f"a speed change must be above 0, not {tempo}")
    factor_list, remaining = [], tempo
    while remaining < 0.5:
        factor_list.append(0.5)
        remaining /= 0.5
    while remaining > 2.0:
        factor_list.append(2.0)
        remaining /= 2.0
    factor_list.append(remaining)

    return ",".join(f"atempo={factor:.5f}" for factor in factor_list)


def apply_pitch_and_tempo(samples: np.ndarray,
                           rate: int,
                           semitones: float,
                           tempo: float) -> np.ndarray:
    """Give me the voice raised by `semitones` and sped up by `tempo` (1 is the same speed), through FFmpeg; the same samples
    when both are unchanged."""

    if semitones == 0.0 and tempo == 1.0:
        return samples
    ratio = 2.0 ** (semitones / 12.0)
    filter_text = f"asetrate={rate * ratio:.3f},aresample={rate},{_build_tempo_chain(tempo=tempo / ratio)}"
    with tempfile.TemporaryDirectory() as folder:
        source, changed = Path(folder) / "in.wav", Path(folder) / "out.wav"
        soundfile.write(source, samples, rate, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(source), "-af", filter_text, str(changed)],
                       check=True, timeout=FFMPEG_TIMEOUT_S)
        shifted, _ = soundfile.read(changed, dtype="float32")

    return shifted


def _filter_low_cut(samples: np.ndarray) -> np.ndarray:
    filter_sos = scipy_signal.butter(N=4, Wn=LOW_CUT_HZ, btype="highpass", fs=MIX_RATE, output="sos")

    return scipy_signal.sosfilt(filter_sos, samples).astype(np.float32)


def _apply_compression(samples: np.ndarray,
              threshold_db: float,
              ratio: float) -> np.ndarray:
    """Give me the sound with everything above `threshold_db` pulled down by `ratio`, so loud and quiet words come closer."""

    smoothing = np.exp(-1.0 / (COMPRESS_RELEASE_S * MIX_RATE))
    level = scipy_signal.lfilter([1.0 - smoothing], [1.0, -smoothing], np.abs(samples))
    level_db = 20.0 * np.log10(np.maximum(level, 1e-6))
    reduction_db = np.maximum(level_db - threshold_db, 0.0) * (1.0 - 1.0 / ratio)

    return (samples * 10.0 ** (-reduction_db / 20.0)).astype(np.float32)


def _build_hall_impulse() -> np.ndarray:
    """Give me the echo pattern of a big hall: a short gap, then noise that fades and gets darker."""

    sample_count = int(HALL_SECONDS * MIX_RATE)
    noise = np.random.default_rng(HALL_SEED).uniform(-1.0, 1.0, sample_count).astype(np.float32)
    clock = np.arange(sample_count) / MIX_RATE
    low_sos = scipy_signal.butter(N=4, Wn=2600, btype="lowpass", fs=MIX_RATE, output="sos")
    dark = scipy_signal.sosfilt(low_sos, noise) * 0.6 + noise * 0.4 * np.exp(-clock * 9.0)
    impulse = dark * np.exp(-clock * (6.9 / HALL_SECONDS))    # 6.9 = 60 dB down at the hall's length
    impulse[:int(0.012 * MIX_RATE)] = 0.0                     # 12 ms before the first reflection

    return (impulse / np.sqrt((impulse ** 2).sum())).astype(np.float32)


def _apply_echo(samples: np.ndarray,
                delay_s: float,
                feedback: float,
                repeat_count: int,
                level: float) -> np.ndarray:
    """Give me the sound with `repeat_count` repeats, each `delay_s` later and `feedback` times as loud as the one before."""

    delay = int(delay_s * MIX_RATE)
    echoed = np.zeros(len(samples) + delay * repeat_count, dtype=np.float32)
    echoed[:len(samples)] = samples
    for repeat_index in range(1, repeat_count + 1):
        echoed[delay * repeat_index:delay * repeat_index + len(samples)] += samples * (level * feedback ** (repeat_index - 1))

    return echoed


def _apply_hall(samples: np.ndarray,
                impulse: np.ndarray,
                wet: float) -> np.ndarray:
    """Give me the sound with the hall behind it, `wet` times as loud as the hall's own echo; the tail is kept."""

    echo = scipy_signal.fftconvolve(samples, impulse)[:len(samples) + len(impulse) - 1]
    dry = np.zeros(len(echo), dtype=np.float32)
    dry[:len(samples)] = samples

    return (dry + echo * wet).astype(np.float32)


def _build_shaped_line(samples: np.ndarray,
                shape: AnnouncerShapeSpec) -> np.ndarray:
    """Give me the line shaped by its kind's numbers: pitch and speed, rumble out, compression, loudness. The echo and the hall
    come after, so the line's own end is known without them."""

    shaped = apply_pitch_and_tempo(samples=_trim_silence(samples), rate=MIX_RATE, semitones=shape.pitch_semitones, tempo=shape.tempo)
    shaped = _filter_low_cut(shaped)
    if shape.compress is not None:
        shaped = _apply_compression(samples=shaped, threshold_db=shape.compress.threshold_db, ratio=shape.compress.ratio)

    return (shaped * _convert_db_to_gain(shape.gain_db)).astype(np.float32)


def _add_echo_and_hall(samples: np.ndarray,
                       shape: AnnouncerShapeSpec,
                       impulse: np.ndarray) -> np.ndarray:
    if shape.echo is not None:
        samples = _apply_echo(samples=samples, delay_s=shape.echo.delay_s, feedback=shape.echo.feedback,
                              repeat_count=shape.echo.repeats, level=shape.echo.level)
    if shape.reverb_wet > 0.0:
        samples = _apply_hall(samples=samples, impulse=impulse, wet=shape.reverb_wet)

    return samples


def build_duck_gain(voice_samples: np.ndarray,
                    duck_db: float,
                    rate: int) -> np.ndarray:
    """Give me a curve for the music: 1 while nobody speaks, `duck_db` lower while the voice speaks, easing back in 0.4 s."""

    speech_smooth = np.exp(-1.0 / (DUCK_SPEECH_SMOOTH_S * rate))
    is_speaking = scipy_signal.lfilter([1.0 - speech_smooth], [1.0, -speech_smooth], np.abs(voice_samples)) > DUCK_SPEECH_LEVEL
    release_smooth = np.exp(-1.0 / (DUCK_RELEASE_S * rate))
    held = scipy_signal.lfilter([1.0 - release_smooth], [1.0, -release_smooth], is_speaking.astype(np.float64))

    return (10.0 ** (duck_db * np.clip(held * 1.6, 0.0, 1.0) / 20.0)).astype(np.float32)


def _read_sound(sound_id: str) -> np.ndarray:
    """Give me the library's announcer sound as one channel at the mix's rate."""

    data, file_rate = soundfile.read(announcer_style_service.find_sound_file(sound_id=sound_id), dtype="float32", always_2d=True)

    return _to_rate(samples=data.mean(axis=1), from_rate=int(file_rate), to_rate=MIX_RATE)


def _find_moment_s(moment: str,
                   moment_dict: dict[str, tuple[float, float]],
                   voice_end_s: float) -> float | None:
    """Give me the second a cue's moment names, or None when the opening has no line it names."""

    if moment == "start":
        return 0.0
    if moment == "end":
        return voice_end_s
    line_key, _, edge = moment.rpartition(".")
    if line_key not in moment_dict or edge not in ("start", "end"):
        return None

    return moment_dict[line_key][0 if edge == "start" else 1]


def _build_cue_sound(cue: AnnouncerSoundCueSpec) -> np.ndarray:
    sound = _read_sound(sound_id=cue.sound)
    if cue.length_s is not None:
        sound = sound[:int(cue.length_s * MIX_RATE)]
    envelope = _build_envelope(sample_count=len(sound), attack_s=cue.fade_in_s, release_s=cue.fade_out_s, rate=MIX_RATE)

    return (sound * _convert_db_to_gain(cue.gain_db) * envelope).astype(np.float32)


def set_loudness(samples: np.ndarray,
                 rate: int,
                 target_lufs: float,
                 work_dir: Path) -> tuple[np.ndarray, float | None]:
    """Give me the mix (at the mix's rate) brought to `target_lufs` overall at `rate`, with no peak above the opening's true-peak
    limit, and the loudness it had before; None for a silent mix. The program's own loudness step does it, in `work_dir`."""

    work_dir.mkdir(parents=True, exist_ok=True)
    source, loud = work_dir / "opening-mix.wav", work_dir / "opening-loud.wav"
    soundfile.write(source, samples, MIX_RATE, subtype="FLOAT")      # float, so a mix above full scale is not cut before it is set
    measured = loudness_service.normalise_loudness(input_file=source, output_file=loud,
                                                   target=LoudnessTargetSpec(target_lufs=target_lufs, true_peak_db=TRUE_PEAK_DB,
                                                                             rate=rate))
    finished, _ = soundfile.read(loud, dtype="float32")
    is_silent = measured.integrated_lufs < loudness_service.SILENCE_LUFS

    return finished, None if is_silent else measured.integrated_lufs


def build_opening_mix(style: AnnouncerStyleSpec,
                line_list: list[AnnouncerSpokenLineSpec],
                rate: int,
                work_dir: Path) -> AnnouncerMixResult:
    """Give me the finished opening of `line_list` (each spoken as one of the style's kinds) at `rate`: the voice shaped and
    placed with the kinds' pauses, the style's sounds and music laid, the whole at the style's loudness. A kind the style does
    not have is refused by name."""

    kind_list = [announcer_style_service.find_kind(style=style, kind=line.kind) for line in line_list]

    # 1. the voice: each line shaped, then placed after the one before it plus its kind's pause
    impulse = _build_hall_impulse()
    placed_line_list, moment_dict, span_list = [], {}, []
    count_by_kind: dict[str, int] = {}
    cursor_s = style.first_line_at_s
    for line, kind in zip(line_list, kind_list):
        raw = _to_rate(samples=line.samples, from_rate=line.sample_rate, to_rate=MIX_RATE)
        dry = _build_shaped_line(samples=raw, shape=kind.shape)
        end_s = cursor_s + len(dry) / MIX_RATE                    # the end of the words, before any echo or hall tail
        placed_line_list.append((cursor_s, _add_echo_and_hall(samples=dry, shape=kind.shape, impulse=impulse)))
        count_by_kind[kind.id] = count_by_kind.get(kind.id, 0) + 1
        moment_dict[f"{kind.id}#{count_by_kind[kind.id]}"] = (cursor_s, end_s)
        span_list.append((cursor_s, end_s))
        cursor_s = end_s + kind.pause_after_s
    end_list = [end for _, end in span_list]
    voice_end_s = max(end_list) if end_list else style.first_line_at_s
    total_s = voice_end_s + style.tail_after_last_line_s
    total_samples = int(total_s * MIX_RATE)
    voice = np.zeros(total_samples, dtype=np.float32)
    for start_s, shaped in placed_line_list:
        _add_signal(track=voice, signal=shaped, start_s=start_s)

    # 2. the sound cues, on the moments they name
    effects = np.zeros(total_samples, dtype=np.float32)
    sound_list, skipped_cue_list = [], []
    for cue in style.sounds:
        moment_s = _find_moment_s(moment=cue.at, moment_dict=moment_dict, voice_end_s=voice_end_s)
        if moment_s is None:
            skipped_cue_list.append(f"{cue.sound} at {cue.at}")
            continue
        sound = _build_cue_sound(cue=cue)
        start_s = moment_s + cue.offset_s
        start_s = max(start_s - len(sound) / MIX_RATE if cue.align == "end" else start_s, 0.0)
        _add_signal(track=effects, signal=sound, start_s=start_s)
        sound_list.append(AnnouncerPlacedSoundSpec(sound=cue.sound, starts_s=round(start_s, 3),
                                               ends_s=round(start_s + len(sound) / MIX_RATE, 3), gain_db=cue.gain_db))

    # 3. the music, ducked under the voice
    music_track, music = np.zeros(total_samples, dtype=np.float32), None
    for cue in style.music:
        moment_s = _find_moment_s(moment=cue.at, moment_dict=moment_dict, voice_end_s=voice_end_s)
        if moment_s is None:
            skipped_cue_list.append(f"{cue.sound} at {cue.at}")
            continue
        start_s = max(moment_s + cue.offset_s, 0.0)
        track = _read_sound(sound_id=cue.sound)[:max(0, int((total_s - start_s) * MIX_RATE))]
        track = track * _convert_db_to_gain(cue.gain_db) * _build_envelope(sample_count=len(track), attack_s=0.0,
                                                                            release_s=cue.fade_out_s, rate=MIX_RATE)
        ducked = np.zeros(total_samples, dtype=np.float32)
        _add_signal(track=ducked, signal=track.astype(np.float32), start_s=start_s)
        music_track += ducked * build_duck_gain(voice_samples=voice, duck_db=cue.duck_db, rate=MIX_RATE)
        music = AnnouncerPlacedSoundSpec(sound=cue.sound, starts_s=round(start_s, 3), ends_s=round(start_s + len(track) / MIX_RATE, 3),
                                     gain_db=cue.gain_db)

    # 4. one sound, set to the style's loudness at the scene's rate, with soft edges
    finished, lufs_before = set_loudness(samples=voice + effects + music_track, rate=rate, target_lufs=style.loudness_lufs,
                                         work_dir=work_dir)
    finished = finished * _build_envelope(sample_count=len(finished), attack_s=FADE_IN_S, release_s=FADE_OUT_S, rate=rate)

    rounded_span_list = [(round(start, 3), round(end, 3)) for start, end in span_list]

    return AnnouncerMixResult(samples=finished.astype(np.float32), rate=rate, total_seconds=round(total_s, 3),
                              line_span_list=rounded_span_list, sound_list=sound_list, music=music, skipped_cue_list=skipped_cue_list, lufs_before=lufs_before)
