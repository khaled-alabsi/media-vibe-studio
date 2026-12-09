"""What a run folder itself says about how far it got, so a `--resume` never runs a finished phase again.

A run's progress lives in `logs/<run id>/run.json`, and `--resume` continues the newest one. But a run begun at a later
phase (`--from 3`) records only the phases it ran. Resumed with no `--from`, it starts at phase 1: it enumerates
again, seeds every item `pending`, asks the model for every item again, and the first item it accepts rebuilds the
item phase's file holding that one record, losing every other one. Measured on a generated playbook: a plain
`--resume` of a `--from` run re-made its first phase's file and emptied every record of its item phase.

So the phases are also read off the files. A phase writes its numbered file only once its output passed its own
validator, so "the file is there" is the same claim the store's `complete` makes. Only the LEADING run of finished
phases is adopted: a later phase's file beside a missing earlier one is a folder nobody can explain, and guessing
there would skip a phase that never ran. What the run itself recorded always wins over what the files say.
"""

from __future__ import annotations

from typing import Any

from models import output_contract
from models.run_paths import RunPaths
from services import phase_file_service

__all__ = ["list_finished_phase_numbers", "describe_finished_phases", "list_written_slugs",
           "is_assembly_older_than_scenes"]

ENUMERATE_PHASE_NUMBER = output_contract.PHASE_NUMBERS["enumerate"]
WORK_PHASE_NUMBER = output_contract.PHASE_NUMBERS["work"]


def _read_records(paths: RunPaths) -> list[dict[str, Any]]:
    """The item phase's records, `{"records": [{"slug": ...}, ...]}`. An absent file is no records yet."""

    if not phase_file_service.has_phase_file(paths, WORK_PHASE_NUMBER):
        return []

    return list(phase_file_service.read_phase_file(paths, WORK_PHASE_NUMBER).get("records", []))


def _is_phase_finished(paths: RunPaths,
                       number: int) -> bool:
    """Whether phase `number` left its output in this folder. The item phase rewrites its file after every accepted
    item, so the file existing says nothing: it is finished only when every enumerated item has its record."""

    if number == WORK_PHASE_NUMBER:
        items = phase_file_service.read_phase_file(paths, ENUMERATE_PHASE_NUMBER).get("items", []) \
            if phase_file_service.has_phase_file(paths, ENUMERATE_PHASE_NUMBER) else []
        recorded = {record.get("slug") for record in _read_records(paths)}

        return bool(items) and all(item.get("slug") in recorded for item in items)

    path = paths.output_root / output_contract.PHASE_FILES[number]["file"]

    return path.is_file() and bool(path.stat().st_size)


def list_finished_phase_numbers(paths: RunPaths) -> list[int]:
    """The phases this folder already holds the output of, from phase 1 up to the first one it does not."""

    finished = []
    for number in sorted(output_contract.PHASE_FILES):
        if not _is_phase_finished(paths, number):
            break
        finished.append(number)

    return finished


def describe_finished_phases(paths: RunPaths) -> dict[str, str]:
    """`{phase name: "complete"}` for those phases, in the vocabulary the run store and every phase node use."""

    return {output_contract.PHASE_FILES[number]["phase"]: "complete"
            for number in list_finished_phase_numbers(paths)}


def list_written_slugs(paths: RunPaths) -> list[str]:
    """The items whose records are already in the item phase's file, so a store seeded from the item list does not
    ask the model for them again."""

    return [record["slug"] for record in _read_records(paths) if record.get("slug")]


def is_assembly_older_than_scenes(paths: RunPaths) -> bool:
    """Whether a scene was written or drawn again after the video was last joined: the scene phase's file or a
    scene's clip is newer than the assembly's report, or there is no report."""

    report_path = paths.output_root / output_contract.SUMMARY_FILE
    if not report_path.is_file():
        return True
    clip_path_list = [paths.output_root / record["clip"] for record in _read_records(paths) if record.get("clip")]
    scene_path_list = [phase_file_service.build_phase_file_path(paths, WORK_PHASE_NUMBER), *clip_path_list]
    newest_scene_ns = max((path.stat().st_mtime_ns for path in scene_path_list if path.is_file()), default=0)

    return newest_scene_ns > report_path.stat().st_mtime_ns
