"""The final critic's call: the cuts between scenes, each one picture with the stills on both sides and the narration
around it, the video's end, then the middle of the longest scenes; and whether the run asked for the presenter."""

from __future__ import annotations

from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from models import output_kind
from models.attempt_request import AttemptRequest
from prompts import review_messages
from prompts import system_prompt_builder
from services import presenter_service

PHASE = "final-review"                                        # the `context_map.json` key of the final critic
# The text at each cut, by the run's kind: heard in a narrated video, read in a silent one. One scene has no cut.
CUT_TEXT_LABELS = {output_kind.VIDEO: ("Heard before the cut", "Heard after the cut", "Heard last"),
                   output_kind.SILENT: ("Caption before the cut", "Caption after the cut", "Last caption")}
# whether the run asked for the talking presenter: she is laid over the scenes after this review, so no still shows her
PRESENTER_NOTE = ("The run asks for the talking presenter `{presenter}`{fits}: after this review she is laid into a "
                  "round frame, in a wide video in the bottom-right corner of every scene, in a tall video big in the "
                  "middle of the opening title and small at the top right of every later scene, on the row of its "
                  "title. No still shows her, so the empty place where she will stand is no issue (in a tall video "
                  "the right end of the title's row, and the lower half of the opening title). A tall scene's drawing "
                  "is centred in the whole screen under her, so a drawing pushed into the top half, or away from the "
                  "middle, still is an issue.")
# the characters a talking face shows: each face is laid over the scenes its character speaks in, after this review
CHARACTER_FACES_NOTE = ("These characters are shown by a talking face: {characters}. After this review each face is "
                        "laid into its own big round frame, in a tall video under the title row and in a wide video "
                        "beside the presenter, in every scene where its character speaks, and its lips move only on "
                        "that character's words. No still shows it, so the empty place under the title is no issue; "
                        "a drawing pushed up under the title, over that place, still is.")
NO_PRESENTER_NOTE =("The run asks for no presenter: no corner is kept free for one, so a picture squeezed into one "
                     "part of the screen with the rest empty is an issue.")
# the animations of a tall lively video a talking face fills: the face is laid over the drawing after this review
FACE_ANIMATIONS_NOTE = ("In this tall video a talking face fills the whole screen, or half of it, in the animations below. It is "
                   "laid over the drawing after this review, so a still of such an animation shows only the drawing under "
                   "the face, and the viewer sees the face. A drawing that is empty or plain in these animations is no "
                   "issue. Every animation not listed shows the drawing with the small faces, as the stills show it. "
                   "The seconds are on the scene's own clock, the same as in the labels of the stills:")
# a video with more cuts than the request can show: which cuts are shown, so the critic reads the numbers right
SOME_CUTS_NOTE = (" The video has {cut_total} cuts; to keep this request short enough to read, only {shown} of them are "
                  "shown, spread over the whole video, each under its own number in the video. The end of the video is "
                  "cut {end}.")
FACE_ANIMATION_LINE = "- {slug}, animation {animation}, {start:.1f} to {end:.1f} s: {phrase}"
FACE_STILL_NOTE = " (animation {animation}: {phrase}, laid over this still after this review)"

__all__ = ["build_final_review_messages", "PHASE"]


def _build_face_note_dict(request: AttemptRequest) -> dict[str, list[dict]]:
    """Give me each scene's face animations, every one with the phrase that says how its face covers the screen."""

    presenter = request.inputs.get("presenter") or ""
    character_dict = {character["id"]: character for character in request.inputs.get("characters") or []}
    face_animations = request.inputs.get("face_animations") or {}

    face_note_dict = {}
    for slug, face_animation_list in face_animations.items():
        face_note_dict[slug] = [{**face_animation,
                                 "phrase": review_messages.build_face_animation_phrase(face_animation=face_animation,
                                                                                  presenter=presenter,
                                                                                  character_dict=character_dict)}
                                for face_animation in face_animation_list]

    return face_note_dict


def _find_still_note(face_note_dict: dict[str, list[dict]],
                     slug: str,
                     second: float) -> str:
    """Give me what a still of scene `slug` at `second` is told when a face fills its animation, else an empty text."""

    for face_note in face_note_dict.get(slug, []):
        if face_note["start"] <= second < face_note["end"]:
            return FACE_STILL_NOTE.format(animation=face_note["animation"], phrase=face_note["phrase"])

    return ""


def build_final_review_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message, and a human message with each cut's narration and its one picture."""

    kind = request.inputs["output_kind"]
    before_label, after_label, last_label = CUT_TEXT_LABELS[kind]
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": kind})
    presenter = request.inputs.get("presenter") or ""
    fits_line = dict(presenter_service.list_face_menu()).get(presenter, "")
    presenter_note = (PRESENTER_NOTE.format(presenter=presenter, fits=f" (when it fits: {fits_line})" if fits_line else "")
                      if presenter else NO_PRESENTER_NOTE)
    face_menu = dict(presenter_service.list_face_menu())
    character_lines = [f"{character['name']} ({character['voice']}"
                       + (f", speaks {character['language']}" if character.get("language") else "")
                       + f") is shown by {character['face']} (when it fits: {face_menu.get(character['face'], '')})"
                       for character in request.inputs.get("characters") or []]
    if character_lines:
        presenter_note += "\n\n" + CHARACTER_FACES_NOTE.format(characters="; ".join(character_lines))
    face_note_dict = _build_face_note_dict(request)
    if face_note_dict:
        face_animation_lines = [FACE_ANIMATION_LINE.format(slug=slug, animation=face_note["animation"], start=face_note["start"],
                                                 end=face_note["end"], phrase=face_note["phrase"])
                           for slug, face_note_list in face_note_dict.items() for face_note in face_note_list]
        presenter_note += "\n\n" + FACE_ANIMATIONS_NOTE + "\n" + "\n".join(face_animation_lines)
    cut_list = request.inputs["cuts"]
    cut_total = request.inputs.get("cut_total") or len(cut_list)
    intro = f"{presenter_note}\n\nThe cuts of the video, in order."
    if cut_total > len(cut_list):
        intro += SOME_CUTS_NOTE.format(cut_total=cut_total, shown=len(cut_list), end=cut_total + 1)
    parts: list[dict] = [{"type": "text", "text": intro}]
    for cut in cut_list:
        before_note = _find_still_note(face_note_dict, cut["before"], cut["before_second"])
        after_note = _find_still_note(face_note_dict, cut["after"], cut["after_second"])
        parts.append({"type": "text", "text": f"Cut {cut['number']}: from {cut['before']} to {cut['after']}. One "
                                              f"picture: the last still of {cut['before']} on its left{before_note}, "
                                              f"the first still of {cut['after']} on its right{after_note}.\n"
                                              f"{before_label}: \"{cut['before_text']}\"\n"
                                              f"{after_label}: \"{cut['after_text']}\""})
        parts.append({"type": "image_url", "image_url": {"url": review_messages.encode_image(Path(cut['picture']))}})
    ending = request.inputs.get("ending")
    if ending:
        ending_note = _find_still_note(face_note_dict, ending["slug"], ending["second"])
        parts.append({"type": "text", "text": f"The end of the video, after the last cut.\n"
                                              f"{last_label}: \"{ending['text']}\"\n"
                                              f"Last still of {ending['slug']}{ending_note}:"})
        parts.append({"type": "image_url", "image_url": {"url": review_messages.encode_image(Path(ending['still']))}})
    scene_still_list = request.inputs.get("scene_stills") or []
    if scene_still_list:
        parts.append({"type": "text", "text": "The middle of each of the longest scenes, one still each, so a long "
                                              "stretch between two cuts is seen too:"})
    for scene in scene_still_list:
        for still in scene["stills"]:
            still_note = _find_still_note(face_note_dict, scene["slug"], still["second"])
            parts.append({"type": "text", "text": f"{scene['slug']} at {still['second']:.1f} s{still_note}:"})
            parts.append({"type": "image_url", "image_url": {"url": review_messages.encode_image(Path(still['path']))}})

    return [SystemMessage(content=system_text), HumanMessage(content=parts)]
