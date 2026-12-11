"""The models folder: `modelsDir` in playbook.local.json (this machine's file, not in git) names it, so the model server
needs no environment variable; `MVS_MODELS_DIR` still wins for one run. `extraModelsDirs` names more folders, searched
after it for a model already downloaded."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config

PRINT_MODELS_DIR = "import config; print(config.MODELS_DIR)"
# one line that always has a value, so an empty list still prints something to read
PRINT_EXTRA_MODELS_DIRS = "import config; print('extra:' + '|'.join(str(folder) for folder in config.EXTRA_MODELS_DIRS))"


def _read_config_line(local_settings: dict,
                      models_dir_variable: str = "",
                      print_code: str = PRINT_MODELS_DIR) -> str:

    local_file = Path(tempfile.mkdtemp()) / "playbook.local.json"
    local_file.write_text(json.dumps(local_settings), encoding="utf-8")
    environment = {key: value for key, value in os.environ.items() if key not in ("MVS_MODELS_DIR", "HF_HUB_CACHE")}
    environment["MVS_LOCAL_SETTINGS_FILE"] = str(local_file)
    environment["PYTHONPATH"] = str(config.PLAYBOOK_ROOT / "src")
    if models_dir_variable:
        environment["MVS_MODELS_DIR"] = models_dir_variable
    finished = subprocess.run([sys.executable, "-c", print_code],
                              capture_output=True,
                              text=True,
                              env=environment,
                              cwd=config.PLAYBOOK_ROOT,
                              check=True)

    return finished.stdout.strip().splitlines()[-1]


def test_the_local_file_names_the_models_folder():
    harness.check("modelsDir in the local file is the models folder",
                  _read_config_line(local_settings={"modelsDir": "/Volumes/Drive/mvs-models"}) == "/Volumes/Drive/mvs-models")


def test_without_modelsdir_the_models_stay_in_the_repository():
    expected = str(config.PLAYBOOK_ROOT / "assets" / "downloaded" / "models")
    harness.check("with no modelsDir the folder is assets/downloaded/models", _read_config_line(local_settings={}) == expected)


def test_the_environment_variable_wins_over_the_local_file():
    found = _read_config_line(local_settings={"modelsDir": "/Volumes/Drive/mvs-models"}, models_dir_variable="/tmp/one-run")
    harness.check("MVS_MODELS_DIR is used for the run", found == "/tmp/one-run", found)


def test_extramodelsdirs_in_the_local_file_names_the_folders_searched_after_the_models_folder_in_order():
    found = _read_config_line(local_settings={"modelsDir": "/Volumes/Drive/mvs-models",
                                             "extraModelsDirs": ["/Users/me/repository/models", "/Volumes/Other/models"]},
                             print_code=PRINT_EXTRA_MODELS_DIRS)
    harness.check("both folders, in the order the file lists them",
                  found == "extra:/Users/me/repository/models|/Volumes/Other/models", found)


def test_without_extramodelsdirs_no_other_folder_is_searched():
    found = _read_config_line(local_settings={"modelsDir": "/Volumes/Drive/mvs-models"}, print_code=PRINT_EXTRA_MODELS_DIRS)
    harness.check("the list is empty", found == "extra:", found)


def test_a_folder_listed_twice_or_equal_to_the_models_folder_counts_once():
    found = _read_config_line(local_settings={"modelsDir": "/Volumes/Drive/mvs-models",
                                             "extraModelsDirs": ["/Volumes/Drive/mvs-models", "/Volumes/Other/models",
                                                                 "/Volumes/Other/models"]},
                             print_code=PRINT_EXTRA_MODELS_DIRS)
    harness.check("the models folder is not repeated and the other folder is listed once",
                  found == "extra:/Volumes/Other/models", found)


def test_a_home_folder_mark_in_extramodelsdirs_is_the_home_folder():
    found = _read_config_line(local_settings={"extraModelsDirs": ["~/mvs-more-models"]}, print_code=PRINT_EXTRA_MODELS_DIRS)
    harness.check("the mark is replaced by the home folder", found == "extra:" + str(Path("~/mvs-more-models").expanduser()),
                  found)
