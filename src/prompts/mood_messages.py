"""The mood director's call: the voice personality's text, the moods it may give, and every line that has no mood set by hand."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models.attempt_request import AttemptRequest
from prompts import system_prompt_builder
from services import voice_personality_service
from utils import mood_tag_utils

PHASE = "mood"                                                # the `context_map.json` key of the mood director's instruction

__all__ = ["build_mood_messages", "PHASE"]


def build_mood_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message, and a human message with the personality, the moods the voice speaks and the lines to give a mood."""

    inputs = request.inputs
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": inputs.get("output_kind") or "video"})
    personality_text = voice_personality_service.build_worker_text(personality=inputs["personality"])
    line_text = "\n".join(f"{line['id']}: \"{line['text']}\"" for line in inputs["lines"])
    human_text = (f"{personality_text}\n\nThe moods you may give: {', '.join(mood_tag_utils.MOOD_NAME_LIST)}.\n\n"
                  f"Give each of these lines its kind and its mood, with the id before the colon unchanged:\n{line_text}")

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
