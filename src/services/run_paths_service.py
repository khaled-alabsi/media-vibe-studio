# <!-- sync: seed/services.run_paths_service v3 -->
"""Creating the directories a run owns.

The instructions a worker is given are part of the program, read from its own `agent-context/` each
time a prompt is built; nothing of them is copied into the run's folder. A run resumed after an
instruction changed follows the instruction as it is now.
"""

from __future__ import annotations

from models.run_paths import RunPaths

__all__ = ["ensure_run_paths"]


def ensure_run_paths(paths: RunPaths) -> None:
    """Create the directories the orchestrator owns."""

    for directory in (paths.output_root, paths.runs_root):
        directory.mkdir(parents=True, exist_ok=True)
