"""Reads the contract file beside each web template page and checks a scene's data and events against it.

A contract (`renderer_web/templates/<name>.contract.json`) is the one place a web template's rules are written: its
data as a JSON Schema, where the ids its events may name sit in the data, and its actions. Everything d2v needs to
know about a web template is read from it, so a new template is a page plus a contract and nothing else.

Where ids sit is written as a short path:
    "nodes[].id"            every item's `id` in the list `nodes`
    "edges[].from->to"      every item's `from` and `to` joined as "a->b"
    "root..id"              every `id` found under `root`, at any depth (a tree)
    "exchanges[].id.request|response"   every item's id with ".request" or ".response" after it
    "branches[]"            every name in the list `branches`
Any other text describes ids the program does not check (positions in an array).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import jsonschema

import config
from models.validation_report import ValidationReport
from models.web_template_spec import WebTemplateSpec

_LIST_FIELD_PATH = re.compile(r"^(\w+)\[\]\.(\w+)$")
_LIST_PAIR_PATH = re.compile(r"^(\w+)\[\]\.(\w+)->(\w+)$")
_TREE_PATH = re.compile(r"^(\w+)\.\.(\w+)$")
_NESTED_LIST_FIELD_PATH = re.compile(r"^(\w+)\[\]\.(\w+)\[\]\.(\w+)$")  # a list inside a list: "frames[].slots[].id"
_LIST_SUFFIX_PATH = re.compile(r"^(\w+)\[\]\.(\w+)\.([\w|]+)$")
_LIST_STEP_PATH = re.compile(r"^(\w+)\[\]\.(\w+):([\w|]+)$")  # the later steps of a drawing: "cells[].id:plot|chart"
FACE_BOX_EDGE_TOLERANCE = 0.01                                 # a face box may end this far past the photo's edge: a head at the very edge
FACE_BOX_SAME_FACE_SHARE = 0.5                                 # two face boxes that share more than this of the smaller one's area are one face
BRUSH_BOX_EDGE_TOLERANCE = 0.01                                # a brush box may end this far past the photo's edge
BRUSH_BOX_MIN_SIDE = 0.03                                      # a box whose longer side is under this share of the photo is too small for the brush to mark
BRUSH_MARK_ACTIONS = frozenset({"circle", "underline", "scribble_note"})   # the marks that name one spot
MAX_DRAWING_STEPS = 12                                     # a ready-made diagram's steps run from 2 to its count
_OBJECT_KEY_PATH = re.compile(r"^(\w+)\{\}$")                # the keys of an object: "quadrants{}"
_NAME_LIST_PATH = re.compile(r"^(\w+)\[\]$")                 # a list of plain names: "branches[]"
_NAMES_IDS = re.compile(r"\bids?\b")                       # an action's targets text that names ids, not values
MODELS_3D_CATALOG_FILE = config.PLAYBOOK_ROOT / "assets" / "models-3d" / "catalog.json"   # scene_3d's names and moves
HOSTS_CATALOG_FILE = config.PLAYBOOK_ROOT / "assets" / "hosts" / "catalog.json"   # the hosts, their moves, the holograms
MOVE_KINDS = frozenset({"move", "hop", "say", "think", "bob", "shake", "pulse", "spin"})   # a motion scene's moves, never events
MAX_HOLOGRAM_LABEL_CHARS = 32                                 # a hologram's label is one short line under it
HOLOGRAM_MIDDLE = "middle"                                    # a hologram moved between the two hosts
WIDE_FRAME = (1920, 1080)                                     # the frame every contract's numbers are written for
TALL_FRAME_MAXIMUM_KEY = "tall_frame_maximum"                 # on a number: in a tall frame its greatest is the frame's own size on this axis ({"axis": "x"})


def _read_contract(path: Path) -> WebTemplateSpec:
    raw = json.loads(path.read_text(encoding="utf-8"))

    return WebTemplateSpec(template=raw["template"],
                           use_for=raw["use_for"],
                           data_schema=raw["data_schema"],
                           id_paths=raw["ids"],
                           actions=raw["actions"],
                           example=raw["example"],
                           design_notes=tuple(raw.get("design_notes", [])),
                           render_seconds_per_second=float(raw.get("graphics", {}).get("render_seconds_per_second", 0.0)))


@lru_cache(maxsize=1)
def load_web_template_contracts() -> dict[str, WebTemplateSpec]:
    """Give me every web template's contract, by template name."""
    contract_dict = {}
    for path in sorted(config.WEB_TEMPLATES_DIR.glob(f"*{config.WEB_CONTRACT_SUFFIX}")):
        contract = _read_contract(path=path)
        contract_dict[contract.template] = contract

    return contract_dict


RECORDING_MEDIA = "recording"                                 # a data field whose `media` is this takes a screen recording


def _has_recording_field(node: dict | list) -> bool:
    if isinstance(node, list):
        return any(_has_recording_field(child) for child in node)
    if not isinstance(node, dict):
        return False
    if node.get("media") == RECORDING_MEDIA:
        return True

    return any(_has_recording_field(child) for child in node.values())


@lru_cache(maxsize=1)
def list_recording_templates() -> frozenset[str]:
    """Give me the templates that play a screen recording by their own code: those whose contract has a data field for
    one (`"media": "recording"`), so a new tool that plays recordings needs no list kept by hand."""

    return frozenset(name for name, contract in load_web_template_contracts().items()
                     if _has_recording_field(contract.data_schema))


def _collect_tree_ids(node: dict | list,
                      field: str,
                      found_list: list[str]) -> None:

    if isinstance(node, list):
        for child in node:
            _collect_tree_ids(node=child, field=field, found_list=found_list)
        return
    if not isinstance(node, dict):
        return
    if field in node:
        found_list.append(str(node[field]))
    for value in node.values():
        if isinstance(value, (dict, list)):
            _collect_tree_ids(node=value, field=field, found_list=found_list)


def resolve_ids(id_path: str,
                scene_data: dict) -> list[str] | None:
    """Give me the ids a path names in the scene's data, or None when the path describes ids the program does not check."""
    if match := _LIST_PAIR_PATH.match(id_path):
        list_name, first_field, second_field = match.groups()
        return [f"{item[first_field]}->{item[second_field]}" for item in scene_data.get(list_name, [])]
    if match := _LIST_SUFFIX_PATH.match(id_path):
        list_name, field, suffix_text = match.groups()
        return [f"{item[field]}.{suffix}" for item in scene_data.get(list_name, []) for suffix in suffix_text.split("|")]
    if match := _LIST_FIELD_PATH.match(id_path):
        list_name, field = match.groups()
        # an item without the field names no id: a geometry part names a foot or a meeting point only when it has one
        return [str(item[field]) for item in scene_data.get(list_name, []) if field in item]
    if match := _NESTED_LIST_FIELD_PATH.match(id_path):
        outer_name, inner_name, field = match.groups()
        return [str(inner[field]) for outer in scene_data.get(outer_name, []) for inner in outer.get(inner_name, [])]
    if match := _LIST_STEP_PATH.match(id_path):
        # every item holding a drawing names its later steps `<id>:2`, `<id>:3` ..., and any step its pieces name
        list_name, field, drawing_text = match.groups()
        found_list = []
        for item in scene_data.get(list_name, []):
            drawing = next((item[name] for name in drawing_text.split("|") if isinstance(item.get(name), dict)), None)
            if drawing is None:
                continue
            named = []
            _collect_tree_ids(node=drawing, field="step", found_list=named)
            steps = [str(number) for number in range(2, MAX_DRAWING_STEPS + 1)] + [step for step in named if step != "1"]
            found_list += [f"{item[field]}:{step}" for step in dict.fromkeys(steps)]
        return found_list
    if match := _TREE_PATH.match(id_path):
        root_name, field = match.groups()
        found_list = []
        _collect_tree_ids(node=scene_data.get(root_name, {}), field=field, found_list=found_list)
        return found_list
    if match := _OBJECT_KEY_PATH.match(id_path):
        return list(scene_data.get(match.group(1), {}))
    if match := _NAME_LIST_PATH.match(id_path):
        return [str(name) for name in scene_data.get(match.group(1), [])]

    return None


def check_motion_frame(scene_data: dict,
                       report: ValidationReport,
                       frame: tuple[int, int] = WIDE_FRAME) -> None:
    """Add to `report` every `motion` object whose whole picture would not stay inside the frame where it stands: at
    its start when it is shown from the start, and where each move or hop ends. A centre inside the frame let a
    260-wide backpack stand half outside it."""

    width, height = frame
    # a tall video is judged on how much of the screen its picture covers: a few things on a plain colour fill under a
    # third of it (round 16's scene 4: 18 to 30% of the height), a picture of the place fills it edge to edge
    if width < height and not scene_data.get("sceneries"):
        report.add("MOTION_NO_PLACE",
                   "motion: the scene stands on no picture of a place, so in a tall video a few things sit on a plain "
                   "colour and the picture fills under a third of the screen",
                   fix="add `sceneries` with a picture of the place the story happens in, shown from animation 1: "
                       "`{\"src\": \"scene:<place words>\", \"animation\": 1}` (the image model draws it, for a place with "
                       "no name of its own), or `scenery:<real place name>` for a photo of a named place")
    sizes = {item.get("id"): (float(item.get("width") or 0), float(item.get("height") or 0))
             for item in scene_data.get("objects") or []}
    places = [(item.get("id"), (item.get("x"), item.get("y")), "starts")
              for item in scene_data.get("objects") or [] if item.get("visible") is not False]
    for move in scene_data.get("moves") or []:
        if (move.get("kind") or "move") in ("move", "hop") and move.get("to"):
            ids = move["object"] if isinstance(move.get("object"), list) else [move.get("object")]
            places += [(object_id, tuple(move["to"]), f"ends a move in animation {move.get('animation')}") for object_id in ids]
    for object_id, (x, y), when in places:
        if object_id not in sizes or x is None or y is None:
            continue
        object_width, object_height = sizes[object_id]
        left, right = x - object_width / 2, x + object_width / 2
        top, bottom = y - object_height / 2, y + object_height / 2
        if left < 0 or right > width or top < 0 or bottom > height:
            report.add("OBJECT_OUTSIDE_FRAME",
                       f"motion: `{object_id}` {when} at {round(x)},{round(y)}, {round(object_width)} by "
                       f"{round(object_height)}: part of its picture is outside the frame",
                       fix=f"keep its centre between x {round(object_width / 2)} and {round(width - object_width / 2)} "
                           f"and y {round(object_height / 2)} and {round(height - object_height / 2)}, or make it "
                           "smaller")


def check_layer_stack_steps(scene_data: dict,
                            events: list[dict],
                            report: ValidationReport) -> None:
    """Add to `report` every `layer_stack` down or up whose layer id the data lacks, or whose packet already went past
    that layer, following the packet the way the page does: a down or up of the same text goes on from where the
    last one stopped."""

    layer_id_list = [str(layer["id"]) for layer in scene_data["layers"]]
    last = len(layer_id_list) - 1
    journey = None                                            # (text, action, index of the layer it stopped at)
    for event in events:
        action = event.get("action")
        if action not in ("down", "up", "send"):
            continue
        target_list = event.get("targets") or []
        if action == "send" and len(target_list) > 1:
            report.add("EVENT_TARGET_UNKNOWN", f"layer_stack: animation {event.get('animation')}: `send` names "
                                               f"{', '.join(str(target) for target in target_list[1:])}",
                       fix="give `send` only the packet text; to stop at a layer, use `down` or `up` with a layer id")
            return
        text = str(target_list[0]) if target_list else None   # the page names a packet with no text by its count
        stop_id = str(target_list[1]) if len(target_list) > 1 else None
        if stop_id is not None and stop_id not in layer_id_list:
            report.add("EVENT_TARGET_UNKNOWN", f"layer_stack: animation {event.get('animation')}: `{action}` names layer "
                                               f"{stop_id}",
                       fix=f"name one of the scene's layers: {', '.join(layer_id_list)}")
            return

        # 1. Does it move the packet on screen on, as the page decides?
        is_same_text = journey is not None and text is not None and journey[0] == text
        if is_same_text and journey[1] == action and stop_id is not None and layer_id_list.index(stop_id) == journey[2]:
            continue                                          # it is there already, and stays
        is_going_on_down = action == "down" and is_same_text and journey[1] == "down" and journey[2] < last
        is_going_on_up = action == "up" and is_same_text and ((journey[1] == "up" and journey[2] > 0)
                                                              or (journey[1] == "down" and journey[2] == last))

        # 2. Where it stops, and whether it would have to go back to get there.
        if action == "down":
            first_index = journey[2] + 1 if is_going_on_down else 0
            stop_index = layer_id_list.index(stop_id) if stop_id is not None else last
            is_past = stop_index < first_index
        elif action == "up":
            first_index = journey[2] - 1 if is_going_on_up and journey[1] == "up" else last
            stop_index = layer_id_list.index(stop_id) if stop_id is not None else 0
            is_past = stop_index > first_index
        else:
            stop_index = 0
            is_past = False
        if is_past:
            report.add("PACKET_ALREADY_PAST", f"layer_stack: animation {event.get('animation')}: `{action}` of {text} to "
                                              f"{stop_id}, but that packet already stopped at "
                                              f"{layer_id_list[journey[2]]}",
                       fix=f"name a layer further {action} than {layer_id_list[journey[2]]}, or give the packet "
                           "another text to start a new one")
            return
        journey = (text, action, stop_index)


def check_agenda_stops(scene_data: dict,
                       events: list[dict],
                       report: ValidationReport) -> None:
    """Add to `report` every `agenda` event that lights a stop the route lacks, and a `step` past the last stop."""

    stop_count = len(scene_data.get("stops") or [])
    for event in events:
        if event.get("action") != "light":
            continue
        unknown_list = [str(target) for target in event.get("targets") or []
                        if not isinstance(target, int) or not 1 <= target <= stop_count]
        if unknown_list or not event.get("targets"):
            report.add("EVENT_TARGET_UNKNOWN", f"agenda: animation {event.get('animation')}: `light` names stop "
                                               f"{', '.join(unknown_list) or 'none'}",
                       fix=f"name one stop by its number, 1 to {stop_count}, as [2]")
    step = scene_data.get("step")
    if step is not None and step > stop_count:
        report.add("SPEC_SCHEMA", f"agenda: step {step} is past the last of {stop_count} stops",
                   fix="leave `step` out: the program sets it for the short returns")


def check_face_tour(scene_data: dict,
                    events: list[dict],
                    report: ValidationReport) -> None:
    """Add to `report` every `face_tour` face box that leaves the photo or sits on another face, and every visit that does not name exactly one face."""

    face_list = scene_data["faces"]
    for face in face_list:
        right = face["x"] + face["w"]
        bottom = face["y"] + face["h"]
        if right > 1 + FACE_BOX_EDGE_TOLERANCE or bottom > 1 + FACE_BOX_EDGE_TOLERANCE:
            report.add("FACE_BOX_OUTSIDE", f"face_tour: the box of {face['id']} reaches {right:.2f} across and {bottom:.2f} down "
                                           "the photo, past its edge (1.0)",
                       fix="give the box as shares of the whole photo: `x` + `w` and `y` + `h` stay at 1 or less")
    for first_index, first in enumerate(face_list):
        for second in face_list[first_index + 1:]:
            overlap_width = min(first["x"] + first["w"], second["x"] + second["w"]) - max(first["x"], second["x"])
            overlap_height = min(first["y"] + first["h"], second["y"] + second["h"]) - max(first["y"], second["y"])
            smaller_area = min(first["w"] * first["h"], second["w"] * second["h"])
            if overlap_width > 0 and overlap_height > 0 and overlap_width * overlap_height > FACE_BOX_SAME_FACE_SHARE * smaller_area:
                report.add("FACE_BOX_SAME_FACE", f"face_tour: the boxes of {first['id']} and {second['id']} cover the same part of the photo",
                           fix="give each person their own box, read off the photo, or leave one of the two out")
    for event in events:
        if event.get("action") == "visit" and len(event.get("targets") or []) != 1:
            report.add("EVENT_TARGET_UNKNOWN", f"face_tour: animation {event.get('animation')}: `visit` names "
                                               f"{len(event.get('targets') or [])} faces",
                       fix="name exactly one face id in each `visit`, and write one `visit` for each person the words name")


def _check_photo_list(scene_data: dict,
                      animation_index_list: list[int],
                      report: ValidationReport,
                      template: str = "brush_photo") -> None:
    """Add to `report` a scene of a photo tool (`template`: `brush_photo`, `spotlight_photo`) that gives both `src` and `photos` or neither, and a `photos` list whose first photo does not start at the scene's first animation or whose photos do not start at higher and higher animations of the scene."""

    photo_list = scene_data.get("photos")
    if photo_list is None:
        if not scene_data.get("src"):
            report.add("BRUSH_PHOTO_MISSING", f"{template}: the scene gives neither `src` (one photo) nor `photos` (several)",
                       fix="give `src` for a scene of one photo, or `photos` with each photo's `src` and `from_animation`")
        return
    if scene_data.get("src") or scene_data.get("keep"):
        report.add("BRUSH_PHOTOS_MIXED", f"{template}: the scene gives `photos` and also `src` or `keep` at the top",
                   fix="give `photos` alone (in `brush_photo` each photo with its own `keep`), or `src` alone for one photo")
    start_list = [photo["from_animation"] for photo in photo_list]
    first_animation = min(animation_index_list)
    if start_list[0] != first_animation:
        report.add("BRUSH_PHOTO_START", f"{template}: the first photo starts at animation {start_list[0]}, and the scene starts at animation {first_animation}",
                   fix=f"make the first photo's `from_animation` {first_animation}, so a photo is on screen from the scene's first moment")
    if any(later <= earlier for earlier, later in zip(start_list, start_list[1:])):
        report.add("BRUSH_PHOTO_START", f"{template}: the photos start at animations {start_list}, which do not rise",
                   fix="give each next photo a `from_animation` higher than the photo before: one photo starts at each animation at most")
    missing_list = [start for start in start_list if start not in animation_index_list]
    if missing_list:
        report.add("BRUSH_PHOTO_START", f"{template}: a photo starts at animation {missing_list[0]}, which the scene does not have",
                   fix=f"give each photo a `from_animation` that is one of the scene's animations ({animation_index_list[0]} to {animation_index_list[-1]})")


def check_spotlight_photo(scene_data: dict,
                          animation_index_list: list[int],
                          events: list[dict],
                          report: ValidationReport) -> None:
    """Add to `report` a `spotlight_photo` scene that gives both `src` and `photos` or neither, photos that do not start at rising animations of the
    scene, a colour event while the photo on screen has no `thing`, and a grey photo whose `thing` never takes its colour."""

    _check_photo_list(scene_data=scene_data, animation_index_list=animation_index_list, report=report, template="spotlight_photo")
    photo_list = scene_data.get("photos")
    coloured_number_set = set()
    for event in events:
        if event.get("action") not in COLOUR_ACTIONS:
            continue
        number = _find_photo_number(photo_list=photo_list, animation=event["animation"])
        if not (photo_list and photo_list[number].get("thing")):
            report.add("PHOTO_COLOUR", f"spotlight_photo: animation {event['animation']}, `{event['action']}` comes while the photo on the screen has no `thing`",
                       fix="give that photo its `thing`, a see-through .png of the photo's size made by scripts/one-colour/make_thing.py, or take the event out")
        elif event["action"] == "colour_thing":
            coloured_number_set.add(number)
    for number, photo in enumerate(photo_list or []):
        if photo.get("thing") and number not in coloured_number_set:
            report.add("PHOTO_COLOUR", f"spotlight_photo: photo {number + 1} stands in grey and its `thing` never takes its colour",
                       fix="give a `colour_thing` at the word that names the thing, or leave `thing` out so that the photo keeps its natural colours")


COLOUR_ACTIONS = ("colour_thing", "natural_colours")        # the events of a grey photo with one thing in colour
FOOTAGE_CLIP_ONLY_FIELDS = ("clip_start", "clip_end", "speed", "crop", "as")
FOOTAGE_PHOTO_ONLY_FIELDS = ("move", "x", "y", "boxes", "thing")
FOOTAGE_CLIP_SUFFIX = ".mp4"
FOOTAGE_SCREEN_ACTIONS = ("show", "insert", "cut", "stretch", "focus")
FOOTAGE_TEXT_TO_THE_END = "end"                             # a text's `until` that keeps it to the scene's end


def _check_footage_items(item_list: list[dict],
                         report: ValidationReport) -> None:
    """Add to `report` each item of a `footage_mix` scene whose fields do not fit its kind: a clip that is no `.mp4`, a photo
    that is one, a field of the other kind, a `clip_end` not after its `clip_start`."""

    for item in item_list:
        is_clip = item["kind"] == "clip"
        other_kind_fields = FOOTAGE_PHOTO_ONLY_FIELDS if is_clip else FOOTAGE_CLIP_ONLY_FIELDS
        wrong_list = [field for field in other_kind_fields if field in item and item[field] != []]      # an emptied list names nothing
        if wrong_list:
            report.add("FOOTAGE_FIELD", f"footage_mix: the {item['kind']} {item['id']} has {', '.join(wrong_list)}, which only a "
                                        f"{'photo' if is_clip else 'clip'} has",
                       fix=f"leave {', '.join(wrong_list)} out, or make the item a {'photo' if is_clip else 'clip'}")
        if is_clip != item["src"].lower().endswith(FOOTAGE_CLIP_SUFFIX):
            report.add("FOOTAGE_SOURCE", f"footage_mix: the {item['kind']} {item['id']} names `{item['src']}`",
                       fix=f"a clip is an {FOOTAGE_CLIP_SUFFIX} file and a photo a picture: name the right file, or change the item's `kind`")
        if is_clip and "clip_end" in item and item["clip_end"] <= item.get("clip_start", 0):
            report.add("FOOTAGE_CLIP_END", f"footage_mix: the clip {item['id']} ends at its second {item['clip_end']}, not after its "
                                           f"start {item.get('clip_start', 0)}",
                       fix="give `clip_end` a later second than `clip_start`")


def _check_footage_colours(item_list: list[dict],
                           events: list[dict],
                           report: ValidationReport) -> None:
    """Add to `report` each colour event of a `footage_mix` scene on an item with no `thing`, and each grey photo whose `thing` never
    takes its colour: a photo in grey with nothing in colour says nothing."""

    thing_id_set = {item["id"] for item in item_list if item.get("thing")}
    coloured_id_set = set()
    for event in events:
        if event.get("action") not in COLOUR_ACTIONS:
            continue
        for target in event.get("targets") or []:
            if target not in thing_id_set:
                report.add("FOOTAGE_COLOUR", f"footage_mix: animation {event.get('animation')}, `{event['action']}` names {target}, which has no `thing`",
                           fix="give the photo its `thing`, a see-through .png of the photo's size made by scripts/one-colour/make_thing.py, or take the event out")
            elif event["action"] == "colour_thing":
                coloured_id_set.add(target)
    for item_id in sorted(thing_id_set - coloured_id_set):
        report.add("FOOTAGE_COLOUR", f"footage_mix: the photo {item_id} stands in grey and its `thing` never takes its colour",
                   fix="give a `colour_thing` at the word that names the thing, or leave `thing` out so that the photo keeps its natural colours")


def _check_footage_text_ends(text_list: list[dict],
                             ordered_event_list: list[dict],
                             report: ValidationReport) -> None:
    """Add to `report` each text of a `footage_mix` scene that stays `until` an item which never comes on the screen after it."""

    for text in text_list:
        until = text.get("until", FOOTAGE_TEXT_TO_THE_END)
        if until == FOOTAGE_TEXT_TO_THE_END:
            continue
        is_written = False
        is_ended = False
        for event in ordered_event_list:
            target_list = event.get("targets") or []
            if event.get("action") == "text" and text["id"] in target_list:
                is_written = True
            is_ended = is_ended or (is_written and event.get("action") in ("show", "insert") and until in target_list)
        if is_written and not is_ended:
            report.add("FOOTAGE_TEXT", f"footage_mix: the words {text['id']} stay until {until}, which never comes on the screen after them",
                       fix=f"name in `until` an item that a later `show` or `insert` brings, or `{FOOTAGE_TEXT_TO_THE_END}` for the scene's end")


def check_footage_mix(scene_data: dict,
                      events: list[dict],
                      report: ValidationReport) -> None:
    """Add to `report` a `footage_mix` scene whose items do not fit their kinds, and whose events change the screen before any
    item is shown, cut a photo or a clip that is not the one on the screen, jump to a second the clip does not use, stretch a clip with no `clip_end`, or name more than
    one item, or whose words stay until an item that never comes; the events are taken in the order of their animations."""

    _check_footage_items(item_list=scene_data["footage"], report=report)
    _check_footage_colours(item_list=scene_data["footage"], events=events, report=report)
    ordered_event_list = sorted(events, key=lambda one: one.get("animation", 0))
    _check_footage_text_ends(text_list=scene_data.get("texts") or [], ordered_event_list=ordered_event_list, report=report)
    item_by_id = {item["id"]: item for item in scene_data["footage"]}
    box_id_set = {box["id"] for item in scene_data["footage"] for box in item.get("boxes", [])}
    is_shown = False
    running_id = None                                       # the item the last `show` put on the screen, the only one a `cut` can move
    for event in ordered_event_list:
        action = event.get("action")
        if action not in FOOTAGE_SCREEN_ACTIONS:
            continue
        target_list = event.get("targets") or []
        where = f"footage_mix: animation {event.get('animation')}, `{action}`"
        if len(target_list) != 1:
            report.add("FOOTAGE_EVENT", f"{where} names {len(target_list)} targets", fix=f"name exactly one {'box' if action == 'focus' else 'item'}")
            continue
        if action != "show" and not is_shown:
            report.add("FOOTAGE_EVENT", f"{where} comes before any item is shown", fix="give the scene's first words a `show`")
        is_shown = is_shown or action == "show"
        if action == "cut" and running_id != target_list[0]:
            report.add("FOOTAGE_EVENT", f"{where} names {target_list[0]}, while {running_id or 'nothing'} is on the screen then",
                       fix="a cut moves the clip that is on the screen: give the cut's own words a `show` of that clip first")
        if action == "show":
            running_id = target_list[0]
        item = item_by_id.get(target_list[0])
        if action == "focus" and target_list[0] not in box_id_set:
            report.add("FOOTAGE_EVENT", f"{where} names {target_list[0]}, which is no box of a photo", fix="name a box of a photo's `boxes`")
        if action == "cut" and item is not None:
            if item["kind"] != "clip":
                report.add("FOOTAGE_EVENT", f"{where} names the photo {item['id']}", fix="a cut moves a clip on to another of its seconds; name a clip")
            elif not isinstance(event.get("jump_to"), (int, float)):
                report.add("FOOTAGE_EVENT", f"{where} {item['id']} has no `jump_to`", fix="give `jump_to`, the second of the clip to jump to")
            elif "clip_end" in item and event["jump_to"] >= item["clip_end"]:
                report.add("FOOTAGE_EVENT", f"{where} {item['id']} jumps to its second {event['jump_to']}, at or past its `clip_end` "
                                            f"{item['clip_end']}",
                           fix="jump to a second before `clip_end`")
        if action == "stretch" and item is not None and item["kind"] == "clip" and "clip_end" not in item:
            report.add("FOOTAGE_EVENT", f"{where} {item['id']}: the clip has no `clip_end`",
                       fix="give the clip `clip_end`: a stretch slows it so its seconds up to there fill the time")


def _find_photo_number(photo_list: list[dict] | None,
                       animation: int) -> int:
    """Give me the number (from 0) of the photo that is on screen at `animation`: the last photo that starts at or before it; 0 for the single photo form."""

    if photo_list is None:
        return 0

    return max((number for number, photo in enumerate(photo_list) if photo["from_animation"] <= animation), default=0)


def check_brush_photo(scene_data: dict,
                      events: list[dict],
                      animation_index_list: list[int],
                      report: ValidationReport) -> None:
    """Add to `report` every `brush_photo` box (a spot's or a `keep` box) that leaves the photo, every spot's box that is too small to mark, every `scribble_note` of a spot with no word, every mark that does not name exactly one spot, a `paint_in` that is not the scene's first event (in a scene of `photos`: the first event of an animation where a photo starts), a scene that gives both `src` and `photos` or neither, photos that do not start at rising animations, and a spot marked on two photos. `animation_index_list` is the scene's animation numbers."""

    _check_photo_list(scene_data=scene_data, animation_index_list=animation_index_list, report=report)
    photo_list = scene_data.get("photos")
    photo_start_list = [photo["from_animation"] for photo in photo_list or []]
    spot_dict = {spot["id"]: spot for spot in scene_data.get("spots") or []}
    keep_list = [(f"keep box {number}", box) for number, box in enumerate(scene_data.get("keep") or [], start=1)]
    for photo_number, photo in enumerate(photo_list or [], start=1):
        keep_list += [(f"keep box {number} of photo {photo_number}", box) for number, box in enumerate(photo.get("keep") or [], start=1)]
    for name, box in [(f"the box of {spot['id']}", spot) for spot in spot_dict.values()] + [(f"the {name}", box) for name, box in keep_list]:
        right = box["x"] + box["w"]
        bottom = box["y"] + box["h"]
        if right > 1 + BRUSH_BOX_EDGE_TOLERANCE or bottom > 1 + BRUSH_BOX_EDGE_TOLERANCE:
            report.add("BRUSH_BOX_OUTSIDE", f"brush_photo: {name} reaches {right:.2f} across and {bottom:.2f} down "
                                            "the photo, past its edge (1.0)",
                       fix="give the box as shares of the whole photo: `x` + `w` and `y` + `h` stay at 1 or less")
    photo_number_by_spot: dict[str, int] = {}
    for position, event in enumerate(events):
        action = event.get("action")
        target_list = event.get("targets") or []
        where = f"brush_photo: animation {event.get('animation')}"
        if action == "paint_in":
            starts_photo = event.get("animation") in photo_start_list and (position == 0 or events[position - 1].get("animation") != event.get("animation"))
            if (photo_list is None and position > 0) or (photo_list is not None and not starts_photo):
                report.add("BRUSH_PAINT_NOT_FIRST", f"{where}: `paint_in` comes after another event or in an animation where no photo starts, so a mark would be drawn over a photo that is not there yet",
                           fix="make `paint_in` the scene's first event, once, and put every mark after it; in a scene of `photos` make it the first event of the animation where a photo starts (its `from_animation`); leave it out when the photo stands from the start")
        if action not in BRUSH_MARK_ACTIONS:
            continue
        if len(target_list) != 1:
            report.add("EVENT_TARGET_UNKNOWN", f"{where}: `{action}` names {len(target_list)} spots",
                       fix=f"name exactly one spot id in each `{action}`, and write one event for each thing the words point at")
            continue
        spot = spot_dict.get(target_list[0])
        if spot is None:
            continue
        photo_number = _find_photo_number(photo_list=photo_list, animation=event.get("animation"))
        if photo_number_by_spot.setdefault(spot["id"], photo_number) != photo_number:
            report.add("BRUSH_SPOT_TWO_PHOTOS", f"{where}: `{action}` names {spot['id']}, which another mark names on a different photo; a spot's box is read off one photo",
                       fix="give the second photo's thing a spot of its own (its own id and its box read off that photo)")
        if max(spot["w"], spot["h"]) < BRUSH_BOX_MIN_SIDE:
            report.add("BRUSH_BOX_TINY", f"{where}: the box of {spot['id']} is {spot['w']:.3f} by {spot['h']:.3f} of the photo, too small for the brush to mark",
                       fix=f"mark a box at least {BRUSH_BOX_MIN_SIDE:.2f} of the photo wide or high: the brush is thicker than a smaller thing")
        if action == "scribble_note" and not (spot.get("note") or "").strip():
            report.add("BRUSH_NOTE_MISSING", f"{where}: `scribble_note` names {spot['id']}, which has no `note`",
                       fix="give the spot a `note` (a year, a place, an age: a word the voice does not say), or use `circle` or `underline` for it")


@lru_cache(maxsize=1)
def load_models_3d_catalog() -> dict:
    """Give me the 3D models' catalog: the people, moves, objects, places and lights `scene_3d` draws."""
    return json.loads(MODELS_3D_CATALOG_FILE.read_text(encoding="utf-8"))


def check_scene_3d_steps(scene_data: dict,
                         report: ValidationReport) -> None:
    """Add to `report` every `scene_3d` move, facing or shot that names someone the data lacks, and every move given to
    the wrong kind of thing: `drive` to a person or a person's move to a car, or a walk, a run or a drive with no `to`,
    or a `to` on a move that stays in place."""

    catalog = load_models_3d_catalog()
    person_id_list = [str(person["id"]) for person in scene_data.get("people") or []]
    object_model_dict = {str(item["id"]): item["model"] for item in scene_data.get("objects") or []}
    car_id_list = [object_id for object_id, model in object_model_dict.items() if model in catalog["vehicles"]]
    travel_list = [*catalog["moves_that_travel"], "drive"]
    all_id_list = person_id_list + list(object_model_dict)
    for move in scene_data.get("moves") or []:
        who, action = str(move["who"]), move["do"]
        where = f"scene_3d: animation {move['animation']}: `{action}` of {who}"

        # 1. The move names someone the scene has, of the kind the move is for.
        if who not in all_id_list:
            report.add("EVENT_TARGET_UNKNOWN", f"{where}: no person or object has that id",
                       fix=f"name one of: {', '.join(all_id_list)}")
            continue
        if action == "drive" and who not in car_id_list:
            car_text = ", ".join(car_id_list) or "none here"
            report.add("MOVE_UNSUITED", f"{where}: only a car drives",
                       fix=f"give a person `walk` or `run` with `to`; a car that can drive is one of: {car_text}")
        elif action != "drive" and who not in person_id_list:
            report.add("MOVE_UNSUITED", f"{where}: only a person does `{action}`",
                       fix="move a car with `drive` and `to`; things that are not cars stay where they stand")

        # 2. A move that travels says where to; one that stays in place does not.
        if action in travel_list and "to" not in move:
            report.add("MOVE_UNSUITED", f"{where} has no `to`", fix="give `to` as [x, z], where it arrives by the animation's end")
        if action not in travel_list and "to" in move:
            report.add("MOVE_UNSUITED", f"{where} has a `to`, but `{action}` stays in place",
                       fix=f"move with one of {', '.join(travel_list)}, then `{action}` in the next move")

        # 3. A person turns only toward someone or something the scene has.
        if "toward" in move and str(move["toward"]) not in all_id_list:
            report.add("EVENT_TARGET_UNKNOWN", f"{where} turns toward {move['toward']}, which the scene lacks",
                       fix=f"name one of: {', '.join(all_id_list)}")
    for shot in scene_data.get("shots") or []:
        unknown_list = [str(shot_id) for shot_id in shot.get("on") or [] if str(shot_id) not in all_id_list]
        if unknown_list:
            report.add("EVENT_TARGET_UNKNOWN", f"scene_3d: the shot of animation {shot['animation']} frames "
                                               f"{', '.join(unknown_list)}, which the scene lacks",
                       fix=f"name one of: {', '.join(all_id_list)}")


@lru_cache(maxsize=1)
def load_hosts_catalog() -> dict:
    """Give me the hosts' catalog: the characters, their moves and feelings, and the hologram shows `hosts` draws."""
    return json.loads(HOSTS_CATALOG_FILE.read_text(encoding="utf-8"))


def check_hosts_steps(scene_data: dict,
                      events: list[dict],
                      speaker_dict: dict[int, str],
                      report: ValidationReport) -> None:
    """Add to `report` every `hosts` step, shot or hologram that names a host the studio lacks, a hologram show the
    catalog lacks, a hologram moved or closed while none is open, a label too long for its line, and an animation spoken by
    a host who is not in the studio. `speaker_dict` is each animation's speaker, from the narration's timing."""

    catalog = load_hosts_catalog()
    cast_list = [str(host) for host in scene_data["cast"]]
    cast_text = ", ".join(cast_list)
    show_name_list = [*catalog["holograms"], *(picture["id"] for picture in scene_data.get("pictures") or [])]

    # 1. Steps and shots name hosts the studio has.
    for step in scene_data.get("steps") or []:
        for field in ("who", "look"):
            if step.get(field) in catalog["characters"] and step[field] not in cast_list:
                report.add("EVENT_TARGET_UNKNOWN", f"hosts: animation {step['animation']}: a step's `{field}` names "
                                                   f"{step[field]}, who is not in this scene's cast",
                           fix=f"name one of the cast: {cast_text}, or add {step[field]} to `cast`")
    for shot in scene_data.get("shots") or []:
        if shot["size"] != "two-shot" and "on" in shot and shot["on"] not in cast_list:       # a shot with no `on` is refused by the contract's shape
            report.add("EVENT_TARGET_UNKNOWN", f"hosts: the {shot['size']} shot of animation {shot['animation']} frames "
                                               f"{shot['on']}, who is not in this scene's cast",
                       fix=f"give a {shot['size']} shot `on`, one of the cast: {cast_text}")

    # 2. Holograms: a known show, from a host's hand, moved and closed only while one is open.
    is_open = False
    for event in events:
        action, animation = event.get("action"), event.get("animation")
        if action == "hologram":
            show_list = [str(target) for target in event.get("targets") or []]
            if len(show_list) != 1 or show_list[0] not in show_name_list:
                report.add("HOLOGRAM_UNKNOWN", f"hosts: animation {animation}: `hologram` names {', '.join(show_list) or 'no show'}",
                           fix=f"name exactly one show: {', '.join(show_name_list)}")
            if event.get("from") not in cast_list:
                report.add("EVENT_TARGET_UNKNOWN", f"hosts: animation {animation}: `hologram` opens from "
                                                   f"{event.get('from') or 'no one'}",
                           fix=f"give `from` the host whose hand holds it: {cast_text}")
            if len(event.get("text") or "") > MAX_HOLOGRAM_LABEL_CHARS:
                report.add("LABEL_TOO_LONG", f"hosts: animation {animation}: the hologram's label has {len(event['text'])} "
                                             "characters", fix=f"at most {MAX_HOLOGRAM_LABEL_CHARS}, a few words")
            is_open = True
        elif action in ("hologram_move", "hologram_off") and not is_open:
            report.add("HOLOGRAM_NOT_OPEN", f"hosts: animation {animation}: `{action}` while no hologram is open",
                       fix="open one with `hologram` in this animation or an earlier one, or leave this event out")
        elif action == "hologram_move" and event.get("to") not in [*cast_list, HOLOGRAM_MIDDLE]:
            report.add("EVENT_TARGET_UNKNOWN", f"hosts: animation {animation}: `hologram_move` goes to {event.get('to')}",
                       fix=f"give `to` one of: {', '.join([*cast_list, HOLOGRAM_MIDDLE])}")
        elif action == "hologram_off":
            is_open = False

    # 3. A host who speaks an animation stands in the studio: a voice with no mouth to move it reads as wrong.
    for animation, speaker in sorted(speaker_dict.items()):
        if speaker in catalog["characters"] and speaker not in cast_list:
            report.add("HOST_SPEAKER_ABSENT", f"hosts: animation {animation} is spoken by {speaker}, who is not in the cast",
                       fix=f"add {speaker} to `cast`")


def _describe_schema_error(error: jsonschema.ValidationError,
                           template: str,
                           where: str) -> tuple[str, str]:
    """Give me what a broken schema rule says, and how to mend it. A list or a text over its limit is named by its size and
    its limit: the message holds the whole offending list ("[{'id': '00_input', ...}] is too long"), which hid that a
    tree node may have five children, and the scene was refused for it with no way to see why."""

    if error.validator == "maxItems":
        limit = error.validator_value
        return (f"{template}: {where}: {len(error.instance)} items, at most {limit} allowed",
                f"keep `{where}` to {limit} items at most: group some of them under one more node or leave some out")
    if error.validator == "maxLength":
        limit = error.validator_value
        return (f"{template}: {where}: {len(str(error.instance))} characters ({str(error.instance)[:30]!r}), at most "
                f"{limit} allowed", f"shorten `{where}` to {limit} characters at most")

    return (f"{template}: {where}: {error.message}",
            f"give the {template} scene's data the shape its catalogue entry shows")


def _fit_schema_to_frame(schema: object,
                         frame: tuple[int, int]) -> object:
    """Give me the schema with the greatest of every number that names `tall_frame_maximum` set by the frame: the frame's
    own size on that axis in a tall frame, and the `maximum` it has, or the frame's size when that is smaller, in any other."""

    if isinstance(schema, list):
        return [_fit_schema_to_frame(schema=item, frame=frame) for item in schema]
    if not isinstance(schema, dict):
        return schema
    fitted = {key: _fit_schema_to_frame(schema=child, frame=frame) for key, child in schema.items()}
    if TALL_FRAME_MAXIMUM_KEY in schema:
        frame_size = frame[1] if schema[TALL_FRAME_MAXIMUM_KEY]["axis"] == "y" else frame[0]
        is_tall = frame[0] < frame[1]
        fitted["maximum"] = frame_size if is_tall else min(schema["maximum"], frame_size)

    return fitted


@lru_cache(maxsize=32)
def _find_data_schema_for_frame(template: str,
                                frame: tuple[int, int]) -> dict:
    """Give me the template's data schema as it holds in a video of this frame."""

    return _fit_schema_to_frame(schema=load_web_template_contracts()[template].data_schema, frame=frame)


def _list_schema_faults(template: str,
                        scene_data: dict,
                        frame: tuple[int, int]) -> list[tuple[str, str]]:
    """Give me each way the scene's data breaks the template's shape in a video of this `frame`, with how to mend it."""

    validator = jsonschema.Draft202012Validator(_find_data_schema_for_frame(template=template, frame=tuple(frame)))
    fault_list = []
    for error in validator.iter_errors(scene_data):
        where = "/".join(str(part) for part in error.absolute_path) or "the data"
        fault_list.append(_describe_schema_error(error=error, template=template, where=where))

    return fault_list


def list_data_shape_faults(template: str,
                           scene_data: dict,
                           frame: tuple[int, int]) -> list[str]:
    """Give me one line for each way the scene's data breaks its tool's shape in a video of this `frame`."""

    return [detail for detail, _ in _list_schema_faults(template=template, scene_data=scene_data, frame=frame)]


def check_scene(template: str,
                scene_data: dict,
                events: list[dict],
                report: ValidationReport,
                frame: tuple[int, int] = WIDE_FRAME) -> None:
    """Add to `report` every way the scene's data or events break the template's contract in a video of this `frame`."""
    contract = load_web_template_contracts()[template]

    # 1. The data has the shape the page draws, with the sizes that follow the frame (a tall frame's own) fitted to it.
    for detail, fix in _list_schema_faults(template=template, scene_data=scene_data, frame=frame):
        report.add("SPEC_SCHEMA", detail, fix=fix)
    if not report.ok:
        return

    # 2. Ids are unique within their kind; checkable kinds are gathered for the events.
    known_id_set = set()
    is_any_unchecked = False
    for kind, id_path in contract.id_paths.items():
        id_list = resolve_ids(id_path=id_path, scene_data=scene_data)
        if id_list is None:
            is_any_unchecked = True
            continue
        duplicate_list = sorted({one_id for one_id in id_list if id_list.count(one_id) > 1})
        if duplicate_list:
            report.add("DUPLICATE_ID", f"{template}: {kind} id(s) {', '.join(duplicate_list)} used twice",
                       fix=f"give every {kind} its own id")
        known_id_set.update(id_list)

    # 3. Every event uses an action the template has, and names only ids the data holds.
    for event in events:
        action = event.get("action")
        if action not in contract.actions:
            # round 12 refused two scenes for a `say` event: a speech bubble, a hop or a pulse is a move, never an event
            move_hint = (f"`{action}` is a move: write it as an entry of `moves` with `kind` `{action}`, not as an event; "
                         if action in MOVE_KINDS and '"moves"' in json.dumps(contract.data_schema) else "")
            report.add("UNKNOWN_ACTION", f"{template}: animation {event.get('animation')} uses action `{action}`",
                       fix=f"{move_hint}the events' actions are: {', '.join(contract.actions)}")
            continue
        target_text = contract.actions[action]["targets"]
        # a targets text written as a list ("[body id, vx, vy]") mixes ids with values and is not checked here
        is_id_list = bool(_NAMES_IDS.search(target_text)) and not target_text.startswith("[")
        if is_any_unchecked or not is_id_list:
            continue
        # an action that takes a place in a cell (`A:entry 1 2`, the chalkboard's laser) is checked by its cell's id
        takes_place = "place" in target_text
        # the names an action always offers beside the data's ids (versus's `between` and `stake`) are known too
        fixed_name_set = set(contract.actions[action].get("fixed_targets", []))
        unknown_list = [str(target) for target in event.get("targets", [])
                        if isinstance(target, str) and target not in known_id_set and target not in fixed_name_set
                        and not (takes_place and target.split(":", 1)[0] in known_id_set)]
        if unknown_list:
            report.add("EVENT_TARGET_UNKNOWN", f"{template}: `{action}` names {', '.join(unknown_list)}",
                       fix=f"name only ids the scene's data defines{', or one of: ' + ', '.join(sorted(fixed_name_set)) if fixed_name_set else ''}")
