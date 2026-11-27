"""Name the copies an attempt keeps of its files, so two files with one name in different folders both survive."""

from __future__ import annotations

from collections import Counter
from pathlib import Path


def build_copy_names(targets: list[Path]) -> dict[str, Path]:
    """Give me copy name -> live path: the file's own name, or `<folder>-<name>` when another target shares the name."""

    # measured: a scene's record (items/<slug>.json) and its call log (calls/<slug>.json) share a name, and a copy keyed
    # by name alone kept one of them, so a rejected attempt's saved files lost the answer it was rejected for
    counts = Counter(path.name for path in targets)

    return {(f"{path.parent.name}-{path.name}" if counts[path.name] > 1 else path.name): path for path in targets}
