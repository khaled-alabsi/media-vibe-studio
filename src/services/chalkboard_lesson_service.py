"""A lesson's chalkboard scenes share one board: this works out, for each scene, the lesson's whole board and the marks
the earlier scenes left on it.

Each chalkboard scene's spec lists only the words and sentences it knows, so laid out alone it would move and shrink
every time a stage is added. The page lays out the lesson's whole board instead (the union of every chalkboard scene's
words and sentences) and draws only its own at the places and sizes that gives, and draws the marks (rings and
underlines) earlier scenes made from its first frame. The program writes both into each scene's timeline as `board`
and `marked`; the designer repeats nothing for it.
"""

from __future__ import annotations

import json
from typing import Any

from models import output_contract
from run_state.run_context import RunContext
from services import record_file_service
from services import run_resume_service
from utils import json_store_utils

__all__ = ["build_lesson_boards", "attach_lesson_board", "list_scenes_to_lay_again"]

CHALKBOARD_TEMPLATE = "chalkboard"


def _merge(first: dict[str, Any],
           later: dict[str, Any]) -> dict[str, Any]:
    """`later` over `first`, a field a scene leaves out (or gives as null) staying as an earlier scene had it."""

    merged = dict(first)
    merged.update({key: value for key, value in later.items() if value is not None})

    return merged


def _collect_marks(animations: list[dict]) -> list[str]:
    """Give me the ids the scene marks for good: a mark with an `until` is wiped off in the scene, so no later scene
    starts with it."""

    return [str(target) for animation in animations for event in animation.get("events") or []
            if event.get("action") == "mark" and event.get("until") is None
            for target in event.get("targets") or []]


def _collect_erased(animations: list[dict]) -> list[str]:
    return [str(target) for animation in animations for event in animation.get("events") or [] if event.get("action") == "erase"
            for target in event.get("targets") or []]


def _split_at_wiped_boards(scene_list: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Give me the lesson's scenes in runs that share one board: a scene whose `clean_board` is true starts a new run."""

    board_list: list[list[dict[str, Any]]] = []
    for scene in scene_list:
        if not board_list or scene["web_data"].get("clean_board"):
            board_list.append([])
        board_list[-1].append(scene)

    return board_list


def _build_one_board(scene_list: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The board, earlier marks and carried words of each scene of a run that shares one board, by slug."""

    cell_dict: dict[str, dict] = {}
    sentence_dict: dict[str, dict] = {}
    part_list: list[str] = []
    title_dict: dict[str, str] = {}
    for scene in scene_list:
        data = scene["web_data"]
        for cell in data.get("cells") or []:
            cell_dict[str(cell["id"])] = _merge(cell_dict.get(str(cell["id"]), {}), cell)
        for sentence in data.get("sentences") or []:
            sentence_dict[str(sentence["id"])] = _merge(sentence_dict.get(str(sentence["id"]), {}), sentence)
        if not part_list and data.get("parts"):
            part_list = [str(name) for name in data["parts"]]
        title_dict.update({str(name): str(title) for name, title in (data.get("part_titles") or {}).items()})
    board: dict[str, Any] = {"cells": list(cell_dict.values()), "sentences": list(sentence_dict.values())}
    if part_list:
        board["parts"] = part_list
        # the lesson's title stands on the part its first scene started on, in every scene: a later scene that starts
        # on another part keeps that part's own heading instead of writing the title over it
        board["title_part"] = str(scene_list[0]["web_data"].get("starts_on") or part_list[0])
    if title_dict:
        board["part_titles"] = title_dict
    # the board's look is the first scene's choice, so a cut between scenes of one board never changes a word's size or the
    # board's colour
    for look_key in ("text_size", "board_colour"):
        if scene_list[0]["web_data"].get(look_key):
            board[look_key] = scene_list[0]["web_data"][look_key]
    result: dict[str, dict[str, Any]] = {}
    earlier_marks: list[str] = []
    earlier_ids: list[str] = []
    earlier_arrows: dict[str, dict] = {}                      # an arrow an earlier scene drew stays, like its words
    for scene in scene_list:
        known = set(cell_dict) | set(sentence_dict)
        own = {f"{arrow['from']}->{arrow['to']}" for arrow in scene["web_data"].get("arrows") or []}
        result[scene["slug"]] = {"board": board, "marked": [name for name in dict.fromkeys(earlier_marks) if name in known],
                                 "carried": list(dict.fromkeys(earlier_ids)),
                                 "arrows": [arrow for name, arrow in earlier_arrows.items() if name not in own]}
        earlier_marks += _collect_marks(scene.get("animations") or [])
        earlier_ids += [str(piece["id"]) for key in ("cells", "sentences") for piece in scene["web_data"].get(key) or []]
        earlier_arrows.update({f"{arrow['from']}->{arrow['to']}": arrow for arrow in scene["web_data"].get("arrows") or []})
        for name in _collect_erased(scene.get("animations") or []):     # an arrow the scene wiped off is not carried on
            earlier_arrows.pop(name, None)

    return result


def build_lesson_boards(scene_list: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """For each chalkboard scene (`scene_list` holds `{"slug", "web_data", "animations"}` in lesson order): its `board` (the
    parts, their titles, and every word and sentence written since the board was last wiped, each as the latest scene
    that gave it described it, in the order they first appeared), `marked` (the words and sentences an earlier scene on
    that board marked), `carried` (the ids earlier scenes on that board wrote) and `arrows` (the arrows earlier scenes on
    that board drew and this scene does not give again, still on the board), by slug."""

    result: dict[str, dict[str, Any]] = {}
    for board_scene_list in _split_at_wiped_boards(scene_list):
        result.update(_build_one_board(board_scene_list))

    return result


def _read_scene_list(ctx: RunContext,
                     slug_list: list[str]) -> list[dict[str, Any]]:
    scenes = []
    for slug in slug_list:
        record_path = record_file_service.build_record_path(ctx.paths, slug)
        if not record_path.is_file():
            continue
        record = json_store_utils.read_json(record_path)
        if record.get("template") == CHALKBOARD_TEMPLATE and record.get("web_data"):
            scenes.append({"slug": slug, "web_data": record["web_data"], "animations": record.get("animations") or []})

    return scenes


def _list_lesson_slugs(ctx: RunContext) -> list[str]:
    """Every scene of the run in the outline's order."""

    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))

    return [item["slug"] for item in outline["items"]]


def attach_lesson_board(ctx: RunContext,
                        slug: str,
                        timeline: dict[str, Any]) -> None:
    """Put the lesson's board and earlier marks into `timeline` when it is a chalkboard scene: the scenes the run has
    accepted so far and this one."""

    if timeline.get("template") != CHALKBOARD_TEMPLATE or not ctx.paths.loop_items.is_file():
        return
    accepted = set(run_resume_service.list_written_slugs(ctx.paths)) | {slug}
    scenes = _read_scene_list(ctx, [name for name in _list_lesson_slugs(ctx) if name in accepted])
    lesson = build_lesson_boards(scenes).get(slug)
    if lesson is not None:
        timeline["board"] = lesson["board"]
        timeline["marked"] = lesson["marked"]
        timeline["carried"] = lesson["carried"]
        timeline["earlierArrows"] = lesson["arrows"]


def list_scenes_to_lay_again(ctx: RunContext) -> dict[str, dict[str, Any]]:
    """The accepted chalkboard scenes whose board or earlier marks, now that the lesson's scenes are known, differ from
    what each was rendered with: `{slug: {"board", "marked"}}`. The timeline each scene was rendered from is on disk in
    its folder."""

    accepted = set(run_resume_service.list_written_slugs(ctx.paths))
    scenes = _read_scene_list(ctx, [name for name in _list_lesson_slugs(ctx) if name in accepted])
    again: dict[str, dict[str, Any]] = {}
    for slug, lesson in build_lesson_boards(scenes).items():
        timeline_path = ctx.paths.output_root / output_contract.SCENES_DIR_NAME / slug / "timeline.json"
        if not timeline_path.is_file():
            continue
        timeline = json_store_utils.read_json(timeline_path)
        if any(timeline.get(key) != lesson[key] for key in ("board", "marked", "carried")) or timeline.get("earlierArrows", []) != lesson["arrows"]:
            again[slug] = lesson

    return again
