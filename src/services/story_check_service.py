"""The words of a video read as its viewer hears them, by the story critic (the worker `story-check` of
`context_map.json`, instruction `story_check.md`).

The critic says, for each sentence, what in the sentence before leads to it, then what in the whole video loses the
viewer (a flat welcome, no one to follow, a scene of numbers). Every sentence it finds nothing leading to is counted
here as a thrown fact, so the model never has to list it twice. This module builds the request and reads the answer;
its callers (the Studio, `mvs check-story`) send the request to the language host their own settings name."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from models.story_check_errors import StoryCheckAnswerError, StoryCheckInputError
from prompts import system_prompt_builder
from utils import json_store_utils

WORKER = "story-check"                                    # the worker's name in context_map.json
RECORD_FILE = "story-check.json"                          # beside a Studio project's project.json: which words the story check read, and its major faults
NO_LINK = "nothing"                                       # the `ledBy` of a sentence nothing before leads to
THROWN_FACT = "thrown_fact"                               # the kind of fault a sentence with no link is
ALWAYS_MAJOR_KINDS = {"flat_opening", "no_thread", "list_scene", "unclear_sentence", "no_work"}   # story_check.md: "always `major`"; a model marked a list scene minor
ISSUE_KINDS = ALWAYS_MAJOR_KINDS | {"no_pull", "other"}   # the kinds of a whole-video fault; a local model wrote them as link rows
UNCLEAR_SENTENCE = "unclear_sentence"                     # the kind of fault a sentence a listener cannot picture is
POINTING_BACK_PATTERN = re.compile(r"\bat the (?:very )?(?:start|beginning)\b(?! of\b)|\b(?:you|we) (?:saw|heard)\b",
                                   flags=re.IGNORECASE)   # words that point back at an earlier part and name none; "at the start of the war" names one
POINTED_AT_WORDS = ("this video", "the video", "this film")   # a sentence with one of these says what its words point back at
SENTENCE_END_PATTERN = re.compile(r"(?<=[.!?])\s+")       # where one sentence of an animation's words ends and the next begins
MAX_ANSWER_TOKENS = 12_000                               # the critic test's Gemma run wrote 2,485 tokens for 114 sentences
ANSWER_SHAPE = ("Answer with JSON only, in this shape: {\"links\": [[1, 2, \"...\", \"cause\", \"\"], "
                "[1, 3, \"...\", \"nothing\", \"...\"]], "
                "\"issues\": [{\"scene\": 1, \"animation\": 0, \"kind\": \"...\", \"severity\": "
                "\"major\", \"detail\": \"...\", \"fix\": \"...\"}], \"viewer\": \"...\"}.")


ANSWER_SCHEMA = {                                         # the host holds the answer to this shape, so no bracket goes missing
    "type": "object",
    "properties": {
        "links": {"type": "array", "items": {"type": "array", "minItems": 5, "maxItems": 5,
                                             "prefixItems": [{"type": "integer"}, {"type": "integer"}, {"type": "string"},
                                                             {"enum": ["question", "cause", "goes_on", "contrast", NO_LINK]},
                                                             {"type": "string"}]}},
        "issues": {"type": "array", "items": {"type": "object",
                                              "properties": {"scene": {"type": "integer"}, "animation": {"type": "integer"},
                                                             "kind": {"enum": sorted(ISSUE_KINDS)},
                                                             "severity": {"enum": ["major", "minor"]},
                                                             "detail": {"type": "string"}, "fix": {"type": "string"}},
                                              "required": ["scene", "animation", "kind", "severity", "detail", "fix"]}},
        "viewer": {"type": "string"},
    },
    "required": ["links", "issues", "viewer"],
}


def _list_scene_text(scene_list: list[dict]) -> str:
    """Give me the words as the critic reads them: each scene's title, then its numbered animations."""

    line_list = []
    for scene_number, scene in enumerate(scene_list, start=1):
        line_list.append(f"Scene {scene_number}: {scene.get('title') or ''}".rstrip())
        for animation_number, words in enumerate(scene.get("words") or [], start=1):
            if str(words).strip():
                line_list.append(f"  {animation_number}. {str(words).strip()}")
        line_list.append("")

    return "\n".join(line_list).strip()


def _find_first_spoken(scene_list: list[dict]) -> tuple[int, int] | None:
    """Give me the scene and animation numbers of the video's first spoken sentence, which nothing comes before."""

    for scene_number, scene in enumerate(scene_list, start=1):
        for animation_number, words in enumerate(scene.get("words") or [], start=1):
            if str(words).strip():
                return scene_number, animation_number

    return None


def _build_thrown_facts(link_list: list[dict],
                        scene_list: list[dict]) -> list[dict]:
    """Give me one major fault for every sentence the critic found nothing before leading to, the video's first spoken
    sentence excepted: a video whose opening scene has no words got its first sentence counted as thrown."""

    first_spoken = _find_first_spoken(scene_list=scene_list)
    fault_list = []
    for link in link_list:
        if (link.get("scene"), link.get("animation")) == first_spoken:
            continue
        if str(link.get("ledBy") or "").strip().lower().strip("`. ") == NO_LINK:
            fault_list.append({"scene": link.get("scene"), "animation": link.get("animation"), "kind": THROWN_FACT,
                               "severity": "major",
                               "detail": f"Nothing in the sentence before leads to this one; before it: {link['leads'].strip()}.",
                               "fix": link["fix"].strip()})

    return fault_list


def list_pointing_back_faults(scene_list: list[dict]) -> list[dict]:
    """Give me one major fault for every sentence whose words point back at an earlier part ("at the start", "you saw")
    and do not say at what; each scene is {"title", "words": [...]}. The program searches these itself, since a model
    given such a sentence under an instruction that asked for it named none."""

    fault_list = []
    for scene_number, scene in enumerate(scene_list, start=1):
        for animation_number, words in enumerate(scene.get("words") or [], start=1):
            for sentence in SENTENCE_END_PATTERN.split(str(words)):
                found = POINTING_BACK_PATTERN.search(sentence)
                if found is None or any(pointed_at in sentence.lower() for pointed_at in POINTED_AT_WORDS):
                    continue
                fault_list.append({"scene": scene_number, "animation": animation_number, "kind": UNCLEAR_SENTENCE,
                                   "severity": "major",
                                   "detail": f"{sentence.strip()!r} points back with {found.group(0)!r} and does not say at "
                                             "what: a listener asks which start, or where they saw it.",
                                   "fix": f"Say what the words point at, such as \"{found.group(0)} of this video\"."})
                break                                     # one fault for an animation, however many of its sentences point back

    return fault_list


def build_request_body(scene_list: list[dict],
                       model: str) -> dict:
    """Give me the chat request that asks `model` to read the scenes' words as a viewer; each scene is {"title", "words": [...]}."""

    scene_text = _list_scene_text(scene_list=scene_list)
    if not any(line.startswith("  ") for line in scene_text.splitlines()):   # titles alone are no words to read
        raise StoryCheckInputError("The video has no spoken words yet, so there is nothing to read.")
    user_text = f"These are the narration words of the video, scene by scene, as the narrator says them.\n\n{scene_text}\n\n{ANSWER_SHAPE}"

    return {"model": model, "temperature": 0, "max_tokens": MAX_ANSWER_TOKENS, "reasoning_effort": "none",
            "chat_template_kwargs": {"enable_thinking": False},
            "response_format": {"type": "json_schema", "json_schema": {"name": "story_check", "schema": ANSWER_SCHEMA}},
            "messages": [{"role": "system", "content": system_prompt_builder.build_system_prompt(phase=WORKER)},
                         {"role": "user", "content": user_text}]}


def read_result(answer_text: str,
                scene_list: list[dict]) -> dict:
    """Give me the critic's reading of `scene_list`'s words: its links, every fault with the thrown facts first, their
    count and the viewer's words. The sentences the program itself finds pointing back at nothing are among the faults."""

    try:
        decoded = json.loads(answer_text[answer_text.index("{"):answer_text.rindex("}") + 1])
    except ValueError as error:                           # no JSON object in the answer: the caller asks again
        raise StoryCheckAnswerError("The language model did not answer with its reading of the words. Try again.") from error
    if not isinstance(decoded, dict):
        raise StoryCheckAnswerError("The language model did not answer with its reading of the words. Try again.")
    row_list = [{"scene": row[0], "animation": row[1], "leads": str(row[2]), "ledBy": str(row[3]),
                 "fix": str(row[4]) if len(row) > 4 else ""}
                for row in decoded.get("links") or [] if isinstance(row, list) and len(row) >= 4]
    link_list = [row for row in row_list if row["leads"].strip() not in ISSUE_KINDS]
    issue_list = [issue for issue in decoded.get("issues") or [] if isinstance(issue, dict)]
    issue_list += [{"scene": row["scene"], "animation": row["animation"], "kind": row["leads"].strip(), "severity": "minor",
                    "detail": "", "fix": row["fix"]}
                   for row in row_list if row["leads"].strip() in ISSUE_KINDS]   # a fault written as a link row
    for issue in issue_list:
        if issue.get("kind") in ALWAYS_MAJOR_KINDS:
            issue["severity"] = "major"
    named_set = {(issue.get("scene"), issue.get("animation")) for issue in issue_list if issue.get("kind") == UNCLEAR_SENTENCE}
    issue_list += [fault for fault in list_pointing_back_faults(scene_list=scene_list)
                   if (fault["scene"], fault["animation"]) not in named_set]
    thrown_fact_list = _build_thrown_facts(link_list=link_list, scene_list=scene_list)

    return {"links": link_list, "issues": thrown_fact_list + issue_list, "thrownFacts": len(thrown_fact_list),
            "viewer": str(decoded.get("viewer") or "").strip()}


def list_project_scenes(project: dict) -> list[dict]:
    """Give me a Studio project's scenes as the story check reads them: {"title", "words": [...]}, one word line per animation."""

    return [{"title": scene.get("title") or scene.get("id") or "",
             "words": [str(animation.get("words") or "") for animation in scene.get("animations") or []]}
            for scene in project.get("scenes") or []]


def find_words_fingerprint(scene_list: list[dict]) -> str:
    """Give me one mark of the video's spoken words in their order, which changes when any word does."""

    word_lists = [list(scene["words"]) for scene in scene_list]

    return hashlib.sha256(json.dumps(word_lists, ensure_ascii=False).encode("utf-8")).hexdigest()


def write_record(project_dir: Path,
                 result: dict,
                 scene_list: list[dict]) -> dict:
    """Keep beside a Studio project which words the story check read, how many sentences it found nothing leading to,
    and how many major faults in all, for the build that refuses words it has not passed."""

    major_count = sum(1 for issue in result["issues"] if issue.get("severity") == "major")
    record = {"words": find_words_fingerprint(scene_list=scene_list), "thrownFacts": result["thrownFacts"],
              "majorFaults": major_count, "checkedAt": json_store_utils.format_utc_now()}
    json_store_utils.write_json(path=project_dir / RECORD_FILE, payload=record)

    return record
