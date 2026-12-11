"""Where a downloaded Hugging Face model is on this machine: in the models folder (`modelsDir`, where every download
goes) or, when it is not there, in one of the `extraModelsDirs` of playbook.local.json, searched in that order.

Every place that asks whether a model is installed, or wants its folder, asks here, so a model kept in a second folder
is found by the setup listing, by `GET /models` and by the code that loads it alike. Nothing here downloads: a model in
no folder is a LocalEntryNotFoundError. Host side only: huggingface_hub is imported when a model is looked for, so the
program starts without it."""

from __future__ import annotations

import importlib
import os
from collections.abc import Sequence
from pathlib import Path

import config  # first: it points the Hugging Face cache at the models folder and reads `extraModelsDirs`

__all__ = ["find_file_path", "find_hub_cache_dir", "find_snapshot_dir", "is_snapshot_on_disk", "list_hub_cache_dirs"]

HUB_FOLDER = "huggingface"       # the folder of a models folder that holds the Hugging Face models


def list_hub_cache_dirs() -> list[Path]:
    """Give me the Hugging Face folders a model is looked for in, the one downloads go to first, then the `huggingface`
    folder of each of `extraModelsDirs`."""

    download_dir = Path(os.environ.get("HF_HUB_CACHE") or config.MODELS_DIR / HUB_FOLDER)
    extra_dir_list = [folder / HUB_FOLDER for folder in config.EXTRA_MODELS_DIRS]

    return [download_dir, *[folder for folder in extra_dir_list if folder != download_dir]]


def _read_snapshot_dir(cache_dir: Path,
                       repository: str,
                       file_patterns: Sequence[str],
                       revision: str | None) -> Path:
    """Give me the folder of `repository` in `cache_dir`; LocalEntryNotFoundError when it is not there."""

    huggingface_hub = importlib.import_module("huggingface_hub")

    return Path(huggingface_hub.snapshot_download(repository,
                                                  revision=revision,
                                                  allow_patterns=list(file_patterns),
                                                  cache_dir=str(cache_dir),
                                                  local_files_only=True))


def find_hub_cache_dir(repository: str,
                       file_patterns: Sequence[str],
                       revision: str | None = None,
                       cache_dir_list: list[Path] | None = None) -> Path:
    """Give me the Hugging Face folder that holds `repository`, the first of `cache_dir_list` (every folder of
    `list_hub_cache_dirs` when none is given) that does; LocalEntryNotFoundError when none does."""

    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    if cache_dir_list is None:
        cache_dir_list = list_hub_cache_dirs()
    first_missing = None
    for cache_dir in cache_dir_list:
        try:
            _read_snapshot_dir(cache_dir=cache_dir, repository=repository, file_patterns=file_patterns, revision=revision)
        except not_found_error as missing:          # not in this folder: the next one may hold it
            first_missing = first_missing or missing
            continue

        return cache_dir

    raise first_missing


def find_snapshot_dir(repository: str,
                      file_patterns: Sequence[str],
                      revision: str | None = None,
                      cache_dir_list: list[Path] | None = None) -> Path:
    """Give me the folder of the downloaded files of `repository`, from the first folder that holds it;
    LocalEntryNotFoundError when none does."""

    cache_dir = find_hub_cache_dir(repository=repository,
                                   file_patterns=file_patterns,
                                   revision=revision,
                                   cache_dir_list=cache_dir_list)

    return _read_snapshot_dir(cache_dir=cache_dir, repository=repository, file_patterns=file_patterns, revision=revision)


def is_snapshot_on_disk(repository: str,
                        file_patterns: Sequence[str],
                        revision: str | None = None,
                        cache_dir_list: list[Path] | None = None) -> bool:
    """Is `repository` downloaded in one of the folders? Nothing is downloaded."""

    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    try:
        find_hub_cache_dir(repository=repository,
                           file_patterns=file_patterns,
                           revision=revision,
                           cache_dir_list=cache_dir_list)
    except not_found_error:                         # in no folder: the answer is no
        return False

    return True


def find_file_path(repository: str,
                   file_name: str,
                   cache_dir_list: list[Path] | None = None) -> str:
    """Give me the path of the downloaded file `file_name` of `repository`, from the first folder that holds it;
    LocalEntryNotFoundError when none does."""

    huggingface_hub = importlib.import_module("huggingface_hub")
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    if cache_dir_list is None:
        cache_dir_list = list_hub_cache_dirs()
    first_missing = None
    for cache_dir in cache_dir_list:
        try:
            return huggingface_hub.hf_hub_download(repository,
                                                   file_name,
                                                   cache_dir=str(cache_dir),
                                                   local_files_only=True)
        except not_found_error as missing:          # not in this folder: the next one may hold it
            first_missing = first_missing or missing

    raise first_missing
