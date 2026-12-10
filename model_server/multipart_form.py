"""Read a `multipart/form-data` request body: the form fields as text and the files as bytes, the way the known
providers send a recording (`/audio/transcriptions`) or a face and a narration (`/videos`)."""

from __future__ import annotations

import email.parser
import email.policy
from dataclasses import dataclass

from models.model_endpoint import MultipartFileSpec


class MultipartFormRefusedError(ValueError):
    """The body is not a `multipart/form-data` body the server can read; the message says why."""


@dataclass(frozen=True)
class MultipartFormResult:
    field_dict: dict[str, str]                                # every part without a file name, by its name
    file_dict: dict[str, MultipartFileSpec]                   # every part with a file name, by its name (the last of a name)
    # every part with a file name, in order, with its name: several files under one name (`image[]`) are all here
    file_list: tuple[tuple[str, MultipartFileSpec], ...] = ()


def read_multipart_form(content_type: str,
                        body: bytes) -> MultipartFormResult:
    """Give me the fields and the files of a `multipart/form-data` body; `content_type` is the request's header, which
    holds the boundary. MultipartFormRefusedError when the body is not one."""

    if not content_type.lower().startswith("multipart/form-data") or "boundary=" not in content_type:
        raise MultipartFormRefusedError(f"the request must be multipart/form-data with a boundary, not {content_type!r}")
    message = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
        b"Content-Type: " + content_type.encode("latin-1") + b"\r\n\r\n" + body)
    if not message.is_multipart():
        raise MultipartFormRefusedError("the request body holds no parts")
    field_dict: dict[str, str] = {}
    file_dict: dict[str, MultipartFileSpec] = {}
    file_list: list[tuple[str, MultipartFileSpec]] = []
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            raise MultipartFormRefusedError("a part of the request has no name")
        content = part.get_payload(decode=True) or b""
        file_name = part.get_filename()
        if file_name is None:
            field_dict[str(name)] = content.decode("utf-8", errors="replace")
        else:
            file_dict[str(name)] = MultipartFileSpec(file_name=file_name, content=content,
                                                     media_type=part.get_content_type())
            file_list.append((str(name), file_dict[str(name)]))

    return MultipartFormResult(field_dict=field_dict, file_dict=file_dict, file_list=tuple(file_list))
