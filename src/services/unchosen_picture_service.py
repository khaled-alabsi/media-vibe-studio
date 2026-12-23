"""The boxes of a scene that need a picture or a recording and hold none yet: a photo just added in the Studio, whose file the person
chooses next. The live view draws a grey place with "Choose a picture" there and says which box waits; the build refuses the scene."""

from __future__ import annotations

import copy
from dataclasses import dataclass

from services import picture_source_service
from services import web_template_contract_service

SOURCE_FIELD = "src"                                           # the contracts' name of the box that holds a picture or a recording
RECORDING_MEDIA = "recording"                                  # a box whose contract says `media` this takes a recording
PHOTO_KIND = "photo"                                           # an item's `kind` that takes a photo in such a box
EMPTY_SOURCES = ("", picture_source_service.RESOURCE_PREFIX)   # nothing chosen, or "a picture you gave" with none named
WIDE_PICTURE_PLACE = f"{picture_source_service.SAMPLE_PREFIX}choose-picture-wide.jpg"
TALL_PICTURE_PLACE = f"{picture_source_service.SAMPLE_PREFIX}choose-picture-tall.jpg"
RECORDING_PLACE = f"{picture_source_service.SAMPLE_PREFIX}choose-recording.mp4"
# tools that draw a thing with no picture in their own way, or need words in the box and no picture
TOOLS_WITHOUT_PLACE = frozenset({"motion", "unit_chart", "svg_drawing"})
UNCHOSEN_CODE = "PICTURE_NOT_CHOSEN"
UNKNOWN_CODE = "THING_NOT_IN_LIBRARY"


@dataclass(frozen=True)
class UnchosenPicture:
    path: tuple[str | int, ...]                               # where the box sits in the scene's data
    detail: str                                               # which box waits, in the words of the form
    fix: str                                                  # what to do
    is_recording: bool                                        # the box takes a recording, else a picture


def _is_unchosen(node: dict,
                 schema: dict) -> bool:

    if str(node.get(SOURCE_FIELD, "")).strip() not in EMPTY_SOURCES:
        return False
    if SOURCE_FIELD in schema.get("required", []):
        return True

    # a tool that takes one photo or a list of them: its one box waits when it is there and the list is not
    return SOURCE_FIELD in node and "photos" in schema["properties"] and not node.get("photos")


def _collect_unchosen(node: object,
                      schema: dict,
                      path: tuple[str | int, ...],
                      where: str,
                      found_list: list[UnchosenPicture]) -> None:

    if isinstance(node, list) and isinstance(schema.get("items"), dict):
        for index, item in enumerate(node):
            _collect_unchosen(node=item, schema=schema["items"], path=(*path, index),
                              where=f" of number {index + 1} in “{schema.get('title') or path[-1]}”", found_list=found_list)
        return
    if not isinstance(node, dict):
        return
    field_dict = schema.get("properties", {})
    source_schema = field_dict.get(SOURCE_FIELD, {})
    if source_schema.get("type") == "string" and _is_unchosen(node=node, schema=schema):
        # a tool that mixes clips and photos says at each item which of the two it is
        is_recording = source_schema.get("media") == RECORDING_MEDIA and node.get("kind") != PHOTO_KIND
        kind = "recording" if is_recording else "picture"
        away = "" if not where else ", or take that one away"
        found_list.append(UnchosenPicture(path=(*path, SOURCE_FIELD),
                                          detail=f"No {kind} is chosen yet in “{source_schema.get('title', SOURCE_FIELD)}”{where}.",
                                          fix=f"Choose a {kind} in that box{away}.",
                                          is_recording=is_recording))
    for key, value in node.items():
        if key != SOURCE_FIELD and key in field_dict:
            _collect_unchosen(node=value, schema=field_dict[key], path=(*path, key), where=where, found_list=found_list)


def list_unchosen_pictures(template: str,
                           scene_data: dict) -> list[UnchosenPicture]:
    """Give me each box of the scene that needs a picture or a recording and holds none."""

    contract = web_template_contract_service.load_web_template_contracts().get(template)
    if contract is None or template in TOOLS_WITHOUT_PLACE:
        return []
    found_list: list[UnchosenPicture] = []
    _collect_unchosen(node=scene_data, schema=contract.data_schema, path=(), where="", found_list=found_list)

    return found_list


def fill_unchosen_pictures(scene_data: dict,
                           unchosen_list: list[UnchosenPicture],
                           resolution: tuple[int, int]) -> dict:
    """Give me a copy of the scene's data with the grey place, in the frame's own shape, in each box that waits for its picture."""

    picture_place = TALL_PICTURE_PLACE if resolution[1] > resolution[0] else WIDE_PICTURE_PLACE
    filled = copy.deepcopy(scene_data)
    for unchosen in unchosen_list:
        node = filled
        for part in unchosen.path[:-1]:
            node = node[part]
        node[unchosen.path[-1]] = RECORDING_PLACE if unchosen.is_recording else picture_place

    return filled


def _collect_unknown_things(node: object,
                            schema: dict,
                            path: tuple[str | int, ...],
                            where: str,
                            found_list: list[UnchosenPicture]) -> None:

    if isinstance(node, list) and isinstance(schema.get("items"), dict):
        for index, item in enumerate(node):
            _collect_unknown_things(node=item, schema=schema["items"], path=(*path, index),
                                    where=f" of number {index + 1} in “{schema.get('title') or path[-1]}”", found_list=found_list)
        return
    if not isinstance(node, dict):
        return
    field_dict = schema.get("properties", {})
    source_schema = field_dict.get(SOURCE_FIELD, {})
    source = node.get(SOURCE_FIELD)
    prefix = picture_source_service.OBJECT_PREFIX
    is_optional_thing = source_schema.get("value_prefix") == prefix and SOURCE_FIELD not in schema.get("required", [])
    if is_optional_thing and isinstance(source, str) and source.startswith(prefix):
        words = source[len(prefix):].strip()
        if picture_source_service.find_object_path(words) is None:
            found_list.append(UnchosenPicture(path=(*path, SOURCE_FIELD),
                                              detail=f"The library has no picture of “{words}” for “{source_schema['title']}”{where}.",
                                              fix="Choose a name from the list of that box, or leave it empty.",
                                              is_recording=False))
    for key, value in node.items():
        if key != SOURCE_FIELD and key in field_dict:
            _collect_unknown_things(node=value, schema=field_dict[key], path=(*path, key), where=where, found_list=found_list)


def list_unknown_things(template: str,
                        scene_data: dict) -> list[UnchosenPicture]:
    """Give me each box of the scene that may stay empty and names a thing the library holds no picture of."""

    contract = web_template_contract_service.load_web_template_contracts().get(template)
    found_list: list[UnchosenPicture] = []
    if contract is not None:
        _collect_unknown_things(node=scene_data, schema=contract.data_schema, path=(), where="", found_list=found_list)

    return found_list


def leave_out_unknown_things(scene_data: dict,
                             unknown_list: list[UnchosenPicture]) -> dict:
    """Give me a copy of the scene's data with those boxes empty, so the tool draws what it draws without a picture."""

    filled = copy.deepcopy(scene_data)
    for unknown in unknown_list:
        node = filled
        for part in unknown.path[:-1]:
            node = node[part]
        del node[unknown.path[-1]]

    return filled


def list_unchosen_picture_refusals(project: dict) -> list[str]:
    """Give me one line for each box of the project's scenes that still waits for its picture: a video never shows the grey place."""

    return [f"scene {position} ({scene['title']}): {unchosen.detail} {unchosen.fix}"
            for position, scene in enumerate(project["scenes"], start=1)
            for unchosen in list_unchosen_pictures(template=scene["template"], scene_data=scene.get("data") or {})]
