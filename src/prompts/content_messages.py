"""Step 1 of a project made step by step: the messages of the author's one call, the topic, the owner's context, the
language and the length, and on a change the content as it stands with the owner's words about what to change."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

from models.attempt_request import AttemptRequest
from prompts import outline_messages
from prompts import system_prompt_builder

PHASE = "content"                                             # the `context_map.json` key of the author's instruction

CONTENT_HUMAN_MESSAGE = PromptTemplate.from_template("""\
Write the book of a video about: {topic}

- Language of the video: {language}.
- Length of the video: about {duration} seconds of narration, a wish and not a hard limit.
{context}{revision}""")
CONTEXT_BLOCK = "\nThe owner's context for this video, which is the truth for it:\n\n{context}\n"
REVISION_BLOCK = """
THE CONTENT AS IT STANDS
The owner read it and may have edited it; keep every part the change does not touch word for word.

{content}

THE OWNER'S CHANGE
{change}
"""
NO_CHANGE_WORDS = "No words: the owner edited the content above by hand. Keep the edits, and make the rest agree with them."

__all__ = ["build_content_messages", "PHASE"]


def build_content_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the author's call."""

    inputs = request.inputs
    context = CONTEXT_BLOCK.format(context=inputs["context"]) if inputs.get("context") else ""
    revision = ""
    if inputs.get("current_content"):
        revision = REVISION_BLOCK.format(content=inputs["current_content"],
                                         change=inputs.get("change") or NO_CHANGE_WORDS)
    human_text = CONTENT_HUMAN_MESSAGE.format(topic=inputs["topic"],
                                              language=outline_messages.LANGUAGE_NAMES[inputs["language"]],
                                              duration=f"{float(inputs['duration_s']):.0f}",
                                              context=context,
                                              revision=revision)
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": inputs["output_kind"]})

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
