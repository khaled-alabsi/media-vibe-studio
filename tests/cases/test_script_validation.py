"""A who-is video whose script does not say how it holds together is refused before any voice is made: its thread, what each
scene turns, and which words of the line before each spoken line takes up."""

import copy
import json

import config
from support import harness

from models.run_errors import BadTarget
from services import script_validation_service, studio_project_service

PROJECT = {
    "playbook": "who-is", "videoStyle": "who-is-actor", "thread": "Ann wanted to fly, and only men flew.",
    "scenes": [
        {"id": "roles", "animations": [{"words": "", "seconds": 4}]},
        {"id": "opening", "turn": "from a stranger to a name", "animations": [{"words": "Ann Lee joined a circus to fly."}]},
        {"id": "life", "turn": "from the ground to the air", "animations": [
            {"words": "But in that circus, only men flew.", "link": {"kind": "contrast", "picksUp": "a Circus, to fly"}},
            {"words": "So she trained at night.", "link": {"kind": "cause", "picksUp": "only men flew"}}]},
        {"id": "question", "animations": [{"words": "", "seconds": 1.5}, {"words": "Would you have jumped?"}]}]}


def _change(**change_dict) -> dict:
    """Give me the good project with its second scene's last line changed."""

    project = copy.deepcopy(PROJECT)
    project["scenes"][2]["animations"][1].update(change_dict)

    return project


def test_a_script_whose_lines_take_each_other_up_passes():
    refusal_list = studio_project_service.list_script_validation_refusals(PROJECT)
    harness.check("the validated script passes, its first line, silent strip and closing question with no link",
                  refusal_list == [], str(refusal_list))


def test_a_link_in_plain_arabic_matches_a_line_written_with_its_vowel_marks_defect():
    # Defect: an Arabic line written with vowel marks (the spoken text) was cut into single letters at every mark, so the
    # words a later line picks up, written plain, were never found in it and every link was refused. Fix: the vowel marks are
    # left out of both before the words are compared.
    project = copy.deepcopy(PROJECT)
    project["scenes"][1]["animations"] = [{"words": "تَقَعُ فِي شَمَالِ غَرْبِ الْكَامِيرُونْ."}]
    project["scenes"][2]["animations"][0] = {"words": "وَتَبْعُدُ عَنْهَا الْعَاصِمَةُ.",
                                             "link": {"kind": "goes_on", "picksUp": "في شمال غرب الكاميرون"}}
    project["scenes"][2]["animations"][1]["link"]["picksUp"] = "العاصمة"
    project["scenes"][2]["animations"][1]["words"] = "ثُمَّ كَانَتِ الْعَاصِمَةُ بَعِيدَةْ."
    refusal_list = studio_project_service.list_script_validation_refusals(project)
    harness.check("plain Arabic words are found in the line written with vowel marks", refusal_list == [], str(refusal_list))
    project["scenes"][2]["animations"][0]["link"]["picksUp"] = "في جنوب شرق الكاميرون"
    harness.check("words the line before never said are still refused",
                  len(studio_project_service.list_script_validation_refusals(project)) == 1,
                  str(studio_project_service.list_script_validation_refusals(project)))


def test_a_script_nobody_validated_is_refused_once_with_the_step_to_do_defect():
    # Defect: scripts of facts thrown one after another reached the voice in every who-is video, since nothing in the project
    # showed whether anybody had checked how the lines hold together.
    # Fix: the playbook sets `script_validated`, and the build refuses a project that does not hold the step's answers.
    project = copy.deepcopy(PROJECT)
    del project["thread"]
    for scene in project["scenes"]:
        for animation in scene["animations"]:
            animation.pop("link", None)
    refusal_list = studio_project_service.list_script_validation_refusals(project)
    harness.check("one refusal names the step", len(refusal_list) == 1 and "validate-script" in refusal_list[0], str(refusal_list))
    harness.check("a project the owner made in the studio, with no playbook, is free",
                  studio_project_service.list_script_validation_refusals({**project, "playbook": ""}) == [], "")
    sample_file = config.PLAYBOOK_ROOT / "studio" / "samples" / "who-is-sam-neill" / "project.json"
    sample = json.loads(sample_file.read_text(encoding="utf-8"))
    try:
        studio_project_service.check_project(sample)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's own project check refuses a real project without them", "validate-script" in refused_text,
                  refused_text[:500])


def test_a_link_that_is_only_a_time_or_quotes_words_nobody_said_is_refused():
    time_list = script_validation_service.list_refusals(_change(link={"kind": "later", "picksUp": "only men flew"}))
    harness.check("a time is no link", len(time_list) == 1 and "cause, question, contrast, goes_on" in time_list[0], str(time_list))
    invented_list = script_validation_service.list_refusals(_change(link={"kind": "cause", "picksUp": "men flew high"}))
    harness.check("words the line before does not say are refused, with that line",
                  len(invented_list) == 1 and "'But in that circus, only men flew.'" in invented_list[0], str(invented_list))
    empty_list = script_validation_service.list_refusals(_change(link={"kind": "cause", "picksUp": " "}))
    harness.check("an empty quote is refused", len(empty_list) == 1 and "picksUp" in empty_list[0], str(empty_list))


def test_a_first_line_of_a_scene_is_linked_to_the_last_line_of_the_scene_before():
    project = copy.deepcopy(PROJECT)
    del project["scenes"][2]["animations"][0]["link"]
    refusal_list = script_validation_service.list_refusals(project)
    harness.check("the change of scene needs its link", len(refusal_list) == 1
                  and "'Ann Lee joined a circus to fly.'" in refusal_list[0], str(refusal_list))


def test_a_scene_that_turns_nothing_and_a_missing_thread_are_refused():
    project = copy.deepcopy(PROJECT)
    del project["thread"], project["scenes"][2]["turn"]
    refusal_list = script_validation_service.list_refusals(project)
    harness.check("both are named", len(refusal_list) == 2 and "`thread`" in refusal_list[0] and "'life' has no `turn`" in refusal_list[1],
                  str(refusal_list))


def test_a_closing_line_that_is_no_question_needs_its_link():
    # a place video ends on a line that goes back to its opening, and that line is part of the story
    project = copy.deepcopy(PROJECT)
    project["scenes"][3]["animations"][1]["words"] = "She still flies there every night."
    refusal_list = script_validation_service.list_refusals(project)
    harness.check("its turn and its link are asked for", len(refusal_list) == 2 and all("'question'" in refusal for refusal in refusal_list),
                  str(refusal_list))
