"""The scene review: one vision call, two stills per beat (halfway and as it ends) with that beat's narration and the
director's planned picture."""

from __future__ import annotations

import base64
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models import live_plan
from models import output_kind
from models.attempt_request import AttemptRequest
from prompts import system_prompt_builder

PHASE = "review"                                              # the `context_map.json` key of the reviewer's instruction
# What a beat's text is to the viewer, by the run's kind: heard, read, or never shown.
BEAT_TEXT_LABELS = {output_kind.VIDEO: "Narration", output_kind.SILENT: "Caption",
                    output_kind.ANIMATION: "What it shows", output_kind.IMAGE: "What it shows"}
# Said beside the stills of the video's intro: told only in the instruction, the reviewer refused an intro for its
# unchanging opening picture and for a title card under the sentence that names the stops.
INTRO_NOTE = ("\nThis is the video's intro. Its first beats show the opening picture and nothing changes: judge that "
              "picture only on whether it stands for the topic the narration opens on. Then the title card comes and "
              "stays to the end, also while the last beat says what the viewer will take away: a title card under that "
              "sentence is right.")

# Said again beside each of the intro's beats: said once above two stills a beat, it was missed, and the opening picture
# was refused for not showing what beat 2's words describe
INTRO_BEAT_NOTE = (" (Intro: the opening picture holds until the title card comes; never judge it against this beat's "
                   "words, only on whether it stands for the topic.)")

# Said beside a beat of a tall lively video that a talking face fills: the face is laid over the drawing after this review,
# so the still shows the drawing alone
FACE_BEAT_NOTE = "\nA face fills this beat after this review: {phrase}. The still shows only the drawing under it."

__all__ = ["build_review_messages", "encode_image", "build_face_beat_phrase", "PHASE", "INTRO_NOTE", "INTRO_BEAT_NOTE"]


def encode_image(path: Path) -> str:
    """Give me a still as the data URL a message carries."""

    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _name_face(speaker: str,
               presenter: str,
               character_dict: dict[str, dict]) -> str:
    """Give me whose face a beat's speaker has: the presenter's, or the character's with its face."""

    if speaker == live_plan.NARRATOR:
        return f"the presenter's face ({presenter})"
    character = character_dict[speaker]

    return f"{character.get('name') or speaker}'s face ({character['face']})"


def build_face_beat_phrase(face_beat: dict,
                           presenter: str,
                           character_dict: dict[str, dict]) -> str:
    """Give me in one phrase whose face fills a beat and how it covers the screen: the whole screen, a swipe to it, or the
    top half with a partner's face on the bottom half."""

    face = _name_face(face_beat["speaker"], presenter, character_dict)
    layout = face_beat["layout"]
    if layout == live_plan.LAYOUT_FULL:
        return f"{face} fills the whole screen"
    if layout == live_plan.LAYOUT_SPLIT:
        partner_face = _name_face(face_beat["partner"], presenter, character_dict)

        return f"{face} fills the top half of the screen and {partner_face} the bottom half"
    if layout == live_plan.LAYOUT_HALF:
        return f"the drawing fills the top half of the screen and {face} the bottom half"

    return f"the screen swipes {layout.removeprefix(live_plan.SWIPE_PREFIX)} to {face}, which fills the whole screen"


def build_review_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message, and a human message alternating each beat's words and planned picture with its still."""

    kind = request.inputs["output_kind"]
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": kind})
    action_dict = {int(shot["beat"]): shot["action"] for shot in request.inputs.get("shots", [])}
    intro_note = INTRO_NOTE if request.inputs.get("role") == "intro" else ""
    mid_frame_list = request.inputs.get("mid_frames") or []
    still_count_text = "two stills per beat, halfway and as it ends" if mid_frame_list else "one still per beat"
    parts: list[dict] = [{"type": "text", "text": f"Scene {request.inputs['slug']}: {still_count_text}, in order."
                                                  f"{intro_note}"}]
    presenter = request.inputs.get("presenter") or ""
    character_dict = {character["id"]: character for character in request.inputs.get("character_faces") or []}
    face_beat_dict = {face_beat["beat"]: face_beat for face_beat in request.inputs.get("face_beats") or []}
    for index, (beat, frame) in enumerate(zip(request.inputs["beats"], request.inputs["frames"])):
        planned = f"\nPlanned picture: {action_dict[beat['index']]}" if beat["index"] in action_dict else ""
        beat_note = INTRO_BEAT_NOTE if intro_note else ""
        face_beat = face_beat_dict.get(beat["index"])
        face_note = ""
        if face_beat:
            phrase = build_face_beat_phrase(face_beat=face_beat, presenter=presenter, character_dict=character_dict)
            face_note = FACE_BEAT_NOTE.format(phrase=phrase)
        parts.append({"type": "text", "text": f"Beat {beat['index']}.\n{BEAT_TEXT_LABELS[kind]}: "
                                              f"\"{beat['text']}\"{planned}{face_note}{beat_note}"})
        if index < len(mid_frame_list):
            parts.append({"type": "text", "text": "Halfway through the beat:"})
            parts.append({"type": "image_url", "image_url": {"url": encode_image(Path(mid_frame_list[index]))}})
            parts.append({"type": "text", "text": "As the beat ends:"})
        parts.append({"type": "image_url", "image_url": {"url": encode_image(Path(frame))}})

    return [SystemMessage(content=system_text), HumanMessage(content=parts)]
