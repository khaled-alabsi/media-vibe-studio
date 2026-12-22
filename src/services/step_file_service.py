"""Check, before the build, that every step of the video's workflow was done: each step leaves a file named after it in the
folder `flow` beside the project, and the words check's file ends on no broken rule."""

from __future__ import annotations

import re
from pathlib import Path

from models.workflow_spec import CompiledWorkflowSpec

STEP_FILES_SETTING = "step_files_kept"                        # a level's design setting: each step of its videos leaves a file
STEP_FILES_DIR = "flow"                                       # the folder beside `project.json` that holds them
STEP_FILE_SUFFIX = ".md"
PROGRAM_RUNNER = "program"                                    # the runner of a step the build does itself, which leaves no file
VOICE_STEP = "narrate"                                        # the step that makes the voice
DRAWING_STEP = "work"                                         # the step that draws the scenes
WORDS_CHECK_STEP = "words-rule-check"                         # the step whose file must end on 0 broken rules
BROKEN_COUNT_PATTERN = re.compile(r"rules broken:\s*(\d+)", re.IGNORECASE)


def _list_needed_steps(workflow: CompiledWorkflowSpec,
                       is_voice_only: bool) -> list[str]:
    """Give me the ids of the steps that are done before this build: those before the voice when the build stops after the
    voice, else those before the drawing."""

    step_id_list = [step.id for step in workflow.steps]
    last_step = VOICE_STEP if is_voice_only else DRAWING_STEP
    if last_step not in step_id_list:
        return []

    return [step.id for step in workflow.steps[:step_id_list.index(last_step)] if step.runner != PROGRAM_RUNNER]


def _find_words_check_refusal(check_text: str,
                              shown_name: str) -> str:
    """Give me why the words check does not let the voice be made, in one sentence; empty when no rule is broken."""

    count_list = BROKEN_COUNT_PATTERN.findall(check_text)
    if not count_list:
        return f"{shown_name} does not end with \"Rules broken: <count>\": give the script to a fresh checker and keep its report there"
    if int(count_list[-1]) > 0:
        return (f"{shown_name} ends with {count_list[-1]} broken rule(s): mend the words, then give them to a fresh checker again, "
                "until it finds none")

    return ""


def list_refusals(workflow: CompiledWorkflowSpec,
                  project_dir: Path,
                  is_voice_only: bool) -> list[str]:
    """Give me every step of the workflow that was skipped before this build, in one sentence, and why the words check does not
    let the voice be made; nothing when the workflow keeps no step files."""

    if not workflow.design.get(STEP_FILES_SETTING):
        return []
    text_dict = {}
    for step_id in _list_needed_steps(workflow=workflow, is_voice_only=is_voice_only):
        step_file = project_dir / STEP_FILES_DIR / f"{step_id}{STEP_FILE_SUFFIX}"
        text_dict[step_id] = step_file.read_text(encoding="utf-8").strip() if step_file.is_file() else ""
    skipped_list = [step_id for step_id, text in text_dict.items() if not text]
    refusal_list = []
    if skipped_list:
        refusal_list.append(f"these steps left no file in `{STEP_FILES_DIR}/` beside the project: {', '.join(skipped_list)}. Do each "
                            f"one (`mvs workflow` prints its text) and write what it made into `{STEP_FILES_DIR}/<step>"
                            f"{STEP_FILE_SUFFIX}`")
    if text_dict.get(WORDS_CHECK_STEP):
        words_refusal = _find_words_check_refusal(check_text=text_dict[WORDS_CHECK_STEP],
                                                  shown_name=f"{STEP_FILES_DIR}/{WORDS_CHECK_STEP}{STEP_FILE_SUFFIX}")
        refusal_list += [words_refusal] if words_refusal else []

    return refusal_list
