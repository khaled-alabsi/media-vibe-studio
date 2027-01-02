"""The assembly phase: join every scene's clip, lay the narration under it frame-exact, add subtitles, judge the MP4.
A run of one scene (an image or an animation) exports that scene's picture or clip instead, with no join.

A scene blocked in the scene phase is shown as a plain text card of its narration, so the video still plays; the report and
one console line name it. Before the join, the final critic looks at every cut; every scene with a major issue is
sent back with all its issues, the critic looks again after the repairs, for up to three rounds, and a refused repair
keeps the picture the scene phase accepted.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

from langchain_core.runnables import RunnableConfig

import config as app_config
from graph.graph_state import RunState
from graph.nodes import work_one_node
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models import output_kind
from models import presenter_stage
from models import video_format
from models.assembly_settings import AssemblySettings
from models.pipeline_errors import MissingPhaseInput
from models.timing_handles import TimingHandles
from run_state.run_context import RunContext
from services import agenda_return_service
from services import avatar_look_service
from services import chalkboard_lesson_service
from services import character_face_service
from services import listening_clip_service
from services import media_probe_service
from services import opening_face_service
from services import performance_log_service
from services import phase_file_service
from services import presenter_place_service
from services import presenter_service
from services import record_file_service
from services import run_input_service
from services import run_resume_service
from services import subtitle_image_service
from services import video_assembly_service
from services import video_format_service
from steps import final_review_service
from steps import scene_build_service
from steps import single_scene_export_service
from steps import validation_service
from utils import display_path_utils
from utils import folder_copy_utils
from utils import spoken_word_match_utils

if str(app_config.PLAYBOOK_ROOT / "renderer") not in sys.path:
    sys.path.append(str(app_config.PLAYBOOK_ROOT / "renderer"))  # the renderer's own placing of each event's start second
import event_timing  # noqa: E402

PHASE = "finalize"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]
# Which validator judges the file this phase writes. NOT the phase: see `steps/validation_service.py`.
FINALIZE_KIND = "finalize"
CUT_ISSUE_CODE = "CUT_ISSUE"                                  # the finding a scene sent back by the final review carries
CUT_ASIDE_DIR_NAME = "sent-back"                              # inside the assembly's working folder: the accepted scene
CUT_SCENE_DIR_NAME = "scene"                                  # its folder, copied aside before the repair
# the constitution's rule 9: three rounds of a fresh critic and fixes; the last round only records what is left
FINAL_REVIEW_ROUNDS = 3
REPAIR_ATTEMPTS_PER_ROUND = 2                                 # tries a scene sent back gets in one round
PRESENTER_DIR_NAME = "presenter"                              # inside the assembly's working folder: the presenter's clips
INCOMPLETE_STATUS = "incomplete"                              # the video was made without a part the request named
PHASE_ACTIONS = {output_kind.VIDEO: "assembling the video",   # what the phase's first line says it does, by kind
                 output_kind.SILENT: "assembling the video without a voice",
                 output_kind.ANIMATION: "exporting the animation",
                 output_kind.IMAGE: "exporting the picture"}
# the tools that write a scene's spoken words on the picture themselves, so no subtitles are burned over them; the owner,
# of a quote left to the subtitles: "Ah you showing it as subtitles. That is too stupid"
WORD_WRITING_TEMPLATES = frozenset({"transcript_quote", "thread_quote", "book_quote", "book_pages", "card_quote", "gramophone_quote", "boardgame_quote", "medal_quote", "hands_quote", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote"})
QUOTE_ACTION = "quote"                                        # the event that writes one spoken line on a picture (`film_reel`)
ROLL_ACTION = "roll"                                          # the event that brings a film strip's next photo, which takes the quote away


def _end_phase(ctx: RunContext,
               state: RunState,
               status: str,
               handles: TimingHandles) -> dict:
    """Record the phase's outcome in the store and its time in `performance.jsonl`, and return the state update."""

    ctx.store.set_phase(PHASE, status)
    performance_log_service.record_phase(ctx, PHASE, status, handles)

    return {"phases": {**state.get("phases", {}), PHASE: status}}


def _collect_clips(ctx: RunContext,
                   timing: dict) -> list[dict]:
    """Each scene's clip in narration order: the render the scene phase accepted; for a blocked scene, the drawing its
    last attempt rendered, refused for a detail; a text card only when the scene was never drawn. The owner allows no
    scene of words only, and a round's video once showed four text cards where three scenes had been drawn."""

    # the scene phase's file says which scenes were accepted, never the run store: a run of the assembly alone starts empty
    accepted_slugs = set(run_resume_service.list_written_slugs(ctx.paths))
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    title_dict = {item["slug"]: item["title"] for item in outline["items"]}
    clips = []
    for scene in timing["scenes"]:
        slug = scene["slug"]
        clip = scene_build_service.build_scene_dir(ctx, slug) / "video.mp4"
        if slug in accepted_slugs and clip.is_file():
            clips.append({"slug": slug, "path": str(clip), "isFallback": False})
            continue
        if clip.is_file():
            ctx.log.warning(f"  {slug}: blocked; its last drawing is shown, refused for a detail")
            clips.append({"slug": slug, "path": str(clip), "isFallback": False, "isRefusedDrawing": True})
            continue
        header = title_dict[slug]
        ctx.log.warning(f"  {slug}: no accepted picture, shown as a text card of its narration")
        clips.append({"slug": slug, "path": str(scene_build_service.render_fallback_card(ctx.paths.output_root, scene,
                                                                                         header)),
                      "isFallback": True})

    return clips


def find_scenes_to_repair(review: dict | None,
                          clips: list[dict]) -> dict[str, list[dict]]:
    """Give me every drawn scene the critic found a major issue in, with all the issues it named for that scene, minor
    ones too, in the critic's order. A text card or a blocked scene has no accepted picture to repair."""

    # a blocked scene's drawing is redone with `run --item`, never repaired here
    accepted_slugs = {clip["slug"] for clip in clips if not clip["isFallback"] and not clip.get("isRefusedDrawing")}
    issue_list = (review or {}).get("issues", [])
    major_slugs = {issue["scene_to_redo"] for issue in issue_list if issue["severity"] == "major"} & accepted_slugs
    scenes_to_repair: dict[str, list[dict]] = {}
    for issue in issue_list:
        if issue["scene_to_redo"] in major_slugs:
            scenes_to_repair.setdefault(issue["scene_to_redo"], []).append(issue)

    return scenes_to_repair


def _find_major_issue(review: dict | None,
                      clips: list[dict]) -> dict | None:
    """The first major issue whose scene was accepted, or None."""

    scenes_to_repair = find_scenes_to_repair(review, clips)

    return next((issue for issue_list in scenes_to_repair.values() for issue in issue_list
                 if issue["severity"] == "major"), None)


def _send_scene_back(ctx: RunContext,
                     slug: str,
                     issue_list: list[dict],
                     aside_dir: Path) -> bool:
    """Repair the scene the critic named, with every issue it found there as the reasons. The accepted scene is copied
    aside first and put back when the repair is refused, so the video never loses a picture it had."""

    scene_dir = scene_build_service.build_scene_dir(ctx, slug)
    record_path = record_file_service.build_record_path(ctx.paths, slug)
    shutil.rmtree(aside_dir, ignore_errors=True)
    folder_copy_utils.copy_folder(source=scene_dir, target=aside_dir / CUT_SCENE_DIR_NAME)
    shutil.copyfile(record_path, aside_dir / record_path.name)
    finding_list = [{"code": CUT_ISSUE_CODE, "detail": f"the final review ({issue['severity']}): {issue['detail']}",
                     "fix": issue["fix"]} for issue in issue_list]
    for issue in issue_list:
        ctx.log.info(f"  {slug}: sent back by the final review ({issue['severity']}): {issue['detail']}")
    used = ctx.store.count_attempts_this_life(work_one_node.PHASE, slug)
    job = work_one_node.build_scene_job(ctx, slug)
    job.first_findings = finding_list
    outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=slug, label=slug,
                                                               max_attempts=used + REPAIR_ATTEMPTS_PER_ROUND)
    item = ctx.store.get_item(slug)
    ctx.store.set_item_status(slug, "written", attempts=outcome.attempts if outcome.is_accepted else item.get("attempts"),
                              sentBackByFinalReview=True)
    if outcome.is_accepted:
        work_one_node.rebuild_phase_file(ctx)
        return True
    shutil.rmtree(scene_dir)
    folder_copy_utils.copy_folder(source=aside_dir / CUT_SCENE_DIR_NAME, target=scene_dir)
    shutil.copyfile(aside_dir / record_path.name, record_path)
    ctx.log.warning(f"  {slug}: the repair was refused; the accepted picture is kept")

    return False


def _review_and_repair(ctx: RunContext,
                       clips: list[dict],
                       timing: dict) -> None:
    """Show the final critic every cut; every scene with a major issue is sent back with all its issues, and the
    critic is asked again after the repairs, for up to FINAL_REVIEW_ROUNDS rounds. Returns the clips as they stand."""

    work_dir = ctx.paths.output_root / video_assembly_service.WORK_DIR_NAME
    for round_number in range(1, FINAL_REVIEW_ROUNDS + 1):
        review = final_review_service.review_cuts(ctx=ctx, clips=clips, timing=timing, work_dir=work_dir)
        scenes_to_repair = find_scenes_to_repair(review, clips)
        if not scenes_to_repair:
            return clips
        if round_number == FINAL_REVIEW_ROUNDS:
            ctx.log.info(f"  final review: round {round_number} of {FINAL_REVIEW_ROUNDS} still found major issues in "
                         f"{len(scenes_to_repair)} scene(s); they are recorded")
            return clips
        ctx.log.info(f"  final review round {round_number}: {len(scenes_to_repair)} scene(s) sent back")
        for slug, issue_list in scenes_to_repair.items():
            _send_scene_back(ctx, slug, issue_list, work_dir / CUT_ASIDE_DIR_NAME)
        clips = _collect_clips(ctx, timing)

    return clips


def _read_timeline(clip: dict) -> dict:
    """Give me the timeline a scene clip was drawn from, which lies beside it; {} when it has none."""

    timeline_file = Path(clip["path"]).parent / "timeline.json"

    return json.loads(timeline_file.read_text(encoding="utf-8")) if timeline_file.is_file() else {}


def _read_template(clip: dict) -> str:
    """Give me the template a scene clip was drawn with, from the timeline beside it; "" when it has none."""

    return _read_timeline(clip=clip).get("template") or ""


def _strip_marks(text: str) -> str:
    """Give me a text's words alone, in one spelling, so a quotation mark, a full stop or an Arabic vowel mark makes no
    difference."""

    return " ".join(re.findall(r"[\w']+", spoken_word_match_utils.build_folded_text(text)))


def find_written_animations(clip: dict,
                            timing: dict) -> list[int]:
    """Give me the numbers of a scene's spoken lines whose words a quote on its picture writes, word for word, also when the
    quote came in one line earlier and still stands."""

    timeline = _read_timeline(clip=clip)
    event_list = timeline.get("events", [])
    photo_list = (timeline.get("data") or {}).get("photos") or []
    # a quote goes when the next photo comes, or the next quote takes its place
    changed_index_set = {event["animation"] for event in event_list if event.get("action") in (QUOTE_ACTION, ROLL_ACTION)}
    changed_index_set |= {photo["from_animation"] for photo in photo_list if isinstance(photo, dict) and "from_animation" in photo}
    written_text_dict: dict[int, list[str]] = {}
    for event in event_list:
        if event.get("action") == QUOTE_ACTION and event.get("text"):
            written_text = _strip_marks(text=event["text"])
            written_text_dict.setdefault(event["animation"], []).append(written_text)
            if event["animation"] + 1 not in changed_index_set:
                written_text_dict.setdefault(event["animation"] + 1, []).append(written_text)
    animation_list = next((scene["animations"] for scene in timing["scenes"] if scene["slug"] == clip["slug"]), [])

    return [animation["index"] for animation in animation_list
            if _strip_marks(text=animation.get("text", "")) in written_text_dict.get(animation["index"], [])]


def find_quote_starts(clip: dict,
                      timing: dict,
                      written_index_list: list[int]) -> dict[int, float]:
    """Give me, by the number of each spoken line in which the next line's quote comes in already, the second of the scene it
    comes in; `written_index_list` holds the lines a quote writes."""

    animation_list = next((scene["animations"] for scene in timing["scenes"] if scene["slug"] == clip["slug"]), [])
    index_set = {animation["index"] for animation in animation_list}
    event_list = [event for event in _read_timeline(clip=clip).get("events", []) if event.get("animation") in index_set]
    early_index_set = {event["animation"] for event in event_list
                       if event.get("action") == QUOTE_ACTION and event["animation"] not in written_index_list
                       and event["animation"] + 1 in written_index_list}
    if not early_index_set:
        return {}
    placed = event_timing.place_event_starts(timeline={"animations": animation_list, "events": event_list})

    return {event["animation"]: event["start"] for event in placed["events"]
            if event["action"] == QUOTE_ACTION and event["animation"] in early_index_set}


def _read_presenter_stage(run_input: dict) -> str:
    """Give me the version this run makes of its talking faces: `draft` (each is its still portrait) or `final`
    (animated). A run input that names none is a final one."""

    return run_input.get("presenterStage", presenter_stage.FINAL)


def _was_draft_assembled(ctx: RunContext) -> bool:
    """Was the video this run folder holds assembled as a draft? The report phase 6 wrote last says so."""

    try:
        report = phase_file_service.read_phase_file(ctx.paths, PHASE_NUMBER)
    except MissingPhaseInput:
        return False

    return report.get("presenterStage") == presenter_stage.DRAFT


def _build_presenter_clips(ctx: RunContext,
                           clips: list[dict],
                           timing: dict,
                           run_input: dict) -> tuple[dict[str, str], str]:
    """Each spoken scene's slug and the clip of `--presenter` speaking its narration, made by a server of
    `providers.presenter.urls`, and an empty reason; or no clip and the reason, when no server can make them now (none named, none answers): the
    video is then made without her, and the run says it is not whole. In the draft version (`presenterStage`) each clip is
    her still portrait held as long as the narration, made with no machine. A wide video's title (its picture fills the
    screen), the hosts (they speak themselves), a text card and an agenda return get none; a tall video's title is
    where she opens the video."""

    presenter = presenter_service.read_video_face(output_root=ctx.paths.output_root,
                                                  run_input=run_input)
    studio_look_dict = run_input.get("studioAvatars") or {}           # a studio project: each scene's own avatar, or none
    if not presenter and not studio_look_dict:
        return {}, ""
    is_still = _read_presenter_stage(run_input) == presenter_stage.DRAFT
    timing_by_slug = {scene["slug"]: scene for scene in timing["scenes"]}
    cache_dir = ctx.paths.output_root / video_assembly_service.WORK_DIR_NAME / PRESENTER_DIR_NAME
    presenter_clips = {}
    for clip in clips:
        template = _read_template(clip)
        scene_timing = timing_by_slug.get(clip["slug"])
        is_tall = video_format_service.read_format(run_input) == video_format.SHORTS
        studio_look = studio_look_dict.get(clip["slug"])
        is_shown = (studio_look is not None and studio_look["shape"] != avatar_look_service.NO_AVATAR
                    if studio_look_dict else presenter_place_service.is_presenter_shown(template, is_tall))
        if clip["isFallback"] or "agendaReturn" in clip or not scene_timing or not is_shown:
            continue
        face_name = studio_look["face"] if studio_look_dict else presenter
        face_path = (presenter_service.find_draft_face(face_name) if is_still
                     else presenter_service.find_face(face_name))
        audio_path = ctx.paths.output_root / scene_timing["audio"]
        # her lips move on her own animations only: a character who speaks in the scene does so with a closed-mouth narrator
        if any(animation.get("speaker", "narrator") != "narrator" for animation in scene_timing.get("animations", [])):
            audio_path = character_face_service.build_character_audio(
                scene_timing=scene_timing, character_id="narrator", output_root=ctx.paths.output_root,
                target=cache_dir / "audio" / f"{clip['slug']}-narrator" / "character.wav")
        try:
            presenter_clips[clip["slug"]] = str(presenter_service.build_scene_clip(
                face_path=face_path, audio_path=audio_path, cache_dir=cache_dir, is_still=is_still))
        except presenter_service.PresenterNotMade as failed:
            ctx.log.warning(f"the presenter is left out of the video: {failed}")
            return {}, str(failed)

    return presenter_clips, ""


def _build_character_clips(ctx: RunContext,
                           clips: list[dict],
                           timing: dict,
                           run_input: dict) -> tuple[dict[str, list[dict]], str]:
    """Each scene's slug and, for every script character with a face who speaks in it, the clip of that face speaking
    only that character's animations (the scene's audio is silent elsewhere, so the lips move only on its words) and the
    place it stands at and its listening clip (the face's own, played while another speaks), made by a server of
    `providers.presenter.urls`; or no clips and the reason, when no server can
    make them now: the video is then made without the faces, and the run says it is not whole. A title, the hosts, a
    text card and an agenda return get none."""

    script = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    character_list = [character for character in script.get("characters") or [] if character.get("face")]
    if not character_list:
        return {}, ""
    has_presenter = bool(presenter_service.read_video_face(output_root=ctx.paths.output_root, run_input=run_input))
    is_still = _read_presenter_stage(run_input) == presenter_stage.DRAFT
    is_tall = video_format_service.read_format(run_input) == video_format.SHORTS
    timing_by_slug = {scene["slug"]: scene for scene in timing["scenes"]}
    cache_dir = ctx.paths.output_root / video_assembly_service.WORK_DIR_NAME / PRESENTER_DIR_NAME
    character_clips = {}
    listening_clip_by_face: dict[str, str] = {}               # each face's listening clip, made when it is first needed
    for clip in clips:
        scene_timing = timing_by_slug.get(clip["slug"])
        if (clip["isFallback"] or "agendaReturn" in clip or not scene_timing
                or not presenter_place_service.is_character_face_shown(_read_template(clip))):
            continue
        speaking_list = character_face_service.list_scene_characters(character_list=character_list,
                                                                     scene_timing=scene_timing)
        place_list = presenter_place_service.find_character_face_places(
            video=app_config.settings.video, is_tall=is_tall, face_count=len(speaking_list),
            has_presenter=has_presenter)
        entry_list = []
        for character, place in zip(speaking_list, place_list):
            audio_path = character_face_service.build_character_audio(
                scene_timing=scene_timing, character_id=character["id"], output_root=ctx.paths.output_root,
                target=cache_dir / "audio" / f"{clip['slug']}-{character['id']}" / "character.wav")
            try:
                clip_path = presenter_service.build_scene_clip(face_path=presenter_service.find_face(character["face"]),
                                                               audio_path=audio_path, cache_dir=cache_dir,
                                                               is_still=is_still)
            except presenter_service.PresenterNotMade as failed:
                ctx.log.warning(f"the face of {character['name']} is left out of the video: {failed}")
                return {}, str(failed)
            if character["face"] not in listening_clip_by_face:
                listening_clip_by_face[character["face"]] = str(listening_clip_service.find_listening_clip(
                    face_path=presenter_service.find_face(character["face"]), cache_dir=cache_dir))
            entry_list.append({"speaker": character["id"], "clip": str(clip_path), "place": place,
                               "listening": listening_clip_by_face[character["face"]]})
        if entry_list:
            character_clips[clip["slug"]] = entry_list

    return character_clips, ""


def _draw_chalkboard_scenes_again(ctx: RunContext) -> None:
    """Every scene is known now: a lesson's chalkboard scenes drawn before the later ones existed are drawn again with the
    lesson's whole board, so nothing moves or shrinks at a cut, and with the marks of the scenes before them."""

    for slug, lesson in chalkboard_lesson_service.list_scenes_to_lay_again(ctx).items():
        ctx.log.info(f"  {slug}: drawn again on the lesson's whole board")
        scene_build_service.draw_chalkboard_scene_again(ctx, slug, lesson)


def should_burn_captions(run_input: dict,
                         kind: str,
                         video_settings: app_config.VideoSettings,
                         video_format_name: str) -> bool:
    """Say whether each spoken line is written on the picture (the rule lives with the captions' drawing, so a scene's
    build asks the same question)."""

    return subtitle_image_service.should_burn_captions(run_input=run_input, kind=kind, video_settings=video_settings,
                                                       video_format_name=video_format_name)


def _assemble_video(ctx: RunContext,
                    timing: dict,
                    run_input: dict) -> dict:
    """A video of every scene: the final critic looks at the cuts, the clips are joined (under the narration when there
    is a voice), and the finished file is measured and decoded."""

    kind = run_input["outputKind"]
    output_file = Path(run_input["outputFile"])
    stage = _read_presenter_stage(run_input)
    # the final version of a video whose draft was assembled and judged keeps that judgement: only her clips change
    # (her face stays where it was), so the scenes are not drawn again and the final critic is not asked again
    is_final_after_draft = stage == presenter_stage.FINAL and _was_draft_assembled(ctx)
    if not is_final_after_draft:
        _draw_chalkboard_scenes_again(ctx)
    clips = _collect_clips(ctx, timing)
    if is_final_after_draft:
        ctx.log.info("  final: the scenes and the final critic's review of the draft are kept; only the presenter's "
                     "clips are made again")
    elif not run_input.get("isWorkerFree"):                     # a studio project's cuts are the owner's, no critic judges them
        clips = _review_and_repair(ctx, clips, timing)
    # the critic judges the cuts between scenes; the agenda's short returns go in after, between those scenes. A tall
    # video has none: its route strip stays at the top and its marker moves to each stop, so a return scene only
    # repeated it (the owner: "no need to make one scene for that each time")
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    if video_format_service.read_format(run_input) != video_format.SHORTS:
        clips = agenda_return_service.insert_returns(clips=clips, outline=outline,
                                                     work_dir=ctx.paths.output_root
                                                     / video_assembly_service.WORK_DIR_NAME,
                                                     log=ctx.log)
    video_format_name = video_format_service.read_format(run_input)
    is_burning_captions = should_burn_captions(run_input=run_input, kind=kind,
                                               video_settings=app_config.settings.video,
                                               video_format_name=video_format_name)
    presenter_clips, presenter_reason = {}, ""
    if kind == output_kind.VIDEO:
        presenter_clips, presenter_reason = _build_presenter_clips(ctx, clips, timing, run_input)
    if presenter_reason and run_input.get("isPresenterRequired"):   # a studio's full video: no face, no video
        raise presenter_service.PresenterNotMade(presenter_reason)
    if presenter_clips:
        ctx.log.info(f"  {presenter_stage.DRAFT_LINE if stage == presenter_stage.DRAFT else presenter_stage.FINAL_LINE}")
    character_clips, character_reason = {}, ""
    if kind == output_kind.VIDEO:
        character_clips, character_reason = _build_character_clips(ctx=ctx, clips=clips, timing=timing,
                                                                   run_input=run_input)
    # the presenter listens while a character speaks and her face is on the screen
    presenter_listening_clip = ""
    if presenter_clips and not run_input.get("isWorkerFree"):   # a studio project has no live moves to listen in
        presenter_face = presenter_service.read_video_face(output_root=ctx.paths.output_root, run_input=run_input)
        presenter_listening_clip = str(listening_clip_service.find_listening_clip(
            face_path=presenter_service.find_face(presenter_face),
            cache_dir=ctx.paths.output_root / video_assembly_service.WORK_DIR_NAME / PRESENTER_DIR_NAME))
    # what the request named and the video lacks: the run's last line says it, so nobody sends it as finished
    missing_part_list = []
    if presenter_reason:
        missing_part_list.append(f"no presenter, because {presenter_reason}; a scene drawn around her keeps her corner "
                                 f"empty")
    if character_reason:
        missing_part_list.append(f"no talking face for a character, because {character_reason}; a scene drawn around "
                                 f"it keeps its place empty")
    # the scenes where she stands big: a tall video's opening title
    opening_slugs = [clip["slug"] for clip in clips if clip["slug"] in presenter_clips
                     and _read_template(clip) == presenter_place_service.OPENING_TEMPLATE]
    # in a tall opening her large round window shows no pale wall round her and has a white ring (demo 7)
    if video_format_name == video_format.SHORTS:
        _, _, opening_side = presenter_place_service.find_presenter_place(video=app_config.settings.video, is_tall=True,
                                                                          is_opening=True)
        face_cache_dir = ctx.paths.output_root / video_assembly_service.WORK_DIR_NAME / PRESENTER_DIR_NAME
        for slug in opening_slugs:
            opening_clip = opening_face_service.build_opening_face_clip(clip_path=Path(presenter_clips[slug]),
                                                                        side=opening_side,
                                                                        cache_dir=face_cache_dir)
            presenter_clips[slug] = str(opening_clip)
    word_writing_slugs = [clip["slug"] for clip in clips if _read_template(clip) in WORD_WRITING_TEMPLATES]
    written_animation_dict = {clip["slug"]: find_written_animations(clip=clip, timing=timing) for clip in clips}
    quote_start_dict = {clip["slug"]: find_quote_starts(clip=clip, timing=timing, written_index_list=written_animation_dict[clip["slug"]])
                        for clip in clips}
    settings = AssemblySettings(is_burning_captions=is_burning_captions, video_format_name=video_format_name,
                                presenter_clips=presenter_clips, presenter_opening_slugs=opening_slugs,
                                presenter_listening_clip=presenter_listening_clip, character_clips=character_clips,
                                avatar_looks={slug: look for slug, look in (run_input.get("studioAvatars") or {}).items()
                                              if slug in presenter_clips},
                                word_writing_slugs=word_writing_slugs, written_animation_dict=written_animation_dict,
                                quote_start_dict=quote_start_dict,
                                has_caption_box=run_input.get(run_input_service.CAPTION_BOX_KEY, True))
    assembled = video_assembly_service.assemble_video(clips, timing, ctx.paths.output_root, output_file, settings)

    # which version of her this video holds: the next `--presenter-final` and the run's last line read it
    shown_stage = stage if presenter_clips or character_clips else ""

    return {"kind": kind, **assembled, "notWhole": missing_part_list, "presenterStage": shown_stage,
            "media": media_probe_service.probe_media(output_file),
            "decodeErrors": media_probe_service.decode_whole(output_file),
            "fallbackScenes": [clip["slug"] for clip in clips if clip["isFallback"]],
            "refusedDrawings": [clip["slug"] for clip in clips if clip.get("isRefusedDrawing")],
            "agendaReturns": [clip["slug"] for clip in clips if "agendaReturn" in clip]}


def _export_single_scene(ctx: RunContext,
                         timing: dict,
                         kind: str,
                         output_file: Path) -> dict | None:
    """An image or an animation: the one scene's accepted picture exported, or None, with the reason printed, when the
    scene has none: a text card is neither a picture nor an animation."""

    scene_timing = timing["scenes"][0]
    slug = scene_timing["slug"]
    scene_dir = scene_build_service.build_scene_dir(ctx, slug)
    clip = scene_dir / "video.mp4"
    if slug not in run_resume_service.list_written_slugs(ctx.paths) or not clip.is_file():
        reason = ctx.store.get_item(slug).get("blockedReason") or f"run phase {work_one_node.PHASE_NUMBER} for it"
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {slug} has no accepted picture, so there is no {kind} to "
                      f"export: {reason}")
        return None
    if kind == output_kind.IMAGE:
        return {**single_scene_export_service.export_still(scene_dir, scene_timing, output_file), "fallbackScenes": []}
    exported = single_scene_export_service.export_animation(clip, output_file, video_format_service.read_format(
        run_input_service.read_run_input(ctx.paths.output_root)))
    placed = [{"slug": slug, "start": 0.0, "seconds": exported["totalSeconds"], "isFallback": False}]

    return {**exported, "scenes": placed, "media": media_probe_service.probe_media(output_file),
            "decodeErrors": media_probe_service.decode_whole(output_file), "fallbackScenes": []}


def _describe_output(report: dict) -> str:
    """The finished file in a few words for the phase's last line: its length and parts, or the still's moment."""

    if report["kind"] == output_kind.IMAGE:
        return f"the last animation at {report['seconds']:.2f} s, from the {report['source']}"
    if report["kind"] == output_kind.ANIMATION:
        return f"{report['totalSeconds']:.1f} s, {report['format']}"

    return_count = len(report.get("agendaReturns", []))
    scene_count = len(report["scenes"]) - return_count
    returns = f", {return_count} agenda returns" if return_count else ""

    return f"{report['totalSeconds']:.1f} s, {scene_count} scenes{returns}, {report['cueCount']} subtitles"


def finalize_node(state: RunState,
                  config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]

    # STEP 1: a resume skips a phase that already completed, unless a scene was written or drawn again after the video
    # was joined (`--item`, `render-scene`): a Chuck Norris `--phase 6` after redone scenes kept the old video. The
    # store on disk decides, not state.
    is_complete = ctx.store.get_phase(PHASE) == "complete"
    is_outdated = is_complete and run_resume_service.is_assembly_older_than_scenes(ctx.paths)
    if not state.get("is_dry_run") and is_complete and not is_outdated:
        ctx.log.info(f"phase {PHASE_NUMBER}: already complete; not rewriting it")
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
    if not state.get("is_dry_run") and is_outdated:
        ctx.log.info(f"phase {PHASE_NUMBER}: a scene is newer than the joined video; joining the scenes again")

    # STEP 2: on a dry run there is no model to rehearse and nothing to write
    if state.get("is_dry_run"):
        ctx.log.info(f"phase {PHASE_NUMBER}: [dry-run] the assembly is plain code and writes nothing here")
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}}

    # STEP 3: read the animation timing, and refuse by name when it is not there; then what this run makes
    ctx.log.info("")
    handles = performance_log_service.start_unit(ctx, PHASE, None)
    try:
        timing = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["narrate"])
    except MissingPhaseInput as exc:
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {exc}")
        return _end_phase(ctx, state, "failed", handles)
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    kind = run_input["outputKind"]
    output_file = Path(run_input["outputFile"])
    ctx.log.info(f"phase {PHASE_NUMBER}: {PHASE_ACTIONS[kind]}")

    # STEP 4: export the one scene as a picture or an animation, or join every clip into the video; then write what
    # came out and how it measured
    if kind in output_kind.SINGLE_SCENE_KINDS:
        report = _export_single_scene(ctx, timing, kind, output_file)
        if report is None:
            return _end_phase(ctx, state, "failed", handles)
    else:
        try:
            report = _assemble_video(ctx, timing, run_input)
        except presenter_service.PresenterNotMade as failed:    # only a run whose face is required lets it rise
            ctx.log.error(f"phase {PHASE_NUMBER} failed: the presenter's face was not made, so no video was assembled: "
                          f"{failed}")
            return _end_phase(ctx, state, "failed", handles)
    phase_file_service.write_phase_file(ctx.paths, PHASE_NUMBER, report)

    # STEP 5: judge the finished file from disk
    checked = validation_service.validate_or_report_crash(
        ctx, attempt_request_builder.build_standalone_request(ctx, FINALIZE_KIND))
    if not checked.is_acceptable:
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {checked.render_summary()}")
        return _end_phase(ctx, state, "failed", handles)
    # a soft finding (a GIF that jumps where it loops) leaves the finished file standing, and is said once
    for soft_finding in checked.findings:
        ctx.log.warning(f"phase {PHASE_NUMBER}: {soft_finding.code}: {soft_finding.detail}")
    ctx.log.info(f"phase {PHASE_NUMBER}: {display_path_utils.render_path(output_file)} ({_describe_output(report)})")
    # a video lacking a part the request named is made and kept, but never recorded as complete: a resume makes this
    # phase again and adds the part once a machine can make it
    if report.get("notWhole"):
        return _end_phase(ctx, state, INCOMPLETE_STATUS, handles)

    return _end_phase(ctx, state, "complete", handles)
