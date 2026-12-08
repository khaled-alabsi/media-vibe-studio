"""`mvs reset-to N`: a run folder put back to how it stood when phase N had just finished, as if no later phase
had ever run. Every file a later phase wrote is removed, and every progress record of a later phase in the run stores
(`_runs/<run id>/run.json`) is forgotten: its phase status, its attempts, and for the item phase the items' statuses.

What stays: the phases up to N, the staged instructions, and each run's own folder of attempt logs, metrics and
performance lines, which are the history of what ran and never the state a resume reads.

**A phase that writes more than its numbered file names the rest in `PHASE_OUTPUTS`.** A file a kept phase also
lists is never removed: when the item phase writes its results INTO the enumeration file (`phase-files.md`, "One list
of units is one file"), a reset to phase 1 must clear those fields through the one service that owns them, in
`reset_to_phase`, rather than delete the file phase 1 wrote.
"""

from __future__ import annotations

import dataclasses
import os
import re
import shutil
import subprocess
from pathlib import Path

import psutil

from models import output_contract
from models.phase_outputs_spec import PhaseOutputsSpec
from models.run_paths import RunPaths
from utils import json_store_utils

__all__ = ["PHASE_OUTPUTS", "list_run_processes", "list_live_runs", "list_reset_targets", "reset_to_phase"]

_ITEM_PHASE_NUMBER = output_contract.PHASE_NUMBERS["work"]
_ENUMERATE_PHASE_NUMBER = output_contract.PHASE_NUMBERS["enumerate"]


def _build_phase_outputs() -> dict[int, PhaseOutputsSpec]:
    """Phase number -> everything it writes, from the contract: its numbered file and the call log of a call that
    has no item, which is logged under the phase's name. The item phase also writes one record and one call log per
    item."""

    outputs = {number: PhaseOutputsSpec(files=(row["file"],), call_log_names=(row["phase"],))
               for number, row in output_contract.PHASE_FILES.items()}
    outputs[_ITEM_PHASE_NUMBER] = dataclasses.replace(outputs[_ITEM_PHASE_NUMBER],
                                                      dirs=(output_contract.ITEMS_DIR_NAME,
                                                            output_contract.SCENES_DIR_NAME,
                                                            output_contract.PICTURES_DIR_NAME),
                                                      has_item_call_logs=True)
    # every other file a phase writes: a reset to 3 left the casting, the drawn scenes, the joined video and the final
    # critic's answer of a wide run in a folder being made again tall
    script_number = output_contract.PHASE_NUMBERS["script"]
    outputs[script_number] = dataclasses.replace(outputs[script_number],
                                                 files=(*outputs[script_number].files, output_contract.IDEAS_FILE))
    direct_number = output_contract.PHASE_NUMBERS["direct"]
    outputs[direct_number] = dataclasses.replace(outputs[direct_number],
                                                 files=(output_contract.DIRECTION_FILE, output_contract.CASTING_FILE),
                                                 dirs=(output_contract.CASTING_DIR_NAME,))
    finalize_number = output_contract.PHASE_NUMBERS["finalize"]
    outputs[finalize_number] = dataclasses.replace(outputs[finalize_number],
                                                   files=(output_contract.SUMMARY_FILE,
                                                          output_contract.FINAL_REVIEW_FILE),
                                                   dirs=(output_contract.ASSEMBLY_DIR_NAME,))

    return outputs


PHASE_OUTPUTS: dict[int, PhaseOutputsSpec] = _build_phase_outputs()


def _list_run_stores(output_root: Path) -> list[Path]:
    return sorted((output_root / output_contract.RUNS_DIR_NAME).glob(f"*/{output_contract.RUN_STATE_FILE}"))


def _list_item_slugs(output_root: Path) -> set[str]:
    """Every slug phase 1 enumerated or a run store holds: the names of the item phase's call logs."""

    slugs: set[str] = set()
    loop_items = output_root / output_contract.LOOP_ITEMS_FILE
    if loop_items.is_file() and loop_items.stat().st_size > 0:
        slugs |= {item["slug"] for item in json_store_utils.read_json(loop_items).get("items", []) if "slug" in item}
    for store_path in _list_run_stores(output_root):
        slugs |= set(json_store_utils.read_json(store_path).get("items") or {})

    return slugs


def _list_call_logs(output_root: Path,
                    outputs: PhaseOutputsSpec) -> list[Path]:
    """The call logs one phase wrote, by name: a name no phase and no item owns is never touched."""

    names = set(outputs.call_log_names) | (_list_item_slugs(output_root) if outputs.has_item_call_logs else set())
    calls = output_root / output_contract.CALLS_DIR_NAME

    return sorted(calls / f"{name}.json" for name in names if (calls / f"{name}.json").is_file())


def _list_later_files(phase: int,
                      number: int) -> list[str]:
    """The files phase `number` lists that no phase up to `phase` lists too."""

    kept = {name for kept_number, outputs in PHASE_OUTPUTS.items() if kept_number <= phase for name in outputs.files}

    return [name for name in PHASE_OUTPUTS[number].files if name not in kept]


def _remove_later_progress(store_path: Path,
                           phase: int) -> None:
    """One run store with every record of a phase after `phase` removed: statuses, attempts, item statuses."""

    data = json_store_utils.read_json(store_path)
    later = {name for name, number in output_contract.PHASE_NUMBERS.items() if number > phase}
    data["phases"] = {name: status for name, status in (data.get("phases") or {}).items() if name not in later}
    data["attempts"] = {key: attempts for key, attempts in (data.get("attempts") or {}).items()
                        if key.split("/", 1)[0] not in later}
    if phase < _ENUMERATE_PHASE_NUMBER:
        data["items"] = {}
    elif phase < _ITEM_PHASE_NUMBER:
        data["items"] = {slug: {**{key: value for key, value in item.items()
                                   if key not in ("status", "attempts", "reason")}, "status": "pending", "attempts": 0}
                         for slug, item in (data.get("items") or {}).items()}
    json_store_utils.write_json(store_path, data)


def _list_process_lines() -> str:
    """Every process on this machine as `<pid> <command line>`, one a line, as `ps -eo pid,command` prints it. Windows
    has no `ps`, so there the same lines are built from psutil."""

    if os.name != "nt":
        return subprocess.run(["ps", "-eo", "pid,command"], capture_output=True, text=True, check=False).stdout
    line_list = []
    for process in psutil.process_iter(["pid", "cmdline"]):
        command_words = process.info["cmdline"]         # None or empty for a process this user may not read
        if command_words:
            line_list.append(f"{process.info['pid']} {' '.join(command_words)}")

    return "\n".join(line_list)


def list_run_processes() -> list[str]:
    """Every process running this playbook's `run` on this machine now, as `ps` prints it, whatever folder it writes."""

    listing = _list_process_lines()

    live = []
    for line in listing.splitlines():
        # A run is a Python process whose `main.py` or installed `mvs` command is followed by `run`; a shell whose
        # command line only holds those words is none: the operator's own shell was once listed, and a reset was
        # refused under no run at all
        fields = line.split()
        is_python = len(fields) > 1 and "python" in Path(fields[1]).name.casefold()
        is_run = any((field.endswith("main.py") or Path(field).name == "mvs") and following == "run"
                     for field, following in zip(fields, fields[1:]))
        if is_python and is_run:
            live.append(line.strip())

    return live


def _is_output_named(line: str,
                     output_root: Path) -> bool:
    """Whether the command line's `--output` names this folder, with the path's own spaces kept: every word after the
    flag is tried as the end of the path, since `ps` prints the path unquoted and a `\\S+` match stops at its first
    space, which let a reset run under a live run on a folder whose name holds one."""

    found = re.search(r"--output[ =](.+)$", line)
    if not found:
        return False
    words = found.group(1).split()

    return any(Path(" ".join(words[:count])).name == output_root.name for count in range(1, len(words) + 1))


def list_live_runs(output_root: Path) -> list[str]:
    """The processes running this playbook on `output_root` now, as `ps` prints them: a reset under a live run would
    delete what it is writing."""

    return [line for line in list_run_processes() if _is_output_named(line, output_root)]


def list_reset_targets(paths: RunPaths,
                       phase: int) -> list[str]:
    """What `reset_to_phase` would remove, one line each, relative to the run folder. Nothing is touched."""

    root = paths.output_root
    later = [number for number in sorted(PHASE_OUTPUTS) if number > phase]
    lines: list[str] = []
    for number in later:
        outputs = PHASE_OUTPUTS[number]
        lines += [name for name in _list_later_files(phase, number) if (root / name).exists()]
        lines += [f"{name}/" for name in outputs.dirs if (root / name).exists()]
        lines += [str(log.relative_to(root)) for log in _list_call_logs(root, outputs)]
    lines += [f"{store.relative_to(root)}: the progress of phase {', '.join(str(number) for number in later)}"
              for store in _list_run_stores(root)] if later else []

    return lines


def reset_to_phase(paths: RunPaths,
                   phase: int) -> list[str]:
    """Remove everything every phase after `phase` wrote, and forget its progress. Returns what
    `list_reset_targets` listed."""

    root = paths.output_root
    removed = list_reset_targets(paths, phase)
    later = [number for number in sorted(PHASE_OUTPUTS, reverse=True) if number > phase]

    # STEP 1: every later phase's call logs, while the files naming its items still exist
    for number in later:
        for log in _list_call_logs(root, PHASE_OUTPUTS[number]):
            log.unlink()

    # STEP 2: every later phase's files and folders, the last phase first
    for number in later:
        for name in _list_later_files(phase, number):
            (root / name).unlink(missing_ok=True)
        for name in PHASE_OUTPUTS[number].dirs:
            if (root / name).is_dir():
                shutil.rmtree(root / name)

    # STEP 3: every run store forgets the later phases, so a resume runs them as new
    for store_path in _list_run_stores(root):
        _remove_later_progress(store_path, phase)

    return removed
