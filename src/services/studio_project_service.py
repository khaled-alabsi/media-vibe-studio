"""A studio project file turned into the run folder d2v already reads: the owner chose every scene's tool, content, words,
mood, actions and avatar in Media Vibe Studio, so no planner, scriptwriter or director writes anything. This module reads
the project (`project.json`, the shape `studio/server/project_store.py` writes) and writes the run's input, outline,
script, direction and one scene spec per scene; the phases that need no worker (the voice, the drawing, the assembly) go
on from those files as they do for any run."""

from __future__ import annotations

import copy
import json
import math
import re
import shutil
from pathlib import Path
from typing import get_args

from PIL import Image

import config
from models import output_contract
from models import output_kind
from models import presenter_stage
from models import request_sections
from models import video_format
from models.announcer_style_errors import AnnouncerOpeningRefused
from models.announcer_style_errors import AnnouncerStyleUnknown
from models.run_errors import BadTarget
from models.run_input_request import RunInputRequest
from models.validation_report import ValidationReport
from models.workflow_errors import WorkflowRefused
from models.workflow_spec import CompiledWorkflowSpec
from schemas.script_record import AnimationMood
from schemas.visual_spec import VisualSpec
from services import announcer_opening_service
from services import avatar_look_service
from services import award_wall_service
from services import clip_band_service
from services import drawing_look_service
from services import drawn_cast_service
from services import finding_words_service
from services import music_bed_service
from services import named_award_service
from services import named_people_service
from services import photo_cutout_service
from services import photo_repeat_service
from services import photo_side_service
from services import picture_hold_service
from services import picture_share_service
from services import placed_sound_service
from services import quote_face_service
from services import narration_service
from services import record_player_sound_service
from services import recording_music_service
from services import recording_trim_service
from services import run_input_service
from services import script_validation_service
from services import sound_effect_service
from services import space_picture_service
from services import step_file_service
from services import subtitle_image_service
from services import unchanged_picture_service
from services import unchosen_picture_service
from services import video_design_service
from services import video_format_service
from services import web_template_contract_service
from services import voice_personality_service
from services import workflow_compile_service
from utils import json_store_utils
from utils import mood_tag_utils

KINDS_TO_FORMAT = {"short": video_format.SHORTS, "long": video_format.LANDSCAPE}   # the studio's two kinds
TALL_FRAME = (1080, 1920)                                     # a Short's frame, the size its scenes are drawn at
SLUG_WORDS_CHARS = 36                                         # a scene's id keeps this many characters of its title
SLOWER_VOICE_SECONDS = 7.0                                    # the most a finished Short's voice took over its planned length (170.4 s planned, 177.4 s spoken)
WORDS_PER_SECOND = 3.1                                      # the pace the studio's animation timing uses before a voice exists
MIN_SILENT_SECONDS = 0.5                                      # the shortest own length of an animation with no words (copy: studio/server/animation_timing_service.py)
MAX_SILENT_SECONDS = 15.0                                     # the longest
MAX_HOLD_SECONDS = 3.0                                        # the longest quiet after an animation's words (copy: studio/server/preview_video_service.py)
MIN_TAKE = 1                                                  # an animation's voice take is a whole number from this ... (copy: studio/web/src/project_model.js)
MAX_TAKE = 999                                                # ... to this
MIN_VOICE_SPEED = 0.5                                         # a project's narrator speed (`voiceSpeed`) is from this ...
MAX_VOICE_SPEED = 2.0                                         # ... to this; 1.0 is the voice's own pace
MOODS = get_args(AnimationMood)
DEFAULT_MOOD = "calm"
SPOKEN_ACTION_WORDS = 15                                      # a shot's action line, as the director's is
OPENING_ROLE, BODY_ROLE, SUMMARY_ROLE = "intro", "body", "summary"
STUDIO_PROJECT_FILE = "studio-project.json"                   # the whole project, beside request.md in an export
FINISHED_VIDEO_DIR = config.PLAYBOOK_ROOT / "studio" / "samples"   # every finished video, kept as a sample (constitution rule 39)
CAPTION_ACTION = "caption"                                    # a caption without `at` starts with its animation
OPENING_STEP_SHARE = 0.04                                     # the next action starts this share of the sentence after the one before it: 0.1 s in a 2.5 s sentence
ANNOUNCER_ANIMATION_FIELDS = ("announcerKind", "announcerName", "announcerSpelling")   # what an announcer opening's animation holds beside its words
MAX_OPENING_SHARE = 0.9                                      # an action with no `at` never starts past this share, where an `at` must stay below 1
MIN_SCENES_OF_ONE_TOOL = 2                                   # one tool builds at most this many scenes of a video (constitution rule 37) ...
SCENES_PER_EXTRA_TOOL_USE = 8                                # ... or one scene for every this many scenes, in a long video
MAX_BRUSH_CIRCLES = 1                                        # the brush paints at most this many circles in a whole video (rule 37)
SHOWN_FROM_START_TOOLS = ("custom", "title", "chalkboard")     # the tools whose scene can show something before its first event: the drawing judges them
MAX_PHOTO_SWEEPS = 1                                        # the picture is swept sideways to the next photo, blurred, at most this often in a whole video (rule 37)
PHOTO_SWEEP_TOOL = "tour_photos"                              # the tool that sweeps from photo to photo
PHOTO_SWEEP_ACTION = "stop"                                   # its step that brings a photo; each one after a scene's first is a sweep
PHOTO_SWEEPS_KEPT_SETTING = "photo_sweeps_kept"               # a style's design setting: its life scene keeps a sweep to every photo
RECORDING_STEP_TOLERANCE_SECONDS = 0.1                       # a clip's picture and its sound start at most this far apart
RESOURCE_PREFIX = "resource:"                                  # how a scene names a file of its project, with or without seconds after `@`
QUOTED_WORD_FIELDS = ("words", "lines")                        # a tool's data fields that hold a person's words, drawn one by one
# The tools that write Arabic ones right to left.
RIGHT_TO_LEFT_TOOLS = ("book_pages", "book_quote", "chalk_drawing", "gramophone_quote", "sheet_farewell", "sheet_quote", "sheet_secret", "text_card", "thread_cloth", "thread_quote",
                       "transcript_quote")
WHOLE_FRAME_CLIP_TOOLS = ("footage_mix",)                      # the tools that play a film clip over the whole frame; a game tool (`screen_recording`, `arcade_machine`) cuts its own area out of a recording
WHOLE_FRAME_PHOTO_TOOLS = ("footage_mix", "tour_photos", "spotlight_photo", "depth_photo")  # the tools that fill a tall frame with one photo
DRAWN_PICTURE_CREDITS = ("Picture made by", "Illustration made by")  # how a credit starts for a picture an image model made
CODE_DRAWN_CREDIT = "Illustration made by code"  # how a credit starts for a picture an agent drew by code (picture-protocol.md part 4), which never shows a real person
DRAWING_PROMPT_PASSES = 3                                      # a drawing's prompt is written, then improved twice, before it is drawn
DRAWING_MAX_TRIES = 6                                          # picture-protocol.md part 7: after 6 failed tries the best-scored one goes in
BEST_OF_TRIES_NEVER_KEPT_CHECKS = ("people",)                  # picture-protocol.md part 7: a failed check no best of six may keep
BEST_OF_TRIES_NEVER_KEPT_QUESTIONS = ("body",)                 # picture-protocol.md part 7: a face, letters or a wrong body part is never kept
REFUSED_LAW_LEVELS = ("MODERATE", "HIGH")                      # picture-protocol.md part 7: a picture the copyright review rates so never goes in
DRAWING_CHECK_PASSES = ("prompt", "real", "story", "people")   # picture-protocol.md part 7: a critic's checks of the drawn picture: against its prompt, it looks real enough, it fits the story, its people are right
DRAWING_SELF_CHECK_QUESTIONS = ("shows", "scene", "person", "look", "body")  # picture-protocol.md part 6: the questions the drawing's maker answers about its own picture before a critic sees it
BACKGROUND_MUSIC_SETTING = "background_music_required"         # a playbook's design setting: every video of it has background music, each its own track
PLAIN_NARRATOR_SETTING = "narrator_without_moods"              # a playbook's design setting: every line is spoken in the narrator's own plain reading
NO_SOUND_EFFECTS_SETTING = "no_sound_effects"                  # a playbook's design setting: no video of it has a sound effect
PLAIN_MOOD = "neutral"                                         # the mood that asks the voice for none
WELCOME_SETTING = "welcome_scene"                              # a style's design setting: true, the greeting is a scene of its own right after the introduction; false, the video has no such scene
WELCOME_TOOL = "agenda"                                        # the tool that draws that welcome: the video's stops as a route
WELCOME_PLACE = 2                                              # the welcome's place among the scenes: right after the introduction
WELCOME_PLACE_AFTER_FILM_STRIP = 3                             # its place in a style that opens on a film strip: the strip, the introduction, the welcome
PLACE_WORDS = {2: "second", 3: "third"}                        # how a refusal names each of those places
DIVE_TEMPLATE = "place_dive"                                   # the fall from space onto a place
# The pictures that are no photo shown again: the game itself, on the table in every scene of its look, and the piece cut out of the very photo it lies on
NO_PHOTO_KEYS_BY_TEMPLATE = {"boardgame_quote": ("board",), "boardgame_trip": ("board", "figure"), "depth_photo": ("cutout",)}
ANIMATION_CHECK_LEFT_OUT_TEMPLATES = {"motion", "agenda", "layer_stack"}   # their data or events are changed by the build before its check
DIVE_PAGE_NAME = "place_dive.html"                             # its page, which holds the numbers its near-city refusal uses
DIVE_CITY_ACTION = "city"                                      # the fall's step that shows the nearest city a viewer knows
RULER_TEMPLATE = "year_ruler"                                  # a life's events on a ruler of years
RULER_PAGE_NAME = "year_ruler.html"                            # its page, which holds the numbers its focus refusal uses
RULER_FOCUS_ACTION = "focus"                                   # the ruler's step that moves the camera in on a part of the photo
RULER_FOCUS_BOXES = ("focus", "focus_next")                    # the boxes a frame's first and second focus go to
FILM_TEMPLATE = "film_reel"                                    # photos on a strip of film that rolls from one to the next
FILM_PAGE_NAME = "film_reel.html"                              # its page, which holds the numbers its frame's size comes from
PHOTO_TEMPLATE = "spotlight_photo"                          # the tool that moves its camera through photos
PHOTO_PAGE_NAME = "spotlight_photo.html"                       # its page, which holds the numbers of its camera
PHOTO_FOCUS_ACTION = "focus"                                   # its step that moves the camera to a part of the photo
PHOTO_EVEN_LIGHT = "none"                                      # its `light` when the whole photo stays bright and only the camera moves
PHOTO_WIDE_VIEW = (0.5, 0.5, 1.0)                             # where its camera stands before a move: the photo's middle, no zoom
SEEN_ZOOM_CHANGE = 1.1                                         # a zoom of less than this and a shift of less than the next share of the
SEEN_SHIFT_SHARE = 0.12                                        # frame look like the same picture: the build refused one held 13 seconds
LINE_PAUSE_SECONDS = 0.9                                       # the pause after each spoken line, measured on four Shorts
# a word, its mark and the next word with no space between: a full stop counts only before a capital letter, so a web address passes
MISSING_SPACE_PATTERN = re.compile(pattern=r"[A-Za-zÀ-ɏ]{3,}(?:[.!?][„“\"‚‘]?[A-ZÀ-ÖØ-Þ]|[,;:][„“\"‚‘]?[A-Za-zÀ-ɏ])[A-Za-zÀ-ɏ]*")
CLOSING_QUESTION_SETTING = "closing_question_scene"           # a playbook's design setting: its closing question has its own last scene after a pause
NEXT_PART_WORD_DICT = {"en": "part", "ar": "الجزء", "tr": "bölüm"}   # by language: the word that says a video's story goes on in its next part
CLOSING_TOOL_SETTING = "closing_question_tool"               # a playbook's design setting: the tool that shows the photo of the closing question's scene
START_INTRO_SETTING = "start_intro"                           # a playbook's design setting: every video opens on a short animated intro
START_INTRO_SOURCE = "resource:series-intro"                  # the intro's film among the project's files (scripts/series-intros)
SCRIPT_VALIDATED_SETTING = "script_validated"                # a playbook's design setting: the script says its thread, each scene's turn and each line's link
FINDING_TOLD_SETTING = "finding_told"                         # a playbook's design setting: the words say when the events happened and open on the thing found
FINDING_TOLD_REASON = "findingToldWhy"                        # a project's own field: why this story is better without one of the two
NAMED_PEOPLE_SETTING ="named_people_shown"                   # a style's design setting: each person the words name is on screen while they are named
WON_AWARDS_SETTING = "won_awards_shown"                       # a playbook's design setting: an award the words say somebody won is shown in that scene
LONGEST_VIDEO_SETTING = "longest_video_seconds"             # a style's design setting: the longest its video may last, which the build refuses past
SHORTEST_VIDEO_SETTING = "shortest_video_seconds"             # a style's design setting: the least its video must last, which the build refuses under
PERSON_INTRODUCED_SETTING = "person_introduced"               # a style's design setting: the script introduces its person to a viewer who never heard of them
CHARACTER_TOLD_SETTING = "character_told"                   # a playbook's design setting: the script introduces a character and is about them, not the story
LEAD_IN_SETTING = "lead_in_seconds"                          # a style's design setting: the silence before its video's first word, instead of `narration.lead_in_s`
NO_TITLES_SETTING = "no_scene_titles"                        # a playbook's design setting: no scene of it prints its title
VIDEO_STYLE_SETTING ="video_style_named"                     # a playbook's design setting: a project of it names its style, so that style's settings are checked
FILM_STRIP_SETTING = "opening_film_strip"                     # a style's design setting: every video of it opens on a film strip of the person's roles
FILM_STRIP_TOOL = "sketch_strip"                              # the tool that draws that strip
ROLE_RUN_TOOLS = (FILM_STRIP_TOOL, "role_run", "comic_roles", "jewel_roles", "popup_roles", "highway_roles", "poker_roles", "train_roles")  # the tools that run a person's drawn roles past before their face: the strip, and the own ones of the film-set, comic, jewel case, pop-up book, highway, poker table and night train looks
TOOLS_LEFT_OUT_SETTING = "tools_left_out"                     # a style's design setting: the tools no scene of its videos is made with
TAG_LOOK_SETTING = "tag_look"                                 # a playbook's design setting: the one look of every year, date and name tag of its videos
WORDS_WITHOUT_BOX_SETTING = "words_without_box"               # a playbook's design setting: the spoken words stand on the picture with no dark box
LOOK_KEPT_REASON = "lookKeptWhy"                              # a project's own field: the accepted video it is a version of, whose look it keeps
WORKER_TOOL_ADVICE_DICT = {                                  # what an agent does instead of a tool only a person picks
    "title": "say the title over the first scene's picture and take the card out",
    "clipping_photo": "a clipping on a photo is a picture on a picture (constitution rule 4). Show the person's photo in a `year_ruler`, "
                      "`footage_mix` or `spotlight_photo` scene, its caption the paper and the year, and let the subtitles carry the words",
    "brush_photo": "the brush is never used (constitution rule 37). Move the camera to the part the words name with `spotlight_photo` or "
                   "`footage_mix`, show the events on a `year_ruler`, or bring the person forward with `depth_photo`",
}
MAIN_TOOL_SETTING = "main_scene_tool"                         # a style's design setting: the tool whose scenes are what the video is for (an imagined fight's `duel_fight`)
MAIN_SHARE_SETTING = "main_scene_least_share"                 # a style's design setting: the least share of the video's seconds those scenes hold
GOODBYE_SETTING = "goodbye_line"                           # a style's design setting: false, the video ends on its story with no thanks and no goodbye
GOODBYE_PHRASES = ("goodbye", "good bye", "thank you for watching", "thanks for watching", "see you next time",
                   "see you in the next")                     # how a line says goodbye, in small letters
FILMS_FILL_SETTING = "films_fill_the_frame"                   # a style's design setting: a film played over the whole video has the video's shape
QUOTE_FACE_SETTING = "quote_shows_speaker_face"               # a style's design setting: every quote card shows the large photo of the person who says it
FILM_TOOL = "screen_recording"                                # the tool that plays one film or recording through a scene
FILM_WHOLE_LAYOUT = "full"                                    # its layout that plays the film over the whole video, and its default
CAMERA_MOVE_ACTIONS = {"spotlight_photo": ("focus", "wide")}  # each photo tool's actions that move its camera
WORDS_PER_SECOND_BY_LANGUAGE = {"ar": 1.68,                   # Higgs speaking the Arabic vowels text: 321 words in 191.2 s of speech (bench-lab records, 2026-12-22)
                                "tr": 2.51}                   # EMA Lightning: 288 words in 114.9 s of speech; a language not listed is counted at WORDS_PER_SECOND
SCENE_END_SECONDS = 1.8                                       # what a scene holds after its last word, measured on a Turkish Short
CLIP_ROOM_SHARE = 1.2                                         # a clip gets this much more than its planned time, since a voice can speak slower than planned
MIN_CLIP_SPEED = 0.4                                          # the slowest `speed` the footage tool's contract takes
CAMERA_HOLD_MARGIN_SECONDS = 0.05                             # a move set apart from another one starts this much past the hold
MIN_CAMERA_HOLD_SECONDS = 3.0                                # the camera rests at least this long before it moves again
LATEST_MOVE_SHARE = 0.7                                       # a move set later starts at this share of its sentence at the latest
EARLIEST_MOVE_SHARE = 0.1                                     # a move set earlier starts at this share of its sentence at the earliest
LAST_EVENT_SHARE = 0.95                                       # an event that goes later with a move starts at this share of its sentence at the latest
PULL_BACK_ACTION = "wide"                                   # the camera move that shows the whole photo again and goes to nothing the voice names
FOOTAGE_TOOL = "footage_mix"                                  # the tool that mixes clips and photos on the words
CAMERA_BOX_TOOLS = ("spotlight_photo", "footage_mix")          # the photo tools whose `focus` moves the camera onto a box
MEDIA_RECORD_FILE = "00_resources_made_from.json"              # in a build's run folder: the size and time of the picture each copy was made from
FACE_TOUR_TOOL = "face_tour"                                 # the group photo toured face by face: its `visit` moves the camera onto a face
MIN_SIDEWAYS_SHARE = 0.08                                  # a box centre this share of the photo's width aside is a move left or right


def read_project(project_file: Path) -> dict:
    """Give me the project the studio saved in `project_file`; BadTarget saying what is wrong when it is no project."""

    if not project_file.is_file():
        raise BadTarget(f"{project_file} is not a file: --project names the project's project.json")
    try:
        project = json_store_utils.read_json(project_file)
    except ValueError as invalid:
        raise BadTarget(f"{project_file} is not JSON: {invalid}") from invalid
    if not isinstance(project, dict) or not isinstance(project.get("scenes"), list) or not project["scenes"]:
        raise BadTarget(f"{project_file} holds no scene: a project needs at least one")
    if project.get("kind") not in KINDS_TO_FORMAT:
        raise BadTarget(f"{project_file} has the kind {project.get('kind')!r}, not one of {sorted(KINDS_TO_FORMAT)}")

    return project


def _build_slug(position: int,
                title: str) -> str:
    """The scene's id as d2v writes one: `s03-` and the title's words in small letters joined by dashes."""

    words = "-".join(re.findall(r"[a-z0-9]+", title.lower()))[:SLUG_WORDS_CHARS].strip("-")

    return f"s{position:02d}-{words or 'scene'}"


def find_silent_seconds(animation: dict) -> float | None:
    """Give me how long an animation with no words lasts: its own `seconds` kept between 0.5 and 15; None when it has none."""

    seconds = animation.get("seconds")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        return None

    return min(MAX_SILENT_SECONDS, max(MIN_SILENT_SECONDS, float(seconds)))


def find_take(animation: dict) -> int | None:
    """Give me an animation's own voice take, a whole number from 1 to 999; None when it has none or holds anything else."""

    take = animation.get("take")
    if isinstance(take, bool) or not isinstance(take, int) or not MIN_TAKE <= take <= MAX_TAKE:
        return None

    return take


def find_voice_take(take: object) -> int | None:
    """Give me the voice take a project's `voiceTake` holds, which every line without a take of its own is spoken in; None
    when the project sets none. Refuse by name a value that is not a whole number from 1 to 999."""

    if take is None:
        return None
    if isinstance(take, bool) or not isinstance(take, int) or not MIN_TAKE <= take <= MAX_TAKE:
        raise BadTarget(f"the project's voiceTake is {take!r}: give a whole number from {MIN_TAKE} to {MAX_TAKE}")

    return take


def find_voice_speed(speed: object) -> float:
    """Give me the narrator's speed a project's `voiceSpeed` holds (1.1 is 10% faster); 1.0 when the project sets none.
    Refuse by name a value that is not a number from 0.5 to 2.0."""

    if speed is None:
        return 1.0
    if isinstance(speed, bool) or not isinstance(speed, (int, float)) or not MIN_VOICE_SPEED <= speed <= MAX_VOICE_SPEED:
        raise BadTarget(f"the project's voiceSpeed is {speed!r}: give a number from {MIN_VOICE_SPEED} to {MAX_VOICE_SPEED}")

    return float(speed)


def _check_scenes(project: dict) -> None:
    """Refuse by name what no video can be made from: a scene with a tool d2v does not have, or an animation with nothing to
    say and no length of its own. The words are the owner's, so none is written for him."""

    has_spoken_word = False
    for position, scene in enumerate(project["scenes"], start=1):
        label = f"scene {position} ({scene.get('title') or scene.get('id')})"
        if scene.get("template") not in config.TEMPLATE_NAMES:
            raise BadTarget(f"{label} uses the tool {scene.get('template')!r}, which d2v does not have")
        if not scene.get("animations"):
            raise BadTarget(f"{label} has no animation")
        for number, animation in enumerate(scene["animations"], start=1):
            if mood_tag_utils.strip_mood_tags(text=str(animation.get("words") or "")).strip():
                has_spoken_word = True
            elif find_silent_seconds(animation=animation) is None:
                raise BadTarget(f"{label}, animation {number} has no words: the voice has nothing to say there, and it has no "
                                f"`seconds` to stay silent for")
        if scene.get("announcer"):
            _check_announcer_scene(scene=scene, label=label)
    if not has_spoken_word:
        raise BadTarget("the project has no word anywhere: the voice has nothing to say, so the video has no sound to measure")


def _check_announcer_scene(scene: dict,
                           label: str) -> None:
    """Refuse by name an announcer scene that cannot be spoken as an opening, before any voice is asked."""

    opening = {"id": label, "announcer": scene["announcer"],
               "animations": [{"text": words, **{field: animation[field] for field in ANNOUNCER_ANIMATION_FIELDS if animation.get(field)}}
                              for words, animation in zip(_list_animation_words(scene), scene["animations"])]}
    try:
        announcer_opening_service.check_scene(scene=opening)
    except (AnnouncerOpeningRefused, AnnouncerStyleUnknown) as refused:
        raise BadTarget(f"{label}: {refused}") from refused


def _list_animation_words(scene: dict) -> list[str]:
    """Give me what the voice says for each animation of `scene`: its words without the mood tags."""

    return [mood_tag_utils.strip_mood_tags(text=str(animation["words"])).strip() for animation in scene["animations"]]


def _build_cue(animation: dict) -> str:
    """What happens on the screen while the animation is spoken, in a few words, from the owner's actions."""

    part_list = [f"{event['action']} {', '.join(str(name) for name in event.get('targets') or [])}".strip()
                 for event in animation.get("events") or []]

    return "; ".join(part_list) or "the scene holds"


def _build_shot_action(animation: dict) -> str:
    return " ".join(_build_cue(animation).split()[:SPOKEN_ACTION_WORDS])


def _choose_role(position: int,
                 count: int,
                 template: str) -> str:
    if template == config.AGENDA_TEMPLATE:
        return "agenda"
    if count == 1:
        return BODY_ROLE

    return OPENING_ROLE if position == 1 else SUMMARY_ROLE if position == count else BODY_ROLE


def _estimate_seconds(scene: dict) -> float:
    """Give me the scene's length before a voice exists: its words at the voice's pace, and the own seconds of each animation
    with no words."""

    words_list = _list_animation_words(scene)
    spoken_seconds = sum(len(words.split()) for words in words_list) / WORDS_PER_SECOND
    silent_seconds = sum(find_silent_seconds(animation=animation) or 0.0 for animation, words
                         in zip(scene["animations"], words_list) if not words)

    return round(spoken_seconds + silent_seconds, 1)


def _choose_followed_role(template: str) -> str:
    """A followed project plans no introduction and no summary the owner did not build: every scene is a body scene,
    except an agenda the owner placed."""

    return "agenda" if template == config.AGENDA_TEMPLATE else BODY_ROLE


def _build_outline(project: dict,
                   slug_list: list[str],
                   is_followed: bool = False) -> dict:
    scene_list = project["scenes"]
    item_list = [{"slug": slug, "index": position,
                  "role": (_choose_followed_role(scene["template"]) if is_followed
                           else _choose_role(position, len(scene_list), scene["template"])),
                  "title": scene["title"], "goal": scene["title"], "context": scene.get("context") or "",
                  "kind": scene["template"],
                  "targetSeconds": _estimate_seconds(scene), "keyTerms": [], "sourceRefs": []}
                 for position, (slug, scene) in enumerate(zip(slug_list, scene_list), start=1)]

    return {"schemaVersion": 1, "title": project["name"], "audience": "", "presenter": project.get("face") or "",
            "learningGoals": [], "introduction": None, "agenda": None, "items": item_list}


SPEAKER_KINDS = {"woman": "female", "man": "male",      # the people an animation may be given to, and their kind of voice: two people,
                 "ada": "female", "milo": "male", "bit": "female", "byte": "male",      # and the hosts of a `hosts` scene (assets/hosts/catalog.json)
                 "vex": "male", "nova": "female", "pixel": "female"}


def list_speakers_used(scene_list: list[dict]) -> list[str]:
    """Give me the people besides the narrator who say an animation of these scenes, in the order the full video gives out its voices."""

    used_set = {animation.get("speaker") for scene in scene_list for animation in scene["animations"]}

    return [name for name in SPEAKER_KINDS if name in used_set]


def _build_script_animation(animation: dict,
                            words: str,
                            is_tag_written: bool,
                            voice_take: int | None,
                            voice_speed: float) -> dict:
    """Give me an animation of the script from the owner's animation and its words without tags. When the person writes the
    mood tags (no personality chosen, or Custom) and the animation holds some, it also gets a part for each mood, and its own
    mood is the first part's. It is spoken in its own take, else the project's `voice_take`, at the project's
    `voice_speed`."""

    mood = animation.get("mood") if animation.get("mood") in MOODS else DEFAULT_MOOD
    script_animation = {"text": words, "cue": _build_cue(animation), "mood": mood, "speaker": _read_speaker(animation),
                        "term": "", "repeat": 1,
                        "hold": min(MAX_HOLD_SECONDS, max(0.0, float(animation.get("hold") or 0.0)))}
    if animation.get("moodByHand"):
        script_animation["moodByHand"] = True               # the person chose this mood: no personality changes it
    own_take = find_take(animation=animation)
    take = own_take if own_take is not None else voice_take
    if take is not None:
        script_animation["take"] = take                     # a ZONOS3-Mini voice speaks the line in this take (its seed)
    if voice_speed != 1.0:
        script_animation["speed"] = voice_speed             # the line is spoken at the voice's pace times this
    written = str(animation["words"])
    if not words:                                           # an animation with no words is silent for its own seconds
        script_animation["silentSeconds"] = find_silent_seconds(animation=animation)
    elif is_tag_written and mood_tag_utils.has_mood_tags(text=written):
        segment_list = mood_tag_utils.split_mood_segments(text=written, first_mood=mood)
        script_animation["moodSegments"] = segment_list
        script_animation["mood"] = segment_list[0]["mood"]
    for field in ANNOUNCER_ANIMATION_FIELDS:                # a line of an announcer opening: its kind, the name to shout, how it is spelled
        if animation.get(field):
            script_animation[field] = animation[field]
    # the real person's own voice in place of a spoken line (`resource:<file>@<from>-<to>`): its words become the
    # subtitles, in quotation marks, and no voice model speaks them
    if animation.get("recording"):
        script_animation["recording"] = str(animation["recording"])
    if animation.get("subtitle"):                           # a video spoken in one language and read in another
        script_animation["subtitle"] = str(animation["subtitle"])

    return script_animation


def _build_script(project: dict,
                  slug_list: list[str]) -> dict:
    personality = str(project.get("personality") or "")
    is_tag_written = not voice_personality_service.is_personality(name=personality)     # none chosen, or Custom: the person's tags speak
    voice_take = find_voice_take(take=project.get("voiceTake"))
    voice_speed = find_voice_speed(speed=project.get("voiceSpeed"))
    scene_list = []
    for slug, scene in zip(slug_list, project["scenes"]):
        word_animation_list = zip(_list_animation_words(scene), scene["animations"])
        animation_list = [_build_script_animation(animation=animation,
                                                  words=words,
                                                  is_tag_written=is_tag_written,
                                                  voice_take=voice_take,
                                                  voice_speed=voice_speed)
                          for words, animation in word_animation_list]
        script_scene = {"id": slug, "animations": animation_list}
        if scene.get("announcer"):
            script_scene["announcer"] = scene["announcer"]       # its animations are the lines of an announcer opening
        scene_list.append(script_scene)
    character_list = [{"id": name, "name": name.capitalize(), "voice": SPEAKER_KINDS[name], "language": "", "face": ""}
                      for name in list_speakers_used(scene_list=scene_list)]

    return {"schemaVersion": 1, "characters": character_list, "scenes": scene_list}


def _read_speaker(animation: dict) -> str:
    """Give me who says an animation: a person the page offers ("woman", "man", a host of the scene), else the narrator."""

    return animation.get("speaker") if animation.get("speaker") in SPEAKER_KINDS else "narrator"


def _build_direction(project: dict,
                     slug_list: list[str]) -> dict:
    scene_list = []
    for slug, scene in zip(slug_list, project["scenes"]):
        shot_list = [{"animation": number, "on_screen": [], "action": _build_shot_action(animation), "layout": "small",
                      "partner": ""} for number, animation in enumerate(scene["animations"], start=1)]
        direction = {"id": slug, "template": scene["template"], "shots": shot_list}
        if scene.get("style"):
            direction["style"] = scene["style"]             # this scene's own look, over the project's
        if scene.get("screenFilter"):
            direction["screen_filter"] = scene["screenFilter"]      # this scene's own filter, such as "old_screen"
        if scene.get("musicInPauses") == "up":
            direction["music_in_pauses"] = "up"                     # the music rises where nobody speaks in this scene
        if scene.get("sounds"):
            direction["sounds"] = scene["sounds"]                   # the sounds this scene's picture makes, each at its moment
        scene_list.append(direction)

    direction = {"schemaVersion": 1, "style": project.get("style") or "dark", "music": project.get("music") or "",
                 "cast": [], "scenes": scene_list}
    if project.get("styleColours"):
        direction["styleColours"] = project["styleColours"]         # the colours the project changed, such as its accent
    if project.get("screenFilter"):
        direction["screen_filter"] = project["screenFilter"]        # a filter over every scene, such as "old_screen"
    if project.get("voiceEffect"):
        direction["voiceEffect"] = project["voiceEffect"]           # a treatment on the voice, such as "cyberpunk"
    if project.get("musicRecordings"):                               # the person's own recordings as the background music
        direction["musicRecordings"] = [recording_music_service.read_file_name(recording) for recording in project["musicRecordings"]]
    sound_set = find_sound_set(project)
    if sound_set:
        direction["soundSet"] = sound_set                           # the video's sound effects, such as "arcade"

    return direction


def find_sound_set(project: dict) -> str:
    """Give me the id of the project's set of sound effects: the silent one when its playbook, style or type has no sound
    effects (`no_sound_effects` in its workflow), else the set the project chose, or "" for the standard one."""

    if project.get("playbook"):
        workflow, _, _ = _compile_project_workflow(project)
        if workflow is not None and workflow.design.get(NO_SOUND_EFFECTS_SETTING):
            return sound_effect_service.SILENT_SOUND_SET

    return str(project.get("soundSet") or "")


def _build_avatar_look(project: dict,
                       scene: dict) -> dict:
    """The scene's avatar as the render and the assembly read it: its shape, face and place, and whether the place is
    d2v's own presenter place (a scene keeping it is drawn as any presenter's scene is)."""

    avatar = scene.get("avatar") or {}
    shape = avatar.get("shape") or avatar_look_service.NO_AVATAR
    if shape not in avatar_look_service.SHAPES:
        raise BadTarget(f"scene {scene.get('title')!r} has the avatar shape {shape!r}, not one of "
                        f"{', '.join(avatar_look_service.SHAPES)}")
    if shape == avatar_look_service.NO_AVATAR:
        return {"shape": shape}
    is_tall = KINDS_TO_FORMAT[project["kind"]] == video_format.SHORTS
    corner = avatar.get("corner") or avatar_look_service.find_default_corner(is_tall)
    size = avatar.get("size") or "small"
    if corner not in avatar_look_service.CORNERS or size not in avatar_look_service.SIZES:
        raise BadTarget(f"scene {scene.get('title')!r} has the avatar corner {corner!r} and size {size!r}: the corners "
                        f"are {', '.join(avatar_look_service.CORNERS)} and the sizes {', '.join(avatar_look_service.SIZES)}")
    face = avatar.get("face") or project.get("face") or config.settings.presenter.default_face
    place = avatar_look_service.find_avatar_place(is_tall=is_tall, corner=corner, size=size)

    return {"shape": shape, "face": face, "corner": corner, "size": size, "place": list(place),
            "isDefault": avatar_look_service.is_default_look(is_tall=is_tall, corner=corner, size=size)}


def _build_scene_spec(scene: dict) -> dict:
    """The scene in d2v's own shape (`VisualSpec`): the title is its header, the tool's data its `web_data`, and each
    animation's events its actions on that animation."""

    animation_list = [{"animation": number, "events": list_animation_events(animation=animation)} for number, animation in enumerate(scene["animations"], start=1)]
    spec = VisualSpec(template=scene["template"], header=find_scene_header(scene=scene),
                      header_line=scene.get("titleLine") or "", web_data=scene.get("data") or {}, animations=animation_list)

    return spec.model_dump(mode="json")


def _write_plan_files(project: dict,
                      output_root: Path,
                      slug_list: list[str],
                      face_list: list[str],
                      is_followed: bool) -> None:
    """Write the project's outline, script, direction and each scene's spec into the run folder `output_root`."""

    outline = _build_outline(project, slug_list, is_followed)
    outline["presenter"] = face_list[0] if face_list else ""
    json_store_utils.write_json(output_root / output_contract.LOOP_ITEMS_FILE, outline)
    json_store_utils.write_json(output_root / output_contract.SCRIPT_FILE, _build_script(project, slug_list))
    json_store_utils.write_json(output_root / output_contract.DIRECTION_FILE, _build_direction(project, slug_list))
    for slug, scene in zip(slug_list, project["scenes"]):
        record_path = output_root / output_contract.ITEMS_DIR_NAME / f"{slug}.json"
        json_store_utils.write_json(record_path, _build_scene_spec(scene))


def check_project(project: dict) -> None:
    """Refuse by name what no video can follow: a tool d2v lacks, an animation with no words, a Short's tool that does not
    fit the tall frame, an avatar shape, corner or size that does not exist, a drawn picture no fresh critic accepted, a
    workflow's scene with no context, a setting (the music) its playbook sets otherwise, an opening its style asks for that
    is missing, a title its playbook never shows, a file with no credit, a scene's data its tool cannot take, the opening's
    quotation shown or said again, a script that does not say how it holds together, an Oscar said over a wall of records."""

    _check_scenes(project)
    refusal_list = unchosen_picture_service.list_unchosen_picture_refusals(project) \
        + list_tall_template_refusals(project) + list_tool_use_refusals(project) + list_drawn_picture_refusals(project) \
        + list_right_to_left_refusals(project) \
        + list_recording_scene_refusals(project) + list_recording_length_refusals(project) + list_scene_context_refusals(project) + list_playbook_design_refusals(project) \
        + list_camera_move_refusals(project) + list_camera_swing_refusals(project) \
        + list_start_intro_refusals(project) + list_drawn_opening_refusals(project) + list_drawing_look_refusals(project) \
        + list_drawn_cast_refusals(project) \
        + list_closing_question_refusals(project) + list_video_style_refusals(project) + list_scene_title_refusals(project) \
        + list_missing_credit_refusals(project) + list_music_refusals(project) + placed_sound_service.list_refusals(project) \
        + recording_music_service.list_refusals(project) + record_player_sound_service.list_refusals(project) + list_scene_data_refusals(project) \
        + list_repeated_quotation_refusals(project) + list_script_validation_refusals(project) + list_finding_words_refusals(project) \
        + award_wall_service.list_refusals(project["scenes"])
    if refusal_list:
        raise BadTarget("; ".join(refusal_list))
    for scene in project["scenes"]:
        _build_avatar_look(project, scene)


def list_music_refusals(project: dict) -> list[str]:
    """Give me the project's music when the sound library holds no track of that id, in one sentence that names its ids."""

    music = str(project.get("music") or "")
    if not music:
        return []
    try:
        music_bed_service.find_music_track(music)
    except music_bed_service.MusicTrackUnknown as unknown:
        return [f"the project's music: {unknown}"]

    return []


def list_tool_use_refusals(project: dict) -> list[str]:
    """Give me why the project uses one tool too much (constitution rule 37), one sentence per fault: a tool that builds more
    scenes than the video's size allows, two scenes in a row built by the same tool, more brush circles than one, more
    blurred sweeps between photos than one."""

    scene_list = project["scenes"]
    tool_list = [scene.get("template") for scene in scene_list]
    limit = max(MIN_SCENES_OF_ONE_TOOL, len(scene_list) // SCENES_PER_EXTRA_TOOL_USE)
    refusal_list = [f"the tool {tool} builds {tool_list.count(tool)} of the {len(scene_list)} scenes, more than {limit}: no tool is "
                    "used too much in one video (constitution rule 37); put the events on one reel, or choose other tools"
                    for tool in dict.fromkeys(tool_list) if tool_list.count(tool) > limit]
    refusal_list += [f"scenes {before.get('title')!r} and {after.get('title')!r} follow each other with the same tool "
                     f"{after.get('template')}: two scenes in a row never share a tool (constitution rule 37)"
                     for before, after in zip(scene_list, scene_list[1:]) if before.get("template") == after.get("template")]
    circle_count = sum(1 for scene in scene_list if scene.get("template") == "brush_photo"
                       for animation in scene.get("animations", []) for event in animation.get("events", [])
                       if event.get("action") == "circle")
    if circle_count > MAX_BRUSH_CIRCLES:
        refusal_list.append(f"the brush paints {circle_count} circles: at most {MAX_BRUSH_CIRCLES} in a whole video "
                            "(constitution rule 37)")
    refusal_list += _list_photo_sweep_refusals(project)

    return refusal_list


def _list_photo_sweep_refusals(project: dict) -> list[str]:
    """Give me why the video sweeps from photo to photo too often (constitution rule 37), in one sentence that names the scenes;
    nothing for a style whose life scene keeps its sweeps (`photo_sweeps_kept` in its workflow's design settings)."""

    sweep_dict = {}                                          # each scene with sweeps, and how many: every stop after its first photo
    for scene in project["scenes"]:
        if scene.get("template") != PHOTO_SWEEP_TOOL:
            continue
        stop_count = sum(1 for animation in scene.get("animations", []) for event in animation.get("events", [])
                         if event.get("action") == PHOTO_SWEEP_ACTION)
        if stop_count > 1:
            sweep_dict[str(scene.get("id") or scene.get("title"))] = stop_count - 1
    sweep_count = sum(sweep_dict.values())
    if sweep_count <= MAX_PHOTO_SWEEPS:
        return []
    workflow = _compile_project_workflow(project)[0] if project.get("playbook") else None
    if workflow is not None and workflow.design.get(PHOTO_SWEEPS_KEPT_SETTING):
        return []

    return [f"the blurred sweep from one photo to the next comes {sweep_count} times (scene {', '.join(sweep_dict)}): at most "
            f"{MAX_PHOTO_SWEEPS} in a whole video (constitution rule 37); show the photos with another tool"]


def list_right_to_left_refusals(project: dict) -> list[str]:
    """Give me each scene whose tool would write its Arabic words in the wrong order, one sentence each."""

    refusal_list = []
    for scene in project["scenes"]:
        data = scene.get("data") or {}
        word_text = json.dumps([data.get(field) for field in QUOTED_WORD_FIELDS], ensure_ascii=False)
        if scene.get("template") not in RIGHT_TO_LEFT_TOOLS and subtitle_image_service.ARABIC_LETTER_PATTERN.search(word_text):
            refusal_list.append(f"the scene {scene.get('id')!r} writes Arabic words with the tool {scene.get('template')}, which places "
                                "words left to right: choose one of " + ", ".join(sorted(RIGHT_TO_LEFT_TOOLS))
                                + ", or make its drawing right to left (`renderer_web/kit/right_to_left.mjs`)")

    return refusal_list


def list_empty_opening_refusals(project: dict) -> list[str]:
    """Give me each scene whose first animation has no event, one sentence each, so the build refuses it before any scene is drawn
    rather than at that scene's own drawing."""

    return [f"the scene {scene.get('id')!r} shows nothing in its first animation: give that animation an event, the scene's first "
            "picture, move or word"
            for scene in project["scenes"]
            if scene.get("template") not in SHOWN_FROM_START_TOOLS and scene.get("animations") and not scene["animations"][0].get("events")]


def list_unknown_action_refusals(project: dict) -> list[str]:
    """Give me each event whose action its scene's tool does not have, one sentence per scene and action, so the build refuses
    it before the voice is spoken rather than at the drawing."""

    contract_by_tool = web_template_contract_service.load_web_template_contracts()
    refusal_list = []
    for scene in project["scenes"]:
        contract = contract_by_tool.get(scene.get("template"))
        if contract is None:
            continue
        unknown_list = list(dict.fromkeys(str(event.get("action")) for animation in scene.get("animations", [])
                                          for event in animation.get("events", []) if event.get("action") not in contract.actions))
        refusal_list += [f"scene {scene.get('title')!r} uses the action `{action}`, which the tool {scene.get('template')} does not "
                         f"have; its actions are: {', '.join(contract.actions)}" for action in unknown_list]

    return refusal_list


def _find_recording_start(recording: str) -> float | None:
    """Give me the second a sentence's recording (`resource:<file>@<from>-<to>`) starts at in its file, None when it names none."""

    _, _, seconds_text = recording.partition("@")
    start_text = seconds_text.partition("-")[0]
    try:
        return float(start_text)
    except ValueError:
        return None


def _list_tv_clip_faults(scene: dict) -> list[str]:
    """Give me what is wrong in one TV clip scene: a clip that plays under the voice, out of step with its sound, or twice heard."""

    data = scene.get("data") or {}
    waiting_clip_list = list(data.get("clips") or [])
    clip_start = float(data.get("clip_start") or 0)
    fault_list = []
    for animation in scene.get("animations", []):
        # a `next` brings in the clip it names (none: the next one waiting), which plays from its own second unless a pause holds it
        is_played = False
        for event in animation.get("events", []):
            if event.get("action") == "next" and waiting_clip_list:
                target_list = event.get("targets") or [waiting_clip_list[0].get("id")]
                shown_clip = next((clip for clip in waiting_clip_list if clip.get("id") == target_list[0]), waiting_clip_list[0])
                waiting_clip_list.remove(shown_clip)
                clip_start = float(shown_clip.get("clip_start") or 0)
                is_played = True
            elif event.get("action") == "play":
                is_played = True
            elif event.get("action") == "pause":
                is_played = False
        recording = str(animation.get("recording") or "")
        if is_played and str(animation.get("words") or "").strip() and not recording and not data.get("film_sound"):
            fault_list.append(f"the clip plays at {animation.get('words')!r}, while the voice speaks: the person on the TV "
                              "talks with no sound; play it at the sentence that carries its own sound")
        if recording and data.get("film_sound"):
            fault_list.append("the clip's sound is heard twice, from `film_sound` and from the sentence's recording: keep one")
        recording_start = _find_recording_start(recording)
        if is_played and recording_start is not None and abs(recording_start - clip_start) > RECORDING_STEP_TOLERANCE_SECONDS:
            fault_list.append(f"the clip's picture starts at second {clip_start:g} and its sound at second {recording_start:g}: "
                              f"start the picture where the sound starts (`clip_start` {recording_start:g})")

    return fault_list


def list_recording_scene_refusals(project: dict) -> list[str]:
    """Give me every TV clip that plays while the voice speaks, or whose picture and sound are out of step (constitution rule 33)."""

    refusal_list = []
    for scene in project["scenes"]:
        if scene.get("template") != "screen_recording" or (scene.get("data") or {}).get("layout") != "tv":
            continue
        refusal_list += [f"scene {scene.get('title')!r}: {fault} (constitution rule 33)" for fault in _list_tv_clip_faults(scene)]

    return refusal_list


def list_recording_length_refusals(project: dict) -> list[str]:
    """Give me every recording cut the voice step would refuse for its length, by its scene, before anything is spoken."""

    refusal_list = []
    for scene in project["scenes"]:
        for animation in scene.get("animations", []):
            recording = str(animation.get("recording") or "")
            fault = narration_service.find_recording_length_fault(recording=recording) if recording else ""
            if fault:
                refusal_list.append(f"scene {scene.get('title')!r}: {fault}")

    return refusal_list


def _is_drawn(picture: dict) -> bool:
    """Tell me whether an image model made the project's picture `picture`: it says so, or its credit names a model."""

    return bool(picture.get("drawn")) or str(picture.get("credit") or "").startswith(DRAWN_PICTURE_CREDITS)


def _is_kept_as_best_of_tries(review: dict) -> bool:
    """Tell me whether `review` records a picture kept as the best of its tries: six tries or more, each with its score
    or the maker's reason to refuse it, and the line naming who chose this one and why."""

    tries = review.get("best_of_tries")
    if not isinstance(tries, int) or tries < DRAWING_MAX_TRIES:
        return False
    try_list = review.get("try_scores") or []
    are_all_recorded = len(try_list) >= tries and all(
        isinstance(line.get("score"), (int, float)) or str(line.get("refused_by_maker") or "").strip()
        for line in try_list)

    return are_all_recorded and bool(str(review.get("rule_42") or "").strip())


def _find_drawing_pass_fault(picture: dict,
                             picture_dict: dict[str, dict]) -> str:
    """Give me what is missing from the prompt passes, the maker's own check, the critics' checks and the reference photo
    of the drawn picture `picture` (picture-protocol.md, parts 3 to 8), in a few words; empty when nothing is.
    `picture_dict` holds the project's pictures by file."""

    review = picture.get("review") or {}
    prompt_list = [prompt for prompt in review.get("prompt_passes") or [] if str(prompt).strip()]
    answer_dict = {line.get("question"): line for line in review.get("self_check") or []}
    missing_question_list = [name for name in DRAWING_SELF_CHECK_QUESTIONS
                             if name not in answer_dict or not str(answer_dict[name].get("answer") or "").strip()]
    is_best_of_all_tries = _is_kept_as_best_of_tries(review)   # its failed checks are known and kept
    failed_question_list = [name for name in DRAWING_SELF_CHECK_QUESTIONS
                            if name in answer_dict and answer_dict[name].get("passed") is not True
                            and (not is_best_of_all_tries or name in BEST_OF_TRIES_NEVER_KEPT_QUESTIONS)]
    check_dict = {check.get("pass"): check for check in review.get("checks") or []}
    missing_check_list = [name for name in DRAWING_CHECK_PASSES
                          if name not in check_dict or not str(check_dict[name].get("critic_saw") or "").strip()]
    failed_check_list = [name for name in DRAWING_CHECK_PASSES
                         if name in check_dict and check_dict[name].get("passed") is not True
                         and (not is_best_of_all_tries or name in BEST_OF_TRIES_NEVER_KEPT_CHECKS)]
    reference = picture_dict.get(str(picture.get("reference") or "")) or {}

    # 1. the prompt is written and improved twice before the picture is drawn
    if len(prompt_list) < DRAWING_PROMPT_PASSES:
        return (f"has {len(prompt_list)} prompt passes in its review's `prompt_passes`, and a drawing's prompt is written, "
                f"then improved twice, {DRAWING_PROMPT_PASSES} in all, before it is drawn")
    # 2. its maker looks at it first and answers the protocol's questions about it, before any critic sees it
    if missing_question_list:
        return (f"has no answer to its maker's question {missing_question_list[0]!r} in its review's `self_check`, and "
                f"the maker answers {', '.join(DRAWING_SELF_CHECK_QUESTIONS)} about every drawing before a critic sees it")
    if failed_question_list:
        return (f"failed its maker's own question {failed_question_list[0]!r}: draw it again from a prompt changed for "
                f"what failed")
    # 3. fresh critics check the picture, one against its prompt and the others for one question each
    if missing_check_list:
        return (f"has no check {missing_check_list[0]!r} with what its critic saw in its review's `checks`, and every "
                f"drawing is checked {len(DRAWING_CHECK_PASSES)} times: {', '.join(DRAWING_CHECK_PASSES)}")
    if failed_check_list:
        return (f"failed its check {failed_check_list[0]!r}: draw it again from a new prompt, or after "
                f"{DRAWING_MAX_TRIES} tries write `best_of_tries`, `try_scores` and `rule_42` (picture-protocol.md part 7)")
    if review.get("law_level") in REFUSED_LAW_LEVELS:
        return f"is rated {review['law_level']} by the copyright review, above what passes: change or leave out the picture"
    # 4. code copies nobody's hair, head or build from a photo, so a drawing made by code shows no real person
    if picture.get("person") and str(picture.get("credit") or "").startswith(CODE_DRAWN_CREDIT):
        return ("shows the video's person and was drawn by code, which copies nobody's hair, head or build from a photo: "
                "draw the person with a picture model that takes a free photo of them as its reference")
    # 5. a drawing of the video's person is drawn from a real photo of them, so their hair, head, height and build are theirs
    if picture.get("person") and (not reference or _is_drawn(reference)):
        return ("shows the video's person and names no real photo of them in `reference`: draw the person from a free "
                "photo of them given to a picture model that takes a reference picture, so the hair, the head, the "
                "height and the build are theirs")

    return ""


def _find_negative_strip_only_files(project: dict) -> set[str]:
    """Give me the files the project shows only in sketch strips of the negative look: the owner, of such a strip, "Since
    they are this negative effect, so you don't need a critic"."""

    strip_file_set: set[str] = set()
    elsewhere_file_set: set[str] = set()
    for scene in project.get("scenes") or []:
        is_negative_strip = scene.get("template") == "sketch_strip" and (scene.get("data") or {}).get("look") == "negative"
        file_list = _list_resource_files(scene)
        if is_negative_strip:
            strip_file_set.update(file_list)
        else:
            elsewhere_file_set.update(file_list)

    return strip_file_set - elsewhere_file_set


def list_drawn_picture_refusals(project: dict) -> list[str]:
    """Give me every drawn picture of the project that no fresh critic accepted (constitution rule 42), or that lacks its
    prompt passes, its maker's own check, its critics' checks or its person's reference photo, one sentence each."""

    picture_dict = {str(picture.get("file")): picture for picture in project.get("pictures") or []}
    negative_strip_only_set = _find_negative_strip_only_files(project)
    refusal_list = []
    for picture in project.get("pictures") or []:
        review = picture.get("review") or {}
        if not _is_drawn(picture):
            continue
        if str(picture.get("file")) in negative_strip_only_set:
            continue
        pass_fault = _find_drawing_pass_fault(picture=picture, picture_dict=picture_dict) if review else ""
        if not picture.get("drawn"):
            fault = "is not marked `drawn: true`, though its credit names an image model"
        elif not review:
            fault = "has no review"
        elif not str(review.get("critic_saw") or "").strip():
            fault = "has a review with no words of what the critic saw"
        elif review.get("accepted") is not True:
            fault = f"was rejected by its critic, who saw {review.get('critic_saw')!r}"
        elif pass_fault:
            fault = pass_fault
        else:
            continue
        refusal_list.append(f"the drawn picture {picture.get('file')!r} {fault}: a drawn picture goes into a video only after "
                            "a fresh critic accepts it (constitution rule 42)")

    return refusal_list


def _list_resource_files(value: object) -> list[str]:
    """Give me the name of every file `value` (a scene, a list, a text) shows or plays as `resource:<file>`, in order."""

    if isinstance(value, dict):
        return [name for part in value.values() for name in _list_resource_files(part)]
    if isinstance(value, list):
        return [name for part in value for name in _list_resource_files(part)]
    if isinstance(value, str) and value.startswith(RESOURCE_PREFIX):
        return [value.removeprefix(RESOURCE_PREFIX).partition("@")[0]]

    return []


def list_missing_credit_refusals(project: dict) -> list[str]:
    """Give me every file a scene of a workflow's project shows or plays with no credit in its `pictures` (constitution rule
    29), one sentence each: the video's description names its credits from there."""

    if not project.get("playbook"):
        return []
    credited_set = {picture.get("file") for picture in project.get("pictures") or [] if str(picture.get("credit") or "").strip()}
    used_file_list = list(dict.fromkeys(_list_resource_files(project["scenes"])))

    return [f"the file {name!r} has no credit: add it to the project's `pictures` with its author, licence and source link, "
            "since the published video's description must name it (constitution rule 29)"
            for name in used_file_list if name not in credited_set]


def list_repeated_photo_refusals(project: dict,
                                 media_dir: Path) -> list[str]:
    """Give me every photo the project shows more often than constitution rule 28 lets it, one sentence each; `media_dir`
    holds the project's pictures."""

    dive_scene_list = [scene for scene in project["scenes"] if scene.get("template") == "place_dive"]
    space_set = set(_list_resource_files(dive_scene_list))
    photo_data_list = [{key: value for key, value in (scene.get("data") or {}).items()
                        if key not in NO_PHOTO_KEYS_BY_TEMPLATE.get(scene.get("template"), ())}
                       for scene in project["scenes"]]

    return photo_repeat_service.list_refusals(used_file_list=_list_resource_files(photo_data_list),
                                              picture_list=project.get("pictures") or [],
                                              space_set=space_set,
                                              media_dir=media_dir)


def list_flat_space_picture_refusals(project: dict,
                                     media_dir: Path) -> list[str]:
    """Give me every picture from space of a fall onto a place that holds a large area of one single colour, one sentence each;
    `media_dir` holds the project's pictures."""

    dive_scene_list = [scene for scene in project["scenes"] if scene.get("template") == DIVE_TEMPLATE]

    return space_picture_service.list_refusals(used_file_list=_list_resource_files(dive_scene_list), media_dir=media_dir)


def list_banded_clip_refusals(project: dict,
                              media_dir: Path) -> list[str]:
    """Give me every clip a scene plays over the whole frame whose own picture carries empty bands at two opposite sides
    that show in the project's frame (constitution rule 4), one sentence each; `media_dir` holds the project's clips. A
    screen recording shown by a game tool is not looked at: that tool cuts the game's own area out of it. When the
    project's style sets `films_fill_the_frame`, a film a scene plays over the whole video is refused too when its shape
    is not the video's, since the tool then shows it with a band beside it."""

    width, height = project["resolution"]
    footage_scene_list = [scene for scene in project["scenes"] if scene.get("template") in WHOLE_FRAME_CLIP_TOOLS]
    refusal_list = clip_band_service.list_refusals(used_file_list=_list_resource_files(footage_scene_list),
                                                   media_dir=media_dir,
                                                   frame_aspect=width / height)
    workflow, setting_source_dict, _ = _compile_project_workflow(project) if project.get("playbook") else (None, {}, "")
    if workflow is None or not workflow.design.get(FILMS_FILL_SETTING):
        return refusal_list
    for scene in project["scenes"]:
        data = scene.get("data") or {}
        film_name_list = _list_resource_files(data.get("src"))
        if scene.get("template") != FILM_TOOL or data.get("layout", FILM_WHOLE_LAYOUT) != FILM_WHOLE_LAYOUT or not film_name_list:
            continue
        shape_words = clip_band_service.find_shape_fault(clip_path=media_dir / film_name_list[0],
                                                         crop=data.get("crop"),
                                                         frame_aspect=width / height)
        if shape_words:
            refusal_list.append(f"the scene {scene.get('id')!r} plays the film {film_name_list[0]!r} over the whole video, "
                                f"and the film is {shape_words}, so it stands between two bands, while "
                                f"{setting_source_dict[FILMS_FILL_SETTING]} fills the frame with every film: cut a copy of "
                                f"the film to the video's shape, or set the scene's `crop` to a part of that shape")

    return refusal_list


def list_scene_context_refusals(project: dict) -> list[str]:
    """Give me every scene of a project a workflow made (it names its `playbook`) that has no context (constitution rule
    43), one sentence each."""

    if not project.get("playbook"):
        return []
    refusal_list = []
    for scene in project["scenes"]:
        if not str(scene.get("context") or "").strip():
            refusal_list.append(f"the scene {scene.get('id')!r} has no context: say what the viewer already knows when it "
                                "starts that makes it make sense, and the earlier scene it follows from (constitution "
                                "rule 43)")

    return refusal_list


def _find_setting_sources(context_dir: Path,
                          playbook: str,
                          video_style: str,
                          video_type: str,
                          design: dict) -> dict[str, str]:
    """Give me, for each design setting of a workflow that builds, the level it comes from in words a person reads ("the
    playbook who-is", "the style who-is-actor", "the type vacation of the style who-is-place"): the lowest level that
    changed it."""

    level_list = [(f"the playbook {playbook}", {"playbook": playbook})]
    if video_style:
        level_list.append((f"the style {video_style}", {"playbook": playbook, "style": video_style}))
    if video_type:
        level_list.append((f"the type {video_type} of the style {video_style}", {"playbook": playbook, "style": video_style, "video_type": video_type}))
    source_dict = {}
    parent_design: dict = {}
    for level_words, names in level_list:
        level_design = workflow_compile_service.compile_workflow(context_dir=context_dir, **names).design
        for name in design:
            if name in level_design and level_design.get(name) != parent_design.get(name):
                source_dict[name] = level_words
        parent_design = level_design

    return source_dict


def _compile_project_workflow(project: dict) -> tuple[CompiledWorkflowSpec | None, dict[str, str], str]:
    """Give me the workflow of the project's playbook, style and type, which every check of a design setting reads, the
    level each of its design settings comes from in words a person reads, and ""; or None, {} and the one sentence that
    says why the project's names cannot be built into one."""

    playbook = str(project.get("playbook") or "")
    video_style = str(project.get("videoStyle") or "")
    video_type = str(project.get("videoType") or "")
    context_dir = config.AGENT_CONTEXT_DIR
    if video_type and not video_style:
        return None, {}, f"the project names the type {video_type!r} but no style: set `videoStyle` to the style the type belongs to"
    if video_style and workflow_compile_service.find_style_playbook(context_dir=context_dir, style=video_style) is None:
        style_names = ", ".join(workflow_compile_service.list_playbook_styles(context_dir=context_dir, playbook=playbook))
        return None, {}, (f"the project's `videoStyle` is {video_style!r}, and there is no style of that name: set it to one of "
                          f"the playbook {playbook}'s styles ({style_names})")
    if video_type:
        type_name_list = [known["name"] for known in workflow_compile_service.list_style_types(context_dir=context_dir, style=video_style)]
        if not type_name_list:
            return None, {}, f"the project's type is {video_type!r}, while the style {video_style} has no types: leave `videoType` empty"
        if video_type not in type_name_list:
            return None, {}, (f"the project's type is {video_type!r}, while the style {video_style} has only the types "
                              f"{', '.join(type_name_list)}: set `videoType` to one of them, or leave it empty for the style as it is")
    try:
        workflow = workflow_compile_service.compile_workflow(context_dir=context_dir,
                                                             playbook=playbook,
                                                             style=video_style,
                                                             video_type=video_type)
    except WorkflowRefused as error:
        return None, {}, f"the project's `videoStyle` is {video_style!r}: {error}"
    setting_source_dict = _find_setting_sources(context_dir=context_dir,
                                                playbook=playbook,
                                                video_style=video_style,
                                                video_type=video_type,
                                                design=workflow.design)

    return workflow, setting_source_dict, ""


def _keeps_accepted_look(project: dict) -> bool:
    """Tell me whether this project is another version of a video that was accepted in an earlier look, as its `lookKeptWhy` says."""

    return bool(str(project.get(LOOK_KEPT_REASON) or "").strip())


def _list_tag_look_refusals(scene_list: list[dict],
                            tag_look: str,
                            setting_source: str) -> list[str]:
    """Give me one sentence that names every scene whose tool draws a year, date or name tag in another look than `tag_look`."""

    contract_by_tool = web_template_contract_service.load_web_template_contracts()
    wrong_id_list = []
    for scene in scene_list:
        contract = contract_by_tool.get(str(scene.get("template") or ""))
        tag_schema = contract.data_schema.get("properties", {}).get("tag", {}) if contract else {}
        is_look_chosen = "look" in tag_schema.get("properties", {})
        if is_look_chosen and ((scene.get("data") or {}).get("tag") or {}).get("look") != tag_look:
            wrong_id_list.append(str(scene.get("id")))
    if not wrong_id_list:
        return []

    return [f"the scene(s) {', '.join(wrong_id_list)} draw their tags in another look, while {setting_source} gives every tag of its "
            f"videos the look `{tag_look}`: write `\"tag\": {{\"look\": \"{tag_look}\"}}` into the data of each. Another version of a video "
            f"that was accepted in an earlier look names that video in the project's `{LOOK_KEPT_REASON}` instead"]


def has_caption_box(project: dict) -> bool:
    """Tell me whether the spoken words stand in a dark box on the picture: yes, unless the project's playbook, style or type sets
    `words_without_box`. Another version of a video accepted in an earlier look keeps the box."""

    if not project.get("playbook") or _keeps_accepted_look(project):
        return True
    workflow, _, _ = _compile_project_workflow(project)

    return workflow is None or not workflow.design.get(WORDS_WITHOUT_BOX_SETTING)


def list_playbook_design_refusals(project: dict) -> list[str]:
    """Give me every setting of the project (its voice, its missing music) that goes against what its playbook's, style's
    and type's workflow sets for every video of it, one sentence each; a project with no playbook sets its own."""

    playbook = str(project.get("playbook") or "")
    if not playbook:
        return []
    workflow, setting_source_dict, _ = _compile_project_workflow(project)
    if workflow is None:                          # the style check says why, once
        return []
    refusal_list = [f"the project's {name} is {project[name]!r}, while {setting_source_dict[name]} sets {wanted!r} for "
                    f"every video of it: set it to {wanted!r}"
                    for name, wanted in workflow.design.items() if name in project and project[name] != wanted]
    has_own_music = len(project.get("musicRecordings") or []) > 1      # the person's own recordings play under the whole video
    if workflow.design.get(BACKGROUND_MUSIC_SETTING) and not project.get("music") and not has_own_music:
        refusal_list.append(f"the project has no background music, while {setting_source_dict[BACKGROUND_MUSIC_SETTING]} asks "
                            f"every video of it for music that fits its person: set the project's music to a track of the "
                            f"sound library, or make a new one")
    if workflow.design.get(NO_SOUND_EFFECTS_SETTING) and project.get("soundSet") not in (None, "", sound_effect_service.SILENT_SOUND_SET):
        refusal_list.append(f"the project asks for the sound effects {project['soundSet']!r}, while "
                            f"{setting_source_dict[NO_SOUND_EFFECTS_SETTING]} has none in every video of it: take `soundSet` out of the project")
    if workflow.design.get(PLAIN_NARRATOR_SETTING):
        moody_list = [f"{scene.get('id')} ({animation['mood']!r})" for scene in project["scenes"]
                      for animation in scene.get("animations", [])
                      if animation.get("words", "").strip() and animation.get("mood", PLAIN_MOOD) != PLAIN_MOOD]
        if moody_list:
            refusal_list.append(f"{len(moody_list)} spoken line(s) carry a mood, while {setting_source_dict[PLAIN_NARRATOR_SETTING]} "
                                f"asks for the narrator's own plain reading in every line: set their mood to "
                                f"{PLAIN_MOOD!r} ({', '.join(moody_list[:5])})")
    scene_list = project["scenes"]
    welcome_place = WELCOME_PLACE_AFTER_FILM_STRIP if workflow.design.get(FILM_STRIP_SETTING) else WELCOME_PLACE
    if workflow.design.get(WELCOME_SETTING) and (len(scene_list) < welcome_place
                                                 or scene_list[welcome_place - 1].get("template") != WELCOME_TOOL):
        refusal_list.append(f"the video has no welcome scene right after its introduction, while "
                            f"{setting_source_dict[WELCOME_SETTING]} asks for one in every video of it: add a "
                            f"`{WELCOME_TOOL}` scene as the {PLACE_WORDS[welcome_place]} scene, with the greeting and the "
                            f"video's stops, and take the greeting out of the introduction")
    if (workflow.design.get(WELCOME_SETTING) is False and len(scene_list) >= welcome_place
            and scene_list[welcome_place - 1].get("template") == WELCOME_TOOL):
        refusal_list.append(f"the video has a welcome scene right after its introduction, while "
                            f"{setting_source_dict[WELCOME_SETTING]} asks for none in every video of it: take that "
                            f"`{WELCOME_TOOL}` scene out, and say whose story this is in one sentence as the last part of "
                            f"the introduction, with no greeting and no list of what the video will show")
    main_tool = workflow.design.get(MAIN_TOOL_SETTING)
    if main_tool:
        least_share = float(workflow.design[MAIN_SHARE_SETTING])
        main_seconds = sum(_estimate_seconds(scene) for scene in scene_list if scene.get("template") == main_tool)
        all_seconds = sum(_estimate_seconds(scene) for scene in scene_list)
        share = main_seconds / all_seconds if all_seconds else 0.0
        if share < least_share:
            refusal_list.append(f"the `{main_tool}` scenes hold {share:.0%} of the video (about {main_seconds:.0f} of "
                                f"{all_seconds:.0f} s), while {setting_source_dict[MAIN_TOOL_SETTING]} asks for at least "
                                f"{least_share:.0%}: show more of it, move by move and with wordless exchanges, and cut the "
                                f"telling around it")
    tag_look = workflow.design.get(TAG_LOOK_SETTING)
    is_look_kept = bool(tag_look) and _keeps_accepted_look(project)
    if tag_look and not is_look_kept:
        refusal_list += _list_tag_look_refusals(scene_list=scene_list, tag_look=tag_look, setting_source=setting_source_dict[TAG_LOOK_SETTING])
    left_out_tool_list = [] if is_look_kept else workflow.design.get(TOOLS_LEFT_OUT_SETTING) or []
    for tool in left_out_tool_list:
        left_out_id_list = [str(scene.get("id")) for scene in scene_list if scene.get("template") == tool]
        if left_out_id_list:
            refusal_list.append(f"the scene(s) {', '.join(left_out_id_list)} are made with `{tool}`, while "
                                f"{setting_source_dict[TOOLS_LEFT_OUT_SETTING]} makes no scene of its videos with it: make "
                                f"each with another tool of the style, or join its words to the scene before it")
    if workflow.design.get(GOODBYE_SETTING) is False:
        goodbye_list = [f"{scene.get('id')} ({animation['words'].strip()!r})" for scene in scene_list
                        for animation in scene.get("animations", [])
                        if any(phrase in str(animation.get("words") or "").lower() for phrase in GOODBYE_PHRASES)]
        if goodbye_list:
            refusal_list.append(f"{len(goodbye_list)} spoken line(s) say thanks or goodbye, while "
                                f"{setting_source_dict[GOODBYE_SETTING]} ends every video of it on its story: take the line "
                                f"out ({', '.join(goodbye_list[:5])})")

    return refusal_list


def list_camera_move_refusals(project: dict) -> list[str]:
    """Give me every camera move of a photo scene that starts under `MIN_CAMERA_HOLD_SECONDS` after the move before it,
    one sentence each. The times are counted from the words at the pace the studio plans with, before a voice exists."""

    refusal_list = []
    words_per_second = WORDS_PER_SECOND_BY_LANGUAGE.get(str(project.get("language") or ""), WORDS_PER_SECOND)
    for scene in project["scenes"]:
        move_action_list = CAMERA_MOVE_ACTIONS.get(str(scene.get("template")), ())
        scene_seconds = 0.0
        last_move = None                              # the sentence number and the start second of the move before
        for number, animation in enumerate(scene.get("animations", []), start=1):
            animation_seconds = len(str(animation.get("words") or "").split()) / words_per_second
            for event in list_animation_events(animation):
                if event.get("action") not in move_action_list:
                    continue
                move_seconds = scene_seconds + float(event.get("at") or 0.0) * animation_seconds
                if last_move is not None and move_seconds - last_move[1] < MIN_CAMERA_HOLD_SECONDS:
                    refusal_list.append(f"in the scene {scene.get('id')!r} the camera moves in sentence {last_move[0]} and "
                                        f"again {move_seconds - last_move[1]:.1f} s later in sentence {number}, so the "
                                        f"viewer sees it go somewhere and leave at once: keep one of the two moves, on "
                                        f"the part the voice names, or start them at least "
                                        f"{MIN_CAMERA_HOLD_SECONDS:.0f} seconds apart")
                last_move = (number, move_seconds)
            scene_seconds += animation_seconds

    return refusal_list


def _list_scene_camera_moves(scene: dict,
                             words_per_second: float) -> list[dict]:
    """Give me each camera move of the photo scene, in order: its `event`, the `animation` it stands in and that animation's
    `number`, and the `start` and `seconds` of its sentence at the planning pace."""

    move_list = []
    scene_seconds = 0.0
    for number, animation in enumerate(scene.get("animations", []), start=1):
        animation_seconds = len(str(animation.get("words") or "").split()) / words_per_second
        for event in animation.get("events") or []:
            if event.get("action") in CAMERA_MOVE_ACTIONS.get(str(scene.get("template")), ()):
                move_list.append({"event": event, "animation": animation, "number": number,
                                  "start": scene_seconds, "seconds": animation_seconds})
        scene_seconds += animation_seconds

    return move_list


def _find_move_second(move: dict) -> float:
    """Give me the second of the scene this camera move starts at."""

    return move["start"] + float(move["event"].get("at") or 0.0) * move["seconds"]


def _set_move_share(move: dict,
                    share: float) -> None:
    """Start this camera move at this share of its sentence, in place. What is written after it in the sentence and would now come
    before it keeps its distance to it (a year beside the part the camera goes to), and what is written before it never comes after."""

    event_list = move["animation"]["events"]
    place = next(index for index, event in enumerate(event_list) if event is move["event"])
    shift = share - float(move["event"].get("at") or 0.0)
    move["event"]["at"] = round(share, 3)
    for event in event_list[:place]:
        if event.get("at") is not None and float(event["at"]) > share:
            event["at"] = round(share, 3)
    for event in event_list[place + 1:]:
        if event.get("at") is not None and float(event["at"]) < share:
            event["at"] = round(min(LAST_EVENT_SHARE, float(event["at"]) + shift), 3)


def _space_scene_moves(scene: dict,
                       words_per_second: float) -> list[str]:
    """Set the scene's camera moves apart in place, and give me one sentence per change."""

    hold_seconds = MIN_CAMERA_HOLD_SECONDS + CAMERA_HOLD_MARGIN_SECONDS
    note_list = []
    index = 1
    while index < len(move_list := _list_scene_camera_moves(scene=scene, words_per_second=words_per_second)):
        before, move = move_list[index - 1], move_list[index]
        if _find_move_second(move) - _find_move_second(before) >= MIN_CAMERA_HOLD_SECONDS:
            index += 1
            continue

        # 1. The later move starts later, while most of its sentence is still to come.
        later_share = (_find_move_second(before) + hold_seconds - move["start"]) / move["seconds"] if move["seconds"] else 1.0
        # 2. Or the move before starts earlier, without coming too close to the one before it.
        earliest_second = before["start"] + EARLIEST_MOVE_SHARE * before["seconds"]
        if index > 1:
            earliest_second = max(earliest_second, _find_move_second(move_list[index - 2]) + hold_seconds)
        wanted_second = _find_move_second(move) - hold_seconds
        place = f"scene {scene.get('id')}, sentence"
        if later_share <= LATEST_MOVE_SHARE:
            _set_move_share(move=move, share=later_share)
            note_list.append(f"{place} {move['number']}: the camera moves later, at {later_share:.2f} of the sentence")
        elif wanted_second >= earliest_second and before["seconds"]:
            earlier_share = max(0.0, (wanted_second - before["start"]) / before["seconds"])
            _set_move_share(move=before, share=earlier_share)
            note_list.append(f"{place} {before['number']}: the camera moves earlier, at {earlier_share:.2f} of the sentence")
        elif pull_back := next((item for item in (move, before) if item["event"].get("action") == PULL_BACK_ACTION), None):
            pull_back["animation"]["events"].remove(pull_back["event"])
            note_list.append(f"{place} {pull_back['number']}: the camera does not pull back, since there is no time for it")
        else:                                         # both moves go to something the voice names: a person decides
            index += 1

    return note_list


def space_camera_moves(project: dict) -> tuple[dict, list[str]]:
    """Give me the project with the camera moves of its photo scenes at least `MIN_CAMERA_HOLD_SECONDS` apart at its language's
    pace, and one sentence for each move changed. Two moves that no change sets apart stay, and the build refuses them."""

    spaced_project = copy.deepcopy(project)
    words_per_second = WORDS_PER_SECOND_BY_LANGUAGE.get(str(project.get("language") or ""), WORDS_PER_SECOND)
    note_list = []
    for scene in spaced_project["scenes"]:
        note_list += _space_scene_moves(scene=scene, words_per_second=words_per_second)

    return spaced_project, note_list


def _list_shown_seconds(scene: dict,
                        words_per_second: float) -> list[tuple[str, float]]:
    """Give me each item the footage scene shows, in order, with the seconds it stays on the screen at the planning pace."""

    show_list = []                                    # each item with the second it takes the screen
    scene_seconds = 0.0
    for animation in scene.get("animations", []):
        spoken_seconds = len(str(animation.get("words") or "").split()) / words_per_second
        for event in list_animation_events(animation):
            if event.get("action") == "show" and event.get("targets"):
                show_list.append((str(event["targets"][0]), scene_seconds + float(event.get("at") or 0.0) * spoken_seconds))
        scene_seconds += spoken_seconds + LINE_PAUSE_SECONDS + float(animation.get("hold") or 0.0)
    end_list = [start for _, start in show_list[1:]] + [scene_seconds - LINE_PAUSE_SECONDS + SCENE_END_SECONDS]

    return [(item_id, end - start) for (item_id, start), end in zip(show_list, end_list, strict=True)]


def slow_short_clips(project: dict) -> tuple[dict, list[str]]:
    """Give me the project with each clip of its footage scenes slowed where its words last longer than its seconds up to
    `clip_end`, and one sentence for each clip changed. A clip that is shown twice, cut or stretched keeps its speed."""

    slowed_project = copy.deepcopy(project)
    words_per_second = WORDS_PER_SECOND_BY_LANGUAGE.get(str(project.get("language") or ""), WORDS_PER_SECOND)
    note_list = []
    for scene in slowed_project["scenes"]:
        if scene.get("template") != FOOTAGE_TOOL:
            continue
        shown_list = _list_shown_seconds(scene=scene, words_per_second=words_per_second)
        event_list = [event for animation in scene.get("animations", []) for event in list_animation_events(animation)]
        timed_id_list = [str(event["targets"][0]) for event in event_list
                         if event.get("action") in ("cut", "insert", "stretch") and event.get("targets")]
        for clip in (scene.get("data") or {}).get("footage") or []:
            shown_seconds_list = [seconds for item_id, seconds in shown_list if item_id == clip.get("id")]
            if clip.get("clip_end") is None or len(shown_seconds_list) != 1 or clip.get("id") in timed_id_list:
                continue
            clip_seconds = float(clip["clip_end"]) - float(clip.get("clip_start") or 0.0)
            needed_seconds = shown_seconds_list[0] * CLIP_ROOM_SHARE
            speed = max(MIN_CLIP_SPEED, math.floor(100 * clip_seconds / needed_seconds) / 100)
            if speed < float(clip.get("speed") or 1.0):
                clip["speed"] = speed
                note_list.append(f"scene {scene.get('id')}: the clip {clip['id']} plays at {speed:.2f} times its speed, since its "
                                 f"{clip_seconds:.1f} s stand under about {shown_seconds_list[0]:.1f} s")

    return slowed_project, note_list


def list_held_pictures(project: dict) -> list[str]:
    """Give me one line for each stretch of a scene in which nothing new comes on screen for too long, counted from the words at the
    planning pace, before a voice exists."""

    words_per_second = WORDS_PER_SECOND_BY_LANGUAGE.get(str(project.get("language") or ""), WORDS_PER_SECOND)
    note_list = []
    for scene in project["scenes"]:
        planned_list, spoken_list = [], []                     # the scene's actions, and when each sentence is spoken
        scene_seconds = 0.0
        for number, animation in enumerate(scene.get("animations", []), start=1):
            words = str(animation.get("words") or "")
            spoken_seconds = len(words.split()) / words_per_second if words else find_silent_seconds(animation) or 0.0
            planned_list.append({"animation": number, "events": list_animation_events(animation)})
            spoken_list.append({"index": number, "start": scene_seconds, "end": scene_seconds + spoken_seconds, "text": words})
            scene_seconds += spoken_seconds + LINE_PAUSE_SECONDS + float(animation.get("hold") or 0.0)
        scene_spec = {"template": scene.get("template"), "web_data": scene.get("data"), "animations": planned_list}
        planned_scene = {"slug": scene.get("id"), "duration": scene_seconds - LINE_PAUSE_SECONDS + SCENE_END_SECONDS, "animations": spoken_list}
        note_list += unchanged_picture_service.list_scene_stretches(scene_spec=scene_spec, scene=planned_scene)

    return note_list


def _list_camera_stops(scene: dict) -> list[tuple[str, str, float]]:
    """Give me each box the camera of the photo scene `scene` goes to, in order: the photo shown then, the box's id and
    the box's middle from the photo's left edge, as a share of its width."""

    data = scene.get("data") or {}
    footage_dict = {str(item.get("id")): item for item in data.get("footage") or []}
    photo_list = data.get("photos") or []
    stop_list = []
    shown_id = ""
    for number, animation in enumerate(scene.get("animations", []), start=1):
        for event in list_animation_events(animation):
            target_list = [str(target) for target in event.get("targets") or []]
            if event.get("action") == "show" and target_list:
                shown_id = target_list[0]
            if event.get("action") != "focus" or not target_list:
                continue
            if footage_dict:
                photo = str(footage_dict.get(shown_id, {}).get("src") or shown_id)
                box_list = footage_dict.get(shown_id, {}).get("boxes") or []
            else:
                started_list = [item for item in photo_list if int(item.get("from_animation") or 1) <= number]
                photo = str((started_list[-1] if started_list else (photo_list or [{}])[0]).get("src") or "")
                box_list = data.get("spots") or []
            box = next((box for box in box_list if str(box.get("id")) == target_list[0]), None)
            if box is not None:
                stop_list.append((photo, target_list[0], float(box.get("x") or 0.0) + float(box.get("w") or 0.0) / 2))

    return stop_list


def _list_face_tour_stops(scene: dict,
                          is_tall: bool) -> list[tuple[str, str, float]]:
    """Give me each face the camera of the face tour `scene` goes to, in order, in the shape `_list_camera_stops` gives. In a
    tall video the closing `overview` walks from the side the camera stands on to the other one, so it is a stop there."""

    data = scene.get("data") or {}
    photo = str(data.get("src") or "")
    face_dict = {str(face.get("id")): face for face in data.get("faces") or []}
    stop_list = []
    for animation in scene.get("animations", []):
        for event in list_animation_events(animation):
            target_list = [str(target) for target in event.get("targets") or []]
            face = face_dict.get(target_list[0]) if target_list else None
            if event.get("action") == "visit" and face is not None:
                stop_list.append((photo, target_list[0], float(face.get("x") or 0.0) + float(face.get("w") or 0.0) / 2))
            elif event.get("action") == "overview" and is_tall and stop_list:
                stop_list.append((photo, "overview", 0.0 if stop_list[-1][2] > 0.5 else 1.0))

    return stop_list


def list_camera_swing_refusals(project: dict) -> list[str]:
    """Give me every photo whose camera comes back to a box it left or turns back across the photo (constitution rule 32),
    one sentence for the first such move of each photo."""

    refusal_list = []
    frame_width, frame_height = project.get("resolution") or (0, 0)
    for scene in project["scenes"]:
        if scene.get("template") == FACE_TOUR_TOOL:
            camera_stop_list = _list_face_tour_stops(scene=scene, is_tall=frame_height > frame_width)
        elif scene.get("template") in CAMERA_BOX_TOOLS:
            camera_stop_list = _list_camera_stops(scene)
        else:
            continue
        visited_dict: dict[str, list[str]] = {}      # each photo's boxes, in the order the camera went to them
        last_dict: dict[str, tuple[float, int]] = {}  # each photo's last box middle and the way the camera last went
        refused_set = set()
        for photo, box_id, middle in camera_stop_list:
            if photo in refused_set:
                continue
            visited_list = visited_dict.setdefault(photo, [])
            last_middle, last_way = last_dict.get(photo, (middle, 0))
            shift = middle - last_middle
            way = 0 if abs(shift) < MIN_SIDEWAYS_SHARE else (1 if shift > 0 else -1)
            if box_id in visited_list and visited_list[-1] != box_id:
                fault = f"comes back to the part {box_id!r} it left"
            elif way and last_way and way != last_way:
                fault = f"turns back {'left' if way < 0 else 'right'} to the part {box_id!r}"
            else:
                visited_list.append(box_id)
                last_dict[photo] = (middle, way or last_way)
                continue
            refused_set.add(photo)
            refusal_list.append(f"in the scene {scene.get('id')!r} the camera on {photo} {fault} after "
                                f"{', '.join(repr(seen) for seen in visited_list)}, so it swings over the picture: visit "
                                "each part once, in one way across the photo, left to right or right to left, or give "
                                "the photo fewer moves (constitution rule 32)")

    return refusal_list


def _find_first_picture(scene: dict) -> str:
    """Give me the file of the picture the scene `scene` shows first: the first `show` of its footage, or else the first
    file it names."""

    footage_dict = {str(item.get("id")): item for item in (scene.get("data") or {}).get("footage") or []}
    for animation in scene.get("animations", []):
        for event in list_animation_events(animation):
            target_list = event.get("targets") or []
            if event.get("action") == "show" and target_list and str(target_list[0]) in footage_dict:
                shown_file_list = _list_resource_files(footage_dict[str(target_list[0])])
                return shown_file_list[0] if shown_file_list else ""
    file_list = _list_resource_files(scene.get("data") or {})

    return file_list[0] if file_list else ""


def _opens_on_drawn_roles(project: dict) -> bool:
    """Say whether the video opens on the silent run of the person's drawn roles, in a style that has one."""

    scene_list = project.get("scenes") or []
    if not scene_list or not project.get("playbook") or scene_list[0].get("template") not in ROLE_RUN_TOOLS:
        return False
    if any(str(animation.get("words") or "").strip() for animation in scene_list[0].get("animations") or []):
        return False
    workflow, _, _ = _compile_project_workflow(project)

    return workflow is not None and FILM_STRIP_SETTING in workflow.design    # a type that draws the run another way sets it to false


def list_drawing_look_names(project: dict) -> list[str]:
    """Give me the looks a video of the project's style and type draws one from; empty when they name none."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None:                                      # a workflow that cannot be built: the style check says why
        return []

    return list(workflow.design.get(drawing_look_service.LOOKS_SETTING) or [])


def list_drawing_look_refusals(project: dict) -> list[str]:
    """Give me why the video's drawn roles have no look, when its style or type has several to choose from, in one sentence."""

    look_name_list = list_drawing_look_names(project)
    has_drawn_roles = any(scene.get("template") in ROLE_RUN_TOOLS for scene in project.get("scenes") or [])
    if not look_name_list or not has_drawn_roles:
        return []

    return drawing_look_service.list_refusals(project=project, name_list=look_name_list)


def list_drawn_cast_refusals(project: dict) -> list[str]:
    """Give me why the people in the video's drawings may not look like themselves, or the same in each picture, when its playbook
    asks every drawing to name them (`drawn_cast_named` in its workflow's design settings), one sentence each."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(drawn_cast_service.CAST_SETTING):
        return []
    drawn_picture_list = [picture for picture in project.get("pictures") or [] if _is_drawn(picture)]

    return drawn_cast_service.list_refusals(project=project, drawn_picture_list=drawn_picture_list)


def _asks_start_intro(project: dict) -> bool:
    """Say whether the project's playbook, style or type asks every video to open on a start intro."""

    if not project.get("playbook"):
        return False
    workflow, _, _ = _compile_project_workflow(project)

    return workflow is not None and bool(workflow.design.get(START_INTRO_SETTING))


def _is_start_intro(scene: dict) -> bool:
    """Say whether `scene` plays the start intro's film, with its own sound and no words."""

    data = scene.get("data") or {}
    is_silent = not any(str(animation.get("words") or "").strip() for animation in scene.get("animations") or [])

    return (scene.get("template") == FILM_TOOL and str(data.get("src") or "").startswith(START_INTRO_SOURCE)
            and data.get("film_sound") is True and is_silent)


def list_start_intro_refusals(project: dict) -> list[str]:
    """Give me why the video does not open on its start intro, when its playbook, style or type asks for one (`start_intro`
    in its workflow's design settings), in one sentence."""

    scene_list = project.get("scenes") or []
    if not _asks_start_intro(project) or (scene_list and _is_start_intro(scene_list[0])):
        return []

    return [f"the video does not open on its start intro: its first scene is a `{FILM_TOOL}` with no words that plays "
            f"`{START_INTRO_SOURCE}.mp4` with its own sound (`film_sound`)"]


def list_drawn_opening_refusals(project: dict) -> list[str]:
    """Give me why the video's first picture is a drawing (constitution rule 27), in one sentence; empty when it is not.
    The start intro and the silent run of a person's drawn roles, which their style asks every video to open on, are
    passed over."""

    scene_list = project.get("scenes") or []
    if _asks_start_intro(project) and scene_list and _is_start_intro(scene_list[0]):
        scene_list = scene_list[1:]
    elif _opens_on_drawn_roles(project):
        scene_list = scene_list[1:]
    first_file = _find_first_picture(scene_list[0]) if scene_list else ""
    picture = next((picture for picture in project.get("pictures") or [] if picture.get("file") == first_file), None)
    if picture is None or not _is_drawn(picture):
        return []

    return [f"the video's first picture {first_file!r} is a drawing: open on a real photo or clip of the subject, and "
            "show the drawing later, where no photo holds its moment (constitution rule 27)"]


def list_closing_question_refusals(project: dict) -> list[str]:
    """Give me why the video's closing question has no scene of its own after a pause, when its playbook, style or type
    asks for one (`closing_question_scene` in its workflow's design settings), one sentence each. A video with a next part
    (`nextPart`) ends on its question and then on the words that the story goes on, which stand on the picture too."""

    playbook = str(project.get("playbook") or "")
    if not playbook:
        return []
    workflow, setting_source_dict, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(CLOSING_QUESTION_SETTING):   # a workflow that cannot be built: the style check says why
        return []
    source = setting_source_dict[CLOSING_QUESTION_SETTING]
    last_scene = project["scenes"][-1]
    animation_list = last_scene.get("animations", [])
    spoken_list = [str(animation.get("words") or "").strip() for animation in animation_list]
    said_list = [words for words in spoken_list if words]
    next_part = project.get(script_validation_service.NEXT_PART_KEY)
    if next_part:
        language = str(project.get("language") or "en")
        part_word = script_validation_service.spell_plain(NEXT_PART_WORD_DICT.get(language, NEXT_PART_WORD_DICT["en"]))
        label_word = f"{part_word} {next_part}" if part_word == NEXT_PART_WORD_DICT["en"] else part_word   # Arabic writes the number as a word, Turkish before the word
        goes_on_words = said_list[-1] if said_list else ""
        if (goes_on_words.endswith(script_validation_service.QUESTION_MARKS)
                or part_word not in script_validation_service.spell_plain(goes_on_words)):
            return [f"the last scene {last_scene.get('id')!r} says {said_list!r}: the project has a next part, so after the closing "
                    f"question the very last words say that the story goes on in part {next_part}"]
        said_list = said_list[:-1]
        closing_label = str(last_scene.get("data", {}).get("continued") or "")
        last_action_list = [event.get("action") for event in animation_list[-1].get("events", [])]
        if label_word not in script_validation_service.spell_plain(closing_label) or "continued" not in last_action_list:
            return [f"the last scene {last_scene.get('id')!r} does not show that the story goes on: give its data `continued` "
                    f"(\"To be continued in part {next_part}\") and its last words the action `continued`"]
    if not said_list or any(not words.endswith(script_validation_service.QUESTION_MARKS) for words in said_list):
        return [f"the last scene {last_scene.get('id')!r} says {said_list!r}: the closing question gets its own last scene, "
                f"holding only the question, never asked in the scene before it ({source} asks for this scene)"]
    if spoken_list[0]:
        return [f"the last scene {last_scene.get('id')!r} asks its question at once: open it with a wordless animation, a "
                f"pause over the new photo before the question ({source} asks for this scene)"]

    return []


def list_closing_tool_refusals(project: dict,
                               project_dir: Path) -> list[str]:
    """Give me why the closing question's photo is not shown with the tool its playbook, style or type asks for (`closing_question_tool` in
    its workflow's design settings), in one sentence; nothing for a new version of a finished video, which keeps its ending."""

    if not project.get("playbook") or step_file_service.is_version_of_finished_video(project_dir):
        return []
    workflow, setting_source_dict, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(CLOSING_QUESTION_SETTING):   # a workflow that cannot be built: the style check says why
        return []
    closing_tool = workflow.design.get(CLOSING_TOOL_SETTING)
    last_scene = project["scenes"][-1]
    if not closing_tool or last_scene.get("template") == closing_tool:
        return []

    return [f"the last scene {last_scene.get('id')!r} asks the closing question with `{last_scene.get('template')}`: show the person's photo "
            f"with `{closing_tool}` ({setting_source_dict[CLOSING_TOOL_SETTING]} asks for this tool)"]


def list_script_validation_refusals(project: dict) -> list[str]:
    """Give me every place where the video's script does not say how it holds together, when its playbook, style or type
    asks for a validated script (`script_validated` in its workflow's design settings), one sentence each."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(SCRIPT_VALIDATED_SETTING):   # a workflow that cannot be built: the style check says why
        return []

    return script_validation_service.list_refusals(project)


def list_finding_words_refusals(project: dict) -> list[str]:
    """Give me what is wrong with the words of a video about a finding, when its playbook asks for them (`finding_told` in its
    workflow's design settings): no year said, a "years later", an opening on the test. English words only, one sentence each; none when
    the maker weighed them and wrote in the project's `findingToldWhy` why this story is better so."""

    if str(project.get("language") or "en") != "en" or not _is_design_set(project=project, setting=FINDING_TOLD_SETTING):
        return []
    if str(project.get(FINDING_TOLD_REASON) or "").strip():
        return []
    word_list = [str(animation.get("words") or "").strip() for scene in project["scenes"] for animation in scene.get("animations", [])]
    fault_list = finding_words_service.list_faults([words for words in word_list if words])

    return [f"{fault}. When this story is better as it stands, write why into the project's `{FINDING_TOLD_REASON}`" for fault in fault_list]


def list_unwritten_year_refusals(project: dict) -> list[str]:
    """Give me one sentence for each year the voice of a video about a finding says and no picture of its scene shows. It is asked where
    `list_finding_words_refusals` is asked, once the pictures are planned."""

    if str(project.get("language") or "en") != "en" or not _is_design_set(project=project, setting=FINDING_TOLD_SETTING):
        return []

    return finding_words_service.list_unwritten_years(project["scenes"])


def list_unseen_people_refusals(project: dict) -> list[str]:
    """Give me every sentence that names a person while no picture of them is on screen, when the video's playbook, style or type
    asks for it (`named_people_shown` in its workflow's design settings), one sentence each."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(NAMED_PEOPLE_SETTING):   # a workflow that cannot be built: the style check says why
        return []

    return named_people_service.list_refusals(project)


def list_unseen_award_refusals(project: dict,
                               project_dir: Path) -> list[str]:
    """Give me every sentence that says somebody won an award while no picture of its scene shows that award, when the video's
    playbook asks for it (`won_awards_shown` in its workflow's design settings); nothing for a new version of a finished video."""

    if not project.get("playbook") or step_file_service.is_version_of_finished_video(project_dir):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(WON_AWARDS_SETTING):   # a workflow that cannot be built: the style check says why
        return []

    return named_award_service.list_refusals(project)


def list_step_file_refusals(project: dict,
                            project_dir: Path,
                            is_voice_only: bool) -> list[str]:
    """Give me every step of the video's workflow that was skipped before this build, when its playbook, style or type keeps a
    file of each step (`step_files_kept` in its workflow's design settings), one sentence each."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None:                                      # a workflow that cannot be built: the style check says why
        return []

    return step_file_service.list_refusals(workflow=workflow, project_dir=project_dir, project=project, is_voice_only=is_voice_only)


def list_design_choice_refusals(project: dict,
                                project_dir: Path) -> list[str]:
    """Give me what a new video lacks about its design, when its style has several to choose from (`video_designs` in its
    workflow's design settings): the design, or the reason it fits the story. A new version of a finished video keeps its own."""

    if not project.get("playbook") or step_file_service.is_version_of_finished_video(project_dir):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    design_name_list = list(workflow.design.get(video_design_service.DESIGNS_SETTING) or []) if workflow is not None else []
    if not design_name_list:                                  # a style with one look, or a workflow that cannot be built: the style check says why
        return []

    return video_design_service.list_refusals(project=project, design_name_list=design_name_list)


def list_shared_picture_refusals(project: dict,
                                 project_dir: Path,
                                 sample_folder: Path = FINISHED_VIDEO_DIR,
                                 is_voice_only: bool = False) -> list[str]:
    """Give me every finished video that shows a photo of this project too, when its playbook is known, one sentence each
    (constitution rule 28); nothing for a new version of a finished video."""

    if not project.get("playbook") or step_file_service.is_version_of_finished_video(project_dir=project_dir, is_voice_only=is_voice_only):
        return []

    return picture_share_service.list_refusals(project=project, sample_folder=sample_folder)


def list_worker_tool_refusals(project: dict) -> list[str]:
    """Give me every scene an agent made with a tool only a person picks (`render.worker_blocked_templates`), one sentence each."""

    blocked_scene_list = [scene for scene in project.get("scenes") or [] if scene.get("template") in config.settings.render.worker_blocked_templates]

    return [f"the scene {scene.get('id')!r} is made with `{scene['template']}`, a tool only a person picks: "
            f"{WORKER_TOOL_ADVICE_DICT.get(scene['template'], 'make it with another tool')}" for scene in blocked_scene_list]


def list_video_style_refusals(project: dict) -> list[str]:
    """Give me why the video does not keep what its style and its type ask of every video (`videoStyle` and `videoType` in
    the project, the film strip an actor's video opens on), one sentence each; a project with no playbook has no style to
    keep. A style or a type the project cannot be built with is refused here, once for every check."""

    playbook = str(project.get("playbook") or "")
    video_style = str(project.get("videoStyle") or "")
    if not playbook:
        return []
    workflow, _, refusal = _compile_project_workflow(project)
    if workflow is None:
        return [refusal]
    if not video_style and workflow.design.get(VIDEO_STYLE_SETTING):
        style_names = ", ".join(workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR, playbook=playbook))
        return [f"the project does not name its style: set `videoStyle` to one of the playbook {playbook}'s styles "
                f"({style_names}), so the build checks what every video of that style keeps"]
    first_scene = project["scenes"][0]
    if workflow.design.get(FILM_STRIP_SETTING) and first_scene.get("template") != FILM_STRIP_TOOL:
        return [f"the video opens on the scene {first_scene.get('id')!r}, while every video of the style {video_style} opens "
                f"on a film strip of the person's best known roles: add a `{FILM_STRIP_TOOL}` scene before it, and draw its "
                f"pictures as the style's \"Draw sketches\" part says"]
    if workflow.design.get(FILM_STRIP_SETTING) and any((animation.get("words") or "").strip() for animation in first_scene.get("animations") or []):
        return [f"the film strip scene {first_scene.get('id')!r} has spoken words, while the intro film strip of the style {video_style} "
                f"is silent: take every word off it and say the person's works in the opening and the time rail"]

    return []


def list_quote_face_refusals(project: dict,
                             media_dir: Path) -> list[str]:
    """Give me every quote card that does not show the large photo of the person who says it, when the project's style
    sets `quote_shows_speaker_face`, one sentence each; `media_dir` holds the project's pictures."""

    if not project.get("playbook"):
        return []
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None:
        return []                                              # the style check says why the workflow cannot be built
    if not workflow.design.get(QUOTE_FACE_SETTING):
        return []
    width, height = project["resolution"]

    return quote_face_service.list_refusals(scene_list=project["scenes"],
                                            media_dir=media_dir,
                                            frame_width=width,
                                            frame_height=height)


def list_covered_chin_refusals(project: dict,
                               media_dir: Path) -> list[str]:
    """Give me every scene whose card or board would lie over the person's chin (constitution rule 37), one sentence each;
    `media_dir` holds the project's pictures."""

    return quote_face_service.list_covered_chin_refusals(scene_list=project["scenes"],
                                                         media_dir=media_dir)


def list_board_room_refusals(project: dict,
                             media_dir: Path) -> list[str]:
    """Give me every clapperboard opening whose photo leaves no room for the board under the person's chin (constitution
    rule 37), one sentence each; `media_dir` holds the project's pictures."""

    width, height = project["resolution"]

    return quote_face_service.list_board_room_refusals(scene_list=project["scenes"],
                                                       media_dir=media_dir,
                                                       frame_width=width,
                                                       frame_height=height)


def list_quotation_room_refusals(project: dict,
                                 media_dir: Path) -> list[str]:
    """Give me every scene whose quotation is too long for the room under the person's chin, on a card or in linen, one sentence
    each; `media_dir` holds the project's pictures."""

    width, height = project["resolution"]
    place_dict = {"scene_list": project["scenes"], "media_dir": media_dir, "frame_width": width, "frame_height": height}

    return quote_face_service.list_quotation_room_refusals(**place_dict) + quote_face_service.list_linen_room_refusals(**place_dict)


def list_broken_cutout_refusals(project: dict,
                                media_dir: Path) -> list[str]:
    """Give me every scene whose person would be cut out of the photo without the head, or as a head with no body, one sentence
    each; `media_dir` holds the project's pictures."""

    return photo_cutout_service.list_broken_cutout_refusals(scene_list=project["scenes"],
                                                            media_dir=media_dir)


def list_repeated_quotation_refusals(project: dict) -> list[str]:
    """Give me every scene that writes or speaks the opening's quotation again (constitution rule 43), one sentence each."""

    return quote_face_service.list_repeated_quotation_refusals(scene_list=project["scenes"])


def list_papered_face_refusals(project: dict,
                               media_dir: Path) -> list[str]:
    """Give me every memorial scene and quote card whose paper would hide the lower part of the person's face (constitution
    rule 12), one sentence each; `media_dir` holds the project's pictures."""

    width, height = project["resolution"]

    return quote_face_service.list_papered_face_refusals(scene_list=project["scenes"],
                                                         media_dir=media_dir,
                                                         frame_width=width,
                                                         frame_height=height)


def _read_length_setting(project: dict,
                         setting: str) -> float:
    """Give me a length in seconds the project's playbook's, style's and type's workflow sets under `setting`; 0 when
    none is set, also for a project with no playbook or a workflow that cannot be built (the style check says why)."""

    if not project.get("playbook"):
        return 0.0
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None:
        return 0.0

    return float(workflow.design.get(setting) or 0.0)


def find_longest_seconds(project: dict) -> float:
    """Give me the longest the project's video may last; 0 for no limit."""

    return _read_length_setting(project=project, setting=LONGEST_VIDEO_SETTING)


def find_shortest_seconds(project: dict) -> float:
    """Give me the least the project's video must last; 0 for no least."""

    return _read_length_setting(project=project, setting=SHORTEST_VIDEO_SETTING)


def _is_design_set(project: dict,
                   setting: str) -> bool:
    """Say whether the project's playbook, style or type switches this design setting on."""

    if not project.get("playbook"):
        return False
    workflow, _, _ = _compile_project_workflow(project)

    return workflow is not None and bool(workflow.design.get(setting))


def is_character_told(project: dict) -> bool:
    """Say whether the project's playbook, style or type asks for a video about a character of a film or a series, whose script
    introduces the character and tells no more than a part of the story."""

    return _is_design_set(project=project, setting=CHARACTER_TOLD_SETTING)


def is_person_introduced(project: dict) -> bool:
    """Say whether the project's playbook, style or type asks the script to introduce its person to a viewer who has never heard of them."""

    return _is_design_set(project=project, setting=PERSON_INTRODUCED_SETTING)


def find_lead_in_seconds(project: dict) -> float:
    """Give me the silence before the project's first word: its playbook's, style's or type's `lead_in_seconds`, else
    the program's `narration.lead_in_s`."""

    default_seconds = config.settings.narration.lead_in_s
    if not project.get("playbook"):
        return default_seconds
    workflow, _, _ = _compile_project_workflow(project)
    if workflow is None or LEAD_IN_SETTING not in workflow.design:
        return default_seconds

    return float(workflow.design[LEAD_IN_SETTING])


def find_project_file(request_folder: Path) -> Path | None:
    """Give me the studio project a request folder carries (`studio-project.json`, which the studio's export writes
    beside `request.md`), or None when the folder has none."""

    project_file = request_folder / STUDIO_PROJECT_FILE

    return project_file if project_file.is_file() else None


def write_followed_files(project: dict,
                         output_root: Path) -> tuple[list[str], dict[str, dict]]:
    """Write the plan of `project` into the run folder `output_root` of a run that follows it (the run's input is
    already there): its outline with no scene the owner did not build, its script of the owner's words, its direction
    and each scene's spec. Give me the scenes' ids in order and each scene's avatar look by its id."""

    check_project(project)
    slug_list = [_build_slug(position, scene["title"]) for position, scene in enumerate(project["scenes"], start=1)]
    avatar_look_dict = {slug: _build_avatar_look(project, scene) for slug, scene in zip(slug_list, project["scenes"])}
    face_list = [look["face"] for look in avatar_look_dict.values() if look.get("face")]
    _write_plan_files(project=project, output_root=output_root, slug_list=slug_list, face_list=face_list,
                      is_followed=True)

    return slug_list, avatar_look_dict


def write_run_folder(project: dict,
                     output_file: Path,
                     profile_name: str,
                     is_talking: bool = False) -> list[str]:
    """Write the run folder of `project` beside `output_file` (its input, outline, script, direction and each scene's
    spec) and give me the scenes' ids in order. The phases after these read the files as they read any run's. With
    `is_talking` each scene that shows an avatar gets its face speaking the narration, and a face that cannot be made
    stops the video; without it the avatar is the face's still photo."""

    check_project(project)
    output_root = output_file.with_suffix("")
    slug_list = [_build_slug(position, scene["title"]) for position, scene in enumerate(project["scenes"], start=1)]
    avatar_look_dict = {slug: _build_avatar_look(project, scene) for slug, scene in zip(slug_list, project["scenes"])}
    face_list = [look["face"] for look in avatar_look_dict.values() if look.get("face")]
    language = project.get("language") or "en"
    asked_seconds = max(1.0, sum(_estimate_seconds(scene) for scene in project["scenes"]))
    output_root.mkdir(parents=True, exist_ok=True)
    run_input_service.write_run_input(output_root, RunInputRequest(
        topic=project["name"], document=None, duration_s=asked_seconds, language=language, output_file=output_file,
        output_kind=output_kind.VIDEO, video_format=KINDS_TO_FORMAT[project["kind"]],
        presenter=face_list[0] if face_list else "", is_presenter_given=True,
        presenter_stage=presenter_stage.FINAL if is_talking else presenter_stage.DRAFT,
        longest_s=find_longest_seconds(project), shortest_s=find_shortest_seconds(project)))
    run_input_service.write_studio_build(output_root, avatar_look_dict, profile_name, project.get("voice") or "",
                                         is_talking, project.get("personality") or "",
                                         is_subtitle_burnt=project.get("burnSubtitles") is True,
                                         lead_in_s=find_lead_in_seconds(project),
                                         has_caption_box=has_caption_box(project))
    _write_plan_files(project=project, output_root=output_root, slug_list=slug_list, face_list=face_list,
                      is_followed=False)

    return slug_list


def _describe_media_file(source: Path) -> dict[str, int]:
    """Give me what says that a kept picture is still the same one: its size and when it was last changed."""

    source_stat = source.stat()

    return {"size": source_stat.st_size, "changedNs": source_stat.st_mtime_ns}


def copy_project_media(media_dir: Path,
                       output_root: Path) -> int:
    """Copy the project's kept pictures and recordings (`resource:<file>` in its scenes) into the run folder's copy of the
    owner's pictures, where the scenes' checks look for them; a file replaced in the project under the same name is copied
    again. Give me how many files were copied."""

    if not media_dir.is_dir():
        return 0
    target_dir = output_root / request_sections.RUN_RESOURCES_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    # what each copy was made from; never the copy's own date, since a security program reports a program that sets file dates
    record_file = output_root / MEDIA_RECORD_FILE
    made_from_dict = json_store_utils.read_json(record_file) if record_file.is_file() else {}
    copied = 0
    for source in sorted(media_dir.iterdir()):
        target = target_dir / source.name
        if not source.is_file():
            continue
        source_dict = _describe_media_file(source)
        if target.exists() and made_from_dict.get(source.name) == source_dict:
            continue
        if source.suffix.lower() == ".mp4":
            recording_trim_service.trim_black_lead(source, target)
        else:
            shutil.copyfile(source, target)
        made_from_dict[source.name] = source_dict
        json_store_utils.write_json(path=record_file, payload=made_from_dict)
        copied += 1

    return copied


def find_scene_header(scene: dict) -> str:
    """Give me the headline a scene prints: its title, or none while the title is still the name the studio gave it."""

    return "" if scene.get("titleIsDefault") else scene["title"]


def list_scene_title_refusals(project: dict) -> list[str]:
    """Give me every scene that prints its title while its playbook, style or type shows none (`no_scene_titles` in its
    workflow's design settings), one sentence each."""

    playbook = str(project.get("playbook") or "")
    if not playbook:
        return []
    workflow, setting_source_dict, _ = _compile_project_workflow(project)
    if workflow is None or not workflow.design.get(NO_TITLES_SETTING):   # a workflow that cannot be built: the style check says why
        return []
    source = setting_source_dict[NO_TITLES_SETTING]

    return [f"the scene {scene.get('id')!r} prints its title {find_scene_header(scene)!r}, while {source} shows no "
            f"title in any video of it: set the scene's `titleIsDefault` to true"
            for scene in project["scenes"] if find_scene_header(scene)]


def list_animation_events(animation: dict) -> list[dict]:
    """Give me an animation's actions as they start with its sentence: each action the owner gave no `at` starts in the
    sentence's first moments, in the order written, never spread over the whole sentence."""

    event_list = []
    is_opening_list = []
    latest_at = 0.0
    spread_count = 0
    for event in animation.get("events") or []:
        is_opening = event.get("at") is None and event.get("action") != CAPTION_ACTION    # a caption without `at` is started with the animation by the placing
        if is_opening:
            share = min(MAX_OPENING_SHARE, max(latest_at, spread_count * OPENING_STEP_SHARE))
            event = {**event, "at": share}
            spread_count += 1
        if event.get("at") is not None:
            latest_at = max(latest_at, float(event["at"]))
        event_list.append(event)
        is_opening_list.append(is_opening)

    # an action the owner gave an `at` stays where it was put: the actions written before it never start after it
    ceiling = 1.0
    for index in reversed(range(len(event_list))):
        if is_opening_list[index]:
            event_list[index] = {**event_list[index], "at": min(event_list[index]["at"], ceiling)}
        elif event_list[index].get("at") is not None:
            ceiling = float(event_list[index]["at"])

    return event_list


def list_tools_for_kind(kind: str) -> list[str]:
    """Give me the tools a project of this kind can use: every tool in a Long, the ones that fit the tall frame in a Short."""

    return video_format_service.find_allowed_templates({"videoFormat": KINDS_TO_FORMAT[kind]})


BUILD_FREE_DISK_BYTES = 2 * 1024 ** 3                          # a Short's build folder and video take about 0.7 GB; a long video more


def read_free_bytes(folder: Path) -> int:
    """Give me the free bytes of the disk that holds `folder` (a test replaces this)."""

    return shutil.disk_usage(folder).free


def find_free_disk_refusal(folder: Path) -> str | None:
    """Give me why a build cannot start on the disk that holds `folder`, or None when it has room: a build that runs out of
    disk dies after its voice was spoken (a place Short died twice at its scene renders, about 20 minutes each)."""

    free_bytes = read_free_bytes(folder)
    if free_bytes >= BUILD_FREE_DISK_BYTES:
        return None

    return (f"the disk holding {folder} has {free_bytes / 1024 ** 3:.1f} GB free and a build needs "
            f"{BUILD_FREE_DISK_BYTES / 1024 ** 3:.0f} GB: remove older builds of this project or make room first")


def list_tall_template_refusals(project: dict) -> list[str]:
    """Give me one line for each scene of a Short whose tool does not draw whole inside the tall frame; none for a Long."""

    if KINDS_TO_FORMAT[project["kind"]] != video_format.SHORTS:
        return []
    allowed = video_format_service.find_allowed_templates({"videoFormat": video_format.SHORTS})
    caption_refusal = subtitle_image_service.find_tall_caption_row_refusal()

    return ([caption_refusal] if caption_refusal else []) + [
        f"scene {position} ({scene['title']}) uses {scene['template']}, which does not fit the tall frame"
        for position, scene in enumerate(project["scenes"], start=1) if scene["template"] not in allowed]


def _read_page_number(page_text: str,
                      name: str) -> float:

    match = re.search(rf"const {name} = ([0-9.]+);", page_text)
    if match is None:
        raise ValueError(f"the tool's page holds no number `{name}`")

    return float(match.group(1))


def _list_animation_faults(scene: dict,
                           frame: tuple[int, int]) -> list[str]:
    """Give me one line for each way the scene's data and events break its tool's contract, as the drawing's own check finds it (a photo that starts at an animation the scene lacks), before the voice is made."""

    event_list = [{"animation": number, **event}
                  for number, animation in enumerate(scene.get("animations") or [], start=1)
                  for event in animation.get("events") or []]
    report = ValidationReport(subject=scene["id"])
    scene_data = scene.get("data") or {}
    web_template_contract_service.check_scene(template=scene["template"], scene_data=scene_data,
                                              events=event_list, report=report, frame=frame)
    animation_index_list = list(range(1, len(scene.get("animations") or []) + 1))
    if report.ok and scene["template"] == "brush_photo":
        web_template_contract_service.check_brush_photo(scene_data=scene_data, events=event_list,
                                                        animation_index_list=animation_index_list, report=report)
    if report.ok and scene["template"] == "spotlight_photo":
        web_template_contract_service.check_spotlight_photo(scene_data=scene_data,
                                                            animation_index_list=animation_index_list, events=event_list, report=report)
    if report.ok and scene["template"] == "footage_mix":
        web_template_contract_service.check_footage_mix(scene_data=scene_data, events=event_list, report=report)
    if report.ok and scene["template"] == "face_tour":
        web_template_contract_service.check_face_tour(scene_data=scene_data, events=event_list, report=report)
    if report.ok and scene["template"] == "scene_3d":
        web_template_contract_service.check_scene_3d_steps(scene_data=scene_data, report=report)
    return [f"{finding.detail}: {finding.fix}" for finding in report.findings]


def _find_dive_city_refusal(scene: dict) -> str | None:
    """Give me the fall's refusal of a city too near the place to stand apart from its marker, before the voice."""
    has_city_step = any(event.get("action") == DIVE_CITY_ACTION
                        for animation in scene.get("animations") or [] for event in animation.get("events") or [])
    city = (scene.get("data") or {}).get("city")
    if not has_city_step or not city:
        return None

    # 1. The page's own numbers, read from it so the check and the fall never disagree.
    page_text = (config.WEB_TEMPLATES_DIR / DIVE_PAGE_NAME).read_text(encoding="utf-8")
    earth_radius_km = _read_page_number(page_text=page_text, name="EARTH_RADIUS_KM")
    max_enlarge = _read_page_number(page_text=page_text, name="MAX_ENLARGE")
    earth_map_width_px = _read_page_number(page_text=page_text, name="EARTH_MAP_WIDTH_PX")
    city_span_px = _read_page_number(page_text=page_text, name="CITY_SPAN_PX")
    city_min_px = _read_page_number(page_text=page_text, name="CITY_MIN_PX")
    earth_sharp_scale = max_enlarge * earth_map_width_px / (2 * math.pi)  # the closest the earth's photo stays sharp

    # 2. The angle between the place and the city, as d3.geoDistance gives it, and where the camera can bring the city.
    data = scene["data"]
    place_lat = math.radians(data["lat"])
    city_lat = math.radians(city["lat"])
    half_lat = (city_lat - place_lat) / 2
    half_lon = math.radians(city["lon"] - data["lon"]) / 2
    haversine = math.sin(half_lat) ** 2 + math.cos(place_lat) * math.cos(city_lat) * math.sin(half_lon) ** 2
    city_angle = 2 * math.asin(math.sqrt(haversine))
    city_scale = min(city_span_px / max(math.sin(city_angle), 1e-6), earth_sharp_scale)
    city_px = city_scale * math.sin(city_angle)                           # the city's distance from the marker, in frame pixels
    if city_px >= city_min_px:
        return None

    return (f"the city {city['name']} is {round(city_angle * earth_radius_km)} km from the place, too near to stand apart from "
            f"its marker on the earth ({round(city_px)} px, at least {round(city_min_px)}): name a city farther away, or "
            f"leave the city and its step out")


def _find_dive_step_refusal(max_enlarge: float,
                            picture: dict,
                            next_picture: dict,
                            media_dir: Path,
                            frame_size: tuple[int, int]) -> str | None:
    """Give me the fall's refusal of a picture from space that shows too little ground after the one before it, before the voice."""

    # 1. Both pictures' sizes in pixels.
    size_list = []
    for one in (picture, next_picture):
        file_name_list = _list_resource_files(one["src"])
        if not file_name_list or not (media_dir / file_name_list[0]).is_file():
            return None  # no file of the project to measure; the build names a missing file itself
        with Image.open(media_dir / file_name_list[0]) as image:
            size_list.append(image.size)
    (picture_width, _), (next_width, next_height) = size_list

    # 2. How wide the next picture is on screen when it first covers the frame round the place, which stands in the frame's middle.
    middle_x, middle_y = frame_size[0] / 2, frame_size[1] / 2
    x, y = next_picture.get("x", 0.5), next_picture.get("y", 0.5)
    aspect = next_height / next_width
    covering_width = max(middle_x / x, middle_x / (1 - x), middle_y / y / aspect, middle_y / (1 - y) / aspect)

    # 3. How much the picture under it is enlarged at that moment.
    enlargement = covering_width / next_picture["width_km"] * picture["width_km"] / picture_width
    if enlargement <= max_enlarge:
        return None
    needed_km = math.ceil(next_picture["width_km"] * enlargement / max_enlarge)

    return (f"the picture {picture['id']} ({picture_width} px for {picture['width_km']} km) would be enlarged {enlargement:.1f} times "
            f"before the next one covers the frame, at most {max_enlarge:g}: the next picture, {next_picture['id']}, must show at least "
            f"{needed_km} km across (it shows {next_picture['width_km']} km), or give a picture between the two")


def _estimate_narration_seconds(project: dict) -> float:
    """Give me how long the project's whole narration lasts before a voice exists: its characters at the voice's pace and speed, plus
    the pauses, the holds and the seconds with no words."""

    pace = narration_service.build_pace(str(project.get("language") or "en"))
    animation_list = [animation for scene in project["scenes"] for animation in scene["animations"]]
    char_count = sum(len(str(animation.get("words") or "")) for animation in animation_list)
    speech_s = char_count / (pace.chars_per_second * float(project.get("voiceSpeed") or 1.0))
    gap_s = (len(animation_list) - len(project["scenes"])) * pace.animation_gap_s      # one pause between two animations of a scene
    tail_s = len(project["scenes"]) * pace.tail_s                                      # the quiet that closes each scene
    hold_s = sum(float(animation.get("hold") or 0.0) for animation in animation_list)
    silent_s = sum(find_silent_seconds(animation=animation) or 0.0 for animation in animation_list if not animation.get("words"))

    return speech_s + gap_s + tail_s + hold_s + silent_s


def list_planned_length_notes(project: dict) -> list[str]:
    """Give me one console line when a Short's narration is planned so close to the Shorts limit that the voice may pass it, since the
    build can refuse the length only after every line is spoken. The voice is still made."""

    limit_s = config.settings.video.shorts_max_seconds - video_format.ENDING_HOLD_S
    width, height = project["resolution"]
    planned_s = _estimate_narration_seconds(project)
    if width >= height or planned_s + SLOWER_VOICE_SECONDS < limit_s:
        return []

    return [f"  this Short's narration is planned at about {planned_s:.0f} s, and a voice has taken up to {SLOWER_VOICE_SECONDS:.0f} s more "
            f"than planned: at {limit_s:.1f} s the build stops after every line is spoken, so cut words, lines or holds first"]


def list_planned_length_refusals(project: dict) -> list[str]:
    """Give me one sentence when a Short's narration is already planned past the Shorts limit, so the build refuses it before a line
    is spoken."""

    limit_s = config.settings.video.shorts_max_seconds - video_format.ENDING_HOLD_S
    width, height = project["resolution"]
    planned_s = _estimate_narration_seconds(project)
    if width >= height or planned_s < limit_s:
        return []

    return [f"this Short's narration is planned at about {planned_s:.0f} s and must last under {limit_s:.1f} s, since the video holds its last "
            f"picture {video_format.ENDING_HOLD_S:.1f} s longer: take words out, or join lines, since each new line adds a pause of 0.9 s"]


def list_side_face_notes(project: dict,
                         media_dir: Path) -> list[str]:
    """Give me one console line for each photo that fills a tall video and whose main face stands in the 100 px a phone's player
    cuts off each side (constitution rule 8); `media_dir` holds the project's pictures. The video is still built."""

    width, height = project["resolution"]
    if width >= height:
        return []
    scene_file_dict = {scene["id"]: _list_resource_files(scene.get("data") or {})
                       for scene in project["scenes"] if scene.get("template") in WHOLE_FRAME_PHOTO_TOOLS}

    return photo_side_service.list_notes(scene_file_dict=scene_file_dict,
                                         media_dir=media_dir,
                                         frame_aspect=width / height)


def list_dive_picture_step_refusals(project: dict,
                                    media_dir: Path) -> list[str]:
    """Give me one line for each picture of a fall from space that shows too little ground after the one before it, before the
    voice; `media_dir` holds the project's pictures."""

    is_short = KINDS_TO_FORMAT[project["kind"]] == video_format.SHORTS
    frame_size = TALL_FRAME if is_short else web_template_contract_service.WIDE_FRAME
    page_text = (config.WEB_TEMPLATES_DIR / DIVE_PAGE_NAME).read_text(encoding="utf-8")
    max_enlarge = _read_page_number(page_text=page_text, name="MAX_ENLARGE")
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] != DIVE_TEMPLATE:
            continue
        picture_list = (scene.get("data") or {}).get("pictures") or []
        for picture, next_picture in zip(picture_list, picture_list[1:]):
            refusal = _find_dive_step_refusal(max_enlarge=max_enlarge,
                                              picture=picture,
                                              next_picture=next_picture,
                                              media_dir=media_dir,
                                              frame_size=frame_size)
            if refusal is not None:
                refusal_list.append(f"scene {position} ({scene['title']}): {refusal}")

    return refusal_list


def _find_ruler_focus_refusal(page_text: str,
                              frame: dict,
                              box_name: str,
                              media_dir: Path,
                              frame_size: tuple[int, int]) -> str | None:
    """Give me the time ruler's refusal of one focus box its camera cannot come closer to, worked out as its page does."""

    # 1. The page's own numbers, read from it so the check and the page never disagree.
    band_share = _read_page_number(page_text=page_text, name="BAND_HEIGHT_SHARE")
    focus_share = _read_page_number(page_text=page_text, name="FOCUS_HEIGHT_SHARE")
    min_zoom = _read_page_number(page_text=page_text, name="FOCUS_MIN_ZOOM")
    max_pixel_size = _read_page_number(page_text=page_text, name="MAX_PIXEL_SIZE")
    push_in_share = _read_page_number(page_text=page_text, name="PUSH_IN_SHARE")

    # 2. How close the box asks the camera to come, and how close the photo's size lets it.
    file_name_list = _list_resource_files(frame["src"])
    if not file_name_list or not (media_dir / file_name_list[0]).is_file():
        return None  # no file of the project to measure; the build names a missing file itself
    with Image.open(media_dir / file_name_list[0]) as image:
        photo_width, photo_height = image.size
    frame_width, frame_height = frame_size
    area_height = frame_height - round(frame_height * band_share)
    cover_scale = max(frame_width / photo_width, area_height / photo_height)
    focus_height_px = focus_share * area_height
    box_height = frame[box_name]["h"]
    wanted_zoom = focus_height_px / (box_height * photo_height * cover_scale)
    sharp_zoom = max_pixel_size / (cover_scale * (1 + push_in_share))
    if sharp_zoom < min_zoom:
        return (f"the photo of {frame['id']} ({photo_width} x {photo_height}) is too small for a focus: give the event a "
                f"larger photo, or a second photo of the event with its own show")
    if wanted_zoom >= min_zoom:
        return None
    tallest_box = math.floor(100 * focus_height_px / (min_zoom * photo_height * cover_scale)) / 100  # rounded down, so it works

    return (f"the {box_name} box of {frame['id']} is {box_height} of the photo's height, too tall for the camera to come "
            f"closer: give a box at most {tallest_box:.2f} of its height, around the part the words name")


def list_ruler_focus_refusals(project: dict,
                              media_dir: Path) -> list[str]:
    """Give me one line for each focus of a time ruler its camera has no room for, before the voice; `media_dir` holds the
    project's pictures."""

    is_short = KINDS_TO_FORMAT[project["kind"]] == video_format.SHORTS
    frame_size = TALL_FRAME if is_short else web_template_contract_service.WIDE_FRAME
    page_text = (config.WEB_TEMPLATES_DIR / RULER_PAGE_NAME).read_text(encoding="utf-8")
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] != RULER_TEMPLATE:
            continue
        frame_dict = {frame["id"]: frame for frame in scene["data"]["frames"]}
        focused_id_list = [event["targets"][0] for animation in scene["animations"] for event in animation.get("events") or []
                           if event["action"] == RULER_FOCUS_ACTION and event.get("targets")]
        for frame_id, frame in frame_dict.items():
            # a frame's first focus goes to its first box, a second one to the next; the page names a box that is missing
            used_box_list = RULER_FOCUS_BOXES[:focused_id_list.count(frame_id)]
            for box_name in used_box_list:
                refusal = _find_ruler_focus_refusal(page_text=page_text,
                                                    frame=frame,
                                                    box_name=box_name,
                                                    media_dir=media_dir,
                                                    frame_size=frame_size) if frame.get(box_name) else None
                if refusal is not None:
                    refusal_list.append(f"scene {position} ({scene['title']}): {refusal}")

    return refusal_list


def _find_film_keep_refusal(page_text: str,
                            kit_text: str,
                            frame: dict,
                            media_dir: Path) -> str | None:
    """Give me the film's refusal of a `keep` box larger than its frame of a Short shows of the photo, worked out as its page does."""

    # 1. The page's own numbers, read from it so the check and the page never disagree.
    side_margin_px = _read_page_number(page_text=kit_text, name="TALL_CONTENT_SIDE_PX")
    strip_side_px = _read_page_number(page_text=page_text, name="STRIP_SIDE_PX")
    hole_inset_px = _read_page_number(page_text=page_text, name="HOLE_INSET_PX")
    sliver_px = _read_page_number(page_text=page_text, name="TALL_SLIVER_PX")
    gap_px = _read_page_number(page_text=page_text, name="FRAME_GAP_PX")
    min_kept_share = _read_page_number(page_text=page_text, name="FILL_MIN_KEPT_SHARE")
    min_height_share = _read_page_number(page_text=page_text, name="FRAME_MIN_HEIGHT_SHARE")

    # 2. The film frame that holds this photo: as tall as the screen leaves room for, or as its photo can fill.
    file_name_list = _list_resource_files(frame["src"])
    if not file_name_list or not (media_dir / file_name_list[0]).is_file():
        return None  # no file of the project to measure; the build names a missing file itself
    with Image.open(media_dir / file_name_list[0]) as image:
        photo_width, photo_height = image.size
    screen_width, screen_height = TALL_FRAME
    frame_width = screen_width - 2 * (side_margin_px - hole_inset_px + strip_side_px)
    open_height = screen_height - 2 * (sliver_px + gap_px)
    filled_height = min(open_height, frame_width * photo_height / (min_kept_share * photo_width), 2 * photo_height)
    frame_height = filled_height if filled_height >= min_height_share * open_height else open_height

    # 3. The length of the drawn photo the box asks for, against the length the frame shows.
    cover_scale = max(frame_width / photo_width, frame_height / photo_height)
    drawn_width = photo_width * cover_scale
    drawn_height = photo_height * cover_scale
    for side, box_share, drawn_length, frame_length in (("width", frame["keep"]["w"], drawn_width, frame_width),
                                                        ("height", frame["keep"]["h"], drawn_height, frame_height)):
        if box_share * drawn_length > frame_length + 0.5:                  # the page allows half a pixel (`placeAxis`)
            largest_share = math.floor(100 * frame_length / drawn_length) / 100   # rounded down, so it works
            return (f"the part to keep of {frame['id']} ({file_name_list[0]}) is {box_share} of the photo's {side}, more than its "
                    f"film frame shows: keep at most {largest_share:.2f} of the {side}, round the people the words name, or "
                    f"choose a photo they fit in")

    return None


def list_film_keep_refusals(project: dict,
                            media_dir: Path) -> list[str]:
    """Give me one line for each frame of a Short's film whose `keep` box does not fit the frame, before the voice;
    `media_dir` holds the project's pictures. A film under a sign or a title has shorter frames, which only the page measures."""

    if KINDS_TO_FORMAT[project["kind"]] != video_format.SHORTS:
        return []
    page_text = (config.WEB_TEMPLATES_DIR / FILM_PAGE_NAME).read_text(encoding="utf-8")
    kit_text = (config.WEB_TEMPLATES_DIR.parent / "kit" / "page_kit.js").read_text(encoding="utf-8")
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] != FILM_TEMPLATE or scene["data"].get("marquee") or not scene.get("titleIsDefault"):
            continue
        kept_frame_list = [frame for frame in scene["data"]["frames"] if frame.get("keep")]
        for frame in kept_frame_list:
            refusal = _find_film_keep_refusal(page_text=page_text,
                                              kit_text=kit_text,
                                              frame=frame,
                                              media_dir=media_dir)
            if refusal is not None:
                refusal_list.append(f"scene {position} ({scene['title']}): {refusal}")

    return refusal_list


def _find_photo_focus_view(page_text: str,
                           box: dict,
                           photo_size: tuple[int, int],
                           frame_size: tuple[int, int]) -> tuple[float, float, float]:
    """Give me where a photo scene's camera ends when it goes to `box`: its middle across and down, as shares of the photo, and its
    zoom, worked out as the page does for a photo without a face."""

    # 1. The page's own numbers, read from it so the check and the page never disagree.
    max_pixel_size = _read_page_number(page_text=page_text, name="MAX_PIXEL_SIZE")
    push_in_share = _read_page_number(page_text=page_text, name="PUSH_IN_SHARE")
    height_share = _read_page_number(page_text=page_text, name="FOCUS_HEIGHT_SHARE")
    width_share = _read_page_number(page_text=page_text, name="FOCUS_WIDTH_SHARE")

    # 2. How close the box asks the camera to come, and how close the box's width and the photo's size let it.
    photo_width, photo_height = photo_size
    frame_width, frame_height = frame_size
    cover_scale = max(frame_width / photo_width, frame_height / photo_height)
    height_zoom = height_share * frame_height / (box["h"] * photo_height * cover_scale)
    width_zoom = width_share * frame_width / (box["w"] * photo_width * cover_scale * (1 + push_in_share))
    sharp_zoom = max(1.0, max_pixel_size / (cover_scale * (1 + push_in_share)))
    zoom = min(max(1.0, min(height_zoom, width_zoom)), sharp_zoom)

    # 3. The camera's middle goes to the box's middle, only as far as the photo's edges let it.
    half_width = min(0.5, frame_width / (2 * photo_width * cover_scale * zoom))
    half_height = min(0.5, frame_height / (2 * photo_height * cover_scale * zoom))
    middle_x = min(max(box["x"] + box["w"] / 2, half_width), 1 - half_width)
    middle_y = min(max(box["y"] + box["h"] / 2, half_height), 1 - half_height)

    return middle_x, middle_y, zoom


def _is_photo_too_small_to_zoom(page_text: str,
                                photo_size: tuple[int, int],
                                frame_size: tuple[int, int]) -> bool:
    """Tell me whether a photo of this size is already enlarged so much to fill the frame that the page never comes closer to it."""

    cover_scale = max(frame_size[0] / photo_size[0], frame_size[1] / photo_size[1])
    max_pixel_size = _read_page_number(page_text=page_text, name="MAX_PIXEL_SIZE")
    push_in_share = _read_page_number(page_text=page_text, name="PUSH_IN_SHARE")

    return cover_scale * (1 + push_in_share) >= max_pixel_size


def _is_view_change_seen(old_view: tuple[float, float, float],
                         new_view: tuple[float, float, float],
                         photo_size: tuple[int, int],
                         frame_size: tuple[int, int]) -> bool:
    """Tell me whether a viewer sees the camera go from `old_view` to `new_view` on a photo of this size."""

    shown_scale = max(frame_size[0] / photo_size[0], frame_size[1] / photo_size[1]) * new_view[2]
    shift_across = abs(new_view[0] - old_view[0]) * photo_size[0] * shown_scale / frame_size[0]
    shift_down = abs(new_view[1] - old_view[1]) * photo_size[1] * shown_scale / frame_size[1]
    zoom_change = max(new_view[2] / old_view[2], old_view[2] / new_view[2])

    return zoom_change >= SEEN_ZOOM_CHANGE or max(shift_across, shift_down) >= SEEN_SHIFT_SHARE


def _list_hidden_focus_lines(scene: dict,
                             page_text: str,
                             media_dir: Path,
                             frame_size: tuple[int, int],
                             words_per_second: float) -> list[str]:
    """Give me one line for each camera move of one photo scene that a viewer does not see, while the same picture stays longer than
    the drawing allows."""

    data = scene.get("data") or {}
    photo_list = data.get("photos") or [{"src": data.get("src") or "", "from_animation": 1}]
    box_dict = {str(box.get("id")): box for box in data.get("spots") or []}

    # 1. The seconds at which the picture changes for a viewer, and the moves that change nothing, at the pace the studio plans with.
    change_second_list = [0.0]
    hidden_move_list = []                                  # each unseen move: its second, its part, its photo and that photo's size
    view_dict: dict[str, tuple[float, float, float]] = {}  # where the camera stands on each photo so far
    scene_seconds = 0.0
    for number, animation in enumerate(scene.get("animations") or [], start=1):
        spoken_seconds = len(str(animation.get("words") or "").split()) / words_per_second
        started_list = [photo for photo in photo_list if int(photo["from_animation"]) <= number]
        if started_list and int(started_list[-1]["from_animation"]) == number:
            change_second_list.append(scene_seconds)
        file_name_list = _list_resource_files(started_list[-1]["src"]) if started_list else []
        for event in animation.get("events") or []:
            move_second = scene_seconds + float(event.get("at") or 0.0) * spoken_seconds
            box = box_dict.get(str((event.get("targets") or [""])[0]))
            is_measured = event.get("action") == PHOTO_FOCUS_ACTION and box is not None and not box.get("person") \
                and bool(file_name_list) and (media_dir / file_name_list[0]).is_file()
            if not is_measured:                            # a card or another step is a change; a face has camera rules of its own
                change_second_list.append(move_second)
                continue
            file_name = file_name_list[0]
            with Image.open(media_dir / file_name) as image:
                photo_size = image.size
            view = _find_photo_focus_view(page_text=page_text,
                                          box=box,
                                          photo_size=photo_size,
                                          frame_size=frame_size)
            if _is_view_change_seen(old_view=view_dict.get(file_name, PHOTO_WIDE_VIEW),
                                    new_view=view,
                                    photo_size=photo_size,
                                    frame_size=frame_size):
                change_second_list.append(move_second)
                view_dict[file_name] = view
            elif _is_photo_too_small_to_zoom(page_text=page_text, photo_size=photo_size, frame_size=frame_size):
                hidden_move_list.append((move_second, box["id"], file_name, photo_size))
            else:                                          # on a sharp, large photo the page's own slow push still changes the picture
                change_second_list.append(move_second)
        scene_seconds += spoken_seconds + LINE_PAUSE_SECONDS

    # 2. A move nobody sees is a fault where the picture then stays too long; elsewhere it is the very small move a photo may have.
    line_list = []
    for move_second, box_id, file_name, photo_size in hidden_move_list:
        held_from = max(second for second in change_second_list if second <= move_second)
        held_to = min([second for second in change_second_list if second > move_second], default=scene_seconds)
        if held_to - held_from <= picture_hold_service.HELD_LIMIT_S:
            continue
        line_list.append(f"the camera goes to the part {box_id!r} of {file_name}, but that photo ({photo_size[0]} x {photo_size[1]}) is "
                         f"too small for the camera to come closer, so the picture stays the same for about {held_to - held_from:.0f} s: give one of these sentences "
                         f"another photo, or take a larger copy of this one")

    return line_list


def list_hidden_photo_focus_refusals(project: dict,
                                     media_dir: Path) -> list[str]:
    """Give me one line for each camera move of a `spotlight_photo` scene that a viewer does not see while the picture stays too
    long, before the voice; `media_dir` holds the project's pictures."""

    is_short = KINDS_TO_FORMAT[project["kind"]] == video_format.SHORTS
    frame_size = TALL_FRAME if is_short else web_template_contract_service.WIDE_FRAME
    page_text = (config.WEB_TEMPLATES_DIR / PHOTO_PAGE_NAME).read_text(encoding="utf-8")
    words_per_second = WORDS_PER_SECOND_BY_LANGUAGE.get(str(project.get("language") or ""), WORDS_PER_SECOND)
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] != PHOTO_TEMPLATE or (scene.get("data") or {}).get("light") != PHOTO_EVEN_LIGHT:
            continue                                       # a light that goes to the part changes the picture by itself
        line_list = _list_hidden_focus_lines(scene=scene,
                                             page_text=page_text,
                                             media_dir=media_dir,
                                             frame_size=frame_size,
                                             words_per_second=words_per_second)
        refusal_list += [f"scene {position} ({scene['title']}): {line}" for line in line_list]

    return refusal_list


def _normalize_spoken_words(text: str) -> str:
    """Give me the words of `text` in small letters with one space round each, so whole words can be searched in it."""

    return f" {' '.join(re.findall(pattern=r'\w+', string=text.lower()))} "


def _find_unnamed_part_fault(box: dict,
                             words: str) -> str:
    """Give me why the camera has no reason to go to the part `box` while the voice says `words`; empty when the words name it."""

    named_by = str(box.get("named_by") or "").strip()
    if not named_by:
        return "no `named_by` says which words name it"
    if _normalize_spoken_words(named_by) not in _normalize_spoken_words(words):
        return f"its `named_by` words {named_by!r} are not spoken there"

    return ""


def _list_unnamed_box_refusals(scene: dict,
                               position: int) -> list[str]:
    """Give me one line for each camera move of a `spotlight_photo` or `footage_mix` scene to a part its sentence does not name."""

    data = scene.get("data") or {}
    box_list = list(data.get("spots") or []) + [box for item in data.get("footage") or [] for box in item.get("boxes") or []]
    box_dict = {str(box.get("id")): box for box in box_list}
    refusal_list = []
    for animation in scene.get("animations") or []:
        words = str(animation.get("words") or "")
        for event in animation.get("events") or []:
            box_id = str((event.get("targets") or [""])[0])
            if event.get("action") != "focus" or box_id not in box_dict:   # the tool names a box that is missing
                continue
            if box_dict[box_id].get("person"):                 # a face: whose it is, the checker of words and pictures judges
                continue
            fault = _find_unnamed_part_fault(box=box_dict[box_id], words=words)
            if fault:
                refusal_list.append(f"scene {position} ({scene['title']}): the camera goes to the part {box_id!r} of the photo while "
                                    f"the voice says {words!r}, and {fault}: write into the part's `named_by` the spoken words that "
                                    f"name what is seen there, or take the move out (the photo still moves a very little by itself) "
                                    f"or give the sentence a photo of what it names")

    return refusal_list


def list_unnamed_focus_refusals(project: dict) -> list[str]:
    """Give me one line for each camera move that goes to a part of a photo its sentence does not name (constitution rule 32)."""

    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] in CAMERA_BOX_TOOLS:
            refusal_list += _list_unnamed_box_refusals(scene=scene, position=position)
        if scene["template"] != RULER_TEMPLATE:
            continue
        frame_dict = {frame["id"]: frame for frame in scene["data"]["frames"]}
        focus_count_dict: dict[str, int] = {}         # how many times the camera went on to a part of each frame so far
        for animation in scene["animations"]:
            for event in animation.get("events") or []:
                frame_id = str((event.get("targets") or [""])[0])
                if event["action"] != RULER_FOCUS_ACTION or frame_id not in frame_dict:
                    continue
                focus_number = focus_count_dict.get(frame_id, 0)
                focus_count_dict[frame_id] = focus_number + 1
                box = frame_dict[frame_id].get(RULER_FOCUS_BOXES[focus_number]) if focus_number < len(RULER_FOCUS_BOXES) else None
                if not box:
                    continue                          # the page names a box that is missing
                words = str(animation.get("words") or "")
                fault = _find_unnamed_part_fault(box=box, words=words)
                if not fault:
                    continue
                refusal_list.append(f"scene {position} ({scene['title']}): the camera moves in on a part of the photo {frame_id} "
                                    f"while the voice says {words!r}, and {fault}: write into the {RULER_FOCUS_BOXES[focus_number]} box "
                                    f"the spoken words that name this part, or take the focus out and give the sentence another photo")

    return refusal_list


def list_missing_space_refusals(project: dict) -> list[str]:
    """Give me one line for each place in the spoken words or a subtitle where no space follows a comma, a colon or a full stop."""

    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        for animation in scene.get("animations") or []:
            for field_name in ("words", "subtitle"):
                text = str(animation.get(field_name) or "")
                for match in MISSING_SPACE_PATTERN.finditer(text):
                    refusal_list.append(f"scene {position} ({scene['title']}): the {field_name} miss a space in {match.group()!r}, "
                                        f"in {text!r}: write the space, since a subtitle is drawn as it is written")

    return refusal_list


def list_scene_data_refusals(project: dict) -> list[str]:
    """Give me one line for each scene whose data breaks its tool's shape (too many spots or photos), before the voice."""

    is_short = KINDS_TO_FORMAT[project["kind"]] == video_format.SHORTS
    frame = TALL_FRAME if is_short else web_template_contract_service.WIDE_FRAME
    contract_dict = web_template_contract_service.load_web_template_contracts()
    refusal_list = []
    for position, scene in enumerate(project["scenes"], start=1):
        if scene["template"] not in contract_dict:
            continue
        fault_list = web_template_contract_service.list_data_shape_faults(template=scene["template"],
                                                                          scene_data=scene.get("data") or {},
                                                                          frame=frame)
        refusal_list += [f"scene {position} ({scene['title']}): {fault}" for fault in fault_list]
        if not fault_list and scene["template"] not in ANIMATION_CHECK_LEFT_OUT_TEMPLATES:
            refusal_list += [f"scene {position} ({scene['title']}): {fault}"
                             for fault in _list_animation_faults(scene=scene, frame=frame)]
        if scene["template"] == DIVE_TEMPLATE:
            city_refusal = _find_dive_city_refusal(scene)
            if city_refusal is not None:
                refusal_list.append(f"scene {position} ({scene['title']}): {city_refusal}")

    return refusal_list
