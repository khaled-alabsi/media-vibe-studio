"""The facts of a video checked against its sources: every sentence the narrator says is given to the language model
with the source texts the owner pasted (an obituary, a Wikipedia article, the facts file), and the model names, for each
sentence, the words of the sources that say it. A sentence counts as supported only when those words really stand in
the sources: the studio checks the quote itself, so a model that invents a quote cannot pass a sentence."""

from __future__ import annotations

import json
import re

import maker_service
from studio_errors import StudioHostError, StudioRequestError

MAX_SOURCES_CHARS = 60_000                                # the sources sent to the model; a long obituary and an article fit
MIN_QUOTE_CHARS = 12                                      # a shorter quote ("he was born") proves nothing
SUPPORTED, NOT_FOUND = "supported", "not in the sources"
SYSTEM_PROMPT = ("You check the facts of a video's narration against its sources. For each numbered sentence, find the "
                 "words in the sources that state the same fact, and copy them exactly, letter for letter. A sentence that "
                 "states no fact (a question, a greeting, an opinion) gets the quote \"-\". A sentence whose fact the sources "
                 "do not state, or state differently, gets an empty quote and a note saying what differs. Answer with JSON "
                 "only: {\"sentences\": [{\"number\": 1, \"quote\": \"...\", \"note\": \"...\"}]}.")
NO_FACT_QUOTE = "-"


def _normalise(text: str) -> str:
    """Give me the text in small letters with every run of spaces, quotes and dashes made one form, for the quote search."""

    text = text.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = re.sub(r"[–—]", "-", text)

    return re.sub(r"\s+", " ", text).strip()


def _list_sentences(project: dict) -> list[dict]:
    """Give me every spoken sentence of the project, numbered, with its scene and animation."""

    sentence_list = []
    for scene_number, scene in enumerate(project.get("scenes") or [], start=1):
        for animation_number, animation in enumerate(scene.get("animations") or [], start=1):
            words = str(animation.get("words") or "").strip()
            if words:
                sentence_list.append({"number": len(sentence_list) + 1, "scene": scene_number,
                                      "animation": animation_number, "sentence": words})

    return sentence_list


def _judge_sentence(sentence: dict,
                    answer_dict: dict[int, dict],
                    sources: str) -> dict:
    """Give me the sentence with its status: supported only when its quote stands in the sources."""

    answer = answer_dict.get(sentence["number"], {})
    quote = str(answer.get("quote") or "").strip()
    note = str(answer.get("note") or "").strip()
    if quote == NO_FACT_QUOTE:
        return {**sentence, "status": "no fact", "quote": "", "note": note}
    if len(quote) >= MIN_QUOTE_CHARS and _normalise(quote) in _normalise(sources):
        return {**sentence, "status": SUPPORTED, "quote": quote, "note": note}
    if quote:
        note = f"the model quoted words that are not in the sources: \"{quote[:160]}\". {note}".strip()

    return {**sentence, "status": NOT_FOUND, "quote": "", "note": note or "the sources do not say it"}


def check_facts(settings: maker_service.MakerSettings,
                project: dict,
                sources: str) -> dict:
    """Give me each spoken sentence of the project with whether the sources say it, the quote that does, and a note."""

    if not sources.strip():
        raise StudioRequestError("Paste the sources first: the articles and facts the video's words come from.")
    if not settings.language_url:
        raise StudioHostError("No language model host is set. Ask whoever runs the studio to connect one (the setting MVS_LM_URL).")
    sentence_list = _list_sentences(project=project)
    if not sentence_list:
        raise StudioRequestError("The project has no spoken words yet, so there is nothing to check.")
    numbered = "\n".join(f"{sentence['number']}. {sentence['sentence']}" for sentence in sentence_list)
    prompt = f"SOURCES:\n{sources[:MAX_SOURCES_CHARS]}\n\nSENTENCES:\n{numbered}"
    body = {"model": settings.language_model, "temperature": 0, "max_tokens": 8000, "reasoning_effort": "none",
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]}
    answer = maker_service._post_json(url=f"{settings.language_url}/chat/completions", body=body, api_key=settings.language_key,
                                      timeout_s=settings.timeout_s, what="language model")
    try:
        answer_text = answer["choices"][0]["message"]["content"] or ""
        decoded = json.loads(answer_text[answer_text.index("{"):answer_text.rindex("}") + 1])
        answer_dict = {int(entry["number"]): entry for entry in decoded["sentences"]}
    except (KeyError, IndexError, TypeError, ValueError) as error:   # no JSON in the answer: the owner asks again
        raise StudioHostError("The language model did not answer with the list of sentences. Try again.") from error
    judged_list = [_judge_sentence(sentence=sentence, answer_dict=answer_dict, sources=sources) for sentence in sentence_list]

    return {"sentences": judged_list, "notFound": sum(1 for sentence in judged_list if sentence["status"] == NOT_FOUND)}
