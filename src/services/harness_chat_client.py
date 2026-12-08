"""A chat model answered by an agent outside d2v (a harness such as Claude Code) instead of a model host.

It writes the call's messages to `request.md` (a still sent with a review becomes an image file beside it), says so on
the console, and waits for the agent's answer on a pipe. The answer comes back as the reply's text, so it is parsed and
checked exactly as a model's would be.
"""

from __future__ import annotations

import base64
import logging
import re
from pathlib import Path
from typing import Any, Callable

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import config
from services import harness_pipe_service

REQUEST_FILE = "request.md"                                   # the one request waiting for the agent
DATA_URL = re.compile(r"^data:image/(?P<kind>[a-z+]+);base64,")  # a still is PNG, a place's picture JPEG
IMAGE_SUFFIXES = {"jpeg": ".jpg", "svg+xml": ".svg"}          # an image kind whose file ending is not its name
WORKER_MARKERS = {                                            # the sentence each worker's instruction opens with -> worker
    "You write the book a short educational video is made from": "author",
    "You plan a short narrated educational video": "planner",
    "You write the narration of a short educational video": "scriptwriter",
    "You check the narration of a short educational video": "fact critic",
    "You find richer ideas for a short educational video": "creative",
    "You plan the pictures of a whole narrated educational video": "director",
    "You cast the pictures of a short educational video": "casting",
    "You design the picture of ONE scene": "scene designer",
    "You repair the picture of ONE scene": "enhancer",
    "You check the pictures of one scene": "reviewer",
    "You watch the cuts of a finished narrated educational video": "final critic",
    "You write what an image model is told to draw": "picture writer",
    "You judge the description an image model will draw": "picture critic",
    "You give the lines of a short video the moods their voice says them in": "mood director",
}
UNKNOWN_WORKER = "worker"                                     # an instruction no marker names
WHOLE_VIDEO_WORKERS = {"author", "planner", "scriptwriter", "fact critic", "creative", "director",  # no one scene to name
                       "final critic", "mood director"}
SCENE_ID = re.compile(r"\b(s\d{2}-[a-z0-9-]+)")              # the first scene id the message names
# the picture critic is shown the whole video before its picture, so its first scene id was always the video's first
# scene ("picture critic s01-intro" for a background of scene 3); the line naming the picture's own scene wins
OWN_SCENE = re.compile(r"belongs to scene (s\d{2}-[a-z0-9-]+)")

__all__ = ["HarnessChatModel", "REQUEST_FILE", "WORKER_MARKERS", "name_worker"]


def name_worker(messages: list[BaseMessage]) -> str:
    """Which worker the call asks for, and its scene when the message names one: `reviewer s03-clean`."""

    system_text = " ".join(str(message.content) for message in messages if isinstance(message, SystemMessage))
    worker = next((name for marker, name in WORKER_MARKERS.items() if marker in system_text), UNKNOWN_WORKER)
    human_text = " ".join(_read_text(message) for message in messages if not isinstance(message, SystemMessage))
    scene = OWN_SCENE.search(human_text) or SCENE_ID.search(human_text)

    return f"{worker} {scene.group(1)}" if scene and worker not in WHOLE_VIDEO_WORKERS else worker


def _read_text(message: BaseMessage) -> str:
    if isinstance(message.content, str):
        return message.content

    return " ".join(part if isinstance(part, str) else str(part.get("text", "")) for part in message.content)


def _render_part(part: Any,
                 request_dir: Path,
                 image_paths: list[Path]) -> str:
    """One piece of a message as the agent reads it: its text, or the path of the image file it was."""

    if isinstance(part, str):
        return part
    if part.get("type") == "image_url":
        url = part["image_url"]["url"]
        header = DATA_URL.match(url)
        kind = header["kind"] if header else "png"
        suffix = IMAGE_SUFFIXES.get(kind, f".{kind}")
        image_path = request_dir / f"image-{len(image_paths) + 1:02d}{suffix}"
        image_path.write_bytes(base64.b64decode(url[header.end():] if header else url))
        image_paths.append(image_path)
        return f"[image: {image_path}]"

    return str(part.get("text", ""))


def _render_request(messages: list[BaseMessage],
                    request_dir: Path) -> str:
    """The whole call as one Markdown file: the instruction first, then the message, each under its own heading."""

    for old_image in request_dir.glob("image-*.*"):
        old_image.unlink()
    image_paths: list[Path] = []
    blocks = []
    for message in messages:
        heading = "# Instruction" if isinstance(message, SystemMessage) else "# Message"
        parts = message.content if isinstance(message.content, list) else [message.content]
        blocks.append(heading + "\n\n" + "\n\n".join(_render_part(part, request_dir, image_paths) for part in parts))

    return "\n\n".join(blocks) + "\n"


class HarnessChatModel(BaseChatModel):
    """Answers each call with the text the harness sends back for it."""

    request_dir: Path                                         # where `request.md`, its images and the pipe live
    deadline_s: float                                         # how long one request waits for its answer
    notify: Callable[[Path], None] | None = None              # called with the request's path once the run waits

    def bind_tools(self,
                   tools: Any,
                   **kwargs: Any) -> "HarnessChatModel":
        return self

    def _generate(self,
                  messages: list[BaseMessage],
                  stop: list[str] | None = None,
                  run_manager: CallbackManagerForLLMRun | None = None,
                  **kwargs: Any) -> ChatResult:
        self.request_dir.mkdir(parents=True, exist_ok=True)
        request_path = self.request_dir / REQUEST_FILE
        worker = name_worker(messages)
        request_path.write_text(f"Worker: {worker}\n\n" + _render_request(messages, self.request_dir), encoding="utf-8")
        answer_text = harness_pipe_service.wait_for_answer(
            pipe_path=harness_pipe_service.build_pipe_path(self.request_dir), deadline_s=self.deadline_s,
            request_path=request_path, on_waiting=lambda: self._report_waiting(request_path, worker))

        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=answer_text))])

    def _report_waiting(self,
                        request_path: Path,
                        worker: str) -> None:
        """Say on the console and on the notice pipe which worker the run waits for, then tell `notify`, once the pipe
        can take the answer."""

        logging.getLogger(config.PLAYBOOK_NAME).info(
            f"      harness   {worker}: waiting for the answer to {request_path}: `mvs answer --file <answer.json>`")
        harness_pipe_service.send_notice(self.request_dir, f"waiting: {worker} · request: {request_path}")
        if self.notify is not None:
            self.notify(request_path)

    @property
    def _llm_type(self) -> str:
        return "harness"
