"""Draw and edit pictures with Ideogram 4.6 dev, run through Ideogram's own `ideogram4` package (the `ideogram` runner of
`image-models.json`).

The package is no diffusers pipeline: it loads all its weights from one folder (`Ideogram4_6PipelineConfig.weights_repo`),
takes the reference pictures of an edit as `reference_images=[[...]]` and, when no size is given, draws at the size of the
first reference picture. The words go to the model as they are: no magic prompt (it calls a language model or a service on
the internet) and no Hive screening (it sends the prompt and the pictures to Hive), so nothing leaves this machine, and the
weights are read from the models folder with no download.

On a card too small for the nf4 text model and transformer together (under 12 GiB; measured on an RTX 3070 Ti with 8 GB),
the text model waits in main memory and comes onto the card only while it reads a prompt, while the transformer waits in
main memory.

Host side: torch and `ideogram4` are imported when the first picture comes, so the program starts without them."""

from __future__ import annotations

import functools
import importlib
import importlib.util
import os
import sys

from PIL import Image

from models.ideogram_draw_request import IdeogramDrawRequest

__all__ = ["draw_picture", "find_unavailable_reason", "load_pipeline", "needs_text_model_swap", "prepare_environment"]

PACKAGE_NAME = "ideogram4"
PIPELINE_MODULE_NAME = "ideogram4.pipeline_ideogram4_6"
SAMPLER_PRESET_NAME = "V4_6_TURBO_12"            # the one preset Ideogram 4.6 dev ships: 12 steps, no guidance
HUB_KERNELS_VARIABLE = "USE_HUB_KERNELS"         # transformers' download of ready-made kernels; on Windows it fails on triton
SUPPORTED_BACKENDS = ("mlx", "cuda")             # Apple's GPU (the fp8 build) and an NVIDIA card (the nf4 build)
SMALL_CARD_BYTES = 12 * 1024 ** 3              # the nf4 text model (5.5 GB) and transformer (5.7 GB) need 11.2 GB together
CPU_DEVICE = "cpu"
CARD_DEVICE = "cuda"
MAC_DEVICE = "mps"                               # Apple's GPU: it has no float64, which the package's schedule asks for


def _is_package_installed() -> bool:
    """Is the `ideogram4` package importable here? A module blocked in `sys.modules` (set to None) counts as missing."""

    if PACKAGE_NAME in sys.modules:
        return sys.modules[PACKAGE_NAME] is not None

    return importlib.util.find_spec(PACKAGE_NAME) is not None


def _move_module(torch,
                 module,
                 device: str) -> None:
    """Move a module to `device`, bitsandbytes 4-bit layers included, past transformers' guard against `.to` on them."""

    torch.nn.Module.to(module, device)
    if device == CPU_DEVICE:
        torch.cuda.empty_cache()


def _park_text_model(*args,
                     original_loader,
                     torch,
                     **keyword_dict):
    """Load the text model as the package does, then keep it in main memory until a prompt needs it."""

    tokenizer, text_model = original_loader(*args, **keyword_dict)
    _move_module(torch=torch, module=text_model, device=CPU_DEVICE)

    return tokenizer, text_model


def _encode_text_with_swap(*args,
                           pipeline,
                           original_encoder,
                           torch,
                           **keyword_dict):
    """Put the text model on the card for the prompt, with the transformer in main memory, then give the card back."""

    _move_module(torch=torch, module=pipeline.conditional_transformer, device=CPU_DEVICE)
    _move_module(torch=torch, module=pipeline.text_encoder, device=CARD_DEVICE)
    try:
        return original_encoder(*args, **keyword_dict)
    finally:
        _move_module(torch=torch, module=pipeline.text_encoder, device=CPU_DEVICE)
        _move_module(torch=torch, module=pipeline.conditional_transformer, device=CARD_DEVICE)


def _load_with_text_model_swap(package,
                               config,
                               torch):
    """Give me the pipeline loaded onto the card with the text model parked in main memory, and its text step swapping."""

    pipeline_module = importlib.import_module(PIPELINE_MODULE_NAME)
    original_loader = pipeline_module._load_qwen3_vl
    pipeline_module._load_qwen3_vl = functools.partial(_park_text_model, original_loader=original_loader, torch=torch)
    try:
        pipeline = package.Ideogram4_6Pipeline.from_pretrained(config=config, device=CARD_DEVICE, dtype=torch.bfloat16)
    finally:
        pipeline_module._load_qwen3_vl = original_loader
    pipeline._encode_text = functools.partial(_encode_text_with_swap, pipeline=pipeline,
                                              original_encoder=pipeline._encode_text, torch=torch)

    return pipeline


def _call_schedule_on_cpu(t,
                          schedule):
    """Give me `schedule(t)` worked out on the CPU, where float64 exists, and given back on the device `t` is on."""

    return schedule(t.to(CPU_DEVICE)).to(t.device)


def _build_schedule_on_cpu(*args,
                           original,
                           **keyword_dict):
    """Give me the schedule `original` builds, called on the CPU: Ideogram's schedule asks for float64, which Apple's GPU
    has none of."""

    return functools.partial(_call_schedule_on_cpu, schedule=original(*args, **keyword_dict))


def _wrap_schedule_builder_on_cpu() -> None:
    """Make the schedules the package builds from now on work on the CPU, once however often a pipeline loads."""

    pipeline_module = importlib.import_module(PIPELINE_MODULE_NAME)
    builder = pipeline_module.get_schedule_for_resolution
    if getattr(builder, "func", None) is not _build_schedule_on_cpu:
        pipeline_module.get_schedule_for_resolution = functools.partial(_build_schedule_on_cpu, original=builder)


def prepare_environment() -> None:
    """Switch transformers' hub kernels off before it loads: on Windows it fails on a missing triton otherwise."""

    os.environ.setdefault(HUB_KERNELS_VARIABLE, "NO")


def needs_text_model_swap(device: str,
                          card_bytes: int | None) -> bool:
    """Does a card of `card_bytes` on `device` need the text model to wait in main memory? A Mac has no card to swap."""

    return device == CARD_DEVICE and card_bytes is not None and card_bytes < SMALL_CARD_BYTES


def find_unavailable_reason(backend: str) -> str | None:
    """Give me why Ideogram 4.6 dev cannot run on a machine whose models run on `backend`, or None when it can."""

    if backend not in SUPPORTED_BACKENDS:
        return ("needs an NVIDIA graphics card (its nf4 build) or a Mac with Apple silicon (its fp8 build): this machine "
                "has neither")
    if not _is_package_installed():
        return ("its program is not set up: the `ideogram4` package is not installed (`pip install -e \".[host]\"` "
                "installs it)")

    return None


def load_pipeline(weights_dir: str,
                  device: str):
    """Give me Ideogram 4.6 dev loaded from the folder `weights_dir` onto `device`, ready to draw."""

    prepare_environment()
    torch = importlib.import_module("torch")
    package = importlib.import_module(PACKAGE_NAME)
    config = package.Ideogram4_6PipelineConfig()
    config.weights_repo = weights_dir
    card_bytes = None
    if device == CARD_DEVICE:
        card_bytes = torch.cuda.get_device_properties(torch.cuda.current_device()).total_memory
    if needs_text_model_swap(device=device, card_bytes=card_bytes):
        return _load_with_text_model_swap(package=package, config=config, torch=torch)
    if device == MAC_DEVICE:
        _wrap_schedule_builder_on_cpu()

    return package.Ideogram4_6Pipeline.from_pretrained(config=config, device=device, dtype=torch.bfloat16)


def draw_picture(pipeline,
                 request: IdeogramDrawRequest) -> Image.Image:
    """Give me the picture the request asks for: its width and height, or the size of its first reference picture when it
    names none."""

    package = importlib.import_module(PACKAGE_NAME)
    preset = package.PRESETS_4_6[SAMPLER_PRESET_NAME]
    size_dict = {} if request.width_px is None else {"width": request.width_px, "height": request.height_px}
    picture_list = pipeline(prompts=request.prompt, reference_images=[request.reference_picture_list],
                            num_steps=request.steps, mu=preset.mu, std=preset.std, alpha=preset.alpha, seed=request.seed,
                            raise_on_caption_issues=False, **size_dict)

    return picture_list[0]
