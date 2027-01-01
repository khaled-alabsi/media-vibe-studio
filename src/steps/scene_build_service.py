"""After a storyboard call: compile the scene's spec, render it (from cache when unchanged), measure it, and review it."""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import config
from models import output_contract
from models import output_kind
from models import video_format
from models import request_sections
from models.attempt_request import AttemptRequest
from models.scene_plan_request import ScenePlanRequest
from run_state.run_context import RunContext
from schemas.visual_spec import VisualSpec
from services import animation_cue_check_service
from services import avatar_look_service
from services import call_log_service
from services import chalkboard_lesson_service
from services import image_generation_service
from services import live_layout_service
from services import media_probe_service
from services import presenter_place_service
from services import presenter_service
from services import record_file_service
from services import run_input_service
from services import scene_render_service
from services import subtitle_image_service
from services import timeline_compile_service
from services import video_format_service
from steps import casting_service
from steps import chain_dispatch_service
from steps import picture_prompt_service
from steps import validation_service
from utils import folder_copy_utils
from utils import json_store_utils
from utils import retired_names_utils
from validators import scene_validator

RENDER_CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "render"  # one folder per distinct (timeline, code, renderer)
WEB_RENDERER_DIR = config.PLAYBOOK_ROOT / "renderer_web"      # the web side: runner, page kit, templates
WEB_RENDERER_SUFFIXES = {".mjs", ".js", ".css", ".html", ".json"}  # the files that change what a web scene draws
WEB_TEMPLATES_DIR_NAME = "templates"                           # under the web side: one page and one contract for each template
WEB_KIT_DIR_NAME = "kit"                                       # under the web side: the code and looks that several pages share
ATTEMPT_FILES = ("timeline.json", "custom_scene.py", "video.mp4", "render.log", scene_validator.COMPILE_REPORT_FILE,
                 scene_validator.RENDER_REPORT_FILE, scene_validator.LAYOUT_REPORT_FILE, scene_validator.REVIEW_FILE,
                 scene_validator.CASTING_FILE, animation_cue_check_service.TIMES_FILE)
OPEN_TIMELINE_FILE = "open-timeline.json"                     # the timeline a scene's page is only opened with, before any drawing
OPEN_ONLY_FIELDS = ("layoutOnly", "openOnly")                 # its fields that keep the page from making a video; the second is a retired name
KEYFRAME_DIR = "keyframes"                                  # one still per animation, what the reviewer is shown
KEYFRAME_LEAD_S = 0.15                                        # an animation's still is cut this long before the animation ends
EDITS_DIR_NAME = "_edits"                                    # under 05_scenes/: each scene's render before a re-render
BUILD_SEED_FIELD = "videoSeed"                               # the timeline's field that holds the video's name
SCENE_NAME_FIELD = "scene"                                   # the timeline's field that holds the scene's numbered name, such as "s03-where-it-is"
NAME_FIELDS = (BUILD_SEED_FIELD, SCENE_NAME_FIELD)           # they only name the video and the scene: a drawing depends on one only when its page reads it
CUSTOM_TEMPLATE = "custom"                                   # a scene drawn by its own code, which can read any field
MADE_IN_FILE = "made-in.txt"                                 # in a cache entry: the build that drew the clip
UNKNOWN_BUILD_NAME = "an earlier build"                      # what an entry made before it kept its build's name says
MAX_FILE_PATH_LENGTH = 1024                                  # a longer text in a timeline is words, never a file's path


def build_scene_dir(ctx: RunContext,
                    slug: str) -> Path:
    return ctx.paths.output_root / output_contract.SCENES_DIR_NAME / slug


def _list_web_files_of_template(template_name: str,
                                web_files: list[Path]) -> list[Path]:
    """Give me the web files the template's picture can depend on: its own page, the runner and every other shared file, and of
    the kits only those that the page or a file that counts names."""

    templates_dir = WEB_RENDERER_DIR / WEB_TEMPLATES_DIR_NAME
    page = templates_dir / f"{template_name}.html"
    shared_list = [path for path in web_files if templates_dir not in path.parents]
    if not page.is_file():
        return shared_list
    kit_dir = WEB_RENDERER_DIR / WEB_KIT_DIR_NAME
    left_out_list = [path for path in shared_list if kit_dir in path.parents]
    counted_list = [page, *(path for path in shared_list if path not in left_out_list)]
    for counted in counted_list:                              # grows while it is read: a kit that counts can name another
        text = counted.read_text(encoding="utf-8")
        named_list = [path for path in left_out_list if path.name in text]
        counted_list.extend(named_list)
        left_out_list = [path for path in left_out_list if path not in named_list]

    return counted_list


def _compute_renderer_hash(template_name: str = "") -> str:
    # every file that draws: the Manim side and the web side (runner, page kit, templates). With the web side left
    # out, a fixed template kept serving its old render from the cache, and a scene was refused for a fault already
    # fixed in the code. A scene of a named template depends on that template's page and the kits it uses only: another
    # template's page, a kit only other pages use and every contract file (the words the director reads) never change its
    # picture, so editing them leaves its clip valid.
    digest = hashlib.sha256()
    web_files = [path for path in WEB_RENDERER_DIR.rglob("*") if path.suffix in WEB_RENDERER_SUFFIXES]
    if template_name:
        web_files = _list_web_files_of_template(template_name=template_name, web_files=web_files)
    for path in sorted([*scene_render_service.RENDERER_DIR.glob("*.py"), *web_files]):
        digest.update(path.read_bytes())

    return digest.hexdigest()[:16]


@functools.lru_cache(maxsize=None)
def _calculate_file_hash(path: str,
                         size: int,
                         modified_ns: int) -> str:
    """Give me the hash of a file's bytes; the size and the change time are only what keeps a file read once."""

    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)

    return digest.hexdigest()[:24]


def _replace_files_by_contents(timeline_part):
    """Give me the timeline (or a part of it) with every text that is the full path of a file on this machine (a
    recording, a picture) replaced by the hash of that file's bytes: the same file in another build's folder is the same
    drawing input, and a file with other bytes under the same name is not."""

    if isinstance(timeline_part, dict):
        return {name: _replace_files_by_contents(part) for name, part in timeline_part.items()}
    if isinstance(timeline_part, list):
        return [_replace_files_by_contents(part) for part in timeline_part]
    if isinstance(timeline_part, str) and len(timeline_part) < MAX_FILE_PATH_LENGTH and "\n" not in timeline_part \
            and os.path.isabs(timeline_part) and os.path.isfile(timeline_part):
        found = os.stat(timeline_part)

        return "file:" + _calculate_file_hash(path=timeline_part, size=found.st_size, modified_ns=found.st_mtime_ns)

    return timeline_part


def _is_name_field_read(template_name: str,
                        field: str) -> bool:
    """Say whether the scene's drawing can depend on `field`, which only names the video or the scene: its page reads
    `timeline.<field>`, or it is a custom scene or has no template named. A web page is the only reader there is, which
    a test pins."""

    if not template_name or template_name == CUSTOM_TEMPLATE:
        return True
    page = WEB_RENDERER_DIR / WEB_TEMPLATES_DIR_NAME / f"{template_name}.html"

    return page.is_file() and re.search(rf"timeline\.{field}\b", page.read_text(encoding="utf-8")) is not None


def _build_cache_key(timeline: dict,
                     custom_code: str | None) -> str:
    """Give me the name of the cache entry of a scene's drawing: everything the drawing depends on and nothing that only
    names the build. The timeline holds the scene's spec, timing, look and size; the recordings and pictures it shows
    count by their bytes, not by the path in the build's folder; the video's name and the scene's numbered name count
    only for a page that draws from them (the chalkboard's surface, a brush stroke's shape), so a scene that moves up
    or down in the video keeps its drawing; the template's page and the renderer's code count by their files."""

    template_name = timeline.get("template", "")
    keyed = {name: value for name, value in timeline.items()
             if name not in NAME_FIELDS or _is_name_field_read(template_name=template_name, field=name)}
    key_source = json.dumps(_replace_files_by_contents(keyed), sort_keys=True) + (custom_code or "") \
        + _compute_renderer_hash(template_name)

    return hashlib.sha256(key_source.encode("utf-8")).hexdigest()[:24]


def read_opened_timeline(text: str) -> dict:
    """Give me the timeline the build draws from, out of the one it only opened the scene's page with."""

    return {name: value for name, value in json.loads(text).items() if name not in OPEN_ONLY_FIELDS}


def find_drawing_folder(timeline: dict) -> Path:
    """Give me the folder where the next build looks for this scene's finished drawing, for a scene drawn by a web page."""

    return RENDER_CACHE_DIR / _build_cache_key(timeline=timeline, custom_code=None)


def _open_scene_page(scene_dir: Path,
                     timeline: dict) -> dict:
    """Give me whether the scene's page takes the scene and its words stand right, with no video made: `ok`, the page's own words
    in `error` when it refuses, and in `findings` what the layout check would refuse once the scene is drawn. A scene drawn before
    with the same input was taken then, and a scene with no web page is left to its drawing."""

    template_name = timeline.get("template", "")
    page = WEB_RENDERER_DIR / WEB_TEMPLATES_DIR_NAME / f"{template_name}.html"
    cached_video = RENDER_CACHE_DIR / _build_cache_key(timeline=timeline, custom_code=None) / "video.mp4"
    if template_name == CUSTOM_TEMPLATE or not page.is_file() or cached_video.is_file():
        return {"ok": True, "error": "", "findings": []}
    timeline_path = scene_dir / OPEN_TIMELINE_FILE
    # `layoutOnly` measures the words at every moment the check reads and makes no video: 3 to 5 s for a scene of a Short
    json_store_utils.write_json(timeline_path, {**timeline, "layoutOnly": True})
    outcome = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    if not outcome["ok"]:
        return {**outcome, "findings": []}
    report = scene_validator.validate_layout_file(scene_dir=scene_dir,
                                                  min_text_px=config.settings.render.min_text_px,
                                                  timeline_file=OPEN_TIMELINE_FILE)
    # a soft finding never stops a build, and the drawing's own check tells it
    finding_list = [{"code": finding.code, "detail": finding.detail, "fix": finding.fix}
                    for finding in report.findings if not finding.is_soft]

    return {**outcome, "findings": finding_list}


def _render_with_cache(scene_dir: Path,
                       timeline: dict,
                       custom_code: str | None) -> dict:
    """Render the timeline, or copy the clip an identical drawing already produced in this build or an earlier one, and say
    in `reusedFrom` which build drew it."""

    cached = RENDER_CACHE_DIR / _build_cache_key(timeline=timeline, custom_code=custom_code)
    times_name = animation_cue_check_service.TIMES_FILE
    if (cached / "video.mp4").is_file() and (cached / scene_validator.LAYOUT_REPORT_FILE).is_file():
        folder_copy_utils.copy_file(source=cached / "video.mp4", target=scene_dir / "video.mp4")
        shutil.copyfile(cached / scene_validator.LAYOUT_REPORT_FILE, scene_dir / scene_validator.LAYOUT_REPORT_FILE)
        if (cached / times_name).is_file():                   # a web scene has none
            shutil.copyfile(cached / times_name, scene_dir / times_name)
        made_in_path = cached / MADE_IN_FILE
        made_in = made_in_path.read_text(encoding="utf-8").strip() if made_in_path.is_file() else ""

        return {"ok": True, "exitCode": 0, "seconds": 0.0, "error": "", "fromCache": True,
                "reusedFrom": made_in or UNKNOWN_BUILD_NAME}
    code_path = None
    if custom_code is not None:
        code_path = scene_dir / "custom_scene.py"
        code_path.write_text(custom_code, encoding="utf-8")
    outcome = scene_render_service.render_scene(scene_dir / "timeline.json", scene_dir, code_path)
    if outcome["ok"]:
        cached.mkdir(parents=True, exist_ok=True)
        folder_copy_utils.copy_file(source=scene_dir / "video.mp4", target=cached / "video.mp4")
        shutil.copyfile(scene_dir / scene_validator.LAYOUT_REPORT_FILE, cached / scene_validator.LAYOUT_REPORT_FILE)
        if (scene_dir / times_name).is_file():
            shutil.copyfile(scene_dir / times_name, cached / times_name)
        (cached / MADE_IN_FILE).write_text(scene_dir.parent.parent.name, encoding="utf-8")   # the run folder: `<build>/05_scenes/<scene>`

    return {**outcome, "fromCache": False}


def _list_face_animations(scene_timing: dict,
                     request: AttemptRequest,
                     presenter: str) -> list[dict]:
    """Give me the animations of this scene that a talking face will fill after the review (the director's `full`, `split` and
    `swipe-` layouts as the assembly will really draw them); none outside a narrated tall video."""

    if (request.inputs["output_kind"] != output_kind.VIDEO
            or request.inputs.get("video_format") != video_format.SHORTS):
        return []
    plan = request.inputs.get("plan") or {}
    character_list = request.inputs.get("character_faces") or []
    face_speaker_list = live_layout_service.find_face_speakers(
        template=plan.get("template") or "", is_tall=True, has_presenter=bool(presenter),
        character_id_list=[character["id"] for character in character_list])

    return live_layout_service.build_face_animation_list(scene_timing=scene_timing, shot_list=plan.get("shots") or [],
                                                    face_speaker_list=face_speaker_list)


def _review_scene(ctx: RunContext,
                  scene_dir: Path,
                  scene_timing: dict,
                  request: AttemptRequest) -> None:
    """Cut two stills per animation, halfway and as it ends, and ask the reviewer what a viewer would find unclear; a failed
    call reviews nothing."""

    # the end still alone showed no packet that had travelled along its link during the animation and arrived, and the
    # reviewer refused the scene for a packet it never saw: the halfway still shows what moves
    end_seconds = [max(0.0, animation["end"] - KEYFRAME_LEAD_S) for animation in scene_timing["animations"]]
    mid_seconds = [(animation["start"] + animation["end"]) / 2 for animation in scene_timing["animations"]]
    frames = media_probe_service.extract_frames(scene_dir / "video.mp4", end_seconds, scene_dir / KEYFRAME_DIR)
    mid_frames = media_probe_service.extract_frames(scene_dir / "video.mp4", mid_seconds, scene_dir / KEYFRAME_DIR)
    presenter = presenter_service.read_video_face(output_root=ctx.paths.output_root,
                                                  run_input=run_input_service.read_run_input(ctx.paths.output_root))
    review_request = AttemptRequest(job_kind="review", attempt=request.attempt, repository=request.repository,
                                    module=request.module, paths=request.paths, ignore=request.ignore,
                                    inputs={"slug": request.inputs["slug"], "frames": [str(path) for path in frames],
                                            "mid_frames": [str(path) for path in mid_frames],
                                            "role": (request.inputs.get("item") or {}).get("role", ""),
                                            "template": (request.inputs.get("plan") or {}).get("template", ""),
                                            "animations": scene_timing["animations"],
                                            "shots": (request.inputs.get("plan") or {}).get("shots", []),
                                            "presenter": presenter,
                                            "character_faces": request.inputs.get("character_faces") or [],
                                            "face_animations": _list_face_animations(scene_timing=scene_timing,
                                                                           request=request, presenter=presenter),
                                            "output_kind": request.inputs["output_kind"],
                                            "sent_back_findings": request.sent_back_findings})
    messages = chain_dispatch_service.build_messages(review_request)
    result = chain_dispatch_service.invoke_chain(ctx.model, "reviewer", "review", messages, scene_dir)
    where = {"phase": "work", "slug": request.inputs["slug"], "attempt": request.attempt, "kind": "review"}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    json_store_utils.write_json(scene_dir / "review-call.json", result.as_call_log())
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"      review    no answer ({reason}); scene judged by code")
        return
    json_store_utils.write_json(scene_dir / scene_validator.REVIEW_FILE, result.parsed)


def _read_video_style(output_root: Path) -> str:
    """The look the director chose for the whole video, so a text card matches the scenes around it."""

    try:
        return json_store_utils.read_json(output_root / output_contract.DIRECTION_FILE).get("style") \
            or "dark"
    except (OSError, ValueError):
        return "dark"


def _read_video_colours(output_root: Path) -> dict:
    """The colours the project changed over its look (its accent), as the Studio wrote them into the direction."""

    try:
        return json_store_utils.read_json(output_root / output_contract.DIRECTION_FILE).get("styleColours") or {}
    except (OSError, ValueError):
        return {}


def render_fallback_card(output_root: Path,
                         scene_timing: dict,
                         header: str) -> Path:
    """Give me a plain text card of a scene's narration, exactly as long as its audio, for a scene that was blocked;
    drawn at the run's own scene size, so a short video's card is tall like its other scenes."""

    card_dir = output_root / output_contract.SCENES_DIR_NAME / scene_timing["slug"] / "card"
    card_dir.mkdir(parents=True, exist_ok=True)
    video = config.settings.video
    run_input = run_input_service.read_run_input(output_root)
    # a short video's blocked scene was drawn 1920 x 1080 and shrunk into its tall place: a wide card on a tall screen
    scene_width, scene_height = video_format_service.read_scene_canvas(video_format_service.read_format(run_input),
                                                                       run_input.get("outputKind") or "")
    body = " ".join(animation["text"] for animation in scene_timing["animations"])
    timeline = {"scene": scene_timing["slug"], "template": "card", "title": header,
                "resolution": [scene_width, scene_height], "fps": video.fps, "duration": scene_timing["duration"],
                "animations": [{"index": b["index"], "start": b["start"], "end": b["end"]} for b in scene_timing["animations"]],
                "data": {"body": body}, "events": [{"animation": 1, "action": "show", "targets": ["body"]}],
                "style": _read_video_style(output_root)}
    json_store_utils.write_json(card_dir / "timeline.json", timeline)
    outcome = scene_render_service.render_scene(card_dir / "timeline.json", card_dir)
    if not outcome["ok"]:
        raise RuntimeError(f"the fallback card of {scene_timing['slug']} did not render: {outcome['error']}")

    return card_dir / "video.mp4"


def _build_plan(plan: dict | None,
                output_root: Path,
                language: str) -> ScenePlanRequest | None:
    """The director's plan for this scene as the compile step takes it, with the run's copy of the owner's pictures
    and the video's language; None for a request that carries no plan."""

    if plan is None:
        return None
    cast_dict = {member["id"]: member for member in plan["cast"]}
    on_screen_dict = {int(shot["animation"]): list(shot.get("on_screen", [])) for shot in plan["shots"]}

    return ScenePlanRequest(template=plan["template"], cast_dict=cast_dict, on_screen_dict=on_screen_dict,
                            resource_dir=output_root / request_sections.RUN_RESOURCES_DIR,
                            agenda_stop_list=tuple(plan.get("agenda_stops") or ()), run_dir=output_root,
                            language=language)


def _is_object_check_due(spec: VisualSpec) -> bool:
    """Say whether this attempt's pictures go to the casting agent: a moving scene, or a title over a photo, with
    casting on. The casting agent sees only the pictures it has not judged in this run, so a retry never asks about
    the same picture twice."""

    is_moving_scene = spec.template == casting_service.MOTION_TEMPLATE and bool(spec.web_data)
    is_title_photo = (spec.template == casting_service.TITLE_TEMPLATE and spec.title_card is not None
                      and bool(spec.title_card.picture_query))
    if not (is_moving_scene or is_title_photo):
        return False

    return config.settings.render.is_casting_on


def _render_scene_from_record(ctx: RunContext,
                              request: AttemptRequest,
                              is_object_check_on: bool,
                              is_open_only: bool = False) -> dict | None:
    """The body of `render_scene_from_record`, run while the scene's picture describer is set; with `is_open_only` the
    scene's page is opened and nothing is drawn."""

    # 1. clear what an earlier render of this scene left, so no check reads a stale file
    slug = request.inputs["slug"]
    scene_dir = build_scene_dir(ctx, slug)
    scene_dir.mkdir(parents=True, exist_ok=True)
    for name in ATTEMPT_FILES:
        (scene_dir / name).unlink(missing_ok=True)
    shutil.rmtree(scene_dir / KEYFRAME_DIR, ignore_errors=True)

    # 2. read the spec and compile it against the scene's timing and the director's plan
    record_path = record_file_service.build_record_path(ctx.paths, slug)
    if not record_path.is_file():
        return None
    try:
        spec = VisualSpec.model_validate(json_store_utils.read_json(record_path))
    except ValueError:                                        # not JSON, or not a visual spec (pydantic's error is one too)
        return None
    video = config.settings.video
    language = request.inputs.get("language") or "en"                # a request made before languages were passed
    plan = _build_plan(plan=request.inputs.get("plan"), output_root=ctx.paths.output_root, language=language)
    scene_size = video_format_service.read_scene_canvas(request.inputs.get("video_format") or video_format.LANDSCAPE,
                                                        request.inputs.get("output_kind") or "")
    timeline, report = timeline_compile_service.compile_timeline(spec, request.inputs["timing"], scene_size, video.fps,
                                                                 plan=plan)
    json_store_utils.write_json(scene_dir / scene_validator.COMPILE_REPORT_FILE, report.as_dict())
    if timeline is None:
        return None

    # 3. a moving scene's objects are shown to the casting agent first: a picture it refuses is not worth a render
    if is_object_check_on and _is_object_check_due(spec):
        casting = casting_service.check_scene_objects(ctx=ctx,
                                                      request=request,
                                                      spec=spec,
                                                      timeline=timeline,
                                                      scene_dir=scene_dir)
        refused = [look["id"] for look in (casting or {}).get("looks", []) if look["decision"] == "recast"]
        if refused and validation_service.is_cast_refusal_binding(ctx.run_dir, slug, request.findings):
            ctx.log.info(f"      casting   refused {', '.join(refused)}; not rendered")
            return None
        if refused:
            ctx.log.info(f"      casting   refused {', '.join(refused)} again; kept on record (casting refuses a "
                         f"scene once), rendered with them")

    # 4. render it, and write how the render ended for the validator
    timeline["style"] = request.inputs.get("style") or "dark"     # the director's look for the whole video
    timeline["styleColours"] = _read_video_colours(ctx.paths.output_root)
    timeline["screenFilter"] = request.inputs.get("screen_filter") or ""    # "old_screen" lays the old-screen filter over the clip
    timeline["language"] = language                                # how a web template writes numbers ("12,5" in tr)
    # the video's own name: a template that draws a surface (the chalkboard's real photo) varies it by this, so every
    # scene of one video shows the same surface and another video another one
    timeline[BUILD_SEED_FIELD] = ctx.paths.output_root.name
    # a lesson's chalkboard scenes share one board: this scene is laid out from all of it and carries the earlier marks
    chalkboard_lesson_service.attach_lesson_board(ctx, slug, timeline)
    # the renderers draw the scene's content clear of the part of the picture the presenter stands over
    character_list = request.inputs.get("character_faces") or []
    presenter_box = presenter_place_service.find_scene_presenter_box(
        presenter=request.inputs.get("presenter") or "",
        format_name=request.inputs.get("video_format") or video_format.LANDSCAPE,
        kind_name=request.inputs.get("output_kind") or "",
        template=spec.template,
        character_count=len(character_list))
    if presenter_box is not None:
        timeline["presenterBox"] = presenter_box
    # the row where the video's burnt captions start: a film shown whole in the picture keeps above it (None: no captions)
    if "captions_burnt" in request.inputs:
        timeline["captionStrip"] = subtitle_image_service.find_scene_caption_strip(
            is_burning_captions=bool(request.inputs["captions_burnt"]),
            video_format_name=request.inputs.get("video_format") or video_format.LANDSCAPE)
    # the faces of the characters who speak here: in a tall scene a place of their own under the title row, and the
    # drawing starts under it
    character_faces = presenter_place_service.find_scene_character_faces(
        format_name=request.inputs.get("video_format") or video_format.LANDSCAPE,
        kind_name=request.inputs.get("output_kind") or "",
        template=spec.template,
        character_list=character_list)
    if character_faces is not None:
        timeline["characterFaces"] = character_faces
    # a tall scene after the opening has her small round face at the top right beside the title instead: the title
    # narrows and the drawing is laid out on the rows under her
    presenter_face = presenter_place_service.find_scene_presenter_face(
        presenter=request.inputs.get("presenter") or "",
        format_name=request.inputs.get("video_format") or video_format.LANDSCAPE,
        kind_name=request.inputs.get("output_kind") or "",
        template=spec.template)
    if presenter_face is not None:
        timeline["presenterFace"] = presenter_face
    # a studio scene whose avatar is in another corner or another size keeps clear of that place instead
    avatar_look = request.inputs.get("avatar_look")
    if avatar_look:
        timeline.pop("presenterFace", None)
        timeline["presenterBox"] = avatar_look_service.find_scene_avatar_box(
            format_name=request.inputs.get("video_format") or video_format.LANDSCAPE,
            kind_name=request.inputs.get("output_kind") or "", place=tuple(avatar_look["place"]))
    if is_open_only:
        return _open_scene_page(scene_dir=scene_dir, timeline=timeline)
    json_store_utils.write_json(scene_dir / "timeline.json", timeline)
    outcome = _render_with_cache(scene_dir, timeline, spec.custom_code if spec.template == "custom" else None)
    if outcome["ok"]:
        outcome["media"] = media_probe_service.probe_media(scene_dir / "video.mp4")
        # what the render found about the cues goes where the compile step's findings go: the validator reads those
        # whatever made them, and the repair loop gets them like any other
        animation_cue_check_service.add_cue_findings(report=report, scene_dir=scene_dir,
                                                     tolerance_s=config.settings.render.cue_tolerance_s)
        json_store_utils.write_json(scene_dir / scene_validator.COMPILE_REPORT_FILE, report.as_dict())
    json_store_utils.write_json(scene_dir / scene_validator.RENDER_REPORT_FILE, outcome)
    render_note ="from cache" if outcome.get("fromCache") else f"{outcome['seconds']} s"
    ctx.log.info(f"      render    {'ok' if outcome['ok'] else 'failed'} ({render_note})")

    return outcome


def draw_chalkboard_scene_again(ctx: RunContext,
                                slug: str,
                                lesson: dict) -> bool:
    """Draw an accepted chalkboard scene again from the timeline it was rendered from, with the lesson's whole board and
    the marks of the scenes before it in it; give me whether the render worked. A render that fails leaves the scene's
    earlier clip and timeline as they were."""

    scene_dir = build_scene_dir(ctx, slug)
    timeline_path = scene_dir / "timeline.json"
    old_timeline = timeline_path.read_text(encoding="utf-8")
    timeline = retired_names_utils.upgrade_retired_names(json.loads(old_timeline))
    timeline["board"] = lesson["board"]
    timeline["marked"] = lesson["marked"]
    timeline["carried"] = lesson["carried"]
    timeline["earlierArrows"] = lesson["arrows"]
    json_store_utils.write_json(timeline_path, timeline)
    outcome = _render_with_cache(scene_dir, timeline, None)
    if not outcome["ok"]:
        timeline_path.write_text(old_timeline, encoding="utf-8")
        ctx.log.warning(f"  {slug}: laid out again with the lesson's whole board, but it did not render: {outcome['error']}")
        return False
    outcome["media"] = media_probe_service.probe_media(scene_dir / "video.mp4")
    json_store_utils.write_json(scene_dir / scene_validator.RENDER_REPORT_FILE, outcome)

    return True


def open_scene_from_record(ctx: RunContext,
                           request: AttemptRequest) -> dict | None:
    """Give me whether the page of the scene's record on disk takes the scene, with no model call and nothing drawn; None when
    the record is missing, does not parse or does not compile (the drawing's own checks name why)."""

    describer = picture_prompt_service.build_describer(ctx=ctx, scene_id=request.inputs["slug"], can_call_model=False)
    previous_describer = image_generation_service.set_picture_describer(describer)
    try:
        return _render_scene_from_record(ctx=ctx, request=request, is_object_check_on=False, is_open_only=True)
    finally:
        image_generation_service.set_picture_describer(previous_describer)


def render_scene_from_record(ctx: RunContext,
                             request: AttemptRequest,
                             is_object_check_on: bool = True) -> dict | None:
    """Compile and render the scene's record on disk into its folder; give me the render's outcome, or None when the
    record is missing, does not parse or does not compile (the validator names why). The model calls are the picture
    writer and critic for each picture to be drawn, and a moving scene's object check; both are skipped when
    `is_object_check_on` is False (`render-scene` without `--review`, which promises no model call: it had asked the
    MacBook's model and refused a scene it never rendered), and pictures described earlier keep their description."""

    # every picture drawn while this scene compiles is first described by the picture writer and judged by its critic
    describer = picture_prompt_service.build_describer(ctx=ctx, scene_id=request.inputs["slug"],
                                                       can_call_model=is_object_check_on)
    previous_describer = image_generation_service.set_picture_describer(describer)
    try:
        return _render_scene_from_record(ctx=ctx, request=request, is_object_check_on=is_object_check_on)
    finally:
        image_generation_service.set_picture_describer(previous_describer)


def review_rendered_scene(ctx: RunContext,
                          request: AttemptRequest,
                          outcome: dict) -> None:
    """Ask the reviewer about a rendered scene, unless a code check already refuses the render."""

    if not outcome["ok"]:
        return
    scene_timing = request.inputs["timing"]
    scene_dir = build_scene_dir(ctx, request.inputs["slug"])
    # the reviewer is the costly check: a scene whose text the layout check refuses is redone anyway, so its stills
    # are not worth a review; a soft finding (a text that leaves too soon to be read) leaves the scene standing, so the
    # reviewer still looks at it
    if not scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px).is_acceptable:
        ctx.log.info("      review    skipped: the text check refuses this render first")
        return
    if not scene_validator.is_clip_length_right(outcome["media"]["video"]["frames"], config.settings.video.fps,
                                                float(scene_timing["duration"])):
        ctx.log.info("      review    skipped: the clip's length check refuses this render first")
        return
    _review_scene(ctx, scene_dir, scene_timing, request)


def copy_scene_to_edits(ctx: RunContext,
                        slug: str,
                        stamp: str) -> Path:
    """Keep the scene's current folder and its record under `05_scenes/_edits/<slug>-<stamp>/` before it is rendered
    again, so the render it replaces is never lost; give me that folder."""

    edits_root = ctx.paths.output_root / output_contract.SCENES_DIR_NAME / EDITS_DIR_NAME
    keep_dir = edits_root / f"{slug}-{stamp}"
    copy_number = 1
    while keep_dir.exists():                                  # two edits within one second each keep their own copy
        copy_number += 1
        keep_dir = edits_root / f"{slug}-{stamp}-{copy_number}"
    scene_dir = build_scene_dir(ctx, slug)
    if scene_dir.is_dir():
        folder_copy_utils.copy_folder(source=scene_dir, target=keep_dir)
    keep_dir.mkdir(parents=True, exist_ok=True)
    record_path = record_file_service.build_record_path(ctx.paths, slug)
    if record_path.is_file():
        shutil.copyfile(record_path, keep_dir / record_path.name)

    return keep_dir


def build_scene(ctx: RunContext,
                request: AttemptRequest) -> None:
    """Turn the record this attempt's call wrote into the scene's files; every outcome is written for the validator."""

    # a repair whose edits were refused left the last spec as it was: drawing it again takes minutes and changes nothing
    if (build_scene_dir(ctx, request.inputs["slug"]) / scene_validator.EDIT_REPORT_FILE).is_file():
        ctx.log.info("      render    skipped: the repair's edits were refused, the spec is unchanged")
        return
    outcome = render_scene_from_record(ctx, request)
    if outcome is None or not config.settings.render.is_review_on:
        return
    review_rendered_scene(ctx, request, outcome)
