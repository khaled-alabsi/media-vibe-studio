"""What the live view needs to show one scene: d2v builds the template page's timeline and colours from the scene, with
the same checks a video's scene passes, so a problem shows while the scene is made."""

from __future__ import annotations

import re
import sys
import threading
from pathlib import Path, PurePath

import pydantic

import animation_timing_service
import plain_findings
import repo_paths
from studio_errors import StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
sys.path.insert(0, str(repo_paths.D2V_DIR / "renderer"))

import event_timing  # noqa: E402  d2v's renderer: each event's start second
import theme  # noqa: E402  d2v's renderer: the looks' colours
from models import output_kind, video_format  # noqa: E402
from models.scene_plan_request import ScenePlanRequest  # noqa: E402
from schemas.visual_spec import VisualSpec  # noqa: E402
from services import avatar_look_service  # noqa: E402  where a studio scene's avatar stands
from services import presenter_place_service  # noqa: E402  where d2v's own presenter stands
from services import studio_project_service  # noqa: E402  the headline a scene prints
from services import timeline_compile_service  # noqa: E402
from services import unchosen_picture_service  # noqa: E402  the boxes that wait for a picture

PREVIEW_FPS = 30                                          # the live view seeks by time; the rate only fills the timeline
STYLE_LOCK = threading.Lock()                             # `theme.apply_style` changes the module's colours for everyone
SCHEMA_FINDING_CODE = "SPEC_SCHEMA"                       # d2v's own code for a scene of the wrong shape
COLOUR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")         # a colour the page's colour box gives
SERVED_REPO_FOLDER = "media-vibe-studio"                  # the server hands the repository's files out below /media-vibe-studio/
MEDIA_DIR_NAME = "media"                                  # a project's kept pictures, made or uploaded: `resource:<file>`


def _build_visual_spec(scene: dict) -> VisualSpec:
    animation_event_list = [{"animation": index, "events": studio_project_service.list_animation_events(animation=animation)}
                       for index, animation in enumerate(scene["animations"], start=1)]

    header = studio_project_service.find_scene_header(scene=scene)

    return VisualSpec(template=scene["template"], header=header, header_line=scene.get("titleLine") or "",
                      web_data=scene["data"], animations=animation_event_list)


def _make_paths_servable(value: object,
                         project_dir: Path | None = None) -> object:
    """A picture d2v found is a file path on this machine; the page asks the studio's server for it by its path inside
    the repository, under `/media-vibe-studio/`, however this machine writes the path (`C:\\...` or `/Users/...`). A
    picture the project keeps (made or uploaded) is asked for by the project's own media address."""

    if isinstance(value, str) and PurePath(value).is_absolute():
        path = Path(value)
        if project_dir is not None and path.parent == project_dir / MEDIA_DIR_NAME:
            return f"/api/projects/{project_dir.name}/{MEDIA_DIR_NAME}/{path.name}"
        if path.is_relative_to(repo_paths.REPO_ROOT):
            return f"/{SERVED_REPO_FOLDER}/{path.relative_to(repo_paths.REPO_ROOT).as_posix()}"
    if isinstance(value, dict):
        return {key: _make_paths_servable(value=item, project_dir=project_dir) for key, item in value.items()}
    if isinstance(value, list):
        return [_make_paths_servable(value=item, project_dir=project_dir) for item in value]

    return value


def _build_style(style_name: str,
                 colours: dict) -> dict:
    with STYLE_LOCK:
        theme.apply_style(style_name)
        known_name = style_name if style_name in theme.STYLES else "dark"
        style = dict(theme.STYLES[known_name])
        style["NAME"] = known_name
        style["HEADER"] = theme.find_header_colour()
    accent = colours.get("accent")
    if accent:
        if not COLOUR_PATTERN.match(str(accent)):
            raise StudioRequestError(f"the accent colour {accent!r} is not a colour written as #rrggbb")
        style["ACCENT"] = str(accent)

    return style


def list_style_names() -> list[str]:
    """Give me the looks a scene can have: dark, whiteboard, chalkboard, blueprint, neon, arcade."""

    return sorted(theme.STYLES)


def list_style_colours() -> dict[str, dict]:
    """Give me each look's own background, text and accent colour, so the page can show the look and offer its accent, and
    the colour each colour word of a contract draws in it (`strokes`: "success" is green, "danger" the look's red), the way
    the tools' pages read them (page_kit.js `resolveColour`), so a colour box can show a swatch of it."""

    return {name: {"background": look["BACKGROUND"], "text": look["TEXT"], "accent": look["ACCENT"],
                   "strokes": {**look["STYLE_STROKES"], "danger": look["CROSS_OUT"], "accent": look["ACCENT"]}}
            for name, look in theme.STYLES.items()}


def estimate_timing(scene: dict) -> dict:
    """Give me a scene's animations with their start and end seconds, from their words at the voice's pace."""

    return animation_timing_service.estimate_timing_for_scene(scene=scene)


def find_face_place(scene: dict,
                    resolution: tuple[int, int]) -> dict:
    """Give me the timeline's keys for the part of a scene's picture its face stands over, as the video's build writes
    them (`scene_build_service`): `presenterBox`, and for d2v's own small face in a tall scene `presenterFace`; nothing
    for a scene with no face. A frame taller than wide is a Short."""

    is_tall = resolution[1] > resolution[0]
    look = studio_project_service._build_avatar_look(project={"kind": "short" if is_tall else "long"}, scene=scene)
    if look["shape"] == avatar_look_service.NO_AVATAR:
        return {}
    format_name = video_format.SHORTS if is_tall else video_format.LANDSCAPE
    if not look["isDefault"]:
        return {"presenterBox": avatar_look_service.find_scene_avatar_box(format_name=format_name, kind_name=output_kind.VIDEO,
                                                                         place=tuple(look["place"]))}
    place = {}
    box = presenter_place_service.find_scene_presenter_box(presenter=look["face"], format_name=format_name,
                                                           kind_name=output_kind.VIDEO, template=scene["template"])
    if box is not None:
        place["presenterBox"] = box
    face = presenter_place_service.find_scene_presenter_face(presenter=look["face"], format_name=format_name,
                                                             kind_name=output_kind.VIDEO, template=scene["template"])
    if face is not None:
        place["presenterFace"] = face

    return place


def build_scene_preview(scene: dict,
                        resolution: tuple[int, int],
                        style_name: str,
                        colours: dict | None = None,
                        project_dir: Path | None = None) -> dict:
    """Give me what the live view needs to show one scene: the page's timeline and colours, the animations' timing, and
    every problem d2v's checks found. `colours` changes the look's own colours ({"accent": "#rrggbb"}); `project_dir`
    is the scene's project, whose kept pictures a `resource:` name draws."""

    # 1. Each animation's start and end, from its words at the voice's pace.
    timing = estimate_timing(scene=scene)

    # 2. d2v's checks and the page's timeline, with each event's start second.
    picture_dir = project_dir / MEDIA_DIR_NAME if project_dir is not None else None
    timeline, finding_list = compile_scene_timeline(scene=scene, timing=timing, resolution=resolution,
                                                    style_name=style_name, fps=PREVIEW_FPS, picture_dir=picture_dir,
                                                    is_live_view=True)
    if timeline is None:
        return {"timeline": None, "style": None, "timing": timing, "findings": finding_list}

    # 3. The part of the picture the scene's face stands over, as the video's build gives it, so the board keeps clear of it.
    timeline.update(find_face_place(scene=scene, resolution=resolution))
    servable_timeline = _make_paths_servable(value=timeline, project_dir=project_dir)

    return {"timeline": servable_timeline, "style": _build_style(style_name=style_name, colours=colours or {}),
            "timing": timing, "findings": finding_list}


def compile_scene_timeline(scene: dict,
                           timing: dict,
                           resolution: tuple[int, int],
                           style_name: str,
                           fps: int,
                           picture_dir: Path | None = None,
                           is_live_view: bool = False) -> tuple[dict | None, list[dict]]:
    """Give me d2v's timeline of one scene at the given animation timing, its every event placed at its start second, and
    every problem d2v's checks found; the timeline is None when a check refuses the scene. A scene of the wrong shape is
    a finding, never a crash. `picture_dir` holds the project's kept pictures a `resource:` name draws; None for none.
    `is_live_view` leaves out a thing the library lacks and names its box, where the video's build has its picture made."""

    # a thing typed that no picture of the library shows stopped the whole scene: the live view draws the scene without it
    unknown_list = unchosen_picture_service.list_unknown_things(template=scene["template"], scene_data=scene["data"]) if is_live_view else []
    if unknown_list:
        scene = {**scene, "data": unchosen_picture_service.leave_out_unknown_things(scene_data=scene["data"], unknown_list=unknown_list)}
    # a picture the person has not chosen yet is drawn as a grey place, and named among the problems
    unchosen_list = unchosen_picture_service.list_unchosen_pictures(template=scene["template"], scene_data=scene["data"])
    if unchosen_list:
        filled_data = unchosen_picture_service.fill_unchosen_pictures(scene_data=scene["data"], unchosen_list=unchosen_list, resolution=resolution)
        scene = {**scene, "data": filled_data}
    try:
        spec = _build_visual_spec(scene=scene)
    except pydantic.ValidationError as error:     # the owner is still typing: show what is wrong beside the scene
        finding_list = [{"code": SCHEMA_FINDING_CODE, "detail": f"{'.'.join(str(part) for part in item['loc'])}: "
                                                                 f"{item['msg']}"} for item in error.errors()]
        return None, finding_list
    # the plan carries only the pictures' folder: a studio scene has no director's plan to check it against
    plan = None
    if picture_dir is not None:
        plan = ScenePlanRequest(template=spec.template, cast_dict={}, on_screen_dict={}, resource_dir=picture_dir)
    timeline, report = timeline_compile_service.compile_timeline(spec=spec, scene=timing, resolution=resolution,
                                                                 fps=fps, plan=plan)
    finding_list = plain_findings.say_for_the_studio(report.as_dict()["findings"])
    unchosen_finding_list = [{"code": unchosen_picture_service.UNCHOSEN_CODE, "detail": unchosen.detail, "fix": unchosen.fix}
                             for unchosen in unchosen_list]
    if timeline is None:      # a grey place has no drawing: that the picture is still to be chosen says it all
        other_list = [finding for finding in finding_list if not (unchosen_list and finding["code"] == "DRAWING_NOT_MADE")]
        return None, unchosen_finding_list + other_list
    finding_list += unchosen_finding_list
    finding_list += [{"code": unchosen_picture_service.UNKNOWN_CODE, "detail": unknown.detail, "fix": unknown.fix}
                     for unknown in unknown_list]
    placed_timeline = event_timing.place_event_starts(timeline=timeline)
    placed_timeline["style"] = style_name
    if is_live_view:      # the page then draws on without a name it does not know yet, and says so (`leaveOutUnknown` in page_kit.js)
        placed_timeline["isLiveView"] = True

    return placed_timeline, finding_list


def find_style(style_name: str,
               colours: dict | None = None) -> dict:
    """Give me the look's colours as the renderer's web runner reads them, with the colours the project changed."""

    return _build_style(style_name=style_name, colours=colours or {})
