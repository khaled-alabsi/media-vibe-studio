"""Call a model server by URL with the known providers' REST requests: JSON, multipart and base64.

Every kind of model the program uses (`config.settings.providers`) is reached the same way, so the program never knows
which server answers. A request that fails says the URL it called and the HTTP status the server answered, or that
nobody answered.
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid

import certifi

import config
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError

FAL_KEY_SCHEME = "Key"                                        # fal.ai's `Authorization: Key <FAL_KEY>`; the others take Bearer
ERROR_DETAIL_CHARS = 500                                     # how much of a server's refusal is kept in the message
GATEWAY_OUTAGE_STATUS = 502                                  # what a gateway answers while the server behind it is away
OUTAGE_PAUSES_S = (5, 10, 15, 30, 60, 60)                    # the pauses before each new request during such an outage

wait_seconds = time.sleep                                    # the pause before a request is sent again; a test replaces it


def _build_url(endpoint: ModelEndpointSpec,
               path: str) -> str:
    if path.startswith(("http://", "https://")):
        return path                                           # a full address a server gave (a job's status URL)
    if not path:
        return endpoint.base_url                              # the endpoint's own address (fal's queue URL)

    return endpoint.base_url.rstrip("/") + "/" + path.lstrip("/")


def _read_api_key(endpoint: ModelEndpointSpec,
                  url: str) -> str:
    """Give me the key the endpoint's environment variable holds; "" when the endpoint needs none."""

    if not endpoint.api_key_env:
        return ""
    key = os.environ.get(endpoint.api_key_env, "")
    if not key:
        raise ModelEndpointError(url=url, status=None,
                                 detail=f"the environment variable {endpoint.api_key_env}, which holds its key, is not set")

    return key


def _read_refusal(refused: urllib.error.HTTPError) -> str:
    """Give me what a server said when it refused: its error message when it sent one in the providers' shape."""

    text = refused.read(ERROR_DETAIL_CHARS * 4).decode(encoding="utf-8", errors="replace").strip()
    try:
        error = json.loads(text).get("error")
    except (json.JSONDecodeError, AttributeError):
        # not the providers' error shape (a plain text or an HTML page): its own text is the detail
        return text[:ERROR_DETAIL_CHARS] or refused.reason

    return str(error.get("message", error) if isinstance(error, dict) else error)[:ERROR_DETAIL_CHARS]


def build_certificate_context() -> ssl.SSLContext:
    """Give me the certificates an https server is checked against: the machine's own and certifi's."""

    # a python.org Python on macOS has none of its own, so without certifi's it refuses every https server
    context = ssl.create_default_context()
    context.load_verify_locations(cafile=certifi.where())

    return context


def _send(endpoint: ModelEndpointSpec,
          path: str,
          body: bytes | None,
          content_type: str) -> bytes:
    """Give me the bytes a server answers one request with; `body` None is a GET."""

    url = _build_url(endpoint=endpoint, path=path)
    header_dict = {}
    if body is not None:
        header_dict["Content-Type"] = content_type
    key = _read_api_key(endpoint=endpoint, url=url)
    if key:
        header_dict["Authorization"] = f"{FAL_KEY_SCHEME if endpoint.style == 'fal' else 'Bearer'} {key}"
    method = "GET" if body is None else "POST"
    request = urllib.request.Request(url=url, data=body, headers=header_dict, method=method)
    outage_count = 0
    while True:
        try:
            with urllib.request.urlopen(url=request, timeout=endpoint.timeout_s, context=build_certificate_context()) as response:
                return response.read()
        except urllib.error.HTTPError as refused:
            # only a gateway answers 502: the model server behind it is starting again, and has not done the work asked for
            if refused.code != GATEWAY_OUTAGE_STATUS or outage_count == len(OUTAGE_PAUSES_S):
                raise ModelEndpointError(url=url, status=refused.code, detail=_read_refusal(refused)) from refused
        except (urllib.error.URLError, TimeoutError, ConnectionError) as unreachable:
            # nobody answered (refused, reset, timed out): the error names the URL, and the caller decides what is next
            reason = getattr(unreachable, "reason", unreachable)
            raise ModelEndpointError(url=url, status=None, detail=str(reason)) from unreachable
        pause = OUTAGE_PAUSES_S[outage_count]
        outage_count += 1
        print(f"note: {url} is not responding (HTTP {GATEWAY_OUTAGE_STATUS}); asking again in {pause} seconds "
              f"({outage_count} of {len(OUTAGE_PAUSES_S)})", file=sys.stderr)
        wait_seconds(pause)


def _parse_json_answer(endpoint: ModelEndpointSpec,
                       path: str,
                       answer: bytes) -> dict:
    try:
        parsed = json.loads(answer)
    except json.JSONDecodeError as not_json:
        raise ModelEndpointError(url=_build_url(endpoint=endpoint, path=path), status=200,
                                 detail=f"the answer is not JSON: {answer[:80]!r}") from not_json
    if not isinstance(parsed, dict):
        raise ModelEndpointError(url=_build_url(endpoint=endpoint, path=path), status=200,
                                 detail=f"the answer is not a JSON object: {answer[:80]!r}")

    return parsed


def _build_multipart_body(boundary: str,
                          field_dict: dict[str, str],
                          file_dict: dict[str, MultipartFileSpec]) -> bytes:
    """Give me the `multipart/form-data` body that sends the fields and the files under their names."""

    part_list = []
    for name, value in field_dict.items():
        part_list.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode("utf-8"))
    for name, file in file_dict.items():
        file_name = file.file_name.replace('"', "%22")
        part_list.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{file_name}"\r\n'
                          f"Content-Type: {file.media_type}\r\n\r\n").encode("utf-8") + file.content + b"\r\n")
    part_list.append(f"--{boundary}--\r\n".encode("utf-8"))

    return b"".join(part_list)


def describe_missing_url(kind: str) -> str:
    """Give me the sentence that says no server is named for `kind` of model, and which setting names one."""

    setting = "urls" if kind == "presenter" else "url"

    return (f"no model server is named for {kind}: set `providers.{kind}.{setting}` in playbook.local.json, "
            f"or `PB_PROVIDERS__{kind.upper()}__{setting.upper()}` in the environment")


def find_endpoints(kind: str) -> list[ModelEndpointSpec]:
    """Give me the servers set for `kind` of model (`chat`, `vision`, `speech`, `transcription`, `image`,
    `presenter`), in the order they are tried; none when no URL is set (the caller says so by `describe_missing_url`:
    the program runs no model of its own)."""

    providers = config.settings.providers
    if kind not in type(providers).model_fields:
        raise ValueError(f"no kind of model {kind!r}: the kinds are {sorted(type(providers).model_fields)}")
    provider = getattr(providers, kind)
    url_list = provider.urls if kind == "presenter" else [provider.url]

    style = provider.style if kind == "presenter" else "openai"

    return [ModelEndpointSpec(base_url=url, api_key_env=provider.api_key_env, timeout_s=provider.timeout_s,
                              model=provider.model, style=style)
            for url in url_list if url]


def build_data_url(content: bytes,
                   media_type: str) -> str:
    """Give me `content` as the `data:` URL a request carries a picture in (`image_url` of a chat message)."""

    return f"data:{media_type};base64,{base64.b64encode(content).decode('ascii')}"


def read_base64_field(endpoint: ModelEndpointSpec,
                      path: str,
                      answer: dict,
                      field: str) -> bytes:
    """Give me the bytes the answer of `path` holds base64-coded in `field` (`b64_json` of a picture); the error names
    the URL when the answer has none."""

    url = _build_url(endpoint=endpoint, path=path)
    encoded = answer.get(field)
    if not isinstance(encoded, str) or not encoded:
        raise ModelEndpointError(url=url, status=200, detail=f"the answer has no {field!r}: {str(answer)[:120]}")
    try:
        return base64.b64decode(s=encoded, validate=True)
    except ValueError as not_base64:
        raise ModelEndpointError(url=url, status=200, detail=f"{field!r} is not base64") from not_base64


def read_first_data_item(endpoint: ModelEndpointSpec,
                         path: str,
                         answer: dict) -> dict:
    """Give me the first item of the answer's `data` list, where the providers put a made picture; the error names the
    URL when the answer has no item."""

    item_list = answer.get("data")
    if not isinstance(item_list, list) or not item_list or not isinstance(item_list[0], dict):
        raise ModelEndpointError(url=_build_url(endpoint=endpoint, path=path), status=200,
                                 detail=f"the answer has no item in 'data': {str(answer)[:120]}")

    return item_list[0]


def get_bytes(endpoint: ModelEndpointSpec,
              path: str) -> bytes:
    """Give me the file a GET of `path` answers (the clip of `/videos/{id}/content`)."""

    return _send(endpoint=endpoint, path=path, body=None, content_type="")


def get_json(endpoint: ModelEndpointSpec,
             path: str) -> dict:
    """Give me the JSON object a GET of `path` answers (`/models`)."""

    return _parse_json_answer(endpoint=endpoint, path=path,
                              answer=_send(endpoint=endpoint, path=path, body=None, content_type=""))


def send_json(endpoint: ModelEndpointSpec,
              path: str,
              body: dict) -> dict:
    """Give me the JSON object the server answers a JSON request to `path` with."""

    answer = _send(endpoint=endpoint, path=path, body=json.dumps(body).encode("utf-8"), content_type="application/json")

    return _parse_json_answer(endpoint=endpoint, path=path, answer=answer)


def send_json_for_bytes(endpoint: ModelEndpointSpec,
                        path: str,
                        body: dict) -> bytes:
    """Give me the file the server answers a JSON request to `path` with (the WAV of `/audio/speech`)."""

    return _send(endpoint=endpoint, path=path, body=json.dumps(body).encode("utf-8"), content_type="application/json")


def send_multipart(endpoint: ModelEndpointSpec,
                   path: str,
                   field_dict: dict[str, str],
                   file_dict: dict[str, MultipartFileSpec]) -> dict:
    """Give me the JSON object the server answers a `multipart/form-data` request to `path` with, carrying the fields and
    the files (the recording of `/audio/transcriptions`, the face and the narration of `/videos`)."""

    boundary = uuid.uuid4().hex
    body = _build_multipart_body(boundary=boundary, field_dict=field_dict, file_dict=file_dict)
    answer = _send(endpoint=endpoint, path=path, body=body, content_type=f"multipart/form-data; boundary={boundary}")

    return _parse_json_answer(endpoint=endpoint, path=path, answer=answer)


def send_multipart_for_bytes(endpoint: ModelEndpointSpec,
                               path: str,
                               field_dict: dict[str, str],
                               file_dict: dict[str, MultipartFileSpec]) -> bytes:
    """Give me the file the server answers a `multipart/form-data` request to `path` with (the WAV of
    `/audio/separations`)."""

    boundary = uuid.uuid4().hex
    body = _build_multipart_body(boundary=boundary, field_dict=field_dict, file_dict=file_dict)

    return _send(endpoint=endpoint, path=path, body=body, content_type=f"multipart/form-data; boundary={boundary}")
