"""Speech through a model server: `tts_service.speak_animation` sends the animation to `providers.speech.url` as `POST
/v1/audio/speech` and caches what comes back under the URL and the request. mvs-sp is the server that answers it; here the
tests' stand-in for it does, and every engine is a stand-in too: no model is loaded."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import threading
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import config
from model_server import endpoint_replies
from model_server import http_server
from model_server.host_device import HostDeviceSpec
from model_server.host_handles import HostHandles
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models import speech_engine_names
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import model_endpoint_client
from services import saved_voice_service
from services import speech_wire_service
from services import stock_voice_service
from services import tts_service


class _StandInEngine:
    """A voice that writes down every call it is given and answers a half second of a tone."""

    def __init__(self) -> None:
        self.call_list: list[dict] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.call_list.append({"text": text, "voice": voice, "speed": speed, "language": language, "mood": mood})

        return model_server_fakes.build_tone(seconds=0.5), model_server_fakes.SAMPLE_RATE


class _Seams:
    """The engines, the cache folder, the narration and the provider settings a test replaces, put back by `restore`."""

    def __init__(self,
                 engine_dict: dict,
                 language_engine: str,
                 speech_url: str) -> None:
        self.saved_engine_dict = {name: model_server_fakes.SPEAKER_DICT[name] for name in engine_dict}
        self.saved_cache_dir = tts_service.CACHE_DIR
        self.saved_narration = config.settings.narration
        self.saved_providers = config.settings.providers
        model_server_fakes.SPEAKER_DICT.update(engine_dict)
        tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
        config.settings.narration = self.saved_narration.model_copy(update={"engines": {"en": language_engine},
                                                                            "voices": {"en": "voice-one"},
                                                                            "word_speakers": {}})
        self.use_url(speech_url)

    def use_url(self,
                speech_url: str) -> None:
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": speech_url}}}).providers

    def restore(self) -> None:
        model_server_fakes.SPEAKER_DICT.update(self.saved_engine_dict)
        tts_service.CACHE_DIR = self.saved_cache_dir
        config.settings.narration = self.saved_narration
        config.settings.providers = self.saved_providers


def _build_wav_with_silent_edges() -> bytes:
    silence = np.zeros(model_server_fakes.SAMPLE_RATE, dtype=np.float32)
    samples = np.concatenate([silence, model_server_fakes.build_tone(seconds=0.5), silence])
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=samples, samplerate=model_server_fakes.SAMPLE_RATE, format="WAV", subtype="PCM_16")

    return buffer.getvalue()


def _read_seconds(wav_path: Path) -> float:
    samples, rate = soundfile.read(file=wav_path)

    return len(samples) / rate


def _build_wav_server() -> model_server_fakes.StandInServer:
    return model_server_fakes.StandInServer(status=200, content_type="audio/wav", body=_build_wav_with_silent_edges())


def test_an_animation_is_sent_to_the_speech_url_as_an_openai_speech_request_and_comes_back_trimmed():
    # Defect: the program could only speak with an engine loaded on the same machine, so a container with no GPU had no
    # voice. Fix: with `providers.speech.url` set, `speak_animation` asks that server for the animation.
    server = _build_wav_server()
    engine = _StandInEngine()
    seams = _Seams(engine_dict={"kokoro": engine}, language_engine="kokoro", speech_url=server.build_url())
    try:
        with model_server_fakes.serving(server):
            animation_path = tts_service.speak_animation(text="A small doodle waves.", language="en", mood="calm")
    finally:
        seams.restore()
    request = server.request_list[0]
    body = json.loads(request.body)
    harness.check("the path is /v1/audio/speech by POST", (request.method, request.path) == ("POST", "/v1/audio/speech"),
                  str((request.method, request.path)))
    harness.check("the body names the engine as the model, the voice, the text, the speed, WAV and the language",
                  body == {"model": "kokoro", "voice": "voice-one", "input": "A small doodle waves.",
                           "speed": config.settings.narration.language_speeds.get("en", config.settings.narration.speed),
                           "response_format": "wav", "language": "en"}, str(body))
    harness.check("the engine on this machine was not used", engine.call_list == [], str(engine.call_list))
    seconds = _read_seconds(animation_path)
    harness.check("the 2.5 second answer is trimmed of its silent edges", 0.5 <= seconds < 1.0, str(seconds))


def test_the_mood_and_chatterbox_delivery_go_in_the_body_only_for_the_engines_that_act_them():
    server = _build_wav_server()
    seams = _Seams(engine_dict={"pocket": _StandInEngine(), "chatterbox": _StandInEngine()},
                   language_engine="pocket", speech_url=server.build_url())
    try:
        with model_server_fakes.serving(server):
            tts_service.speak_animation(text="One.", language="en", mood="excited")
            config.settings.narration = config.settings.narration.model_copy(update={"engines": {"en": "chatterbox"}})
            tts_service.speak_animation(text="Two.", language="en", mood="calm")
    finally:
        seams.restore()
    pocket_body, chatterbox_body = (json.loads(request.body) for request in server.request_list)
    calm = config.settings.narration.chatterbox_moods["calm"]
    harness.check("pocket's body carries the mood as `instructions`", pocket_body.get("instructions") == "excited",
                  str(pocket_body))
    harness.check("chatterbox's body carries the delivery of its mood",
                  chatterbox_body.get("exaggeration") == calm.exaggeration and chatterbox_body.get("cfg_weight") == calm.cfg_weight
                  and chatterbox_body.get("instructions") == "calm", str(chatterbox_body))


def test_the_animation_is_cached_under_the_url_and_the_whole_request():
    first_server, second_server = _build_wav_server(), _build_wav_server()
    seams = _Seams(engine_dict={"pocket": _StandInEngine()}, language_engine="pocket", speech_url=first_server.build_url())
    try:
        with model_server_fakes.serving(first_server), model_server_fakes.serving(second_server):
            first = tts_service.speak_animation(text="Same.", language="en", mood="calm")
            again = tts_service.speak_animation(text="Same.", language="en", mood="calm")
            tts_service.speak_animation(text="Same.", language="en", mood="excited")
            tts_service.speak_animation(text="Other.", language="en", mood="calm")
            seams.use_url(second_server.build_url())
            other_url = tts_service.speak_animation(text="Same.", language="en", mood="calm")
    finally:
        seams.restore()
    harness.check("the same animation asked twice is one request and one file",
                  len(first_server.request_list) == 3 and first == again, str(len(first_server.request_list)))
    harness.check("a new mood and a new text are new requests", len(first_server.request_list) == 3,
                  str(len(first_server.request_list)))
    harness.check("a new URL is a new request and a new file",
                  len(second_server.request_list) == 1 and other_url != first, str(len(second_server.request_list)))


def test_a_server_that_refuses_or_answers_no_audio_is_named_by_its_url_and_status():
    refusing = model_server_fakes.build_json_server(status=500, answer={"error": {"message": "out of memory"}})
    not_audio = model_server_fakes.StandInServer(status=200, content_type="audio/wav", body=b"not a wav file")
    seams = _Seams(engine_dict={"pocket": _StandInEngine()}, language_engine="pocket", speech_url=refusing.build_url())
    try:
        with model_server_fakes.serving(refusing), model_server_fakes.serving(not_audio):
            for server, status, wanted in ((refusing, 500, "out of memory"), (not_audio, 200, "not a WAV")):
                seams.use_url(server.build_url())
                try:
                    tts_service.speak_animation(text="Hello.", language="en")
                    harness.check(f"{wanted!r} raises", False, "a file was made")
                except ModelEndpointError as refused:
                    harness.check(f"the error holds the URL, the status {status} and {wanted!r}",
                                  refused.status == status and wanted in str(refused)
                                  and f"{server.build_url()}/audio/speech" in str(refused), str(refused))
    finally:
        seams.restore()


def test_with_no_speech_url_the_program_does_not_speak_and_names_the_setting_to_fill():
    engine = _StandInEngine()
    seams = _Seams(engine_dict={"kokoro": engine}, language_engine="kokoro", speech_url="")
    message = ""
    try:
        tts_service.speak_animation(text="Local.", language="en", mood="calm")
    except tts_service.NarrationUnavailable as unavailable:
        message = str(unavailable)
    finally:
        seams.restore()
    harness.check("the message names the setting to fill", "providers.speech.url" in message, message)
    harness.check("the engine on this machine was not called", engine.call_list == [], str(engine.call_list))


def test_the_speech_body_is_written_and_read_by_one_pair_of_functions_and_a_bad_body_is_refused_by_field():
    request = SpeechRequest(engine="chatterbox", voice="v", text="Hi.", speed=1.1, language="en", mood="calm",
                            exaggeration=0.4, cfg_weight=0.6)
    body = speech_wire_service.build_speech_request_body(request=request, model="chatterbox")
    harness.check("what one side writes the other reads back whole",
                  speech_wire_service.read_speech_request_body(body=json.loads(json.dumps(body))) == request, str(body))
    for name, broken, field in (("no text", {**body, "input": ""}, "input"), ("no voice", {**body, "voice": None}, "voice"),
                                ("a text speed", {**body, "speed": "fast"}, "speed"),
                                ("an mp3 format", {**body, "response_format": "mp3"}, "response_format")):
        try:
            speech_wire_service.read_speech_request_body(body=broken)
            harness.check(f"{name} is refused", False, "it was read")
        except SpeechRequestRefusedError as refused:
            harness.check(f"{name} is refused by the field {field!r}", field in str(refused), str(refused))


def _build_test_server(engine: _StandInEngine) -> http_server.ModelServer:
    handles = HostHandles(speech_engine_name_list=["kokoro", "pocket"],
                          speak=lambda request: engine(text=request.text, voice=request.voice, speed=request.speed,
                                                       language=request.language, mood=request.mood))
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None                            # the request lines are not the test's output

    return server


def test_the_server_lists_its_models_and_speaks_a_request_and_refuses_what_it_cannot_serve():
    engine = _StandInEngine()
    server = _build_test_server(engine)
    with model_server_fakes.serving(server):
        endpoint = ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=10)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        harness.check("GET /v1/models lists the two speech models",
                      [model["id"] for model in listed["data"]] == ["kokoro", "pocket"] and listed["object"] == "list",
                      str(listed))
        good = {"model": "kokoro", "voice": "v", "input": "Hi.", "speed": 1.0, "response_format": "wav", "language": "en"}
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/speech", body=good)
        samples, rate = soundfile.read(file=io.BytesIO(wav))
        harness.check("POST /v1/audio/speech answers a WAV of the engine's samples",
                      rate == model_server_fakes.SAMPLE_RATE and len(samples) == rate // 2, str((rate, len(samples))))
        harness.check("the engine got the request's text, voice, speed and language",
                      engine.call_list == [{"text": "Hi.", "voice": "v", "speed": 1.0, "language": "en", "mood": ""}],
                      str(engine.call_list))
        for name, path, body, status, wanted in (("an unknown model", "audio/speech", {**good, "model": "x"}, 404, "'x'"),
                                                 ("a missing voice", "audio/speech", {**good, "voice": ""}, 400, "voice"),
                                                 ("an unknown path", "audio/nothing", good, 404, "/v1/audio/nothing")):
            try:
                model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=path, body=body)
                harness.check(f"{name} is refused", False, "it was served")
            except ModelEndpointError as refused:
                harness.check(f"{name} is refused with HTTP {status} and {wanted!r}",
                              refused.status == status and wanted in str(refused), str(refused))


def test_a_body_that_is_not_json_is_refused_and_an_engine_that_fails_answers_500_with_its_message():
    def failing(request: SpeechRequest) -> tuple[np.ndarray, int]:
        raise RuntimeError("the voice file is missing")

    messages: list[str] = []
    server = http_server.build_model_server(host="127.0.0.1", port=0,
                                            handles=HostHandles(speech_engine_name_list=["kokoro"], speak=failing),
                                            device=HostDeviceSpec("cpu", "cpu"))
    server.log = messages.append
    with model_server_fakes.serving(server):
        url = f"http://127.0.0.1:{server.server_address[1]}/v1/audio/speech"
        for name, data, status, wanted in (("text", b"not json", 400, "not JSON"),
                                           ("a list", b"[1]", 400, "JSON object"),
                                           ("a good request to a failing engine",
                                            json.dumps({"model": "kokoro", "voice": "v", "input": "Hi.",
                                                        "language": "en"}).encode(), 500, "the voice file is missing")):
            endpoint = ModelEndpointSpec(base_url=url.rsplit("/audio/speech", 1)[0], api_key_env="", timeout_s=10)
            try:
                model_endpoint_client._send(endpoint=endpoint, path="audio/speech", body=data,
                                            content_type="application/json")
                harness.check(f"{name} is refused", False, "it was served")
            except ModelEndpointError as refused:
                harness.check(f"{name}: HTTP {status} and {wanted!r}", refused.status == status and wanted in str(refused),
                              str(refused))
    harness.check("the failing engine's trace is in the server's own log",
                  any("the voice file is missing" in message and "Traceback" in message for message in messages),
                  str(messages)[:200])


def test_a_request_is_spoken_while_the_model_lock_is_held():
    held: list[bool] = []
    lock = threading.Lock()

    def speak(request: SpeechRequest) -> tuple[np.ndarray, int]:
        held.append(lock.locked())

        return model_server_fakes.build_tone(seconds=0.1), model_server_fakes.SAMPLE_RATE

    body = json.dumps({"model": "kokoro", "voice": "v", "input": "Hi.", "language": "en"}).encode()
    reply = endpoint_replies.build_speech_reply(request_body=body, speech_engine_name_list=["kokoro"], speak=speak,
                                                model_lock=lock)
    harness.check("the engine ran with the lock held, so two requests never use a model together",
                  held == [True] and reply.status == 200, str((held, reply.status)))
    harness.check("the lock is free after the request", not lock.locked())


@contextlib.contextmanager
def _narration_with(**update):
    """The narration settings with `update` set (snake_case field names) for the length of the block."""

    saved = config.settings.narration
    config.settings.narration = saved.model_copy(update=update)
    try:
        yield
    finally:
        config.settings.narration = saved


def test_qwen3_tts_is_removed_and_a_name_an_earlier_run_saved_is_refused_by_name_with_the_reason():
    # Qwen3-TTS was removed: it is not recommended and is never used. An earlier run saved its engine as a language's engine and
    # in front of a project's voice; each is refused with one sentence naming the engine and the reason, never spoken by another
    # engine.
    harness.check("the engine is no longer in the program", "qwen3-tts" not in speech_engine_names.ENGINE_NAMES,
                  str(sorted(speech_engine_names.ENGINE_NAMES)))
    harness.check("its stock voices are no longer listed",
                  stock_voice_service.list_stock_voices(engine="qwen3-tts") == [], "the voice file still lists them")
    saved_engine_dict = config.settings.narration.engines
    saved_voice_dict = config.settings.narration.voices
    config.settings.narration.engines = {"en": "qwen3-tts"}
    config.settings.narration.voices = {"en": "Ryan"}
    try:
        tts_service.find_voice("en")
        harness.check("a language set to the removed engine is refused", False, "it was found")
    except tts_service.NarrationUnavailable as refused:
        harness.check("a language set to the removed engine is refused, naming it and the reason",
                      "'qwen3-tts' was removed" in str(refused) and "never used" in str(refused), str(refused))
    finally:
        config.settings.narration.engines = saved_engine_dict
        config.settings.narration.voices = saved_voice_dict
    for voice_text in ("qwen3-tts:Ryan", "qwen3-tts:"):
        try:
            tts_service.split_engine_voice(voice_text)
            harness.check(f"the project's voice {voice_text!r} is refused", False, "it was read")
        except tts_service.NarrationUnavailable as refused:
            harness.check(f"the project's voice {voice_text!r} is refused, naming the engine and the reason",
                          "'qwen3-tts' was removed" in str(refused) and "never used" in str(refused), str(refused))
    harness.check("a voice of another engine still reads", tts_service.split_engine_voice("zonos3:Wyatt") == ("zonos3", "Wyatt"))


def test_the_stock_list_holds_the_voices_of_zonos3():
    harness.check("the stock list holds the 27 voices of ZONOS3-Mini",
                  len(stock_voice_service.list_stock_voices(engine="zonos3")) == 27)


def test_a_voice_that_names_its_engine_is_asked_of_that_engine_whatever_the_language_has_and_a_saved_sound_goes_with_it():
    case_list = (("zonos3:Wyatt", "zonos3", "Wyatt"), ("velvet:alba", "velvet", "alba"), ("bf_emma", "", "bf_emma"),
                 ("clone:mum", "", "clone:mum"), ("chatterbox:clone:mum@1.1", "chatterbox", "clone:mum@1.1"),
                 ("pocket-jean@1.2", "", "pocket-jean@1.2"), ("stranger:voice", "", "stranger:voice"))
    for voice, expected_engine, expected_rest in case_list:
        found = tts_service.split_engine_voice(voice)
        harness.check(f"{voice!r} is the engine {expected_engine!r} and the voice {expected_rest!r}",
                      found == (expected_engine, expected_rest), str(found))
    server = _build_wav_server()
    seams = _Seams(engine_dict={"kokoro": _StandInEngine()}, language_engine="kokoro", speech_url=server.build_url())
    try:
        with model_server_fakes.serving(server):
            tts_service.speak_animation(text="One.", language="en", mood="curious", voice="zonos3:Wyatt")
            tts_service.speak_animation(text="Two.", language="en", mood="calm", voice="chatterbox:clone:mum")
            harness.check("the narrator voice that names an engine is kept as it is, and names its engine",
                          tts_service.find_narrator_voice(language="en", face_voice="velvet:alba") == "velvet:alba"
                          and tts_service.find_final_engine(voice="zonos3:Wyatt", language="en") == "zonos3")
    finally:
        seams.restore()
    first, second = (json.loads(request.body) for request in server.request_list)
    harness.check("the server is asked as model zonos3 for the voice Wyatt with the mood as instructions",
                  (first["model"], first["voice"], first["instructions"]) == ("zonos3", "Wyatt", "curious"), str(first))
    harness.check("a Chatterbox copy of a saved sound is asked as model chatterbox, with its delivery",
                  (second["model"], second["voice"], second.get("exaggeration")) == ("chatterbox", "clone:mum",
                                                                                     config.settings.narration.chatterbox_moods["calm"].exaggeration),
                  str(second))


def _list_saved_sounds() -> list[dict]:
    """Stands in for mvs-sp's list of voices: one entry per saved sound of the folder the settings name."""

    return [{"id": f"clone:{path.stem}", "kind": "saved", "engine_list": ["chatterbox", "velvet", "zonos3"]}
            for path in sorted(Path(config.settings.narration.saved_voices_dir).glob("*.wav"))]


def test_a_sound_is_saved_through_the_server_and_listed_and_a_form_without_a_name_is_refused():
    saved_dir = Path(tempfile.mkdtemp())
    handles = HostHandles(speech_engine_name_list=["zonos3"], list_voices=_list_saved_sounds,
                          save_voice=saved_voice_service.save_voice)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None
    with _narration_with(saved_voices_dir=str(saved_dir)), model_server_fakes.serving(server):
        endpoint = ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=10)
        before = model_endpoint_client.get_json(endpoint=endpoint, path="voices")
        saved = model_endpoint_client.send_multipart(endpoint=endpoint, path="voices", field_dict={"name": "mum"},
                                                     file_dict={"file": MultipartFileSpec(file_name="mum.wav", content=b"abc",
                                                                                          media_type="audio/wav")})
        after = model_endpoint_client.get_json(endpoint=endpoint, path="voices")
        try:
            model_endpoint_client.send_multipart(endpoint=endpoint, path="voices", field_dict={"name": " ! "},
                                                 file_dict={"file": MultipartFileSpec(file_name="x.wav", content=b"abc",
                                                                                      media_type="audio/wav")})
            harness.check("a form with no usable name is refused", False, "it was saved")
        except ModelEndpointError as refused:
            harness.check("a form with no usable name is refused with HTTP 400 and the reason",
                          refused.status == 400 and "needs a name" in str(refused), str(refused))
    saved_list = [voice for voice in after["data"] if voice["kind"] == "saved"]
    harness.check("before the upload the list holds no saved sound", before["data"] == [], str(before["data"]))
    harness.check("the upload answers the voice clone:mum and the list then holds it, for chatterbox, velvet and zonos3",
                  saved == {"id": "clone:mum"} and [(voice["id"], voice["engine_list"]) for voice in saved_list]
                  == [("clone:mum", ["chatterbox", "velvet", "zonos3"])], str((saved, saved_list)))
    harness.check("the sound sits in the folder the settings name", (saved_dir / "mum.wav").read_bytes() == b"abc")


def _send_description(endpoint: ModelEndpointSpec,
                      field_dict: dict[str, str]) -> dict | ModelEndpointError:
    try:
        return model_endpoint_client.send_multipart(endpoint=endpoint, path="voices", field_dict=field_dict, file_dict={})
    except ModelEndpointError as refused:
        return refused


def test_a_voice_made_from_a_description_is_saved_and_a_form_with_no_name_or_no_describer_is_refused():
    saved_dir = Path(tempfile.mkdtemp())
    description_list: list[str] = []

    def describe_voice(description: str) -> bytes:
        description_list.append(description)
        if description == "a voice of stone":
            raise ValueError("no voice fits a voice of stone")

        return b"RIFF-voice"

    def serve(**handle_dict) -> http_server.ModelServer:
        server = http_server.build_model_server(host="127.0.0.1", port=0, device=HostDeviceSpec("cpu", "cpu"),
                                                handles=HostHandles(save_voice=saved_voice_service.save_voice,
                                                                    voice_describing_model_name="velvetvoice",
                                                                    **handle_dict))
        server.log = lambda line: None
        return server

    def endpoint_of(server: http_server.ModelServer) -> ModelEndpointSpec:
        return ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=10)

    installed, missing, no_describer = (serve(describe_voice=describe_voice),
                                        serve(describe_voice=describe_voice, missing_model_name_list=["velvetvoice"]),
                                        serve())
    with (_narration_with(saved_voices_dir=str(saved_dir)), model_server_fakes.serving(installed),
          model_server_fakes.serving(missing), model_server_fakes.serving(no_describer)):
        made = _send_description(endpoint_of(installed), {"name": "detective", "description": "a tired detective"})
        unnamed = _send_description(endpoint_of(installed), {"description": "a tired detective"})
        unfit = _send_description(endpoint_of(installed), {"name": "rock", "description": "a voice of stone"})
        empty = _send_description(endpoint_of(installed), {"name": "nothing"})
        not_installed = _send_description(endpoint_of(missing), {"name": "x", "description": "a tired detective"})
        not_offered = _send_description(endpoint_of(no_describer), {"name": "x", "description": "a tired detective"})
    harness.check("the description's voice is saved and answered as clone:detective",
                  made == {"id": "clone:detective"} and (saved_dir / "detective.wav").read_bytes() == b"RIFF-voice",
                  str(made))
    for name, refused, status, wanted in [("a description with no name", unnamed, 400, "needs a 'name'"),
                                          ("a description no voice fits", unfit, 400, "no voice fits"),
                                          ("a form with no file and no description", empty, 400, "'description'"),
                                          ("a describer that is not installed", not_installed, 503,
                                           "mvs-sp setup-model-server"),
                                          ("a server that makes no voice from a description", not_offered, 400,
                                           "send a 'file'")]:
        harness.check(f"{name} is HTTP {status} saying so", isinstance(refused, ModelEndpointError)
                      and refused.status == status and wanted in str(refused), str(refused))
    harness.check("the describer was asked only for a named voice on the server that has it",
                  description_list == ["a tired detective", "a voice of stone"], str(description_list))
