"""The scene designer's call for one scene: its goal, the director's template, cast and shots, and its timed animations."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate
from PIL import Image

import config
from models import output_kind
from models import video_format
from models import request_sections
from models.attempt_request import AttemptRequest
from prompts import outline_messages
from prompts import owner_request_messages
from prompts import retry_messages
from prompts import system_prompt_builder
from services import picture_source_service
from services import presenter_place_service
from services import video_format_service
from validators import direction_validator

MOTION_TEMPLATE = "motion"                                    # a moving scene: its shots name no cast member
PHASE = "work"                                              # the `context_map.json` key of the storyboarder's instruction
PREVIOUS_SPEC_FIELDS = ("diagram_source", "node_styles", "log", "equation", "plot")  # a Manim scene's names to reuse
LABEL_FIELDS = ("label", "name", "title", "text")              # where a web scene's thing carries its words
MAX_PREVIOUS_PARTS = 24                                    # the previous scene's things listed, the rest counted
MAX_SOURCE_CHARS = 80                                       # a longer picture name (a screen's words) is shortened
PLACE_PICTURE_WIDTH_PX = 768                                # a place's picture sent to the designer: its floor and
PLACE_PICTURE_QUALITY = 80                                  # furniture still read, at a fraction of the photo's size
# what the designer of a `motion` scene is told above the pictures of the places earlier scenes stood on
EARLIER_PLACES_NOTE = (
    "\nThe places earlier scenes of this video stood on, each by its words and its picture. A scene set in one of "
    "them uses its words again exactly, as a `sceneries` entry, so the viewer sees the same room. Before you place "
    "anything on a place, look at its picture: stand each person with their feet on the floor you see, never on a "
    "desk, a counter or a shelf; set a thing on the table, counter or hook the picture shows; never add a door, a "
    "window or a table the picture already has, point at its own. Where no floor shows (a desk or a counter fills the "
    "bottom), a person stands behind that furniture, low in the frame, cut by it.\n")
TALL_TITLE_CLEAR_Y = 300                                    # a tall scene's title stands under the route strip, to y 280
# a tall Manim frame keeps 175 px a unit and its content between rows 330 (400 under the presenter's round face) and
# 1650 (renderer/theme.py, set_frame)
CUSTOM_TALL_PX_PER_UNIT, CUSTOM_TALL_CONTENT_TOP_PX, CUSTOM_TALL_CONTENT_BOTTOM_PX = 175.0, 340, 1500
CUSTOM_SIDE_MARGIN = 0.6                                    # a custom scene's x stays this far inside the frame's edge
MANIM_WIDE_FRAME_HEIGHT = 8.0                               # a wide Manim frame is 8 units high (renderer/theme.py)

SCENE_BRIEF = PromptTemplate.from_template("""\
Design scene {slug} "{title}" ({role}) of the video "{video_title}".
Goal: {goal}
Template: {template} (the director's choice).
{cast}
Animations, each with its {animation_length} and the director's shot; an animation's events are spread across it in the order you write
them, and `at` places one where its words come:
{animations}""")

TITLE_TEMPLATE = "title"
CHALKBOARD_STYLE = "chalkboard"                               # the director's look of a chalkboard lesson: its opening is the grid page

__all__ = ["build_visual_messages", "render_scene_brief", "render_owner_block", "build_prompt_item", "PHASE"]


def build_prompt_item(request: AttemptRequest) -> dict:
    """The scene's item as the instruction's `when` rules read it: the director's template, whose catalogue entry is
    the only one the designer and the enhancer are sent, and the run's output kind."""

    return {**request.inputs["item"], "template": request.inputs["plan"]["template"],
            "outputKind": request.inputs["output_kind"]}


def _render_look(member: dict) -> str:
    """The picture the casting agent chose for a cast member; nothing for a plan made before casting existed."""

    if "look" not in member:
        return ""
    if not member["look"]:
        return "; its picture: none, show it by its name alone"

    return f"; its picture: `{member['look']}`, used exactly as its `src` wherever it is drawn as an object"


def _render_cast(plan: dict,
                 timing: dict) -> str:
    """The cast members this scene's shots put on screen, and the characters who speak in it, as the designer must
    name them. A web scene's shots name nobody, so a character talking there was drawn from memory, in a new look."""

    on_screen = {name for shot in plan["shots"] for name in shot.get("on_screen", [])}
    speakers = {animation.get("speaker") for animation in timing.get("animations", [])} - {None, "narrator"}
    lines = [f"  {member['id']}: \"{member['label']}\" ({member['style']}, {member['shape']}) - {member['stands_for']}"
             + (" (a character who speaks here: draw them with these words, unchanged)"
                if member["id"] in speakers and "look" not in member else "")
             + _render_look(member)
             for member in plan["cast"] if member["id"] in on_screen | speakers]
    # a moving scene's shots name nobody, so the pictures casting chose for the video's things (the Leopoldina's
    # photo, the forklift) never reached it, and the designer looked each thing up again
    chosen = [f"  {member['id']}: \"{member['label']}\" - {member['stands_for']}; its picture: `{member['look']}`"
              for member in plan["cast"]
              if plan.get("template") == MOTION_TEMPLATE and member.get("look")
              and member["id"] not in on_screen | speakers]
    text = ""
    if lines:
        text += ("\nThe cast this scene draws. Use each id as that part's id; the program gives it this name, colour "
                 "and shape:\n" + "\n".join(lines) + "\n")
    if chosen:
        text += ("\nPictures the casting agent chose and kept for the video's things; when this scene draws one of "
                 "them, use its picture exactly as the object's `src`:\n" + "\n".join(chosen) + "\n")

    return text


def _render_library_objects(item: dict,
                            timing: dict,
                            plan: dict) -> str:
    """The 3D pictures of the library that the scene's own words find, each usable as `object:<name>`; nothing when its
    words find none. Round 12's scene designer asked the image model for a "server crash alert", a "buzzer" and a "red
    square box" (none could be cut out of its screen) while the library held the bell, the alarm clock and the
    package: it was never shown the library, which only casting saw."""

    texts = [item["title"], item["goal"], *(animation["text"] for animation in timing["animations"]),
             *(shot["action"] for shot in plan["shots"])]
    menu = picture_source_service.build_object_menu(texts, per_word=2, limit=20)
    if not menu:
        return ""

    return ("\nLibrary pictures the scene's words find, each used as `object:<name>`: " + ", ".join(menu)
            + ". Some are found by a word that means something else here: take one only for the very thing the scene shows, "
            "and do that before you ask for a `make:` picture.\n")


def _render_agenda(plan: dict) -> str:
    """The planner's stops for the agenda scene, which the program writes into `stops`; nothing for any other scene."""

    stop_list = plan.get("agenda_stops") or []
    if not stop_list:
        return ""
    stop_lines = [f"  {position}: {label}" for position, label in enumerate(stop_list, start=1)]

    return ("\nThe planner's stops, which the program writes into `stops` in this order; light each by its number "
            "while its animation names it:\n" + "\n".join(stop_lines) + "\n")


def _render_animations(timing: dict,
                  plan: dict) -> str:
    shot_dict = {int(shot["animation"]): shot for shot in plan["shots"]}
    lines = []
    for animation in timing["animations"]:
        shot = shot_dict[animation["index"]]
        on_screen = ", ".join(shot.get("on_screen", [])) or "no cast member"
        # a template that draws no cast has an empty list by rule; "no cast member" there read as "show nothing" and a
        # scene's first animation was left empty, so the line is left out: the shot says what appears
        is_without_cast = plan.get("template") not in direction_validator.CAST_TEMPLATES and not shot.get("on_screen")
        on_screen_line = "" if is_without_cast else f"\n      on screen when it ends: {on_screen}"
        # who speaks: a hosts scene's designer gives the speaker the hologram and the listener the reaction
        speaker = animation.get("speaker", "narrator")
        said_by = "" if speaker == "narrator" else f", said by {speaker}"
        lines.append(f"  animation {animation['index']} ({animation['seconds']:.1f} s{said_by}): \"{animation['text']}\"\n"
                     f"      shot: {shot['action']}{on_screen_line}")

    return "\n".join(lines)


def _find_spec_parts(node) -> list[dict]:
    """Every part of a web scene's data that has an id, in the order the data holds them."""

    if isinstance(node, list):
        return [spec_part for item in node for spec_part in _find_spec_parts(item)]
    if not isinstance(node, dict):
        return []
    own = [node] if isinstance(node.get("id"), str) else []

    return own + [spec_part for value in node.values() for spec_part in _find_spec_parts(value)]


def _find_end_state(spec_part: dict,
                    previous_spec: dict) -> tuple[list | None, bool]:
    """Where a moving scene's thing stood when the scene ended, and whether it was still shown then: its own place,
    then each move's `to` and each appear, vanish, show and hide in the order they happen."""

    place = [spec_part["x"], spec_part["y"]] if "x" in spec_part and "y" in spec_part else None
    is_shown = spec_part.get("visible", True) is not False
    step_list = [(int(move.get("animation", 0)), float(move.get("start") or 0.0), move.get("kind"), move.get("to"))
                 for move in (previous_spec.get("web_data") or {}).get("moves", [])
                 if move.get("object") == spec_part["id"]]
    step_list += [(int(animation.get("animation", 0)), float(event.get("at") or 0.0), event.get("action"), None)
                  for animation in previous_spec.get("animations") or [] for event in animation.get("events") or []
                  if spec_part["id"] in (event.get("targets") or [])]
    for _animation, _start, kind, to in sorted(step_list, key=lambda step: (step[0], step[1])):
        if to is not None:
            place = to
        if kind in ("appear", "show"):
            is_shown = True
        if kind in ("vanish", "hide"):
            is_shown = False

    return place, is_shown


def _render_spec_part(spec_part: dict,
                      previous_spec: dict) -> str:
    """One line of the previous scene: a part's id, its words, its picture and where it ended."""

    label = next((spec_part[field] for field in LABEL_FIELDS
                  if isinstance(spec_part.get(field), str) and spec_part[field]), "")
    part_list = [f"\"{label}\""] if label else []
    source = spec_part.get("src")
    if isinstance(source, str) and source:
        shown_source = source if len(source) <= MAX_SOURCE_CHARS else source[:MAX_SOURCE_CHARS - 3] + "..."
        part_list.append(f"picture `{shown_source}`")
    place, is_shown = _find_end_state(spec_part=spec_part, previous_spec=previous_spec)
    if not is_shown:
        part_list.append("hidden at the end")
    elif place is not None:
        part_list.append(f"ends at x {round(place[0])}, y {round(place[1])}")

    return f"  {spec_part['id']}: " + ", ".join(part_list)


def _render_previous(previous_spec: dict | None) -> str:
    """The scene just before this one, so its ids, words and pictures can be used again for the same things: each
    part with an id, its words, its picture and where it ended; a Manim scene's diagram and styles as written.
    Round 9's designer was sent only the template and the header, and could reuse no id."""

    if not previous_spec:
        return ""
    spec_part_list = _find_spec_parts(previous_spec.get("web_data"))
    line_list = [_render_spec_part(spec_part=spec_part, previous_spec=previous_spec)
                 for spec_part in spec_part_list[:MAX_PREVIOUS_PARTS]]
    if len(spec_part_list) > MAX_PREVIOUS_PARTS:
        line_list.append(f"  and {len(spec_part_list) - MAX_PREVIOUS_PARTS} more")
    kept = {field: previous_spec[field] for field in PREVIOUS_SPEC_FIELDS if previous_spec.get(field)}
    text = (f"\nThe previous scene (`{previous_spec.get('template')}`, \"{previous_spec.get('header')}\"); for the "
            f"same things reuse its ids, words and pictures:\n")
    if line_list:
        text += "\n".join(line_list) + "\n"
    if kept:
        text += json.dumps(kept, indent=1, ensure_ascii=False) + "\n"

    return text


def _render_opening_image(request: AttemptRequest) -> str:
    """The planner's opening picture for the scene that opens the video, a title card or a moving scene; nothing for any
    other scene."""

    image = str(request.inputs.get("opening_image") or "").strip()
    if not image:
        return ""
    if request.inputs["plan"]["template"] != TITLE_TEMPLATE:
        # the owner, of an intro that held one card with no face for 20 seconds: "We are speaking about someone that we
        # didn't show his face in the introduction ... the introduction was too long without any animation"
        return (f"\nThe video opens on a picture, never on a slide. The planner's opening picture: {image}\n"
                f"Show it from the first animation, filling the frame (in `motion` as the scenery, from the request's "
                f"resources when one shows it, else `scenery:` with its words). When the video is about a person, their "
                f"face is on screen from the first animation. Change something in every animation: move the camera, "
                f"bring in a name, a year or a second photo; never let the picture stand still.\n")
    animation_count = len(request.inputs["timing"]["animations"])
    topic_animation = 3 if animation_count >= 3 else animation_count
    if request.inputs.get("style") == CHALKBOARD_STYLE:
        # the owner's accepted opening for a chalkboard lesson (demo 7): no picture, the grid page with its moving
        # drawing, the presenter in a large round window at the top right
        return (f"\nA chalkboard lesson opens on the grid page, never on a picture or the board: give the title card "
                f"`backdrop: \"grid\"` and leave `image_prompt` and `picture_query` empty. Give `motif: \"axes\"` "
                f"(three 3D axes turning under the title, points drifting between them) when the lesson is maths, "
                f"else `motif: \"none\"`. The page and its drawing move from the first frame and the presenter speaks "
                f"in a large round window at the top right, so `show` the title and the subtitle at animation 1. The "
                f"planner's opening picture ({image}) is not drawn in this style.\n")

    return (f"\nThe video opens on a picture, never on a slide. The planner's opening picture: {image}\n"
            f"Give the title card `image_prompt` with those words, unchanged: the picture fills the frame from the "
            f"first animation. The title and the subtitle come after it, at animation {topic_animation}, the animation that names the "
            f"topic: `show` them there, and leave the animations before it with no events. Give `picture_query` too: 2 to "
            f"4 plain words of a photo of the same moment; it is shown when no image model can draw the picture "
            f"now, so the video still opens on a picture.\n")


def _render_tall_frame(request: AttemptRequest) -> str:
    """The frame of a tall (shorts) scene, which every number the designer knows for 1920 x 1080 does not fit; empty for a
    wide video."""

    template_name = request.inputs["plan"]["template"]
    if request.inputs.get("video_format") == video_format.SHORTS and template_name == "diagram":
        return ("\nThis is a tall video for a phone: the screen is taller than wide. The diagram entry's rules for a "
                "tall video apply: one column, one box on each row.\n")
    if request.inputs.get("video_format") != video_format.SHORTS or template_name not in ("motion", "custom"):
        return ""
    kind_name = request.inputs.get("output_kind") or ""
    width, height = video_format_service.read_scene_canvas(video_format.SHORTS, kind_name)
    # with her small round face at the top right, every picture starts under it
    face = presenter_place_service.find_scene_presenter_face(presenter=request.inputs.get("presenter") or "",
                                                             format_name=video_format.SHORTS, kind_name=kind_name,
                                                             template=template_name)
    # and under the big faces of the characters who speak in the scene, when it has any
    character_faces = presenter_place_service.find_scene_character_faces(
        format_name=video_format.SHORTS, kind_name=kind_name, template=template_name,
        character_list=request.inputs.get("character_faces") or [])
    character_top = character_faces["contentTop"] if character_faces else 0
    clear_y = max(face["contentTop"] if face else TALL_TITLE_CLEAR_Y, character_top)
    if template_name == "custom":
        frame_height = height / CUSTOM_TALL_PX_PER_UNIT
        frame_width = width / CUSTOM_TALL_PX_PER_UNIT
        half_width = round(frame_width / 2 - CUSTOM_SIDE_MARGIN, 1)
        top_y = round(frame_height / 2 - max(face["contentTop"] if face else CUSTOM_TALL_CONTENT_TOP_PX, character_top)
                      / CUSTOM_TALL_PX_PER_UNIT, 1)
        bottom_y = round(frame_height / 2 - CUSTOM_TALL_CONTENT_BOTTOM_PX / CUSTOM_TALL_PX_PER_UNIT, 1)
        return (f"\nThis is a tall video for a phone: the Manim frame is {frame_width:.2f} units wide and "
                f"{frame_height:.2f} tall ({width} x {height} pixels), not the wide 14.2 x 8. The route strip lies over "
                f"its top and the captions over its bottom, so keep everything within x from -{half_width} to "
                f"{half_width} and y from {bottom_y} to {top_y}; the catalogue's -6.5 to 6.5 does not hold here. Stack "
                f"things down the frame, at most two across; `self.label` already wraps at the frame's width. From the "
                f"first animation on, what is on screen spans at least half of that height (a number line alone is a thin "
                f"band: put the example's sum to come, or its labels, above and below it), since a drawing in a thin "
                f"band of a tall frame is refused. A text shown early keeps clear of the labels later animations put "
                f"beside their arrows: place it where no later label will stand. A long sum is written as two labels, "
                f"one under the other (\"(3, 1) + (1, 2)\", then \"= (4, 3)\"), never one long label: a label wider "
                f"than the frame wraps by itself and runs into the text under it.\n")
    if kind_name == output_kind.ANIMATION:
        video = config.settings.video
        top, bottom = video.shorts_safe_top_px, height - video.shorts_safe_bottom_px
        return (f"\nThis is a tall animation for a phone: the scene's frame is {width} x {height} pixels, the whole "
                f"screen. Every x is 0 to {width} and every y 0 to {height}; an object's x and y are its centre. The "
                f"phone's own buttons cover the top {top} px and the bottom {height - bottom} px, so every picture, "
                f"label and title stays between y {top} and y {bottom}; the background colour fills the whole frame. "
                f"Use the long way: things stand and travel down the frame (from one picture above to the next below), "
                f"at most two across. A library picture (`object:`) shows about 70% of the box you give it, in a square "
                f"of its own, so give the thing an animation names a square box of at least 600 px (it then shows about 420 "
                f"px), a person a box at least 700 px tall, every other thing at least 300 px. A phone, a server or a "
                f"cloud then fills a third of the screen's width, not a sliver of it. Every picture stays whole inside the safe space: its centre is at "
                f"least half its width from the left and right edges and half its height inside y {top} and y "
                f"{bottom}; check each object where it starts and where each of its moves ends.\n")

    bottom = config.settings.video.shorts_caption_top_px - 40     # the captions lie over the frame from their row down
    return (f"\nThis is a tall video for a phone: the scene's frame is {width} x {height} pixels, the whole screen, "
            f"taller than wide, not 1920 x 1080. Every x is 0 to {width} and every y 0 to {height}; an object's x and y "
            f"are its centre. The video's route strip lies over the frame's top and its captions over the rows from "
            f"y {bottom + 40} down, so the title stands under the strip, from y 220 to y 280, and every picture and "
            f"label stays between y {clear_y} and y {bottom}; the background colour fills the whole frame. "
            f"Fill that space: the thing an animation names is at least 400 px wide, a person at least 500 px tall, every "
            f"other thing at least 200 px, no thing taller than {bottom - clear_y} px, things stacked down "
            f"the frame rather than side by side (at most two across). Every picture stays whole inside that space: "
            f"its centre is at least half its width from the left and right edges and half its height inside y "
            f"{clear_y} and y {bottom} (a 680 px tall phone has its centre y between "
            f"{clear_y + 340} and {bottom - 340}, a 380 px wide one has its centre x between 190 and "
            f"{width - 190}); check each object where it starts and where each of its moves ends. A `motion` scene "
            f"stands on a picture of a place that fits its story (`scene:<place words>` drawn by the image model, a "
            f"kitchen for a basket of goods, a bank hall for a bill; `scenery:<real place name>` for a photo of a "
            f"named place), because the picture is what fills the screen from top to bottom; a "
            f"plain colour leaves a few small things in an empty frame. On a picture of a room the room decides where "
            f"things stand: a person's feet on its floor, as tall as about four fifths of its door, and a thing on a "
            f"table, shelf, counter or hook it shows, sized to the person beside it; the rows below are for a place "
            f"with no such floor or furniture (a street from above, a plain colour). Spread the things down that photo, the "
            f"nearest and biggest low, the farthest and smallest high, never all on one row. Lay them out on rows "
            f"350 px apart (centres at y 500, 850, 1200 and 1550), at most five things in all, one or two to a row "
            f"(one at x 540, two at x 300 and x 780); a label hangs about 60 px under its picture, so a thing with "
            f"a label is at most 280 px tall and the next row starts below it: things crowded into two columns "
            f"within 500 px of height ran their labels into each other's pictures and blocked the scene.\n")


def _render_character_names(character_list: list[dict]) -> str:
    """The characters whose faces talk in the scene, by name: `Kira` or `Kira and Finn`."""

    return " and ".join(character["name"] for character in character_list)


def _render_presenter_box(request: AttemptRequest) -> str:
    """The part of the frame the presenter stands over, for a scene whose things the designer places by number
    (`motion`, `custom`); every other template is drawn clear of her by the renderer. Empty without a presenter."""

    template_name = request.inputs["plan"]["template"]
    if template_name not in (MOTION_TEMPLATE, "custom"):
        # the renderer keeps the faces' places free; the designer is only told who is on screen as a face
        has_faces = bool(request.inputs.get("character_faces"))
        if not has_faces or not presenter_place_service.is_character_face_shown(template_name):
            return ""
        return (f"\n{_render_character_names(request.inputs['character_faces'])} speak in this scene, each as a big "
                f"round talking face the video lays over it: the template keeps that place free. Draw no person, "
                f"face or name tag for them.\n")
    format_name = request.inputs.get("video_format") or video_format.LANDSCAPE
    kind_name = request.inputs.get("output_kind") or ""
    character_list = request.inputs.get("character_faces") or []
    box = presenter_place_service.find_scene_presenter_box(presenter=request.inputs.get("presenter") or "",
                                                           format_name=format_name,
                                                           kind_name=kind_name,
                                                           template=template_name,
                                                           character_count=len(character_list))
    if box is None:
        face = presenter_place_service.find_scene_presenter_face(presenter=request.inputs.get("presenter") or "",
                                                                 format_name=format_name, kind_name=kind_name,
                                                                 template=template_name)
        character_faces = presenter_place_service.find_scene_character_faces(format_name=format_name,
                                                                             kind_name=kind_name,
                                                                             template=template_name,
                                                                             character_list=character_list)
        if face is None and character_faces is None:
            return ""
        # the tall frame's own rules already start every picture under the faces; this names where they are and why
        lines = ""
        if face is not None:
            lines += (f"\nA presenter speaks this scene in a small round face at the top right of the frame, beside "
                      f"the title, over x {face['left']} to {face['right']} and y {face['top']} to {face['bottom']}: "
                      f"every picture and label starts under y {face['contentTop']}, so nothing stands near her.\n")
        if character_faces is not None:
            lines += (f"\n{_render_character_names(character_list)} speak in this scene, each in a big round talking "
                      f"face, side by side and centred, at y {character_faces['faces'][0]['top']} to "
                      f"{character_faces['faces'][0]['bottom']}: every picture and label starts under y "
                      f"{character_faces['contentTop']}, and a person drawn in this scene is never one of them.\n")
        return lines
    character_note = (f"\nThe box also holds the big round talking face of {_render_character_names(character_list)}: "
                      f"it speaks in this scene, so a person drawn in the scene is never that character.\n"
                      if character_list else "")
    if template_name == MOTION_TEMPLATE:
        return (f"\nA presenter speaks this scene in a round frame over x {box['left']} to {box['right']} and y "
                f"{box['top']} to {box['bottom']}: keep every picture and label out of that box, where each object "
                f"starts and where each of its moves ends. A table, shelf or counter of the place that lies in or just "
                f"above that box holds nothing, because the thing's label would fall into her box: set the thing on "
                f"another surface the picture shows, or in a person's hand.\n" + character_note)
    width, height = video_format_service.read_scene_canvas(format_name, kind_name)
    px_per_unit = CUSTOM_TALL_PX_PER_UNIT if format_name == video_format.SHORTS else height / MANIM_WIDE_FRAME_HEIGHT
    left_x = box["left"] / px_per_unit - width / px_per_unit / 2
    right_x = box["right"] / px_per_unit - width / px_per_unit / 2
    top_y = height / px_per_unit / 2 - box["top"] / px_per_unit
    bottom_y = height / px_per_unit / 2 - box["bottom"] / px_per_unit

    return (f"\nA presenter speaks this scene in a round frame over x {left_x:.1f} to {right_x:.1f} and y "
            f"{bottom_y:.1f} to {top_y:.1f} of the Manim frame: keep every object and label out of that box.\n"
            + character_note)


def _render_language(request: AttemptRequest) -> str:
    """Name the video's language to the designer: the scene's header, labels, units and names are words the viewer
    reads, and round 17's Turkish video had an English header and the unit "million people"."""

    code = request.inputs.get("language") or "en"
    name = outline_messages.LANGUAGE_NAMES.get(code, code)

    # an English video was told "never in English unless the video is English": the last clause is for other languages
    never_english = "" if code == "en" else ", never in English"

    return (f"\nThe video is in {name}: every word the viewer reads on the screen (the header, each label, a chart's unit, "
            f"a name) is written in {name}{never_english}.\n")


def render_scene_brief(request: AttemptRequest) -> str:
    """What the scene is: its goal, the director's template, the cast it draws and every animation with its shot. The
    designer and the enhancer are told it in the same words."""

    item = request.inputs["item"]
    plan = request.inputs["plan"]
    # an animation is as long as its spoken words only when a voice speaks them
    animation_length = "spoken length" if request.inputs["output_kind"] in output_kind.VOICED_KINDS else "length"

    return SCENE_BRIEF.format(slug=request.inputs["slug"], title=item["title"], role=item["role"],
                              video_title=request.inputs["video_title"], goal=item["goal"], template=plan["template"],
                              cast=_render_cast(plan, request.inputs["timing"]) + _render_agenda(plan),
                              animation_length=animation_length,
                              animations=_render_animations(request.inputs["timing"], plan)) \
        + _render_library_objects(item, request.inputs["timing"], plan) + _render_opening_image(request)\
        + _render_tall_frame(request) + _render_presenter_box(request) + _render_language(request)


def render_owner_block(request: AttemptRequest) -> str:
    """The owner's words for the scene designer and its pictures by name; empty when the run has none. The designer
    and the enhancer, who repairs the designer's spec, are told them in the same words."""

    return owner_request_messages.render_owner_instructions(owner_request=request.inputs.get("owner_request"),
                                                            worker=request_sections.SCENE_DESIGNER_WORKER)


def _encode_place_picture(path: Path) -> str:
    """Give me a place's picture, made small enough to send, as the data URL a message carries."""

    picture = Image.open(path).convert("RGB")
    picture.thumbnail((PLACE_PICTURE_WIDTH_PX, PLACE_PICTURE_WIDTH_PX))
    buffer = io.BytesIO()
    picture.save(buffer, format="JPEG", quality=PLACE_PICTURE_QUALITY)

    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _build_place_parts(place_list: list[dict]) -> list[dict]:
    """The places earlier scenes of the video stood on, each by its words and its picture, and how to stand things on
    one; no part when there are none."""

    if not place_list:
        return []
    part_list: list[dict] = [{"type": "text", "text": EARLIER_PLACES_NOTE}]
    for place in place_list:
        part_list.append({"type": "text", "text": f"`{place['words']}`, the place of scene {place['slug']}:"})
        part_list.append({"type": "image_url", "image_url": {"url": _encode_place_picture(Path(place["path"]))}})

    return part_list


def build_visual_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of one storyboard call; a `motion` scene's message also shows the
    places earlier scenes stood on, by their pictures."""

    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item=build_prompt_item(request))
    part_list = [render_scene_brief(request)]
    owner_text = render_owner_block(request)
    if owner_text:
        part_list.append(owner_text)
    part_list += [_render_previous(request.inputs.get("previous_spec")), retry_messages.render_previous_findings(request)]
    human_text = "\n".join(part_list)
    place_part_list = _build_place_parts(request.inputs.get("earlier_places") or [])
    if place_part_list:
        return [SystemMessage(content=system_text),
                HumanMessage(content=[{"type": "text", "text": human_text}, *place_part_list])]

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
