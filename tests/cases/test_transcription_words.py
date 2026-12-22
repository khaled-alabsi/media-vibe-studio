"""Word times from a recording: the client asks `POST /v1/audio/transcriptions` for them (`timestamp_granularities[]=word`,
the way OpenAI's API does) and gets `{"text", "language", "duration", "words": [{"word", "start", "end"}], "segments": [...]}`;
the server answers a request that does not ask for them as before, with `{"text": "..."}` only. Every model is a stand-in."""

from __future__ import annotations

import json

from support import harness
from support import model_server_fakes

from cli import serve_models_command
from model_server import http_server
from model_server.host_handles import HostHandles
from model_server.multipart_form import read_multipart_form
from models.host_device import HostDeviceSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client
from services import transcription_wire_service

CPU = HostDeviceSpec("cpu", "cpu")
WAV_START = b"RIFF"
WORD_DOCUMENT = {"text": "Go snail go.", "language": "en", "duration": 1.8,
                 "words": [{"word": "Go", "start": 0.1, "end": 0.4}, {"word": "snail", "start": 0.5, "end": 0.9},
                           {"word": "go.", "start": 1.0, "end": 1.4}],
                 "segments": [{"id": 0, "text": "Go snail go.", "start": 0.1, "end": 1.4}]}


def _build_server(handles: HostHandles) -> http_server.ModelServer:
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None                            # the request lines are not the test's output

    return server


def _build_endpoint(server: http_server.ModelServer, timeout_s: int = 10) -> ModelEndpointSpec:
    return ModelEndpointSpec(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1", api_key_env="", timeout_s=timeout_s)


def test_the_words_request_asks_for_word_times_in_the_openai_form():
    stand_in = model_server_fakes.build_json_server(status=200, answer=WORD_DOCUMENT)
    with model_server_fakes.serving(stand_in):
        endpoint = ModelEndpointSpec(base_url=stand_in.build_url(), api_key_env="", timeout_s=7)
        document = transcription_wire_service.get_transcription_words(endpoint=endpoint, audio_bytes=WAV_START + b"xx", language="en")
    request = stand_in.request_list[0]
    form = read_multipart_form(content_type=request.header_dict["Content-Type"], body=request.body)
    harness.check("it is POST /v1/audio/transcriptions", (request.method, request.path) == ("POST", "/v1/audio/transcriptions"),
                  str((request.method, request.path)))
    harness.check("the fields ask for the verbose JSON with word times, in English",
                  form.field_dict == {"model": "whisper-small", "response_format": "verbose_json",
                                      "timestamp_granularities[]": "word", "language": "en"}, str(form.field_dict))
    harness.check("the recording is named for its kind", form.file_dict["file"].file_name == "recording.wav",
                  str(form.file_dict["file"].file_name))
    harness.check("the document comes back whole", document == WORD_DOCUMENT, str(document))


def test_a_words_answer_without_a_word_list_is_a_model_error():
    stand_in = model_server_fakes.build_json_server(status=200, answer={"text": "Go snail go."})
    with model_server_fakes.serving(stand_in):
        endpoint = ModelEndpointSpec(base_url=stand_in.build_url(), api_key_env="", timeout_s=7)
        try:
            transcription_wire_service.get_transcription_words(endpoint=endpoint, audio_bytes=WAV_START + b"xx", language="")
            harness.check("an answer with no word times is refused", False, "a document came back")
        except ModelEndpointError as refused:
            harness.check("the refusal says the answer has no word list", "'words'" in str(refused), str(refused))


def test_the_server_answers_word_times_only_when_they_are_asked_for():
    plain_calls: list[tuple[bytes, str]] = []
    words_calls: list[tuple[bytes, str]] = []

    def transcribe(audio_bytes: bytes,
                   language: str) -> str:
        plain_calls.append((audio_bytes, language))

        return "plain text"

    def transcribe_words(audio_bytes: bytes,
                         language: str) -> dict:
        words_calls.append((audio_bytes, language))

        return WORD_DOCUMENT

    server = _build_server(HostHandles(transcribe=transcribe, transcribe_words=transcribe_words))
    recording = WAV_START + b"abc"
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        plain = transcription_wire_service.get_transcription(endpoint=endpoint, audio_bytes=recording, language="de")
        words = transcription_wire_service.get_transcription_words(endpoint=endpoint, audio_bytes=recording, language="de")
        # the short form `words=1` is read too
        short = model_endpoint_client.send_multipart(
            endpoint=endpoint, path="audio/transcriptions", field_dict={"model": "x", "words": "1"},
            file_dict={"file": MultipartFileSpec(file_name="a.wav", content=recording, media_type="audio/wav")})
        # `timestamp_granularities[]=segment` asks for no word times
        segment_only = model_endpoint_client.send_multipart(
            endpoint=endpoint, path="audio/transcriptions", field_dict={"model": "x", "timestamp_granularities[]": "segment"},
            file_dict={"file": MultipartFileSpec(file_name="a.wav", content=recording, media_type="audio/wav")})
    harness.check("a plain request is answered with the text alone, as push to talk expects", plain == "plain text", plain)
    harness.check("a request for word times is answered with the document", words == WORD_DOCUMENT, str(words))
    harness.check("`words=1` asks for word times too", short == WORD_DOCUMENT, str(short))
    harness.check("segment times alone are not word times: the plain answer comes", segment_only == {"text": "plain text"},
                  str(segment_only))
    harness.check("the plain function ran for the plain requests only", [language for _, language in plain_calls] == ["de", ""],
                  str(plain_calls))
    harness.check("the words function got the recording's bytes and the language", words_calls[0] == (recording, "de"),
                  str(words_calls))


def test_a_server_with_no_word_function_refuses_a_words_request_and_still_answers_a_plain_one():
    server = _build_server(HostHandles(transcribe=lambda audio_bytes, language: "plain text"))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        plain = transcription_wire_service.get_transcription(endpoint=endpoint, audio_bytes=WAV_START + b"x", language="")
        try:
            transcription_wire_service.get_transcription_words(endpoint=endpoint, audio_bytes=WAV_START + b"x", language="")
            harness.check("a words request to a server that gives none is refused", False, "a document came back")
        except ModelEndpointError as refused:
            harness.check("the refusal is HTTP 400 and says the server gives no word times",
                          refused.status == 400 and "word times" in str(refused), str(refused))
    harness.check("a plain request is still answered", plain == "plain text", plain)


def test_a_long_words_request_waits_as_long_as_a_recording_of_that_length_needs():
    stand_in = model_server_fakes.build_json_server(status=200, answer=WORD_DOCUMENT)
    seen_timeout_list: list[int] = []
    real_send = model_endpoint_client.send_multipart

    def recording_send(endpoint, path, field_dict, file_dict):
        seen_timeout_list.append(endpoint.timeout_s)

        return real_send(endpoint=endpoint, path=path, field_dict=field_dict, file_dict=file_dict)

    model_endpoint_client.send_multipart = recording_send
    try:
        with model_server_fakes.serving(stand_in):
            short_endpoint = ModelEndpointSpec(base_url=stand_in.build_url(), api_key_env="", timeout_s=30)
            transcription_wire_service.get_transcription_words(endpoint=short_endpoint, audio_bytes=WAV_START + b"x", language="")
    finally:
        model_endpoint_client.send_multipart = real_send
    harness.check("a 30 s setting is raised to the words timeout, since a 10-minute recording takes minutes on a CPU",
                  seen_timeout_list == [transcription_wire_service.WORDS_TIMEOUT_S], str(seen_timeout_list))
    harness.check("the words timeout is at least 30 minutes", transcription_wire_service.WORDS_TIMEOUT_S >= 1800,
                  str(transcription_wire_service.WORDS_TIMEOUT_S))


def test_the_serve_models_command_serves_word_times_beside_the_plain_text():
    handles = serve_models_command.build_host_handles(device=CPU, missing_model_list=[])
    harness.check("the command's server has both the plain and the word-time function",
                  handles.transcribe is not None and handles.transcribe_words is not None,
                  str((handles.transcribe, handles.transcribe_words)))


def test_the_replies_json_has_the_documents_fields_unchanged():
    server = _build_server(HostHandles(transcribe=lambda audio_bytes, language: "x",
                                       transcribe_words=lambda audio_bytes, language: WORD_DOCUMENT))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        document = transcription_wire_service.get_transcription_words(endpoint=endpoint, audio_bytes=WAV_START + b"x", language="")
    harness.check("every word keeps its start and end", [(w["word"], w["start"], w["end"]) for w in document["words"]]
                  == [("Go", 0.1, 0.4), ("snail", 0.5, 0.9), ("go.", 1.0, 1.4)], json.dumps(document["words"]))
