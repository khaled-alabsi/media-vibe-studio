"""The creative worker's call: the video's outline, every animation of the accepted script by scene and number, the
document's paragraphs, and the files and instructions the owner gave. Also how the proposals are written for the
scriptwriter's revision and for the director."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models import request_sections
from models.attempt_request import AttemptRequest
from prompts import outline_messages
from prompts import owner_request_messages
from prompts import system_prompt_builder

PHASE = "creative"                                            # the `context_map.json` key of the creative instruction
NO_FILES_LINE = "\nThe owner gave no picture, sound file or video clip with this video.\n"

__all__ = ["build_creative_messages", "render_proposals", "PHASE"]


def _render_scene(item: dict,
                  scene: dict) -> str:
    """One scene: its goal and the paragraphs it draws on, then each animation by scene and number with its cue."""

    sources = f"\n  Draws on {', '.join(item['sourceRefs'])}." if item.get("sourceRefs") else ""
    lines = [f"\nScene {scene['id']} ({item['role']}; template suggested: {item['kind']}). Goal: {item['goal']}{sources}"]
    for number, animation in enumerate(scene["animations"], start=1):
        speaker = animation.get("speaker") or "narrator"
        said_by = "" if speaker == "narrator" else f" (said by {speaker})"
        recording = f" (the real voice {animation['recording']})" if animation.get("recording") else ""
        lines.append(f"  {scene['id']} animation {number}{said_by}{recording}: \"{animation['text']}\"")
        lines.append(f"      cue: {animation['cue']}")

    return "\n".join(lines)


def render_proposals(proposal_list: list[dict]) -> str:
    """Give me the proposals one to a line, each with where it applies, its area and its reason; empty for none."""

    lines = []
    for proposal in proposal_list:
        if not proposal.get("scene"):
            place = "the whole video"
        elif proposal.get("animation"):
            place = f"{proposal['scene']} animation {proposal['animation']}"
        else:
            place = proposal["scene"]
        lines.append(f"- {place} ({proposal['area']}): {proposal['idea']} Why: {proposal['why']}")

    return "\n".join(lines)


def build_creative_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the creative worker's call."""

    run_input = request.inputs["run_input"]
    outline = request.inputs["outline"]
    script = request.inputs["script"]
    item_dict = {item["slug"]: item for item in outline["items"]}
    subject = f"\nTopic: {run_input['topic']}\n" if run_input.get("topic") else ""
    owner_request = run_input.get("request")
    has_files = bool(owner_request and owner_request.get("resources"))
    owner_text = owner_request_messages.render_owner_instructions(owner_request=owner_request,
                                                                  worker=request_sections.CREATIVE_WORKER)
    blocks = [f'Find richer ideas for the video "{outline["title"]}" for {outline.get("audience", "newcomers")}, in '
              f'{outline_messages.LANGUAGE_NAMES[run_input["language"]]}.{subject}\n'
              "The scenes and their order are the plan's and stay as they are. The narration below is accepted: its code "
              "checks and the fact critic passed it. Every animation is named by its scene and number."]
    blocks.extend(_render_scene(item=item_dict[scene["id"]], scene=scene) for scene in script["scenes"])
    blocks.append(outline_messages.render_document(run_input) + owner_text + ("" if has_files else NO_FILES_LINE))
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": run_input["outputKind"]})

    return [SystemMessage(content=system_text), HumanMessage(content="\n".join(blocks))]
