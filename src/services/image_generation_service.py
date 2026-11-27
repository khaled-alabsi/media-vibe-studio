"""Make a picture of a thing no library holds: an image model draws it on a flat green screen at its own size, a
chroma key lifts it off the screen, and the cut-out is kept by its words, model and screen. A thing of the screen's own
colour (a leaf) is drawn again on magenta. The key left no white halo and no green ring where the cut-out model of
white pictures did (measured). The small model (SDXS) is the exception: it paints the
thing itself in the screen's colour, so it draws on white and the cut-out model lifts the thing off.

The models are listed in `image-models.json` with what each can draw; this machine uses the listed ones it holds and
its settings allow. A picture is drawn by the best of them that can draw what it needs and fits what this Mac holds at
that moment: on a free GPU the best quality first (Iris-3B, then FLUX.2 klein 4B, then SDXS-512), else a model that
runs on the CPU (SDXS-512, 8 s). The GPU is free only when no large language model is loaded and the unused memory
covers the model plus GPU_HEADROOM_GB: two models on one GPU have crashed this machine.

When no model here can draw it on the GPU now (another program's language model holds it, or none is installed), the
picture is drawn on another machine of the network (`image.hosts`, `picture_host_service`) before it falls to the CPU
model or is left out.
"""

from __future__ import annotations

import dataclasses
import gc
import hashlib
import importlib
import io
import json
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
import huggingface_hub
from huggingface_hub.errors import LocalEntryNotFoundError
from models.image_generation_errors import PictureHostError
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import GeneratedPictureResult
from models.image_model_spec import ImageModelSpec
from models.image_model_spec import MachineStateSnapshot
from models.image_model_spec import PictureNeedRequest
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.picture_request import PictureRequest
from services import chat_model_service
from services import chroma_key_service
from services import image_cutout_service
from services import image_model_catalogue_service
from services import image_wire_service
from services import language_model_host_service
from services import model_endpoint_client
from services import picture_host_service

__all__ = ["CACHE_DIR", "CATALOGUE", "MAKE_NEED", "MODEL_LIST", "SCENE_NEED", "build_generated_cutout", "build_generated_scene",
           "choose_model", "find_model", "read_machine_state", "release_image_model", "set_machine_state_reader",
           "set_picture_describer", "set_picture_maker", "synthesize_picture"]

SEED = 7                                         # the same words make the same picture
IMAGES_PATH = "images/generations"               # where a model server is asked for a picture, under its `/v1`
SERVER_DEVICE = "server"                         # the "device" of a picture drawn by the server `providers.image.url` names
MFLUX_TIMEOUT_S = 600                            # one mflux picture took 44 s (Iris-3B) to 262 s (Ming-Image)
GPU_HEADROOM_GB = 3.0                            # unused memory kept free beside the model
CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "generated"
LMS_PATH = Path.home() / ".lmstudio" / "bin" / "lms"
LANGUAGE_MODEL_PROCESSES = "ollama runner|llama-server"   # Ollama's runner, and LM Studio's and llama.cpp's server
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

_loaded: dict[tuple[str, str], object] = {}      # the one pipeline held, by (model name, device)


def find_model(name: str) -> ImageModelSpec:
    """Give me the listed model of this name; KeyError naming the listed ones when there is none."""

    for spec in MODEL_LIST:
        if spec.name == name:
            return spec

    raise KeyError(f"no image model `{name}` is listed and allowed (listed: {', '.join(s.name for s in MODEL_LIST)})")


def _read_unused_memory_gb() -> float:
    """Memory a model can take now: free pages plus the inactive and speculative ones macOS hands back on demand.
    `top`'s "unused" counts the file cache as used, so with no language model loaded it showed 3.4 GB where about
    22 GB were there to take, and the better image model was never chosen."""

    try:
        stats = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=60).stdout
    except FileNotFoundError:                     # no `vm_stat` (Windows): not a Mac, so no unified memory to take
        return 0.0
    page_size = re.search(r"page size of (\d+) bytes", stats)
    counts = {name: re.search(rf"Pages {name}:\s+(\d+)", stats) for name in ("free", "inactive", "speculative")}
    if page_size is None or any(found is None for found in counts.values()):
        return 0.0                                # unreadable: counted as no room, so the GPU is never taken blind

    return sum(int(found.group(1)) for found in counts.values()) * int(page_size.group(1)) / 1024 ** 3


def _is_language_model_loaded() -> bool:
    if LMS_PATH.is_file():
        listing = subprocess.run([str(LMS_PATH), "ps", "--json"], capture_output=True, text=True, timeout=60)
        try:
            if listing.returncode != 0 or json.loads(listing.stdout or "[]"):
                return True                       # a model is loaded, or LM Studio cannot say: the GPU is not taken
        except json.JSONDecodeError:
            return True
    try:
        runners = subprocess.run(["pgrep", "-f", LANGUAGE_MODEL_PROCESSES], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:                     # no `pgrep` (Windows): no runner of Ollama or llama.cpp can be listed
        return False

    return runners.returncode == 0


def _find_mflux_command(spec: ImageModelSpec) -> Path:
    return Path(sys.executable).parent / spec.mflux_command


def _is_model_installed(spec: ImageModelSpec) -> bool:
    if spec.runner == "mflux" and not _find_mflux_command(spec=spec).is_file():
        return False                              # mflux itself is not installed in this Python
    try:
        huggingface_hub.snapshot_download(spec.repository,
                                          allow_patterns=list(spec.file_patterns),
                                          local_files_only=True)
    except LocalEntryNotFoundError:               # not in the models folder: `mvs fetch-assets` fetches it
        return False

    return True


def read_machine_state() -> MachineStateSnapshot:
    """Give me what this Mac holds now: a loaded language model, the unused memory, the image models on disk."""

    installed_names = frozenset(spec.name for spec in MODEL_LIST if _is_model_installed(spec))

    return MachineStateSnapshot(is_language_model_loaded=_is_language_model_loaded(),
                                unused_memory_gb=_read_unused_memory_gb(),
                                installed_model_names=installed_names)


def _can_draw(spec: ImageModelSpec,
              need: PictureNeedRequest) -> bool:
    if need.needs_reference_picture and not spec.can_take_reference_picture:
        return False

    return need.draws in spec.draws


def choose_model(state: MachineStateSnapshot,
                 need: PictureNeedRequest = MAKE_NEED) -> tuple[ImageModelSpec, str] | None:
    """Give me the model and the device (`mps` or `cpu`) a picture is made with on this machine now: the best model
    that can draw what the picture needs and whose memory fits a free GPU, else one that runs on the CPU; None when no
    installed model can draw it."""

    installed_list = [spec for spec in MODEL_LIST
                      if spec.name in state.installed_model_names and _can_draw(spec=spec, need=need)]
    held_on_gpu = [spec for spec in installed_list if (spec.name, "mps") in _loaded]
    # 1. a model this process already holds on the GPU is counted in the used memory, so only a language model sends
    #    it away
    if held_on_gpu and not state.is_language_model_loaded:
        return held_on_gpu[0], "mps"

    # 2. a free GPU: no language model, and room for the model beside what is used
    if not state.is_language_model_loaded:
        for spec in installed_list:
            if state.unused_memory_gb >= spec.gpu_memory_gb + GPU_HEADROOM_GB:
                return spec, "mps"

    # 3. the CPU, the last way
    for spec in installed_list:
        if spec.can_run_on_cpu:
            return spec, "cpu"

    return None


def release_image_model() -> None:
    """Free the memory the image model holds."""

    if not _loaded:
        return
    _loaded.clear()
    gc.collect()
    torch = importlib.import_module("torch")
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()


def _load_pipeline(spec: ImageModelSpec,
                   device: str):
    if (spec.name, device) in _loaded:
        return _loaded[(spec.name, device)]
    release_image_model()                         # one image model at a time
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
    dtype = getattr(torch, spec.gpu_dtype) if device == "mps" else torch.float32
    pipeline = getattr(diffusers, spec.pipeline_class).from_pretrained(spec.repository,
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
                     seed: int = SEED) -> Image.Image:
    """Give me one picture drawn by the model's mflux command, in a process of its own on Apple's GPU."""

    release_image_model()                         # one image model at a time: a held diffusers pipeline goes first
    with tempfile.TemporaryDirectory() as work_folder:
        output_path = Path(work_folder) / "picture.png"
        finished = subprocess.run([str(_find_mflux_command(spec=spec)),
                                   "--model", spec.repository,
                                   "--base-model", spec.mflux_base_model,
                                   "--prompt", prompt,
                                   "--width", str(spec.side_px),
                                   "--height", str(spec.side_px),
                                   "--steps", str(spec.steps),
                                   "--seed", str(seed),
                                   "--no-exif",
                                   "--output", str(output_path)],
                                  capture_output=True,
                                  text=True,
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
                           prompt: str) -> PictureRequest:
    """Give me what a model server is asked to draw: the model, the words and every setting this program fixes."""

    return PictureRequest(model=spec.name, prompt=prompt, side_px=spec.side_px, seed=SEED, steps=spec.steps,
                          guidance=spec.guidance)


def _draw_picture_through_server(spec: ImageModelSpec,
                                 prompt: str) -> Image.Image:
    """Give me the picture the server of `providers.image.url` draws for the prompt; ModelEndpointError when it cannot."""

    endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
    body = image_wire_service.build_picture_request_body(request=_build_picture_request(spec=spec, prompt=prompt))
    answer = model_endpoint_client.send_json(endpoint=endpoint, path=IMAGES_PATH, body=body)
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=IMAGES_PATH, answer=answer)
    picture = Image.open(io.BytesIO(model_endpoint_client.read_base64_field(endpoint=endpoint, path=IMAGES_PATH,
                                                                            answer=item, field="b64_json")))
    picture.load()

    return picture


def synthesize_picture(request: PictureRequest,
                       device: str) -> Image.Image:
    """Give me the picture a request asks for, drawn on this machine (never through a server): what a model server that
    answers `POST /v1/images/generations` runs. The request's own size, seed, steps and guidance replace the model's."""

    spec = find_model(name=request.model)
    spec = dataclasses.replace(spec,
                               side_px=request.side_px or spec.side_px,
                               steps=request.steps or spec.steps,
                               guidance=spec.guidance if request.guidance is None else request.guidance)

    return _draw_picture(spec=spec, device=device, prompt=request.prompt, seed=SEED if request.seed is None else request.seed)


def _draw_picture(spec: ImageModelSpec,
                  device: str,
                  prompt: str,
                  seed: int = SEED) -> Image.Image:
    """Give me one square picture of the model's own size for the prompt, the same every time for the same words."""

    if device == SERVER_DEVICE:
        return _draw_picture_through_server(spec=spec, prompt=prompt)
    if spec.runner == "mflux":
        return _draw_with_mflux(spec=spec, prompt=prompt, seed=seed)
    pipeline = _load_pipeline(spec=spec, device=device)
    torch = importlib.import_module("torch")
    generator = torch.Generator(device="cpu").manual_seed(seed)
    result = pipeline(prompt=prompt,
                      width=spec.side_px,
                      height=spec.side_px,
                      num_inference_steps=spec.steps,
                      guidance_scale=spec.guidance,
                      generator=generator)

    return result.images[0]


_picture_maker: Callable[..., Image.Image] = _draw_picture
_machine_state_reader: Callable[..., MachineStateSnapshot] = read_machine_state
_picture_describer: Callable[[str, str], str | None] | None = None


def set_picture_maker(maker: Callable[..., Image.Image]) -> Callable[..., Image.Image]:
    """Make pictures with `maker(spec=, device=, prompt=)` from now on (a test's fake); give me the one it replaces."""

    global _picture_maker
    previous, _picture_maker = _picture_maker, maker

    return previous


def set_machine_state_reader(reader: Callable[..., MachineStateSnapshot]) -> Callable[..., MachineStateSnapshot]:
    """Read the machine's state with `reader()` from now on (a test's fake); give me the one it replaces."""

    global _machine_state_reader
    previous, _machine_state_reader = _machine_state_reader, reader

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

    if spec.name in WHITE_BACKGROUND_MODELS and image_cutout_service.is_available():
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
        body = image_wire_service.build_picture_request_body(request=_build_picture_request(spec=spec, prompt=prompt))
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


def _draw_cutout_on_hosts(words: str,
                          subject: str) -> GeneratedPictureResult | None:
    """Give me the cut-out of `words` another machine of the network drew, or one kept here from such a drawing; None
    when no host is set or none drew it."""

    if not config.settings.image.hosts:
        return None
    # a GPU model's cut-out kept here, drawn here before or by a host, is served before a host is asked again
    gpu_model_tuple = tuple(spec for spec in CATALOGUE if not spec.can_run_on_cpu)
    cached = _find_cached_cutout(words=words, subject=subject, models=gpu_model_tuple)
    if cached is not None:
        return cached
    try:
        return picture_host_service.draw_picture_on_hosts(words=words,
                                                          kind="cutout",
                                                          description=subject,
                                                          cache_dir=CACHE_DIR)
    except PictureHostError:
        return None                               # each host printed its reason; this machine's own way comes next


def build_generated_cutout(words: str,
                           may_free_gpu: bool | None = None,
                           may_ask_hosts: bool = True) -> GeneratedPictureResult:
    """Give me the cut-out of a picture of `words` made by an image model, with its credit, made once and kept by its
    words and model; PictureNotMadeError when no model can make it or the cut-out fails.
    `may_free_gpu`: whether the language model this machine holds may be unloaded for it (None: when a worker of the
    program calls it); `may_ask_hosts`: whether another machine of the network may draw it."""

    words = " ".join(re.findall(r"[a-z0-9]+", words.lower()))
    # the run's picture writer describes the thing in full (the owner: the few words gave pictures that "make no
    # sense"); a refusal by its critic rises to the scene designer
    subject = _find_subject(words=words, draws=MAKE_NEED.draws)
    # the best model's picture is kept for good; a weaker model's only while the better one cannot run: a cocoa pod
    # SDXS drew on the CPU was served again when klein was free to draw a good one
    cached = _find_cached_cutout(words=words, subject=subject, models=MODEL_LIST[:1])
    if cached is not None:
        return cached
    if model_endpoint_client.find_endpoints(kind="image"):
        return _draw_cutout_through_server(words=words, subject=subject)

    # 1. the model: the best that is installed, with the GPU the program's own language model holds freed for it (the
    #    owner: the program holds that memory itself, so it must unload what the current step does not use, never fall
    #    back to a weaker model because of it); only a GPU held by something the program cannot unload sends a picture
    #    to a smaller model or the CPU. A model this Mac holds while every worker calls another host is another
    #    program's, and is never unloaded
    state = _machine_state_reader()
    choice = choose_model(state=state)
    is_gpu_ours = chat_model_service.does_program_use_this_macs_models() if may_free_gpu is None else may_free_gpu
    is_gpu_wanted = state.is_language_model_loaded and (choice is None or choice[1] == "cpu") and is_gpu_ours
    if is_gpu_wanted:
        with language_model_host_service.free_gpu() as is_freed:
            if is_freed:
                choice = choose_model(state=_machine_state_reader())
            # the image model leaves the GPU before the block ends, which loads the language model again: left held, it
            # shared the Mac's memory with the language model (the owner: two models on the GPU at once)
            if choice is not None:
                try:
                    return _draw_cutout(words=words, subject=subject, choice=choice)
                finally:
                    release_image_model()

    # 2. no model here can draw it on the GPU now: another machine of the network draws it with its GPU, before the
    #    CPU model here (the owner: "you forget you have the image generator")
    if (choice is None or choice[1] == "cpu") and may_ask_hosts:
        drawn_elsewhere = _draw_cutout_on_hosts(words=words, subject=subject)
        if drawn_elsewhere is not None:
            return drawn_elsewhere
    if choice is None:
        raise PictureNotMadeError(detail=f"no image model is installed to make `{words}`",
                                  fix="use a picture of a library (`object:`) or a `photo:`, or show the "
                                      "thing by its name alone; `mvs fetch-assets` installs the image models")
    try:
        return _draw_cutout(words=words, subject=subject, choice=choice)
    finally:
        release_image_model()


def _choose_server_model(endpoint: ModelEndpointSpec,
                         need: PictureNeedRequest) -> ImageModelSpec:
    """Give me the best model of `image-models.json` that the server lists in `GET /models` and that draws what `need`
    asks; PictureNotMadeError when the server cannot be asked or lists none."""

    try:
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
    except ModelEndpointError as failed:
        raise PictureNotMadeError(detail=f"the image server did not list its models: {failed}",
                                  fix="start `mvs serve-models` on the host, or set `providers.image.url` to a server "
                                      "that answers") from failed
    served_name_set = {item.get("id") for item in listed.get("data", []) if isinstance(item, dict)}
    for spec in MODEL_LIST:
        if need.draws in spec.draws and spec.name in served_name_set:
            return spec

    raise PictureNotMadeError(detail=f"the image server {endpoint.base_url} lists no model that draws "
                                     f"'{need.draws}' ({sorted(map(str, served_name_set))})",
                              fix="serve an image model of `image-models.json` there, or show the thing by its name alone")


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

    return CACHE_DIR / f"scene-{'-'.join(words.split()[:6])}-{spec.name}-{key}.png".replace("/", "-")


def _draw_scene_on_hosts(words: str,
                         subject: str,
                         reason: str,
                         may_ask_hosts: bool) -> GeneratedPictureResult:
    """Give me the scene another machine of the network drew, or one kept here from such a drawing; PictureNotMadeError
    saying `reason` no model here can draw it, and why no host drew it."""

    detail = f"no image model can draw the scene `{words}` on this Mac now{reason}"
    fix = "leave the picture out: the title stands on its own"
    if not may_ask_hosts or not config.settings.image.hosts:
        raise PictureNotMadeError(detail=detail, fix=fix)
    # a picture of this description kept here, drawn here before or by a host, by any model
    for spec in CATALOGUE:
        cached = _build_scene_path(words=words, subject=subject, spec=spec)
        if SCENE_NEED.draws in spec.draws and cached.is_file():
            return GeneratedPictureResult(path=str(cached), credit=spec.credit)
    try:
        return picture_host_service.draw_picture_on_hosts(words=words,
                                                          kind="scene",
                                                          description=subject,
                                                          cache_dir=CACHE_DIR)
    except PictureHostError as failed:
        raise PictureNotMadeError(detail=f"{detail}, and no machine of the network drew it ({failed.detail})",
                                  fix=fix) from None


def build_generated_scene(words: str,
                          may_free_gpu: bool | None = None,
                          may_ask_hosts: bool = True) -> GeneratedPictureResult:
    """Give me a whole picture of `words` made by the best scene model, with its credit, made once and kept by its words
    and model. A language model on the GPU is unloaded for the drawing and loaded again after it (the owner: "unload
    whatever currently is used in the GPU, then load the image model, generate the image, unload it, then load the
    worker again"); when no model here can draw it, another machine of the network draws it; PictureNotMadeError when
    none can. `may_free_gpu` and `may_ask_hosts` as for `build_generated_cutout`."""

    words = " ".join(words.split())
    if model_endpoint_client.find_endpoints(kind="image"):
        return _draw_scene_through_server(words=words)
    state = _machine_state_reader()
    # only the best installed model's picture is kept: a picture a lower model drew for the same words came back from the
    # cache whenever it existed, so the opening of a round stayed Iris's after Z-Image became the default
    best = next((spec for spec in MODEL_LIST
                 if SCENE_NEED.draws in spec.draws and spec.name in state.installed_model_names), None)
    choice = choose_model(state=state, need=SCENE_NEED)
    is_gpu_ours = chat_model_service.does_program_use_this_macs_models() if may_free_gpu is None else may_free_gpu
    # the reason names what is missing: with no scene model on disk, blaming another program's model sent a session
    # looking for a model on the GPU when the fix was the models folder (`mvs fetch-assets`)
    if best is None:
        held_reason = ": no image model that draws a scene is installed here (`mvs fetch-assets`)"
    else:
        held_reason = "" if is_gpu_ours else ": another program's language model holds its GPU"
    if choice is None and not is_gpu_ours:
        # decided before the picture writer and its critic are asked: with another program's model on the GPU and no
        # machine of the network to draw it, the picture cannot be drawn, and both workers wrote and judged a
        # description for nothing; a picture drawn earlier for the same words still serves
        drawn_before = (sorted(CACHE_DIR.glob(_build_scene_path(words=words, subject="", spec=best).name
                                              .rsplit("-", 1)[0] + "-*.png")) if best is not None else [])
        if drawn_before:
            return GeneratedPictureResult(path=str(drawn_before[0]), credit=best.credit)
        if not may_ask_hosts or not config.settings.image.hosts:
            raise PictureNotMadeError(detail=f"no image model can draw the scene `{words}` on this Mac now{held_reason}",
                                      fix="leave the picture out: the title stands on its own")
    description = _picture_describer(words, SCENE_NEED.draws) if _picture_describer is not None else None
    subject = description.strip().rstrip(".") if description else words
    if best is not None:
        cached = _build_scene_path(words=words, subject=subject, spec=best)
        if cached.is_file():
            return GeneratedPictureResult(path=str(cached), credit=best.credit)
    if choice is None and is_gpu_ours:
        # the program's own language model holds the GPU: free it for the drawing, then give it back
        with language_model_host_service.free_gpu() as is_freed:
            if is_freed:
                choice = choose_model(state=_machine_state_reader(), need=SCENE_NEED)
            if choice is not None:
                return _draw_scene(words=words, subject=subject, choice=choice)
    if choice is None:
        return _draw_scene_on_hosts(words=words, subject=subject, reason=held_reason, may_ask_hosts=may_ask_hosts)

    return _draw_scene(words=words, subject=subject, choice=choice)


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
    release_image_model()                         # the GPU goes back to the language model
    print(f"    made in {time.monotonic() - started:.1f} s", flush=True)

    return GeneratedPictureResult(path=str(picture_path), credit=spec.credit)
