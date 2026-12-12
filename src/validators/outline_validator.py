"""Validate the planner's outline in `01_outline.json`. A pure function over bytes on disk."""

from __future__ import annotations

import json
import re
from pathlib import Path

import config
from models import output_contract
from models import output_kind
from models.run_errors import BadTarget
from models.validation_report import ValidationReport
from services import agenda_return_service
from services import call_log_service
from services import presenter_service
from validators import chain_response_validator
from validators import loop_items_validator

MIN_SCENES = 4                                                # told to the planner as a guide, never checked
MAX_SCENES = 12                                               # told to the planner as a guide, never checked
DURATION_TOLERANCE = 0.15                                     # with a hard limit: targets sum within 15% of the length
MIN_INTRO_SECONDS = 15.0                                      # with a hard limit: the intro's four sentences need this
AGENDA_SECONDS_PER_STOP = 2.5                                 # with a hard limit: the agenda names each stop aloud
SCENE_ID = re.compile(r"^s\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")   # `s01-intro`
MAX_TITLE_CHARS = 48                                          # a scene title fits the header corner
INTRO_PARTS = ("question", "situation", "topic", "promise")   # the introduction plan's four sentences
MIN_AGENDA_STOPS = 3                                          # fewer is no route worth showing
MAX_AGENDA_STOPS = 5                                          # more do not fit one frame with readable names
MAX_STOP_CHARS = 24                                           # a stop's name in two short lines under its mark
# templates that show only words and numbers on a page: the owner, on a video with six of them, "i hate using slides as
# if it is power point"
SLIDE_KINDS = frozenset({"title", "bullets", "number", "compare", "table", "headline", "kinetic_text", "text_card",
                         "chapter"})
MAX_SLIDE_SCENES = 3                                          # the intro's title, the summary and one more


def calculate_seconds_outside_scenes(outline: dict,
                                     kind: str) -> float:
    """Give me the seconds the video plays besides its scenes' own length: the agenda's returns, and the silence before
    a spoken video's first word."""

    return_seconds = agenda_return_service.count_returns(outline) * agenda_return_service.RETURN_SECONDS
    lead_in_seconds = config.settings.narration.lead_in_s if kind in output_kind.VOICED_KINDS else 0.0

    return return_seconds + lead_in_seconds


def _check_opening_seconds(report: ValidationReport,
                           outline: dict) -> None:
    """The intro is planned long enough to say its four sentences, and the agenda long enough to name its stops."""

    stop_count = len((outline.get("agenda") or {}).get("stops") or [])
    min_agenda_seconds = AGENDA_SECONDS_PER_STOP * stop_count
    for item in outline["items"]:
        target = float(item.get("targetSeconds") or 0)
        if item.get("role") == "intro" and target < MIN_INTRO_SECONDS:
            report.add("OUTLINE_DURATION", f"`{item.get('slug')}` is planned at {target:.0f} s, too short to say the "
                                           f"introduction's four sentences",
                       fix=f"give the intro at least {MIN_INTRO_SECONDS:.0f} s and take the time from the body "
                           f"scenes: a short video plans fewer body scenes, never a shorter intro", is_soft=True)
        if item.get("role") == "agenda" and target < min_agenda_seconds:
            report.add("OUTLINE_DURATION", f"`{item.get('slug')}` is planned at {target:.0f} s, too short to name "
                                           f"{stop_count} stops",
                       fix=f"give the agenda at least {min_agenda_seconds:.1f} s ({AGENDA_SECONDS_PER_STOP} s a stop) "
                           f"and take the time from the body scenes", is_soft=True)


def _check_duration(report: ValidationReport,
                    outline: dict,
                    run_input: dict) -> None:
    """Judge the plan's length against the asked length. It runs only for a hard limit (`--duration`): an about length
    (`--about-duration`) is a wish the planner is told, never checked."""

    report.mark_ran("OUTLINE_DURATION")
    kind = run_input["outputKind"]
    # an image has no length: its one scene's target_seconds is never read
    if kind == output_kind.IMAGE:
        return
    asked = float(run_input["durationSeconds"])
    scene_seconds = sum(float(item.get("targetSeconds") or 0) for item in outline["items"])
    outside_seconds = calculate_seconds_outside_scenes(outline=outline, kind=kind)
    planned = scene_seconds + outside_seconds                 # the video plays its scenes, its returns and its lead-in
    if abs(planned - asked) > DURATION_TOLERANCE * asked:
        report.add("OUTLINE_DURATION", f"the scenes' target_seconds add up to {scene_seconds:.0f} s, and with the "
                                       f"agenda's returns and the opening silence ({outside_seconds:.1f} s) the video "
                                       f"would last {planned:.0f} s; it should last {asked:.0f} s",
                   fix=f"make target_seconds add up to about {asked - outside_seconds:.0f}", is_soft=True)
    _check_opening_seconds(report=report, outline=outline)


def _check_roles(report: ValidationReport,
                 items: list[dict],
                 is_single_scene: bool) -> None:
    """The first scene is the introduction, the last the summary, an agenda comes second; a one-scene kind has one body."""

    report.mark_ran("OUTLINE_ROLES")
    roles = [item.get("role") for item in items]
    if is_single_scene and roles != ["body"]:
        report.add("OUTLINE_ROLES", f"the roles in order are {roles}", fix="the one scene has role body")
    is_framed = roles[:1] == ["intro"] and roles[-1:] == ["summary"]
    # the agenda scene, when there is one, comes right after the intro
    is_agenda_placed = roles.count("agenda") == 0 or (roles.count("agenda") == 1 and roles[1:2] == ["agenda"])
    if not is_single_scene and (not is_framed or roles.count("intro") != 1 or roles.count("summary") != 1
                                or not is_agenda_placed):
        report.add("OUTLINE_ROLES", f"the roles in order are {roles}",
                   fix="the first scene has role intro, the second agenda when you plan one, the last summary, every "
                       "other scene body")


def _check_scenes(report: ValidationReport,
                  outline: dict,
                  run_input: dict,
                  allowed: list[str]) -> None:
    items = outline["items"]
    kind = run_input["outputKind"]
    is_single_scene = kind in output_kind.SINGLE_SCENE_KINDS
    report.mark_ran("OUTLINE_SCENE_COUNT")
    if is_single_scene and len(items) != 1:
        report.add("OUTLINE_SCENE_COUNT", f"the outline has {len(items)} scenes", fix=f"plan exactly one scene: {kind} "
                                                                                     f"shows one scene")
    if run_input.get("isDurationHard"):
        _check_duration(report=report, outline=outline, run_input=run_input)
    # the scenes of a followed studio project are the owner's: an introduction and a summary he did not build are not asked for
    if not run_input.get("isStudioProject"):
        _check_roles(report=report, items=items, is_single_scene=is_single_scene)
    report.mark_ran("OUTLINE_SLIDES")
    slide_list = [str(item.get("slug", "")) for item in items if item.get("kind") in SLIDE_KINDS]
    if not is_single_scene and len(slide_list) > MAX_SLIDE_SCENES:
        report.add("OUTLINE_SLIDES", f"{len(slide_list)} scenes are words on a page: {', '.join(slide_list)}",
                   fix=f"keep at most {MAX_SLIDE_SCENES} (the intro's title and the summary included); show the others as "
                       f"moving pictures: things in `motion`, places on a `map`, people as a `unit_chart`, a ranking "
                       f"as `racing_bars`, a talk as a `dialogue`", is_soft=True)
    report.mark_ran("OUTLINE_SLUG")
    report.mark_ran("OUTLINE_KIND")
    report.mark_ran("LABEL_TOO_LONG")
    report.mark_ran("OUTLINE_CONTEXT")
    paragraph_ids ={paragraph["id"] for paragraph in run_input.get("paragraphs", [])}
    for position, item in enumerate(items, start=1):
        slug = str(item.get("slug", ""))
        if not SCENE_ID.match(slug) or slug[1:3] != f"{position:02d}":
            report.add("OUTLINE_SLUG", f"scene {position} has id {slug!r}",
                       fix=f"scene {position}'s id starts `s{position:02d}-` followed by kebab-case words")
        if item.get("kind") not in allowed:
            report.add("OUTLINE_KIND", f"`{slug}` asks for visual_kind {item.get('kind')!r}",
                       fix=f"use one of {', '.join(allowed)}")
        # the scenes of a followed studio project are the owner's, and the build checks their context itself
        if not run_input.get("isStudioProject") and not str(item.get("context") or "").strip():
            report.add("OUTLINE_CONTEXT", f"`{slug}` has no context",
                       fix="give the scene a `context`: what the viewer already knows when it starts that makes it make "
                           "sense, and the earlier scene it follows from (constitution rule 43)")
        if len(str(item.get("title", ""))) > MAX_TITLE_CHARS:
            report.add("LABEL_TOO_LONG", f"`{slug}` title has {len(item['title'])} characters",
                       fix=f"keep scene titles under {MAX_TITLE_CHARS} characters")
        unknown_refs = [ref for ref in item.get("sourceRefs", []) if ref not in paragraph_ids]
        if paragraph_ids and unknown_refs:
            report.add("OUTLINE_SOURCE_REF", f"`{slug}` cites {unknown_refs}, which are not paragraph ids",
                       fix="cite only the paragraph ids shown in the document, such as p003")


def _check_presenter(report: ValidationReport,
                     outline: dict) -> None:
    """The presenter the planner names is a face the program can find: the narration is spoken in its voice and the
    assembly makes its clips from it, so a name it cannot find would leave the video without her."""

    report.mark_ran("OUTLINE_PRESENTER")
    presenter = str(outline.get("presenter") or "")
    if not presenter:
        return
    try:
        presenter_service.find_face(presenter)
    except BadTarget:
        report.add("OUTLINE_PRESENTER", f"`presenter` is `{presenter}`, which is not one of the faces",
                   fix=f"name one face of the presenter list: {', '.join(presenter_service.list_face_names())}")


def validate_outline_file(paths,
                          run_input: dict,
                          allowed_templates: list[str]) -> ValidationReport:
    """Judge the outline on disk: the shape every phase indexes into, then what a good outline must hold."""

    report = loop_items_validator.validate_loop_items(paths)
    if not report.ok:
        return report
    outline = json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))
    _check_scenes(report=report, outline=outline, run_input=run_input, allowed=allowed_templates)
    _check_introduction(report, outline)
    _check_agenda(report, outline)
    _check_presenter(report=report, outline=outline)

    return report


def _check_agenda_stops(report: ValidationReport,
                        stops: list[dict],
                        items: list[dict]) -> None:
    """3 to 5 stops (one per body scene when there are fewer than 3) with short names, which together cover every body
    scene once, in order; the summary may close the last stop."""

    body_slugs = [item["slug"] for item in items if item.get("role") == "body"]
    # each stop covers at least one body scene, so a plan of two body scenes (a short video, or an owner's request
    # for exactly two) can hold two stops at most: asked for 3, it was refused whatever it did
    min_stops = min(MIN_AGENDA_STOPS, max(1, len(body_slugs)))
    if not min_stops <= len(stops) <= MAX_AGENDA_STOPS:
        report.add("OUTLINE_AGENDA", f"the agenda has {len(stops)} stops",
                   fix=f"give the agenda {min_stops} to {MAX_AGENDA_STOPS} stops: join small parts into one "
                       "stop, or split a big one")
    for position, stop in enumerate(stops, start=1):
        label = str(stop.get("label") or "").strip()
        if not label or len(label) > MAX_STOP_CHARS:
            report.add("OUTLINE_AGENDA", f"stop {position}'s label {label!r} has {len(label)} characters",
                       fix=f"name each stop in a few words, 1 to {MAX_STOP_CHARS} characters")
        if not stop.get("scenes"):
            report.add("OUTLINE_AGENDA", f"stop {position} ({label}) covers no scene",
                       fix="give each stop the ids of the scenes it covers")
    summary_slugs = [item["slug"] for item in items if item.get("role") == "summary"]
    covered = [str(slug) for stop in stops for slug in stop.get("scenes") or []]
    if covered not in (body_slugs, body_slugs + summary_slugs):
        report.add("OUTLINE_AGENDA", f"the stops cover {covered}",
                   fix=f"cover every body scene once, in order: {body_slugs}; the summary may close the last stop")


def _check_agenda(report: ValidationReport,
                  outline: dict) -> None:
    """An outline that plans an agenda scene plans its stops: the parts the video goes through, shown as a route right
    after the intro. The agenda is the planner's choice: a style or a request may want no roadmap (a language lesson
    names its topic and starts teaching), so an outline with an intro and no agenda scene passes."""

    report.mark_ran("OUTLINE_AGENDA")
    items = outline["items"]
    for item in items:
        is_agenda_scene = item.get("role") == "agenda"
        if is_agenda_scene != (item.get("kind") == config.AGENDA_TEMPLATE):
            report.add("OUTLINE_AGENDA", f"`{item.get('slug')}` has role {item.get('role')} and visual_kind "
                                         f"{item.get('kind')}",
                       fix=f"give the agenda scene, and only it, visual_kind {config.AGENDA_TEMPLATE}")
    if not any(item.get("role") == "agenda" for item in items):
        return
    stops = (outline.get("agenda") or {}).get("stops") or []
    if not stops:
        report.add("OUTLINE_AGENDA", "the outline has an agenda scene and no `agenda`",
                   fix=f"give `agenda` {MIN_AGENDA_STOPS} to {MAX_AGENDA_STOPS} stops, each a label of a few words "
                       "and the ids of the body scenes it covers, in order")
        return
    _check_agenda_stops(report=report, stops=stops, items=items)


def _check_introduction(report: ValidationReport,
                        outline: dict) -> None:
    """An outline with an intro scene plans how the video opens: a question to the viewer, the everyday situation and
    what the video will show. Without the plan, a video opened on one sentence and went straight into explaining."""

    report.mark_ran("OUTLINE_INTRO")
    if not any(item.get("role") == "intro" for item in outline["items"]):
        return
    plan = outline.get("introduction") or {}
    missing = [part for part in INTRO_PARTS if not str(plan.get(part) or "").strip()]
    if missing:
        report.add("OUTLINE_INTRO", f"the introduction plan lacks {', '.join(missing)}",
                   fix="give `introduction` a question to the viewer about something from their life, the everyday "
                       "situation where they meet it, the field and the thing by their real names (`topic`), and one "
                       "compact sentence of what this video will show", is_soft=True)
    elif not str(plan["question"]).strip().endswith("?"):
        report.add("OUTLINE_INTRO", f"the introduction's question is not a question: {plan['question'][:60]!r}",
                   fix="ask the viewer something, ending in ?: \"Have you ever wondered how ...?\"", is_soft=True)


def validate_outline_attempt(paths,
                             run_input: dict,
                             allowed_templates: list[str]) -> ValidationReport:
    """Judge one outline attempt: how the call ended first, then the file the program wrote from the answer."""

    report = chain_response_validator.validate_chain_response(
        call_log_service.build_call_log_path(paths, "enumerate"), output_contract.LOOP_ITEMS_FILE)
    if not report.ok:
        return report
    file_report = validate_outline_file(paths, run_input, allowed_templates)
    file_report.checks_run = report.checks_run + file_report.checks_run

    return file_report
