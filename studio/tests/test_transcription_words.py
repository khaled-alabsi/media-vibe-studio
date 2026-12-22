"""Word times from Whisper: `transcribe_words_here` hands Whisper the recording with word timestamps on and answers the verbose JSON
(`text`, `language`, `duration`, `words`, `segments`); the plain push-to-talk call is unchanged. A long recording (10 minutes) is
accepted on the words path, the model is "small" unless a setting names another, and Whisper is a stand-in."""

import sys
import types

import numpy as np
import pytest

from test_draft_for_me import _make_wav                      # its import puts the program's `src/` on the path

from models.transcription_errors import TranscriptionRefusedError
from services import transcription_service


class _Word:
    def __init__(self, word, start, end):
        self.word, self.start, self.end, self.probability = word, start, end, 0.9


class _Segment:
    def __init__(self, text, start, end, word_list):
        self.text, self.start, self.end, self.words = text, start, end, word_list


class _StandInWhisper:
    """Whisper's stand-in: it records what it was given and answers two segments with their words."""

    def __init__(self):
        self.call_list = []

    def transcribe(self, audio, language, beam_size, vad_filter, word_timestamps=False):
        self.call_list.append({"sound": audio, "language": language, "word_timestamps": word_timestamps})
        segment_list = [_Segment(" Go snail, go. ", 0.12, 1.5, [_Word(" Go", 0.12, 0.4), _Word(" snail,", 0.5, 0.9), _Word(" go.", 1.0, 1.5)]),
                        _Segment("", 2.0, 2.1, []),
                        _Segment(" Nice one.", 3.0, 4.2, [_Word(" Nice", 3.0, 3.5), _Word(" one.", 3.6, 4.2)])]
        info = types.SimpleNamespace(language="en", duration=4.5)
        return iter(segment_list), info


def test_word_times_come_with_the_text_the_segments_and_the_language(monkeypatch):
    whisper = _StandInWhisper()
    monkeypatch.setattr(transcription_service, "load_model", lambda: whisper)

    document = transcription_service.transcribe_words_here(audio_bytes=_make_wav(seconds=1.0), language="en")

    assert whisper.call_list[0]["word_timestamps"] is True, "Whisper is asked for word times"
    assert document["text"] == "Go snail, go. Nice one."
    assert document["language"] == "en" and document["duration"] == 4.5
    assert document["words"] == [{"word": "Go", "start": 0.12, "end": 0.4}, {"word": "snail,", "start": 0.5, "end": 0.9},
                                 {"word": "go.", "start": 1.0, "end": 1.5}, {"word": "Nice", "start": 3.0, "end": 3.5},
                                 {"word": "one.", "start": 3.6, "end": 4.2}], "each word is trimmed and keeps its punctuation"
    assert document["segments"] == [{"id": 0, "text": "Go snail, go.", "start": 0.12, "end": 1.5},
                                    {"id": 1, "text": "Nice one.", "start": 3.0, "end": 4.2}], "an empty segment is left out"


def test_the_plain_call_never_asks_for_word_times(monkeypatch):
    whisper = _StandInWhisper()
    monkeypatch.setattr(transcription_service, "load_model", lambda: whisper)

    text = transcription_service.transcribe_audio_here(audio_bytes=_make_wav(seconds=1.0), language="en")

    assert text == "Go snail, go. Nice one."
    assert whisper.call_list[0]["word_timestamps"] is False


def test_a_ten_minute_recording_is_accepted_for_words_and_still_refused_for_push_to_talk():
    sixteen_khz_mono_wav_bytes = 10 * 60 * 16000 * 2 + 44
    assert sixteen_khz_mono_wav_bytes < transcription_service.MAX_WORDS_AUDIO_BYTES
    assert sixteen_khz_mono_wav_bytes < 20 * 1024 * 1024, "a 10-minute 16 kHz mono recording is 19.2 MB"
    # 2.5 minutes at 48 kHz stereo (what OBS writes) is 28.8 MB: over the push-to-talk limit, inside the words limit
    obs_bytes = int(2.5 * 60 * 48000 * 2 * 2)
    transcription_service._check_recording(audio_bytes=b"0" * obs_bytes, max_bytes=transcription_service.MAX_WORDS_AUDIO_BYTES)
    with pytest.raises(TranscriptionRefusedError, match="too long"):
        transcription_service._check_recording(audio_bytes=b"0" * obs_bytes, max_bytes=transcription_service.MAX_AUDIO_BYTES)
    with pytest.raises(TranscriptionRefusedError, match="too long"):
        transcription_service._check_recording(audio_bytes=b"0" * (transcription_service.MAX_WORDS_AUDIO_BYTES + 1),
                                               max_bytes=transcription_service.MAX_WORDS_AUDIO_BYTES)


def test_a_recording_with_no_sound_or_unreadable_is_refused_on_the_words_path_too(monkeypatch):
    monkeypatch.setattr(transcription_service, "load_model", lambda: _StandInWhisper())

    with pytest.raises(TranscriptionRefusedError, match="recording is empty"):
        transcription_service.transcribe_words_here(audio_bytes=b"", language="en")
    with pytest.raises(TranscriptionRefusedError, match="could not read this recording"):
        transcription_service.transcribe_words_here(audio_bytes=b"not sound", language="en")


def test_the_model_is_small_unless_the_setting_names_another(monkeypatch):
    made_list = []

    class _FakeWhisperModel:
        def __init__(self, model_size_or_path, device, compute_type):
            made_list.append((model_size_or_path, device, compute_type))

    monkeypatch.setitem(sys.modules, "faster_whisper", types.SimpleNamespace(WhisperModel=_FakeWhisperModel))
    monkeypatch.delenv("MVS_WHISPER_MODEL", raising=False)
    monkeypatch.setattr(transcription_service, "_model_cache", {})
    transcription_service.load_model()
    monkeypatch.setattr(transcription_service, "_model_cache", {})
    monkeypatch.setenv("MVS_WHISPER_MODEL", "medium")
    transcription_service.load_model()

    assert made_list == [("small", "cpu", "int8"), ("medium", "cpu", "int8")]


def test_a_48_khz_stereo_recording_is_read_as_16_khz_mono():
    sound = transcription_service.decode_recording(audio_bytes=_make_wav(seconds=10.0, rate=48000))

    assert sound.dtype == np.float32 and abs(len(sound) - 10 * 16000) < 400
