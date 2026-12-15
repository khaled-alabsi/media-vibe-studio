"""The end of every written voice line: a take that ends in loud sound fades out and gets a little quiet room, so the
listener never hears the sound cut off and the next line never starts on its tail."""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models.model_endpoint import ModelEndpointSpec
from models.speech_request import SpeechRequest
from services import model_endpoint_client
from services import speech_wire_service
from services import tts_service

RATE = 24000


def _write_line(samples: np.ndarray) -> np.ndarray:
    """Give me what `_write_trimmed_animation` writes for `samples`, read back from its WAV file."""

    old_cache_dir = tts_service.CACHE_DIR
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        target = tts_service.CACHE_DIR / "line.wav"
        tts_service._write_trimmed_animation(target=target, samples=samples, sample_rate=RATE)
        written, rate = soundfile.read(target, dtype="float32")
    finally:
        tts_service.CACHE_DIR = old_cache_dir

    return written


def _make_tone(seconds: float) -> np.ndarray:
    return (0.5 * np.sin(2 * np.pi * 220 * np.arange(int(seconds * RATE)) / RATE)).astype(np.float32)


def test_a_line_that_ends_loud_is_written_faded_out_with_quiet_room_defect():
    # Defect: 6 of 10 spoken lines of a video still peaked between -0.6 and -6.8 dB in their last 0.12 s, so the voice
    # stopped abruptly in the middle of a sound ("cut off at the end"). Fix: the last 0.07 s of every written line fades
    # out with a cosine, and a line that ended loud gets the same quiet room after it a line trimmed from silence has.
    written = _write_line(_make_tone(1.0))
    last_tail = written[-int(0.05 * RATE):]
    harness.check("the last 0.05 s no longer peaks loud", float(np.max(np.abs(last_tail))) < 0.1,
                  f"peak {float(np.max(np.abs(last_tail))):.3f}")
    harness.check("the very last sample is silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL, str(written[-1]))
    half = int(0.5 * RATE)
    shape_match = float(np.corrcoef(written[:half], _make_tone(1.0)[:half])[0, 1])
    harness.check("the sound before the fade keeps its shape, only its level changes", shape_match > 0.9999, f"{shape_match:.6f}")
    quiet_room = int(tts_service.EDGE_PAD_S * RATE)
    harness.check("quiet room follows the fade",
                  float(np.max(np.abs(written[-quiet_room:]))) < tts_service.SILENCE_LEVEL,
                  f"{float(np.max(np.abs(written[-quiet_room:]))):.4f}")
    harness.check("the line is longer by exactly that quiet room", len(written) == RATE + quiet_room, str(len(written)))


def test_a_quiet_takes_soft_last_sound_is_kept_whole_defect():
    # Defect: a voice model's take came back quiet (its speech 30 dB under full scale), and the last sound of its last
    # word, softer still, lay under the fixed level the ends were cut at: the line was cut 0.04 s into that sound, and
    # the owner heard the last word "hard cut off". Fix: the line is brought to its loudness first and its ends are cut
    # after, so the cut level lies as far under the speech in a quiet take as in a loud one.
    speech = 0.09 * _make_tone(1.0)                      # a tone of amplitude 0.045, a quiet take's speech
    soft_end = 0.016 * _make_tone(0.25)                  # amplitude 0.008, under SILENCE_LEVEL as the take comes back
    silence = np.zeros(int(0.3 * RATE), dtype=np.float32)
    written = _write_line(np.concatenate([speech, soft_end, silence]))

    kept_seconds = len(written) / RATE
    harness.check("the line lasts as long as its speech and its soft last sound", kept_seconds > 1.2, f"{kept_seconds:.2f} s")
    soft_part = written[int(1.05 * RATE):int(1.15 * RATE)]
    soft_rms = float(np.sqrt(np.mean(soft_part ** 2))) if len(soft_part) else 0.0
    harness.check("the soft last sound is still heard", soft_rms > tts_service.SILENCE_LEVEL, f"RMS {soft_rms:.4f}")


def test_a_line_that_already_ends_in_silence_keeps_its_length_defect():
    # Defect: the fade must not lengthen or reshape a line whose take already ended in quiet. Fix: only a line whose sound
    # runs to its last sample gets quiet room added; a line with its own quiet tail is written as long as it was.
    pad = int(tts_service.EDGE_PAD_S * RATE)
    samples = np.concatenate([_make_tone(1.0), np.zeros(3 * pad, dtype=np.float32)])
    written = _write_line(samples)
    harness.check("the length is the sound and the usual pad", len(written) == RATE + pad, str(len(written)))
    harness.check("the last sample is silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL)


def test_a_line_shorter_than_the_fade_is_faded_whole_without_an_error():
    written = _write_line(_make_tone(0.02))
    harness.check("a 0.02 s line ends silent", abs(float(written[-1])) < tts_service.SILENCE_LEVEL, str(written[-1]))


def _make_spoken_line(amplitude: float) -> np.ndarray:
    """Give me a line of two voiced seconds with a pause in the middle and a very quiet breath after it, at `amplitude`."""

    tone = amplitude * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)
    pause = np.zeros(RATE // 2)
    breath = 0.02 * amplitude * np.sin(2 * np.pi * 150 * np.arange(RATE // 2) / RATE)

    return np.concatenate([tone, pause, tone, breath]).astype(np.float32)


def _measure_voiced_db(samples: np.ndarray) -> float:
    """Give me the loudness, in dB RMS, of the 20 ms pieces of `samples` above 10% of the loudest piece's RMS."""

    piece_length = int(0.02 * RATE)
    piece_count = len(samples) // piece_length
    piece_array = samples[:piece_count * piece_length].reshape(piece_count, piece_length)
    piece_rms_array = np.sqrt((piece_array ** 2).mean(axis=1))
    voiced_rms_array = piece_rms_array[piece_rms_array > 0.1 * piece_rms_array.max()]

    return float(20 * np.log10(np.sqrt((voiced_rms_array ** 2).mean())))


def test_lines_spoken_at_different_loudness_are_written_at_one_loudness_defect():
    # Defect: seven lines of one scene, spoken by one voice, came out from -20.7 dB to -30.8 dB, so the voice faded line by
    # line and the listener turned the volume up and down. Fix: every written line has its voiced part levelled to
    # `LINE_TARGET_DB` before it is faded, held under a peak limit so nothing clips.
    loudness_list = []
    for amplitude in (0.03, 0.1, 0.3, 0.8):
        written = _write_line(_make_spoken_line(amplitude))
        loudness_list.append(_measure_voiced_db(written))
        harness.check(f"a line spoken at {amplitude} peaks under the limit", float(np.max(np.abs(written))) <= tts_service.LINE_PEAK_LIMIT + 1e-3,
                      f"peak {float(np.max(np.abs(written))):.3f}")
    harness.check("the quietest and the loudest line are within 0.5 dB", max(loudness_list) - min(loudness_list) < 0.5,
                  ", ".join(f"{value:.2f}" for value in loudness_list))
    harness.check("they sit at the target level", abs(loudness_list[1] - tts_service.LINE_TARGET_DB) < 0.5,
                  f"{loudness_list[1]:.2f} against {tts_service.LINE_TARGET_DB}")


def test_a_peaky_quiet_line_is_held_under_the_peak_limit_defect():
    # Defect: bringing a quiet line up to the target must never push a sharp peak past full scale, which would clip.
    # Fix: the gain is the smaller of the one that reaches the target and the one that puts the line's peak at the limit.
    samples = _make_spoken_line(0.03)
    samples[RATE // 4] = 0.2                                   # one click, 8 dB above the line's own peak
    written = _write_line(samples)
    harness.check("the click stays under the limit", float(np.max(np.abs(written))) <= tts_service.LINE_PEAK_LIMIT + 1e-3,
                  f"peak {float(np.max(np.abs(written))):.3f}")


def test_a_line_cached_before_the_levelling_is_spoken_again_defect():
    # Defect: a line written by the code before the levelling stayed in the sound cache under the same key, so a video made
    # after the change still played it at its old, uneven loudness. Fix: the cache key carries `LINE_FORMAT`, so a line
    # written in an older format is not found and is spoken and written again once.
    endpoint = ModelEndpointSpec(base_url="http://speech.test/v1", api_key_env="", timeout_s=5)
    request = SpeechRequest(engine="kokoro", voice="af_heart", text="Hello there.", speed=1.0, language="en", mood="")
    body = speech_wire_service.build_speech_request_body(request=request, model=request.engine)
    old_key = hashlib.sha256(f"{endpoint.base_url}|{json.dumps(body, sort_keys=True)}".encode("utf-8")).hexdigest()[:24]
    quiet_take = _make_spoken_line(0.03)
    take_bytes = io.BytesIO()
    soundfile.write(take_bytes, quiet_take, RATE, format="WAV", subtype="PCM_16")
    asked_list: list[str] = []
    saved_cache_dir, saved_sender = tts_service.CACHE_DIR, model_endpoint_client.send_json_for_bytes
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    model_endpoint_client.send_json_for_bytes = lambda endpoint, path, body: asked_list.append(path) or take_bytes.getvalue()
    try:
        soundfile.write(tts_service.CACHE_DIR / f"{old_key}.wav", quiet_take, RATE, subtype="PCM_16")   # the old code's line
        target = tts_service._speak_animation_through_server(endpoint=endpoint, request=request)
        written, rate = soundfile.read(target, dtype="float32")
    finally:
        tts_service.CACHE_DIR, model_endpoint_client.send_json_for_bytes = saved_cache_dir, saved_sender
    harness.check("the old line is not reused: the server is asked again", len(asked_list) == 1, str(asked_list))
    harness.check("the new line is levelled", abs(_measure_voiced_db(written) - tts_service.LINE_TARGET_DB) < 0.5,
                  f"{_measure_voiced_db(written):.2f}")


def test_a_line_of_silence_is_written_without_a_gain():
    written = _write_line(np.zeros(RATE, dtype=np.float32))
    harness.check("a silent line stays silent", float(np.max(np.abs(written))) == 0.0, f"peak {float(np.max(np.abs(written))):.4f}")
