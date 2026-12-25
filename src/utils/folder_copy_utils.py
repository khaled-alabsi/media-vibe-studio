"""Copy a file or a folder without setting any file's date. `shutil.copytree` and `shutil.copy2` give each copy the original's
date, and a security program reports a program that sets file dates."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

MAC_COPY_PROGRAM = "/bin/cp"


def copy_file(source: Path,
              target: Path) -> None:
    """Copy the file `source` to `target`. On a Mac the copy shares the original's space on the disk until one of the two changes."""

    if sys.platform == "darwin":
        copied = subprocess.run([MAC_COPY_PROGRAM, "-c", str(source), str(target)], capture_output=True, check=False)
        if copied.returncode == 0:
            return
    shutil.copyfile(source, target)      # another system, or a target on another disk, where no space can be shared


def copy_folder(source: Path,
                target: Path) -> None:
    """Copy the folder `source` with all it holds to `target`; each copy has the date it was made."""

    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*")):
        copy = target / path.relative_to(source)
        if path.is_dir():
            copy.mkdir(parents=True, exist_ok=True)
        else:
            copy_file(source=path, target=copy)
