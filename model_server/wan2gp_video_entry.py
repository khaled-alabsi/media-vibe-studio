"""The video maker's own process: Wan2GP makes one shot of a video model from a settings file and writes it where the program
asked.

It runs with the server's own Python and imports only the standard library: Wan2GP keeps its own environment, which holds
its CUDA packages. It writes a copy of Wan2GP's own config whose `checkpoints_paths` name the folders that hold the weights,
then runs `wgp.py --process <settings> --output-dir <folder>` headless in Wan2GP's folder with downloads switched off, so a
missing file fails instead of being fetched. It is started by `video_generation_service` for each shot.

    python model_server/wan2gp_video_entry.py --wan2gp-dir <Wan2GP> --wan2gp-python <its Python> \
        --checkpoints <folder> [<folder> ...] --settings settings.json --output shot.mp4"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WAN2GP_CONFIG_NAME = "wgp_config.json"        # the config file Wan2GP reads from its `--config` folder
CLIP_SUFFIX = ".mp4"
ERROR_TAIL_CHARACTERS = 300                   # how much of Wan2GP's last words the error carries


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make one video shot with a model of Wan2GP.")
    parser.add_argument("--wan2gp-dir", required=True, help="Wan2GP's folder, the one that holds wgp.py")
    parser.add_argument("--wan2gp-python", required=True, help="the Python of Wan2GP's own environment")
    parser.add_argument("--checkpoints", nargs="+", required=True,
                        help="the folders that hold the model's weights, searched in this order")
    parser.add_argument("--settings", required=True, help="Wan2GP's settings of the shot, a JSON file")
    parser.add_argument("--output", required=True, help="where the shot is written")

    return parser.parse_args()


def _write_wan2gp_config(wan2gp_dir: Path,
                         wan2gp_python: str,
                         config_dir: Path,
                         checkpoint_dir_list: list[str],
                         environment: dict[str, str]) -> bool:
    """Write into `config_dir` Wan2GP's whole config with the models folder's copies as the only places it looks for
    weights: a copy of Wan2GP's own config, or, for a Wan2GP never started, which has none, the defaults Wan2GP writes
    at its start. Say whether it was written."""

    own_config_path = wan2gp_dir / WAN2GP_CONFIG_NAME
    config_path = config_dir / WAN2GP_CONFIG_NAME
    if own_config_path.is_file():
        shutil.copyfile(own_config_path, config_path)
    else:
        # Wan2GP writes its defaults into `--config` before it reads the settings file, and stops on one that is missing
        subprocess.run([wan2gp_python, "wgp.py", "--offline", "--config", str(config_dir),
                        "--process", str(config_dir / "no-settings.json")],
                       cwd=wan2gp_dir, env=environment, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", check=False)
    if not config_path.is_file():
        return False
    wan2gp_config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    wan2gp_config["checkpoints_paths"] = checkpoint_dir_list
    config_path.write_text(json.dumps(wan2gp_config), encoding="utf-8")

    return True


def main() -> int:
    arguments = _parse_arguments()
    wan2gp_dir = Path(arguments.wan2gp_dir).resolve()
    output_path = Path(arguments.output)
    with tempfile.TemporaryDirectory(prefix="wan2gp-shot-") as work_name:
        work_dir = Path(work_name)

        # 1. the config that points Wan2GP at the folders that hold the weights
        config_dir = work_dir / "config"
        config_dir.mkdir()
        environment = {**os.environ, "HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"}
        is_config_written = _write_wan2gp_config(wan2gp_dir=wan2gp_dir, wan2gp_python=arguments.wan2gp_python,
                                                 config_dir=config_dir, checkpoint_dir_list=arguments.checkpoints,
                                                 environment=environment)
        if not is_config_written:
            print(f"Wan2GP at {wan2gp_dir} wrote no {WAN2GP_CONFIG_NAME}", file=sys.stderr)
            return 1

        # 2. Wan2GP makes the shot headless, with downloads switched off
        clip_dir = work_dir / "clips"
        finished = subprocess.run([arguments.wan2gp_python, "wgp.py", "--offline", "--process",
                                   str(Path(arguments.settings).resolve()), "--config", str(config_dir),
                                   "--output-dir", str(clip_dir)],
                                  cwd=wan2gp_dir, env=environment, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", check=False)
        clip_list = sorted(clip_dir.glob(f"*{CLIP_SUFFIX}")) if clip_dir.is_dir() else []
        if finished.returncode != 0 or not clip_list:
            print((finished.stderr or finished.stdout).strip()[-ERROR_TAIL_CHARACTERS:], file=sys.stderr)
            return 1

        # 3. the shot goes where the program asked
        output_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(clip_list[-1]), str(output_path))

    return 0


if __name__ == "__main__":
    sys.exit(main())
