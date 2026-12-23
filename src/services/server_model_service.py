"""The models `mvs serve-models` can install on this machine: every image model of `image-models.json` this system can
run, BEN3 for background removal, 4xNomos8kDAT to enlarge photos, on a Mac Molmo 3 for pointing and Unlimited SVG for SVG drawings, VelvetVoice's
voice, six music models (ACE-Step 1.5, Magenta RealTime 2 small, HeartMuLa 3B, Stable Audio 3 small-music and medium,
ACE Music V1 Flash), Vidu S3 Avatar for the talking presenter, two video models (Wan 2.1 VACE 1.3B and Wan 2.1
text-to-video 1.3B) and Demucs for the voice split. It says which of them are here, how large each download
is, and installs the ones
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

import config
from models.image_model_spec import ImageModelSpec
from models.server_model_errors import ModelInstallFailedError
from models.server_model_spec import ServerModelSetupHandles
from models.server_model_spec import ServerModelSpec
from services import asset_fetch_service
from services import background_removal_service
from services import image_generation_service
from services import music_generation_service
from services import photo_upscale_service
from services import pointing_service
from services import svg_drawing_service
from services import velvet_speech_service
from services import vidu_avatar_service
from services import video_generation_service
from services import voice_split_service

__all__ = ["REAL_HANDLES", "find_download_size_bytes", "install_model", "list_missing_models", "list_server_models"]

# what each value of an image model's `draws` is called when the setup lists the model
DRAWS_WORDS_DICT = {"one-thing": "one thing on its own, cut out", "scene": "whole scenes"}


def _describe_image_model(spec: ImageModelSpec) -> str:
    draws_text = " and ".join(DRAWS_WORDS_DICT.get(draws, draws) for draws in spec.draws)
    if spec.can_take_reference_picture:
        draws_text += "; edits pictures from reference pictures"
    if spec.gpu_memory_gb is None or spec.seconds_per_picture is None:
        measured_text = "memory and time not measured on the owner's Mac"
    else:
        measured_text = (f"{spec.gpu_memory_gb:g} GB of graphics memory, about {spec.seconds_per_picture:g} s a picture "
                         f"on the owner's Mac")

    return f"Draws pictures: {draws_text}; {measured_text}"


def list_server_models(platform_name: str = sys.platform) -> list[ServerModelSpec]:
    """Give me every model the model server can install on this system: the allowed image models (an mflux one only on
    macOS, where Apple's MLX runs), BEN3, 4xNomos8kDAT, on macOS Molmo 3 and Unlimited SVG, which run on MLX too, VelvetVoice's voice,
    which runs on the processor, the six music models, Vidu S3 Avatar, the two video models and Demucs, each of which the
    server lists as unavailable on a machine that cannot run it."""

    is_mac = platform_name == "darwin"
    image_spec_list = [spec for spec in image_generation_service.MODEL_LIST if spec.runner != "mflux" or is_mac]
    image_model_list = [ServerModelSpec(kind="image", name=spec.name,
                                        repository=image_generation_service.find_build_repository(spec=spec,
                                                                                                  platform_name=platform_name),
                                        file_patterns=spec.file_patterns, does=_describe_image_model(spec=spec),
                                        is_gated=spec.is_gated)
                        for spec in image_spec_list]
    mlx_model_list = [pointing_service.MOLMO3_MODEL, svg_drawing_service.UNLIMITED_SVG_MODEL] if is_mac else []

    return [*image_model_list, background_removal_service.BEN3_MODEL, photo_upscale_service.NOMOS_MODEL, *mlx_model_list,
            velvet_speech_service.VELVETVOICE_MODEL, *music_generation_service.MUSIC_MODEL_LIST,
            vidu_avatar_service.VIDU_AVATAR_MODEL, *video_generation_service.VIDEO_MODEL_LIST,
            voice_split_service.DEMUCS_MODEL]


def _list_repositories(model: ServerModelSpec) -> list[tuple[str, tuple[str, ...]]]:
    """Give me the Hugging Face repositories of `model` with the files each one gives: its own, unless it has none (a model
    whose only file comes from another server), then its helpers'."""

    own_list = [(model.repository, model.file_patterns)] if model.repository else []

    return [*own_list, *model.helper_repository_list]


def _is_model_on_disk(model: ServerModelSpec) -> bool:
    if importlib.util.find_spec("huggingface_hub") is None:  # a machine set up with no model package holds no model
        return False
    repository_list = _list_repositories(model=model)
    is_every_repository_held = all(asset_fetch_service.is_model_on_disk(repository=repository, file_patterns=patterns)
                                   for repository, patterns in repository_list)

    return is_every_repository_held and all((config.MODELS_DIR / path).is_file() for _, path in model.helper_file_list)


def _is_package_installed(package_name: str) -> bool:
    return importlib.util.find_spec(package_name) is not None


def list_missing_models(model_list: list[ServerModelSpec],
                        is_model_on_disk: Callable[[ServerModelSpec], bool] = _is_model_on_disk,
                        list_installed_image_names: Callable[[], frozenset[str]]
                        = image_generation_service.list_installed_model_names,
                        is_package_installed: Callable[[str], bool] = _is_package_installed) -> list[ServerModelSpec]:
    """Give me the models of `model_list` this machine has not installed. An image model counts as installed the way the
    picture side counts it (an mflux model also needs its command), every other model when its files are on disk and the
    packages it is loaded with are installed."""

    installed_image_name_set = list_installed_image_names()
    missing_model_list = []
    for model in model_list:
        if model.kind == "image":
            is_installed = model.name in installed_image_name_set
        else:
            is_installed = is_model_on_disk(model) and all(is_package_installed(name)
                                                           for name in model.required_package_list)
        if not is_installed:
            missing_model_list.append(model)

    return missing_model_list


def find_download_size_bytes(model: ServerModelSpec) -> int | None:
    """Give me how many bytes installing `model` downloads, read from its Hugging Face repositories and its helper files'
    servers, or None when one cannot be reached or this machine has no huggingface_hub to ask it with."""

    if importlib.util.find_spec("huggingface_hub") is None:
        return None
    huggingface_hub = importlib.import_module("huggingface_hub")
    transport_error = importlib.import_module("httpx2").HTTPError     # huggingface_hub's HTTP library: no connection
    size_list = []
    for repository, patterns in _list_repositories(model=model):
        try:
            info = huggingface_hub.HfApi().model_info(repository, files_metadata=True)
        except (transport_error, huggingface_hub.errors.HfHubHTTPError):  # offline, or the repository refused: unknown
            return None
        size_list.extend(sibling.size or 0 for sibling in info.siblings
                         if any(fnmatch.fnmatch(sibling.rfilename, pattern) for pattern in patterns))
    for address, _ in model.helper_file_list:
        file_size = asset_fetch_service.find_file_size_bytes(address=address)
        if file_size is None:
            return None
        size_list.append(file_size)

    return sum(size_list)


def install_model(model: ServerModelSpec) -> None:
    """Download the files of `model` and of its helper models into the models folder; a Hugging Face file already there
    is not fetched again.
    ModelInstallFailedError saying why, when the download fails."""

    if importlib.util.find_spec("huggingface_hub") is None:
        raise ModelInstallFailedError(f"{model.name} was not installed: this machine has no huggingface_hub to download "
                                      f"it with; requirements-host.txt installs it")
    huggingface_hub = importlib.import_module("huggingface_hub")
    transport_error = importlib.import_module("httpx2").HTTPError     # huggingface_hub's HTTP library: no connection
    try:
        for repository, patterns in _list_repositories(model=model):
            asset_fetch_service.fetch_model(repository=repository, file_patterns=patterns)
        missing_file_list = [(address, config.MODELS_DIR / path) for address, path in model.helper_file_list
                             if not (config.MODELS_DIR / path).is_file()]
        for address, path in missing_file_list:
            asset_fetch_service.fetch_file(address=address, path=path)
    except (transport_error, huggingface_hub.errors.HfHubHTTPError, OSError) as failure:  # OSError: a full disk, offline
        raise ModelInstallFailedError(f"{model.name} was not installed: {failure}") from failure


REAL_HANDLES = ServerModelSetupHandles(list_missing_models=lambda model_list: list_missing_models(model_list=model_list),
                                       find_download_size_bytes=find_download_size_bytes,
                                       install_model=install_model)
