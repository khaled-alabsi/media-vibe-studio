"""The requests that ask a server for a picture (`POST /v1/images/generations`) and for a photo's cut-out
(`POST /v1/images/edits`): written by the program that asks, read by the server that answers, so both sides keep the
same fields.

The picture's fields are OpenAI's (`model`, `prompt`, `n`, `size`, `response_format`) and three of ours that a provider
that does not know them ignores: `seed`, `steps` and `guidance`. The cut-out is OpenAI's edit with `background:
transparent`: the photo is the `image` file, the answer is the same photo with the subject's mask as its alpha channel.
"""

from __future__ import annotations

from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError

RESPONSE_FORMAT = "b64_json"                                  # the one way a made picture is sent back
CUTOUT_MODEL = "silueta"                                      # the cut-out model's name in a server's model list
FALSE_TEXT = "false"                                          # what `crop` carries when the whole photo is wanted back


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


def _read_size(body: dict) -> int | None:
    size = body.get("size")
    if size is None:
        return None
    width, _, height = str(size).partition("x")
    if not (width.isdigit() and width == height and int(width) > 0):
        raise PictureRequestRefusedError(f"'size' must be a square such as '512x512', not {size!r}")

    return int(width)


def build_picture_request_body(request: PictureRequest) -> dict:
    """Give me the JSON body that asks a server for `request`."""

    body = {"model": request.model, "prompt": request.prompt, "n": 1, "response_format": RESPONSE_FORMAT}
    if request.side_px is not None:
        body["size"] = f"{request.side_px}x{request.side_px}"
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

    return PictureRequest(model=_read_text_field(body=body, field="model"),
                          prompt=_read_text_field(body=body, field="prompt"),
                          side_px=_read_size(body=body),
                          seed=_read_integer_field(body=body, field="seed"),
                          steps=_read_integer_field(body=body, field="steps"),
                          guidance=None if guidance is None else float(guidance))


def build_cutout_fields(model: str,
                        is_cropped: bool) -> dict[str, str]:
    """Give me the form fields that ask for a photo's cut-out; `is_cropped` False asks for the whole photo with the mask
    as its alpha, never refused for a small subject (the program uses it to find where the subject is)."""

    return {"model": model, "background": "transparent", "response_format": RESPONSE_FORMAT,
            "crop": "true" if is_cropped else FALSE_TEXT}


def read_is_cropped(field_dict: dict[str, str]) -> bool:
    """Give me whether a cut-out request wants the picture cropped to the subject (it does, unless `crop` says false)."""

    return field_dict.get("crop", "true").lower() != FALSE_TEXT
