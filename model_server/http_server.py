"""The model server's HTTP side, on the standard library's `ThreadingHTTPServer`: one request per thread, each answered
by the function its method and path name."""

from __future__ import annotations

import functools
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

import numpy as np

from model_server import endpoint_replies
from model_server.host_device import HostDevice
from model_server.route_reply import RouteReply
from models.speech_request import SpeechRequest

MODELS_PATH = "/v1/models"
SPEECH_PATH = "/v1/audio/speech"


class ModelRequestHandler(BaseHTTPRequestHandler):
    """Answers one request: a GET with the function of its path, a POST with that function given the request's body."""

    def _answer(self,
                method: str) -> None:
        path = self.path.split("?", 1)[0]
        route = self.server.route_dict.get((method, path))
        if route is None:
            reply = endpoint_replies.build_error_reply(status=404, error_type="not_found",
                                                       message=f"{method} {path} is not served: see GET {MODELS_PATH}")
        else:
            length = int(self.headers.get("Content-Length") or 0)
            request_body = self.rfile.read(length) if length else b""
            try:
                reply = route(request_body) if method == "POST" else route()
            except Exception as failure:  # noqa: BLE001
                # the one place every engine's failure ends: the caller gets the error as an HTTP 500 with its message,
                # never a dropped connection, and the trace goes to the server's own log
                self.server.log(traceback.format_exc())
                reply = endpoint_replies.build_error_reply(status=500, error_type="server_error",
                                                           message=f"{type(failure).__name__}: {failure}")
        self.send_response(reply.status)
        self.send_header("Content-Type", reply.content_type)
        self.send_header("Content-Length", str(len(reply.body)))
        self.end_headers()
        self.wfile.write(reply.body)

    def do_GET(self) -> None:
        self._answer(method="GET")

    def do_POST(self) -> None:
        self._answer(method="POST")

    def log_message(self,
                    format: str,
                    *args) -> None:
        self.server.log(f"{self.address_string()} {format % args}")


class ModelServer(ThreadingHTTPServer):
    """The server: bound when it is built, so a request sent before `serve_forever` starts waits to be taken."""

    daemon_threads = True

    def __init__(self,
                 address: tuple[str, int],
                 route_dict: dict[tuple[str, str], Callable[..., RouteReply]]) -> None:
        super().__init__(server_address=address, RequestHandlerClass=ModelRequestHandler)
        self.route_dict = route_dict
        self.log: Callable[[str], None] = print               # where a request's line and a failure's trace go


def build_model_server(host: str,
                       port: int,
                       speech_engine_name_list: list[str],
                       speak: Callable[[SpeechRequest], tuple[np.ndarray, int]],
                       device: HostDevice) -> ModelServer:
    """Give me the server bound to `host` and `port` (0: a free port, read from `server_address`) that lists
    `speech_engine_name_list` and speaks a request with `speak`, one model at a time."""

    model_lock = threading.Lock()
    route_dict = {("GET", MODELS_PATH): functools.partial(endpoint_replies.build_models_reply,
                                                          speech_engine_name_list=speech_engine_name_list,
                                                          device=device),
                  ("POST", SPEECH_PATH): functools.partial(endpoint_replies.build_speech_reply,
                                                           speech_engine_name_list=speech_engine_name_list,
                                                           speak=speak,
                                                           model_lock=model_lock)}

    return ModelServer(address=(host, port), route_dict=route_dict)
