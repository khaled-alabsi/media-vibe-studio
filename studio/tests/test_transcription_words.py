"""How long a recording may be when its words are written down with their times: 10 minutes are accepted there and refused by push to
talk. The words themselves come from the transcription server (`tests/cases/test_transcription_words.py`)."""

import pytest

import maker_service                                         # noqa: F401  its import puts the program's `src/` on the path

from models.transcription_errors import TranscriptionRefusedError
from services import transcription_service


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
