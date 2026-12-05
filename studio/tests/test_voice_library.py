"""Features: the speech models and voices the studio's voice menu offers, and the sounds uploaded to copy a voice from, kept
by the voice server (here a fake one) and listed again next time."""

import base64
import sys

import pytest

import repo_paths
import studio_server
import voice_library_service
from studio_errors import StudioHostError, StudioRequestError


def _sound_base64() -> str:
    from fake_model_host import make_wav

    return base64.b64encode(make_wav(seconds=1.0)).decode("ascii")


def test_the_page_is_offered_the_models_that_speak_beside_kokoro_and_the_stock_voices_of_each():
    catalogue = studio_server.build_catalogue()
    model_dict = {model["engine"]: model for model in catalogue["speechModels"]}

    assert sorted(model_dict) == ["chatterbox", "qwen3-tts", "zonos3"]
    assert model_dict["zonos3"]["copiesVoices"] is True and model_dict["chatterbox"]["copiesVoices"] is True
    assert model_dict["qwen3-tts"]["copiesVoices"] is False, "Qwen3-TTS's CustomVoice model copies no voice"
    assert sorted(catalogue["stockVoices"]) == ["qwen3-tts", "zonos3"], "Chatterbox has no voices of its own to list"
    assert {voice["id"] for voice in catalogue["stockVoices"]["qwen3-tts"]} >= {"Ryan", "Vivian", "Serena"}
    assert len(catalogue["stockVoices"]["zonos3"]) == 27


def test_a_sound_uploaded_once_is_saved_on_the_voice_server_and_listed_the_next_time(speech_host):
    assert voice_library_service.list_saved_voices() == []

    saved = voice_library_service.save_sound(name="mum", file_name="mum.wav", data_base64=_sound_base64())
    listed = voice_library_service.list_saved_voices()

    assert saved == {"id": "clone:mum"}
    assert listed == [{"id": "clone:mum", "label": "mum", "engines": ["chatterbox", "zonos3"]}]
    sent = [request for request in speech_host.request_list if request["path"].endswith("/voices")]
    assert len(sent) == 1 and sent[0]["name"] == "mum" and sent[0]["size"] > 20000, "the sound itself went to the server"


def test_the_saved_sounds_are_an_empty_list_when_no_voice_server_is_named_or_it_does_not_answer():
    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import config

    saved_providers = config.settings.providers
    try:
        for url in ("", "http://127.0.0.1:1/v1"):
            config.settings.providers = config.Settings(**{"providers": {"speech": {"url": url}}}).providers
            assert voice_library_service.list_saved_voices() == []
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": ""}}}).providers
        with pytest.raises(StudioHostError, match="providers.speech.url"):
            voice_library_service.save_sound(name="mum", file_name="mum.wav", data_base64=_sound_base64())
    finally:
        config.settings.providers = saved_providers


def test_a_sound_with_no_name_or_that_cannot_be_read_is_refused_in_plain_words(speech_host):
    with pytest.raises(StudioRequestError, match="needs a name|Give the sound a name"):
        voice_library_service.save_sound(name="  ", file_name="mum.wav", data_base64=_sound_base64())
    with pytest.raises(StudioRequestError, match="could not read"):
        voice_library_service.save_sound(name="mum", file_name="mum.wav", data_base64="not base64 at all!")
    assert [request for request in speech_host.request_list if request["path"].endswith("/voices")] == []
