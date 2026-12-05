"""The mood director: with a voice personality chosen, a worker gives every spoken line of the script the mood that personality
says it in. A line whose mood the person set by hand (`moodByHand`) keeps it; a line the worker gave no usable mood gets the mood
its kind has in the personality, found by the line's words and its place in the video."""

from __future__ import annotations

import copy
import re

from models.attempt_request import AttemptRequest
from services import call_log_service
from services import chain_dispatch_service
from services import voice_personality_service
from utils import mood_tag_utils

MOOD_ROLE = "mood"                                            # the role whose model gives the moods
MOOD_KIND = "mood"                                            # the call's kind in the chain dispatch tables
BY_HAND_KEY = "moodByHand"                                  # a line's own key: the person chose its mood, nobody changes it

GREETING_WORDS = re.compile(r"\b(hi|hello|hey|welcome|greetings|good (morning|day|evening))\b", re.IGNORECASE)
GOODBYE_WORDS = re.compile(r"\b(thanks|thank you|bye|goodbye|see you|until next|that's all|stay tuned)\b", re.IGNORECASE)
GOOD_WORDS = re.compile(r"\b(pass\w*|best|won|wins?|great|success\w*|works|solved|perfect\w*|flawless\w*|delivered)\b",
                        re.IGNORECASE)
BAD_WORDS = re.compile(r"\b(crash\w*|fail\w*|wrong|errors?|broke\w*|worst|lost|refus\w*|stuck|bugs?|slowest)\b", re.IGNORECASE)
DIGIT = re.compile(r"\d")


def find_line_kind(text: str,
                   is_first: bool,
                   is_last: bool) -> str:
    """Give me the kind of line `text` is, from its words and its place in the video: `greeting` (the first line, with a
    greeting word), `goodbye` (the last, with a goodbye word), `question`, `goodResult`, `badResult`, `number` (it holds a digit),
    or else `fact`."""

    if is_first and GREETING_WORDS.search(text):
        return "greeting"
    if is_last and GOODBYE_WORDS.search(text):
        return "goodbye"
    if text.rstrip().endswith("?"):
        return "question"
    if GOOD_WORDS.search(text):
        return "goodResult"
    if BAD_WORDS.search(text):
        return "badResult"
    if DIGIT.search(text):
        return "number"

    return "fact"


def _list_lines(script: dict) -> list[dict]:
    """Give me every spoken line of the script as `{id, text, animation, is_by_hand, is_first, is_last}`: its id is the scene's
    id, a slash and the animation's number from 1."""

    placed_list = [(scene["id"], number, animation) for scene in script["scenes"]
                   for number, animation in enumerate(scene["animations"], start=1)]

    return [{"id": f"{scene_id}/{number}", "text": animation["text"], "animation": animation,
             "is_by_hand": bool(animation.get(BY_HAND_KEY)), "is_first": position == 0,
             "is_last": position == len(placed_list) - 1}
            for position, (scene_id, number, animation) in enumerate(placed_list)]


def choose_moods_by_rule(script: dict,
                         personality: str) -> dict:
    """Give me a copy of the script where each line not set by hand has the mood its kind has in the voice personality."""

    moods_script = copy.deepcopy(script)
    for line in _list_lines(moods_script):
        if line["is_by_hand"]:
            continue
        kind = find_line_kind(text=line["text"], is_first=line["is_first"], is_last=line["is_last"])
        line["animation"]["mood"] = voice_personality_service.find_mood_for_kind(personality=personality, kind=kind)

    return moods_script


def choose_project_moods_by_rule(scene_list: list[dict],
                                 personality: str) -> list[dict]:
    """Give me a copy of a studio project's scenes (each animation holds `words` and `mood`) where each animation not set by
    hand has the mood its kind has in the voice personality, found from its words without their mood tags; the Studio's fast
    preview speaks these. With no personality, or `custom`, the scenes come back as they are."""

    if not voice_personality_service.is_personality(name=personality):
        return scene_list
    script = {"scenes": [{"id": scene["id"], "animations": [
        {"text": mood_tag_utils.strip_mood_tags(text=animation.get("words") or ""), "mood": animation.get("mood") or "calm",
         BY_HAND_KEY: animation.get(BY_HAND_KEY)} for animation in scene["animations"]]} for scene in scene_list]}
    moods_script = choose_moods_by_rule(script=script, personality=personality)
    chosen_list = copy.deepcopy(scene_list)
    for scene, moods_scene in zip(chosen_list, moods_script["scenes"]):
        for animation, moods_animation in zip(scene["animations"], moods_scene["animations"]):
            animation["mood"] = moods_animation["mood"]

    return chosen_list


def build_request_inputs(script: dict,
                         personality: str) -> dict:
    """Give me what the mood director is shown: the personality and each line not set by hand, with its id."""

    line_list = [{"id": line["id"], "text": line["text"]} for line in _list_lines(script) if not line["is_by_hand"]]

    return {"personality": personality, "lines": line_list, "output_kind": "video"}


def _call_mood_director(ctx,
                        inputs: dict) -> dict[str, str]:
    """Give me the mood the director named for each line id; none when it gave no answer."""

    request = AttemptRequest(job_kind=MOOD_KIND, attempt=1, repository=ctx.repository, module=ctx.module, paths=ctx.paths,
                             ignore=ctx.ignore, inputs=inputs)
    result = chain_dispatch_service.invoke_chain(ctx.model, MOOD_ROLE, MOOD_KIND, chain_dispatch_service.build_messages(request))
    where = {"phase": "narrate", "slug": None, "attempt": 1, "kind": MOOD_KIND}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      mood director   no answer ({reason}); each line gets the mood of its kind")

        return {}

    return {entry["id"]: str(entry["mood"]).strip().lower() for entry in result.parsed["moods"]}


def choose_moods(ctx,
                 script: dict,
                 personality: str) -> dict:
    """Give me a copy of the script where each line not set by hand has the mood the voice personality says it in, as the mood
    director named it, and the mood of its kind in that personality when the director named none that exists. With no
    personality, or `custom`, nobody is asked and the script comes back as it is."""

    if not voice_personality_service.is_personality(name=personality):
        return script
    moods_script = choose_moods_by_rule(script=script, personality=personality)
    inputs = build_request_inputs(script=script, personality=personality)
    if not inputs["lines"]:
        return moods_script
    named_dict = _call_mood_director(ctx=ctx, inputs=inputs)
    given_count = 0
    for line in _list_lines(moods_script):
        if named_dict.get(line["id"]) in mood_tag_utils.MOOD_NAME_LIST and not line["is_by_hand"]:
            line["animation"]["mood"] = named_dict[line["id"]]
            given_count += 1
    ctx.log.info(f"  mood director: {given_count} of {len(inputs['lines'])} lines given a mood for {personality}, the rest by the "
                 f"mood of their kind")

    return moods_script
