"""Turn a scene's visual spec and its measured animation times into the timeline the renderer plays, or say why it cannot."""

from __future__ import annotations

from pathlib import Path

import config
from models.event_check_state import EventCheckState
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import SpecEvent, VisualSpec
from services import host_voice_service
from services import mark_pointing_service
from services import photo_cutout_service
from services import photo_face_service
from services import picture_source_service
from services import svg_drawing_client_service
from services import template_data_service
from services import web_template_contract_service

COMMON_ACTIONS = {"show", "hide", "highlight", "cross_out", "focus", "reset_view", "caption"}  # every template takes these
TEMPLATE_ACTIONS = {"title": set(), "bullets": set(), "diagram": {"connect", "send", "set_value", "say"}, "sequence": {"send"},
                    "log": {"append", "move_pointer", "read"}, "equation": {"write", "transform", "box"},
                    "plot": {"plot", "trace"}, "picture": set(), "number": set(), "compare": set(),
                    "table": {"flag"}, "code": {"mark"}, "headline": set(), "bars": set(),
                    "timeline": set()}  # what each template adds to the common actions
TARGET_ACTIONS = {"show", "hide", "highlight", "cross_out", "focus", "connect", "write", "box", "plot", "set_value", "say",
                  "mark", "flag"}  # take a `targets` list
SCREEN_TRACKED_TEMPLATES = {"diagram", "log"}                 # templates whose events must act on what is on screen
SPOKEN_WORD_TEMPLATES = {"transcript_quote", "thread_quote", "book_quote", "card_quote", "gramophone_quote", "boardgame_quote", "medal_quote", "hands_quote", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote"}  # templates that write or underline each word as the voice says it
VOICE_MOVED_TEMPLATES = {"sound_bars", "sound_wave", "sound_quote"}  # templates whose picture moves with the narrator's voice
MAX_SAY_CHARS = 40                                          # a speech bubble holds two short lines
MAX_VALUE_CHARS = 12                                         # a value badge on a box's corner: a number and a word
MAX_CAPTION_CHARS = 60                                       # a caption is one line in the bottom strip
MAX_HEADER_CHARS = 48                                         # the scene heading fits the top-left corner
MAX_HEADER_LINE_CHARS = 60                                    # the smaller line under it fits the same corner
CUSTOM_ANIMATION_SHARE = 0.9                                  # a custom animation's board motions take 90% of the animation


def _check_known(report: ValidationReport,
                 animation: int,
                 action: str,
                 names: list[str],
                 known: set[str]) -> None:
    unknown = [name for name in names if name not in known]
    if unknown:
        report.add("EVENT_TARGET_UNKNOWN", f"animation {animation} `{action}` names {unknown}",
                   fix=f"use ids that exist: {sorted(known)[:30]}")


def _check_event(event: SpecEvent,
                 animation: int,
                 scope: EventCheckState,
                 report: ValidationReport) -> None:
    """Add a finding for each way this event names something that does not exist, or lacks a field its action needs."""

    template, ids, rows, x_range = scope.template, scope.ids, scope.rows, scope.x_range
    every_id = set().union(*ids.values()) if ids else set()
    action = event.action
    if action not in COMMON_ACTIONS | TEMPLATE_ACTIONS[template]:
        report.add("SPEC_SCHEMA", f"animation {animation}: `{action}` is not an action of template `{template}`",
                   fix=f"use one of {sorted(COMMON_ACTIONS | TEMPLATE_ACTIONS[template])}")
        return
    if action in TARGET_ACTIONS:
        if not event.targets:
            report.add("SPEC_SCHEMA", f"animation {animation}: `{action}` has no targets", fix="list the ids it applies to")
        known = ids.get("edge", set()) if action == "connect" else every_id
        known = ids.get("node", set()) if action in ("set_value", "say") else known
        _check_known(report, animation, action, event.targets, known)
        if action == "set_value" and (not event.label or len(event.label) > MAX_VALUE_CHARS):
            report.add("LABEL_TOO_LONG", f"animation {animation}: `set_value` needs a `label` of 1-{MAX_VALUE_CHARS} characters",
                       fix="give the value as a short text, such as `42` or `3 orders`")
        if action == "mark" and not event.text:
            report.add("SPEC_SCHEMA", f"animation {animation}: `mark` needs the `text` to box inside the line",
                       fix="give the piece of the line exactly as written, such as `i <= 3`")
        if action == "say" and (not event.text or len(event.text) > MAX_SAY_CHARS):
            report.add("LABEL_TOO_LONG", f"animation {animation}: `say` needs a `text` of 1-{MAX_SAY_CHARS} characters",
                       fix="give the bubble a few spoken words, such as `Where did my tokens go?`")
    elif action == "caption" and (not event.text or len(event.text) > MAX_CAPTION_CHARS):
        report.add("LABEL_TOO_LONG", f"animation {animation}: a caption needs `text` of 1-{MAX_CAPTION_CHARS} characters",
                   fix="shorten the caption to a few words")
    elif action == "send" and template == "diagram":
        _check_known(report, animation, action, [event.from_id or "", event.to or ""], ids["node"])
    elif action == "send":
        _check_known(report, animation, action, [event.message or ""], ids["message"])
    elif action == "transform":
        _check_known(report, animation, action, [event.from_id or "", event.to or ""], ids["step"])
    elif action == "append":
        _check_known(report, animation, action, [event.row or ""], ids["row"])
        if event.from_id:
            _check_known(report, animation, action, [event.from_id], ids["actor"])
        if event.label is not None and not event.label.strip():
            report.add("LABEL_EMPTY", f"animation {animation} `append` to `{event.row}` has an empty `label`",
                       fix=template_data_service.EMPTY_CELL_FIX)
        if event.row in rows:
            ids["cell"].add(f"{event.row}:{rows[event.row]}")
            rows[event.row] += 1
    elif action in ("move_pointer", "read"):
        names = [event.pointer or ""] if action == "move_pointer" else [event.to or ""]
        _check_known(report, animation, action, names, ids["pointer" if action == "move_pointer" else "actor"])
        row = event.row
        if action == "read":
            _check_known(report, animation, action, [row or ""], ids["row"])
        if event.index is None or (row in rows and not 0 <= event.index <= rows[row]):
            report.add("EVENT_TARGET_UNKNOWN", f"animation {animation}: `{action}` index {event.index} is outside the row",
                       fix="use an index of a cell that exists at that moment, counting from 0")
    elif action == "trace":
        _check_known(report, animation, action, [event.function or ""], ids["function"])
        values = [event.x_from, event.x_to]
        if None in values or not all(x_range[0] <= value <= x_range[1] for value in values):
            report.add("PLOT_RANGE", f"animation {animation}: trace from {event.x_from} to {event.x_to}",
                       fix=f"both ends inside x_range {x_range[:2]}")


def _find_and_mark_hidden(names: list[str],
                          scope: EventCheckState) -> list[str]:
    """Give me the names not on screen yet, and count them, with what showing them shows, as on screen from now."""

    hidden = [name for name in dict.fromkeys(names) if name and name not in scope.on_screen]
    for name in hidden:
        scope.on_screen.update([name, *scope.members.get(name, [])])

    return hidden


def _track_screen(event: SpecEvent,
                  scope: EventCheckState) -> list[str]:
    """Give me what must be shown just before this event because the event needs it on screen, and record what the
    event itself puts on or takes off screen. A model that forgot a `show` gets it from code, not from a paid retry."""

    action = event.action
    needed: list[str] = []
    if action == "connect":
        needed = [end for target in event.targets for end in target.split("->")]
    elif action in ("highlight", "cross_out", "focus", "set_value", "say"):
        needed = list(event.targets)
    elif action in ("send", "read"):
        needed = [event.from_id or "", event.to or ""] if action == "send" else [event.row or "", event.to or ""]
    elif action == "append":
        needed = [event.row or "", event.from_id or ""]
    elif action == "move_pointer":
        # a pointer not yet shown moves into view under its row, so the row is what must be on screen
        row = event.row or scope.pointer_rows.get(event.pointer or "", "")
        needed = [row]
        scope.pointer_rows[event.pointer or ""] = row
    shown_first = _find_and_mark_hidden(names=needed, scope=scope)
    if action in ("show", "connect"):
        for target in event.targets:
            scope.on_screen.update([target, *scope.members.get(target, [])])
    elif action == "hide":
        for target in event.targets:
            scope.on_screen.difference_update([target, *scope.members.get(target, [])])
    elif action == "append" and event.row in scope.rows:
        scope.on_screen.add(f"{event.row}:{scope.rows[event.row] - 1}")
    elif action == "move_pointer":
        scope.on_screen.add(event.pointer or "")

    return shown_first


def _find_members(template: str,
                  template_data: dict) -> dict[str, list[str]]:
    """Give me what showing each id shows too: a group's nodes and inner arrows, a log row's starting cells."""

    if template == "diagram":
        members = {}
        for group in template_data.get("groups", []):
            children = group.get("children", [])
            inner_edges = [edge["id"] for edge in template_data.get("edges", [])
                           if edge["from"] in children and edge["to"] in children]
            members[group["id"]] = children + inner_edges
        return members
    if template == "log":
        return {row["id"]: [f"{row['id']}:{index}" for index in range(len(row.get("cells", [])))]
                for row in template_data.get("rows", [])}

    return {}


def _check_event_times(by_animation: dict[int, list[SpecEvent]],
                       report: ValidationReport) -> None:
    """Refuse an event's `at` outside its animation, or earlier than the `at` of an event written before it."""

    for animation, events in sorted(by_animation.items()):
        latest_at = 0.0
        for position, event in enumerate(events, start=1):
            if event.at is None:
                continue
            if not 0.0 <= event.at < 1.0:
                report.add("EVENT_TIME", f"animation {animation}, event {position} (`{event.action}`): `at` {event.at} is "
                                         f"outside the animation", fix="give `at` from 0 (the animation's start) to below 1 (its "
                                                                  "end), such as 0.5 where its words come halfway")
            elif event.at < latest_at:
                report.add("EVENT_TIME", f"animation {animation}, event {position} (`{event.action}`): `at` {event.at} comes "
                                         f"before the `at` {latest_at} of an event written ahead of it",
                           fix="write the animation's events in the order they happen, each `at` no smaller than the one "
                               "before")
            latest_at = max(latest_at, event.at)


def _adapt_motion_events(scene_data: dict,
                         events: list[dict]) -> tuple[dict, list[dict]]:
    """Give me a motion scene's data and events with the diagram's actions read as the motion scene's own: `hide` is a
    `vanish` move, `say` a `say` move, `focus` a `highlight`, and `reset_view` is dropped (a motion scene has no camera).
    Designers wrote them in rounds 12 and 13 (`hide`, `focus`, `say`), and whole scenes were refused, one finding at a
    time, for each; what they meant is plain."""

    kept, moves = [], list(scene_data.get("moves") or [])
    for event in events:
        action = event.get("action")
        targets = [target for target in event.get("targets") or [] if target is not None]
        if action == "hide" and targets:
            moves += [{"object": target, "animation": event["animation"], "kind": "vanish", "start": event.get("at") or 0.0}
                      for target in targets]
        elif action == "say" and targets and event.get("text"):
            moves += [{"object": target, "animation": event["animation"], "kind": "say", "text": str(event["text"])[:28],
                       "start": event.get("at") or 0.0} for target in targets]
        elif action == "focus" and targets:
            kept.append({**event, "action": "highlight"})
        elif action in ("reset_view", "hide", "say", "focus"):
            continue
        else:
            kept.append(event)

    return ({**scene_data, "moves": moves} if moves != list(scene_data.get("moves") or []) else scene_data), kept


def _drop_missing_subtitle(by_animation: dict[int, list]) -> dict[int, list]:
    """Give me the events of a title card with no subtitle, minus the `subtitle` they show: the designer was told to show
    the title and the subtitle at the topic animation, and a card without one was refused for a target that is not there (round
    13's intro, four attempts)."""

    cleaned = {}
    for animation, events in by_animation.items():
        kept = []
        for event in events:
            targets = [target for target in event.targets if target != "subtitle"]
            if event.targets and not targets:
                continue
            kept.append(event.model_copy(update={"targets": targets}) if len(targets) != len(event.targets) else event)
        cleaned[animation] = kept

    return cleaned


def _find_chalkboard_shown_at_start(spec: VisualSpec) -> bool:
    """Whether a chalkboard shows something in its first frame: its title, or a thing of the board no action writes or
    draws (the board shows those from the start, as an earlier scene left them)."""

    if spec.header.strip():
        return True
    data = spec.web_data or {}
    board_ids = {str(item["id"]) for key in ("cells", "sentences", "drawings") for item in data.get(key, []) if "id" in item}
    board_ids |= {f"{arrow['from']}->{arrow['to']}" for arrow in data.get("arrows", []) if "from" in arrow and "to" in arrow}
    # a diagram's later step is written `<cell id>:2`: it writes the cell
    named_ids = {str(target).split(":")[0] if event.action == "write" else str(target)
                 for entry in spec.animations for event in entry.events if event.action in ("write", "arrow")
                 for target in event.targets}

    return bool(board_ids - named_ids)


def _check_animations(spec: VisualSpec,
                 animation_count: int,
                 report: ValidationReport) -> dict[int, list[SpecEvent]]:
    by_animation = {entry.animation: entry.events for entry in spec.animations}
    _check_event_times(by_animation=by_animation, report=report)
    # an animation with no entry is an animation with no events, which is allowed ("an animation that only holds the picture"): a motion
    # scene whose moves carry animations 2 and 3 was refused after a call of 11 minutes for leaving those two entries out
    extra = [index for index in by_animation if not 1 <= index <= animation_count]
    if extra:
        report.add("ANIMATION_MISSING", f"animation(s) {extra} do not exist", fix=f"the scene has animations 1..{animation_count}")
    # a title that opens on a generated picture shows that picture from the first animation: its title comes later
    is_opening_picture = spec.template == "title" and spec.title_card is not None and bool(spec.title_card.image_prompt)
    is_board_shown = spec.template == "chalkboard" and _find_chalkboard_shown_at_start(spec=spec)
    if spec.template != "custom" and not by_animation.get(1) and not is_opening_picture and not is_board_shown:
        report.add("ANIMATION_MISSING", "animation 1 shows nothing", fix="show the first objects in animation 1")

    return by_animation


def _set_log_capacity(log_data: dict,
                      rows: dict[str, int],
                      report: ValidationReport) -> None:
    """Give the renderer room for the most cells any row holds at its end, appended ones included."""

    longest = max(rows.values(), default=0)
    if longest > template_data_service.MAX_CELLS:
        report.add("TOO_MANY_ITEMS", f"a row ends with {longest} cells",
                   fix=f"keep each row to {template_data_service.MAX_CELLS} cells, appended cells included")
    log_data["capacity"] = max(1, longest)


def _check_plan(spec: VisualSpec,
                plan: ScenePlanRequest,
                ids: dict[str, set[str]],
                report: ValidationReport) -> None:
    """Refuse a spec that leaves out a part the director's shots put on screen: code cannot draw a part the spec lacks."""

    known_ids = set().union(*ids.values()) if ids else set()
    first_animation_dict: dict[str, int] = {}
    for animation, names in sorted(plan.on_screen_dict.items()):
        for name in names:
            if name not in known_ids:
                first_animation_dict.setdefault(name, animation)
    for name, animation in first_animation_dict.items():
        label = plan.cast_dict.get(name, {}).get("label", name)
        report.add("SHOT_CAST_MISSING", f"animation {animation}'s shot puts `{name}` ({label}) on screen, and the spec never "
                                        f"draws a `{name}`",
                   fix=f"add `{name}` to this `{spec.template}` scene with the id `{name}`; the program gives it the "
                       f"name {label!r}")


def _show_planned_cast(plan: ScenePlanRequest,
                       animation: int,
                       ids: dict[str, set[str]],
                       scope: EventCheckState) -> list[str]:
    """Give me the cast members this animation's shot puts on screen that the spec has not shown by the animation's end, and
    count them as on screen from now. A forgotten `show` of a planned part comes from code, not from a paid retry."""

    known_ids = set().union(*ids.values()) if ids else set()
    planned = [name for name in plan.on_screen_dict.get(animation, []) if name in known_ids]

    return _find_and_mark_hidden(names=planned, scope=scope)


def _copy_animation_timing(animation: dict,
                           template: str) -> dict:
    """Give me an animation's index, start and end for the page, marked when its words are the person's own recorded voice,
    with when its voice speaks and how many words it says for a template that writes them as they are spoken."""

    timing = {"index": animation["index"], "start": animation["start"], "end": animation["end"]}
    if template in SPOKEN_WORD_TEMPLATES and "speechStart" in animation:
        timing.update({"speechStart": animation["speechStart"], "speechEnd": animation["speechEnd"], "wordCount": animation["words"]})
    # a TV turns its volume down while that voice fades out after its words (screen_recording.html)
    if animation.get("isRecording"):
        timing["isRecording"] = True

    return timing


def _build_timeline(spec: VisualSpec,
                    scene: dict,
                    resolution: tuple[int, int],
                    fps: int,
                    template_data: dict,
                    events: list[dict]) -> dict:
    is_headline_shown = spec.template not in config.settings.render.no_headline_templates
    title, title_line = (spec.header, spec.header_line) if is_headline_shown else ("", "")

    return {"scene": scene["slug"], "template": spec.template, "title": title, "titleLine": title_line,
            "resolution": list(resolution), "fps": fps, "duration": scene["duration"],
            "animations": [_copy_animation_timing(animation=b, template=spec.template) for b in scene["animations"]],
            "data": template_data, "events": events}


def _compile_web_timeline(spec: VisualSpec,
                          scene: dict,
                          resolution: tuple[int, int],
                          fps: int,
                          by_animation: dict[int, list[SpecEvent]],
                          report: ValidationReport,
                          resource_dir: Path | None,
                          agenda_stop_list: tuple[str, ...],
                          run_dir: Path | None,
                          language: str) -> tuple[dict | None, ValidationReport]:
    """A web template's scene: its data and events go to the page as they are, once its contract accepts them.
    `resource_dir` holds the owner's pictures a `resource:` name draws; `agenda_stop_list` the planner's stop names,
    which an agenda scene draws whatever names its designer wrote; `run_dir` the run folder, where a `hosts` scene's
    animations' audio is measured for the speaking host's mouth; `language` the video's, for the words a drawn screen
    prints itself."""

    if spec.web_data is None:
        # round 13's flowchart scene was repaired one finding at a time: first `web_data`, then each `connect` event,
        # which belongs to the `diagram` template; the first finding now says both
        contract = web_template_contract_service.load_web_template_contracts().get(spec.template)
        actions = f" and write every animation's events with only this entry's actions ({', '.join(contract.actions)})" \
            if contract is not None else ""
        report.add("SPEC_SCHEMA", f"a `{spec.template}` scene needs `web_data`",
                   fix=f"give `web_data` in the shape the `{spec.template}` catalogue entry shows{actions}; a "
                       f"`diagram_source` and the actions `connect` and `say` belong to the `diagram` template, "
                       f"never to a web template")
        return None, report
    events = [{"animation": animation, **event.model_dump(by_alias=True, exclude_none=True)}
              for animation in sorted(by_animation) for event in by_animation[animation]]
    scene_data = spec.web_data
    if spec.template == "motion":
        scene_data, events = _adapt_motion_events(scene_data, events)
    if spec.template == config.AGENDA_TEMPLATE and agenda_stop_list:
        scene_data = {**spec.web_data, "stops": [{"label": label} for label in agenda_stop_list]}
    if report.ok:
        # a `screen_recording` mark that names its place in words gets its x, y, width and height from the pointing model
        # first; a scene already refused for another reason does not ask the model
        scene_data = mark_pointing_service.fill_marks_named_in_words(template=spec.template, scene_data=scene_data,
                                                                     resource_dir=resource_dir, report=report)
        if scene_data is None:
            return None, report
    web_template_contract_service.check_scene(template=spec.template, scene_data=scene_data, events=events,
                                              report=report, frame=resolution)
    if report.ok and spec.template == config.AGENDA_TEMPLATE:
        web_template_contract_service.check_agenda_stops(scene_data=scene_data, events=events, report=report)
    if report.ok and spec.template == "motion":
        web_template_contract_service.check_motion_frame(scene_data=spec.web_data, report=report, frame=resolution)
    if report.ok and spec.template == "layer_stack":
        web_template_contract_service.check_layer_stack_steps(scene_data=spec.web_data, events=events, report=report)
    if report.ok and spec.template == "face_tour":
        web_template_contract_service.check_face_tour(scene_data=spec.web_data, events=events, report=report)
    if report.ok and spec.template == "brush_photo":
        web_template_contract_service.check_brush_photo(scene_data=spec.web_data, events=events, animation_index_list=sorted(animation["index"] for animation in scene["animations"]),
                                                        report=report)
    if report.ok and spec.template == "spotlight_photo":
        web_template_contract_service.check_spotlight_photo(scene_data=spec.web_data, animation_index_list=sorted(animation["index"] for animation in scene["animations"]),
                                                            events=events, report=report)
    if report.ok and spec.template == "footage_mix":
        web_template_contract_service.check_footage_mix(scene_data=spec.web_data, events=events, report=report)
    if report.ok and spec.template == "scene_3d":
        web_template_contract_service.check_scene_3d_steps(scene_data=spec.web_data, report=report)
    if report.ok and spec.template == "hosts":
        speaker_dict = {animation["index"]: animation.get("speaker") or "narrator" for animation in scene["animations"]}
        web_template_contract_service.check_hosts_steps(scene_data=spec.web_data, events=events,
                                                        speaker_dict=speaker_dict, report=report)
    if not report.ok:
        return None, report
    picture_source_service.check_clip_places(scene_data=scene_data, template=spec.template, report=report)
    if not report.ok:
        return None, report
    # an object named by words (`photo:camel`) or by an icon becomes a file here: a worker has no files to give
    template_data = picture_source_service.resolve_picture_sources(scene_data=scene_data, report=report,
                                                                   resource_dir=resource_dir, language=language)
    if template_data is None:
        return None, report
    # where each photo's faces stand, so a camera never zooms in on a face that already fills the picture
    template_data = photo_face_service.add_photo_faces(template=spec.template, template_data=template_data)
    # the person who comes forward out of a photo is cut out of that photo here, once for each photo
    template_data = photo_cutout_service.add_person_cutout(template=spec.template, template_data=template_data)
    if spec.template == svg_drawing_client_service.TEMPLATE:
        # the picture becomes its drawing in named parts here, made by the model server once and kept
        used_id_set = {target for event in events for target in event.get("targets") or []}
        template_data = svg_drawing_client_service.build_drawing_data(template_data=template_data, report=report,
                                                                      used_id_set=used_id_set)
        if template_data is None:
            return None, report
    if spec.template == "hosts" or spec.template in VOICE_MOVED_TEMPLATES:
        # the speaking host's mouth, or the picture's columns, follow the voice: its loudness is measured here, once, so every seek reads it
        host_id_list = list(spec.web_data["cast"]) if spec.template == "hosts" else None
        voice_list = host_voice_service.build_voice_list(scene=scene,
                                                         host_id_list=host_id_list,
                                                         run_dir=run_dir)
        template_data = {**template_data, "voice": voice_list}

    return _build_timeline(spec=spec, scene=scene, resolution=resolution, fps=fps, template_data=template_data,
                           events=events), report


def compile_timeline(spec: VisualSpec,
                     scene: dict,
                     resolution: tuple[int, int],
                     fps: int,
                     plan: ScenePlanRequest | None = None) -> tuple[dict | None, ValidationReport]:
    """Give me the renderer's timeline for one scene and the report of every problem found on the way. `plan` is the
    director's plan for the scene; None when the scene has none (a run made before the director existed)."""

    report = ValidationReport(subject=scene["slug"])
    animation_count = len(scene["animations"])
    report.mark_ran("SPEC_SCHEMA")
    if plan is not None and spec.template != plan.template:
        report.add("SPEC_TEMPLATE", f"the spec draws this scene with `{spec.template}`; the director chose "
                                    f"`{plan.template}`", fix=f"draw this scene with the `{plan.template}` template")
        return None, report
    if len(spec.header) > MAX_HEADER_CHARS:
        report.add("LABEL_TOO_LONG", f"the header has {len(spec.header)} characters", fix=f"at most {MAX_HEADER_CHARS}")
    if len(spec.header_line) > MAX_HEADER_LINE_CHARS:
        report.add("LABEL_TOO_LONG", f"the line under the header has {len(spec.header_line)} characters",
                   fix=f"at most {MAX_HEADER_LINE_CHARS}")
    by_animation = _check_animations(spec, animation_count, report)
    if spec.template == "title" and spec.title_card is not None and not spec.title_card.subtitle:
        by_animation = _drop_missing_subtitle(by_animation)
    if spec.template in config.WEB_TEMPLATE_NAMES:
        resource_dir = plan.resource_dir if plan is not None else None
        agenda_stop_list = plan.agenda_stop_list if plan is not None else ()
        run_dir = plan.run_dir if plan is not None else None
        language = plan.language if plan is not None else "en"
        return _compile_web_timeline(spec=spec, scene=scene, resolution=resolution, fps=fps, by_animation=by_animation,
                                     report=report, resource_dir=resource_dir, agenda_stop_list=agenda_stop_list,
                                     run_dir=run_dir, language=language)
    cast_dict = plan.cast_dict if plan is not None else {}
    built = template_data_service.build_template_data(spec, animation_count, report, cast_dict, resolution)
    if built is None or not report.ok:
        return None, report
    data, ids = built
    if plan is not None:
        _check_plan(spec=spec, plan=plan, ids=ids, report=report)
        if not report.ok:
            return None, report
    events = []
    if spec.template == "custom":
        for animation in scene["animations"]:
            seconds = max(0.3, (animation["end"] - animation["start"]) * CUSTOM_ANIMATION_SHARE)
            events.append({"animation": animation["index"], "action": "custom_animation", "index": animation["index"], "seconds": seconds})
    else:
        rows = {row["id"]: len(row.get("cells", [])) for row in data.get("rows", [])}
        members = _find_members(template=spec.template, template_data=data)
        pointer_rows = {pointer["id"]: pointer["row"] for pointer in data.get("pointers", [])}
        scope = EventCheckState(template=spec.template, ids=ids, rows=rows, x_range=data.get("axes", {}).get("x_range"),
                                members=members, pointer_rows=pointer_rows)
        is_screen_tracked = spec.template in SCREEN_TRACKED_TEMPLATES
        for animation in range(1, animation_count + 1):
            animation_start = len(events)
            for event in by_animation.get(animation, []):
                _check_event(event, animation, scope, report)
                shown_first = _track_screen(event=event, scope=scope) if is_screen_tracked else []
                # an added show starts with the event that needs it, never a turn of its own before it
                if shown_first:
                    events.append({"animation": animation, "action": "show", "targets": shown_first, "joins_next": True})
                events.append({"animation": animation, **event.model_dump(by_alias=True, exclude_none=True)})
            planned_first = _show_planned_cast(plan, animation, ids, scope) if plan and is_screen_tracked else []
            if planned_first:
                events.insert(animation_start, {"animation": animation, "action": "show", "targets": planned_first, "joins_next": True})
        if spec.template == "log":
            _set_log_capacity(log_data=data, rows=rows, report=report)
    if not report.ok:
        return None, report
    timeline = _build_timeline(spec=spec, scene=scene, resolution=resolution, fps=fps, template_data=data,
                               events=events)

    return timeline, report
