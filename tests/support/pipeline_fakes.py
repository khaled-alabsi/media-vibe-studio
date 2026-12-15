"""A fake chat model that answers each kind of call the pipeline makes, chosen by the instruction it was sent."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

ANSWERS_FILE = Path(__file__).resolve().parent.parent / "fixtures" / "rehearsal" / "answers.json"
IMAGE_ANSWERS_FILE = ANSWERS_FILE.with_name("answers_image.json")   # one picture's answers
INSTRUCTION_MARKERS = {                                       # a sentence only that kind's instruction holds -> kind
    "You write the book a short educational video is made from": "content",
    "You plan a short narrated educational video": "outline",
    "You write the narration of a short educational video": "script",
    "You check the narration of a short educational video": "fact-check",
    "You judge the spoken words of a video as its viewer hears them": "story-check",
    "You find richer ideas for a short educational video": "creative",
    "You plan the pictures of a whole narrated educational video": "direct",
    "You cast the pictures of a short educational video": "casting",
    "You give the lines of a short video the moods their voice says them in": "mood",
    "You design the picture of ONE scene": "visualize",
    "You repair the picture of ONE scene": "enhance",
    "You check the pictures of one scene": "review",
    "You watch the cuts of a finished narrated educational video": "final-review",
    "You write what an image model is told to draw": "picture-prompt",
    "You judge the description an image model will draw": "picture-critique",
    "You look at the pictures of one scene of a finished video": "picture-read",
    "You judge the pictures of one scene of a finished video": "picture-check",
}
# the picture writer's, the critic's, the creative worker's and the author's answers when an answers file holds none: a
# description the critic accepts, no idea with its reason, and a short book about a coffee order
DEFAULT_ANSWERS = {"picture-prompt": {"description": "A plain test object seen from the front, whole and centred.",
                                      "note": ""},
                   "creative": {"proposals": [], "summary": "The video already shows each step of the order; nothing "
                                                            "would make it richer."},
                   "picture-critique": {"decision": "accept", "missing": [], "out_of_context": [],
                                        "reason": "it fits the video"},
                   "content": {"title": "From counter to cup", "audience": "café newcomers",
                               "story": "Mia orders a flat white at a busy counter and wonders how it reaches her.",
                               "people": [{"name": "Mia", "who": "a customer in a hurry"}],
                               "sections": [{"heading": "The order",
                                             "paragraphs": ["The cashier types the order into the till.",
                                                            "The till prints a ticket for the barista."]},
                                            {"heading": "The cup",
                                             "paragraphs": ["The barista pulls the shot and steams the milk."]}]}}
ANSWER_KEYS = {"direct": "direction", "enhance": "repair",    # kind -> its key in `answers.json`, where they differ
               "fact-check": "fact_check", "final-review": "final_review"}
SCENE_IN_REQUEST = re.compile(r"Design scene (s\d{2}-[a-z0-9-]+)")


def _find_kind(messages: list[BaseMessage]) -> str:
    system_text = str(messages[0].content)
    for marker, kind in INSTRUCTION_MARKERS.items():
        if marker in system_text:
            return kind

    raise AssertionError(f"the fake was sent an instruction it does not know: {system_text[:120]!r}")


def _read_text(message: BaseMessage) -> str:
    if isinstance(message.content, str):
        return message.content

    return " ".join(part.get("text", "") for part in message.content if isinstance(part, dict))


class PipelineChatModel(BaseChatModel):
    """Answers outline, script, scene and review calls from `answers.json`; the first answer for the scene named in
    `rejected_visual` names an id that does not exist, so the loop must reject it and ask again."""

    answers: dict = {}
    calls: list[dict] = []

    def bind_tools(self, tools: Any, **kwargs: Any) -> "PipelineChatModel":
        return self

    def _answer(self, kind: str, human_text: str) -> dict:
        if kind == "enhance":
            return self.answers["repair"][SCENE_IN_REQUEST.search(human_text).group(1)]
        if kind == "casting":                                 # one answer per casting call, in call order
            earlier = [call for call in self.calls if call["kind"] == "casting"]
            return self.answers["casting"][len(earlier) - 1]
        if kind == "final-review" and self.answers.get("final_review_rounds"):   # one answer per round, the last kept
            round_list = self.answers["final_review_rounds"]
            earlier = [call for call in self.calls if call["kind"] == "final-review"]
            return round_list[min(len(earlier) - 1, len(round_list) - 1)]
        if kind in DEFAULT_ANSWERS:
            return self.answers.get(kind.replace("-", "_"), DEFAULT_ANSWERS[kind])
        if kind != "visualize":
            return self.answers[ANSWER_KEYS.get(kind, kind)]
        slug = SCENE_IN_REQUEST.search(human_text).group(1)
        spec = copy.deepcopy(self.answers["visuals"][slug])
        earlier = [call for call in self.calls if call["kind"] == "visualize" and call["slug"] == slug]
        if slug == self.answers["rejected_visual"]["slug"] and len(earlier) == 1:
            spec["animations"][0]["events"][0]["targets"] = [self.answers["rejected_visual"]["unknown_target"]]

        return spec

    def _generate(self,
                  messages: list[BaseMessage],
                  stop: list[str] | None = None,
                  run_manager: CallbackManagerForLLMRun | None = None,
                  **kwargs: Any) -> ChatResult:
        kind = _find_kind(messages)
        human_text = _read_text(messages[-1])
        match = SCENE_IN_REQUEST.search(human_text)
        self.calls.append({"kind": kind, "slug": match.group(1) if match else "", "human": human_text})
        answer = self._answer(kind, human_text)

        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(answer)))])

    @property
    def _llm_type(self) -> str:
        return "pipeline-fake"


def build_pipeline_model(answers_file: Path = ANSWERS_FILE) -> PipelineChatModel:
    """A fresh fake per test, with its answers read from a fixture file: the narrated video's, unless one is named."""

    answers = json.loads(answers_file.read_text(encoding="utf-8"))

    return PipelineChatModel(answers=answers, calls=[])
