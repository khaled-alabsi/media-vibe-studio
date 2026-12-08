"""Pick the part of a long recording of one person's voice that a voice-copying model does best with, and make it a one-channel
sample at one loudness.

The recording is cut into 20 ms pieces. A piece holds speech when it is louder than a level between the recording's quiet
parts and its loud parts and a pitch can be heard in it, so a game's explosions and music, which are loud but have no pitch, are
left out. Speech pieces close together make a stretch. The sample is the cleanest stretch long enough to fill the wanted length
(cut where the speaker pauses), or, when no stretch is long enough, the cleanest stretches joined one after the other."""

from __future__ import annotations

import io
import math
from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

from models.speech_stretch_spec import SpeechStretchSpec
from models.voice_sample_errors import VoiceSampleError
from models.voice_sample_result import VoiceSampleResult

# How long a sample the models do best with, from the models' own code and notes:
#   Chatterbox reads the first 10 s of a reference clip (its speaker-voice window, `DEC_COND_LEN = 10 * S3GEN_SR` in
#     chatterbox/tts.py; its speaker encoder reads the first 6 s), so more than 10 s is never heard;
#   VelvetVoice asks for at least 3 s ("use at minimum a 3 second audio file", its README) and keeps at most 30 s of a clip
#     (`audio[: 30 * rate]` in velvet_tts/_audio.py);
#   ZONOS3-Mini takes up to 900 frames, 60 s, of a reference (`reference_max_frames` in its generation registry, docs/guide.md).
TARGET_SECONDS = 10.0                                         # fills Chatterbox's whole window, well over Velvet's least, far under every most
MIN_SECONDS = 3.0                                             # less speech than this is refused: VelvetVoice's least
MAX_SECONDS = 30.0                                            # a longer wish stops here: the most VelvetVoice keeps
TARGET_RMS_DB = -20.0                                         # the loudness every sample is brought to, in dB below full scale
PEAK_LIMIT = 0.95                                             # the loudest sample after the gain, so nothing clips

FRAME_S = 0.02                                                # the length of a piece
FLOOR_PERCENTILE = 10                                         # the recording's quiet parts: the level 10% of its pieces are under
TOP_PERCENTILE = 95                                           # its loud parts: the level 95% of its pieces are under
THRESHOLD_SHARE = 0.3                                         # a piece holds speech above this share of the way from the quiet parts to the loud parts
MIN_SPREAD_DB = 12.0                                          # a recording whose loud parts are not this far over its quiet parts holds no speech
MAX_GAP_S = 0.6                                               # a pause inside a stretch can be this long (the breath between two sentences)
MIN_STRETCH_S = 0.5                                           # a shorter run of speech is a click or a cough
PAD_S = 0.1                                                   # the quiet taken on each side of a stretch that is joined to others
FADE_S = 0.01                                                 # the fade at each end of a joined stretch, so a join does not click
SNAP_S = 0.15                                                 # a cut moves this far to land on the quietest piece
SEARCH_STEP_S = 0.1                                           # a long stretch is searched for its best window at this step
CONTINUITY_BONUS_DB = 6.0                                    # one unbroken stretch beats joined stretches unless they are this much cleaner

PITCH_RATE = 16000                                            # the rate a piece is listened to for a pitch
PITCH_WINDOW_S = 0.04
LOWEST_PITCH_HZ = 60
HIGHEST_PITCH_HZ = 400
PITCH_SHARE = 0.45                                            # a piece has a pitch when its sound repeats at least this much (1 is a pure tone)
MIN_PITCH_SHARE = 0.3                                         # a stretch with a pitch in fewer pieces than this share is not a voice
SNR_LIMIT_DB = 40.0
CLIP_LEVEL = 0.98                                             # a sample this close to full scale is clipped
MAX_CLIP_SHARE = 0.001
CLIP_PENALTY_DB = 60.0

NO_SPEECH_MESSAGE = ("There is no speech in {name}: it is quiet all the way through, or its loud parts have no voice in them "
                     "(noise, music)")
TOO_LITTLE_MESSAGE = ("{name} holds only {found:.1f} seconds of speech, and a voice copy needs at least {least:.0f} "
                      "seconds: record a longer stretch of the voice")


def _build_mono_mix(samples: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Give me the recording as one channel, and each sample's loudest channel (to find clipping)."""

    if samples.ndim == 1:
        return samples.astype(np.float32), np.abs(samples)

    return samples.mean(axis=1).astype(np.float32), np.abs(samples).max(axis=1)


def _find_level_db_array(mono: np.ndarray,
                         frame: int) -> np.ndarray:
    """Give me how loud each piece is, in dB below full scale."""

    frame_count = len(mono) // frame
    piece_array = mono[:frame_count * frame].reshape(frame_count, frame).astype(np.float64)

    return 20 * np.log10(np.sqrt((piece_array ** 2).mean(axis=1)) + 1e-9)


def _find_clip_share_array(peak_array: np.ndarray,
                           frame: int,
                           frame_count: int) -> np.ndarray:
    """Give me, for each piece, the share of its samples that are clipped (at full scale)."""

    return (peak_array[:frame_count * frame] >= CLIP_LEVEL).reshape(frame_count, frame).mean(axis=1)


def _find_pitch_share_array(mono: np.ndarray,
                            sample_rate: int,
                            frame_count: int) -> np.ndarray:
    """Give me, for each piece, how much its sound repeats at a pitch a voice has (1 for a pure tone, near 0.1 for noise)."""

    common = math.gcd(PITCH_RATE, sample_rate)
    listened = scipy.signal.resample_poly(mono, PITCH_RATE // common, sample_rate // common).astype(np.float64)
    step = int(FRAME_S * PITCH_RATE)
    window = int(PITCH_WINDOW_S * PITCH_RATE)
    listened = np.concatenate([listened, np.zeros(frame_count * step + window - len(listened) + 1)])
    window_array = np.lib.stride_tricks.sliding_window_view(listened, window)[::step][:frame_count]
    window_array = window_array - window_array.mean(axis=1, keepdims=True)
    spectrum_array = np.fft.rfft(window_array, n=2 * window, axis=1)
    repeat_array = np.fft.irfft(np.abs(spectrum_array) ** 2, n=2 * window, axis=1)
    lag_array = np.arange(PITCH_RATE // HIGHEST_PITCH_HZ, PITCH_RATE // LOWEST_PITCH_HZ + 1)
    overlap_array = (window - lag_array) / window                  # fewer samples overlap at a long lag, so its sum is smaller
    share_array = repeat_array[:, lag_array] / (repeat_array[:, :1] * overlap_array + 1e-12)

    return share_array.max(axis=1)


def _find_runs(is_speech_array: np.ndarray,
               max_gap_frames: int,
               min_length_frames: int) -> list[tuple[int, int]]:
    """Give me each run of true pieces as (first, one past last), runs closer than `max_gap_frames` joined, runs shorter than
    `min_length_frames` dropped."""

    padded = np.concatenate([[False], is_speech_array, [False]]).astype(np.int8)
    change_array = np.flatnonzero(np.diff(padded))
    run_list: list[tuple[int, int]] = []
    for start, end in zip(change_array[::2], change_array[1::2]):
        if run_list and start - run_list[-1][1] <= max_gap_frames:
            run_list[-1] = (run_list[-1][0], int(end))
        else:
            run_list.append((int(start), int(end)))

    return [(start, end) for start, end in run_list if end - start >= min_length_frames]


def _find_quality_db(start: int,
                     end: int,
                     level_db_array: np.ndarray,
                     clip_share_array: np.ndarray) -> float:
    """Give me how clean the pieces from `start` to `end` are: how far their loud parts stand above their quiet parts (a
    quiet room between the words), 60 dB less when they are clipped."""

    level_slice = level_db_array[start:end]
    spread_db = min(float(np.percentile(level_slice, 90) - np.percentile(level_slice, 10)), SNR_LIMIT_DB)
    is_clipped = float(clip_share_array[start:end].mean()) > MAX_CLIP_SHARE

    return spread_db - (CLIP_PENALTY_DB if is_clipped else 0.0)


def _measure_stretch(start: int,
                     end: int,
                     level_db_array: np.ndarray,
                     clip_share_array: np.ndarray,
                     pitch_share_array: np.ndarray) -> SpeechStretchSpec | None:
    """Give me the stretch with its cleanness, or None when it has no voice in it."""

    pitch_frame_share = float((pitch_share_array[start:end] >= PITCH_SHARE).mean())
    if pitch_frame_share < MIN_PITCH_SHARE:
        return None
    quality_db = _find_quality_db(start=start, end=end, level_db_array=level_db_array, clip_share_array=clip_share_array)

    return SpeechStretchSpec(start_frame=start, end_frame=end, quality_db=quality_db)


def _find_speech_stretch_list(mono: np.ndarray,
                              peak_array: np.ndarray,
                              sample_rate: int,
                              name: str) -> tuple[list[SpeechStretchSpec], np.ndarray, np.ndarray]:
    """Give me every stretch of the recording that holds a voice, how loud each piece of the recording is, and how much of each
    piece is clipped."""

    # 1. How loud each piece is, and the level that parts speech from the room
    frame = int(FRAME_S * sample_rate)
    level_db_array = _find_level_db_array(mono=mono, frame=frame)
    clip_share_array = _find_clip_share_array(peak_array=peak_array, frame=frame, frame_count=len(level_db_array))
    floor_db = float(np.percentile(level_db_array, FLOOR_PERCENTILE))
    top_db = float(np.percentile(level_db_array, TOP_PERCENTILE))
    if top_db - floor_db < MIN_SPREAD_DB:
        raise VoiceSampleError(NO_SPEECH_MESSAGE.format(name=name))
    threshold_db = floor_db + THRESHOLD_SHARE * (top_db - floor_db)

    # 2. The runs of loud pieces, and the ones among them that have a voice
    run_list = _find_runs(is_speech_array=level_db_array > threshold_db, max_gap_frames=round(MAX_GAP_S / FRAME_S),
                          min_length_frames=round(MIN_STRETCH_S / FRAME_S))
    pitch_share_array = _find_pitch_share_array(mono=mono, sample_rate=sample_rate, frame_count=len(level_db_array))
    measured_list = [_measure_stretch(start=start, end=end, level_db_array=level_db_array, clip_share_array=clip_share_array,
                                      pitch_share_array=pitch_share_array) for start, end in run_list]
    stretch_list = [stretch for stretch in measured_list if stretch is not None]
    if not stretch_list:
        raise VoiceSampleError(NO_SPEECH_MESSAGE.format(name=name))

    return stretch_list, level_db_array, clip_share_array


def _find_best_window(stretch: SpeechStretchSpec,
                      level_db_array: np.ndarray,
                      clip_share_array: np.ndarray,
                      window: int) -> tuple[int, int, float]:
    """Give me the `window` pieces of a long stretch that are cleanest, both ends moved to the quietest piece near them (a pause
    between words), as (first, one past last, how clean they are)."""

    step = max(1, round(SEARCH_STEP_S / FRAME_S))
    start_list = list(range(stretch.start_frame, stretch.end_frame - window + 1, step))
    quality_list = [_find_quality_db(start=start, end=start + window, level_db_array=level_db_array,
                                     clip_share_array=clip_share_array) for start in start_list]
    best_index = int(np.argmax(quality_list))
    start = start_list[best_index]
    snap = round(SNAP_S / FRAME_S)
    low, high = max(stretch.start_frame, start - snap), min(stretch.end_frame - window, start + snap)
    snapped_start = low + int(np.argmin(level_db_array[low:high + 1]))
    end = snapped_start + window
    low, high = max(snapped_start + 1, end - snap), min(stretch.end_frame, end + snap)
    snapped_end = low + int(np.argmin(level_db_array[low:high]))

    return snapped_start, snapped_end, quality_list[best_index]


def _choose_pieces(stretch_list: list[SpeechStretchSpec],
                   level_db_array: np.ndarray,
                   clip_share_array: np.ndarray,
                   target_frames: int) -> list[tuple[int, int, bool]]:
    """Give me what to cut from the recording, in time order, each as (first piece, one past the last, whether the quiet on its
    sides is taken too): one window of the cleanest stretch long enough, else the cleanest stretches joined, whichever is cleaner."""

    # 1. The cleanest window of any stretch that is long enough alone
    ranked_list = sorted(stretch_list, key=lambda stretch: stretch.quality_db, reverse=True)
    window_list = [_find_best_window(stretch=stretch, level_db_array=level_db_array, clip_share_array=clip_share_array,
                                     window=target_frames) for stretch in ranked_list if stretch.length >= target_frames]
    best_start, best_end, best_quality_db = max(window_list, key=lambda window: window[2]) if window_list else (0, 0, -math.inf)
    long_quality_db = best_quality_db + CONTINUITY_BONUS_DB

    # 2. The cleanest stretches joined, each with the quiet round it, until the wanted length is reached
    pad = round(PAD_S / FRAME_S)
    least_piece = round(MIN_STRETCH_S / FRAME_S)
    joined_list: list[tuple[int, int, bool]] = []
    remaining = target_frames
    weight_sum = quality_sum = 0.0
    for stretch in ranked_list:
        if remaining < 2 * pad + least_piece:
            break
        taken = min(stretch.length, remaining - 2 * pad)
        joined_list.append((stretch.start_frame, stretch.start_frame + taken, True))
        remaining -= taken + 2 * pad
        weight_sum += taken
        quality_sum += taken * stretch.quality_db
    joined_quality_db = quality_sum / weight_sum if weight_sum else -math.inf

    # 3. One window, or the joined stretches, whichever is cleaner
    if window_list and long_quality_db >= joined_quality_db:

        return [(best_start, best_end, False)]

    return sorted(joined_list)


def _take_piece(mono: np.ndarray,
               piece: tuple[int, int, bool],
               frame: int) -> np.ndarray:
    """Give me one piece's sound, its two ends faded."""

    start, end, is_padded = piece
    pad = round(PAD_S / FRAME_S) if is_padded else 0
    cut = mono[max(0, (start - pad) * frame):(end + pad) * frame].copy()
    fade = min(len(cut) // 2, round(FADE_S / FRAME_S * frame))
    if fade:
        curve = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        cut[:fade] *= curve
        cut[-fade:] *= curve[::-1]

    return cut


def _normalize_loudness(samples: np.ndarray) -> np.ndarray:
    """Give me the sample at `TARGET_RMS_DB`, its gain stopping where its loudest sample reaches `PEAK_LIMIT`."""

    rms = float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))
    peak = float(np.abs(samples).max())
    target_gain = 10 ** (TARGET_RMS_DB / 20) / rms
    gain = min(target_gain, PEAK_LIMIT / peak)

    return (samples * gain).astype(np.float32)


def pick_voice_sample(samples: np.ndarray,
                      sample_rate: int,
                      target_seconds: float = TARGET_SECONDS,
                      name: str = "the recording") -> VoiceSampleResult:
    """Give me the cleanest `target_seconds` (at most `MAX_SECONDS`) of speech in the recording `samples`, as one channel at one
    loudness; a recording with no speech, or less than `MIN_SECONDS` of it, is refused in plain words naming `name`."""

    # 1. One channel, and every stretch of it that holds a voice
    mono, peak_array = _build_mono_mix(samples=samples)
    stretch_list, level_db_array, clip_share_array = _find_speech_stretch_list(mono=mono, peak_array=peak_array,
                                                                              sample_rate=sample_rate, name=name)
    speech_seconds = sum(stretch.length for stretch in stretch_list) * FRAME_S
    if speech_seconds < MIN_SECONDS:
        raise VoiceSampleError(TOO_LITTLE_MESSAGE.format(found=speech_seconds, name=name, least=MIN_SECONDS))

    # 2. What to cut: never longer than the most the models take, never longer than the speech there is
    frame = int(FRAME_S * sample_rate)
    wanted_seconds = min(max(target_seconds, MIN_SECONDS), MAX_SECONDS, speech_seconds)
    piece_list = _choose_pieces(stretch_list=stretch_list, level_db_array=level_db_array, clip_share_array=clip_share_array,
                                target_frames=round(wanted_seconds / FRAME_S))

    # 3. Cut, join and bring to one loudness
    cut_list = [_take_piece(mono=mono, piece=piece, frame=frame) for piece in piece_list]
    sample = _normalize_loudness(samples=np.concatenate(cut_list))
    taken_list = [(start * FRAME_S, end * FRAME_S) for start, end, _ in piece_list]

    return VoiceSampleResult(samples=sample, sample_rate=sample_rate, stretch_list=taken_list, speech_seconds=speech_seconds)


def read_recording(recording: Path) -> tuple[np.ndarray, int]:
    """Give me the samples and the rate of the sound file `recording`; a file that is not there or is not sound is refused in
    plain words naming it."""

    if not recording.is_file():
        raise VoiceSampleError(f"{recording.name} is not there: choose the recording again")
    try:
        samples, sample_rate = soundfile.read(file=recording, dtype="float32", always_2d=False)
    except soundfile.LibsndfileError as unreadable:               # the file is not a sound this program reads: say so, name it
        raise VoiceSampleError(f"{recording.name} is not a sound file the program can read (WAV, FLAC, OGG or MP3): "
                               f"{unreadable}") from unreadable

    return samples, int(sample_rate)


def make_voice_sample(recording: Path,
                      target_seconds: float = TARGET_SECONDS) -> VoiceSampleResult:
    """Give me the cleanest `target_seconds` of speech of the sound file `recording`, as `pick_voice_sample` gives it."""

    samples, sample_rate = read_recording(recording=recording)

    return pick_voice_sample(samples=samples, sample_rate=sample_rate, target_seconds=target_seconds, name=recording.name)


def build_sample_wav(result: VoiceSampleResult) -> bytes:
    """Give me the sample as a 16-bit WAV file's bytes, the form a voice server saves."""

    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=result.samples, samplerate=result.sample_rate, format="WAV", subtype="PCM_16")

    return buffer.getvalue()
