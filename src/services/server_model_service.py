"""The models `mvs serve-models` can install on this machine: every image model of `image-models.json` this system can
run, BEN3 for background removal, on a Mac Molmo 3 for pointing and Unlimited SVG for SVG drawings, and VelvetVoice's
voice. It says which of them are here, how large each download is, and installs the ones
asked for into the models folder. The server starts with the ones it finds and warns about the others; nothing is
downloaded until `mvs setup-model-server` is asked to.

Host side: huggingface_hub and its HTTP library are imported when a model is checked, sized or fetched, so the program
starts without them."""

from __future__ import annotations

import fnmatch
import importlib
import importlib.util
import sys
from collections.abc import Callable

from models.image_model_spec import ImageModelSpec
from models.server_model_errors import ModelInstallFailedError
from models.server_model_spec import ServerModelSetupHandles
from models.server_model_spec import ServerModelSpec
from services import asset_fetch_service
from services import background_removal_service
from services import image_generation_service
from services import pointing_service
from services import svg_drawing_service
from services import velvet_speech_service

__all__ = ["REAL_HANDLES", "find_download_size_bytes", "install_model", "list_missing_models", "list_server_models"]

# what each value of an image model's `draws` is called when the setup lists the model
DRAWS_WORDS_DICT = {"one-thing": "one thing on its own, cut out", "scene": "whole scenes"}


def _describe_image_model(spec: ImageModelSpec) -> str:
    draws_text = " and ".join(DRAWS_WORDS_DICT.get(draws, draws) for draws in spec.draws)

    return (f"Draws pictures: {draws_text}; {spec.gpu_memory_gb:g} GB of graphics memory, about "
            f"{spec.seconds_per_picture:g} s a picture on the owner's Mac")


def list_server_models(platform_name: str = sys.platform) -> list[ServerModelSpec]:
    """Give me every model the model server can install on this system: the allowed image models (an mflux one only on
    macOS, where Apple's MLX runs), BEN3, on macOS Molmo 3 and Unlimited SVG, which run on MLX too, and VelvetVoice's
    voice, which runs on the processor."""

    is_mac = platform_name == "darwin"
    image_spec_list = [spec for spec in image_generation_service.MODEL_LIST if spec.runner != "mflux" or is_mac]
    image_model_list = [ServerModelSpec(kind="image", name=spec.name, repository=spec.repository,
                                        file_patterns=spec.file_patterns, does=_describe_image_model(spec=spec))
                        for spec in image_spec_list]
    mlx_model_list = [pointing_service.MOLMO3_MODEL, svg_drawing_service.UNLIMITED_SVG_MODEL] if is_mac else []

    return [*image_model_list, background_removal_service.BEN3_MODEL, *mlx_model_list,
            velvet_speech_service.VELVETVOICE_MODEL]


def _is_model_on_disk(model: ServerModelSpec) -> bool:
    if importlib.util.find_spec("huggingface_hub") is None:  # a machine set up with no model package holds no model
        return False

    return asset_fetch_service.is_model_on_disk(repository=model.repository, file_patterns=model.file_patterns)


def list_missing_models(model_list: list[ServerModelSpec],
                        is_model_on_disk: Callable[[ServerModelSpec], bool] = _is_model_on_disk,
                        list_installed_image_names: Callable[[], frozenset[str]]
                        = image_generation_service.list_installed_model_names) -> list[ServerModelSpec]:
    """Give me the models of `model_list` this machine has not installed. An image model counts as installed the way the
    picture side counts it (an mflux model also needs its command), every other model when its files are on disk."""

    installed_image_name_set = list_installed_image_names()

    return [model for model in model_list
            if (model.name not in installed_image_name_set if model.kind == "image" else not is_model_on_disk(model))]


def find_download_size_bytes(model: ServerModelSpec) -> int | None:
    """Give me how many bytes installing `model` downloads, read from its Hugging Face repository, or None when the
    repository cannot be reached or this machine has no huggingface_hub to ask it with."""

    if importlib.util.find_spec("huggingface_hub") is None:
        return None
    huggingface_hub = importlib.import_module("huggingface_hub")
    transport_error = importlib.import_module("httpx2").HTTPError     # huggingface_hub's HTTP library: no connection
    try:
        info = huggingface_hub.HfApi().model_info(model.repository, files_metadata=True)
    except (transport_error, huggingface_hub.errors.HfHubHTTPError):  # offline, or the repository refused: size unknown
        return None
    size_list = [sibling.size or 0 for sibling in info.siblings
                 if any(fnmatch.fnmatch(sibling.rfilename, pattern) for pattern in model.file_patterns)]

    return sum(size_list)


def install_model(model: ServerModelSpec) -> None:
    """Download the files of `model` into the models folder; a file already there is not fetched again.
    ModelInstallFailedError saying why, when the download fails."""

    if importlib.util.find_spec("huggingface_hub") is None:
        raise ModelInstallFailedError(f"{model.name} was not installed: this machine has no huggingface_hub to download "
                                      f"it with; requirements-host.txt installs it")
    huggingface_hub = importlib.import_module("huggingface_hub")
    transport_error = importlib.import_module("httpx2").HTTPError     # huggingface_hub's HTTP library: no connection
    try:
        asset_fetch_service.fetch_model(repository=model.repository, file_patterns=model.file_patterns)
    except (transport_error, huggingface_hub.errors.HfHubHTTPError, OSError) as failure:  # OSError: a full disk
        raise ModelInstallFailedError(f"{model.name} was not installed: {failure}") from failure


REAL_HANDLES = ServerModelSetupHandles(list_missing_models=lambda model_list: list_missing_models(model_list=model_list),
                                       find_download_size_bytes=find_download_size_bytes,
                                       install_model=install_model)
