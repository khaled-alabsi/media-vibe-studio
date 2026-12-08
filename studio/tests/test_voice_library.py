"""Features: the speech models and voices the studio's voice menu offers, and the sounds uploaded to copy a voice from, kept
by the voice server (here a fake one) and listed again next time."""

import base64
import sys

import pytest

import repo_paths
import studio_server
import voice_library_service
from studio_errors import StudioHostError, StudioRequestError
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers
from test_ways_server import _make_project


def _sound_base64() -> str:
    from fake_model_host import make_wav

    return base64.b64encode(make_wav(seconds=1.0)).decode("ascii")


def test_the_page_is_offered_the_models_that_speak_beside_kokoro_and_the_stock_voices_of_each():
    catalogue = studio_server.build_catalogue()
    model_dict = {model["engine"]: model for model in catalogue["speechModels"]}

    assert sorted(model_dict) == ["chatterbox", "qwen3-tts", "velvet", "zonos3"]
    assert [model["label"] for model in catalogue["speechModels"]] == ["Chatterbox", "Qwen3-TTS", "VelvetVoice", "ZONOS3-Mini"]
    assert model_dict["zonos3"]["copiesVoices"] is True and model_dict["chatterbox"]["copiesVoices"] is True
    assert model_dict["velvet"]["copiesVoices"] is True
    assert model_dict["qwen3-tts"]["copiesVoices"] is False, "Qwen3-TTS's CustomVoice model copies no voice"
    assert sorted(catalogue["stockVoices"]) == ["qwen3-tts", "velvet", "zonos3"], "Chatterbox has no voices of its own to list"
    assert {voice["id"] for voice in catalogue["stockVoices"]["qwen3-tts"]} >= {"Ryan", "Vivian", "Serena"}
    assert len(catalogue["stockVoices"]["zonos3"]) == 27


def test_velvetvoice_is_offered_with_its_27_english_voices_and_is_the_only_model_that_makes_a_voice_from_words():
    catalogue = studio_server.build_catalogue()
    model_dict = {model["engine"]: model for model in catalogue["speechModels"]}
    velvet_voice_list = catalogue["stockVoices"]["velvet"]

    assert len(velvet_voice_list) == 27
    assert {voice["language"] for voice in velvet_voice_list} == {"en"}
    assert velvet_voice_list[0] == {"id": "alba", "label": "Alba (English)", "language": "en"}
    assert {engine: model["describesVoices"] for engine, model in model_dict.items()} == {
        "chatterbox": False, "qwen3-tts": False, "velvet": True, "zonos3": False}


def test_a_sound_uploaded_once_is_saved_on_the_voice_server_and_listed_the_next_time(speech_host):
    assert voice_library_service.list_saved_voices() == []

    saved = voice_library_service.save_sound(name="mum", file_name="mum.wav", data_base64=_sound_base64())
    listed = voice_library_service.list_saved_voices()

    assert saved == {"id": "clone:mum"}
    assert listed == [{"id": "clone:mum", "label": "mum", "engines": ["chatterbox", "velvet", "zonos3"]}]
    sent = [request for request in speech_host.request_list if request["path"].endswith("/voices")]
    assert len(sent) == 1 and sent[0]["name"] == "mum" and sent[0]["size"] > 20000, "the sound itself went to the server"
    assert sent[0]["has_file"] is True and sent[0]["description"] == ""


def test_a_voice_described_in_words_is_made_by_the_voice_server_and_listed_the_next_time(speech_host):
    made = voice_library_service.describe_voice(name="calm man", description="  A calm older man, slow and warm.  ")
    listed = voice_library_service.list_saved_voices()

    assert made == {"id": "clone:calm man"}
    assert listed == [{"id": "clone:calm man", "label": "calm man", "engines": ["chatterbox", "velvet", "zonos3"]}]
    sent = [request for request in speech_host.request_list if request["path"].endswith("/voices")]
    assert len(sent) == 1
    assert (sent[0]["name"], sent[0]["description"], sent[0]["has_file"]) == ("calm man", "A calm older man, slow and warm.", False), \
        "the words went to the server with no sound beside them"


def test_a_description_with_no_name_or_no_words_is_refused_before_the_voice_server_is_asked(speech_host):
    with pytest.raises(StudioRequestError, match="Give the voice a name"):
        voice_library_service.describe_voice(name="  ", description="A calm older man.")
    with pytest.raises(StudioRequestError, match="Describe the voice in a sentence"):
        voice_library_service.describe_voice(name="calm man", description="   ")
    assert [request for request in speech_host.request_list if request["path"].endswith("/voices")] == []


def test_a_voice_server_without_velvetvoice_says_so_in_plain_words(speech_host):
    speech_host.voice_refusal = (503, "the speech model 'velvetvoice' is not installed on this machine: install it with `mvs setup-model-server`")

    with pytest.raises(StudioHostError, match="VelvetVoice is not installed on the voice server") as refused:
        voice_library_service.describe_voice(name="calm man", description="A calm older man.")
    assert "http://" not in str(refused.value), "the address of the server is not for the person who clicked"
    assert voice_library_service.list_saved_voices() == [], "nothing was saved"


def test_the_reason_the_voice_server_gives_for_refusing_a_description_is_told(speech_host):
    speech_host.voice_refusal = (400, "the description makes no voice")

    with pytest.raises(StudioHostError, match="The voice was not made: the description makes no voice"):
        voice_library_service.describe_voice(name="calm man", description="A calm older man.")


def test_a_voice_cannot_be_made_from_words_when_no_voice_server_is_named():
    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import config

    saved_providers = config.settings.providers
    try:
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": ""}}}).providers
        with pytest.raises(StudioHostError, match="providers.speech.url"):
            voice_library_service.describe_voice(name="calm man", description="A calm older man.")
    finally:
        config.settings.providers = saved_providers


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


def _speech_request_list(speech_host) -> list[dict]:
    return [request for request in speech_host.request_list if request["path"].endswith("/audio/speech")]


def test_the_describe_call_makes_the_voice_and_a_sample_of_it_is_spoken_once_in_that_voice(server_url, speech_host):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    status, answer = _call(url=f"{server_url}/api/voices/describe", method="POST", cookie=cookie,
                           body={"folder": folder, "name": "calm man", "description": "A calm older man, slow and warm."})

    assert status == 200
    assert answer["id"] == "clone:calm man" and answer["sampleProblem"] == ""
    assert answer["sample"]["url"].startswith(f"api/projects/{folder}/media/") and answer["sample"]["seconds"] > 0
    spoken_list = _speech_request_list(speech_host)
    assert len(spoken_list) == 1, "the sample is spoken once"
    assert (spoken_list[0]["model"], spoken_list[0]["voice"]) == ("velvet", "clone:calm man")
    assert spoken_list[0]["input"] == voice_library_service.SAMPLE_SENTENCE
    _, listed = _call(url=f"{server_url}/api/voices", cookie=cookie)
    assert [voice["id"] for voice in listed["saved"]] == ["clone:calm man"], "the voice is kept in the voice list"


@pytest.mark.parametrize("refusal", ["NarrationUnavailable: VelvetVoice is busy", "VelvetVoice is busy"],
                         ids=["the server words its refusal", "the server answers a fault"])
def test_a_voice_that_was_made_is_kept_when_only_its_sample_could_not_be_spoken(server_url, speech_host, refusal):
    speech_host.speech_refusal = refusal
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    status, answer = _call(url=f"{server_url}/api/voices/describe", method="POST", cookie=cookie,
                           body={"folder": folder, "name": "calm man", "description": "A calm older man."})

    assert status == 200 and answer["id"] == "clone:calm man" and answer["sample"] is None
    assert "The voice was made and kept, but its sample could not be spoken" in answer["sampleProblem"]
    assert "VelvetVoice is busy" in answer["sampleProblem"]


def test_the_describe_call_answers_a_missing_name_or_a_missing_installation_in_plain_words(server_url, speech_host):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)

    no_name_status, no_name = _call(url=f"{server_url}/api/voices/describe", method="POST", cookie=cookie,
                                    body={"folder": folder, "name": "", "description": "A calm older man."})
    speech_host.voice_refusal = (503, "the speech model 'velvetvoice' is not installed on this machine")
    missing_status, missing = _call(url=f"{server_url}/api/voices/describe", method="POST", cookie=cookie,
                                    body={"folder": folder, "name": "calm man", "description": "A calm older man."})

    assert no_name_status == 400 and no_name["error"].startswith("Give the voice a name")
    assert missing_status == 503 and missing["error"].startswith("VelvetVoice is not installed on the voice server")


def test_another_users_project_makes_no_voice_through_the_describe_call(server_url, speech_host):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    status, _ = _call(url=f"{server_url}/api/voices/describe", method="POST", cookie=sara_cookie,
                      body={"folder": folder, "name": "calm man", "description": "A calm older man."})

    assert status == 403
    assert [request for request in speech_host.request_list if request["path"].endswith("/voices")] == [], "the voice server was never asked"
