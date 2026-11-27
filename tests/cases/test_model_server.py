"""Speech through a model server: `tts_service.speak_animation` sends the animation to `providers.speech.url` as `POST
/v1/audio/speech` and caches what comes back under the URL and the request; `mvs serve-models` is the host-side server
that answers it over the program's own engines. Every engine here is a stand-in: no model is loaded."""

from __future__ import annotations

import io
import json
import tempfile
import threading
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import cli
import config
from cli import serve_models_command
from model_server import device_service
from model_server import endpoint_replies
from model_server import http_server
from model_server.host_device import HostDevice
from model_server.host_handles import HostHandles
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import model_endpoint_client
from services import speech_wire_service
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
        self.saved_engine_dict = {name: tts_service.ENGINES[name] for name in engine_dict}
        self.saved_cache_dir = tts_service.CACHE_DIR
        self.saved_narration = config.settings.narration
        self.saved_providers = config.settings.providers
        tts_service.ENGINES.update(engine_dict)
        tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
        config.settings.narration = self.saved_narration.model_copy(update={"engines": {"en": language_engine},
                                                                            "voices": {"en": "voice-one"},
                                                                            "word_speakers": {}})
        self.use_url(speech_url)

    def use_url(self,
                speech_url: str) -> None:
        config.settings.providers = config.Settings(**{"providers": {"speech": {"url": speech_url}}}).providers

    def restore(self) -> None:
        tts_service.ENGINES.update(self.saved_engine_dict)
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


def test_the_device_is_mlx_on_apple_silicon_cuda_when_torch_sees_a_card_and_else_the_cpu():
    case_list = [("Darwin", "arm64", False, HostDevice("mlx", "mps")), ("Darwin", "arm64", True, HostDevice("mlx", "mps")),
                 ("Linux", "x86_64", True, HostDevice("cuda", "cuda")), ("Windows", "AMD64", True, HostDevice("cuda", "cuda")),
                 ("Linux", "x86_64", False, HostDevice("cpu", "cpu")), ("Darwin", "x86_64", False, HostDevice("cpu", "cpu")),
                 ("Linux", "aarch64", False, HostDevice("cpu", "cpu"))]
    for system, machine, is_cuda, expected in case_list:
        found = device_service.find_device(system=system, machine=machine, is_cuda_available=is_cuda)
        harness.check(f"{system} {machine}, CUDA {is_cuda}: {expected.backend}", found == expected, str(found))
    harness.check("this machine gets one of the three", device_service.detect_device().backend in {"mlx", "cuda", "cpu"})


def _build_test_server(engine: _StandInEngine) -> http_server.ModelServer:
    handles = HostHandles(speech_engine_name_list=["kokoro", "pocket"],
                          speak=lambda request: engine(text=request.text, voice=request.voice, speed=request.speed,
                                                       language=request.language, mood=request.mood))
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDevice("cpu", "cpu"))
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
                                            device=HostDevice("cpu", "cpu"))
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


def test_serve_models_is_a_command_that_serves_the_engines_it_knows_on_the_port_it_is_given():
    args = cli.build_parser().parse_args(["serve-models", "--port", "0"])
    harness.check("the command is registered and its handler is the one in HANDLERS",
                  args.command == "serve-models" and "serve-models" in cli.HANDLERS, str(args))
    default_args = cli.build_parser().parse_args(["serve-models"])
    harness.check("the default port is 8791 and the default host is this machine only",
                  (default_args.port, default_args.host) == (8791, "127.0.0.1"), str((default_args.port, default_args.host)))
    server = serve_models_command.build_models_server(args=args, device=HostDevice("cpu", "cpu"))
    server.log = lambda line: None
    with model_server_fakes.serving(server):
        endpoint = ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=10)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
    speech_id_list = [model["id"] for model in listed["data"] if model["kind"] == "speech"]
    harness.check("it lists every engine of the program as a speech model", speech_id_list == sorted(tts_service.ENGINES),
                  str(listed))
    kind_set = {model["kind"] for model in listed["data"]}
    harness.check("it also lists the transcription and presenter models it serves, and no cut-out model",
                  {"speech", "transcription", "presenter"} <= kind_set and "cutout" not in kind_set, str(kind_set))
