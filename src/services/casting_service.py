"""The casting agent: show it each character's and object's real picture, and keep only looks a viewer would name.

Two calls. After the director's plan (phase 4), the casting call: every cast member's look (a character's `stands_for`
as `photo:<words>`, a part's `icon`) is turned into its picture, and the agent says per member `keep` or `recast` with a
new look; each new look is turned into its picture and shown again, and the agent keeps or drops it. The chosen look is
written into the plan's cast. Before a moving scene or a title over a photo renders (phase 5), the object check: each
object's picture (or the title's photo) with its name and the words spoken while it is on screen; a `recast` refuses
the scene as `CAST_REFUSED`. A picture kept once is not asked about again in the run, in any scene.

A call that gives no answer judges nothing: the plan and the scene go on as they were.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from models import output_contract
from models.attempt_request import AttemptRequest
from models.run_context import RunContext
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import call_log_service
from services import chain_dispatch_service
from services import image_generation_service
from services import look_still_service
from services import phase_file_service
from services import picture_prompt_service
from services import picture_source_service
from services import run_input_service
from utils import json_store_utils
from validators import scene_validator

CASTING_ROLE = "casting"                                      # the role whose model judges the looks
CASTING_KIND = "casting"                                      # its message builder and answer schema
CASTING_RECORD_VERSION = 1
MOTION_TEMPLATE = "motion"                                    # a template whose objects are checked in phase 5
TITLE_TEMPLATE = "title"                                      # its photo behind the title is checked too
HOST_PREFIX = "host:"                                         # `host:ada`: a character the `hosts` page draws itself
UNNAMED_OBJECT = "a thing the scene shows without a name (judge it from the words spoken while it is on screen)"
JUDGED_FILE = "casting-judged.json"                          # per scene, in the run: each object and look judged
# in the run's `work/`: every picture a scene's casting kept, so a later scene never asks about it again (the sea kept
# in one scene was asked about again three scenes later)
KEPT_FILE = "casting-kept.json"

__all__ = ["MOTION_TEMPLATE", "TITLE_TEMPLATE", "build_cast_entries", "choose_cast_looks", "check_scene_objects",
           "build_scene_entries", "build_title_entries"]


def _build_judged_key(entry: dict) -> str:
    """One judged picture: the object and the file its look made (two looks that make one file, `object:server rack`
    and `make:server rack`, are one picture)."""

    return f"{entry['id']} {entry.get('file') or entry['look']}"


def _read_judged(judged_path: Path) -> tuple[set[str], dict[str, str]]:
    """The pictures a scene's casting judged, and of those the ones it refused with the critique, each by
    `_build_judged_key`; a file written before refusals were kept is a plain list."""

    if not judged_path.is_file():
        return set(), {}
    stored = json_store_utils.read_json(judged_path)
    if isinstance(stored, list):
        return set(stored), {}

    return set(stored.get("judged", [])), dict(stored.get("refused", {}))


def _read_kept_looks(output_root: Path) -> set[str]:
    """The looks phase 4's casting kept for the cast: a scene's object check does not judge them again."""

    casting_path = output_root / output_contract.CASTING_FILE
    if not casting_path.is_file():
        return set()

    return {str(row.get("final_look")) for row in json_store_utils.read_json(casting_path).get("members", [])
            if row.get("final_look")}


def build_cast_entries(cast: list[dict],
                       characters: list[dict]) -> list[dict]:
    """Give me one entry per cast member that has a look to judge: a character's photo, a part's icon, or for a part
    with no icon the libraries' picture of its name."""

    character_ids = {str(character.get("id")) for character in characters}
    face_character_ids = {str(character.get("id")) for character in characters if character.get("face")}
    entries = []
    for member in cast:
        if member["id"] in face_character_ids:
            continue                                          # its talking face is its look: no picture to judge
        if member["id"] in character_ids:
            # a look the director already named as a picture (`object:laptop`) is judged as it is; plain words are
            # searched as a photo. Every character searched as a photo failed or came back as the wrong person
            stands_for = str(member["stands_for"]).strip()
            # one of the video's own hosts (`host:ada`) is drawn by the `hosts` page itself: there is no photo to judge
            if stands_for.startswith(HOST_PREFIX):
                continue
            look = stands_for if picture_source_service.is_picture_name(stands_for) else (
                picture_source_service.PHOTO_PREFIX + stands_for)
            # the owner's own picture is what the owner asked for: nobody judges it
            if look.startswith(picture_source_service.RESOURCE_PREFIX):
                continue
        elif str(member.get("stands_for") or "").strip().startswith(picture_source_service.RESOURCE_PREFIX):
            # the owner's own picture is what the owner asked for, also when the director gave the member an icon too:
            # checked after the icon, a request's banknote and coins were cast as `icon:cash-banknote` and `object:coin`
            continue
        elif member.get("icon"):
            look = picture_source_service.ICON_PREFIX + str(member["icon"])
        elif picture_source_service.is_picture_name(str(member.get("stands_for") or "").strip()):
            # a part the director already gave a picture (`object:man office worker`) is judged as it is: wrapped in
            # `object:`, its words found an emoji welder cut at the shoulders
            look = str(member["stands_for"]).strip()
        else:
            # a part with no icon was never cast, and drawn as a bare box: the chocolate video's cargo ship and cocoa
            # farm. Its name, or what it stands for, is looked up in the 3D and made libraries; nothing found, no look
            words = next((str(text) for text in (member.get("label"), member.get("stands_for"))
                          if text and picture_source_service.find_object_path(str(text))), None)
            if words is None:
                continue
            look = picture_source_service.OBJECT_PREFIX + words
        entries.append({"id": member["id"], "stands_for": member["stands_for"], "label": member["label"],
                        "look": look})

    return entries


def _make_stills(entries: list[dict],
                 still_dir: Path,
                 language: str) -> tuple[list[dict], dict[str, str]]:
    """Give me the entries whose look became a picture, each with its `still`, and for the others why it did not; a
    drawn screen prints its own words in the video's `language`."""

    shown, failed_dict = [], {}
    for entry in entries:
        report = ValidationReport(subject=entry["id"])
        path = picture_source_service.resolve_look(source=entry["look"], report=report, credit_list=[],
                                                   language=language)
        if path is None:
            failed_dict[entry["id"]] = report.render_summary()
            continue
        still = look_still_service.build_look_still(Path(path), still_dir / f"{entry['id']}-{len(shown) + 1}.png")
        shown.append({**entry, "still": str(still)})

    return shown, failed_dict


def _call_casting_agent(ctx: RunContext,
                        inputs: dict,
                        phase: str,
                        slug: str | None,
                        attempt: int) -> dict[str, dict] | None:
    """One casting call; give me its decisions by id, or None when it gave no answer."""

    request = AttemptRequest(job_kind=CASTING_KIND, attempt=attempt, repository=ctx.repository, module=ctx.module,
                             paths=ctx.paths, ignore=ctx.ignore, inputs=inputs)
    result = chain_dispatch_service.invoke_chain(ctx.model, CASTING_ROLE, CASTING_KIND,
                                                 chain_dispatch_service.build_messages(request))
    where = {"phase": phase, "slug": slug, "attempt": attempt, "kind": CASTING_KIND}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      casting   no answer ({reason}); looks kept as they are")
        return None
    shown_ids = {entry["id"] for entry in inputs["entries"]}

    return {look["id"]: look for look in result.parsed["looks"] if look["id"] in shown_ids}


def _apply_look(member: dict,
                row: dict) -> None:
    """Write the chosen look on the cast member, and, when an icon was judged or chosen, the icon a diagram draws above
    its label: the chosen icon, or none when the judged icon was recast into something else."""

    final_look = row["final_look"]
    member["look"] = final_look
    icon_prefix = picture_source_service.ICON_PREFIX
    if final_look.startswith(icon_prefix):
        member["icon"] = final_look[len(icon_prefix):]
    elif row["look"].startswith(icon_prefix):
        member["icon"] = ""


def _decide_final_looks(entries: list[dict],
                        first_dict: dict[str, dict],
                        second_dict: dict[str, dict],
                        failed_dict: dict[str, str],
                        is_second_answered: bool = True) -> list[dict]:
    """Give me one row per judged member: the first decision, the second look's decision, and the look it keeps. When
    the second look's call gave no answer, a recast whose new picture was made judges nothing: the member keeps its look."""

    rows = []
    for entry in entries:
        first = first_dict.get(entry["id"])
        if first is None:
            continue
        row = {"id": entry["id"], "stands_for": entry["stands_for"], "look": entry["look"],
               "decision": first["decision"], "critique": first["critique"], "new_look": first.get("new_look", ""),
               "second": None, "final_look": entry["look"]}
        if first["decision"] == "recast":
            new_look = str(first.get("new_look") or "").strip()
            second = second_dict.get(entry["id"])
            if new_look and second is not None:
                row["second"] = {"decision": second["decision"], "critique": second["critique"]}
                row["final_look"] = new_look if second["decision"] == "keep" else ""
            elif new_look and entry["id"] in failed_dict:
                row["second"] = {"decision": "unmade", "critique": failed_dict[entry["id"]]}
                row["final_look"] = ""
            elif new_look and not is_second_answered:
                row["final_look"] = entry["look"]             # the second call gave no answer: the member goes on as it was
            else:
                row["final_look"] = ""                        # recast with no new look: shown by its name alone
        rows.append(row)

    return rows


def _choose_cast_looks(ctx: RunContext) -> dict | None:
    """The body of `choose_cast_looks`, run while the cast's picture describer is set."""

    # 1. the cast members with a look, each turned into the picture a viewer would see
    direction = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["direct"])
    script = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    timing = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"])
    still_dir = ctx.paths.output_root / output_contract.CASTING_DIR_NAME
    entries = build_cast_entries(direction["cast"], script.get("characters") or [])
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    language = run_input.get("language") or "en"
    shown, unmade_dict = _make_stills(entries=entries, still_dir=still_dir / "first", language=language)
    if not shown:
        return None
    common = {"video_title": outline["title"],
              "objects": picture_source_service.build_object_menu([f"{entry['label']} {entry['stands_for']}"
                                                                   for entry in shown]),
              "output_kind": run_input["outputKind"]}

    # 2. the first look: keep or recast each, with a new look for a recast
    ctx.log.info(f"  casting: judging {len(shown)} look(s)")
    first_dict = _call_casting_agent(ctx, {**common, "entries": shown}, "direct", None, 1)
    if first_dict is None:
        return None

    # 3. the second look: each new look made into its picture and shown again, to keep or drop
    recast = [{"id": entry["id"], "stands_for": entry["stands_for"], "label": entry["label"],
               # the model writes "no new look" as `""` too, the quote marks themselves
               "look": str(first_dict[entry["id"]].get("new_look") or "").strip().strip("\"'").strip(),
               "earlier_look": entry["look"],
               "critique": first_dict[entry["id"]]["critique"]}
              for entry in shown if first_dict.get(entry["id"], {}).get("decision") == "recast"]
    recast = [entry for entry in recast if entry["look"]]
    second_shown, failed_dict = _make_stills(entries=recast, still_dir=still_dir / "second", language=language)
    second_dict = {}
    is_second_answered = True
    if second_shown:
        second_inputs = {**common, "entries": second_shown, "is_second_look": True}
        second_answer = _call_casting_agent(ctx, second_inputs, "direct", None, 2)
        is_second_answered = second_answer is not None
        second_dict = second_answer or {}

    # 4. the chosen looks written into the plan's cast, and the record beside it
    rows = _decide_final_looks(shown, first_dict, second_dict, failed_dict, is_second_answered)
    row_dict = {row["id"]: row for row in rows}
    for member in direction["cast"]:
        if member["id"] in row_dict:
            _apply_look(member, row_dict[member["id"]])
    phase_file_service.write_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["direct"], direction)
    record = {"schemaVersion": CASTING_RECORD_VERSION, "members": rows,
              "unmade": [{"id": member_id, "detail": detail} for member_id, detail in unmade_dict.items()]}
    json_store_utils.write_json(ctx.paths.output_root / output_contract.CASTING_FILE, record)
    # a recast whose new picture could not be made leaves the member with none: said here, it was silent before, and
    # a character went through a whole video as a name only
    for row in rows:
        if (row.get("second") or {}).get("decision") == "unmade":
            ctx.log.warning(f"  casting: `{row['id']}` was recast to `{row['new_look']}`, which could not be made "
                            f"({str(row['second']['critique'])[:160]}); it is shown by its name only")
    recast_count = sum(row["decision"] == "recast" for row in rows)
    ctx.log.info(f"  casting: {len(rows)} judged, {recast_count} recast, "
                 f"{sum(row['final_look'] != row['look'] for row in rows)} look(s) changed")

    return record


def choose_cast_looks(ctx: RunContext) -> dict | None:
    """Ask the casting agent about every cast member's look, write the chosen looks into the plan's cast, and give me
    the casting record; None when no member has a look or the agent gave no answer. A look the image model draws is
    first described in full by the picture writer and judged by the picture critic."""

    describer = picture_prompt_service.build_describer(ctx=ctx, scene_id=None)
    previous_describer = image_generation_service.set_picture_describer(describer)
    try:
        return _choose_cast_looks(ctx)
    finally:
        image_generation_service.set_picture_describer(previous_describer)


def build_scene_entries(web_data: dict,
                        resolved_data: dict,
                        animation_events: list[dict],
                        animations: list[dict]) -> list[dict]:
    """Give me one entry per object of a moving scene that a picture name draws: its look, its name, its file, and
    the words spoken in the animations whose events name it (every animation's when none does)."""

    file_dict = {str(item.get("id")): item.get("src") for item in resolved_data.get("objects", [])}
    text_dict = {int(animation["index"]): animation["text"] for animation in animations}
    entries = []
    for item in web_data.get("objects", []):
        source = str(item.get("src", ""))
        # a background is judged below, and the owner's own picture is never judged
        if not picture_source_service.is_picture_name(source) or source.startswith(
                (picture_source_service.SCENERY_PREFIX, picture_source_service.RESOURCE_PREFIX)):
            continue
        object_id = str(item.get("id"))
        animation_numbers = sorted({int(animation["animation"]) for animation in animation_events for event in animation.get("events", [])
                               if object_id in [str(target) for target in event.get("targets", [])]})
        words = [text_dict[number] for number in animation_numbers if number in text_dict] or list(text_dict.values())
        # an object with no name on screen is no thing called by its id (`liq1`): the judge goes by the words spoken
        entries.append({"id": object_id, "stands_for": _build_stands_for(label=item.get("label"), source=source),
                        "label": item.get("label"), "look": source, "file": file_dict.get(object_id), "words": words})
    # the photos behind the scene are judged too: a search for the salt works brought a steel sculpture, one for a
    # cargo airport a passenger jet, and nothing looked at them before the render
    resolved_sceneries = resolved_data.get("sceneries") or []
    for index, scenery in enumerate(web_data.get("sceneries") or []):
        source = str(scenery.get("src", ""))
        if source.startswith(picture_source_service.RESOURCE_PREFIX):
            continue
        words = [text_dict[int(scenery["animation"])]] if int(scenery.get("animation") or 0) in text_dict else []
        entries.append({"id": f"{scene_validator.BACKGROUND_ID_PREFIX}{scenery.get('animation')}",
                        "stands_for": "the place behind the scene: " + source.split(":", 1)[-1].strip(),
                        "label": "", "look": source,
                        "file": resolved_sceneries[index].get("src") if index < len(resolved_sceneries) else None,
                        "words": words or list(text_dict.values())})

    return entries


def _build_stands_for(label: object,
                      source: str) -> str:
    """Say what a moving scene's object stands for, for the judge: its name on screen; but a name that holds an amount
    ("€80", "Price: $10") names the thing in the picture's own words and leaves the amount to the label: told the
    picture stood for "€80", the judge refused a blank price tag four times for not showing the amount."""

    name = str(label or "").strip()
    if not name:
        return UNNAMED_OBJECT
    kind, _, thing = source.partition(":")
    thing = thing.strip()
    if thing and re.search(r"\d|[$€£¥%]", name):
        return f"{thing} (its label on screen reads \"{name}\", written by the program: the picture never shows it)"
    # a library or made picture is the designer's chosen symbol for the idea its name carries ("Trend" shown by a
    # pushpin, "Migration" by an arrow): told it "stands for Trend", the judge refused every such symbol as not the
    # standard one, and round 17's summary was blocked three times; it is told the thing and judges that
    if thing and kind in ("object", "make", "icon") and name.lower() != thing.lower():
        return f"{thing} (named \"{name}\" on screen: judge the {thing}, never whether it is the best symbol for the name)"

    return name


def build_title_entries(picture_query: str,
                        resolved_data: dict,
                        animations: list[dict]) -> list[dict]:
    """Give me the one entry of a title card's photo, the words of the whole title scene beside it; none when the card
    asks for no photo or none was found."""

    if not picture_query or not resolved_data.get("image"):
        return []

    # a title's photo was never looked at: "rain puddle" showed autumn leaves on wide water under the video's title
    return [{"id": scene_validator.TITLE_PHOTO_ID, "stands_for": "the photo behind the video's title: " + picture_query,
             "label": "", "look": picture_source_service.SCENERY_PREFIX + picture_query,
             "file": resolved_data["image"], "words": [animation["text"] for animation in animations]}]


def _read_kept(kept_path: Path) -> set[str]:
    """The pictures an earlier scene's casting kept in this run, by `_build_judged_key`."""

    if not kept_path.is_file():
        return set()

    return set(json_store_utils.read_json(kept_path).get("kept", []))


def _check_new_look(look: dict) -> dict:
    """A recast's suggested look, tried before the scene designer is told it: one that finds no picture
    (`photo:Halle saltworks museum`) refused the scene a second time, so it is dropped and the critique says why."""

    new_look = str(look.get("new_look") or "").strip()
    if look.get("decision") != "recast" or not picture_source_service.is_picture_name(new_look):
        return look
    if picture_source_service.resolve_look(source=new_look, report=ValidationReport(subject=look["id"]),
                                           credit_list=[]) is not None:
        return look

    return {**look, "new_look": "", "unmade_look": new_look}


def check_scene_objects(ctx: RunContext,
                        request: AttemptRequest,
                        spec: VisualSpec,
                        timeline: dict,
                        scene_dir: Path) -> dict | None:
    """Ask the casting agent about each object of one moving scene, or a title card's photo, its spec compiled into
    `timeline`, and write its answer where the scene check reads it; give me the answer, or None when no object has a
    picture or the agent gave no answer."""

    scene_timing = request.inputs["timing"]
    if spec.template == TITLE_TEMPLATE:
        entries = build_title_entries(picture_query=spec.title_card.picture_query if spec.title_card else "",
                                      resolved_data=timeline.get("data") or {},
                                      animations=scene_timing["animations"])
    else:
        animation_events = [animation.model_dump(by_alias=True) for animation in spec.animations]
        entries = build_scene_entries(spec.web_data or {}, timeline.get("data") or {}, animation_events,
                                      scene_timing["animations"])
    # each picture is judged once in a run: the new picture that replaces a refused one is judged too (it was drawn
    # unseen while casting stopped after a scene's first refusal), and a picture judged before is never asked again,
    # in this scene or, once kept, in any later one
    judged_path = ctx.run_dir / "work" / request.inputs["slug"] / JUDGED_FILE
    kept_path = ctx.run_dir / "work" / KEPT_FILE
    judged, refused_dict = _read_judged(judged_path)
    judged |= _read_kept(kept_path)
    # a character phase 4's casting kept was judged there, and is not asked about again in a scene
    kept_looks = _read_kept_looks(ctx.paths.output_root)
    pictured = [entry for entry in entries if entry["file"] and entry["look"] not in kept_looks]
    # a picture refused before for this object, under any look that makes its file, is refused again by name, with no
    # second call. A refusal holds for the object it was given for: an envelope refused as the "Page request" was kept
    # as the "Packet", and the packet's envelope was refused with the request's critique
    repeated = [{"id": entry["id"], "decision": "recast", "look": entry["look"], "label": entry.get("label") or "",
                 "critique": refused_dict[_build_judged_key(entry)], "new_look": "", "is_same_picture": True}
                for entry in pictured if _build_judged_key(entry) in refused_dict]
    shown = [{**entry, "still": str(look_still_service.build_look_still(
                 Path(entry["file"]), scene_dir / "casting" / f"{entry['id']}.png"))}
             for entry in pictured if _build_judged_key(entry) not in judged | set(refused_dict)]
    if not shown:
        if not repeated:
            return None
        answer = {"looks": repeated}
        json_store_utils.write_json(scene_dir / scene_validator.CASTING_FILE, answer)
        return answer
    inputs = {"slug": request.inputs["slug"], "video_title": request.inputs["video_title"],
              "entries": shown,
              "objects": picture_source_service.build_object_menu([f"{entry.get('label') or ''} {entry['stands_for']}"
                                                                   for entry in shown]),
              "output_kind": request.inputs["output_kind"]}
    decision_dict = _call_casting_agent(ctx, inputs, "work", request.inputs["slug"], request.attempt)
    if decision_dict is None:
        return None
    judged_path.parent.mkdir(parents=True, exist_ok=True)
    refused_dict.update({_build_judged_key(entry): str(decision_dict[entry["id"]].get("critique") or "")
                         for entry in shown if decision_dict.get(entry["id"], {}).get("decision") == "recast"})
    scene_judged = set(_read_judged(judged_path)[0])
    json_store_utils.write_json(judged_path, {
        "judged": sorted(scene_judged | {_build_judged_key(entry) for entry in shown if entry["id"] in decision_dict}),
        "refused": refused_dict})
    newly_kept = {_build_judged_key(entry) for entry in shown
                  if decision_dict.get(entry["id"], {}).get("decision") == "keep"}
    if newly_kept:
        json_store_utils.write_json(kept_path, {"kept": sorted(_read_kept(kept_path) | newly_kept)})
    looks = [_check_new_look({**decision_dict[entry["id"]], "look": entry["look"], "label": entry.get("label") or ""})
             for entry in shown if entry["id"] in decision_dict]
    answer = {"looks": looks + repeated}
    json_store_utils.write_json(scene_dir / scene_validator.CASTING_FILE, answer)

    return answer
