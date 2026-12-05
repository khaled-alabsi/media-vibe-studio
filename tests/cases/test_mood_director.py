"""The mood director: with a voice personality chosen, a worker gives every line of the script the mood that personality says it
in (the AI part of the personality menu); a line whose mood the person set by hand keeps it, and with no answer from the worker
each line gets the mood its kind has in the personality. No model is loaded here."""

from __future__ import annotations

import ast
import json
import logging
import tempfile
import types
from pathlib import Path

from support import fakes
from support import harness

import config
from graph.nodes import narrate_node
from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from prompts import mood_messages
from prompts import system_prompt_builder
from schemas import mood_record
from services import chain_dispatch_service
from services import mood_director_service
from services import run_paths_service
from services import voice_personality_service
from services.ignore_list_service import IgnoreList

SCRIPT = {"schemaVersion": 1, "characters": [],
          "scenes": [{"id": "s01-start", "animations": [
              {"text": "Hi, I'm Wren, and today we test three games.", "mood": "calm", "speaker": "narrator"},
              {"text": "Which game is the fastest?", "mood": "calm", "speaker": "narrator"}]},
              {"id": "s02-end", "animations": [
                  {"text": "All 12 tests passed, the best result yet.", "mood": "calm", "speaker": "narrator"},
                  {"text": "It sat at 61.4 frames per second.", "mood": "sad", "speaker": "narrator", "moodByHand": True},
                  {"text": "Thanks for watching, see you next time.", "mood": "calm", "speaker": "narrator"}]}]}


def _copy_script() -> dict:
    return json.loads(json.dumps(SCRIPT))


def _build_context(model) -> types.SimpleNamespace:
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    run_paths_service.ensure_run_paths(paths)

    return types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("mood-test"), repository=root,
                                 module="m", paths=paths, ignore=IgnoreList())


def _read_moods(script: dict) -> list[str]:
    return [animation["mood"] for scene in script["scenes"] for animation in scene["animations"]]


def test_each_kind_of_line_is_found_by_its_words_and_its_place_in_the_video():
    cases = [("Hi, I'm Wren, and today we test three games.", True, False, "greeting"),
             ("Thanks for watching, see you next time.", False, True, "goodbye"),
             ("Which game is the fastest?", False, False, "question"),
             ("All 12 tests passed, the best result yet.", False, False, "goodResult"),
             ("The third game crashed on the first level.", False, False, "badResult"),
             ("It sat at 61.4 frames per second.", False, False, "number"),
             ("The model has three layers.", False, False, "fact"),
             ("What a night!", False, False, "fact"),
             ("Hello is the first word of the greeting test.", False, False, "fact")]
    for text, is_first, is_last, kind in cases:
        found = mood_director_service.find_line_kind(text=text, is_first=is_first, is_last=is_last)
        harness.check(f"{text!r} is {kind}", found == kind, found)


def test_a_studio_projects_scenes_get_their_moods_by_rule_from_their_words_and_the_projects_scenes_are_not_changed():
    scene_list = [{"id": "s1", "animations": [{"words": "[calm]Hi and welcome.", "mood": "calm"},
                                              {"words": "Which game is the fastest?", "mood": "calm"}]},
                  {"id": "s2", "animations": [{"words": "I chose this one.", "mood": "sad", "moodByHand": True},
                                              {"words": "Thanks for watching, see you next time.", "mood": "calm"}]}]
    chosen = mood_director_service.choose_project_moods_by_rule(scene_list=scene_list, personality="wren")
    by_kind = voice_personality_service.load_personality(name="wren").mood_by_kind.model_dump(by_alias=True)
    mood_list = [animation["mood"] for scene in chosen for animation in scene["animations"]]
    harness.check("the greeting, the question and the goodbye get Wren's mood for them, the hand-set line stays sad",
                  mood_list == [by_kind["greeting"], by_kind["question"], "sad", by_kind["goodbye"]], str(mood_list))
    harness.check("the scenes the page holds are left as they were", scene_list[0]["animations"][0]["mood"] == "calm"
                  and "mood" in scene_list[1]["animations"][0], str(scene_list))
    harness.check("with no personality or Custom the scenes come back as they are",
                  mood_director_service.choose_project_moods_by_rule(scene_list=scene_list, personality="custom") == scene_list)


def test_without_an_answer_each_line_gets_the_mood_its_kind_has_in_the_personality_and_a_hand_set_mood_stays():
    script = mood_director_service.choose_moods_by_rule(script=_copy_script(), personality="wren")
    wren = voice_personality_service.load_personality(name="wren")
    by_kind = wren.mood_by_kind.model_dump(by_alias=True)
    expected = [by_kind["greeting"], by_kind["question"], by_kind["goodResult"], "sad", by_kind["goodbye"]]
    harness.check("the first line is Wren's greeting mood, the last her goodbye mood, the hand-set line stays sad",
                  _read_moods(script) == expected, f"{_read_moods(script)} {expected}")


def test_blitz_opens_and_closes_loud_and_says_a_good_result_surprised_and_a_bad_one_unsure():
    script = mood_director_service.choose_moods_by_rule(script=_copy_script(), personality="blitz")
    harness.check("the greeting, the question, the good result and the goodbye are excited, excited, surprised, excited; "
                  "the hand-set line stays sad", _read_moods(script) == ["excited", "excited", "surprised", "sad", "excited"],
                  str(_read_moods(script)))
    bad = {"id": "s", "animations": [{"text": "The third game crashed on the first level.", "mood": "calm"}]}
    bad_script = mood_director_service.choose_moods_by_rule(script={"scenes": [bad]}, personality="blitz")
    harness.check("a bad result is unsure, as with Wren", _read_moods(bad_script) == ["unsure"], str(_read_moods(bad_script)))
    blitz = voice_personality_service.load_personality(name="blitz")
    wren = voice_personality_service.load_personality(name="wren")
    # Chatterbox drops and changes words past about 1.3 (measured: lines at 1.7 and 1.9 read back as
    # "First they build SOC" for "First it built Sock Panic"), so his loud moods stay at or under 1.35.
    loud = [blitz.chatterbox[mood].exaggeration for mood in ("excited", "surprised", "happy", "angry")]
    harness.check("his excited is his loudest mood but stays at or under 1.35, where the words stay whole, "
                  "and his unsure is as quiet as Wren's",
                  blitz.chatterbox["excited"].exaggeration == max(loud) <= 1.35
                  and blitz.chatterbox["excited"].exaggeration > blitz.chatterbox["calm"].exaggeration
                  and blitz.chatterbox["unsure"].exaggeration == wren.chatterbox["unsure"].exaggeration,
                  f"{blitz.chatterbox['excited']} {loud}")


def test_the_director_gives_each_line_the_mood_it_answers_and_one_call_covers_the_whole_script():
    answer = {"moods": [{"id": "s01-start/1", "kind": "greeting", "mood": "warm"},
                        {"id": "s01-start/2", "kind": "question", "mood": "curious"},
                        {"id": "s02-end/1", "kind": "goodResult", "mood": "surprised"},
                        {"id": "s02-end/3", "kind": "goodbye", "mood": "warm"}]}
    model = fakes.scripted(fakes.says(json.dumps(answer)))
    ctx = _build_context(model=model)
    script = mood_director_service.choose_moods(ctx=ctx, script=_copy_script(), personality="wren")
    harness.check("each line has the mood the director answered, the hand-set one is still sad",
                  _read_moods(script) == ["warm", "curious", "surprised", "sad", "warm"], str(_read_moods(script)))
    harness.check("one call for the whole script", model.call_count == 1, str(model.call_count))


def test_a_line_the_director_did_not_name_gets_its_kinds_mood_and_a_mood_that_is_not_one_is_ignored():
    answer = {"moods": [{"id": "s01-start/1", "kind": "greeting", "mood": "warm"},
                        {"id": "s01-start/2", "kind": "question", "mood": "furious"}]}
    ctx = _build_context(model=fakes.scripted(fakes.says(json.dumps(answer))))
    script = mood_director_service.choose_moods(ctx=ctx, script=_copy_script(), personality="wren")
    by_kind = voice_personality_service.load_personality(name="wren").mood_by_kind.model_dump(by_alias=True)
    moods = _read_moods(script)
    harness.check("the named line has the answered mood", moods[0] == "warm", str(moods))
    harness.check("the line with a mood that does not exist gets its kind's mood", moods[1] == by_kind["question"], str(moods))
    harness.check("the lines never named get their kind's mood, the hand-set line stays sad",
                  moods[2:] == [by_kind["goodResult"], "sad", by_kind["goodbye"]], str(moods))


def test_a_director_that_gives_no_answer_leaves_the_moods_by_rule_and_the_run_goes_on():
    ctx = _build_context(model=fakes.scripted(fakes.says("I cannot do that.")))
    script = mood_director_service.choose_moods(ctx=ctx, script=_copy_script(), personality="wren")
    expected = _read_moods(mood_director_service.choose_moods_by_rule(script=_copy_script(), personality="wren"))
    harness.check("the moods are the ones by rule", _read_moods(script) == expected, f"{_read_moods(script)} {expected}")


def test_with_no_personality_or_custom_nobody_is_asked_and_no_mood_changes():
    for personality in ["", "custom"]:
        model = fakes.scripted()
        script = mood_director_service.choose_moods(ctx=_build_context(model=model), script=_copy_script(), personality=personality)
        harness.check(f"personality {personality!r}: no call", model.call_count == 0, str(model.call_count))
        harness.check(f"personality {personality!r}: the moods are as the script has them",
                      _read_moods(script) == _read_moods(SCRIPT), str(_read_moods(script)))


def test_the_director_is_asked_for_every_line_but_the_ones_set_by_hand():
    ctx = _build_context(model=fakes.scripted())
    request = AttemptRequest(job_kind="mood", attempt=1, repository=ctx.repository, module="m", paths=ctx.paths, ignore=IgnoreList(),
                             inputs=mood_director_service.build_request_inputs(script=_copy_script(), personality="wren"))
    messages = chain_dispatch_service.build_messages(request)
    text = "\n".join(str(message.content) for message in messages)
    harness.check("the request names the personality's rules", "Wren" in text and "Her rules" in text, text[:300])
    harness.check("every line not set by hand is in the request with its id",
                  all(f"s0{scene}-" in text for scene in (1, 2)) and "s01-start/1" in text and "s02-end/3" in text, text[-900:])
    harness.check("the line set by hand is not in the request", "61.4 frames" not in text, text[-900:])
    harness.check("the moods the director may give are listed", all(mood in text for mood in
                                                                    ["calm", "happy", "surprised", "unsure"]), text[:400])


def test_the_narration_phase_asks_the_mood_director_before_it_speaks_and_hands_the_personality_on():
    tree = ast.parse(Path(narrate_node.__file__).read_text(encoding="utf-8"))
    call_dict: dict[str, ast.Call] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            call_dict[node.func.attr] = node
    harness.check("the phase calls the mood director and the narration", {"choose_moods", "narrate_script"} <= set(call_dict),
                  str(sorted(call_dict)))
    harness.check("the mood director is asked before the narration speaks",
                  call_dict["choose_moods"].lineno < call_dict["narrate_script"].lineno)
    harness.check("the narration is told the personality",
                  "personality" in {keyword.arg for keyword in call_dict["narrate_script"].keywords})


def test_the_mood_worker_ships_in_every_table_a_worker_needs_a_row_in():
    harness.check("a message builder for the kind", chain_dispatch_service.MESSAGE_BUILDERS.get("mood")
                  is mood_messages.build_mood_messages)
    harness.check("an answer structure for the kind", chain_dispatch_service.SCHEMAS.get("mood") is mood_record.MoodRecord)
    harness.check("the kind is called inside another step", "mood" in chain_dispatch_service.SUB_CALL_KINDS)
    harness.check("the role exists", "mood" in config.ROLES, str(config.ROLES))
    prompt = system_prompt_builder.build_system_prompt(phase="mood", item={"outputKind": "video"})
    harness.check("the instruction says what the worker decides", "mood" in prompt and "kind of line" in prompt, prompt[:300])
