"""A photo's subject cut out of its background: a small salient-object model (U^2-Net, the `silueta` weights rembg
publishes) gives a mask, the mask becomes the alpha of a PNG cropped to the subject. Run with onnxruntime, which the
voices already need, so no package is added.
"""

from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime
from PIL import Image

import config
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from services import image_wire_service
from services import model_endpoint_client

__all__ = ["MODEL_PATH", "build_cutout", "build_cutout_image", "find_subject_mask", "is_available", "is_model_installed_here",
           "synthesize_cutout"]

CUTOUT_PATH = "images/edits"                                   # where a model server is asked for a cut-out, under its `/v1`
NO_SUBJECT_STATUS = 422                                        # what a server answers when the photo holds no subject

MODEL_PATH = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"   # `fetch-assets` puts it here
MODEL_SIDE_PX = 320                                            # the model's square input
MEAN = (0.485, 0.456, 0.406)                                   # the ImageNet normalisation the model was trained with
STD = (0.229, 0.224, 0.225)
ALPHA_FLOOR = 0.4                                            # mask values under this are background: no faint halo
ALPHA_CEILING = 0.75                                           # over this, fully the subject
MIN_SUBJECT_SHARE = 0.06                                      # a cut-out keeping less of the photo than this is refused
CROP_MARGIN_PX = 12                                           # kept around the subject when cropping
CUTOUT_SUFFIX = "-cut.png"                                     # beside the cached photo: `<key>-cut.png`


def is_model_installed_here() -> bool:
    return MODEL_PATH.is_file()


def is_available() -> bool:
    """Give me whether a cut-out can be made: a server is named in `providers.cutout.url`, or the model is installed
    on this machine."""

    return bool(model_endpoint_client.find_endpoints(kind="cutout")) or is_model_installed_here()


@lru_cache(maxsize=1)
def _load_session():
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


def _request_cutout(endpoint: ModelEndpointSpec,
                    image: Image.Image,
                    is_cropped: bool) -> Image.Image | None:
    """Give me the picture the server of `providers.cutout.url` makes of the photo: the subject on a clear background,
    cropped to it when `is_cropped`, else the whole photo with the mask as its alpha. None when the server finds no
    subject; ModelEndpointError when it cannot be asked."""

    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="PNG")
    try:
        answer = model_endpoint_client.send_multipart(
            endpoint=endpoint,
            path=CUTOUT_PATH,
            field_dict=image_wire_service.build_cutout_fields(model=endpoint.model or image_wire_service.CUTOUT_MODEL,
                                                              is_cropped=is_cropped),
            file_dict={"image": MultipartFileSpec(file_name="photo.png", content=buffer.getvalue(), media_type="image/png")})
    except ModelEndpointError as failed:
        if failed.status == NO_SUBJECT_STATUS:
            return None
        raise
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=CUTOUT_PATH, answer=answer)
    cutout = Image.open(io.BytesIO(model_endpoint_client.read_base64_field(endpoint=endpoint, path=CUTOUT_PATH,
                                                                           answer=item, field="b64_json")))
    cutout.load()

    return cutout.convert("RGBA")


def find_subject_mask(image: Image.Image) -> np.ndarray | None:
    """Give me where the picture's subject is, True per pixel, at the picture's size; None when no model can say (none
    is installed, or the server finds nothing)."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="cutout")
    if endpoint_list:
        cutout = _request_cutout(endpoint=endpoint_list[0], image=image, is_cropped=False)

        return None if cutout is None else np.asarray(cutout.getchannel("A")) > 127
    if not is_model_installed_here():
        return None
    mask = np.clip((_build_mask(image.convert("RGB")) - ALPHA_FLOOR) / (ALPHA_CEILING - ALPHA_FLOOR), 0.0, 1.0)

    return mask > 0.5


def build_cutout_image(image: Image.Image,
                       is_cropped: bool) -> Image.Image | None:
    """Give me the photo's subject on a clear background, as a picture with an alpha channel: cropped to the subject, or
    (`is_cropped` False) the whole photo with the mask as its alpha. The model must be installed on this machine. None
    when a cropped subject covers too little of the photo."""

    rgb = image.convert("RGB")
    mask = np.clip((_build_mask(rgb) - ALPHA_FLOOR) / (ALPHA_CEILING - ALPHA_FLOOR), 0.0, 1.0)
    rows, columns = np.nonzero(mask > 0.5)
    # a subject this small is a part in front, not the object the words named (a portafilter handle cut out of a
    # photo of a whole machine): the framed photo shows more of the truth
    if is_cropped and rows.size < MIN_SUBJECT_SHARE * mask.size:
        return None
    cutout = rgb.convert("RGBA")
    cutout.putalpha(Image.fromarray((mask * 255).astype(np.uint8)))
    if not is_cropped:
        return cutout
    box = (max(0, int(columns.min()) - CROP_MARGIN_PX), max(0, int(rows.min()) - CROP_MARGIN_PX),
           min(rgb.width, int(columns.max()) + CROP_MARGIN_PX), min(rgb.height, int(rows.max()) + CROP_MARGIN_PX))

    return cutout.crop(box)


def synthesize_cutout(image: Image.Image,
                      is_cropped: bool) -> Image.Image | None:
    """Give me `build_cutout_image` run on this machine, never through a server: what a model server that answers
    `POST /v1/images/edits` runs. FileNotFoundError naming the model's path when it is not installed."""

    if not is_model_installed_here():
        raise FileNotFoundError(f"the cut-out model is not at {MODEL_PATH}; `mvs fetch-assets` puts it there")

    return build_cutout_image(image=image, is_cropped=is_cropped)


def build_cutout(photo_path: str) -> str | None:
    """Give me the PNG of the photo's subject on a clear background, cropped to it, made once and kept beside the
    photo (by the server of `providers.cutout.url` when one is named, else by the model on this machine); None when no
    model can make it or the mask finds no subject."""

    target = Path(photo_path).with_name(Path(photo_path).stem + CUTOUT_SUFFIX)
    if target.is_file():
        return str(target)
    endpoint_list = model_endpoint_client.find_endpoints(kind="cutout")
    if not endpoint_list and not is_model_installed_here():
        return None
    image = Image.open(photo_path).convert("RGB")
    if endpoint_list:
        cutout = _request_cutout(endpoint=endpoint_list[0], image=image, is_cropped=True)
    else:
        cutout = build_cutout_image(image=image, is_cropped=True)
    if cutout is None:
        return None
    cutout.save(target)

    return str(target)
