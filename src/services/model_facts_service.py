"""The facts of each model the model server serves, for `GET /v1/models/{id}`: its full name, maker, repository, licence,
what it does, how large it is on disk, how much memory it takes and how long it takes for one thing. They come from the
setup's list of models (`server_model_service`), from `image-models.json` and from `speech_engine_facts`. Nothing here
loads a model or reaches the network: a size is read from the files this machine holds."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import config
from models.image_model_spec import ImageModelSpec
from models.server_model_spec import ServerModelSpec
from services import image_generation_service
from services import models_folder_service
from services import music_generation_service
from services import server_model_service
from services import speech_engine_facts
from services import tts_service
from services import velvet_speech_service
from services import video_generation_service
from services import voice_split_service
from services import zonos3_speech_service

__all__ = ["describe_model", "find_files_size_bytes", "find_size_on_disk_bytes", "list_model_id_list"]

HUGGINGFACE_ADDRESS = "https://huggingface.co/"
ALL_FILE_PATTERNS = ("*",)
# the voice engine `velvet` is installed as the setup's model `velvetvoice`
INSTALL_NAME_DICT = {"velvet": velvet_speech_service.VELVETVOICE_MODEL.name}
# `Picture made by FLUX.2 klein 4B (Black Forest Labs), Apache 2.0`: the name, the maker and the licence of an image model
CREDIT_PATTERN = re.compile(r"^Picture made by (?P<name>.+) \((?P<maker>[^()]+)\), (?P<licence>.+)$")


def _find_size_in_cache_bytes(cache_dir: Path,
                              repository: str,
                              file_patterns: tuple[str, ...]) -> int | None:
    """Give me how many bytes the files of `repository` that match `file_patterns` take in the Hugging Face folder
    `cache_dir`, each file once however many versions hold it, or None when none of them is there."""

    snapshot_root = cache_dir / ("models--" + repository.replace("/", "--")) / "snapshots"
    size_by_file_dict = {}
    for snapshot_dir in snapshot_root.glob("*"):
        for path in snapshot_dir.rglob("*"):
            relative_path = path.relative_to(snapshot_dir).as_posix()
            if path.is_file() and any(fnmatch.fnmatch(relative_path, pattern) for pattern in file_patterns):
                size_by_file_dict[path.resolve()] = path.stat().st_size

    return sum(size_by_file_dict.values()) if size_by_file_dict else None


def find_size_on_disk_bytes(repository: str,
                            file_patterns: tuple[str, ...],
                            cache_dir: Path | None = None) -> int | None:
    """Give me how many bytes the files of `repository` that match `file_patterns` take in the first models folder that
    holds any (or in `cache_dir` alone), each file once however many copies of the repository's versions hold it, or None
    when none of them is there. It reads the folders only, and never asks the network."""

    cache_dir_list = [cache_dir] if cache_dir else models_folder_service.list_hub_cache_dirs()
    for folder in cache_dir_list:
        size_bytes = _find_size_in_cache_bytes(cache_dir=folder, repository=repository, file_patterns=file_patterns)
        if size_bytes is not None:
            return size_bytes

    return None


def find_files_size_bytes(path_list: list[Path]) -> int | None:
    """Give me how many bytes the files of `path_list` that exist take together, or None when none of them exists."""

    size_list = [path.stat().st_size for path in path_list if path.is_file()]

    return sum(size_list) if size_list else None


def _list_local_files(model_id: str) -> list[Path] | None:
    """Give me the files of the models that sit outside the Hugging Face cache (Kokoro, Piper and ZONOS3-Mini keep their
    files in folders of their own), or None for a model that sits in it."""

    if model_id == "kokoro":
        return [tts_service.KOKORO_MODEL, tts_service.KOKORO_VOICES]
    if model_id == "piper":
        return sorted(tts_service.PIPER_DIR.glob("*.onnx*"))
    if model_id == zonos3_speech_service.ZONOS3_ENGINE:
        return [zonos3_speech_service.find_model_dir() / Path(name).name for name in zonos3_speech_service.MODEL_FILE_LIST]

    return None


def _find_server_model(model_id: str) -> ServerModelSpec | None:
    install_name = INSTALL_NAME_DICT.get(model_id, model_id)
    for spec in server_model_service.list_server_models(platform_name="darwin"):
        if spec.name == install_name:
            return spec

    return None


def _find_image_model(model_id: str) -> ImageModelSpec | None:
    for spec in image_generation_service.MODEL_LIST:
        if spec.name == model_id:
            return spec

    return None


def _build_image_facts(spec: ImageModelSpec) -> dict:
    credit = CREDIT_PATTERN.match(spec.credit)

    return {"name": credit["name"], "maker": credit["maker"], "licence": spec.licence, "memory_gb": spec.gpu_memory_gb,
            "seconds_per_item": spec.seconds_per_picture,
            "details": {"side_px": spec.side_px, "steps": spec.steps, "guidance": spec.guidance, "quality": spec.quality,
                        "draws": list(spec.draws), "credit": spec.credit,
                        "takes_reference_pictures": spec.can_take_reference_picture,
                        "follows_reference_size": spec.follows_reference_size, "conditions": spec.conditions or None}}


def _build_setup_facts(spec: ServerModelSpec) -> dict:
    facts = {"name": spec.full_name, "maker": spec.maker, "licence": spec.licence, "memory_gb": spec.memory_gb,
             "seconds_per_item": spec.seconds_per_item, "details": {}}
    if spec.kind == "music":
        facts["details"] = {"max_seconds": music_generation_service.MAX_SECONDS_DICT[spec.name],
                            "conditions": spec.conditions or None, "credit_line": spec.credit_line or None}
    elif spec.kind == "video":
        facts["details"] = {"max_seconds": video_generation_service.MAX_SECONDS, "conditions": spec.conditions or None,
                            "credit_line": spec.credit_line or None}
    elif spec.kind == "audio-separation":
        facts["details"] = {"parts": list(voice_split_service.STEM_LIST)}
    elif spec.conditions or spec.credit_line:
        facts["details"] = {"conditions": spec.conditions or None, "credit_line": spec.credit_line or None}

    return facts


def _build_engine_facts(model_id: str) -> dict:
    engine_facts = speech_engine_facts.ENGINE_FACT_DICT[model_id]
    details = {}
    if "conditions" in engine_facts or "credit_line" in engine_facts:    # a voice whose weights come with conditions or a credit
        details = {"conditions": engine_facts.get("conditions"), "credit_line": engine_facts.get("credit_line")}

    return {"name": engine_facts["full_name"], "maker": engine_facts["maker"], "licence": engine_facts["licence"],
            "memory_gb": engine_facts.get("memory_gb"), "seconds_per_item": None, "details": details}


def list_model_id_list() -> list[str]:
    """Give me the id of every model the model server can serve on any machine: the voice engines, Whisper and FlashHead,
    and each model the setup lists, a voice engine installed as another model under the engine's name."""

    setup_name_list = [spec.name for spec in server_model_service.list_server_models(platform_name="darwin")]
    velvet_id_list = [model_id for model_id, install_name in INSTALL_NAME_DICT.items() if install_name in setup_name_list]
    not_engine_name_list = [name for name in setup_name_list if name not in INSTALL_NAME_DICT.values()]

    return [*speech_engine_facts.ENGINE_FACT_DICT, *velvet_id_list, *not_engine_name_list]


def describe_model(model_id: str) -> dict | None:
    """Give me what is known of the model `model_id`: `{"kind", "install_name", "name", "maker", "repository",
    "huggingface_url", "licence", "does", "size_on_disk_bytes", "memory_gb", "seconds_per_item", "details"}`, where
    `install_name` is the name the setup lists it under and a size or time that is not known is None; None when the
    server serves no such model."""

    if model_id in INSTALL_NAME_DICT.values():
        return None
    spec = _find_server_model(model_id=model_id)
    image_spec = _find_image_model(model_id=model_id)
    if image_spec is not None:
        facts = _build_image_facts(spec=image_spec)
    elif spec is not None:
        facts = _build_setup_facts(spec=spec)
    elif model_id in speech_engine_facts.ENGINE_FACT_DICT:
        facts = _build_engine_facts(model_id=model_id)
    else:
        return None
    engine_facts = speech_engine_facts.ENGINE_FACT_DICT.get(model_id, {})
    repository = spec.repository if spec is not None else engine_facts["repository"]
    if image_spec is not None:                    # the build this machine loads, not the Mac's
        repository = image_generation_service.find_build_repository(spec=image_spec)
    file_patterns = spec.file_patterns if spec is not None else ALL_FILE_PATTERNS
    local_file_list = _list_local_files(model_id=model_id)
    helper_list = list(spec.helper_repository_list) if spec is not None else []
    if spec is not None and not spec.repository:
        # a model whose only file comes from another server sits in a folder of the models folder
        size_on_disk_bytes = find_files_size_bytes(path_list=[config.MODELS_DIR / path for _, path in spec.helper_file_list])
    elif local_file_list is not None:
        size_on_disk_bytes = find_files_size_bytes(path_list=local_file_list)
    else:
        repository_size_list = [find_size_on_disk_bytes(repository=name, file_patterns=patterns)
                                for name, patterns in [(repository, file_patterns), *helper_list]]
        size_on_disk_bytes = None if None in repository_size_list else sum(repository_size_list)

    # a model with no Hugging Face repository names the address its one file comes from as its source
    source = repository or spec.helper_file_list[0][0]

    return {"kind": spec.kind if spec is not None else engine_facts["kind"],
            "install_name": spec.name if spec is not None else model_id,
            "name": facts["name"], "maker": facts["maker"], "repository": source,
            "huggingface_url": HUGGINGFACE_ADDRESS + repository if repository else None, "licence": facts["licence"],
            "does": spec.does if spec is not None else engine_facts["does"],
            "is_gated": spec.is_gated if spec is not None else False,
            "size_on_disk_bytes": size_on_disk_bytes, "memory_gb": facts["memory_gb"],
            "seconds_per_item": facts["seconds_per_item"], "details": facts["details"]}
