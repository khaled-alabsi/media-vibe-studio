"""Where a scene's avatar stands on the screen, when the owner chose it in the studio: always a circle, in one of the
four corners, small or large, or no face at all. d2v's own presenter has one place per kind of video
(`presenter_place_service`); this module gives every other choice its place, and says which choice is d2v's own, so a
scene that keeps it is drawn exactly as a scene of any other video."""

from __future__ import annotations

import config
from models import video_format
from services import video_format_service

NO_AVATAR = "none"                                            # the scene shows no face
CIRCLE = "circle"                                             # the face's picture, cut round: the only shape a face has
SHAPES = (NO_AVATAR, CIRCLE)
CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")
SIZES = ("small", "large")
WIDE_LARGE_SIDE_GROWTH = 1.6                                  # a wide video's large side, as a multiple of its small one
WIDE_LARGE_MAX_SHARE = 0.5                                    # and never more than this share of the screen's height
WIDE_BOTTOM_SHARE = 0.82                                      # a wide video's captions start below this share of the height
TALL_TITLE_TOP_PX = 220                                       # a tall scene's title starts this far under the scene's top (page_kit.js)
TALL_TITLE_LINE_PX = 60                                       # one line of that title, 48 px type
TALL_TITLE_LINES = 2                                          # a long title wraps to two lines
TALL_DEFAULT_CORNER ="top-right"                             # d2v's presenter: a small round face at the top right
WIDE_DEFAULT_CORNER = "bottom-right"                          # d2v's presenter: a small face in the bottom-right corner


def find_default_corner(is_tall: bool) -> str:
    """Give me the corner d2v's own presenter stands in for this shape of video."""

    return TALL_DEFAULT_CORNER if is_tall else WIDE_DEFAULT_CORNER


def is_default_look(is_tall: bool,
                    corner: str,
                    size: str) -> bool:
    """Say whether a look is the one d2v's own presenter has, which its scenes already keep clear: a small round face in
    the kind's own corner."""

    return size == "small" and corner == find_default_corner(is_tall)


def _find_side(is_tall: bool,
               size: str) -> int:
    presenter, video = config.settings.presenter, config.settings.video
    if is_tall:
        return presenter.shorts_face_side_px if size == "small" else round(
            video.shorts_width * presenter.shorts_opening_width_share) // 2 * 2
    small_side = round(video.width * presenter.landscape_width_share) // 2 * 2
    if size == "small":
        return small_side

    return min(round(small_side * WIDE_LARGE_SIDE_GROWTH), round(video.height * WIDE_LARGE_MAX_SHARE)) // 2 * 2


def _find_tall_title_bottom() -> int:
    """Give me the row a tall scene's title block ends at, even when the title wraps to two lines: the title starts
    `TALL_TITLE_TOP_PX` under the scene's top, and a face that is not d2v's own presenter does not make it narrower."""

    video = config.settings.video
    scene_top = video_format_service.read_scene_top(video.shorts_height, video.shorts_scene_height)

    return scene_top + TALL_TITLE_TOP_PX + TALL_TITLE_LINES * TALL_TITLE_LINE_PX


def find_avatar_place(is_tall: bool,
                      corner: str,
                      size: str) -> tuple[int, int, int]:
    """Give me where the avatar's square stands on the screen, as (left, top, side) in pixels: against the chosen
    corner, a tall video's bottom corners just above the captions, a wide video's above them too. In a tall video a
    top corner other than d2v's own presenter place (a small circle at the top right, which narrows the title) starts
    under the title, so the face never covers it."""

    presenter, video = config.settings.presenter, config.settings.video
    side = _find_side(is_tall=is_tall, size=size)
    is_left, is_top = corner.endswith("left"), corner.startswith("top")
    if is_tall:
        edge = presenter.shorts_face_right_px
        left = edge if is_left else video.shorts_width - side - edge
        if not is_top:
            top = video.shorts_caption_top_px - side - presenter.margin_px
        elif is_default_look(is_tall=True, corner=corner, size=size):
            top = presenter.shorts_face_top_px
        else:
            top = _find_tall_title_bottom() + presenter.margin_px

        return left, top, side
    edge = presenter.margin_px
    left = edge if is_left else video.width - side - edge
    top = edge if is_top else round(video.height * WIDE_BOTTOM_SHARE) - side

    return left, top, side


def list_avatar_places(is_tall: bool) -> dict:
    """Give me where the avatar's square stands on the screen for every size and corner, as {size: {corner: [left, top,
    side]}} in pixels."""

    return {size: {corner: list(find_avatar_place(is_tall=is_tall, corner=corner, size=size)) for corner in CORNERS}
            for size in SIZES}


def find_scene_avatar_box(format_name: str,
                          kind_name: str,
                          place: tuple[int, int, int]) -> dict:
    """Give me the part of a scene's picture the avatar at `place` stands over, in the scene's own pixels and with the
    presenter's margin around it, as {left, top, right, bottom}: what a scene's drawing keeps clear of."""

    screen_width, screen_height = video_format_service.read_canvas(format_name)
    scene_width, scene_height = video_format_service.read_scene_canvas(format_name, kind_name)
    scene_left = (screen_width - scene_width) // 2
    scene_top = (video_format_service.read_scene_top(screen_height, scene_height)
                 if format_name == video_format.SHORTS else 0)
    margin = config.settings.presenter.margin_px
    left, top, side = place

    return {"left": max(0, left - margin - scene_left), "top": max(0, top - margin - scene_top),
            "right": min(scene_width, left + side + margin - scene_left),
            "bottom": min(scene_height, top + side + margin - scene_top)}
