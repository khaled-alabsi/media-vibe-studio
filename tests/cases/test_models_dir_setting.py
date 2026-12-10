"""The models folder: `modelsDir` in playbook.local.json (this machine's file, not in git) names it, so the model server
needs no environment variable; `MVS_MODELS_DIR` still wins for one run."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config

PRINT_MODELS_DIR = "import config; print(config.MODELS_DIR)"


def _read_models_dir(local_settings: dict,
                     models_dir_variable: str = "") -> str:
    local_file = Path(tempfile.mkdtemp()) / "playbook.local.json"
    local_file.write_text(json.dumps(local_settings), encoding="utf-8")
    environment = {key: value for key, value in os.environ.items() if key not in ("MVS_MODELS_DIR", "HF_HUB_CACHE")}
    environment["MVS_LOCAL_SETTINGS_FILE"] = str(local_file)
    environment["PYTHONPATH"] = str(config.PLAYBOOK_ROOT / "src")
    if models_dir_variable:
        environment["MVS_MODELS_DIR"] = models_dir_variable
    finished = subprocess.run([sys.executable, "-c", PRINT_MODELS_DIR],
                              capture_output=True,
                              text=True,
                              env=environment,
                              cwd=config.PLAYBOOK_ROOT,
                              check=True)

    return finished.stdout.strip().splitlines()[-1]


def test_the_local_file_names_the_models_folder():
    harness.check("modelsDir in the local file is the models folder",
                  _read_models_dir(local_settings={"modelsDir": "/Volumes/Drive/mvs-models"}) == "/Volumes/Drive/mvs-models")


def test_without_modelsdir_the_models_stay_in_the_repository():
    expected = str(config.PLAYBOOK_ROOT / "assets" / "downloaded" / "models")
    harness.check("with no modelsDir the folder is assets/downloaded/models", _read_models_dir(local_settings={}) == expected)


def test_the_environment_variable_wins_over_the_local_file():
    found = _read_models_dir(local_settings={"modelsDir": "/Volumes/Drive/mvs-models"}, models_dir_variable="/tmp/one-run")
    harness.check("MVS_MODELS_DIR is used for the run", found == "/tmp/one-run", found)
