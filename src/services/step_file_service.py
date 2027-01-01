"""Check, before the build, that every step of the video's workflow was done: each step leaves a file named after it in the
folder `flow` beside the project, the words check's file ends on no broken rule, and the script quality gate heard every final line."""

from __future__ import annotations

import json
import re
from pathlib import Path

from models import output_contract
from models.workflow_spec import CompiledWorkflowSpec

STEP_FILES_SETTING = "step_files_kept"                        # a level's design setting: each step of its videos leaves a file
STEP_FILES_DIR = "flow"                                       # the folder beside `project.json` that holds them
STEP_FILE_SUFFIX = ".md"
PROGRAM_RUNNER = "program"                                    # the runner of a step the build does itself, which leaves no file
VOICE_STEP = "narrate"                                        # the step that makes the voice
DRAWING_STEP = "work"                                         # the step that draws the scenes
WORDS_CHECK_STEP = "words-rule-check"                         # the step whose file must end on 0 broken rules
BROKEN_COUNT_PATTERN = re.compile(r"rules broken:\s*(\d+)", re.IGNORECASE)
SCRIPT_GATE_STEP = "script-quality-gate"                      # the step whose file must end on 0 script faults and on a hearing of every final line
FAULT_COUNT_PATTERN = re.compile(r"script faults:\s*(\d+)", re.IGNORECASE)
LAST_HEARING_HEADING = "## Last hearing"
HEARD_LINE_PATTERN = re.compile(r"^\|\s*(?P<number>\d+)\.\s+(?P<line>[^|]*?)\s*\|.*\|\s*(?P<follows>[^|]*?)\s*\|\s*$", re.MULTILINE)   # `| 7. <the line> | <what leads here> | yes |`
SPOKEN_WORD_PATTERN = re.compile(r"\w+")                      # two spellings of a line are the same line when these are the same
ENTERTAINMENT_STEP = "script-entertainment"                   # the step whose file holds each turn of its two subagents
ENTERTAINMENT_TURN_LIST = ["Improvement 1", "Critic 1", "Improvement 2", "Critic 2", "Improvement 3"]   # its headings, in their order
VERSION_FILE = "version-of.md"                               # names the finished video this project is a new version of
SAMPLE_FILE = "sample.json"                                  # a Studio sample's record, which holds its video's YouTube link
RECORDING_SETTING ="person_recording_played"                 # a level's design setting: a free recording of the person is in the video when one exists
MEDIA_STEP = "research-enhancement"                           # the step whose file says which recording was found, or where it was searched
RECORDING_PATTERN = re.compile(r"^[-*\s]*recording of the person:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)
MUSIC_PATTERN = re.compile(r"^[-*\s]*music of the person:\s*(\S.*)$", re.IGNORECASE | re.MULTILINE)      # a free song or piece of theirs, one line each
SONG_TEST_PATTERN = re.compile(r"youtube test:\s*not blocked\s+https://", re.IGNORECASE)   # a kept song's line says that its private test was not blocked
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


def _read_step_text(workflow: CompiledWorkflowSpec,
                    flow_dir: Path,
                    step_id: str) -> str:
    """Give me what the step wrote: the file named after it, or one of the files the workflow says it writes and no other step does;
    empty when it left none."""

    written_name_list = [name for step in workflow.steps for name in step.writes]
    own_name_list = [name for step in workflow.steps if step.id == step_id for name in step.writes if written_name_list.count(name) == 1]
    for name in [step_id, *own_name_list]:
        step_file = flow_dir / f"{name}{STEP_FILE_SUFFIX}"
        text = step_file.read_text(encoding="utf-8").strip() if step_file.is_file() else ""
        if text:
            return text

    return ""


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


def _read_spoken_words(text: str) -> str:
    """Give me a line's words alone, in small letters, one space between and around them, so that two lines can be compared."""

    return f" {' '.join(SPOKEN_WORD_PATTERN.findall(text.lower()))} "


def _find_unheard_refusal(heard_line_list: list[str],
                          project: dict,
                          shown_name: str) -> str:
    """Give me where the words the project speaks differ from the lines that were heard, in one sentence; empty when they are the same."""

    spoken_line_list = [animation["words"] for scene in project.get("scenes") or [] for animation in scene.get("animations") or []
                        if (animation.get("words") or "").strip()]
    heard_words = _read_spoken_words(" ".join(heard_line_list))
    spoken_words = _read_spoken_words(" ".join(spoken_line_list))
    if heard_words == spoken_words:
        return ""
    unheard_line = next((line for line in spoken_line_list if _read_spoken_words(line) not in heard_words), "")
    if unheard_line:
        return (f"the last hearing in {shown_name} never heard these words of the project: {unheard_line!r}. Give the whole script back to "
                "the subagent that passed it, and let it write the last hearing anew")
    unspoken_line = next((line for line in heard_line_list if _read_spoken_words(line) not in spoken_words), "")

    return (f"the last hearing in {shown_name} heard other words than the project speaks, or in another order"
            f"{f': {unspoken_line!r}' if unspoken_line else ''}. Let the words the project speaks be heard")


def _find_script_gate_refusal(gate_text: str,
                              project: dict,
                              shown_name: str) -> str:
    """Give me why the script quality gate does not let the voice be made, in one sentence: it counted no faults or found some, nobody
    heard the final words, a listener heard a line that nothing leads to, or the project speaks other words. Empty when it passed them."""

    count_list = FAULT_COUNT_PATTERN.findall(gate_text)
    if not count_list:
        return f"{shown_name} has no line \"Script faults: <count>\": give the bare spoken words to a fresh subagent and keep its report there"
    if int(count_list[-1]) > 0:
        return (f"{shown_name} ends with {count_list[-1]} script fault(s): mend the words, then have a new subagent hear them from the first "
                "line, until it finds none")
    _, heading, hearing_text = gate_text.rpartition(LAST_HEARING_HEADING)
    row_list = list(HEARD_LINE_PATTERN.finditer(hearing_text)) if heading else []
    if not row_list:
        return (f"{shown_name} has no part \"{LAST_HEARING_HEADING}\" with one row for each final line, `| <number>. <the line> | <the words "
                "before that lead here> | yes or no |`")
    jump_list = [row.group("number") for row in row_list if row.group("follows").lower() != "yes"]
    if jump_list:
        return (f"the last hearing in {shown_name} found nothing that leads to line(s) {', '.join(jump_list)}: say the step between in the "
                "words, from the note, or take the event out, then have the words heard again")
    heard_line_list = [row.group("line") for row in row_list]

    return _find_unheard_refusal(heard_line_list=heard_line_list, project=project, shown_name=shown_name)


def _find_entertainment_refusal(entertainment_text: str,
                                shown_name: str) -> str:
    """Give me which turn of the two subagents that make the script entertaining is missing or out of its order, in one sentence; empty
    when all five were done."""

    place_list = [re.search(rf"^## {turn}\b", entertainment_text, re.MULTILINE) for turn in ENTERTAINMENT_TURN_LIST]
    missing_list = [turn for turn, place in zip(ENTERTAINMENT_TURN_LIST, place_list) if place is None]
    if missing_list:
        return (f"{shown_name} has no part {', '.join(missing_list)}: one subagent improves the script, a second one criticizes it, and "
                "each does so again, under these headings")
    start_list = [place.start() for place in place_list]
    if start_list != sorted(start_list):
        return f"{shown_name} holds its parts in another order than {', '.join(ENTERTAINMENT_TURN_LIST)}: each critic judges the improvement before it"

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
    kept_line_list = [line for line in MUSIC_PATTERN.findall(research_text) if not line.lower().startswith("none")]
    untested_list = [_read_file_name(line) for line in kept_line_list if not SONG_TEST_PATTERN.search(line)]
    if untested_list:
        return (f"nobody tested on YouTube whether a company claims {', '.join(untested_list)} ({shown_name}): a song free by its age can "
                "still be blocked there in every country. Run `scripts/youtube_upload.py test-sound <file>`, 20 minutes later "
                "`scripts/youtube_upload.py blocked <id>`, and write `YouTube test: not blocked <link>` behind the file; a blocked song "
                "gets the line `Music of the person: none, <file> is blocked on YouTube` and stays out of the video")
    file_name_list = [_read_file_name(line) for line in kept_line_list]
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


def is_uploaded_sample(sample_file: Path) -> bool:
    """Tell me whether this `sample.json` of the Studio holds the YouTube link of its finished video."""

    if not sample_file.is_file():
        return False

    return bool(json.loads(sample_file.read_text(encoding="utf-8")).get("youtube"))


def is_version_of_finished_video(project_dir: Path,
                                 is_voice_only: bool = False) -> bool:
    """Tell me whether this project is a new version of a video that was finished before: `flow/version-of.md` names its file, or
    the `sample.json` of a sample whose video is uploaded, since an uploaded video's file is deleted. When only the voice is asked
    for, a first video whose narration is spoken is enough."""

    version_file = project_dir / STEP_FILES_DIR / VERSION_FILE
    if not version_file.is_file():
        return False
    finished_name = version_file.read_text(encoding="utf-8").strip().splitlines()[:1]
    if not finished_name:
        return False
    finished_video = project_dir / finished_name[0].strip()
    if finished_video.name == SAMPLE_FILE:
        return is_uploaded_sample(finished_video)
    if is_voice_only and (finished_video.with_suffix("") / output_contract.TIMING_FILE).is_file():
        return True

    return finished_video.is_file()


def list_refusals(workflow: CompiledWorkflowSpec,
                  project_dir: Path,
                  project: dict,
                  is_voice_only: bool) -> list[str]:
    """Give me every step of the workflow that was skipped before this build, in one sentence, why a check of the script does not let the
    voice be made, and why a recording of the person is missing; nothing when the workflow keeps no step files or the project is a
    version of a finished video."""

    if not workflow.design.get(STEP_FILES_SETTING) or is_version_of_finished_video(project_dir=project_dir, is_voice_only=is_voice_only):
        return []
    text_dict = {step_id: _read_step_text(workflow=workflow, flow_dir=project_dir / STEP_FILES_DIR, step_id=step_id)
                 for step_id in _list_needed_steps(workflow=workflow, is_voice_only=is_voice_only)}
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
    if text_dict.get(SCRIPT_GATE_STEP):
        shown_name = f"{STEP_FILES_DIR}/{SCRIPT_GATE_STEP}{STEP_FILE_SUFFIX}"
        gate_refusal = _find_script_gate_refusal(gate_text=text_dict[SCRIPT_GATE_STEP], project=project, shown_name=shown_name)
        refusal_list += [gate_refusal] if gate_refusal else []
    if text_dict.get(ENTERTAINMENT_STEP):
        shown_name = f"{STEP_FILES_DIR}/{ENTERTAINMENT_STEP}{STEP_FILE_SUFFIX}"
        entertainment_refusal = _find_entertainment_refusal(entertainment_text=text_dict[ENTERTAINMENT_STEP], shown_name=shown_name)
        refusal_list += [entertainment_refusal] if entertainment_refusal else []
    if text_dict.get(WORDS_CHECK_STEP):
        shown_name = f"{STEP_FILES_DIR}/{WORDS_CHECK_STEP}{STEP_FILE_SUFFIX}"
        words_refusal = _find_words_check_refusal(check_text=text_dict[WORDS_CHECK_STEP], shown_name=shown_name)
        refusal_list += [words_refusal] if words_refusal else []

    return refusal_list
