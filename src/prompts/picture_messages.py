"""The picture writer's call and the picture critic's call: the video, the scene and its shots, what the picture is for
and the designer's words; the critic also reads every scene of the video and the description it judges."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models.attempt_request import AttemptRequest
from prompts import system_prompt_builder

WRITER_PHASE = "picture-prompt"                               # the `context_map.json` keys of the two instructions
CRITIC_PHASE = "picture-critique"
# what each kind of picture is for, in the words of both instructions
PURPOSE_TEXT_DICT = {"one-thing": "a cut-out object (one thing): the program cuts it out of a plain background",
                     "scene": "a whole scene, shown full screen behind the words"}

__all__ = ["build_picture_prompt_messages", "build_picture_critique_messages", "WRITER_PHASE", "CRITIC_PHASE"]


def _render_scene(scene: dict) -> list[str]:
    """One scene's title, narration and shots as lines: what is said, and what each shot shows."""

    lines = [f"Scene {scene['id']}: {scene['title']}", f"  Narration: {scene['narration']}"]
    lines += [f"  Shot of animation {shot['animation']}: {shot['action']}" for shot in scene.get("shots", [])]

    return lines


def _render_picture(inputs: dict) -> list[str]:
    """The picture asked for: its scene, what it is for and the designer's words."""

    where = (f"The picture belongs to scene {inputs['scene_id']}." if inputs["scene_id"]
             else "The picture is a cast member: the same picture stands for it in every scene it appears in.")

    return [where, f"It is {PURPOSE_TEXT_DICT[inputs['purpose']]}.",
            f"The scene designer's words for it: \"{inputs['words']}\"",
            f"The video's language: {inputs['language']}."]


def build_picture_prompt_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the picture writer's call."""

    inputs = request.inputs
    video = inputs["video"]
    # a scene's picture is written from its own scene; a cast member's from every scene, since it appears across them
    shown_scenes = [scene for scene in inputs["scenes"] if scene["id"] == inputs["scene_id"]] or inputs["scenes"]
    lines = [f"The video \"{video['title']}\", for {video.get('audience') or 'newcomers'}.", ""]
    for scene in shown_scenes:
        lines += [*_render_scene(scene), ""]
    lines += _render_picture(inputs)
    critique = inputs.get("critique")
    if critique:
        # the critic's points on the last description, which the writer fixes one by one
        lines += ["", "Your last description:", inputs["previous_description"], "",
                  "The critic sent it back. Fix every point:",
                  *[f"- missing: {point}" for point in critique.get("missing", [])],
                  *[f"- out of context: {point}" for point in critique.get("out_of_context", [])],
                  f"- the critic's reason: {critique.get('reason', '')}"]
    system_text = system_prompt_builder.build_system_prompt(phase=WRITER_PHASE,
                                                            item={"outputKind": inputs["output_kind"]})

    return [SystemMessage(content=system_text), HumanMessage(content="\n".join(lines))]


def build_picture_critique_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the picture critic's call."""

    inputs = request.inputs
    video = inputs["video"]
    lines = [f"The whole video \"{video['title']}\", for {video.get('audience') or 'newcomers'}:", ""]
    for scene in inputs["scenes"]:
        lines += [*_render_scene(scene), ""]
    lines += [*_render_picture(inputs), "", "The description to judge:", inputs["description"]]
    system_text = system_prompt_builder.build_system_prompt(phase=CRITIC_PHASE,
                                                            item={"outputKind": inputs["output_kind"]})

    return [SystemMessage(content=system_text), HumanMessage(content="\n".join(lines))]
