"""The output contract, which is NOT overridable. The status vocabulary, the numbered phase files,
the folder names, and the placeholders every instruction renders them through.

A validator, a schema and a prompt all state these, and changing one alone produces a run where
every item fails a check the records actually satisfy. Settings (budgets, hosts, model choices)
live in `config.py` and are overridable; nothing here is.

This is the chain-pipeline form of the base contract. It keeps every name the engine reads and adds
the two a phase-file pipeline needs: `PHASE_FILES` and `CALLS_DIR_NAME`.
"""

from __future__ import annotations

import config

ARTIFACT_DIR_NAME = ".agents-artifacts"
RUNS_DIR_NAME = "_runs"
# Where one scene's record is written. `services/record_file_service.py` derives the path from it.
ITEMS_DIR_NAME = "items"
# The newest model call of each scene, one JSON file each. `services/call_log_service.py` derives
# the path, and the capture node copies the file into every attempt's own directory.
CALLS_DIR_NAME = "calls"
# What the run was asked: the topic or the document's paragraphs, the duration, the language and the output video.
INPUT_FILE = "00_input.json"
# The workflow the run is made by: its steps from the concept, style and taste, each with its settings and its text.
WORKFLOW_FILE = "00_workflow.json"
# Phase 1, the planner's outline. Its `items` are the scenes, so it is also the enumeration every later phase loops over.
LOOP_ITEMS_FILE = "01_outline.json"
# Phase 2, the scriptwriter's narration in animations, one entry per scene.
SCRIPT_FILE = "02_script.json"
# Phase 2, the fact critic's issues with the script of the attempt that wrote it; read by the script's check.
FACT_CHECK_FILE = "02_fact_check.json"
# Phase 2, the creative worker's proposals for the accepted script, and whether the scriptwriter's part of them was taken up;
# read by the director's phase, and by a resume so the worker is never asked twice.
IDEAS_FILE = "02_ideas.json"
# Phase 3, every animation's measured start and end, and each scene's audio file.
TIMING_FILE = "03_timing.json"
# Phase 4, the director's plan: the cast every scene draws, each scene's template and one shot per animation.
DIRECTION_FILE = "04_direction.json"
# Phase 4, the casting agent's decision on each cast member's picture; the look it chose is written into the plan's cast.
CASTING_FILE = "04_casting.json"
# Phase 4, the stills of the cast's looks the casting agent was shown.
CASTING_DIR_NAME = "04_casting"
# Phase 5, rebuilt in code after every accepted scene: each scene's visual spec and its rendered clip.
RECORDS_FILE = "05_scenes.json"
# Phase 6, the final critic's issues at the cuts between scenes, written before the scenes are joined.
FINAL_REVIEW_FILE = "06_final_review.json"
# Phase 6, what was assembled and how the finished video measured.
SUMMARY_FILE = "06_report.json"
# One folder per scene for the scene phase: timeline, clip, render log, layout report, keyframes, review.
SCENES_DIR_NAME = "05_scenes"
# Phase 5, one record per picture the picture writer described and its critic judged.
PICTURES_DIR_NAME = "pictures"
# Phase 6, the joined video, the narration track and the cue list.
ASSEMBLY_DIR_NAME = "06_assembly"
MANIFEST_FILE = "manifest.json"
PROGRESS_FILE = "progress.md"
RUN_STATE_FILE = "run.json"

# THE NUMBERED PHASE FILES. number -> the file that phase writes, and the node PHASE that writes it.
# A phase reads the file of the phase before it FROM DISK, which is what lets `--phase N` run one
# phase alone against files another run produced. `services/phase_file_service.py` is the only
# module that turns a number into a path.
PHASE_FILES = {
    1: {"file": LOOP_ITEMS_FILE, "phase": "enumerate"},       # outline: one model call
    2: {"file": SCRIPT_FILE, "phase": "script"},              # narration in animations: one model call
    3: {"file": TIMING_FILE, "phase": "narrate"},             # local TTS and measured animation times: program
    4: {"file": DIRECTION_FILE, "phase": "direct"},           # cast, template per scene, shot per animation: one model call
    5: {"file": RECORDS_FILE, "phase": "work"},               # one visual spec and render per scene: the loop
    6: {"file": SUMMARY_FILE, "phase": "finalize"},           # the finished MP4: program
}
PHASE_NUMBERS = {row["phase"]: number for number, row in PHASE_FILES.items()}

ITEM_STATUSES = ("pending", "analyzed", "written", "skipped", "blocked")
# A scene's `kind` is the template the outline chose for it.
ITEM_KINDS = config.TEMPLATE_NAMES
TERMINAL_ITEM_STATUSES = ("written", "skipped")

# A chain pipeline's artifact is a JSON record the program writes, so it has no markdown sections
# and no scaffold. The names stay because the engine's prompt builder renders them.
ARTIFACT_SECTIONS = ()
SCAFFOLD_MARKER = "<!-- scaffold -->"
ANALYSIS_MARKER = "<!-- analysis -->"

LOOP_ITEMS_SCHEMA_VERSION = 1
RUN_STATE_SCHEMA_VERSION = 1

# The ONLY values an instruction, contract or template may interpolate. An unknown placeholder
# raises in prompts/system_prompt_builder.py, so a misspelling fails loudly.
PROMPT_PLACEHOLDERS = {
    "MANIFEST_FILE": MANIFEST_FILE,
    "PROGRESS_FILE": PROGRESS_FILE,
    "SCAFFOLD_MARKER": SCAFFOLD_MARKER,
    "ANALYSIS_MARKER": ANALYSIS_MARKER,
    "ARTIFACT_SECTIONS": "\n".join(f"  ## {name}" for name in ARTIFACT_SECTIONS),
    "ITEM_STATUSES": ", ".join(f"`{s}`" for s in ITEM_STATUSES),
}
