"""Where the presenter `--presenter` stands on the screen, worked out in one place: the assembly lays her clip there,
and each scene she speaks over is drawn with that part of its picture kept free."""

from __future__ import annotations

import config
from models import output_kind
from models import video_format
from services import video_format_service

# a title's picture fills the screen and the hosts speak themselves: neither gets the presenter, but in a tall video the
# title is the opening, where she stands big before she goes small into the corner of every later scene
NO_PRESENTER_TEMPLATES = ("title", "hosts")
OPENING_TEMPLATE = "title"
LANDSCAPE_PRESENTER_BOTTOM_SHARE = 0.82                       # a wide video's captions start below this share of the height


def is_presenter_shown(template: str,
                       is_tall: bool) -> bool:
    """Say whether the presenter speaks over a scene of `template`: every scene but a title and the hosts, and in a
    tall video the title too, where she opens the video big."""

    return template not in NO_PRESENTER_TEMPLATES or (is_tall and template == OPENING_TEMPLATE)


def find_presenter_place(video: config.VideoSettings,
                         is_tall: bool,
                         is_opening: bool = False) -> tuple[int, int, int]:
    """Where the presenter's square stands on the screen, as (left, top, side) in pixels: in a wide video in the
    bottom-right corner above the captions; in a tall one in a large round window at the top right of the opening
    title and, in every later scene, a small round face at the top right on the row of the scene's title (the owner:
    "split the start screen between the presenter and the title", demo 7 "Ok, accepted"; then "option 1: a small round
    face at the top right")."""

    presenter = config.settings.presenter
    if is_tall and is_opening:
        side = round(video.shorts_width * presenter.shorts_opening_width_share) // 2 * 2

        return video.shorts_width - side - presenter.margin_px, presenter.shorts_opening_top_px, side
    if is_tall:
        side = presenter.shorts_face_side_px

        return video.shorts_width - side - presenter.shorts_face_right_px, presenter.shorts_face_top_px, side
    side = round(video.width * presenter.landscape_width_share) // 2 * 2

    return (video.width - side - presenter.margin_px, round(video.height * LANDSCAPE_PRESENTER_BOTTOM_SHARE) - side,
            side)


def is_character_face_shown(template: str) -> bool:
    """Say whether a script character's face talks over a scene of `template`: every scene but a title (it fills the
    screen) and the hosts (they speak themselves)."""

    return template not in NO_PRESENTER_TEMPLATES


def find_character_face_places(video: config.VideoSettings,
                               is_tall: bool,
                               face_count: int,
                               has_presenter: bool) -> list[tuple[int, int, int]]:
    """Where each of `face_count` character faces stands on the screen, as (left, top, side) in pixels, from left to
    right: in a tall video big and centred side by side under the title row and the presenter's small face, shrunk to
    fit the width; in a wide video a little smaller than the presenter in a row to the left of her, on her bottom
    row, or from the right edge when the video has no presenter."""

    settings = config.settings.presenter
    if face_count < 1:
        return []
    if is_tall:
        gap = settings.shorts_character_gap_px
        room = video.shorts_width - 2 * settings.shorts_face_right_px - gap * (face_count - 1)
        side = min(settings.shorts_character_side_px, room // face_count) // 2 * 2
        first_left = (video.shorts_width - face_count * side - gap * (face_count - 1)) // 2

        return [(first_left + number * (side + gap), settings.shorts_character_top_px, side)
                for number in range(face_count)]
    presenter_left, presenter_top, presenter_side = find_presenter_place(video, is_tall)
    right_edge = presenter_left - settings.margin_px if has_presenter else video.width - settings.margin_px
    side = round(video.width * settings.landscape_character_width_share) // 2 * 2
    top = presenter_top + presenter_side - side                # on the presenter's bottom row

    return [(right_edge - (face_count - number) * side - (face_count - 1 - number) * settings.margin_px, top, side)
            for number in range(face_count)]


def find_scene_presenter_box(presenter: str,
                             format_name: str,
                             kind_name: str,
                             template: str,
                             character_count: int = 0) -> dict | None:
    """Give me the part of a scene's picture the presenter and the `character_count` character faces will stand over,
    in the scene's own pixels and with their margin around it, as {left, top, right, bottom}; None for a scene none of
    them is shown on, and for a tall scene after the opening: the presenter is a small round face at the top right
    there, which `find_scene_presenter_face` describes, the character faces are `find_scene_character_faces`, and the
    drawing keeps the rest of the screen."""

    is_tall = format_name == video_format.SHORTS
    if kind_name not in output_kind.VOICED_KINDS:
        return None
    is_presenter_here = bool(presenter) and is_presenter_shown(template, is_tall)
    if is_tall:
        if not is_presenter_here or template != OPENING_TEMPLATE:
            return None
        place_list = [find_presenter_place(config.settings.video, is_tall, is_opening=True)]
    else:
        place_list = [find_presenter_place(config.settings.video, is_tall)] if is_presenter_here else []
        if is_character_face_shown(template):
            place_list += find_character_face_places(video=config.settings.video, is_tall=False,
                                                     face_count=character_count, has_presenter=is_presenter_here)
    if not place_list:
        return None
    scene_left, scene_top, scene_width, scene_height = _read_scene_frame(format_name, kind_name)
    margin = config.settings.presenter.margin_px
    left = min(place[0] for place in place_list)
    top = min(place[1] for place in place_list)
    right = max(place[0] + place[2] for place in place_list)
    bottom = max(place[1] + place[2] for place in place_list)

    return {"left": max(0, left - margin - scene_left), "top": max(0, top - margin - scene_top),
            "right": min(scene_width, right + margin - scene_left),
            "bottom": min(scene_height, bottom + margin - scene_top)}


def find_scene_character_faces(format_name: str,
                               kind_name: str,
                               template: str,
                               character_list: list[dict]) -> dict | None:
    """Give me where the faces of the characters who speak in a tall scene stand, in the scene's own pixels, as
    {"faces": [{id, face, left, top, right, bottom}, ...], "contentTop": the first row a drawing may use under them};
    None for a wide scene (its faces join the presenter's box), a scene with no such character and a title or hosts
    scene. Both renderers start the drawing at `contentTop` or under the presenter's face, whichever is lower."""

    is_tall = format_name == video_format.SHORTS
    if (not is_tall or not character_list or kind_name not in output_kind.VOICED_KINDS
            or not is_character_face_shown(template)):
        return None
    place_list = find_character_face_places(video=config.settings.video, is_tall=True, face_count=len(character_list),
                                            has_presenter=True)
    scene_left, scene_top, _, _ = _read_scene_frame(format_name, kind_name)
    face_list = [{"id": character["id"], "face": character["face"], "left": left - scene_left, "top": top - scene_top,
                  "right": left + side - scene_left, "bottom": top + side - scene_top}
                 for character, (left, top, side) in zip(character_list, place_list)]
    lowest = max(face["bottom"] for face in face_list)

    return {"faces": face_list, "contentTop": lowest + config.settings.presenter.shorts_character_content_gap_px}


def find_scene_presenter_face(presenter: str,
                              format_name: str,
                              kind_name: str,
                              template: str) -> dict | None:
    """Give me where the presenter's small round face stands in a tall scene after the opening, in the scene's own
    pixels, as {left, top, right, bottom} of her round frame plus `contentTop`, the first row a drawing may use under
    her, and `titleRight`, the column the scene's title must end before; None for every other scene. Both renderers
    read this one answer: the title narrows to the left of her and the drawing is laid out and centred on the rows
    under her, down to the captions."""

    is_tall = format_name == video_format.SHORTS
    if (not presenter or not is_tall or template == OPENING_TEMPLATE or kind_name not in output_kind.VOICED_KINDS
            or not is_presenter_shown(template, is_tall)):
        return None
    left, top, side = find_presenter_place(config.settings.video, is_tall)
    scene_left, scene_top, _, _ = _read_scene_frame(format_name, kind_name)
    settings = config.settings.presenter
    face = {"left": left - scene_left, "top": top - scene_top, "right": left + side - scene_left,
            "bottom": top + side - scene_top}

    return {**face, "contentTop": face["bottom"] + settings.shorts_face_content_gap_px,
            "titleRight": face["left"] - settings.shorts_face_title_gap_px}


def _read_scene_frame(format_name: str,
                      kind_name: str) -> tuple[int, int, int, int]:
    """Give me where a scene's own picture lies on the screen, and its size, as (left, top, width, height): a tall
    scene may be drawn smaller than the screen, under its top margin; a wide one is the screen."""

    scene_width, scene_height = video_format_service.read_scene_canvas(format_name, kind_name)
    screen_width, screen_height = video_format_service.read_canvas(format_name)
    scene_top = (video_format_service.read_scene_top(screen_height, scene_height)
                 if format_name == video_format.SHORTS else 0)

    return (screen_width - scene_width) // 2, scene_top, scene_width, scene_height
