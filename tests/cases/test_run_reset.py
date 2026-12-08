"""`mvs reset-to N`: every phase after N removed from a run folder, its files and its progress, as if it never
ran. The phases up to N, the staged instructions and each run's own logs stay."""

import argparse
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from support import fixtures as fx
from support import harness

from cli import reset_command
from models import output_contract
from models.operation_result import OperationResult
from models.phase_outputs_spec import PhaseOutputsSpec
from models.run_paths import RunPaths
from services import run_operations_service
from services import run_reset_service

ENUMERATE = output_contract.PHASE_NUMBERS["enumerate"]
WORK = output_contract.PHASE_NUMBERS["work"]
FINALIZE = output_contract.PHASE_NUMBERS["finalize"]
PHASE_NUMBERS = sorted(output_contract.PHASE_FILES)
RUN_ID = "20260101-000000"
RUN_LOG = f"{output_contract.RUNS_DIR_NAME}/{RUN_ID}/calls.jsonl"
STRANGER_LOG = f"{output_contract.CALLS_DIR_NAME}/written-by-hand.json"


def _write(path: Path,
           text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _build_run() -> RunPaths:
    """A run folder in which every phase has written its files, and a run store recording all of them."""

    paths = fx.make_paths()
    root = paths.output_root
    _write(root / output_contract.PHASE_FILES[ENUMERATE]["file"], json.dumps({"items": [{"slug": "a"}]}))
    for number in (WORK, FINALIZE):
        _write(root / output_contract.PHASE_FILES[number]["file"])
    for name in (f"{output_contract.ITEMS_DIR_NAME}/a.json", f"{output_contract.CALLS_DIR_NAME}/a.json",
                 f"{output_contract.CALLS_DIR_NAME}/finalize.json", RUN_LOG, STRANGER_LOG):
        _write(root / name)
    _write(root / f"{output_contract.RUNS_DIR_NAME}/{RUN_ID}/{output_contract.RUN_STATE_FILE}", json.dumps({
        "phases": {"enumerate": "complete", "work": "complete", "finalize": "complete"},
        "items": {"a": {"slug": "a", "status": "written", "attempts": 2}},
        "attempts": {"work/a": [{}], "finalize/-": [{}]}}))

    return paths


def _read_store(paths: RunPaths) -> dict:
    store_path = paths.output_root / f"{output_contract.RUNS_DIR_NAME}/{RUN_ID}/{output_contract.RUN_STATE_FILE}"

    return json.loads(store_path.read_text(encoding="utf-8"))


def test_a_reset_to_the_item_phase_removes_only_the_last_phase():
    paths = _build_run()
    root = paths.output_root
    run_reset_service.reset_to_phase(paths, WORK)
    harness.check("the last phase's file and call log are gone",
                  not (root / output_contract.PHASE_FILES[FINALIZE]["file"]).exists()
                  and not (root / output_contract.CALLS_DIR_NAME / "finalize.json").exists())
    kept = [name for name in (output_contract.PHASE_FILES[ENUMERATE]["file"], output_contract.PHASE_FILES[WORK]["file"],
                              f"{output_contract.ITEMS_DIR_NAME}/a.json", f"{output_contract.CALLS_DIR_NAME}/a.json",
                              RUN_LOG, STRANGER_LOG) if not (root / name).exists()]
    harness.check("the earlier phases and the run's logs stay", not kept, str(kept))
    store = _read_store(paths)
    harness.check("the store forgets the last phase and keeps the item phase's progress",
                  set(store["phases"]) == {"enumerate", "work"} and set(store["attempts"]) == {"work/a"}
                  and store["items"]["a"]["status"] == "written", json.dumps(store))


def test_a_reset_to_the_enumeration_puts_every_item_back_to_pending():
    paths = _build_run()
    root = paths.output_root
    run_reset_service.reset_to_phase(paths, ENUMERATE)
    harness.check("the enumeration stays", (root / output_contract.PHASE_FILES[ENUMERATE]["file"]).is_file())
    harness.check("the records and the item call logs are gone",
                  not (root / output_contract.ITEMS_DIR_NAME).exists()
                  and not (root / output_contract.CALLS_DIR_NAME / "a.json").exists())
    harness.check("a call log no phase names is left alone", (root / STRANGER_LOG).is_file())
    item = _read_store(paths)["items"]["a"]
    harness.check("every item is pending again, with no attempts", item["status"] == "pending" and item["attempts"] == 0,
                  str(item))


def test_a_reset_to_0_leaves_only_the_instructions_and_the_logs():
    paths = _build_run()
    run_reset_service.reset_to_phase(paths, 0)
    left = [name for number in PHASE_NUMBERS for name in run_reset_service.PHASE_OUTPUTS[number].files
            if (paths.output_root / name).exists()]
    harness.check("no phase file is left", not left, str(left))
    harness.check("the store holds no phase and no item", _read_store(paths)["phases"] == {}
                  and _read_store(paths)["items"] == {})
    harness.check("the run's own logs stay", (paths.output_root / RUN_LOG).is_file())


def test_a_file_a_kept_phase_also_writes_is_never_removed():
    """A job that keeps each item's result inside the enumeration file points both rows at one file."""

    paths = _build_run()
    shared = output_contract.PHASE_FILES[ENUMERATE]["file"]
    original = run_reset_service.PHASE_OUTPUTS[WORK]
    run_reset_service.PHASE_OUTPUTS[WORK] = PhaseOutputsSpec(files=(shared,), dirs=original.dirs,
                                                             has_item_call_logs=True)
    try:
        listed = run_reset_service.list_reset_targets(paths, ENUMERATE)
        run_reset_service.reset_to_phase(paths, ENUMERATE)
    finally:
        run_reset_service.PHASE_OUTPUTS[WORK] = original
    harness.check("the shared file is not listed", shared not in listed, str(listed))
    harness.check("and it stays on disk", (paths.output_root / shared).is_file())


def test_the_backend_operation_answers_every_front_end_with_its_code_and_lines():
    """`reset-to` is one function the command line and the control plane's page both call: what it did comes back as
    an exit code and the lines the terminal prints, never as a process to start."""

    paths = _build_run()
    finalize_file = paths.output_root / output_contract.PHASE_FILES[FINALIZE]["file"]
    listing = run_operations_service.reset_run_to_phase(paths.output_root, WORK, False)
    harness.check("a listing is exit 0, names what it would remove and removes nothing",
                  isinstance(listing, OperationResult) and listing.exit_code == 0
                  and finalize_file.name in listing.output and finalize_file.is_file(), listing.output)
    refused = run_operations_service.reset_run_to_phase(paths.output_root, max(output_contract.PHASE_FILES) + 1, True)
    harness.check("a phase that does not exist is exit 2, with the range it takes",
                  refused.exit_code == 2 and "give 0 to" in refused.output, refused.output)
    removed = run_operations_service.reset_run_to_phase(paths.output_root, WORK, True)
    harness.check("with confirmation it removes them and lists each one",
                  removed.exit_code == 0 and not finalize_file.exists() and len(removed.lines) > 1, removed.output)


def test_the_command_lists_first_and_removes_only_with_yes():
    paths = _build_run()
    finalize_file = paths.output_root / output_contract.PHASE_FILES[FINALIZE]["file"]
    logger = logging.getLogger("test-reset")
    logger.setLevel(logging.INFO)                   # the listing is an INFO line; the default level drops it
    records: list[str] = []
    handler = logging.Handler()
    handler.emit = lambda record: records.append(record.getMessage())
    logger.addHandler(handler)
    try:
        args = argparse.Namespace(phase=WORK, output_root=paths.output_root, is_confirmed=False, logger=logger)
        harness.check("a listing exits 0", reset_command.cmd_reset_to(args) == 0)
        harness.check("it names what it would remove and removes nothing",
                      finalize_file.name in records[-1] and "nothing was removed" in records[-1]
                      and finalize_file.is_file(), records[-1])
        harness.check("with --yes it removes them", reset_command.cmd_reset_to(argparse.Namespace(
            phase=WORK, output_root=paths.output_root, is_confirmed=True, logger=logger)) == 0
                      and not finalize_file.exists())
        harness.check("a phase that does not exist is refused", reset_command.cmd_reset_to(argparse.Namespace(
            phase=max(output_contract.PHASE_FILES) + 1, output_root=paths.output_root, is_confirmed=True,
            logger=logger)) == 2)
    finally:
        logger.removeHandler(handler)


def _start_fake_run(output: Path) -> subprocess.Popen:
    """A sleeping process whose command line reads like a run on `output`: `ps` shows it, nothing is written."""

    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "main.py", "run", "--output",
                             str(output), "run"])


def test_the_live_runs_are_listed_on_a_machine_with_no_ps_defect():
    # Defect: on Windows every `reset-to` stopped with "The system cannot find the file specified", because the live
    # runs were listed with `ps`, which Windows lacks. Fix: there the same lines come from psutil.
    output_root = Path(tempfile.mkdtemp()) / "listed"
    run = _start_fake_run(output_root)
    real_os_name = run_reset_service.os.name
    try:
        run_reset_service.os.name = "nt"                # psutil's branch, on any machine
        listed = run_reset_service.list_run_processes()
    finally:
        run_reset_service.os.name = real_os_name
        run.kill()
        run.wait()
    harness.check("the run is listed by its process id, as `ps` lists it",
                  any(line.split()[0] == str(run.pid) and "--output" in line for line in listed), str(listed))


def test_a_run_started_by_the_installed_mvs_command_is_live_defect():
    # Defect: the live-run list matched only a `main.py ... run` process, so a run started as `mvs run` was missed and
    # a reset could remove its folder under it. Fix: the installed `mvs` command followed by `run` counts as a run.
    output_root = Path(tempfile.mkdtemp()) / "installed"
    launcher = output_root.parent / "mvs"
    run = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", str(launcher), "run", "--output",
                            str(output_root)])
    try:
        harness.check("a run started as `mvs run` is listed as live on its folder",
                      any(line.split()[0] == str(run.pid) for line in run_reset_service.list_live_runs(output_root)),
                      str(run_reset_service.list_run_processes()))
    finally:
        run.kill()
        run.wait()


def test_only_a_live_run_on_this_folder_blocks_a_reset():
    """A folder named "run" once matched every `main.py run` process, the reset command itself included."""

    base = Path(tempfile.mkdtemp())
    output_root = base / "run"
    other = _start_fake_run(base / "another-folder")
    try:
        harness.check("a live run on another folder does not block this one, whatever the folder names share",
                      run_reset_service.list_live_runs(output_root) == [],
                      str(run_reset_service.list_live_runs(output_root)))
        same = _start_fake_run(output_root)
        try:
            harness.check("a live run on this folder is listed",
                          any(line.split()[0] == str(same.pid) for line in run_reset_service.list_live_runs(output_root)))
        finally:
            same.kill()
            same.wait()
    finally:
        other.kill()
        other.wait()


def test_a_run_on_a_folder_whose_name_holds_a_space_is_live_and_a_shell_is_none():
    """`ps` prints a path unquoted, so a match up to the first space never found a folder named with one, and a reset
    went ahead under its live run; a shell whose command line only holds the words is no run."""

    output_root = Path(tempfile.mkdtemp()) / "AcmeSync weekly sync"
    code = "import sys; sys.stdin.read()"
    spaced = subprocess.Popen([sys.executable, "-c", code, "main.py", "run", "--output", str(output_root)],
                              stdin=subprocess.PIPE)
    # a shell that waits on its input with the run's words on its command line: `sh` here, `cmd` on Windows
    shell_command = ["/bin/sh", "-c", f"read line # main.py run --output {output_root}"]
    if os.name == "nt":
        shell_command = ["cmd", "/k", f"rem main.py run --output {output_root}"]
    shell = subprocess.Popen(shell_command, stdin=subprocess.PIPE)
    try:
        live = run_reset_service.list_live_runs(output_root)
        harness.check("a live run on a folder whose name holds a space is listed",
                      any(line.split()[0] == str(spaced.pid) for line in live), str(live))
        harness.check("a shell whose command line names the run is not",
                      not any(line.split()[0] == str(shell.pid) for line in live), str(live))
    finally:
        for process in (spaced, shell):
            process.kill()
            process.wait()


def test_every_numbered_phase_has_its_outputs_listed():
    harness.check("one row per numbered phase", set(run_reset_service.PHASE_OUTPUTS) == set(output_contract.PHASE_FILES),
                  str(sorted(run_reset_service.PHASE_OUTPUTS)))
    harness.check("each row names its numbered file", all(
        output_contract.PHASE_FILES[number]["file"] in outputs.files and isinstance(outputs, PhaseOutputsSpec)
        for number, outputs in run_reset_service.PHASE_OUTPUTS.items()))



def test_a_reset_to_3_removes_every_file_the_later_phases_wrote_defect():
    # Defect: `reset-to 3` on a copy of a wide run, to make it again tall, left the casting, the drawn scenes' folders,
    # the picture records, the joined video's folder and the final critic's answer behind: only each phase's numbered
    # file and the scene records were removed. Fix: each phase names everything it writes.
    paths = fx.make_paths()
    root = paths.output_root
    _write(root / output_contract.PHASE_FILES[ENUMERATE]["file"], json.dumps({"items": [{"slug": "a"}]}))
    later = [output_contract.DIRECTION_FILE, output_contract.CASTING_FILE, f"{output_contract.CASTING_DIR_NAME}/x.png",
             f"{output_contract.SCENES_DIR_NAME}/a/clip.mp4", f"{output_contract.PICTURES_DIR_NAME}/scene-x.json",
             output_contract.FINAL_REVIEW_FILE, output_contract.SUMMARY_FILE,
             f"{output_contract.ASSEMBLY_DIR_NAME}/joined.mp4"]
    kept = [output_contract.SCRIPT_FILE, output_contract.FACT_CHECK_FILE, output_contract.TIMING_FILE]
    for name in later + kept:
        _write(root / name)
    run_reset_service.reset_to_phase(paths, 3)
    left = [name for name in later if (root / name).exists()]
    harness.check("nothing a later phase wrote is left", not left, str(left))
    gone = [name for name in kept if not (root / name).exists()]
    harness.check("the plan's script, fact check and timing stay", not gone, str(gone))


def test_a_reset_to_the_script_phase_removes_the_ideas_file_and_a_reset_to_the_director_keeps_it():
    paths = fx.make_paths()
    root = paths.output_root
    script_number = output_contract.PHASE_NUMBERS["script"]
    _write(root / output_contract.PHASE_FILES[ENUMERATE]["file"], json.dumps({"items": [{"slug": "a"}]}))
    _write(root / output_contract.SCRIPT_FILE)
    _write(root / output_contract.IDEAS_FILE)
    run_reset_service.reset_to_phase(paths, script_number)
    harness.check("the ideas stay when the script stays", (root / output_contract.IDEAS_FILE).exists())
    run_reset_service.reset_to_phase(paths, ENUMERATE)
    harness.check("the ideas go with the script", not (root / output_contract.IDEAS_FILE).exists())
