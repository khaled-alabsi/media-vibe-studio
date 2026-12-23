"""The place of a `screen_recording` mark that names it in words (`find`: "the Save button"), found by Molmo 3 on the model
server (`providers.pointing.url`, `POST /v1/images/points`). One picture of the recording is cut (the scene's `clip_start`
second, the first picture when it gives none), cropped to the scene's `crop` when it has one, and sent with the sentence
"Point to <find>."; the first point it answers becomes a small box centred on it, in the shares of the recording's width and
height that a mark's x, y, width and height are. A mark that already gives its four numbers is left as it is. When no server
is named, the server fails or finds nothing, or no picture can be cut, the scene is refused with a finding per mark: the
program never guesses a place.

A `picture` scene's marks always name their place in words ("the left engine"): `find_picture_marks` asks the same
server about the scene's photo and gives each mark the point as shares of the photo.
"""

from __future__ import annotations

import copy
import io
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from models.mark_pointing_errors import MarkPointingError
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.validation_report import ValidationReport
from services import media_probe_service
from services import model_endpoint_client
from services import picture_source_service

__all__ = ["BOX_SIDE_SHARE", "MAX_FIND_CHARS", "TEMPLATE", "fill_marks_named_in_words", "find_picture_marks"]

TEMPLATE = "screen_recording"                                  # the template whose marks can name their place in words
POINTING_KIND = "pointing"                                     # the kind of `providers.pointing`
POINTING_PATH = "images/points"                                # where a model server is asked for points, under its `/v1`
FRAME_FILE_NAME = "frame.png"                                  # the name the server sees for the picture it is sent
PLACE_KEY_LIST = ("x", "y", "width", "height")                 # what a mark gives when it does not name its place in words
MAX_FIND_CHARS = 80                                            # the contract's limit on `find`: a longer one is left to the contract to refuse
BOX_SIDE_SHARE = 0.12                                          # a mark's box is a square this share of the picture's shorter side
MIN_BOX_SHARE = 0.01                                           # the contract's smallest width and height of a mark
PICTURE_TEMPLATE = "picture"                                   # the drawn photo scene, whose marks always name their place in words
PICTURE_OTHER_WAY = "name a thing the photo plainly shows, in fewer words, or leave the mark out"


def _is_number(candidate: object) -> bool:
    return isinstance(candidate, (int, float)) and not isinstance(candidate, bool)


def _is_named_in_words(mark: object) -> bool:
    """Give me whether the mark gives `find` and lacks some of its four numbers."""

    if not isinstance(mark, dict) or not isinstance(mark.get("find"), str):
        return False
    is_find_askable = 0 < len(mark["find"].strip()) and len(mark["find"]) <= MAX_FIND_CHARS
    is_place_given = set(PLACE_KEY_LIST) <= mark.keys()

    return is_find_askable and not is_place_given


def _add_finding(report: ValidationReport,
                 mark: dict,
                 cause: str,
                 template: str = TEMPLATE) -> None:
    other_way = (PICTURE_OTHER_WAY if template == PICTURE_TEMPLATE
                 else "give the mark's x, y, width and height as shares of the recording")
    report.add("MARK_PLACE_NOT_FOUND",
               f"{template}: mark `{mark.get('id', '(no id)')}` says to point at \"{mark['find']}\", and no place was found for "
               f"it: {cause}",
               fix=f"{other_way}, or set `providers.pointing.url` to a model server that has molmo3 (`mvs-sp "
                   f"setup-model-server` installs it)")


def _find_recording(source: str,
                    resource_dir: Path | None,
                    report: ValidationReport) -> Path | None:
    """Give me the file the scene's `src` names: the owner's `resource:` file or the program's `sample:` file; a path as it
    is. None, with the finding in `report`, when it names a file that is not there."""

    if source.startswith((picture_source_service.RESOURCE_PREFIX, picture_source_service.SAMPLE_PREFIX)):
        path = picture_source_service.resolve_look(source=source, report=report, credit_list=[], resource_dir=resource_dir)

        return None if path is None else Path(path)

    return Path(source)


def _find_frame(recording: Path,
                second: float) -> Image.Image | None:
    """Give me the recording's picture at `second`; None when FFmpeg cannot read it or the second is past its end."""

    with tempfile.TemporaryDirectory() as folder:
        try:
            frame_path_list = media_probe_service.extract_frames(video=recording, seconds=[second], out_dir=Path(folder))
        except subprocess.CalledProcessError:
            # FFmpeg could not read the recording: no picture, and the finding says so
            return None
        if not frame_path_list[0].is_file():
            return None
        with Image.open(frame_path_list[0]) as frame:
            return frame.convert("RGB")


def _build_cropped_frame(frame: Image.Image,
                         crop: object) -> Image.Image:
    """Give me the part of the picture the scene's `crop` keeps, as the marks are shares of it; the whole picture when the
    scene has no crop."""

    if not isinstance(crop, dict):
        return frame
    crop_number_list = [crop.get(key) for key in PLACE_KEY_LIST]
    if any(not _is_number(candidate) for candidate in crop_number_list):
        return frame
    left = round(crop["x"] * frame.width)
    top = round(crop["y"] * frame.height)
    right = min(frame.width, left + round(crop["width"] * frame.width))
    bottom = min(frame.height, top + round(crop["height"] * frame.height))
    if right - left < 1 or bottom - top < 1:
        return frame

    return frame.crop((left, top, right, bottom))


def _build_place(point_x: float,
                 point_y: float,
                 size: tuple[int, int]) -> dict:
    """Give me the mark's x, y, width and height as shares: a box of the size a circle or an arrow reads well round, square
    in pixels, centred on the point and kept inside 0 to 1."""

    picture_width, picture_height = size
    side = BOX_SIDE_SHARE * min(picture_width, picture_height)
    width = round(min(1.0, max(MIN_BOX_SHARE, side / picture_width)), 4)
    height = round(min(1.0, max(MIN_BOX_SHARE, side / picture_height)), 4)
    centre_x = min(max(point_x / picture_width, 0.0), 1.0)
    centre_y = min(max(point_y / picture_height, 0.0), 1.0)
    left = min(max(centre_x - width / 2, 0.0), 1.0 - width)
    top = min(max(centre_y - height / 2, 0.0), 1.0 - height)

    return {"x": round(left, 4), "y": round(top, 4), "width": width, "height": height}


def _find_point(endpoint: ModelEndpointSpec,
                picture_bytes: bytes,
                find: str) -> tuple[float, float]:
    """Give me the first point the model server finds for "Point to <find>.", in the picture's pixels; MarkPointingError
    when it finds none, ModelEndpointError when it does not answer or refuses."""

    field_dict = {"prompt": f"Point to {find.strip().rstrip('.')}."}
    if endpoint.model:
        field_dict["model"] = endpoint.model
    file_dict = {"image": MultipartFileSpec(file_name=FRAME_FILE_NAME, content=picture_bytes, media_type="image/png")}
    answer = model_endpoint_client.send_multipart(endpoint=endpoint, path=POINTING_PATH, field_dict=field_dict,
                                                  file_dict=file_dict)
    if answer.get("data") == []:
        raise MarkPointingError(cause=f"{endpoint.base_url} found nothing for it in the picture it was sent")
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=POINTING_PATH, answer=answer)
    if not (_is_number(item.get("x")) and _is_number(item.get("y"))):
        raise MarkPointingError(cause=f"the first point {endpoint.base_url} answered has no x and y numbers: {str(item)[:120]}")

    return float(item["x"]), float(item["y"])


def fill_marks_named_in_words(template: str,
                              scene_data: dict,
                              resource_dir: Path | None,
                              report: ValidationReport) -> dict | None:
    """Give me the scene's data with the x, y, width and height of every mark that names its place in words filled in by
    the pointing model; the data as it is when the scene is no `screen_recording` or no mark does. None, with a finding per
    mark in `report`, when a place cannot be found. `resource_dir` holds the owner's recordings a `resource:` name draws."""

    # 1. the marks that name their place in words; anything else is left to the contract to judge
    if template != TEMPLATE or not isinstance(scene_data.get("marks"), list):
        return scene_data
    source = scene_data.get("src")
    if not isinstance(source, str) or not any(_is_named_in_words(mark) for mark in scene_data["marks"]):
        return scene_data
    filled = copy.deepcopy(scene_data)
    mark_list = [mark for mark in filled["marks"] if _is_named_in_words(mark)]

    # 2. a server named for pointing
    endpoint_list = model_endpoint_client.find_endpoints(kind=POINTING_KIND)
    if not endpoint_list:
        for mark in mark_list:
            _add_finding(report=report, mark=mark, cause=model_endpoint_client.describe_missing_url(kind=POINTING_KIND))
        return None

    # 3. one picture of the recording, at the second it starts playing from, cut to the part the marks are shares of
    recording = _find_recording(source=source, resource_dir=resource_dir, report=report)
    if recording is None:
        return None
    second = float(scene_data["clip_start"]) if _is_number(scene_data.get("clip_start")) else 0.0
    frame = _find_frame(recording=recording, second=second)
    if frame is None:
        for mark in mark_list:
            _add_finding(report=report, mark=mark, cause=f"no picture could be cut from {source} at second {second:g}")
        return None
    frame = _build_cropped_frame(frame=frame, crop=scene_data.get("crop"))
    buffer = io.BytesIO()
    frame.save(buffer, format="PNG")

    # 4. each mark asks the server in its own words, and gets the box round the first point
    is_every_place_found = True
    for mark in mark_list:
        try:
            point_x, point_y = _find_point(endpoint=endpoint_list[0], picture_bytes=buffer.getvalue(), find=mark["find"])
        except (ModelEndpointError, MarkPointingError) as failed:
            # the server did not answer, refused, or gave no place: the finding says why, and the other marks are still asked
            _add_finding(report=report, mark=mark, cause=str(failed))
            is_every_place_found = False
            continue
        mark.update(_build_place(point_x=point_x, point_y=point_y, size=frame.size))

    return filled if is_every_place_found else None


def find_picture_marks(picture_path: Path,
                       mark_list: list[dict],
                       report: ValidationReport) -> list[dict] | None:
    """Give me a `picture` scene's marks, each with `x` and `y`: the point the pointing model found for its `find` words, as
    shares of the photo's width and height. None, with a finding per mark in `report`, when a point cannot be found."""

    endpoint_list = model_endpoint_client.find_endpoints(kind=POINTING_KIND)
    if not endpoint_list:
        for mark in mark_list:
            _add_finding(report=report, mark=mark, cause=model_endpoint_client.describe_missing_url(kind=POINTING_KIND),
                         template=PICTURE_TEMPLATE)
        return None
    with Image.open(picture_path) as picture:
        photo = picture.convert("RGB")
    buffer = io.BytesIO()
    photo.save(buffer, format="PNG")

    placed_list = []
    for mark in mark_list:
        try:
            point_x, point_y = _find_point(endpoint=endpoint_list[0], picture_bytes=buffer.getvalue(), find=mark["find"])
        except (ModelEndpointError, MarkPointingError) as failed:
            # the server did not answer, refused, or gave no place: the finding says why, and the other marks are still asked
            _add_finding(report=report, mark=mark, cause=str(failed), template=PICTURE_TEMPLATE)
            continue
        placed_list.append({**mark, "x": round(min(max(point_x / photo.width, 0.0), 1.0), 4),
                            "y": round(min(max(point_y / photo.height, 0.0), 1.0), 4)})

    return placed_list if len(placed_list) == len(mark_list) else None
