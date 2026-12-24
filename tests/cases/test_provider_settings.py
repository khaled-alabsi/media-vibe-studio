"""The provider settings and the client that calls a model server by URL: a kind of model with a URL is reached over
REST, one without keeps the program's own way, and a failed request names the URL and the HTTP status."""

from __future__ import annotations

import base64
import io
import os
import ssl
import urllib.request

import certifi

from support import harness
from support import model_server_fakes

import config
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client

KIND_LIST = ["chat", "vision", "speech", "transcription", "image", "background_removal", "pointing", "svg_drawing",
             "video", "voice_split", "presenter"]


def _build_endpoint(url: str,
                    api_key_env: str = "") -> ModelEndpointSpec:
    return ModelEndpointSpec(base_url=url, api_key_env=api_key_env, timeout_s=10)


def test_every_kind_of_model_has_a_provider_that_is_empty_until_the_owner_sets_it():
    providers = config.Settings().providers
    harness.check("the kinds are the eleven the program calls", sorted(type(providers).model_fields) == sorted(KIND_LIST),
                  str(sorted(type(providers).model_fields)))
    for kind in KIND_LIST[:-1]:
        provider = getattr(providers, kind)
        harness.check(f"{kind} has no URL, so the program keeps its own way", provider.url == "", provider.url)
    harness.check("presenter has no URL list", providers.presenter.urls == [], str(providers.presenter.urls))
    harness.check("a kind with no URL gives no endpoint to call",
                  all(model_endpoint_client.find_endpoints(kind=kind) == [] for kind in KIND_LIST))


def test_a_provider_is_set_from_the_json_files_and_from_the_environment():
    from_file = config.Settings(**{"providers": {"speech": {"url": "http://host:8791/v1", "apiKeyEnv": "MVS_KEY",
                                                           "model": "kokoro", "timeoutS": 30},
                                                 "presenter": {"urls": ["http://a:1/v1", "http://b:2/v1"]}}})
    speech = from_file.providers.speech
    harness.check("the speech provider holds the file's four values",
                  (speech.url, speech.api_key_env, speech.model, speech.timeout_s) == ("http://host:8791/v1", "MVS_KEY",
                                                                                      "kokoro", 30), str(speech))
    harness.check("presenter takes a list of URLs, tried in the order written",
                  from_file.providers.presenter.urls == ["http://a:1/v1", "http://b:2/v1"])
    os.environ["PB_PROVIDERS__SPEECH__URL"] = "http://env:9/v1"
    try:
        from_environment = config.Settings()
    finally:
        del os.environ["PB_PROVIDERS__SPEECH__URL"]
    harness.check("the environment variable PB_PROVIDERS__SPEECH__URL sets the speech URL",
                  from_environment.providers.speech.url == "http://env:9/v1", from_environment.providers.speech.url)
    try:
        config.Settings(**{"providers": {"speach": {"url": "http://x/v1"}}})
        harness.check("a misspelled kind is refused", False, "it was accepted")
    except ValueError as refused:
        harness.check("a misspelled kind is refused by its name", "speach" in str(refused), str(refused)[:200])


def test_the_pointing_provider_is_set_from_the_json_file_and_from_the_environment():
    from_file = config.Settings(**{"providers": {"pointing": {"url": "http://host:8791/v1", "model": "molmo3"}}})
    os.environ["PB_PROVIDERS__POINTING__URL"] = "http://env:9/v1"
    try:
        from_environment = config.Settings()
    finally:
        del os.environ["PB_PROVIDERS__POINTING__URL"]
    harness.check("providers.pointing holds the file's url and model",
                  (from_file.providers.pointing.url, from_file.providers.pointing.model) == ("http://host:8791/v1", "molmo3"),
                  str(from_file.providers.pointing))
    harness.check("PB_PROVIDERS__POINTING__URL sets it", from_environment.providers.pointing.url == "http://env:9/v1",
                  from_environment.providers.pointing.url)


def test_the_endpoints_of_a_kind_come_from_its_provider_in_order():
    saved = config.settings.providers
    config.settings.providers = config.Settings(**{"providers": {"speech": {"url": "http://s:1/v1", "apiKeyEnv": "K"},
                                                                 "presenter": {"urls": ["http://p1/v1", "http://p2/v1"],
                                                                               "timeoutS": 99}}}).providers
    try:
        speech = model_endpoint_client.find_endpoints(kind="speech")
        presenter = model_endpoint_client.find_endpoints(kind="presenter")
        harness.check("speech is one endpoint with its key variable", speech == [ModelEndpointSpec("http://s:1/v1", "K", 600)],
                      str(speech))
        harness.check("presenter is its URLs in order, with the provider's timeout",
                      [(endpoint.base_url, endpoint.timeout_s) for endpoint in presenter]
                      == [("http://p1/v1", 99), ("http://p2/v1", 99)], str(presenter))
        try:
            model_endpoint_client.find_endpoints(kind="hologram")
            harness.check("an unknown kind is refused", False, "it was accepted")
        except ValueError as refused:
            harness.check("an unknown kind is refused by name", "hologram" in str(refused), str(refused))
    finally:
        config.settings.providers = saved


def test_the_client_sends_json_with_the_key_and_reads_the_answer():
    server = model_server_fakes.build_json_server(status=200, answer={"object": "list", "data": [{"id": "kokoro"}]})
    os.environ["MVS_TEST_KEY"] = "secret-1"
    try:
        with model_server_fakes.serving(server):
            endpoint = _build_endpoint(url=server.build_url(), api_key_env="MVS_TEST_KEY")
            listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
            posted = model_endpoint_client.send_json(endpoint=endpoint, path="chat/completions", body={"model": "m"})
    finally:
        del os.environ["MVS_TEST_KEY"]
    get_request, post_request = server.request_list
    harness.check("a GET asks the path under the base URL", (get_request.method, get_request.path) == ("GET", "/v1/models"),
                  str((get_request.method, get_request.path)))
    harness.check("the key of the named variable is sent as a Bearer token",
                  get_request.header_dict.get("Authorization") == "Bearer secret-1", str(get_request.header_dict))
    harness.check("a POST carries the JSON body", post_request.body == b'{"model": "m"}'
                  and post_request.header_dict.get("Content-Type") == "application/json", str(post_request.body))
    harness.check("the answer is read as an object", listed["data"][0]["id"] == "kokoro" and posted == listed, str(listed))


def test_the_client_sends_a_multipart_request_with_fields_and_a_file():
    server = model_server_fakes.build_json_server(status=200, answer={"text": "hello"})
    with model_server_fakes.serving(server):
        answer = model_endpoint_client.send_multipart(
            endpoint=_build_endpoint(url=server.build_url()), path="audio/transcriptions",
            field_dict={"model": "whisper"},
            file_dict={"file": MultipartFileSpec(file_name="a.wav", content=b"RIFFxx", media_type="audio/wav")})
    request = server.request_list[0]
    content_type = request.header_dict.get("Content-Type", "")
    harness.check("the request is multipart with a boundary", content_type.startswith("multipart/form-data; boundary="),
                  content_type)
    harness.check("the body holds the field and the file under their names",
                  b'name="model"\r\n\r\nwhisper' in request.body
                  and b'name="file"; filename="a.wav"' in request.body and b"RIFFxx" in request.body,
                  str(request.body))
    harness.check("the JSON answer is returned", answer == {"text": "hello"}, str(answer))


def test_a_picture_goes_out_as_a_data_url_and_comes_back_from_a_base64_field():
    data_url = model_endpoint_client.build_data_url(content=b"\x89PNG", media_type="image/png")
    harness.check("a picture is a base64 data URL", data_url == "data:image/png;base64," + base64.b64encode(b"\x89PNG").decode(),
                  data_url)
    endpoint = _build_endpoint(url="http://x/v1")
    harness.check("a base64 field is decoded",
                  model_endpoint_client.read_base64_field(endpoint=endpoint, path="images/generations",
                                                          answer={"b64_json": base64.b64encode(b"abc").decode()},
                                                          field="b64_json") == b"abc")
    try:
        model_endpoint_client.read_base64_field(endpoint=endpoint, path="images/generations", answer={}, field="b64_json")
        harness.check("an answer with no such field is refused", False, "it was accepted")
    except ModelEndpointError as refused:
        harness.check("an answer with no such field is refused with the URL called",
                      "http://x/v1/images/generations" in str(refused) and "b64_json" in str(refused), str(refused))


class _AnswerStub(io.BytesIO):
    """An open connection that answers an empty JSON object."""


def test_a_model_server_behind_https_is_checked_against_certifi_defect():
    # Defect: a build whose speech server had an https address stopped with "certificate verify failed" on a Mac, though the certificate was good.
    # Fix: the client checks a server against certifi's certificates beside the machine's own.
    opened_list = []

    def open_url(**given) -> _AnswerStub:
        opened_list.append(given)
        return _AnswerStub(b"{}")

    real_urlopen = urllib.request.urlopen
    urllib.request.urlopen = open_url
    try:
        model_endpoint_client.get_json(endpoint=_build_endpoint(url="https://models.example/v1"), path="models")
    finally:
        urllib.request.urlopen = real_urlopen
    context = opened_list[0].get("context")
    certifi_context = ssl.SSLContext(protocol=ssl.PROTOCOL_TLS_CLIENT)
    certifi_context.load_verify_locations(cafile=certifi.where())
    held_set = {certificate["serialNumber"] for certificate in context.get_ca_certs()} if context else set()
    wanted_set = {certificate["serialNumber"] for certificate in certifi_context.get_ca_certs()}
    harness.check("the request goes out with a context that still refuses a bad certificate",
                  context is not None and context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname, str(context))
    harness.check("the context holds every certificate of certifi", bool(wanted_set) and wanted_set <= held_set,
                  f"{len(held_set)} held, {len(wanted_set)} wanted")


def _ask_for_a_voice_behind_a_gateway(outage_count: int) -> tuple[bytes, ModelEndpointError | None, int, list[float]]:
    """Give me the sound, the error, the requests sent and the waits made, for a server whose gateway says 502 `outage_count` times."""

    server = model_server_fakes.StandInServer(status=502, content_type="text/html", body=b"<h1>This service is not responding</h1>")
    waited_list = []

    def _wait_for_the_server(seconds: float) -> None:
        waited_list.append(seconds)
        if len(waited_list) == outage_count:
            server.status, server.content_type, server.answer_body = 200, "audio/wav", b"RIFF the voice"

    kept_wait = model_endpoint_client.wait_seconds
    model_endpoint_client.wait_seconds = _wait_for_the_server
    sound, error = b"", None
    try:
        with model_server_fakes.serving(server):
            sound = model_endpoint_client.send_json_for_bytes(endpoint=_build_endpoint(url=server.build_url()),
                                                              path="audio/speech", body={"input": "Hello"})
    except ModelEndpointError as refused:
        error = refused
    finally:
        model_endpoint_client.wait_seconds = kept_wait

    return sound, error, len(server.request_list), waited_list


def test_a_gateway_whose_server_restarts_is_asked_again_until_it_answers_defect():
    # Defect: the home server's gateway said "This service is not responding" (HTTP 502) for some seconds, and a build ended
    #   there with most of its lines spoken, though the server answered again 14 seconds later.
    # Fix: a request answered with HTTP 502 is sent again after a pause, a fixed number of times, before the build ends.
    sound, error, request_count, waited_list = _ask_for_a_voice_behind_a_gateway(outage_count=2)
    harness.check("the voice comes with the third request", sound == b"RIFF the voice" and request_count == 3,
                  f"{sound!r} after {request_count} requests, error {error}")
    harness.check("it paused twice, each time for some seconds", len(waited_list) == 2 and min(waited_list) >= 5, str(waited_list))


def test_a_gateway_whose_server_stays_away_ends_with_the_url_and_the_status():
    sound, error, request_count, waited_list = _ask_for_a_voice_behind_a_gateway(outage_count=0)
    harness.check("the error holds the status 502 and the address", error is not None and error.status == 502
                  and "/audio/speech" in str(error), str(error))
    harness.check("it asked once and then once after each pause", sound == b"" and waited_list
                  and request_count == len(waited_list) + 1, f"{request_count} requests, {len(waited_list)} pauses")
    harness.check("it gave the server at least two minutes", sum(waited_list) >= 120, str(sum(waited_list)))


def test_a_refusal_names_the_url_and_the_status_and_an_absent_server_names_the_url():
    server = model_server_fakes.build_json_server(status=503, answer={"error": {"message": "model is loading"}})
    with model_server_fakes.serving(server):
        url = server.build_url()
        try:
            model_endpoint_client.send_json(endpoint=_build_endpoint(url=url), path="audio/speech", body={})
            harness.check("an HTTP 503 raises", False, "it was accepted")
        except ModelEndpointError as refused:
            harness.check("the error holds the URL, the status 503 and the server's own message",
                          refused.url == f"{url}/audio/speech" and refused.status == 503
                          and "model is loading" in str(refused) and f"{url}/audio/speech" in str(refused), str(refused))
    try:
        model_endpoint_client.get_json(endpoint=_build_endpoint(url=url), path="models")
        harness.check("a server that is gone raises", False, "it answered")
    except ModelEndpointError as unreachable:
        harness.check("a server that is gone is named by its URL, with no status",
                      unreachable.status is None and f"{url}/models" in str(unreachable), str(unreachable))
    try:
        model_endpoint_client.get_json(endpoint=_build_endpoint(url=url, api_key_env="MVS_NO_SUCH_KEY"), path="models")
        harness.check("a key variable that is not set raises", False, "it was sent")
    except ModelEndpointError as no_key:
        harness.check("a key variable that is not set is named", "MVS_NO_SUCH_KEY" in str(no_key), str(no_key))
    not_json = model_server_fakes.StandInServer(status=200, content_type="text/html", body=b"<html>proxy</html>")
    with model_server_fakes.serving(not_json):
        try:
            model_endpoint_client.get_json(endpoint=_build_endpoint(url=not_json.build_url()), path="models")
            harness.check("an answer that is not JSON raises", False, "it was read")
        except ModelEndpointError as refused:
            harness.check("an answer that is not JSON says so", "not JSON" in str(refused), str(refused))
