"""Features: a voice copied from a long recording of one person's voice. The studio picks the cleanest seconds of the recording
(a file on the computer the studio runs on, or one the page uploads), and saves them on the voice server (here a fake one) as a
voice the speech models can copy."""

import base64
import io
import wave

import numpy as np
import pytest

import voice_library_service
from studio_errors import StudioHostError, StudioRequestError
from test_studio_server import _call, _log_in, _serve

RATE = 48000


@pytest.fixture
def api_server_url(tmp_path):
    """The studio's server on a free port, with no page built: these tests call its API only."""

    server = _serve(tmp_path=tmp_path, base_path="")
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def _build_recording(speech_seconds: float,
                     lead_seconds: float = 3.0,
                     amplitude: float = 0.05) -> np.ndarray:
    """Give me `lead_seconds` of quiet room, then a voice-like sound (a 130 Hz tone with its harmonics, dipping 7 times a
    second like syllables) of `speech_seconds`, then 2 seconds of quiet room."""

    random = np.random.default_rng(3)
    time_array = np.arange(int(speech_seconds * RATE)) / RATE
    tone = sum(np.sin(2 * np.pi * 130 * harmonic * time_array + random.uniform(0, 6.28)) / harmonic for harmonic in range(1, 13))
    speech = amplitude * (0.03 + 0.97 * np.sin(2 * np.pi * 3.5 * time_array) ** 2) * tone / 3.0
    track = np.concatenate([np.zeros(int(lead_seconds * RATE)), speech, np.zeros(2 * RATE)])

    return (track + 0.0003 * random.standard_normal(len(track))).astype(np.float32)


def _build_wav(track: np.ndarray) -> bytes:
    pcm = (np.clip(track, -1.0, 1.0) * 32767).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wave_file:
        wave_file.setnchannels(1)
        wave_file.setsampwidth(2)
        wave_file.setframerate(RATE)
        wave_file.writeframes(pcm.tobytes())

    return buffer.getvalue()


def _find_sent_sound_list(speech_host) -> list[dict]:
    return [request for request in speech_host.request_list if request["path"].endswith("/voices")]


def test_a_recording_on_this_computer_is_saved_as_a_voice_made_of_its_cleanest_ten_seconds(speech_host, tmp_path):
    recording = tmp_path / "my voice.wav"
    recording.write_bytes(_build_wav(_build_recording(speech_seconds=30.0)))

    saved = voice_library_service.save_voice_from_recording(name="owner game", recording_path=str(recording))

    assert saved["id"] == "clone:owner game"
    assert abs(saved["seconds"] - 10.0) < 0.35
    assert abs(saved["speechSeconds"] - 30.0) < 0.5
    assert all(3.0 - 0.1 <= taken["start"] and taken["end"] <= 33.0 + 0.1 for taken in saved["taken"]), "only the speech was taken"
    sent = _find_sent_sound_list(speech_host)
    assert len(sent) == 1 and sent[0]["name"] == "owner game" and sent[0]["has_file"] is True
    assert 900_000 < sent[0]["size"] < 1_100_000, "the 10-second sample went to the server, not the 35-second recording"
    assert voice_library_service.list_saved_voices()[0]["id"] == "clone:owner game"


def test_a_recording_the_page_uploads_is_saved_the_same_way(speech_host):
    wav_bytes = _build_wav(_build_recording(speech_seconds=20.0))

    saved = voice_library_service.save_voice_from_recording(name="me", file_name="my voice.wav",
                                                            data_base64=base64.b64encode(wav_bytes).decode("ascii"),
                                                            target_seconds=6.0)

    assert saved["id"] == "clone:me" and abs(saved["seconds"] - 6.0) < 0.35
    assert len(_find_sent_sound_list(speech_host)) == 1


def test_the_voice_from_a_recording_is_made_through_the_api_for_a_logged_in_user(api_server_url, speech_host, tmp_path):
    recording = tmp_path / "game voice.wav"
    recording.write_bytes(_build_wav(_build_recording(speech_seconds=25.0)))
    cookie = _log_in(server_url=api_server_url, user_name="admin")

    status, answer = _call(url=f"{api_server_url}/api/voices/from-recording", method="POST",
                           body={"name": "owner-game", "path": str(recording)}, cookie=cookie)
    logged_out_status, _ = _call(url=f"{api_server_url}/api/voices/from-recording", method="POST",
                                 body={"name": "owner-game", "path": str(recording)})

    assert status == 200 and answer["id"] == "clone:owner-game" and abs(answer["seconds"] - 10.0) < 0.35
    assert logged_out_status == 401, "nobody who is not logged in reads a file of this computer"
    assert len(_find_sent_sound_list(speech_host)) == 1


def test_a_recording_that_is_not_there_or_has_no_voice_or_no_name_is_refused_in_plain_words_and_nothing_is_saved(speech_host, tmp_path):
    quiet = tmp_path / "quiet.wav"
    quiet.write_bytes(_build_wav(np.zeros(20 * RATE, dtype=np.float32) + 0.0003 * np.random.default_rng(1).standard_normal(20 * RATE)))

    with pytest.raises(StudioRequestError, match="Give the voice a name"):
        voice_library_service.save_voice_from_recording(name="  ", recording_path=str(quiet))
    with pytest.raises(StudioRequestError, match="Choose a recording"):
        voice_library_service.save_voice_from_recording(name="me")
    with pytest.raises(StudioRequestError, match="missing.wav is not there"):
        voice_library_service.save_voice_from_recording(name="me", recording_path=str(tmp_path / "missing.wav"))
    with pytest.raises(StudioRequestError, match="There is no speech in quiet.wav"):
        voice_library_service.save_voice_from_recording(name="me", recording_path=str(quiet))
    with pytest.raises(StudioRequestError, match="could not read"):
        voice_library_service.save_voice_from_recording(name="me", file_name="x.wav", data_base64="not base64 at all!")
    assert _find_sent_sound_list(speech_host) == []


def test_an_upload_over_the_size_limit_is_refused_before_it_is_listened_to(speech_host, monkeypatch):
    monkeypatch.setattr(voice_library_service, "MAX_RECORDING_BYTES", 1000)
    wav_bytes = _build_wav(_build_recording(speech_seconds=5.0))

    with pytest.raises(StudioRequestError, match="a recording can be at most"):
        voice_library_service.save_voice_from_recording(name="me", file_name="long.wav",
                                                        data_base64=base64.b64encode(wav_bytes).decode("ascii"))
    assert _find_sent_sound_list(speech_host) == []


def test_a_recording_cannot_be_saved_as_a_voice_when_no_voice_server_is_named(tmp_path):
    import sys

    import repo_paths

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import config

    recording = tmp_path / "my voice.wav"
    recording.write_bytes(_build_wav(_build_recording(speech_seconds=20.0)))
    saved_providers = config.settings.providers
    try:
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": ""}}}).providers
        with pytest.raises(StudioHostError, match="providers.speech.url"):
            voice_library_service.save_voice_from_recording(name="me", recording_path=str(recording))
    finally:
        config.settings.providers = saved_providers
