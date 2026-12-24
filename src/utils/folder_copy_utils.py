"""Copy a folder without setting any file's date. `shutil.copytree` and `shutil.copy2` give each copy the original's date, and a
security program reports a program that sets file dates."""

from __future__ import annotations

import shutil
from pathlib import Path


def copy_folder(source: Path,
                target: Path) -> None:
    """Copy the folder `source` with all it holds to `target`; each copy has the date it was made."""

    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob("*")):
        copy = target / path.relative_to(source)
        if path.is_dir():
            copy.mkdir(parents=True, exist_ok=True)
        else:
            shutil.copyfile(path, copy)
