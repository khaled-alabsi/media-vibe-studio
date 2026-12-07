"""Speech through a model server: `tts_service.speak_animation` sends the animation to `providers.speech.url` as `POST
/v1/audio/speech` and caches what comes back under the URL and the request; `mvs serve-models` is the host-side server
that answers it over the program's own engines. Every engine here is a stand-in: no model is loaded."""

from __future__ import annotations

import base64
import contextlib
import io
import json
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace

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
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from models.speech_request_errors import SpeechRequestRefusedError
from services import model_endpoint_client
from services import model_fetch_service
from services import qwen3_speech_service
from services import saved_voice_service
from services import speech_wire_service
from services import stock_voice_service
from services import tts_service
from services import voice_catalogue_service
from services import zonos3_speech_service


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
    server = serve_models_command.build_models_server(args=args, device=HostDevice("cpu", "cpu"), missing_model_list=[])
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
    harness.check("qwen3-tts and zonos3 are among the speech models, beside kokoro and chatterbox",
                  {"qwen3-tts", "zonos3", "kokoro", "chatterbox"} <= set(speech_id_list), str(speech_id_list))


@contextlib.contextmanager
def _narration_with(**update):
    """The narration settings with `update` set (snake_case field names) for the length of the block."""

    saved = config.settings.narration
    config.settings.narration = saved.model_copy(update=update)
    try:
        yield
    finally:
        config.settings.narration = saved


def _build_fake_qwen3_model(call_list: list[dict]) -> SimpleNamespace:
    def generate_custom_voice(text: str, speaker: str, language: str, instruct: str | None):
        call_list.append({"text": text, "speaker": speaker, "language": language, "instruct": instruct})
        yield SimpleNamespace(audio=model_server_fakes.build_tone(seconds=0.25), sample_rate=model_server_fakes.SAMPLE_RATE)
        yield SimpleNamespace(audio=model_server_fakes.build_tone(seconds=0.25), sample_rate=model_server_fakes.SAMPLE_RATE)

    return SimpleNamespace(generate_custom_voice=generate_custom_voice)


def test_every_mood_the_studio_offers_has_a_sentence_for_qwen3_tts_and_emotion_numbers_for_zonos3():
    mood_list = list(config.settings.narration.chatterbox_moods)
    harness.check("the studio's moods are the ten of chatterboxMoods", len(mood_list) == 10, str(mood_list))
    for mood in mood_list:
        sentence = qwen3_speech_service.find_instruct(mood=mood)
        controls = zonos3_speech_service.find_controls(mood=mood)
        harness.check(f"{mood}: Qwen3-TTS has a sentence and ZONOS3-Mini has numbers", bool(sentence) and bool(controls),
                      str((sentence, controls)))
    harness.check("neutral asks Qwen3-TTS for no sentence and ZONOS3-Mini for no numbers",
                  qwen3_speech_service.find_instruct(mood="neutral") is None
                  and zonos3_speech_service.find_controls(mood="neutral") == {})
    harness.check("calm is the sentence and the number the voice test used",
                  qwen3_speech_service.find_instruct(mood="calm") == "Calm and relaxed, speaking gently and evenly."
                  and zonos3_speech_service.find_controls(mood="calm") == {"emotions.serene": 4})
    for name, find_setting, key in (("Qwen3-TTS", qwen3_speech_service.find_instruct, "narration.qwen3Tts.moods.giddy"),
                                    ("ZONOS3-Mini", zonos3_speech_service.find_controls, "narration.zonos3.moods.giddy")):
        try:
            find_setting(mood="giddy")
            harness.check(f"{name} refuses a mood with no setting", False, "it was served")
        except (qwen3_speech_service.Qwen3TtsUnavailable, zonos3_speech_service.Zonos3Unavailable) as refused:
            harness.check(f"{name} refuses a mood with no setting and names the setting to fill", key in str(refused),
                          str(refused))


def test_qwen3_tts_speaks_a_speaker_in_the_sentence_of_the_mood_and_joins_the_pieces_the_model_gives():
    call_list: list[dict] = []
    saved_loader = qwen3_speech_service.load_model
    qwen3_speech_service.load_model = lambda: _build_fake_qwen3_model(call_list)
    try:
        samples, rate = tts_service.synthesize_speech(SpeechRequest(engine="qwen3-tts", voice="ryan", text="Hello there.",
                                                                    speed=1.0, language="en", mood="sad"))
        try:
            tts_service.synthesize_speech(SpeechRequest(engine="qwen3-tts", voice="Ryan", text="Merhaba.", speed=1.0,
                                                        language="tr", mood="sad"))
            harness.check("Turkish is refused", False, "it was spoken")
        except tts_service.NarrationUnavailable as refused:
            harness.check("Turkish is refused by name, since the model does not speak it", "'tr'" in str(refused), str(refused))
        try:
            tts_service.synthesize_speech(SpeechRequest(engine="qwen3-tts", voice="clone:mum", text="Hi.", speed=1.0,
                                                        language="en", mood="sad"))
            harness.check("a copied voice is refused", False, "it was spoken")
        except tts_service.NarrationUnavailable as refused:
            harness.check("a copied voice is refused, with the speakers named", "Ryan" in str(refused), str(refused))
    finally:
        qwen3_speech_service.load_model = saved_loader
    harness.check("the model got the speaker's own spelling, the language's name and the sad sentence",
                  call_list == [{"text": "Hello there.", "speaker": "Ryan", "language": "English",
                                 "instruct": "Sad and low, speaking slowly and quietly."}], str(call_list))
    harness.check("the two pieces of the model are one line at the model's rate",
                  rate == model_server_fakes.SAMPLE_RATE and len(samples) == rate // 2, str((rate, len(samples))))


def _build_zonos3_request(text: str,
                          language: str,
                          voice: str,
                          mood: str) -> SpeechRequest:
    return SpeechRequest(engine="zonos3", voice=voice, text=text, speed=1.0, language=language, mood=mood)


def test_zonos3_is_asked_for_a_stock_voice_by_its_first_name_with_the_mood_as_emotion_numbers():
    body = zonos3_speech_service.build_request_body(request=_build_zonos3_request(text="Hello there.", language="en",
                                                                                  voice="Wyatt", mood="sad"))
    harness.check("the body names the text, the English text normaliser, the stock voice's id, WAV and the sad number",
                  body == {"text": "Hello there.", "language": "en_us", "stream": False, "format": "wav", "seed": 7,
                           "speaker_embedding_id": "default_34370fd91e3484ef", "controls": {"emotions.sad": 5}}, str(body))
    neutral = zonos3_speech_service.build_request_body(request=_build_zonos3_request(text="Hi.", language="de",
                                                                                     voice="default_09d206a5b067ae71",
                                                                                     mood="neutral"))
    harness.check("neutral sends no controls, German goes on as `de`, and an id is taken as it is",
                  "controls" not in neutral and neutral["language"] == "de"
                  and neutral["speaker_embedding_id"] == "default_09d206a5b067ae71", str(neutral))
    try:
        zonos3_speech_service.build_request_body(request=_build_zonos3_request(text="Hi.", language="en", voice="Nobody",
                                                                               mood="calm"))
        harness.check("an unknown voice is refused", False, "it was served")
    except zonos3_speech_service.Zonos3Unavailable as refused:
        harness.check("an unknown voice is refused and the way to name one is said", "clone:<name>" in str(refused), str(refused))
    harness.check("the stock lists hold the nine speakers of Qwen3-TTS and the 27 voices of ZONOS3-Mini",
                  (len(stock_voice_service.list_stock_voices(engine="qwen3-tts")),
                   len(stock_voice_service.list_stock_voices(engine="zonos3"))) == (9, 27))


def test_zonos3_copies_a_saved_sound_by_its_speaker_and_speaks_through_zyphras_server():
    saved_dir = Path(tempfile.mkdtemp())
    server = model_server_fakes.StandInServer(status=200, content_type="audio/wav", body=_build_wav_with_silent_edges())
    saved_server_finder = zonos3_speech_service.find_server_url
    zonos3_speech_service.find_server_url = lambda: f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with _narration_with(saved_voices_dir=str(saved_dir)), model_server_fakes.serving(server):
            voice = saved_voice_service.save_voice(name="Mum voice!", file_name="mum.mp3", content=b"sound-bytes")
            samples, rate = tts_service.synthesize_speech(SpeechRequest(engine="zonos3", voice=voice, text="Hello.",
                                                                        speed=1.0, language="en", mood="happy"))
            try:
                tts_service.synthesize_speech(SpeechRequest(engine="zonos3", voice="clone:nobody", text="Hello.", speed=1.0,
                                                            language="en", mood="happy"))
                harness.check("a sound never saved is refused", False, "it was spoken")
            except tts_service.NarrationUnavailable as refused:
                harness.check("a sound never saved is refused, saying to upload it", "upload it first" in str(refused), str(refused))
    finally:
        zonos3_speech_service.find_server_url = saved_server_finder
    request = server.request_list[0]
    body = json.loads(request.body)
    harness.check("the voice's name is made safe and the saved file keeps its type", voice == "clone:Mum-voice"
                  and [path.name for path in saved_dir.iterdir()] == ["Mum-voice.mp3"], str(voice))
    harness.check("the request goes to /v2/generate of Zyphra's server", request.path == "/v2/generate", request.path)
    harness.check("the body carries the saved sound as base64 and asks for the speaker's copy, with the happy number",
                  base64.b64decode(body["speaker_audio_base64"]) == b"sound-bytes" and body["speaker_mode"] == "embedding"
                  and body["controls"] == {"emotions.happy": 3} and "speaker_embedding_id" not in body, str(body)[:200])
    harness.check("the answer's samples come back at the server's rate", rate == model_server_fakes.SAMPLE_RATE
                  and len(samples) > rate, str((rate, len(samples))))


def test_a_voice_that_names_its_engine_is_asked_of_that_engine_whatever_the_language_has_and_a_saved_sound_goes_with_it():
    case_list = (("zonos3:Wyatt", "zonos3", "Wyatt"), ("qwen3-tts:Ryan", "qwen3-tts", "Ryan"), ("bf_emma", "", "bf_emma"),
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
                          tts_service.find_narrator_voice(language="en", face_voice="qwen3-tts:Ryan") == "qwen3-tts:Ryan"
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


def test_a_sound_is_saved_through_the_server_listed_with_the_stock_voices_and_a_form_without_a_name_is_refused():
    saved_dir = Path(tempfile.mkdtemp())
    handles = HostHandles(speech_engine_name_list=["zonos3"], list_voices=voice_catalogue_service.list_voices,
                          save_voice=saved_voice_service.save_voice)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDevice("cpu", "cpu"))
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
    harness.check("before the upload the list holds the 63 stock voices (Qwen3-TTS 9, ZONOS3-Mini 27, VelvetVoice 27) "
                  "and no saved sound",
                  len(before["data"]) == 63 and not [voice for voice in before["data"] if voice["kind"] == "saved"],
                  str(len(before["data"])))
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
        server = http_server.build_model_server(host="127.0.0.1", port=0, device=HostDevice("cpu", "cpu"),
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
                                           "mvs setup-model-server"),
                                          ("a server that makes no voice from a description", not_offered, 400,
                                           "send a 'file'")]:
        harness.check(f"{name} is HTTP {status} saying so", isinstance(refused, ModelEndpointError)
                      and refused.status == status and wanted in str(refused), str(refused))
    harness.check("the describer was asked only for a named voice on the server that has it",
                  description_list == ["a tired detective", "a voice of stone"], str(description_list))


def test_the_models_of_qwen3_tts_and_zonos3_are_fetched_on_first_use_and_never_again_once_they_are_there():
    fetched_list: list[str] = []
    archive_list: list[str] = []
    saved_fetch, saved_archive, saved_list = (model_fetch_service.fetch_file, model_fetch_service.fetch_archive,
                                              model_fetch_service.list_repository_file_names)

    def fake_fetch_file(url: str, target_path: Path, header_argument_list: list[str]) -> None:
        fetched_list.append(url.removeprefix("https://huggingface.co/"))
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(b"x")

    def fake_fetch_archive(url: str, target_dir: Path) -> None:
        archive_list.append(url)
        (target_dir / "servers" / "mlx").mkdir(parents=True)

    model_fetch_service.fetch_file = fake_fetch_file
    model_fetch_service.fetch_archive = fake_fetch_archive
    model_fetch_service.list_repository_file_names = lambda repository: ["config.json", "model.safetensors", "speech_tokenizer/a.json"]
    root = Path(tempfile.mkdtemp())
    try:
        qwen_dir = root / "qwen"
        qwen3_speech_service.fetch_model_if_missing(model_dir=qwen_dir)
        qwen_first = list(fetched_list)
        qwen3_speech_service.fetch_model_if_missing(model_dir=qwen_dir)
        harness.check("Qwen3-TTS's three files come from its repository into the folder, once",
                      qwen_first == ["mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-4bit/resolve/main/config.json",
                                     "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-4bit/resolve/main/model.safetensors",
                                     "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-4bit/resolve/main/speech_tokenizer/a.json"]
                      and fetched_list == qwen_first and (qwen_dir / "speech_tokenizer" / "a.json").is_file(), str(fetched_list))
        fetched_list.clear()
        with _narration_with(zonos3=config.Zonos3Settings(model_dir=str(root / "gguf"), source_dir=str(root / "src"))):
            zonos3_speech_service.fetch_files_if_missing()
            embedding_first = [name.rpartition("/")[2] for name in fetched_list]
            fetched_list.clear()
            zonos3_speech_service.fetch_files_if_missing()
            harness.check("ZONOS3-Mini's four files go flat into the model folder, its server code is fetched, and a second call fetches nothing",
                          embedding_first == ["backbone-ptq.gguf", "zac-keep2.gguf", "spk-encoder.gguf", "steer.gguf"]
                          and fetched_list == [] and len(archive_list) == 1 and (root / "gguf" / "steer.gguf").is_file(),
                          str((embedding_first, fetched_list, archive_list)))
        fetched_list.clear()
        with _narration_with(zonos3=config.Zonos3Settings(model_dir=str(root / "gguf"), source_dir=str(root / "src"),
                                                          clone_mode="reference")):
            zonos3_speech_service.fetch_files_if_missing()
            harness.check("copying by reference fetches the two more files its encoder needs, and only those",
                          [name.rpartition("/")[2] for name in fetched_list] == ["zac-encoder.gguf", "ssl-teacher.gguf"],
                          str(fetched_list))
    finally:
        model_fetch_service.fetch_file, model_fetch_service.fetch_archive, model_fetch_service.list_repository_file_names = (
            saved_fetch, saved_archive, saved_list)
