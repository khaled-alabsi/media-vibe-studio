"""Numbered phase files: every phase writes one, and the next phase reads it from disk.

That is what makes one phase runnable alone, hours later, against files another run produced or a
person edited. The table of files is `output_contract.PHASE_FILES`; this module is the only code that
turns a phase number into a path.

A phase whose input is missing REFUSES, naming the file and the phase that writes it. Reading
nothing and carrying on produces a run that completes over an empty input and reports success.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from models import output_contract
from models.pipeline_errors import MissingPhaseInput
from models.run_paths import RunPaths
from utils import json_store_utils

__all__ = ["REFUSED_SUFFIX", "build_phase_file_path", "has_phase_file", "read_phase_file", "set_aside_refused",
           "write_phase_file"]

# The name a refused phase file is kept under, beside the place an accepted one goes: `02_script.refused.json`.
REFUSED_SUFFIX = ".refused"


def build_phase_file_path(paths: RunPaths,
                          number: int) -> Path:
    if number not in output_contract.PHASE_FILES:
        raise KeyError(f"phase {number} is not declared in output_contract.PHASE_FILES")

    return paths.output_root / output_contract.PHASE_FILES[number]["file"]


def has_phase_file(paths: RunPaths,
                   number: int) -> bool:
    """Is there a file with something in it? Zero bytes is what a killed write leaves behind."""

    phase_file = build_phase_file_path(paths, number)

    return phase_file.is_file() and phase_file.stat().st_size > 0


def read_phase_file(paths: RunPaths,
                    number: int) -> Any:
    if not has_phase_file(paths, number):
        row = output_contract.PHASE_FILES[number]
        raise MissingPhaseInput(f"{build_phase_file_path(paths, number)} is missing or empty. "
                                f"It is written by phase {number} ({row['phase']}): run that phase first, "
                                f"with `--phase {number}` or `--to {number}`.")

    return json_store_utils.read_json(build_phase_file_path(paths, number))


def set_aside_refused(paths: RunPaths,
                      number: int) -> Path | None:
    """Move the phase's file to its `.refused` name once its last attempt is refused, so no later phase reads a
    refused answer as the accepted one. The file is kept to be read; returns where it went, or None with no file."""

    phase_file = build_phase_file_path(paths, number)
    if not phase_file.is_file():
        return None
    refused = phase_file.with_name(f"{phase_file.stem}{REFUSED_SUFFIX}{phase_file.suffix}")
    phase_file.replace(refused)

    return refused


def write_phase_file(paths: RunPaths,
                     number: int,
                     payload: Any) -> Path:
    phase_file = build_phase_file_path(paths, number)
    json_store_utils.write_json(phase_file, payload)

    return phase_file
