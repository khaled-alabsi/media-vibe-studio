"""The fact critic's call: the video's title and audience, each scene's goal, and every animation by scene and number
with what the screen shows beside its words."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models.attempt_request import AttemptRequest
from prompts import system_prompt_builder

PHASE = "fact-check"                                          # the `context_map.json` key of the critic's instruction

__all__ = ["build_fact_check_messages", "PHASE"]


def build_fact_check_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the critic's call."""

    outline = request.inputs["outline"]
    goal_dict = {item["slug"]: item["goal"] for item in outline["items"]}
    # the critic reads each scene's context, so it can refuse a scene whose first words do not give it (constitution rule 43)
    context_dict = {item["slug"]: item.get("context") or "none given" for item in outline["items"]}
    refs_dict = {item["slug"]: item.get("sourceRefs") or [] for item in outline["items"]}
    paragraph_dict = request.inputs.get("paragraphs") or {}
    # an animation a character says names its speaker, and the language when the character speaks another than the video's
    speaker_label_dict = {character["id"]: f" (said by {character['name']}"
                                           + (f", in {character['language']}" if character.get("language") else "")
                                           + ")"
                          for character in request.inputs["script"].get("characters") or []}
    # the agenda scene is named as such, and its animations carry their mood, since the critic checks that the roadmap is
    # said with excitement
    agenda_slug_set = {item["slug"] for item in outline["items"] if item.get("role") == "agenda"}
    blocks = [f'Check the narration of the video "{outline["title"]}" for {outline.get("audience", "newcomers")}.']
    for scene in request.inputs["script"]["scenes"]:
        is_agenda_scene = scene["id"] in agenda_slug_set
        scene_label = " (the agenda scene)" if is_agenda_scene else ""
        lines = [f"\nScene {scene['id']}{scene_label}. Goal: {goal_dict.get(scene['id'], '')}. "
                 f"Context: {context_dict.get(scene['id'], 'none given')}"]
        for number, animation in enumerate(scene["animations"], start=1):
            mood_label = f" (mood {animation.get('mood') or 'calm'})" if is_agenda_scene else ""
            # the critic checks that each worked step is held before the next: a critic told to check the pauses
            # could not, since no animation showed its hold
            hold_s = float(animation.get("hold") or 0.0)
            hold_label = f" (then {hold_s:g} s of quiet)" if hold_s else ""
            lines.append(f"  {scene['id']} animation {number}{speaker_label_dict.get(animation.get('speaker') or '', '')}"
                         f"{mood_label}: \"{animation['text']}\"{hold_label}")
            # what the screen shows beside the words: the critic checks each sentence against it
            if animation.get("cue"):
                lines.append(f"    on screen: {animation['cue']}")
        sources = [f"    [{ref}] {paragraph_dict[ref]}" for ref in refs_dict.get(scene["id"], []) if ref in paragraph_dict]
        if sources:
            lines += ["  The document's paragraphs this scene is made from:", *sources]
        blocks.append("\n".join(lines))
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE,
                                                            item={"outputKind": request.inputs["output_kind"]})

    return [SystemMessage(content=system_text), HumanMessage(content="\n".join(blocks))]
