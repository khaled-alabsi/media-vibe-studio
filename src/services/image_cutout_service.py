"""A photo's subject cut out of its background, cropped to the subject. The model server's BEN3
(`providers.background_removal.url`, `POST /v1/images/background-removal`) is asked first: it keeps hair and fine edges.
When no URL is set, or the server does not answer or gives no picture (one warning line says why), the program's own small
salient-object model cuts the photo out: U^2-Net, the `silueta` weights rembg publishes, 44 MB, which gives a mask that
becomes the alpha of the PNG. It runs in-process with onnxruntime on the CPU (no graphics card, about a second a photo),
so the program and the container image carry it. Its weights are a file of the base kit that `mvs fetch-assets` puts at
`MODEL_PATH` (`/app/assets/downloaded` in the container image); with the file missing and no server answering there is no
cut-out and a photo stays framed.
"""

from __future__ import annotations

import importlib
import io
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import UnidentifiedImageError

import config
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import model_endpoint_client

__all__ = ["MODEL_PATH", "build_cutout", "build_cutout_image", "build_server_cutout", "build_whole_cutout", "find_subject_mask",
           "is_available",
           "is_model_installed_here", "is_server_named"]

MODEL_PATH = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"   # `fetch-assets` puts it here
MODEL_SIDE_PX = 320                                            # the model's square input
MEAN = (0.485, 0.456, 0.406)                                   # the ImageNet normalisation the model was trained with
STD = (0.229, 0.224, 0.225)
ALPHA_FLOOR = 0.4                                            # mask values under this are background: no faint halo
ALPHA_CEILING = 0.75                                           # over this, fully the subject
MIN_SUBJECT_SHARE = 0.06                                      # a cut-out keeping less of the photo than this is refused
CROP_MARGIN_PX = 12                                           # kept around the subject when cropping
CUTOUT_SUFFIX = "-cut.png"                                     # beside the cached photo: `<key>-cut.png`
BACKGROUND_REMOVAL_KIND = "background_removal"                 # the kind of `providers.background_removal`
BACKGROUND_REMOVAL_PATH = "images/background-removal"          # where a model server is asked for a cut-out, under its `/v1`
SERVER_PHOTO_NAME = "photo.png"                                # the name the server sees for the photo it is sent
SERVER_SUBJECT_ALPHA = 127                                     # a server's alpha over this is the subject, as the cut-out's own box reads it


def is_model_installed_here() -> bool:
    return MODEL_PATH.is_file()


def is_available() -> bool:
    """Give me whether the program's own model can cut a photo out: its weights are in `MODEL_PATH`."""

    return is_model_installed_here()


def is_server_named() -> bool:
    """Give me whether `providers.background_removal.url` names a model server for cut-outs."""

    return bool(model_endpoint_client.find_endpoints(kind=BACKGROUND_REMOVAL_KIND))


@lru_cache(maxsize=1)
def _load_session():
    onnxruntime = importlib.import_module("onnxruntime")      # imported when the first photo comes: the studio's start needs none

    return onnxruntime.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def _build_mask(image: Image.Image) -> np.ndarray:
    """The subject's mask at the photo's own size, 0 to 1."""

    pixels = np.asarray(image.resize((MODEL_SIDE_PX, MODEL_SIDE_PX), Image.LANCZOS), dtype=np.float32) / 255.0
    pixels = ((pixels - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
    session = _load_session()
    prediction = session.run(None, {session.get_inputs()[0].name: pixels})[0][0, 0]
    prediction = (prediction - prediction.min()) / (prediction.max() - prediction.min() + 1e-8)
    mask = Image.fromarray((prediction * 255).astype(np.uint8)).resize(image.size, Image.LANCZOS)

    return np.asarray(mask, dtype=np.float32) / 255.0


def _build_subject_crop(cutout: Image.Image,
                        is_subject_array: np.ndarray) -> Image.Image | None:
    """Give me the cut-out cropped to where `is_subject_array` is True, with a margin; None when the subject covers too
    little of the photo."""

    rows, columns = np.nonzero(is_subject_array)
    # a subject this small is a part in front, not the object the words named (a portafilter handle cut out of a
    # photo of a whole machine): the framed photo shows more of the truth
    if rows.size < MIN_SUBJECT_SHARE * is_subject_array.size:
        return None
    box = (max(0, int(columns.min()) - CROP_MARGIN_PX), max(0, int(rows.min()) - CROP_MARGIN_PX),
           min(cutout.width, int(columns.max()) + CROP_MARGIN_PX), min(cutout.height, int(rows.max()) + CROP_MARGIN_PX))

    return cutout.crop(box)


def _find_server_picture(photo: Image.Image) -> Image.Image | None:
    """Give me the photo with its background clear, as the model server's BEN3 cuts it out; None when no server is named
    (nothing went wrong, no line), and None after one warning line saying why when the server gave no picture."""

    endpoint_list = model_endpoint_client.find_endpoints(kind=BACKGROUND_REMOVAL_KIND)
    if not endpoint_list:
        return None
    endpoint = endpoint_list[0]
    buffer = io.BytesIO()
    photo.save(buffer, format="PNG")
    field_dict = {"model": endpoint.model} if endpoint.model else {}
    file_dict = {"image": MultipartFileSpec(file_name=SERVER_PHOTO_NAME, content=buffer.getvalue(), media_type="image/png")}
    try:
        answer = model_endpoint_client.send_multipart(endpoint=endpoint, path=BACKGROUND_REMOVAL_PATH, field_dict=field_dict,
                                                      file_dict=file_dict)
        item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=BACKGROUND_REMOVAL_PATH, answer=answer)
        picture_bytes = model_endpoint_client.read_base64_field(endpoint=endpoint, path=BACKGROUND_REMOVAL_PATH, answer=item,
                                                                field="b64_json")
        with Image.open(io.BytesIO(picture_bytes)) as picture:
            return picture.convert("RGBA")
    except ModelEndpointError as failed:
        # nobody answered, the server refused (503 model not installed, 400, 500) or its answer had no picture: the cut-out
        # goes on with silueta, and the one line says what went wrong
        reason = str(failed)
    except UnidentifiedImageError:
        reason = f"{endpoint.base_url} answered something that is no picture"
    fallback = ("silueta cuts the photo out here instead" if is_available()
                else "the silueta weights are not installed either, so the photo stays framed")
    print(f"warning: the model server's cut-out failed: {reason}; {fallback}", file=sys.stderr)

    return None


def build_cutout_image(image: Image.Image,
                       is_cropped: bool) -> Image.Image | None:
    """Give me the photo's subject on a clear background, as a picture with an alpha channel, cut out by silueta: cropped
    to the subject, or (`is_cropped` False) the whole photo with the mask as its alpha. The model must be installed.
    None when a cropped subject covers too little of the photo."""

    rgb = image.convert("RGB")
    mask = np.clip((_build_mask(rgb) - ALPHA_FLOOR) / (ALPHA_CEILING - ALPHA_FLOOR), 0.0, 1.0)
    cutout = rgb.convert("RGBA")
    cutout.putalpha(Image.fromarray((mask * 255).astype(np.uint8)))
    if not is_cropped:
        return cutout

    return _build_subject_crop(cutout=cutout, is_subject_array=mask > 0.5)


def build_server_cutout(image: Image.Image) -> Image.Image | None:
    """Give me the whole photo with its background clear, cut out by the model server's BEN3 only; None when no server is
    named or it gave no picture. A singer's mask uses it: silueta cuts dark clothes on a dark backdrop away."""

    return _find_server_picture(photo=image.convert("RGB"))


def build_whole_cutout(image: Image.Image) -> Image.Image | None:
    """Give me the whole photo with its background clear, as a picture with an alpha channel the photo's own size: cut out by
    the model server's BEN3 when `providers.background_removal.url` names one that answers, else by silueta; None when
    neither can."""

    server_picture = _find_server_picture(photo=image.convert("RGB"))
    if server_picture is not None:
        return server_picture

    return build_cutout_image(image=image, is_cropped=False) if is_available() else None


def find_subject_mask(image: Image.Image) -> np.ndarray | None:
    """Give me where the picture's subject is, True per pixel, at the picture's size; None when the model is not
    installed."""

    if not is_available():
        return None
    cutout = build_cutout_image(image=image, is_cropped=False)

    return None if cutout is None else np.asarray(cutout.getchannel("A")) > 127


def build_cutout(photo_path: str) -> str | None:
    """Give me the PNG of the photo's subject on a clear background, cropped to it, made once and kept beside the
    photo: by the model server's BEN3 when `providers.background_removal.url` names one that answers, else by silueta;
    None when neither can cut it out or the subject covers too little of the photo."""

    target = Path(photo_path).with_name(Path(photo_path).stem + CUTOUT_SUFFIX)
    if target.is_file():
        return str(target)
    if not is_server_named() and not is_available():
        return None
    with Image.open(photo_path) as photo:
        rgb = photo.convert("RGB")
    server_picture = _find_server_picture(photo=rgb)
    if server_picture is not None:
        cutout = _build_subject_crop(cutout=server_picture,
                                     is_subject_array=np.asarray(server_picture.getchannel("A")) > SERVER_SUBJECT_ALPHA)
    elif is_available():
        cutout = build_cutout_image(image=rgb, is_cropped=True)
    else:
        cutout = None
    if cutout is None:
        return None
    half_written = target.with_name(target.stem + ".part.png")
    cutout.save(half_written, format="PNG")
    os.replace(half_written, target)        # a killed run never leaves a cut picture that looks finished

    return str(target)
