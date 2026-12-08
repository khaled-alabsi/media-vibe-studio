"""The scene review: one vision call, two stills per animation (halfway and as it ends) with that animation's narration and the
director's planned picture."""

from __future__ import annotations

import base64
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models import live_plan
from models import output_kind
from models.attempt_request import AttemptRequest
from prompts import retry_messages
from prompts import system_prompt_builder

PHASE = "review"                                              # the `context_map.json` key of the reviewer's instruction
# What an animation's text is to the viewer, by the run's kind: heard, read, or never shown.
ANIMATION_TEXT_LABELS = {output_kind.VIDEO: "Narration", output_kind.SILENT: "Caption",
                    output_kind.ANIMATION: "What it shows", output_kind.IMAGE: "What it shows"}
# Said beside the stills of the video's intro: told only in the instruction, the reviewer refused an intro for its
# unchanging opening picture and for a title card under the sentence that names the stops.
INTRO_NOTE = ("\nThis is the video's intro. Its first animations show the opening picture and nothing changes: judge that "
              "picture only on whether it stands for the topic the narration opens on. Then the title card comes and "
              "stays to the end, also while the last animation says what the viewer will take away: a title card under that "
              "sentence is right.")

# Said beside the stills of an intro that is not a title card: the excuse above let an intro pass that held one card for
# 20 seconds and never showed the person the video was about; the owner: "the introduction was too long without any
# animation"
MOVING_INTRO_NOTE = ("\nThis is the video's intro. It must open on what the video is about, filling the frame from the "
                     "first animation (a video about a person shows that person's face), and something must change in "
                     "every animation. Mark it major when two stills in a row look the same, or when the person, place "
                     "or thing the narration names is not on screen.")

# Said again beside each of the intro's animations: said once above two stills an animation, it was missed, and the opening picture
# was refused for not showing what animation 2's words describe
INTRO_ANIMATION_NOTE = (" (Intro: the opening picture holds until the title card comes; never judge it against this animation's "
                   "words, only on whether it stands for the topic.)")

# Said beside an animation of a tall lively video that a talking face fills: the face is laid over the drawing after this review,
# so the still shows the drawing alone
FACE_ANIMATION_NOTE = "\nA face fills this animation after this review: {phrase}. The still shows only the drawing under it."

# Said before the stills of a repaired scene: the enhancer is told these faults, and without them here the reviewer could not
# check that each one was fixed
SENT_BACK_NOTE = ("This scene was sent back for repair, and these stills show the repaired render. It was sent back for these "
                  "faults:\n{finding_lines}\nRefuse the render when any of them is still visible in the stills: report it as a "
                  "`major` issue at the animation where you see it, and say which fault it is. Judge everything else as usual.")

__all__ = ["build_review_messages", "encode_image", "build_face_animation_phrase", "PHASE", "INTRO_NOTE", "INTRO_ANIMATION_NOTE"]


def encode_image(path: Path) -> str:
    """Give me a still as the data URL a message carries."""

    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _name_face(speaker: str,
               presenter: str,
               character_dict: dict[str, dict]) -> str:
    """Give me whose face an animation's speaker has: the presenter's, or the character's with its face."""

    if speaker == live_plan.NARRATOR:
        return f"the presenter's face ({presenter})"
    character = character_dict[speaker]

    return f"{character.get('name') or speaker}'s face ({character['face']})"


def build_face_animation_phrase(face_animation: dict,
                           presenter: str,
                           character_dict: dict[str, dict]) -> str:
    """Give me in one phrase whose face fills an animation and how it covers the screen: the whole screen, a swipe to it, or the
    top half with a partner's face on the bottom half."""

    face = _name_face(face_animation["speaker"], presenter, character_dict)
    layout = face_animation["layout"]
    if layout == live_plan.LAYOUT_FULL:
        return f"{face} fills the whole screen"
    if layout == live_plan.LAYOUT_SPLIT:
        partner_face = _name_face(face_animation["partner"], presenter, character_dict)

        return f"{face} fills the top half of the screen and {partner_face} the bottom half"
    if layout == live_plan.LAYOUT_HALF:
        return f"the drawing fills the top half of the screen and {face} the bottom half"

    return f"the screen swipes {layout.removeprefix(live_plan.SWIPE_PREFIX)} to {face}, which fills the whole screen"


def _render_sent_back_note(finding_list: list[dict]) -> str:
    """Give me the note that lists the faults a repaired scene was sent back for, or nothing for a first render."""

    if not finding_list:
        return ""

    return SENT_BACK_NOTE.format(finding_lines=retry_messages.render_finding_lines(finding_list))


def build_review_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message, and a human message alternating each animation's words and planned picture with its still."""

    kind = request.inputs["output_kind"]
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": kind})
    action_dict = {int(shot["animation"]): shot["action"] for shot in request.inputs.get("shots", [])}
    is_intro = request.inputs.get("role") == "intro"
    is_title_intro = is_intro and request.inputs.get("template", "title") == "title"
    intro_note = INTRO_NOTE if is_title_intro else (MOVING_INTRO_NOTE if is_intro else "")
    mid_frame_list = request.inputs.get("mid_frames") or []
    still_count_text = "two stills per animation, halfway and as it ends" if mid_frame_list else "one still per animation"
    parts: list[dict] = [{"type": "text", "text": f"Scene {request.inputs['slug']}: {still_count_text}, in order."
                                                  f"{intro_note}"}]
    sent_back_note = _render_sent_back_note(request.inputs.get("sent_back_findings") or [])
    if sent_back_note:
        parts.append({"type": "text", "text": sent_back_note})
    presenter = request.inputs.get("presenter") or ""
    character_dict = {character["id"]: character for character in request.inputs.get("character_faces") or []}
    face_animation_dict = {face_animation["animation"]: face_animation for face_animation in request.inputs.get("face_animations") or []}
    for index, (animation, frame) in enumerate(zip(request.inputs["animations"], request.inputs["frames"])):
        planned = f"\nPlanned picture: {action_dict[animation['index']]}" if animation["index"] in action_dict else ""
        animation_note = INTRO_ANIMATION_NOTE if is_title_intro else ""
        face_animation = face_animation_dict.get(animation["index"])
        face_note = ""
        if face_animation:
            phrase = build_face_animation_phrase(face_animation=face_animation, presenter=presenter, character_dict=character_dict)
            face_note = FACE_ANIMATION_NOTE.format(phrase=phrase)
        parts.append({"type": "text", "text": f"Animation {animation['index']}.\n{ANIMATION_TEXT_LABELS[kind]}: "
                                              f"\"{animation['text']}\"{planned}{face_note}{animation_note}"})
        if index < len(mid_frame_list):
            parts.append({"type": "text", "text": "Halfway through the animation:"})
            parts.append({"type": "image_url", "image_url": {"url": encode_image(Path(mid_frame_list[index]))}})
            parts.append({"type": "text", "text": "As the animation ends:"})
        parts.append({"type": "image_url", "image_url": {"url": encode_image(Path(frame))}})

    return [SystemMessage(content=system_text), HumanMessage(content=parts)]
