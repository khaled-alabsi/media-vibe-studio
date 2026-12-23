"""Make a picture of a thing no library holds: an image model draws it on a flat green screen at its own size, a
chroma key lifts it off the screen, and the cut-out is kept by its words, model and screen. A thing of the screen's own
colour (a leaf) is drawn again on magenta. The key left no white halo and no green ring where the cut-out model of
white pictures did (measured). The small model (SDXS) is the exception: it paints the
thing itself in the screen's colour, so it draws on white and the cut-out model lifts the thing off.

The models are listed in `image-models.json` with what each can draw. The program draws nothing itself: the picture is
asked of the model server `providers.image.url` names, which lists the models it holds at `GET /models`, and the best
listed model that draws what the picture needs is asked (a picture with no server named is a PictureNotMadeError that
names the setting).

`synthesize_picture` and what it calls (the diffusers pipelines, mflux and Ideogram's package) are the host side: the
code `mvs-sp serve-models` answers `POST /v1/images/generations` with, on the machine that holds the models. Their packages
(torch, diffusers, huggingface_hub) are imported there, when the first picture comes, so the program starts without them.
"""

from __future__ import annotations

import dataclasses
import hashlib
import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
from PIL import Image

import config  # first: it points the Hugging Face cache at the repository's models folder
from models.image_generation_errors import PictureNotMadeError
from models.ideogram_draw_request import IdeogramDrawRequest
from models.image_model_spec import GeneratedPictureResult
from models.image_model_spec import ImageModelSpec
from models.image_model_spec import PictureNeedRequest
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.picture_request import PictureRequest
from services import chroma_key_service
from services import ideogram_image_service
from services import image_cutout_service
from services import image_model_catalogue_service
from services import image_wire_service
from services import memory_release_service
from services import model_endpoint_client
from services import models_folder_service

__all__ = ["CACHE_DIR", "CATALOGUE", "MAKE_NEED", "MODEL_LIST", "SCENE_NEED", "build_generated_cutout", "build_generated_scene",
           "find_build_repository", "find_model", "is_image_model_loaded", "keep_image_model", "list_installed_model_names",
           "load_image_model", "release_image_model", "set_picture_describer", "set_picture_maker", "synthesize_picture"]

SEED = 7                                         # the same words make the same picture
IMAGES_PATH = "images/generations"               # where a model server is asked for a picture, under its `/v1`
SERVER_DEVICE = "server"                         # the "device" of a picture drawn by the server `providers.image.url` names
MFLUX_TIMEOUT_S = 600                            # one mflux picture took 44 s (Iris-3B) to 262 s (Ming-Image)
CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "generated"
# `subject` is the picture writer's description when a run set one (`set_picture_describer`), else "a <words>"
PROMPT = ("{subject}, studio photo, isolated on a plain flat chroma key {screen} background, evenly lit, no shadow, "
          "centred, whole object visible")
SCREEN_WORDS_DICT = {"green": "green (#00FF00)", "magenta": "magenta (#FF00FF)"}
# The small model paints the thing itself in the screen's colour (a magenta truck, a pink piggy bank, a green disc in a
# photo studio for "price tag"), so a colour key removed the thing: 2 of 6 things kept. On a white background the
# cut-out model kept all 6 (temp/image-prompt/, round 16's price tag). The larger models paint a clean screen, and the
# key leaves no white halo there, so they keep it.
WHITE_BACKGROUND_MODELS = ("sdxs",)
WHITE_SCREEN = "white"
WHITE_PROMPT = "{subject}, product photo, isolated on a plain white background, centred, whole object visible, no shadow"
MAX_SUBJECT_KEYED_SHARE = 0.25                   # the key clearing more of the subject than this: it is the screen's colour
# two screens clearing the same share of the subject: the screen seen through the thing (between a bike's spokes), not
# a thing of the screen's colour, which only its own screen clears; round 10's mountain bike: 48.9% and 48.8%
SAME_KEYED_SHARE_MARGIN = 0.05
MIN_SUBJECT_SHARE = 0.06                        # a cut-out keeping less of the picture than this is a fragment, not the thing

CATALOGUE = image_model_catalogue_service.load_catalogue()     # every listed model, the best quality first
MODEL_LIST = image_model_catalogue_service.select_allowed_models(catalogue=CATALOGUE,
                                                                 allowed_names=config.settings.image.models)
MAKE_NEED = PictureNeedRequest(draws="one-thing")  # `make:`: one thing on its own, cut out of its screen
SCENE_NEED = PictureNeedRequest(draws="scene")     # a whole picture that stands for a topic (a video's opening)

_loaded: dict[tuple[str, str], object] = {}      # the pipelines held, by (model name, device): one, unless some are pinned
_pinned_name_set: set[str] = set()               # the models a person asked to keep in memory beside another


def find_model(name: str) -> ImageModelSpec:
    """Give me the listed model of this name; KeyError naming the listed ones when there is none."""

    for spec in MODEL_LIST:
        if spec.name == name:
            return spec

    raise KeyError(f"no image model `{name}` is listed and allowed (listed: {', '.join(s.name for s in MODEL_LIST)})")


def _find_mflux_command(spec: ImageModelSpec) -> Path:
    return Path(sys.executable).parent / spec.mflux_command


def find_build_repository(spec: ImageModelSpec,
                          platform_name: str = sys.platform) -> str:
    """Give me the Hugging Face repository of the build a machine of `platform_name` loads: a Mac loads `repository`, any
    other machine `cuda_repository` when the model lists one."""

    if spec.cuda_repository and platform_name != "darwin":
        return spec.cuda_repository

    return spec.repository


def _is_model_installed(spec: ImageModelSpec) -> bool:
    # host side only: the program's own start needs no model package. A server without huggingface_hub (a voice-only
    # machine, one set up for skill mode's `least` or `voice`) holds no image model, and still serves its voices
    try:
        importlib.import_module("huggingface_hub")
    except ModuleNotFoundError:
        return False

    if spec.runner == "mflux" and not _find_mflux_command(spec=spec).is_file():
        return False                              # mflux itself is not installed in this Python

    # in no models folder: `mvs fetch-assets` fetches it
    return models_folder_service.is_snapshot_on_disk(repository=find_build_repository(spec=spec),
                                                     file_patterns=spec.file_patterns)


def _find_weights_dir(spec: ImageModelSpec) -> str:
    """Give me the folder of the weights of the model's build in the models folders; never downloads."""

    return str(models_folder_service.find_snapshot_dir(repository=find_build_repository(spec=spec),
                                                       file_patterns=spec.file_patterns))


def list_installed_model_names() -> frozenset[str]:
    """Give me the names of the allowed image models this machine holds on disk: what `mvs-sp serve-models` lists at
    `GET /models`."""

    return frozenset(spec.name for spec in MODEL_LIST if _is_model_installed(spec))


def is_image_model_loaded(name: str) -> bool:
    """Is a pipeline of the image model `name` in memory?"""

    return any(held_name == name for held_name, _ in _loaded)


def keep_image_model(name: str) -> None:
    """Pin the image model `name`: loading another model frees the models that are not pinned, never this one."""

    _pinned_name_set.add(name)


def release_image_model(name: str | None = None) -> None:
    """Free the memory the image model `name` holds, or that of every image model when no name is given, and forget their
    pins."""

    held_key_list = [key for key in _loaded if name is None or key[0] == name]
    for key in held_key_list:
        del _loaded[key]
    if name is None:
        _pinned_name_set.clear()
    else:
        _pinned_name_set.discard(name)
    if held_key_list:
        memory_release_service.release_unused_memory()


def _release_unpinned_image_models() -> None:
    """Free the memory of every image model that is not pinned: one image model at a time unless the person asked to keep
    more."""

    for key in [key for key in _loaded if key[0] not in _pinned_name_set]:
        del _loaded[key]
        memory_release_service.release_unused_memory()


def load_image_model(name: str,
                     device: str) -> None:
    """Load the image model `name` into memory on `device` now, so its next picture starts at once; a model that draws
    in a process of its own has nothing to load."""

    spec = find_model(name=name)
    if spec.runner != "mflux":
        _load_pipeline(spec=spec, device=device)


def find_dtype_name(spec: ImageModelSpec,
                    device: str) -> str:
    """Give me the name of the torch number format a diffusers model loads in on `device`."""

    if device == "cpu":
        return "float32"                          # the processor has no fast 16-bit arithmetic

    return spec.gpu_dtype


def _load_pipeline(spec: ImageModelSpec,
                   device: str):
    if (spec.name, device) in _loaded:
        return _loaded[(spec.name, device)]
    _release_unpinned_image_models()              # one image model at a time, but the ones kept stay
    if spec.runner == "ideogram":                 # Ideogram's own package loads its weights from the folder, not diffusers
        pipeline = ideogram_image_service.load_pipeline(weights_dir=_find_weights_dir(spec=spec), device=device)
        _loaded[(spec.name, device)] = pipeline

        return pipeline
    # imported here, against the rule of imports at the top: torch and diffusers take seconds to import, and every
    # run and test that never makes a picture imports this module
    torch = importlib.import_module("torch")
    diffusers = importlib.import_module("diffusers")
    transformers = importlib.import_module("transformers")
    # their loading bars and notes filled the console with a dozen lines per model; the make: line says what happens
    for library in (diffusers, transformers):
        library.utils.logging.set_verbosity_error()
        library.utils.logging.disable_progress_bar()
    if spec.extra_module:
        importlib.import_module(spec.extra_module)
    dtype = getattr(torch, find_dtype_name(spec=spec, device=device))
    cache_dir = models_folder_service.find_hub_cache_dir(repository=spec.repository, file_patterns=spec.file_patterns)
    pipeline = getattr(diffusers, spec.pipeline_class).from_pretrained(spec.repository,
                                                                       cache_dir=cache_dir,
                                                                       dtype=dtype,
                                                                       local_files_only=True)
    if hasattr(pipeline, "safety_checker"):
        pipeline.safety_checker = None
    pipeline.to(device)
    pipeline.set_progress_bar_config(disable=True)
    _loaded[(spec.name, device)] = pipeline

    return pipeline


def _draw_with_mflux(spec: ImageModelSpec,
                     prompt: str,
                     width_px: int,
                     height_px: int,
                     seed: int = SEED) -> Image.Image:
    """Give me one picture of `width_px` by `height_px` drawn by the model's mflux command, in a process of its own on
    Apple's GPU."""

    _release_unpinned_image_models()              # one image model at a time: a held diffusers pipeline goes first
    # mflux reads its weights from the folder HF_HUB_CACHE names: the models folder that holds this model
    cache_dir = models_folder_service.find_hub_cache_dir(repository=spec.repository, file_patterns=spec.file_patterns)
    mflux_environment = {**os.environ, "HF_HUB_CACHE": str(cache_dir)}
    with tempfile.TemporaryDirectory() as work_folder:
        output_path = Path(work_folder) / "picture.png"
        finished = subprocess.run([str(_find_mflux_command(spec=spec)),
                                   "--model", spec.repository,
                                   "--base-model", spec.mflux_base_model,
                                   "--prompt", prompt,
                                   "--width", str(width_px),
                                   "--height", str(height_px),
                                   "--steps", str(spec.steps),
                                   "--seed", str(seed),
                                   "--no-exif",
                                   "--output", str(output_path)],
                                  capture_output=True,
                                  text=True,
                                  env=mflux_environment,
                                  timeout=MFLUX_TIMEOUT_S)
        if finished.returncode != 0 or not output_path.is_file():
            last_line = (finished.stderr or finished.stdout).strip().splitlines()[-1:] or ["no output"]
            raise PictureNotMadeError(detail=f"{spec.mflux_command} ended with code {finished.returncode}: "
                                             f"{last_line[0]}",
                                      fix="check that mflux and the model are installed (`mvs fetch-assets`)")
        picture = Image.open(output_path)
        picture.load()

    return picture


def _build_picture_request(spec: ImageModelSpec,
                           prompt: str,
                           width_px: int,
                           height_px: int) -> PictureRequest:
    """Give me what a model server is asked to draw: the model, the words, the size and every setting this program fixes."""

    return PictureRequest(model=spec.name, prompt=prompt, width_px=width_px, height_px=height_px, seed=SEED, steps=spec.steps,
                          guidance=spec.guidance)


def _draw_picture_through_server(spec: ImageModelSpec,
                                 prompt: str,
                                 width_px: int,
                                 height_px: int) -> Image.Image:
    """Give me the picture of `width_px` by `height_px` the server of `providers.image.url` draws for the prompt;
    ModelEndpointError when it cannot."""

    endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
    body = image_wire_service.build_picture_request_body(request=_build_picture_request(spec=spec, prompt=prompt,
                                                                                         width_px=width_px,
                                                                                         height_px=height_px))
    answer = model_endpoint_client.send_json(endpoint=endpoint, path=IMAGES_PATH, body=body)
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=IMAGES_PATH, answer=answer)
    picture = Image.open(io.BytesIO(model_endpoint_client.read_base64_field(endpoint=endpoint, path=IMAGES_PATH,
                                                                            answer=item, field="b64_json")))
    picture.load()

    return picture


def synthesize_picture(request: PictureRequest,
                       device: str) -> Image.Image:
    """Give me the picture a request asks for, drawn on this machine (never through a server): what a model server that
    answers `POST /v1/images/generations` runs. The request's own width, height, seed, steps and guidance replace the
    model's; an edit that names no size is drawn at the first reference picture's size by a model that keeps it (Ideogram),
    and a request that names none at the model's own square."""

    spec = find_model(name=request.model)
    # an edit with no size of a model that keeps the first picture's size (Ideogram) is drawn at that size
    is_following_reference = bool(spec.follows_reference_size and request.reference_list and request.width_px is None)
    spec = dataclasses.replace(spec,
                               steps=request.steps or spec.steps,
                               guidance=spec.guidance if request.guidance is None else request.guidance)

    return _draw_picture(spec=spec, device=device, prompt=request.prompt, width_px=request.width_px,
                         height_px=request.height_px, seed=SEED if request.seed is None else request.seed,
                         reference_list=request.reference_list, is_following_reference=is_following_reference)


def _open_reference_list(reference_list: tuple[bytes, ...]) -> list[Image.Image]:
    """Give me each reference picture as an RGB picture; ValueError naming the one that is no picture."""

    picture_list = []
    for number, content in enumerate(reference_list, start=1):
        try:
            picture_list.append(Image.open(io.BytesIO(content)).convert("RGB"))
        except (OSError, Image.DecompressionBombError) as unreadable:
            raise ValueError(f"reference picture {number} is no picture this server can open: {unreadable}") from None

    return picture_list


def _draw_picture(spec: ImageModelSpec,
                  device: str,
                  prompt: str,
                  width_px: int | None = None,
                  height_px: int | None = None,
                  seed: int = SEED,
                  reference_list: tuple[bytes, ...] = (),
                  is_following_reference: bool = False) -> Image.Image:
    """Give me one picture of `width_px` by `height_px` for the prompt, or of the model's own square when they are None,
    the same every time for the same words and pictures, or with `is_following_reference` one the size of the first
    reference picture. With reference pictures, the model keeps the person, thing or look they show (only a model whose
    `can_take_reference_picture` is true is given them)."""

    # the model's own square when no size is asked
    width_px = spec.side_px if width_px is None else width_px
    height_px = spec.side_px if height_px is None else height_px
    if device == SERVER_DEVICE:
        return _draw_picture_through_server(spec=spec, prompt=prompt, width_px=width_px, height_px=height_px)
    if reference_list and (spec.runner == "mflux" or not spec.can_take_reference_picture):
        raise ValueError(f"{spec.name!r} draws from words only and takes no reference pictures")
    if spec.runner == "mflux":
        return _draw_with_mflux(spec=spec, prompt=prompt, width_px=width_px, height_px=height_px, seed=seed)
    reference_picture_list = _open_reference_list(reference_list=reference_list)
    pipeline = _load_pipeline(spec=spec, device=device)
    if spec.runner == "ideogram":
        request = IdeogramDrawRequest(prompt=prompt, seed=seed, steps=spec.steps,
                                      width_px=None if is_following_reference else width_px,
                                      height_px=None if is_following_reference else height_px,
                                      reference_picture_list=reference_picture_list)
        return ideogram_image_service.draw_picture(pipeline=pipeline, request=request)
    torch = importlib.import_module("torch")
    generator = torch.Generator(device="cpu").manual_seed(seed)
    reference_argument_dict = {"image": reference_picture_list} if reference_picture_list else {}
    result = pipeline(prompt=prompt,
                      width=width_px,
                      height=height_px,
                      num_inference_steps=spec.steps,
                      guidance_scale=spec.guidance,
                      generator=generator,
                      **reference_argument_dict)

    return result.images[0]


_picture_maker: Callable[..., Image.Image] = _draw_picture
_picture_describer: Callable[[str, str], str | None] | None = None


def set_picture_maker(maker: Callable[..., Image.Image]) -> Callable[..., Image.Image]:
    """Make pictures with `maker(spec=, device=, prompt=)` from now on (a test's fake); give me the one it replaces."""

    global _picture_maker
    previous, _picture_maker = _picture_maker, maker

    return previous


def set_picture_describer(describer: Callable[[str, str], str | None] | None) -> Callable[[str, str], str | None] | None:
    """Ask `describer(words, draws)` for each picture's full description from now on (the run's picture writer and
    critic, for one scene), or no one with None; give me the one it replaces. It may raise PictureRefusedError."""

    global _picture_describer
    previous, _picture_describer = _picture_describer, describer

    return previous


def _find_subject(words: str,
                  draws: str) -> str:
    """What the image model is told the picture is: the run's description of it, else the designer's words."""

    description = _picture_describer(words, draws) if _picture_describer is not None else None

    return description.strip().rstrip(".") if description else f"a {words}"


def _build_prompt(subject: str,
                  screen: str) -> str:
    if screen == WHITE_SCREEN:
        return WHITE_PROMPT.format(subject=subject)

    return PROMPT.format(subject=subject, screen=SCREEN_WORDS_DICT[screen])


def _list_screens(spec: ImageModelSpec) -> tuple[str, ...]:
    """The backgrounds this model draws a thing on, in the order tried: white (cut out by the cut-out model) for a
    model that paints the thing in a screen's colour, else green, then magenta (cut out by a colour key)."""

    if spec.name in WHITE_BACKGROUND_MODELS and (image_cutout_service.is_available() or image_cutout_service.is_server_named()):
        return (WHITE_SCREEN,)

    return tuple(chroma_key_service.KEY_COLOUR_LIST)


def _build_cutout(picture_path: Path,
                  screen: str) -> str | None:
    if screen == WHITE_SCREEN:
        return image_cutout_service.build_cutout(str(picture_path))

    return chroma_key_service.build_key_cutout(picture_path=str(picture_path), key_colour=screen)


def _build_cutout_path(picture_path: Path,
                       screen: str) -> Path:
    suffix = image_cutout_service.CUTOUT_SUFFIX if screen == WHITE_SCREEN else chroma_key_service.CUTOUT_SUFFIX

    return picture_path.with_name(picture_path.stem + suffix)


def _build_cache_key(spec: ImageModelSpec,
                     prompt: str) -> str:
    """Give me the short key a drawn picture is kept under: its model, size, seed and words, and with a server named in
    `providers.image.url` that server's URL and the whole request body, so a new server that serves a model of the same
    name never gets another server's file."""

    endpoint_list = model_endpoint_client.find_endpoints(kind="image")
    if endpoint_list:
        body = image_wire_service.build_picture_request_body(request=_build_picture_request(spec=spec, prompt=prompt,
                                                                                             width_px=spec.side_px,
                                                                                             height_px=spec.side_px))
        text = f"{endpoint_list[0].base_url}|{json.dumps(body, sort_keys=True)}"
    else:
        text = f"{spec.name}|{spec.side_px}|{SEED}|{prompt}"

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _build_picture_path(words: str,
                        subject: str,
                        spec: ImageModelSpec,
                        screen: str) -> Path:
    key = _build_cache_key(spec=spec, prompt=_build_prompt(subject=subject, screen=screen))

    return CACHE_DIR / f"{'-'.join(words.split())}-{spec.name}-{screen}-{key}.png"


def _find_cached_cutout(words: str,
                        subject: str,
                        models: tuple[ImageModelSpec, ...] = MODEL_LIST) -> GeneratedPictureResult | None:
    for spec in models:
        for screen in _list_screens(spec):
            picture_path = _build_picture_path(words=words, subject=subject, spec=spec, screen=screen)
            cutout_path = _build_cutout_path(picture_path, screen)
            if cutout_path.is_file():
                return GeneratedPictureResult(path=str(cutout_path), credit=spec.credit)

    return None


def _find_key_problem(picture: Image.Image,
                      cutout_path: str | None,
                      screen: str,
                      earlier_keyed_share: float | None) -> tuple[str | None, float | None]:
    """Give me why a keyed picture is no good (nothing kept, a fragment, the subject is the screen's colour), None when
    it is good, and the share of the subject the key cleared; `earlier_keyed_share` is that share on the screen tried
    before, None on the first."""

    if cutout_path is None:
        return "nothing was left after the key", None
    with Image.open(cutout_path) as cutout:
        kept_share = float((np.asarray(cutout.getchannel("A")) > 127).sum()) / (picture.width * picture.height)
    if kept_share < MIN_SUBJECT_SHARE:
        return f"the key kept only {kept_share:.0%} of the picture", None
    subject_mask = image_cutout_service.find_subject_mask(image=picture)
    if subject_mask is None:
        return None, None                         # no cut-out model to compare with: the key's own result stands
    keyed_share = chroma_key_service.measure_screen_share(picture=picture, subject_mask=subject_mask, key_colour=screen)
    # a bike's open wheels are cleared alike on green and on magenta: `make:mountain bike` was refused on both screens
    # (49% each) and the scene was told the look "finds no picture"
    is_screen_seen_through = (earlier_keyed_share is not None
                              and abs(keyed_share - earlier_keyed_share) <= SAME_KEYED_SHARE_MARGIN)
    if keyed_share > MAX_SUBJECT_KEYED_SHARE and not is_screen_seen_through:
        return f"the key cleared {keyed_share:.0%} of the subject: it is {screen} itself", keyed_share

    return None, keyed_share


def build_generated_cutout(words: str) -> GeneratedPictureResult:
    """Give me the cut-out of a picture of `words` drawn by the server of `providers.image.url`, with its credit, made
    once and kept by its words and model; PictureNotMadeError when no server is named, the server cannot draw it or the
    cut-out fails."""

    words = " ".join(re.findall(r"[a-z0-9]+", words.lower()))
    # the run's picture writer describes the thing in full (the owner: the few words gave pictures that "make no
    # sense"); a refusal by its critic rises to the scene designer
    subject = _find_subject(words=words, draws=MAKE_NEED.draws)
    # the best model's picture is kept for good; a weaker model's only while the better one cannot run: a cocoa pod
    # SDXS drew on the CPU was served again when klein was free to draw a good one
    cached = _find_cached_cutout(words=words, subject=subject, models=MODEL_LIST[:1])
    if cached is not None:
        return cached
    if not model_endpoint_client.find_endpoints(kind="image"):
        raise PictureNotMadeError(detail=f"no image model server is named to make `{words}`: "
                                         f"{model_endpoint_client.describe_missing_url(kind='image')}",
                                  fix="use a picture of a library (`object:`) or a `photo:`, or show the thing by its "
                                      "name alone")

    return _draw_cutout_through_server(words=words, subject=subject)


def _choose_server_model(endpoint: ModelEndpointSpec,
                         need: PictureNeedRequest) -> ImageModelSpec:
    """Give me the best model of `image-models.json` that the server lists in `GET /models` and that draws what `need`
    asks; PictureNotMadeError when the server cannot be asked or lists none."""

    try:
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
    except ModelEndpointError as failed:
        raise PictureNotMadeError(detail=f"the image server did not list its models: {failed}",
                                  fix="start `mvs-sp serve-models` on the host, or set `providers.image.url` to a server "
                                      "that answers") from failed
    served_name_set = {item.get("id") for item in listed.get("data", []) if isinstance(item, dict)}
    for spec in MODEL_LIST:
        if need.draws in spec.draws and spec.name in served_name_set:
            return spec

    raise PictureNotMadeError(detail=f"the image server {endpoint.base_url} lists no model that draws "
                                     f"'{need.draws}' ({sorted(map(str, served_name_set))})",
                              fix="serve an image model of `image-models.json` there, or use a picture of a library "
                                  "(`object:`) or a `photo:`, or show the thing by its name alone")


def _draw_cutout_through_server(words: str,
                                subject: str) -> GeneratedPictureResult:
    """Give me the cut-out of a picture of `words` drawn by the server of `providers.image.url`, keyed here; a server
    that fails is PictureNotMadeError naming it."""

    endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
    spec = _choose_server_model(endpoint=endpoint, need=MAKE_NEED)
    try:
        return _draw_cutout(words=words, subject=subject, choice=(spec, SERVER_DEVICE))
    except ModelEndpointError as failed:
        raise PictureNotMadeError(detail=f"the image server did not draw `{words}`: {failed}",
                                  fix="check that the server answers, or show the thing by its name alone") from failed


def _draw_cutout(words: str,
                 subject: str,
                 choice: tuple[ImageModelSpec, str]) -> GeneratedPictureResult:
    """Give me the cut-out of a picture of `words` drawn by the chosen model on the chosen device, or the kept one."""

    spec, device = choice
    cached = _find_cached_cutout(words=words, subject=subject, models=(spec,))
    if cached is not None:
        return cached

    # 2. the picture on a green screen, keyed; a thing the key cannot keep is drawn again on magenta
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    problem_list = []
    keyed_share = None
    for screen in _list_screens(spec):
        print(f"  make: {words} ({spec.name} on {device}, {screen} {'background' if screen == WHITE_SCREEN else 'screen'})",
              flush=True)
        started = time.monotonic()
        picture_path = _build_picture_path(words=words, subject=subject, spec=spec, screen=screen)
        prompt = _build_prompt(subject=subject, screen=screen)
        picture = _picture_maker(spec=spec, device=device, prompt=prompt).convert("RGB")
        picture.save(picture_path)
        cutout = _build_cutout(picture_path, screen)
        if screen == WHITE_SCREEN:
            # the cut-out model itself refuses a cut keeping too little; there is no screen colour to measure
            problem = None if cutout else "the cut-out model found no thing on the white background"
        else:
            problem, keyed_share = _find_key_problem(picture=picture, cutout_path=cutout, screen=screen,
                                                     earlier_keyed_share=keyed_share)
        if problem is None:
            print(f"    made in {time.monotonic() - started:.1f} s", flush=True)
            return GeneratedPictureResult(path=cutout, credit=spec.credit)
        print(f"    not kept in {time.monotonic() - started:.1f} s: {problem}", flush=True)
        if cutout is not None:
            Path(cutout).unlink()                 # a bad cut-out kept beside its picture would be served next time
        problem_list.append(f"on {screen}: {problem}")

    raise PictureNotMadeError(detail=f"the picture made of `{words}` could not be cut out of its screen "
                                     f"({'; '.join(problem_list)})",
                              fix="name the thing with other plain words, or show it by its name alone")


SCENE_PROMPT = "{subject}, cinematic illustration, soft natural light, wide composition, no text, no letters, no logos"


def _build_scene_path(words: str,
                      subject: str,
                      spec: ImageModelSpec) -> Path:
    # with no description the subject is the designer's words, the key a scene drawn before the picture writer had
    if model_endpoint_client.find_endpoints(kind="image"):
        key = _build_cache_key(spec=spec, prompt=SCENE_PROMPT.format(subject=subject))
    else:
        key = hashlib.sha256(f"{spec.name}|{spec.side_px}|{SEED}|{subject}".encode("utf-8")).hexdigest()[:12]

    return CACHE_DIR / f"scene-{'-'.join(re.findall(r'[A-Za-z0-9]+', words)[:6])}-{spec.name}-{key}.png"


def build_generated_scene(words: str) -> GeneratedPictureResult:
    """Give me a whole picture of `words` drawn by the best scene model the server of `providers.image.url` lists, with
    its credit, made once and kept by its words and model; PictureNotMadeError when no server is named or it cannot
    draw it."""

    words = " ".join(words.split())
    if not model_endpoint_client.find_endpoints(kind="image"):
        raise PictureNotMadeError(detail=f"no image model server is named to draw the scene `{words}`: "
                                         f"{model_endpoint_client.describe_missing_url(kind='image')}",
                                  fix="leave the picture out: the title stands on its own")

    return _draw_scene_through_server(words=words)


def _draw_scene_through_server(words: str) -> GeneratedPictureResult:
    """Give me a whole picture of `words` drawn by the server of `providers.image.url`, or the one kept from it before;
    a server that fails is PictureNotMadeError naming it."""

    endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
    spec = _choose_server_model(endpoint=endpoint, need=SCENE_NEED)
    description = _picture_describer(words, SCENE_NEED.draws) if _picture_describer is not None else None
    subject = description.strip().rstrip(".") if description else words
    cached = _build_scene_path(words=words, subject=subject, spec=spec)
    if cached.is_file():
        return GeneratedPictureResult(path=str(cached), credit=spec.credit)
    try:
        return _draw_scene(words=words, subject=subject, choice=(spec, SERVER_DEVICE))
    except ModelEndpointError as failed:
        raise PictureNotMadeError(detail=f"the image server did not draw the scene `{words}`: {failed}",
                                  fix="leave the picture out: the title stands on its own") from failed


def _draw_scene(words: str,
                subject: str,
                choice: tuple[ImageModelSpec, str]) -> GeneratedPictureResult:
    spec, device = choice
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"  scene: {words} ({spec.name} on {device})", flush=True)
    started = time.monotonic()
    picture = _picture_maker(spec=spec, device=device, prompt=SCENE_PROMPT.format(subject=subject)).convert("RGB")
    picture_path = _build_scene_path(words=words, subject=subject, spec=spec)
    picture.save(picture_path)
    print(f"    made in {time.monotonic() - started:.1f} s", flush=True)

    return GeneratedPictureResult(path=str(picture_path), credit=spec.credit)
