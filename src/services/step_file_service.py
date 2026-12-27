"""Check, before the build, that every step of the video's workflow was done: each step leaves a file named after it in the
folder `flow` beside the project, and the words check's file ends on no broken rule and on a hearing in which every line follows."""

from __future__ import annotations

import json
import re
from pathlib import Path

from models import output_contract
from models.workflow_spec import CompiledWorkflowSpec
from services import script_check_service

STEP_FILES_SETTING = "step_files_kept"                        # a level's design setting: each step of its videos leaves a file
STEP_FILES_DIR = "flow"                                       # the folder beside `project.json` that holds them
STEP_FILE_SUFFIX = ".md"
PROGRAM_RUNNER = "program"                                    # the runner of a step the build does itself, which leaves no file
VOICE_STEP = "narrate"                                        # the step that makes the voice
DRAWING_STEP = "work"                                         # the step that draws the scenes
WORDS_CHECK_STEP = "words-rule-check"                         # the step whose file must end on 0 broken rules
BROKEN_COUNT_PATTERN = re.compile(r"rules broken:\s*(\d+)", re.IGNORECASE)
SCRIPT_STEP = "script"                                        # the step whose file holds the spoken lines
LAST_HEARING_SETTING = "last_hearing_kept"                    # a level's design setting: the words check ends on a hearing of every final line
LAST_HEARING_HEADING = "## Last hearing"
HEARD_LINE_PATTERN = re.compile(r"^\|\s*(?P<number>\d+)(?:\.\s[^|]*)?\s*\|.*\|\s*(?P<follows>[^|]*?)\s*\|\s*$", re.MULTILINE)   # `| 7 | <what leads here> | yes |`, or `| 7. <the line> | ...`
VERSION_FILE = "version-of.md"                               # names the finished video this project is a new version of
RECORDING_SETTING = "person_recording_played"                 # a level's design setting: a free recording of the person is in the video when one exists
MEDIA_STEP = "research-enhancement"                           # the step whose file says which recording was found, or where it was searched
RECORDING_PATTERN = re.compile(r"^[-*\s]*recording of the person:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)
MUSIC_PATTERN = re.compile(r"^[-*\s]*music of the person:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)      # a free song or piece of theirs, one line each
NO_RECORDING_PATTERN =re.compile(r"none\W+searched\s+\S+\s+\S+", re.IGNORECASE)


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


def _find_hearing_refusal(check_text: str,
                          script_text: str,
                          shown_name: str) -> str:
    """Give me why the last hearing of the final words does not let the voice be made, in one sentence: nobody made it, it leaves
    lines out, or a listener heard a line that nothing leads to. Empty when every line follows."""

    _, heading, hearing_text = check_text.rpartition(LAST_HEARING_HEADING)
    if not heading:
        return (f"{shown_name} has no part \"{LAST_HEARING_HEADING}\": a fresh checker hears the final words alone and writes one row for "
                "each line, `| <line> | <what in the line before leads here> | yes or no |`")
    follows_dict = {int(row.group("number")): row.group("follows").lower() for row in HEARD_LINE_PATTERN.finditer(hearing_text)}
    spoken_line_list = script_check_service.list_spoken_lines(script_text)
    unheard_list = [str(number) for number in range(1, len(spoken_line_list) + 1) if number not in follows_dict]
    if unheard_list or not follows_dict:
        return f"the last hearing in {shown_name} has no row for line(s) {', '.join(unheard_list) or '1'}: every final line is heard"
    jump_list = [str(number) for number, follows in follows_dict.items() if follows != "yes"]
    if jump_list:
        return (f"the last hearing in {shown_name} found nothing that leads to line(s) {', '.join(jump_list)}: say the step between in the "
                "words, from the note, or take the event out, then have the words heard again")

    return ""


def _read_file_name(line: str) -> str:
    """Give me the file a line of the research step's file opens with, without its folder and its quotes."""

    return line.strip().strip("`").split()[0].strip("`,;").rsplit("/", maxsplit=1)[-1]


def _find_music_refusal(research_text: str,
                        shown_name: str,
                        project: dict) -> str:
    """Give me which of the person's free songs the video does not play as its background music, in one sentence; empty when it
    plays each one the research step's file names, or the file names none."""

    playing_text = json.dumps(project.get("musicRecordings") or [], ensure_ascii=False)
    file_name_list = [_read_file_name(line) for line in MUSIC_PATTERN.findall(research_text) if not line.lower().startswith("none")]
    missing_list = [file_name for file_name in file_name_list if file_name not in playing_text]
    if not missing_list:
        return ""

    return (f"the person's own music {', '.join(missing_list)} ({shown_name}) is not the video's background music: name each file in the "
            "project's `musicRecordings` (`resource:<file>`); one alone goes on quietly after the line that plays it, two or more play "
            "under the whole video")


def _find_recording_refusal(research_text: str,
                            shown_name: str,
                            project: dict) -> str:
    """Give me why the video does not keep its rule on a real recording of its person, in one sentence: nobody wrote down the
    search, a search that found nothing does not say where it looked, or the recording found is not in the project. Empty when
    it is kept."""

    line_list = RECORDING_PATTERN.findall(research_text)
    if not line_list:
        return (f"{shown_name} has no line \"Recording of the person: <file>\": search a film or a sound of the person whose licence "
                f"allows reuse, and write the file, or \"Recording of the person: none, searched <the places and the words>\"")
    found = line_list[-1].strip()
    if found.lower().startswith("none"):
        return "" if NO_RECORDING_PATTERN.match(found) else (f"{shown_name} says no recording of the person was found, and not where it "
                                                             "was searched: write \"none, searched <the places and the words>\"")
    file_name = _read_file_name(found)
    if file_name not in json.dumps(project, ensure_ascii=False):
        return (f"the recording of the person {file_name!r} ({shown_name}) is not in the video: play its picture in a scene, or its "
                "sound in place of a narrator's line (`recording`)")

    return ""


def is_version_of_finished_video(project_dir: Path,
                                 is_voice_only: bool = False) -> bool:
    """Tell me whether this project is a new version of a video that was finished before: `flow/version-of.md` names its file.
    When only the voice is asked for, a first video whose narration is spoken is enough."""

    version_file = project_dir / STEP_FILES_DIR / VERSION_FILE
    if not version_file.is_file():
        return False
    finished_name = version_file.read_text(encoding="utf-8").strip().splitlines()[:1]
    if not finished_name:
        return False
    finished_video = project_dir / finished_name[0].strip()
    if is_voice_only and (finished_video.with_suffix("") / output_contract.TIMING_FILE).is_file():
        return True

    return finished_video.is_file()


def list_refusals(workflow: CompiledWorkflowSpec,
                  project_dir: Path,
                  project: dict,
                  is_voice_only: bool) -> list[str]:
    """Give me every step of the workflow that was skipped before this build, in one sentence, why the words check does not let the
    voice be made, and why a recording of the person is missing; nothing when the workflow keeps no step files or the project is a
    version of a finished video."""

    if not workflow.design.get(STEP_FILES_SETTING) or is_version_of_finished_video(project_dir=project_dir, is_voice_only=is_voice_only):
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
                            f"{STEP_FILE_SUFFIX}`. A new version of a finished video needs none: name that video's file, "
                            f"seen from the project's folder, in `{STEP_FILES_DIR}/{VERSION_FILE}`")
    if workflow.design.get(RECORDING_SETTING) and text_dict.get(MEDIA_STEP):
        shown_name = f"{STEP_FILES_DIR}/{MEDIA_STEP}{STEP_FILE_SUFFIX}"
        recording_refusal = _find_recording_refusal(research_text=text_dict[MEDIA_STEP], shown_name=shown_name, project=project)
        music_refusal = _find_music_refusal(research_text=text_dict[MEDIA_STEP], shown_name=shown_name, project=project)
        refusal_list += [refusal for refusal in (recording_refusal, music_refusal) if refusal]
    if text_dict.get(WORDS_CHECK_STEP):
        shown_name = f"{STEP_FILES_DIR}/{WORDS_CHECK_STEP}{STEP_FILE_SUFFIX}"
        words_refusal = _find_words_check_refusal(check_text=text_dict[WORDS_CHECK_STEP], shown_name=shown_name)
        if not words_refusal and workflow.design.get(LAST_HEARING_SETTING):
            words_refusal = _find_hearing_refusal(check_text=text_dict[WORDS_CHECK_STEP],
                                                  script_text=text_dict.get(SCRIPT_STEP, ""),
                                                  shown_name=shown_name)
        refusal_list += [words_refusal] if words_refusal else []

    return refusal_list
