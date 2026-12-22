"""Phase 1: the messages of the planner's one call: the topic or document, the length, the language, the templates."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

import config
from models import output_kind
from models import request_sections
from models.attempt_request import AttemptRequest
from prompts import owner_request_messages
from prompts import retry_messages
from prompts import system_prompt_builder
from services import presenter_service
from validators import outline_validator

PHASE = "enumerate"                                           # the `context_map.json` key of the planner's instruction
LANGUAGE_NAMES = {"en": "English", "de": "German", "tr": "Turkish", "ar": "Arabic"}   # how the language is named to the model

OUTLINE_HUMAN_MESSAGE = PromptTemplate.from_template("""\
Plan this {product}.

{subject}

{length_line}
- Language of the {product}: {language}.
- visual_kind may be one of: {allowed}.
{presenter}
{document}{owner}
{previous_findings}""")
NO_PRESENTER = "- Presenter: none in this video; return `presenter` \"\"."
GIVEN_PRESENTER = ("- Presenter: `{face}`, named by the person who asked for the video; return `presenter` \"{face}\".")
PRESENTER_MENU = ("- Presenter: pick the face that fits this video and its audience, and return its name as "
                  "`presenter`. The narration is spoken in the voice of the face you pick:\n{faces}")
# What the planner is asked to plan, named by the run's kind.
PRODUCT_NAMES = {output_kind.VIDEO: "video", output_kind.SILENT: "video", output_kind.ANIMATION: "animation",
                 output_kind.IMAGE: "picture"}

__all__ = ["build_outline_messages", "render_document", "PHASE", "LANGUAGE_NAMES"]


def _render_length_line(run_input: dict) -> str:
    """How many scenes to plan and how long they last, by the run's kind: one scene for an animation or an image."""

    duration = float(run_input["durationSeconds"])
    kind = run_input["outputKind"]
    if kind == output_kind.IMAGE:
        return "- Plan exactly one scene, role body: it is the one picture. Its target_seconds is not read; give 0."
    if kind == output_kind.ANIMATION:
        return (f"- Length: {duration:.0f} seconds. Plan exactly one scene, role body, whose target_seconds is "
                f"{duration:.0f}.")

    # the video's first word comes after a silence the scenes do not hold: the scenes' seconds are the length without it
    lead_in_seconds = config.settings.narration.lead_in_s if kind in output_kind.VOICED_KINDS else 0.0
    scene_seconds = duration - lead_in_seconds
    if run_input.get("isDurationHard"):
        return (f"- Length: {duration:.0f} seconds. Plan {outline_validator.MIN_SCENES} to "
                f"{outline_validator.MAX_SCENES} scenes whose target_seconds add up to about {scene_seconds:.0f} "
                f"(the video's {lead_in_seconds:.0f} s of silence before the first word makes up the rest; within "
                f"{outline_validator.DURATION_TOLERANCE * 100:.0f}%).")

    return (f"- Length: about {duration:.0f} seconds, a wish and not a hard limit. Plan "
            f"{outline_validator.MIN_SCENES} to {outline_validator.MAX_SCENES} scenes whose target_seconds add up "
            f"to about {scene_seconds:.0f}, the {lead_in_seconds:.0f} s of silence before the first word making up the "
            f"rest; a little more or less is fine.")


def _render_presenter(run_input: dict) -> str:
    """The talking presenter's line: none, the face the request named, or the menu of faces the planner picks from."""

    presenter = run_input.get("presenter") or ""
    if not presenter:
        return NO_PRESENTER
    if run_input.get("isPresenterGiven"):
        return GIVEN_PRESENTER.format(face=presenter)
    face_lines = [f"  - {name}: {fits}" for name, fits in presenter_service.list_face_menu()]

    return PRESENTER_MENU.format(faces="\n".join(face_lines))


def render_document(run_input: dict) -> str:
    """Give me the document's paragraphs with their ids, as the planner and the scriptwriter read them; empty for a topic."""

    if not run_input.get("paragraphs"):
        return ""
    note = " (a digest: headings and first sentences)" if run_input.get("isDigest") else ""
    lines = [f"[{paragraph['id']}] {paragraph['text']}" for paragraph in run_input["paragraphs"]]

    return f"\nThe document{note}, paragraph by paragraph:\n\n" + "\n\n".join(lines) + "\n"


def build_outline_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the planner's call."""

    run_input = request.inputs["run_input"]
    if run_input.get("topic"):
        subject = f"Topic: {run_input['topic']}"
    else:
        subject = "Source: the document below. Teach what it says, and cite paragraph ids in source_refs."
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": run_input["outputKind"]})
    owner_text = owner_request_messages.render_owner_instructions(owner_request=run_input.get("request"),
                                                                  worker=request_sections.PLANNER_WORKER)
    human_text = OUTLINE_HUMAN_MESSAGE.format(product=PRODUCT_NAMES[run_input["outputKind"]], subject=subject,
                                              length_line=_render_length_line(run_input),
                                              language=LANGUAGE_NAMES[run_input["language"]],
                                              allowed=", ".join(request.inputs["allowed"]),
                                              presenter=_render_presenter(run_input),
                                              document=render_document(run_input),
                                              owner=owner_text,
                                              previous_findings=retry_messages.render_previous_findings(request))

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
