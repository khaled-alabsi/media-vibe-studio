#!/usr/bin/env python3
"""Make the Python environment ZONOS3-Mini runs in on a computer with an NVIDIA card.

Run it with Python 3.12 (the version ZONOS3's code asks for) on the computer that serves the voices, once:

    python scripts/setup_zonos3_cuda.py           # Windows: py -3.12 scripts\\setup_zonos3_cuda.py

It makes the environment in `assets/downloaded/models/zonos3-mini/venv` (or `MVS_MODELS_DIR`'s `zonos3-mini/venv`, or the
folder `--venv-dir` names) and installs `requirements/requirements-zonos3-cuda.txt` into it, about 3 GB with torch for CUDA 12.8. The
voice server finds that Python by itself; a Python made elsewhere is named in `narration.zonos3.cudaPython`. The model's own files
(10.3 GB) are fetched by the first line the voice server speaks, not here.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = Path(os.environ.get("MVS_MODELS_DIR") or REPO_ROOT / "assets" / "downloaded" / "models")
REQUIREMENTS_PATH = REPO_ROOT / "requirements" / "requirements-zonos3-cuda.txt"
NEEDED_PYTHON = (3, 12)


def find_venv_python(venv_dir: Path) -> Path:
    """Give me the Python inside the environment folder `venv_dir`."""

    return venv_dir / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def build_install_command_list(venv_dir: Path) -> list[list[str]]:
    """Give me the commands that make the environment in `venv_dir` and install ZONOS3's packages into it, in order."""

    venv_python = str(find_venv_python(venv_dir=venv_dir))

    return [[sys.executable, "-m", "venv", str(venv_dir)],
            [venv_python, "-m", "pip", "install", "--upgrade", "pip"],
            [venv_python, "-m", "pip", "install", "-r", str(REQUIREMENTS_PATH)],
            [venv_python, "-c", "import torch; print('torch', torch.__version__, 'sees the card:', torch.cuda.is_available())"]]


def main() -> int:
    parser = argparse.ArgumentParser(description="Make the Python environment ZONOS3-Mini runs in on an NVIDIA card.")
    parser.add_argument("--venv-dir", type=Path, default=MODELS_DIR / "zonos3-mini" / "venv",
                        help="the folder of the environment (default: zonos3-mini/venv in the program's models folder)")
    arguments = parser.parse_args()
    if sys.version_info[:2] != NEEDED_PYTHON:
        sys.exit(f"run this with Python {NEEDED_PYTHON[0]}.{NEEDED_PYTHON[1]} (this is "
                 f"{sys.version_info[0]}.{sys.version_info[1]}): python3.12 scripts/setup_zonos3_cuda.py")
    for command in build_install_command_list(venv_dir=arguments.venv_dir):
        print(f"\n== {' '.join(command)}", flush=True)
        finished = subprocess.run(args=command, cwd=REPO_ROOT, check=False)
        if finished.returncode != 0:
            sys.exit(f"setup stopped: `{' '.join(command)}` failed with exit code {finished.returncode}")
    print(f"\nset up: ZONOS3-Mini's Python is {find_venv_python(venv_dir=arguments.venv_dir)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
