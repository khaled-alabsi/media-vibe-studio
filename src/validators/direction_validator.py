"""Validate the director's plan in `04_direction.json` against the outline and the script. A pure function over bytes."""

from __future__ import annotations

import json
import re
from pathlib import Path

import config
from models import live_plan
from models import output_contract
from models.validation_report import ValidationReport
from services import call_log_service
from services import icon_library_service
from services import music_bed_service
from services import picture_source_service
from services import presenter_place_service
from services import template_data_service
from utils import json_store_utils
from validators import chain_response_validator

CAST_TEMPLATES = ("diagram", "sequence", "log")               # the templates whose parts are cast members
CAST_LIMITS = {"diagram": template_data_service.MAX_NODES,    # parts on screen a template holds at most
               "sequence": template_data_service.MAX_PARTICIPANTS}
CAST_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*")               # a Mermaid node id and a sequence participant id both
LOOK_PREFIXES = (picture_source_service.PHOTO_PREFIX, picture_source_service.ICON_PREFIX,
                 picture_source_service.PROP_PREFIX,
                 picture_source_service.OBJECT_PREFIX,
                 picture_source_service.MAKE_PREFIX,
                 # casting's instruction offers a `screen:` look (a bill as a drawn receipt); refused here, a finished
                 # run whose casting chose one could not be resumed or have one scene redone
                 picture_source_service.SCREEN_PREFIX)        # what a cast member's picture can be: a casting recast
CODES = ("C_MISSING", "DIRECTION_SCENES", "DIRECTION_CAST_ID", "DIRECTION_CAST_LABEL", "DIRECTION_TEMPLATE",
         "DIRECTION_SHOTS", "DIRECTION_SHOT_CAST", "DIRECTION_SCENE_CAST", "DIRECTION_ACTION",
         "DIRECTION_ICON", "DIRECTION_LOOK", "PERSON_NOT_OFFERED", "DIRECTION_MUSIC",
         "DIRECTION_LAYOUT")                                  # every code it reports


def _check_cast(report: ValidationReport,
                cast: list[dict]) -> set[str]:
    """Check every cast member's id and label, and give me the ids."""

    cast_ids: set[str] = set()
    for member in cast:
        member_id = str(member.get("id", ""))
        if member_id in cast_ids or not CAST_ID.fullmatch(member_id):
            problem = "used twice" if member_id in cast_ids else "not an id"
            report.add("DIRECTION_CAST_ID", f"cast id {member_id!r} is {problem}",
                       fix="give each cast member its own id of letters, digits and `_`, starting with a letter")
        cast_ids.add(member_id)
        label = str(member.get("label", "")).strip()
        if not label or len(label) > template_data_service.MAX_LABEL_CHARS:
            report.add("DIRECTION_CAST_LABEL", f"cast `{member_id}` label {label!r} has {len(label)} characters",
                       fix=f"name it in 1 to {template_data_service.MAX_LABEL_CHARS} characters, the narration's word")
        icon = str(member.get("icon", "") or "")
        if icon and icon_library_service.is_installed() and not icon_library_service.is_icon_known(icon):
            report.add("DIRECTION_ICON", f"cast `{member_id}` names icon {icon!r}, which the icon library does not hold",
                       fix="give `\"\"` as its icon: the video draws no icons, and casting chooses its picture")
        # the casting agent's look; a plan written before casting existed has none, and is drawn as before
        look = member.get("look")
        # a drawn `person:` figure is refused by its own finding, which names what a person is instead
        person_source_list = [str(source).strip() for source in (look, member.get("stands_for"))
                              if str(source or "").strip().startswith(picture_source_service.PERSON_PREFIX)]
        for person_source in person_source_list:
            picture_source_service.refuse_drawn_person(source=person_source, report=report)
        is_person_look = str(look or "").strip().startswith(picture_source_service.PERSON_PREFIX)
        if look is not None and look != "" and not is_person_look and not str(look).startswith(LOOK_PREFIXES):
            report.add("DIRECTION_LOOK", f"cast `{member_id}` has look {look!r}",
                       fix=f"give a look that starts with one of {', '.join(LOOK_PREFIXES)}, or \"\" for no picture")

    return cast_ids


def _check_shot(report: ValidationReport,
                slug: str,
                template: str,
                shot: dict,
                cast_ids: set[str]) -> None:
    animation = shot.get("animation")
    names = [str(name) for name in shot.get("on_screen") or []]
    unknown = [name for name in names if name not in cast_ids]
    if unknown:
        report.add("DIRECTION_SHOT_CAST", f"`{slug}` animation {animation} puts {unknown} on screen; the cast does not hold them",
                   fix="put only cast ids on screen, or add the part to the cast")
    if names and template not in CAST_TEMPLATES:
        report.add("DIRECTION_SHOT_CAST", f"`{slug}` is a `{template}` scene, and animation {animation} puts {names} on screen",
                   fix=f"leave `on_screen` empty in a `{template}` scene: only {', '.join(CAST_TEMPLATES)} scenes "
                       "draw cast members")
    if not str(shot.get("action", "")).split():
        report.add("DIRECTION_ACTION", f"`{slug}` animation {animation} has no action",
                   fix="say what changes during the animation")


def _check_layout(report: ValidationReport,
                  slug: str,
                  template: str,
                  shot: dict,
                  animation_speaker: str,
                  scene_speaker_set: set[str],
                  face_id_set: set[str]) -> None:
    """Check the live layout of one shot: the faces it shows must be ones the scene has a talking clip for."""

    animation = shot.get("animation")
    layout = str(shot.get("layout") or live_plan.LAYOUT_SMALL)
    partner = str(shot.get("partner") or "")
    if layout not in live_plan.LAYOUTS:
        report.add("DIRECTION_LAYOUT", f"`{slug}` animation {animation} has the layout {layout!r}",
                   fix=f"give one of {', '.join(live_plan.LAYOUTS)}")
        return
    if partner and layout != live_plan.LAYOUT_SPLIT:
        report.add("DIRECTION_LAYOUT", f"`{slug}` animation {animation} names the partner {partner!r} but its layout is "
                                       f"`{layout}`", fix="give `partner` only with the layout `split`, else \"\"")
    if layout == live_plan.LAYOUT_SMALL:
        return
    # a face is shown only while it has a clip: the presenter's (a tall title too, where she opens the video), and the
    # clip of each character with a face who says an animation of the scene (never in a title or the hosts)
    speaking_face_set = {speaker for speaker in scene_speaker_set if speaker in face_id_set}
    shown_set = {name for name in (animation_speaker, partner) if name}
    for name in sorted(shown_set):
        if name == live_plan.NARRATOR:
            has_clip = presenter_place_service.is_presenter_shown(template=template, is_tall=True)
        else:
            has_clip = name in speaking_face_set and presenter_place_service.is_character_face_shown(template)
        if not has_clip:
            report.add("DIRECTION_LAYOUT", f"`{slug}` animation {animation} (`{layout}`) shows {name!r}, who has no talking face "
                                           f"in this scene",
                       fix="show only the narrator or a character with a face who says an animation of this scene, in a "
                           "scene that is not a `hosts` scene (a `title` scene shows the narrator only); otherwise "
                           "give `small`")
    if layout == live_plan.LAYOUT_SPLIT and (not partner or partner == animation_speaker):
        report.add("DIRECTION_LAYOUT", f"`{slug}` animation {animation} is a `split` with the partner {partner!r}",
                   fix="name as `partner` the other face on the screen, not the speaker of the animation")


def _check_scene(report: ValidationReport,
                 scene: dict,
                 script_scene: dict,
                 cast_ids: set[str],
                 allowed_templates: list[str],
                 face_id_set: set[str]) -> None:
    slug = str(scene.get("id"))
    template = str(scene.get("template"))
    if template not in allowed_templates:
        report.add("DIRECTION_TEMPLATE", f"`{slug}` uses template `{template}`",
                   fix=f"choose one of {', '.join(allowed_templates)}")
    shots = scene.get("shots") or []
    expected_animations = list(range(1, len(script_scene.get("animations", [])) + 1))
    shot_animations = [shot.get("animation") for shot in shots]
    if shot_animations != expected_animations:
        report.add("DIRECTION_SHOTS", f"`{slug}` has shots for animations {shot_animations}",
                   fix=f"give exactly one shot per animation of the script, numbered {expected_animations}")
    shown_ids: set[str] = set()
    animation_list = script_scene.get("animations", [])
    scene_speaker_set = {animation.get("speaker") or live_plan.NARRATOR for animation in animation_list}
    for shot in shots:
        _check_shot(report, slug, template, shot, cast_ids)
        shown_ids.update(str(name) for name in shot.get("on_screen") or [] if name in cast_ids)
        number = shot.get("animation")
        if isinstance(number, int) and 1 <= number <= len(animation_list):      # a wrong animation list is DIRECTION_SHOTS
            _check_layout(report=report, slug=slug, template=template, shot=shot,
                          animation_speaker=animation_list[number - 1].get("speaker") or live_plan.NARRATOR,
                          scene_speaker_set=scene_speaker_set, face_id_set=face_id_set)
    limit = CAST_LIMITS.get(template)
    if limit is not None and len(shown_ids) > limit:
        report.add("DIRECTION_SCENE_CAST", f"`{slug}` puts {len(shown_ids)} cast members on screen; a `{template}` "
                                           f"scene holds {limit}",
                   fix=f"show at most {limit} in this scene, or split it into two scenes' worth of shots")


def validate_direction_file(paths,
                            allowed_templates: list[str]) -> ValidationReport:
    """Judge the plan on disk: one entry per outline scene, in order, one shot per script animation, every name in the cast."""

    report = ValidationReport(subject=output_contract.DIRECTION_FILE)
    for code in CODES:
        report.mark_ran(code)
    direction_path = Path(paths.output_root) / output_contract.DIRECTION_FILE
    if not direction_path.is_file():
        report.add("C_MISSING", "the director's plan was not written", fix="answer with the cast and every scene's shots")
        return report
    direction = json_store_utils.read_json(direction_path)
    items = json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))["items"]
    script = json_store_utils.read_json(Path(paths.output_root) / output_contract.SCRIPT_FILE)
    scene_ids = [scene.get("id") for scene in direction.get("scenes", [])]
    outline_ids = [item["slug"] for item in items]
    if scene_ids != outline_ids:
        report.add("DIRECTION_SCENES", f"the plan's scene ids are {scene_ids}",
                   fix=f"plan exactly these scenes in this order: {outline_ids}")
        return report
    music = str(direction.get("music") or "")
    if music:
        try:
            music_bed_service.find_music_track(music)
        except music_bed_service.MusicTrackUnknown as unknown:
            report.add("DIRECTION_MUSIC", str(unknown), fix="name a track from the music list, or give \"\" for none")
    cast_ids = _check_cast(report, direction.get("cast", []))
    face_id_set = {character["id"] for character in script.get("characters") or [] if character.get("face")}
    for scene, script_scene, item in zip(direction["scenes"], script["scenes"], items):
        _check_scene(report, scene, script_scene, cast_ids, allowed_templates, face_id_set)
        # the planner's agenda scene draws the route of stops, and no other scene does
        is_agenda_scene = item.get("role") == "agenda"
        if is_agenda_scene != (scene.get("template") == config.AGENDA_TEMPLATE):
            report.add("DIRECTION_TEMPLATE", f"`{item['slug']}` ({item.get('role')}) uses template "
                                             f"`{scene.get('template')}`",
                       fix=f"draw the agenda scene, and only it, with `{config.AGENDA_TEMPLATE}`")

    return report


def validate_direction_attempt(paths,
                               allowed_templates: list[str]) -> ValidationReport:
    """Judge one director attempt: how the call ended first, then the file the program wrote."""

    report = chain_response_validator.validate_chain_response(
        call_log_service.build_call_log_path(paths, "direct"), output_contract.DIRECTION_FILE)
    if not report.ok:
        return report

    return validate_direction_file(paths, allowed_templates)
