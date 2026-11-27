# <!-- sync: seed/support.fixtures v1 -->
"""Throwaway trees for the offline suite. No model host, no network, no repository.

One place that knows how to build a `RunPaths` over a temporary directory, so a test that needs a
run tree does not grow its own copy of the layout - which is how a layout change breaks eight tests
in eight different ways.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from models.run_paths import RunPaths
from services import run_paths_service


def make_paths(tmp: Path | None = None) -> RunPaths:
    """A prepared run tree under `tmp`, or under a fresh temporary directory."""

    root = Path(tmp) if tmp is not None else Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root / "repo", module="fixture")
    run_paths_service.ensure_run_paths(paths)
    # The run creates every artifact directory before a worker starts; the write tool refuses to
    # invent one. The suite's one-item jobs write under `items/`, so it exists here too.
    (paths.output_root / "items").mkdir(exist_ok=True)

    return paths


def item_artifact(paths: RunPaths, slug: str) -> Path:
    """Where the offline suite's one-item jobs write. The generated playbook names its real artifact
    layout in `RunPaths`; the engine tests need only SOME path under the output root."""

    return paths.output_root / "items" / f"{slug}.md"
