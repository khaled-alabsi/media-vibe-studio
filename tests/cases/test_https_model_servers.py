"""The Studio's page and the two checks a model reads for reach a model server with an https address, with the same
certificates a build uses."""

from __future__ import annotations

import io
import json
import ssl
import sys
import urllib.request
from collections.abc import Callable
from pathlib import Path

import certifi

from support import harness

from cli import picture_check_command
from cli import story_check_command

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import maker_service  # noqa: E402  the studio's own calls to a model host

SERVER_URL = "https://models.example/v1"
CHAT_ANSWER = {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}


class _AnswerStub(io.BytesIO):
    """An open connection that answers what it was given."""


def _list_opened_contexts(call: Callable[[], object],
                          answer: dict) -> list[ssl.SSLContext | None]:
    """Give me the certificates each connection of `call` was opened with, where every server answers `answer`."""

    context_list = []

    def open_url(*given, **named) -> _AnswerStub:
        context_list.append(named.get("context"))
        return _AnswerStub(json.dumps(answer).encode("utf-8"))

    real_urlopen = urllib.request.urlopen
    urllib.request.urlopen = open_url
    try:
        call()
    finally:
        urllib.request.urlopen = real_urlopen

    return context_list


def _check_contexts(place: str,
                    context_list: list[ssl.SSLContext | None],
                    n_connections: int) -> None:
    certifi_context = ssl.SSLContext(protocol=ssl.PROTOCOL_TLS_CLIENT)
    certifi_context.load_verify_locations(cafile=certifi.where())
    wanted_set = {certificate["serialNumber"] for certificate in certifi_context.get_ca_certs()}
    harness.check(f"{place} opens {n_connections} connections", len(context_list) == n_connections, str(len(context_list)))
    for context in context_list:
        held_set = {certificate["serialNumber"] for certificate in context.get_ca_certs()} if context else set()
        harness.check(f"{place} holds every certificate of certifi", bool(wanted_set) and wanted_set <= held_set,
                      f"{len(held_set)} held, {len(wanted_set)} wanted")
        harness.check(f"{place} still refuses a bad certificate",
                      context is not None and context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname, str(context))


def test_the_studio_reaches_a_model_host_behind_https_defect():
    # Defect: on a Mac the Studio's page said that no host answers at an https address, though the server ran.
    # Fix: the Studio checks a host against the same certificates as a build: the machine's own and certifi's.
    def ask_host() -> None:
        maker_service._post_json(url=f"{SERVER_URL}/chat/completions", body={}, api_key="", timeout_s=1, what="language")

    _check_contexts(place="the Studio's question to a host", context_list=_list_opened_contexts(call=ask_host, answer={}),
                    n_connections=1)


def test_the_picture_check_reaches_a_model_host_behind_https_defect():
    # Defect: `mvs check-pictures` stopped on a Mac with "certificate verify failed" at a good https server.
    # Fix: it checks the server against the same certificates as a build.
    def ask_host() -> None:
        picture_check_command._fetch_answer(url=SERVER_URL, body={"model": "reader", "max_tokens": 1})

    _check_contexts(place="the picture check", context_list=_list_opened_contexts(call=ask_host, answer=CHAT_ANSWER),
                    n_connections=1)


def test_the_story_check_reaches_a_model_host_behind_https_defect():
    # Defect: `mvs check-story` said that no language host answered at a good https server on a Mac.
    # Fix: it checks the server against the same certificates as a build.
    def ask_host() -> None:
        story_check_command._fetch_answer(url=SERVER_URL, body={"model": "critic", "max_tokens": 1})

    _check_contexts(place="the story check", context_list=_list_opened_contexts(call=ask_host, answer=CHAT_ANSWER),
                    n_connections=1)
