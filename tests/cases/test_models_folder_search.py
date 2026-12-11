"""A Hugging Face model is looked for in the models folder (`modelsDir`, where downloads go) and then in each of
`extraModelsDirs`, by every place that asks whether a model is installed or wants its folder. The folders here are
stand-ins made in temporary folders: no real model is touched, and nothing is downloaded."""

from __future__ import annotations

import contextlib
import importlib
import os
import tempfile
from pathlib import Path

from support import harness

import config
from models.server_model_errors import MusicNotMadeError
from services import asset_fetch_service
from services import background_removal_service
from services import image_generation_service
from services import models_folder_service
from services import music_generation_service
from services import server_model_service

REVISION = "0123abcd"                                    # the version a stand-in model is kept under
BEN3_FILES = ("ben3.py", "ben3.pth")                     # what BEN3's setup entry asks for


@contextlib.contextmanager
def _stand_in_models_folders():
    """Give me two empty models folders, `main` (where downloads go) and `extra` (one of `extraModelsDirs`), set up the way
    the program sets them up, and put the real settings back afterwards."""

    saved_cache = os.environ.get("HF_HUB_CACHE")
    saved_extra_dirs = config.EXTRA_MODELS_DIRS
    with tempfile.TemporaryDirectory() as main_name, tempfile.TemporaryDirectory() as extra_name:
        main_dir, extra_dir = Path(main_name), Path(extra_name)
        os.environ["HF_HUB_CACHE"] = str(main_dir / models_folder_service.HUB_FOLDER)
        config.EXTRA_MODELS_DIRS = (extra_dir,)
        try:
            yield main_dir, extra_dir
        finally:
            config.EXTRA_MODELS_DIRS = saved_extra_dirs
            if saved_cache is None:
                os.environ.pop("HF_HUB_CACHE")
            else:
                os.environ["HF_HUB_CACHE"] = saved_cache


def _write_model(models_dir: Path,
                 repository: str,
                 file_names: tuple[str, ...]) -> Path:
    """Keep `repository` in the models folder `models_dir` the way Hugging Face keeps a download; give me its folder."""

    repository_dir = models_dir / models_folder_service.HUB_FOLDER / ("models--" + repository.replace("/", "--"))
    (repository_dir / "refs").mkdir(parents=True)
    (repository_dir / "refs" / "main").write_text(REVISION, encoding="utf-8")
    snapshot_dir = repository_dir / "snapshots" / REVISION
    snapshot_dir.mkdir(parents=True)
    for file_name in file_names:
        (snapshot_dir / file_name).parent.mkdir(parents=True, exist_ok=True)
        (snapshot_dir / file_name).write_bytes(b"weights")

    return snapshot_dir.resolve()                        # the library gives paths with the temporary folder's links resolved


def _is_ben3_listed_missing() -> bool:
    """Does the setup list BEN3 as a model this machine has not installed?"""

    missing_list = server_model_service.list_missing_models(model_list=[background_removal_service.BEN3_MODEL],
                                                            list_installed_image_names=lambda: frozenset())

    return background_removal_service.BEN3_MODEL in missing_list


def test_a_model_only_in_the_extra_folder_is_found_there():
    if not harness.has_model_packages("huggingface_hub"):
        return
    ben3 = background_removal_service.BEN3_MODEL
    with _stand_in_models_folders() as (main_dir, extra_dir):
        extra_snapshot_dir = _write_model(models_dir=extra_dir, repository=ben3.repository, file_names=BEN3_FILES)
        is_on_disk = models_folder_service.is_snapshot_on_disk(repository=ben3.repository, file_patterns=ben3.file_patterns)
        found_dir = models_folder_service.find_snapshot_dir(repository=ben3.repository, file_patterns=ben3.file_patterns)
        cache_dir = models_folder_service.find_hub_cache_dir(repository=ben3.repository, file_patterns=ben3.file_patterns)
        is_asset_check_true = asset_fetch_service.is_model_on_disk(repository=ben3.repository,
                                                                   file_patterns=ben3.file_patterns)
        is_setup_missing = _is_ben3_listed_missing()
        folder_for_loading = background_removal_service._find_model_folder()
        main_cache_dir = main_dir / models_folder_service.HUB_FOLDER
        was_main_made = main_cache_dir.exists()
    harness.check("it is on disk", is_on_disk is True, str(is_on_disk))
    harness.check("its folder is the one in the extra folder", found_dir == extra_snapshot_dir, str(found_dir))
    harness.check("the folder that holds it is the extra folder's huggingface folder",
                  cache_dir == extra_dir / models_folder_service.HUB_FOLDER, str(cache_dir))
    harness.check("the setup's own check says it is on disk", is_asset_check_true is True, str(is_asset_check_true))
    harness.check("the setup does not list it as missing", is_setup_missing is False, str(is_setup_missing))
    harness.check("the code that loads BEN3 gets the folder in the extra folder", folder_for_loading == extra_snapshot_dir,
                  str(folder_for_loading))
    harness.check("looking for it made no folder in the models folder", was_main_made is False, str(was_main_made))


def test_a_model_in_the_models_folder_is_found_there_before_the_extra_folder():
    if not harness.has_model_packages("huggingface_hub"):
        return
    ben3 = background_removal_service.BEN3_MODEL
    with _stand_in_models_folders() as (main_dir, extra_dir):
        main_snapshot_dir = _write_model(models_dir=main_dir, repository=ben3.repository, file_names=BEN3_FILES)
        main_only_dir = models_folder_service.find_snapshot_dir(repository=ben3.repository, file_patterns=ben3.file_patterns)
        _write_model(models_dir=extra_dir, repository=ben3.repository, file_names=BEN3_FILES)
        both_dir = models_folder_service.find_snapshot_dir(repository=ben3.repository, file_patterns=ben3.file_patterns)
    harness.check("a model only in the models folder is found there", main_only_dir == main_snapshot_dir, str(main_only_dir))
    harness.check("a model in both is found in the models folder, where downloads go", both_dir == main_snapshot_dir,
                  str(both_dir))


def test_a_model_in_neither_folder_is_not_installed_and_nothing_is_downloaded():
    if not harness.has_model_packages("huggingface_hub"):
        return
    huggingface_hub = importlib.import_module("huggingface_hub")
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    ben3 = background_removal_service.BEN3_MODEL
    call_list = []
    real_snapshot_download = huggingface_hub.snapshot_download

    def record_snapshot_download(*args, **keywords):
        call_list.append(keywords)
        return real_snapshot_download(*args, **keywords)

    huggingface_hub.snapshot_download = record_snapshot_download
    try:
        with _stand_in_models_folders() as (main_dir, extra_dir):
            _write_model(models_dir=extra_dir, repository="someone/another-model", file_names=("model.bin",))
            is_on_disk = models_folder_service.is_snapshot_on_disk(repository=ben3.repository,
                                                                   file_patterns=ben3.file_patterns)
            is_setup_missing = _is_ben3_listed_missing()
            try:
                models_folder_service.find_snapshot_dir(repository=ben3.repository, file_patterns=ben3.file_patterns)
                refused = None
            except not_found_error as raised:
                refused = raised
            is_ideogram_installed = image_generation_service._is_model_installed(
                spec=image_generation_service.find_model(name="ideogram"))
    finally:
        huggingface_hub.snapshot_download = real_snapshot_download
    harness.check("it is not on disk", is_on_disk is False, str(is_on_disk))
    harness.check("the setup lists it as missing", is_setup_missing is True, str(is_setup_missing))
    harness.check("asking for its folder says it is not in the models folder", refused is not None, str(refused))
    harness.check("an image model in neither folder is not installed", is_ideogram_installed is False,
                  str(is_ideogram_installed))
    harness.check("the library was asked at least once, and only ever for local files", len(call_list) > 0
                  and all(keywords["local_files_only"] is True for keywords in call_list), str(call_list))


def test_an_image_model_only_in_the_extra_folder_is_installed_and_its_weights_are_found_there():
    if not harness.has_model_packages("huggingface_hub"):
        return
    spec = image_generation_service.find_model(name="ideogram")
    repository = image_generation_service.find_build_repository(spec=spec)
    with _stand_in_models_folders() as (main_dir, extra_dir):
        extra_snapshot_dir = _write_model(models_dir=extra_dir, repository=repository, file_names=("transformer/a.bin",))
        is_installed = image_generation_service._is_model_installed(spec=spec)
        weights_dir = image_generation_service._find_weights_dir(spec=spec)
    harness.check("Ideogram kept in the extra folder is installed", is_installed is True, str(is_installed))
    harness.check("its weights folder is the one in the extra folder", weights_dir == str(extra_snapshot_dir), weights_dir)


def test_a_file_of_a_model_is_found_in_the_folder_that_holds_it():
    if not harness.has_model_packages("huggingface_hub"):
        return
    not_found_error = importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError
    with _stand_in_models_folders() as (main_dir, extra_dir):
        snapshot_dir = _write_model(models_dir=extra_dir, repository="someone/voice", file_names=("tts/voice.pt",))
        file_path = models_folder_service.find_file_path(repository="someone/voice", file_name="tts/voice.pt")
        try:
            models_folder_service.find_file_path(repository="someone/voice", file_name="tts/other.pt")
            refused = None
        except not_found_error as raised:
            refused = raised
    harness.check("the file is found in the extra folder", Path(file_path) == snapshot_dir / "tts" / "voice.pt", file_path)
    harness.check("a file the model does not hold is not found", refused is not None, str(refused))


def test_a_music_program_is_told_the_models_folder_that_holds_its_weights():
    if not harness.has_model_packages("huggingface_hub"):
        return
    model = music_generation_service.STABLE_AUDIO_SMALL_MODEL
    with _stand_in_models_folders() as (main_dir, extra_dir):
        try:
            music_generation_service._build_hub_environment(model=model)
            refusal_text = ""
        except MusicNotMadeError as refused:
            refusal_text = str(refused)
        _write_model(models_dir=extra_dir, repository=model.repository, file_names=("model.safetensors",))
        environment = music_generation_service._build_hub_environment(model=model)
    harness.check("with the weights in no folder the music is refused, naming the setup command",
                  "mvs setup-model-server" in refusal_text, refusal_text)
    harness.check("with the weights in the extra folder the program reads that folder",
                  environment == {"HF_HUB_CACHE": str(extra_dir / models_folder_service.HUB_FOLDER)}, str(environment))


def test_the_folders_are_the_models_folder_then_each_extra_folder_once():
    saved_cache = os.environ.get("HF_HUB_CACHE")
    saved_extra_dirs = config.EXTRA_MODELS_DIRS
    os.environ["HF_HUB_CACHE"] = "/stand-in/main/huggingface"
    config.EXTRA_MODELS_DIRS = (Path("/stand-in/main"), Path("/stand-in/second"), Path("/stand-in/third"))
    try:
        folder_list = models_folder_service.list_hub_cache_dirs()
    finally:
        config.EXTRA_MODELS_DIRS = saved_extra_dirs
        if saved_cache is None:
            os.environ.pop("HF_HUB_CACHE")
        else:
            os.environ["HF_HUB_CACHE"] = saved_cache
    harness.check("the models folder first, its own entry among the extra ones not repeated, then the others in order",
                  folder_list == [Path("/stand-in/main/huggingface"), Path("/stand-in/second/huggingface"),
                                  Path("/stand-in/third/huggingface")], str(folder_list))
