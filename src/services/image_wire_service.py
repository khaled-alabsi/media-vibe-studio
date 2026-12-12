"""The request that asks a server for a picture (`POST /v1/images/generations`): written by the program that asks, read by
the server that answers, so both sides keep the same fields.

The picture's fields are OpenAI's (`model`, `prompt`, `n`, `size`, `response_format`) and three of ours that a provider
that does not know them ignores: `seed`, `steps` and `guidance`. `size` is `WIDTHxHEIGHT` (`720x1280` is a tall picture,
`512x512` a square), each side a multiple of 16; a body with no `size` is drawn at the model's own square. A picture drawn
from reference pictures is asked with OpenAI's `POST /v1/images/edits`: the same fields as form text, and the pictures as
file parts named `image[]`.
"""

from __future__ import annotations

import dataclasses
import re

from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError

RESPONSE_FORMAT = "b64_json"                                  # the one way a made picture is sent back
# the most pictures one edits request may give the model to keep a person, a thing or a look from
MAX_REFERENCE_PICTURES = 4
REFERENCE_FILE_NAMES = ("image[]", "image")                   # OpenAI's names for the pictures of an edits form
SIZE_PATTERN = re.compile(r"(?P<width>[0-9]+)x(?P<height>[0-9]+)")   # a `size`: width and height in pixels, as OpenAI writes it
# a side of a `size` is a multiple of this: Z-Image and FLUX.2 klein (diffusers: the VAE's 8 times their 2x2 patches), Ideogram
# 4.6 (its package: "height and width must be multiples of 16") and mflux (its config: "should be multiples of 16") need 16
SIZE_MULTIPLE_PX = 16


def _read_text_field(body: dict,
                     field: str) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value:
        raise PictureRequestRefusedError(f"the request has no {field!r}: it must be a non-empty text")

    return value


def _read_integer_field(body: dict,
                        field: str) -> int | None:
    value = body.get(field)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise PictureRequestRefusedError(f"{field!r} must be a whole number above zero, not {value!r}")

    return value


def _read_size(body: dict) -> tuple[int | None, int | None]:
    """Give me the (width, height) of the body's `size` of the form `WIDTHxHEIGHT`, or (None, None) when it has none."""

    size = body.get("size")
    if size is None:
        return None, None
    match = SIZE_PATTERN.fullmatch(size) if isinstance(size, str) else None
    if match is None or int(match["width"]) == 0 or int(match["height"]) == 0:
        raise PictureRequestRefusedError(f"'size' must be WIDTHxHEIGHT in whole pixels above zero, such as '720x1280', not "
                                         f"{size!r}")
    width, height = int(match["width"]), int(match["height"])
    if width % SIZE_MULTIPLE_PX or height % SIZE_MULTIPLE_PX:
        raise PictureRequestRefusedError(f"'size' sides must be multiples of {SIZE_MULTIPLE_PX}, such as '720x1280', not "
                                         f"{size!r}: the image models cannot draw other sizes, and this server never rounds one")

    return width, height


def build_picture_request_body(request: PictureRequest) -> dict:
    """Give me the JSON body that asks a server for `request`."""

    body = {"model": request.model, "prompt": request.prompt, "n": 1, "response_format": RESPONSE_FORMAT}
    if request.width_px is not None:
        body["size"] = f"{request.width_px}x{request.height_px}"
    if request.seed is not None:
        body["seed"] = request.seed
    if request.steps is not None:
        body["steps"] = request.steps
    if request.guidance is not None:
        body["guidance"] = request.guidance

    return body


def read_picture_request_body(body: dict) -> PictureRequest:
    """Give me the picture a request body asks for; a missing or wrong field is refused by its name."""

    if body.get("n", 1) != 1:
        raise PictureRequestRefusedError(f"'n' {body.get('n')!r} is not served: this server draws one picture per request")
    if body.get("response_format", RESPONSE_FORMAT) != RESPONSE_FORMAT:
        raise PictureRequestRefusedError(f"'response_format' {body.get('response_format')!r} is not served: this server "
                                         f"sends {RESPONSE_FORMAT!r}")
    guidance = body.get("guidance")
    if guidance is not None and (isinstance(guidance, bool) or not isinstance(guidance, (int, float))):
        raise PictureRequestRefusedError(f"'guidance' must be a number, not {guidance!r}")
    width_px, height_px = _read_size(body=body)

    return PictureRequest(model=_read_text_field(body=body, field="model"),
                          prompt=_read_text_field(body=body, field="prompt"),
                          width_px=width_px,
                          height_px=height_px,
                          seed=_read_integer_field(body=body, field="seed"),
                          steps=_read_integer_field(body=body, field="steps"),
                          guidance=None if guidance is None else float(guidance))


def _read_form_number(field_dict: dict[str, str],
                      field: str,
                      kind: type) -> int | float | None:
    text = field_dict.get(field)
    if text is None or text == "":
        return None
    try:
        return kind(text)
    except ValueError:
        raise PictureRequestRefusedError(f"{field!r} must be a number, not {text!r}") from None


def read_picture_form(field_dict: dict[str, str],
                      reference_list: tuple[bytes, ...]) -> PictureRequest:
    """Give me the picture a `POST /v1/images/edits` form asks for: the fields of a generations body, sent as form text,
    and one to `MAX_REFERENCE_PICTURES` pictures the new one keeps a person, a thing or a look from."""

    if not reference_list:
        raise PictureRequestRefusedError("the request has no picture: send one to "
                                         f"{MAX_REFERENCE_PICTURES} as file parts named 'image[]'")
    if len(reference_list) > MAX_REFERENCE_PICTURES:
        raise PictureRequestRefusedError(f"{len(reference_list)} pictures were sent: at most {MAX_REFERENCE_PICTURES} "
                                         "are taken")
    body: dict = {field: field_dict[field] for field in ("model", "prompt", "size", "response_format")
                  if field_dict.get(field)}
    for field, kind in (("n", int), ("seed", int), ("steps", int), ("guidance", float)):
        value = _read_form_number(field_dict=field_dict, field=field, kind=kind)
        if value is not None:
            body[field] = value

    return dataclasses.replace(read_picture_request_body(body=body), reference_list=reference_list)
