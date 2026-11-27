"""Stand-ins for a model server and helpers to run one, for the tests of the clients and of `model_server/`.

A server is bound on port 0 when it is built, so a request sent before its thread has started is queued by the
operating system and answered once `serve_forever` runs: nothing waits on the clock.
"""

from __future__ import annotations

import contextlib
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

import config

# `model_server/` is the repository's folder beside `src/`
sys.path.append(str(config.PLAYBOOK_ROOT))

SAMPLE_RATE = 24000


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
