"""Stand-ins for a model server and helpers to run one, for the tests of the clients that ask mvs-sp.

A server is bound on port 0 when it is built, so a request sent before its thread has started is queued by the
operating system and answered once `serve_forever` runs: nothing waits on the clock.
"""

from __future__ import annotations

import contextlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

import config
from models import speech_engine_names

SAMPLE_RATE = 24000


def _refuse_to_speak(text: str,
                     voice: str,
                     speed: float,
                     language: str,
                     mood: str) -> tuple[np.ndarray, int]:
    raise AssertionError(f"this test gave the server no voice, and a request to speak reached it: {text!r}")


# what the stand-in server speaks each engine with (`serving_speech_engines`): a test puts its own stand-in in for the length of
# the test
SPEAKER_DICT = {engine: _refuse_to_speak for engine in sorted(speech_engine_names.ENGINE_NAMES)}


def build_tone(seconds: float,
               frequency: float = 220.0) -> np.ndarray:
    """Give me a quiet tone of `seconds`, for a stand-in voice."""

    count = int(SAMPLE_RATE * seconds)

    return (0.3 * np.sin(2 * np.pi * frequency * np.arange(count) / SAMPLE_RATE)).astype(np.float32)


class RecordedRequest:
    """One request a stand-in server took: its method, path, headers and body."""

    def __init__(self,
                 method: str,
                 path: str,
                 header_dict: dict[str, str],
                 body: bytes) -> None:
        self.method = method
        self.path = path
        self.header_dict = header_dict
        self.body = body


class StandInServer(ThreadingHTTPServer):
    """A server that answers every request with one fixed answer and keeps what it was asked."""

    daemon_threads = True

    def __init__(self,
                 status: int,
                 content_type: str,
                 body: bytes) -> None:
        super().__init__(("127.0.0.1", 0), _StandInHandler)
        self.status = status
        self.content_type = content_type
        self.answer_body = body
        self.request_list: list[RecordedRequest] = []

    def build_url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}/v1"


class _StandInHandler(BaseHTTPRequestHandler):

    def _answer(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        self.server.request_list.append(RecordedRequest(method=self.command, path=self.path,
                                                        header_dict={key: value for key, value in self.headers.items()},
                                                        body=body))
        self.send_response(self.server.status)
        self.send_header("Content-Type", self.server.content_type)
        self.send_header("Content-Length", str(len(self.server.answer_body)))
        self.end_headers()
        self.wfile.write(self.server.answer_body)

    do_GET = _answer
    do_POST = _answer

    def log_message(self,
                    format: str,
                    *args) -> None:
        # a test's server keeps its requests in `request_list`; nothing is printed
        return


def build_json_server(status: int,
                      answer: dict) -> StandInServer:
    """Give me a stand-in server that answers every request with `answer` as JSON and HTTP `status`."""

    return StandInServer(status=status, content_type="application/json", body=json.dumps(answer).encode("utf-8"))


@contextlib.contextmanager
def serving(server: ThreadingHTTPServer):
    """Run `server` on a thread for the length of the block, then stop it and free its port."""

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def _providers_naming(named: dict):
    """The provider settings now, with the kinds in `named` (kind -> its settings) set to the given values: a fake
    server started inside another fake's block adds its kind and leaves the first one's URL in place."""

    current = config.settings.providers.model_dump(exclude_unset=True)

    return config.Settings(**{"providers": {**current, **named}}).providers


@contextlib.contextmanager
def serving_speech_engines():
    """Run a model server on a free port of this machine that speaks with whatever `SPEAKER_DICT` holds, and point
    `providers.speech.url` at it for the block: the program has no voice of its own, so a test puts its stand-in for an
    engine into `SPEAKER_DICT` and the server speaks it. The provider settings are put back at the end."""

    from model_server import http_server
    from model_server.host_handles import HostHandles
    from model_server.host_device import HostDeviceSpec

    def speak_with_the_engine_held(request):
        return SPEAKER_DICT[request.engine](text=request.text, voice=request.voice, speed=request.speed,
                                            language=request.language, mood=request.mood or "calm")

    handles = HostHandles(speech_engine_name_list=sorted(SPEAKER_DICT), speak=speak_with_the_engine_held)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None                            # the request lines are not the test's output
    saved_providers = config.settings.providers
    with serving(server):
        config.settings.providers = _providers_naming(
            {"speech": {"url": f"http://127.0.0.1:{server.server_address[1]}/v1"}})
        try:
            yield server
        finally:
            config.settings.providers = saved_providers


@contextlib.contextmanager
def serving_presenter(make_clip):
    """Run a model server on a free port of this machine whose presenter calls `make_clip(face_path, audio_path,
    clip_path)`, and point `providers.presenter.urls` at it for the block: the program makes no clip of its own, so a test
    that replaces the face model by a stand-in has the server run it. The provider settings are put back at the end."""

    from model_server import http_server
    from model_server.host_handles import HostHandles
    from model_server.host_device import HostDeviceSpec
    from services import presenter_wire_service

    # the server names the presenter model first; the stand-ins of these tests make every model's clip the same way
    handles = HostHandles(make_clip=lambda model, face_path, audio_path, clip_path, prompt: make_clip(face_path, audio_path,
                                                                                                      clip_path),
                          presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL])
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None                            # the request lines are not the test's output
    saved_providers = config.settings.providers
    with serving(server):
        config.settings.providers = _providers_naming(
            {"presenter": {"urls": [f"http://127.0.0.1:{server.server_address[1]}/v1"]}})
        try:
            yield server
        finally:
            config.settings.providers = saved_providers


@contextlib.contextmanager
def serving_picture_models(draw_picture=None, model_names=None):
    """Run a model server on a free port of this machine that lists the image models `model_names` names (every model of
    the catalogue when none), and point `providers.image.url` at it for the block. A test that replaces the program's
    picture maker by a stand-in never reaches the server's drawing; with `draw_picture(PictureRequest)` the server draws
    with that, and with none a request to draw is refused by raising. The provider settings are put back at the end."""

    from model_server import http_server
    from model_server.host_handles import HostHandles
    from model_server.host_device import HostDeviceSpec
    from services import image_generation_service

    def refuse_to_draw(request):
        raise AssertionError("this test gave the server no picture maker, and a request to draw reached it")

    listed = list(model_names) if model_names is not None else [spec.name for spec in image_generation_service.MODEL_LIST]
    handles = HostHandles(picture_model_name_list=listed, draw_picture=draw_picture or refuse_to_draw)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
    server.log = lambda line: None                            # the request lines are not the test's output
    saved_providers = config.settings.providers
    with serving(server):
        url = f"http://127.0.0.1:{server.server_address[1]}/v1"
        config.settings.providers = _providers_naming({"image": {"url": url}})
        try:
            yield server
        finally:
            config.settings.providers = saved_providers
