"""What a run's video format means in pixels: the size of the finished file and where a scene sits on a tall canvas."""

from __future__ import annotations

import config
from models import output_kind, video_format


def read_format(run_input: dict) -> str:
    """Give me the format a run was asked for; a run begun before there was a choice is wide."""

    return str(run_input.get("videoFormat") or video_format.UNRECORDED_VIDEO_FORMAT)


def find_allowed_templates(run_input: dict) -> list[str]:
    """Give me the templates the planner and the director may choose for this run: in a tall run only those that draw whole
    inside the tall frame, and in a wide run every template but those drawn for the tall frame alone."""

    render = config.settings.render
    if read_format(run_input) == video_format.SHORTS:
        return [name for name in render.allowed_templates if name in render.tall_templates]

    return [name for name in render.allowed_templates if name not in render.tall_only_templates]


def find_made_for(template: str) -> str:
    """Give me the one frame a template is drawn for, "tall" or "wide", or "" when it draws in both."""

    render = config.settings.render
    if template in render.tall_only_templates:
        return "tall"

    return "" if template in render.tall_templates else "wide"


def find_worker_templates(run_input: dict) -> list[str]:
    """Give me the templates the planner and the director may choose: the run's allowed ones, without those a worker
    never chooses unless the owner's request names one in backticks."""

    section_dict = (run_input.get("request") or {}).get("sections") or {}
    request_text = "\n".join(str(text) for text in section_dict.values())
    blocked_set = {name for name in config.settings.render.worker_blocked_templates if f"`{name}`" not in request_text}

    return [name for name in find_allowed_templates(run_input) if name not in blocked_set]


def read_canvas(format_name: str) -> tuple[int, int]:
    """Give me the width and the height of the finished file for `format_name`."""

    video = config.settings.video
    if format_name == video_format.SHORTS:
        return video.shorts_width, video.shorts_height

    return video.width, video.height


def read_scene_canvas(format_name: str,
                      kind_name: str = "") -> tuple[int, int]:
    """Give me the size a scene is drawn at: the wide video's own, or the tall format's (1080 x 1400 by default: the
    scene fills the canvas from under the route strip to over the captions). A lone tall animation has no route strip,
    captions or other scenes, so its scene is the whole 1080 x 1920 canvas."""

    video = config.settings.video
    if format_name == video_format.SHORTS and kind_name == output_kind.ANIMATION:
        return video.shorts_width, video.shorts_height
    if format_name == video_format.SHORTS:
        return video.shorts_scene_width, video.shorts_scene_height

    return video.width, video.height


def read_scene_top(canvas_height: int,
                   scene_height: int) -> int:
    """Give me the row where a scene's picture starts on a tall canvas: under the top margin the feeds cover and the
    route strip, and no lower than centred between the margins when the scene is shorter than that space."""

    video = config.settings.video
    if scene_height >= canvas_height:
        return 0                                              # a scene drawn on the whole screen
    free = canvas_height - video.shorts_safe_top_px - video.shorts_safe_bottom_px - scene_height
    start = video.shorts_safe_top_px + video.shorts_route_band_px
    if scene_height >= canvas_height - start - video.shorts_safe_bottom_px - 40:
        return start                                          # a tall scene fills the space under the route strip

    return video.shorts_safe_top_px + max(0, free) // 2
