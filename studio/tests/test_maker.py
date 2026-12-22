"""Features: the details panel's makers (words by a language model, the voice by Kokoro, a picture, a face), against a
fake model host so no real model is called, and the plain message when no host answers."""

import base64
import json
import sys
import threading
import urllib.error
import urllib.request

import pytest

import maker_service
import repo_paths
import studio_server
from fake_model_host import FakeModelHost
from studio_errors import StudioHostError, StudioRequestError

USERS = {"admin": "admin", "sara": "sara-password"}
SCENE = {"id": "scene-1", "title": "How a heart beats", "template": "text_card",
         "data": {"title": "The heart", "lines": ["Four chambers", "One pump"]},
         "animations": [{"words": "", "mood": "calm", "events": []}, {"words": "", "mood": "calm", "events": []}]}
DEAD_URL = "http://127.0.0.1:1/v1"                       # nothing listens on port 1


@pytest.fixture
def fake_host():
    host = FakeModelHost().start()
    try:
        yield host
    finally:
        host.stop()


@pytest.fixture
def settings(fake_host):
    return maker_service.MakerSettings(language_url=fake_host.url, language_model="the-model", language_key="secret",
                                       picture_url=fake_host.url, picture_model="the-picture-model", picture_key="",
                                       timeout_s=20)


def _no_host_settings() -> maker_service.MakerSettings:
    return maker_service.MakerSettings(language_url="", language_model="", language_key="", picture_url="",
                                       picture_model="", picture_key="", timeout_s=5)


def test_the_sentences_of_a_model_answer_are_read_from_json_with_its_thinking_dropped_or_from_lines():
    assert maker_service.parse_sentences('<think>hm</think>```json\n{"sentences": ["One.", " Two. "]}\n```') == ["One.", "Two."]
    assert maker_service.parse_sentences("1. First sentence.\n- Second sentence.\n\n") == ["First sentence.", "Second sentence."]
    assert maker_service.parse_sentences("   ") == []


def test_an_answer_with_the_json_braces_left_off_gives_its_sentences_without_the_json_marks_defect():
    # Defect: the local model once answered `"sentences": [` and then quoted lines with no braces; the page showed the
    # fragment `sentences": [` as the first sentence and a `",` after each of the others.
    # Fix: an answer that is a JSON list with no braces is read as JSON, and a line cut out of one loses its marks.
    braceless = '"sentences": [\n"The circle is two pi r.",\n"Theta and alpha are angles."\n]'
    assert maker_service.parse_sentences(braceless) == ["The circle is two pi r.", "Theta and alpha are angles."]
    assert maker_service.parse_sentences('["Only a list.", "Two items."]') == ["Only a list.", "Two items."]
    broken = '{\n"sentences": [\n"A path like C:\\pi is not valid.",\n"Second one."\n]\n}'
    assert maker_service.parse_sentences(broken) == ["A path like C:\\pi is not valid.", "Second one."]
    assert maker_service.parse_sentences('"sentences": [\n"First, with a comma.",\n"Second."') == ["First, with a comma.",
                                                                                                    "Second."]


def test_the_model_is_told_the_words_are_spoken_and_what_each_animation_shows(fake_host, settings):
    # Defect: the local model wrote "thirty-three matrix" for a 3x3 matrix, and wrote the words of an animation without
    # knowing what the board draws at that animation. Fix: the prompt says the words are heard, so signs and digits are
    # written as they are spoken, and lists each animation's actions with their targets.
    scene = {**SCENE, "animations": [{"words": "", "mood": "calm", "events": [{"action": "write", "targets": ["e1"]}]},
                                {"words": "", "mood": "calm",
                                 "events": [{"action": "arrow", "targets": ["e1->e2", "e2->e3"]},
                                            {"action": "mark", "targets": []}]}]}
    maker_service.write_words(settings=settings, scene=scene, tool_use="", language="en")
    prompt = fake_host.request_list[0]["messages"][-1]["content"]
    assert "spoken aloud" in prompt and "three by three" in prompt
    assert "Animation 1 shows: write e1" in prompt
    assert "Animation 2 shows: arrow e1->e2, e2->e3; mark" in prompt


def test_the_model_is_asked_for_one_sentence_per_animation_from_the_scene_title_tool_and_content(fake_host, settings):
    sentence_list = maker_service.write_words(settings=settings, scene=SCENE, tool_use="a card of lines", language="en")

    assert len(sentence_list) == 2
    assert sentence_list[0].startswith("Part 1 of How a heart beats")
    sent = fake_host.request_list[0]
    assert sent["path"] == "/v1/chat/completions" and sent["model"] == "the-model" and sent["authorization"] == "Bearer secret"
    prompt = sent["messages"][-1]["content"]
    assert "Scene title: How a heart beats" in prompt
    assert "text_card (a card of lines)" in prompt
    assert "Four chambers" in prompt
    assert "exactly 2 sentences in English" in prompt


def test_words_already_written_go_to_the_model_to_be_improved(fake_host, settings):
    scene = {**SCENE, "animations": [{"words": "The heart pumps blood.", "mood": "calm", "events": []}]}
    maker_service.write_words(settings=settings, scene=scene, tool_use="", language="de")

    prompt = fake_host.request_list[0]["messages"][-1]["content"]
    assert "1. The heart pumps blood." in prompt
    assert "exactly 1 sentence in German" in prompt


def test_no_language_host_set_says_so_in_plain_words():
    with pytest.raises(StudioHostError, match="No language model host is set"):
        maker_service.write_words(settings=_no_host_settings(), scene=SCENE, tool_use="", language="en")


def test_a_language_host_that_does_not_answer_says_where_it_looked():
    dead = maker_service.MakerSettings(**{**_no_host_settings().__dict__, "language_url": DEAD_URL})
    with pytest.raises(StudioHostError, match=r"No language model host answers at http://127.0.0.1:1/v1"):
        maker_service.write_words(settings=dead, scene=SCENE, tool_use="", language="en")


def test_the_settings_come_from_the_environment_and_a_host_with_no_address_stays_empty():
    read = maker_service.read_maker_settings(environment={"MVS_LM_URL": "http://host:1234/v1/", "MVS_LM_MODEL": "m",
                                                          "MVS_PICTURE_URL": "http://pic:9/v1", "MVS_HOST_TIMEOUT_S": "7"})

    assert (read.language_url, read.language_model, read.picture_url, read.timeout_s) == ("http://host:1234/v1", "m",
                                                                                          "http://pic:9/v1", 7.0)
    assert maker_service.read_maker_settings(environment={}).picture_url == ""


def test_a_picture_is_drawn_at_the_videos_shape_and_kept_in_the_project(fake_host, settings, tmp_path):
    made = maker_service.make_picture(settings=settings, project_dir=tmp_path / "heart", prompt="a red heart on a table",
                                      resolution=[1080, 1920])
    again = maker_service.make_picture(settings=settings, project_dir=tmp_path / "heart", prompt="a red heart on a table",
                                       resolution=[1920, 1080])

    assert fake_host.request_list[0]["size"] == "576x1024" and fake_host.request_list[1]["size"] == "1024x576"
    assert fake_host.request_list[0]["prompt"] == "a red heart on a table"
    assert made["file"] != again["file"], "drawing again gives another picture"
    assert (tmp_path / "heart" / "media" / made["file"]).read_bytes().startswith(b"\x89PNG")
    assert made["url"] == f"api/projects/heart/media/{made['file']}"


def test_a_face_is_drawn_square_from_the_description_with_the_avatars_form(fake_host, settings, tmp_path):
    made = maker_service.make_face(settings=settings, project_dir=tmp_path / "heart",
                                   description="a man of 40 with a grey beard")

    sent = fake_host.request_list[0]
    assert sent["size"] == "512x512"
    assert "a man of 40 with a grey beard" in sent["prompt"] and "mouth closed" in sent["prompt"]
    assert made["file"].startswith("face-") and made["prompt"] == "a man of 40 with a grey beard"


def test_no_picture_host_set_and_an_empty_prompt_say_what_to_do(settings, tmp_path):
    with pytest.raises(StudioHostError, match="No picture host is set"):
        maker_service.make_picture(settings=_no_host_settings(), project_dir=tmp_path, prompt="a heart", resolution=[])
    with pytest.raises(StudioRequestError, match="Write what the picture should show"):
        maker_service.make_picture(settings=settings, project_dir=tmp_path, prompt="  ", resolution=[])
    with pytest.raises(StudioRequestError, match="Describe the person"):
        maker_service.make_face(settings=settings, project_dir=tmp_path, description="")


def test_the_voice_is_asked_of_the_speech_host_in_the_faces_own_voice_and_made_once(tmp_path, speech_host):
    project_dir = tmp_path / "heart"
    first = maker_service.make_voice(project_dir=project_dir, text="The heart pumps blood around the body.",
                                     face="young-man-finn", voice="", language="en")
    second = maker_service.make_voice(project_dir=project_dir, text="The heart pumps blood around the body.",
                                      face="young-man-finn", voice="", language="en")

    assert first["voice"] == "bm_lewis", "young-man-finn is kept with Kokoro's bm_lewis"
    assert 1.5 < first["seconds"] < 8
    wav_bytes = (project_dir / "media" / first["file"]).read_bytes()
    assert wav_bytes[:4] == b"RIFF" and len(wav_bytes) > 40000
    assert second["file"] == first["file"]
    asked_list = [request for request in speech_host.request_list if request["path"].endswith("/audio/speech")]
    assert len(asked_list) == 1, "the same words in the same voice were asked of the host once"
    assert asked_list[0]["model"] == "kokoro" and asked_list[0]["voice"] == "bm_lewis" and asked_list[0]["input"].startswith("The heart")


def test_the_voice_the_project_chose_is_spoken_instead_of_the_faces_own(tmp_path, speech_host):
    made = maker_service.make_voice(project_dir=tmp_path / "heart", text="The heart pumps blood around the body.",
                                    face="young-man-finn", voice="am_eric", language="en")

    assert made["voice"] == "am_eric", "the project's chosen voice wins over the face's bm_lewis"
    asked_list = [request for request in speech_host.request_list if request["path"].endswith("/audio/speech")]
    assert asked_list[-1]["voice"] == "am_eric"


def test_a_pocket_tts_voice_is_asked_of_the_pocket_english_model_not_of_kokoro(tmp_path, speech_host):
    made = maker_service.make_voice(project_dir=tmp_path / "heart", text="The heart pumps blood around the body.",
                                    face="", voice="pocket-jean", language="en")

    assert made["voice"] == "pocket-jean"
    asked_list = [request for request in speech_host.request_list if request["path"].endswith("/audio/speech")]
    assert asked_list[-1]["model"] == "pocket_en" and asked_list[-1]["voice"] == "pocket-jean"


def test_a_voice_with_its_speech_model_in_front_is_asked_of_that_model_and_a_saved_sound_goes_with_it(tmp_path, speech_host):
    for chosen, model, voice in [("zonos3:default_34370fd91e3484ef", "zonos3", "default_34370fd91e3484ef"),
                                 ("zonos3:clone:mum", "zonos3", "clone:mum"), ("chatterbox:", "chatterbox", "")]:
        made = maker_service.make_voice(project_dir=tmp_path / "heart", text="The heart pumps blood around the body.", face="",
                                        voice=chosen, language="en")

        assert made["voice"] == chosen
        asked = [request for request in speech_host.request_list if request["path"].endswith("/audio/speech")][-1]
        assert asked["model"] == model and asked["voice"] == voice, f"{chosen} is asked of {model} as {voice!r}"


def test_a_project_saved_with_a_qwen3_tts_voice_is_refused_with_one_plain_sentence_and_asks_no_model(tmp_path, speech_host):
    # A project made before Qwen3-TTS was removed keeps its voice `qwen3-tts:Ryan`: the voice is refused by name, never spoken
    # by another model, and the voice server is never asked.
    asked_before = len(speech_host.request_list)

    with pytest.raises(StudioHostError, match=r"The fast voice cannot be made: the narration engine 'qwen3-tts' was removed: "
                                              r"Qwen3-TTS is not recommended and is never used"):
        maker_service.make_voice(project_dir=tmp_path / "heart", text="The heart pumps blood around the body.", face="",
                                 voice="qwen3-tts:Ryan", language="en")
    assert len(speech_host.request_list) == asked_before


def test_a_locked_cloning_model_reaches_the_page_as_one_plain_sentence_with_no_url_and_no_trace(tmp_path, speech_host):
    # Defect guarded: the voice that copies a recording needs a model Hugging Face locks until the token accepted its terms;
    # the server's refusal came back as "http://...:8791/v1/audio/speech answered HTTP 500: NarrationUnavailable: ...", which
    # is no sentence for the page. The page shows the sentence alone.
    speech_host.speech_refusal = ("NarrationUnavailable: This voice copies a recording; its model is locked on Hugging Face "
                                  "until your token may read gated models (accept the terms at huggingface.co/kyutai/pocket-tts, "
                                  "then log in there)")
    with pytest.raises(StudioHostError) as refused:
        maker_service.make_voice(project_dir=tmp_path / "heart", text="The heart pumps blood.", face="", voice="pocket-copy",
                                 language="en")

    message = str(refused.value)
    assert "its model is locked on Hugging Face until your token may read gated models" in message
    assert not message.endswith("..") and "HTTP 500" not in message and "http://" not in message and "Traceback" not in message and "NarrationUnavailable" not in message


def test_the_voice_says_which_setting_is_missing_when_no_speech_host_is_named(tmp_path):
    sys.path.insert(0, str(maker_service.repo_paths.D2V_DIR / "src"))
    import config
    saved_providers = config.settings.providers
    config.settings.providers = config.Settings(**{"providers": {"speech": {"url": ""}}}).providers
    try:
        with pytest.raises(StudioHostError, match="providers.speech.url"):
            maker_service.make_voice(project_dir=tmp_path, text="The heart", face="", voice="", language="en")
    finally:
        config.settings.providers = saved_providers


def test_the_fast_voice_refuses_what_it_cannot_speak_in_plain_words(tmp_path):
    with pytest.raises(StudioRequestError, match="speaks English only"):
        maker_service.make_voice(project_dir=tmp_path, text="Das Herz", face="", voice="", language="de")
    with pytest.raises(StudioRequestError, match="no words to speak"):
        maker_service.make_voice(project_dir=tmp_path, text=" ", face="", voice="", language="en")


def test_a_file_outside_the_media_folder_or_of_another_kind_is_not_served(tmp_path):
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    (media_dir / "picture-0123456789abcdef.png").write_bytes(b"png")
    (tmp_path / "project.json").write_text("{}", encoding="utf-8")

    assert maker_service.find_media_file(project_dir=tmp_path, file_name="picture-0123456789abcdef.png") == \
        media_dir / "picture-0123456789abcdef.png"
    for name in ("../project.json", "project.json", "picture-0123456789abcdef.gif", "picture-missing.png"):
        with pytest.raises(StudioRequestError):
            maker_service.find_media_file(project_dir=tmp_path, file_name=name)


def test_a_photo_kept_under_its_own_name_is_served_to_the_live_view_defect(tmp_path):
    # The defect: a scene naming `resource:2022-portrait.jpg` showed an empty live view ("This scene cannot be drawn"),
    # because only names the Studio makes itself (`picture-<16 letters>.jpg`) were served from the media folder.
    # The fix: every picture, sound and film of the media folder is served by its plain file name, never by a path.
    media_dir = tmp_path / "media"
    (media_dir / "deeper").mkdir(parents=True)
    for name in ("2022-portrait.jpg", "1993_film.still.png", "pigs-tale.mp4", "notes.txt", ".hidden.jpg", "deeper/inner.jpg"):
        (media_dir / name).write_bytes(b"content")
    (tmp_path / "outside.jpg").write_bytes(b"content")

    for name in ("2022-portrait.jpg", "1993_film.still.png", "pigs-tale.mp4"):
        assert maker_service.find_media_file(project_dir=tmp_path, file_name=name) == media_dir / name
    for name in ("../outside.jpg", "deeper/inner.jpg", "..\\outside.jpg", ".hidden.jpg", "notes.txt", ""):
        with pytest.raises(StudioRequestError):
            maker_service.find_media_file(project_dir=tmp_path, file_name=name)


# ---- through the server's API --------------------------------------------------------------------------------------

def _serve(tmp_path, settings):
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(USERS), encoding="utf-8")
    server = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=projects_dir, users_file=users_file,
                                        maker_settings=settings)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    return server


def _call(server, path, method="GET", body=None, user="admin", headers=None):
    base = f"http://127.0.0.1:{server.server_address[1]}"
    login = urllib.request.Request(f"{base}/api/login", method="POST", headers={"Content-Type": "application/json"},
                                   data=json.dumps({"user": user, "password": USERS[user]}).encode("utf-8"))
    with urllib.request.urlopen(login) as response:
        cookie = response.headers["Set-Cookie"].split(";")[0]
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(f"{base}/api/{path}", data=data, method=method,
                                     headers={"Content-Type": "application/json", "Cookie": cookie, **(headers or {})})
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read()
            return response.status, response.headers["Content-Type"], raw
    except urllib.error.HTTPError as error:
        return error.code, error.headers["Content-Type"], error.read()


@pytest.fixture
def served(tmp_path, built_page, settings, speech_host):
    server = _serve(tmp_path=tmp_path, settings=settings)
    _call(server, "projects", "POST", {"name": "Heart", "kind": "short"})
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def test_the_api_writes_words_makes_a_voice_a_picture_and_a_face_and_serves_the_made_files(served):
    status, _, raw = _call(served, "make/words", "POST", {"folder": "heart", "scene": SCENE})
    assert status == 200 and len(json.loads(raw)["sentences"]) == 2

    status, _, raw = _call(served, "make/picture", "POST", {"folder": "heart", "prompt": "a red heart"})
    picture = json.loads(raw)
    assert status == 200
    status, content_type, raw = _call(served, picture["url"].removeprefix("api/"))
    assert (status, content_type) == (200, "image/png") and raw.startswith(b"\x89PNG")

    status, _, raw = _call(served, "make/face", "POST", {"folder": "heart", "prompt": "a woman with short hair"})
    assert status == 200 and json.loads(raw)["file"].startswith("face-")

    status, _, raw = _call(served, "make/voice", "POST", {"folder": "heart", "text": "The heart beats.", "language": "en"})
    voice = json.loads(raw)
    assert status == 200 and voice["voice"] == "bf_emma"
    status, content_type, raw = _call(served, voice["url"].removeprefix("api/"))
    assert (status, content_type) == (200, "audio/wav") and raw[:4] == b"RIFF"


def test_an_own_screenshot_is_kept_as_it_is_under_its_file_name_and_served_back(served):
    screenshot = b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 40
    body = {"folder": "heart", "name": "haiku-02-small-auto-pc.png", "data": base64.b64encode(screenshot).decode("ascii")}

    status, _, raw = _call(served, "make/own-picture", "POST", body)
    kept = json.loads(raw)
    assert status == 200 and kept["prompt"] == "haiku-02-small-auto-pc.png" and kept["file"].startswith("picture-")
    status, content_type, raw = _call(served, kept["url"].removeprefix("api/"))
    assert (status, content_type, raw) == (200, "image/png", screenshot)


def test_the_same_file_added_twice_is_kept_once_defect(tmp_path):
    # Defect: a photo added five times filled the project's list with five files of the same picture.
    # Fix: a file whose bytes the project holds already gives that file back.
    data = base64.b64encode(b"\x89PNG\r\n\x1a\n" + bytes(range(256))).decode("ascii")
    other = base64.b64encode(b"\x89PNG\r\n\x1a\n" + bytes(reversed(range(256)))).decode("ascii")

    first = maker_service.keep_own_picture(project_dir=tmp_path, name="rome.png", data_base64=data)
    again = maker_service.keep_own_picture(project_dir=tmp_path, name="rome.png", data_base64=data)
    second = maker_service.keep_own_picture(project_dir=tmp_path, name="oslo.png", data_base64=other)

    assert again["file"] == first["file"] != second["file"]
    assert len(list((tmp_path / maker_service.MEDIA_DIR_NAME).iterdir())) == 2


def test_an_own_screen_recording_is_kept_and_served_back_in_the_part_the_player_asks_for(served):
    recording = (repo_paths.REPO_ROOT / "assets" / "samples" / "screen-recording.mp4").read_bytes()
    body = {"folder": "heart", "name": "walk-haiku-pc.mp4", "data": base64.b64encode(recording).decode("ascii")}

    status, _, raw = _call(served, "make/own-recording", "POST", body)
    kept = json.loads(raw)
    assert status == 200 and kept["prompt"] == "walk-haiku-pc.mp4" and kept["file"].startswith("recording-")
    status, content_type, raw = _call(served, kept["url"].removeprefix("api/"))
    assert (status, content_type, raw) == (200, "video/mp4", recording)
    status, _, raw = _call(served, kept["url"].removeprefix("api/"), headers={"Range": "bytes=100-199"})
    assert (status, raw) == (206, recording[100:200]), "a player moves inside a recording by asking for one part of it"


def test_an_own_file_that_is_no_recording_is_refused_by_its_name(tmp_path):
    with pytest.raises(StudioRequestError, match="\"shot.png\" is not an MP4 recording"):
        maker_service.keep_own_recording(project_dir=tmp_path, name="shot.png",
                                         data_base64=base64.b64encode(b"\x89PNG\r\n\x1a\n").decode("ascii"))


def test_an_own_file_that_is_no_picture_or_no_base64_is_refused_by_its_name(tmp_path):
    text_base64 = base64.b64encode(b"hello").decode("ascii")

    with pytest.raises(StudioRequestError, match="\"notes.txt\" is not a PNG or JPEG picture"):
        maker_service.keep_own_picture(project_dir=tmp_path, name="notes.txt", data_base64=text_base64)
    with pytest.raises(StudioRequestError, match="could not read \"shot.png\""):
        maker_service.keep_own_picture(project_dir=tmp_path, name="shot.png", data_base64="not base64!")


def test_the_makers_are_closed_to_a_user_who_may_not_open_the_project(served):
    status, _, _ = _call(served, "make/picture", "POST", {"folder": "heart", "prompt": "a heart"}, user="sara")
    assert status == 403
    status, _, _ = _call(served, "projects/heart/media/picture-0123456789abcdef.png", user="sara")
    assert status == 403


def test_a_missing_host_answers_503_with_the_plain_message_for_the_page(tmp_path, built_page):
    server = _serve(tmp_path=tmp_path, settings=_no_host_settings())
    try:
        _call(server, "projects", "POST", {"name": "Heart", "kind": "short"})
        status, _, raw = _call(server, "make/words", "POST", {"folder": "heart", "scene": SCENE})
        assert status == 503 and "No language model host is set" in json.loads(raw)["error"]
        status, _, raw = _call(server, "make/picture", "POST", {"folder": "heart", "prompt": "a heart"})
        assert status == 503 and "No picture host is set" in json.loads(raw)["error"]
        status, _, raw = _call(server, "make/nothing", "POST", {"folder": "heart"})
        assert status == 400
    finally:
        server.shutdown()
        server.server_close()
