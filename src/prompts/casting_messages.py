"""The casting agent's call: each picture of the video, with what it stands for, and the picture itself as an image."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models import output_contract
from models.attempt_request import AttemptRequest
from prompts import review_messages
from prompts import system_prompt_builder
from services import picture_source_service
from utils import json_store_utils

PHASE = "casting"                                             # the `context_map.json` key of the casting instruction

__all__ = ["build_casting_messages", "PHASE"]


def _render_entry(number: int,
                  entry: dict) -> str:
    """One picture's heading: its id, what it stands for, its look, and for a scene's object its name and words."""

    lines = [f"Picture {number}: id `{entry['id']}`, stands for \"{entry['stands_for']}\". Look: `{entry['look']}`."]
    if entry.get("label"):
        lines.append(f"Its name on screen: \"{entry['label']}\"")
    # the designer chose this thing for the idea its name carries; the picture is judged as the thing, and told so in the
    # entry itself: the top of the instruction asks what a viewer would name, which for "Trend" or "Growth" is never an
    # arrow, and the judge refused arrows, pushpins and briefcases for being generic symbols
    kind, _, thing = str(entry["look"]).partition(":")
    if kind in ("object", "make", "icon") and thing.strip() and entry.get("label"):
        lines.append(f"Decide only this: does the picture show a {thing.strip()}, whole and recognisable? What it means "
                     f"in the video is carried by its name and the words, never by the picture: do not recast it for "
                     f"being a generic symbol.")
    if entry.get("words"):
        lines.append("Spoken while it is on screen: " + " / ".join(f"\"{text}\"" for text in entry["words"]))
    if entry.get("earlier_look"):
        lines.append(f"It replaces `{entry['earlier_look']}`, which you recast: {entry.get('critique', '')}")

    return "\n".join(lines)


def _render_scene_words(request: AttemptRequest,
                        slug: str) -> str:
    """The scene's title and every animation's words, from the run's outline and timing, so a picture is judged against what
    its scene is about (a scene's request named only the slug, and the words of the animations its object was in); empty
    when the run holds neither."""

    outline_path = request.paths.loop_items
    timing_path = request.paths.output_root / output_contract.TIMING_FILE
    titles = ({item["slug"]: item.get("title", "") for item in
               json.loads(outline_path.read_text(encoding="utf-8")).get("items", [])}
              if outline_path.is_file() else {})
    animations = ([animation for scene in json_store_utils.read_json(timing_path).get("scenes", [])
              if scene.get("slug") == slug for animation in scene.get("animations", [])] if timing_path.is_file() else [])
    lines = [f"The scene's title: \"{titles[slug]}\"."] if titles.get(slug) else []
    if animations:
        lines.append("Its narration, animation by animation:")
        lines += [f"{animation['index']}. \"{animation['text']}\"" for animation in animations]

    return "\n".join(lines)


def build_casting_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message, and a human message alternating each picture's words with the picture."""

    inputs = request.inputs
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": inputs["output_kind"]})
    where = f"scene {inputs['slug']} of " if inputs.get("slug") else ""
    turn = ("These are the new looks of pictures you recast; judge each one."
            if inputs.get("is_second_look") else "Judge each picture.")
    # a scene's pictures are judged against the scene; phase 4's look at the whole cast has the video's title only
    scene_words = _render_scene_words(request, inputs["slug"]) if inputs.get("slug") else ""
    scene_block = f"{scene_words}\n" if scene_words else ""
    parts: list[dict] = [{"type": "text",
                          "text": f"The pictures of {where}the video \"{inputs['video_title']}\". {turn}\n"
                                  f"{scene_block}"
                                  f"A person is {picture_source_service.PERSON_LOOKS}, never a drawn `person:` "
                                  "figure.\n"
                                  "Any common thing may be named as `object:<1 or 2 everyday words>` (a 3D picture); "
                                  f"the library holds these that the pictures' words find: "
                                  f"{', '.join(inputs.get('objects') or []) or 'none'}"}]
    for number, entry in enumerate(inputs["entries"], start=1):
        parts.append({"type": "text", "text": _render_entry(number, entry)})
        parts.append({"type": "image_url", "image_url": {"url": review_messages.encode_image(Path(entry["still"]))}})

    return [SystemMessage(content=system_text), HumanMessage(content=parts)]
