"""A full video build draws again only the scenes whose drawing depends on something that changed: a scene whose spec,
timing, resource files, template page, renderer code and look are the same as in an earlier build of the project is
copied from that build, and the build's log says which one."""

import os
import struct
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

try:
    import fcntl                      # Windows has none, and there the copy is a plain one
except ImportError:
    fcntl = None

from support import harness

from cli import build_command
from steps import scene_build_service
from services import scene_render_service
from validators import scene_validator

SLUG = "s03-the-test"
MAC_READ_PLACE_COMMAND = 49           # F_LOG2PHYS of macOS: where on the disk the file's bytes lie
PLACE_ANSWER = struct.Struct("=Iqq")  # its answer: flags, length, place
PAGE_WITHOUT_SEED = "<p>a page that draws from its data only</p>"
PAGE_WITH_SCENE_NAME = "<p>mark.stroke = BrushKit.buildUnderlineStroke(mark.box, brushWidth, `${timeline.scene}:${order}`);</p>"
PAGE_WITH_SEED = "<p>const boardRandom = makeRandom(`board:${timeline.videoSeed || \"\"}`);</p>"


def _write_page(web_dir: Path,
                template: str,
                text: str) -> None:
    (web_dir / "templates").mkdir(parents=True, exist_ok=True)
    (web_dir / "templates" / f"{template}.html").write_text(text, encoding="utf-8")


def _make_scene_dir(root: Path,
                    run_name: str,
                    resource_bytes: bytes) -> tuple[Path, Path]:
    """A build's run folder as the program makes it: the scene's folder under `05_scenes/` and one recording the
    scene shows under `00_resources/`; give me both."""

    scene_dir = root / run_name / "05_scenes" / SLUG
    scene_dir.mkdir(parents=True)
    resource = root / run_name / "00_resources" / "recording-04cfa5a4eb7c2a5c.mp4"
    resource.parent.mkdir(parents=True)
    resource.write_bytes(resource_bytes)

    return scene_dir, resource


def _build_timeline(run_name: str,
                    resource: Path,
                    template: str,
                    jump_to: float = 33.0,
                    slug: str = SLUG) -> dict:
    """A scene's timeline as `_render_scene_from_record` writes it: the scene's numbered name, the video's name as the
    seed and the recording's full path in the run's own folder."""

    return {"template": template, "scene": slug, "videoSeed": run_name,
            "data": {"clips": [{"src": str(resource), "jump_to": jump_to}], "title": "Sock Panic"}}


def _render_two_builds(template: str,
                       page_text: str,
                       second_resource_bytes: bytes = b"the recording",
                       second_jump_to: float = 33.0,
                       second_slug: str = SLUG) -> tuple[list, dict, dict]:
    """Draw one scene as build `video-19` and again as build `video-20` through the render cache, with the renderer
    stood in for; give me the renders that happened and both outcomes."""

    real_render, real_cache_dir = scene_render_service.render_scene, scene_build_service.RENDER_CACHE_DIR
    real_web_dir = scene_build_service.WEB_RENDERER_DIR
    render_list = []

    def render_with_files(timeline_path: Path,
                          scene_dir: Path,
                          custom_code_path: Path | None = None) -> dict:
        render_list.append(scene_dir.parent.parent.name)
        for name in ("video.mp4", scene_validator.LAYOUT_REPORT_FILE):
            (scene_dir / name).write_text("{}", encoding="utf-8")

        return {"ok": True, "exitCode": 0, "seconds": 43.6, "error": ""}

    web_dir = Path(tempfile.mkdtemp())
    _write_page(web_dir=web_dir, template=template, text=page_text)
    scene_render_service.render_scene = render_with_files
    scene_build_service.RENDER_CACHE_DIR = Path(tempfile.mkdtemp())
    scene_build_service.WEB_RENDERER_DIR = web_dir
    try:
        root = Path(tempfile.mkdtemp())
        first_dir, first_resource = _make_scene_dir(root=root, run_name="video-19", resource_bytes=b"the recording")
        second_dir, second_resource = _make_scene_dir(root=root, run_name="video-20",
                                                      resource_bytes=second_resource_bytes)
        first = scene_build_service._render_with_cache(
            scene_dir=first_dir, timeline=_build_timeline("video-19", first_resource, template), custom_code=None)
        second = scene_build_service._render_with_cache(
            scene_dir=second_dir,
            timeline=_build_timeline("video-20", second_resource, template, jump_to=second_jump_to, slug=second_slug),
            custom_code=None)
    finally:
        scene_render_service.render_scene, scene_build_service.RENDER_CACHE_DIR = real_render, real_cache_dir
        scene_build_service.WEB_RENDERER_DIR = real_web_dir

    return render_list, first, second


def test_a_scene_nothing_changed_in_is_copied_from_the_build_before_it_defect():
    # Defect: a full video drew all 13 scenes again in 23 minutes although only scene 4 had changed, because the render
    # cache's key held the video's name and the recording's path inside that video's folder, so no scene of a new build
    # matched an earlier build's. Fix: the key holds the recording's file contents and no build name unless the page uses it.
    render_list, first, second = _render_two_builds(template="screen_recording", page_text=PAGE_WITHOUT_SEED)
    harness.check("the scene is drawn once, in the first build", render_list == ["video-19"], str(render_list))
    harness.check("the second build's scene comes from the first build's clip",
                  (first["fromCache"], second["fromCache"], second.get("reusedFrom")) == (False, True, "video-19"),
                  str((first, second)))


def test_a_scene_that_only_moved_one_place_up_is_copied_from_the_build_before_it_defect():
    # Defect: one scene was taken out of an 11-minute video, and the next build drew all the scenes after it again in
    # about 30 minutes: each one's numbered name had changed ("s03-where-it-is" became "s02-where-it-is"), and the render
    # cache's key held that name. Fix: the key holds the scene's name only for a page that draws from it.
    render_list, _, second = _render_two_builds(template="screen_recording", page_text=PAGE_WITHOUT_SEED,
                                                second_slug="s02-the-test")
    harness.check("the scene is drawn once, though its number changed", render_list == ["video-19"], str(render_list))
    harness.check("the moved scene comes from the first build's clip",
                  (second["fromCache"], second.get("reusedFrom")) == (True, "video-19"), str(second))


def test_a_scene_whose_page_draws_from_its_name_is_drawn_again_under_another_name():
    render_list, _, second = _render_two_builds(template="brush_photo", page_text=PAGE_WITH_SCENE_NAME,
                                                second_slug="s02-the-test")
    harness.check("a brush stroke's shape comes from the scene's name, so the renamed scene is drawn again",
                  render_list == ["video-19", "video-20"] and second["fromCache"] is False, str((render_list, second)))


def test_a_scene_whose_recording_file_changed_is_drawn_again():
    render_list, _, second = _render_two_builds(template="screen_recording", page_text=PAGE_WITHOUT_SEED,
                                                second_resource_bytes=b"another recording")
    harness.check("a recording with other bytes under the same name is drawn again",
                  render_list == ["video-19", "video-20"] and second["fromCache"] is False, str((render_list, second)))


def test_a_scene_whose_spec_changed_is_drawn_again():
    render_list, _, second = _render_two_builds(template="screen_recording", page_text=PAGE_WITHOUT_SEED,
                                                second_jump_to=34.0)
    harness.check("a clip that starts at another second is drawn again",
                  render_list == ["video-19", "video-20"] and second["fromCache"] is False, str((render_list, second)))


def test_a_scene_whose_page_draws_from_the_video_name_is_drawn_again_in_another_video():
    render_list, _, second = _render_two_builds(template="chalkboard", page_text=PAGE_WITH_SEED)
    harness.check("the chalkboard's surface comes from the video's name, so another video's scene is drawn again",
                  render_list == ["video-19", "video-20"] and second["fromCache"] is False, str((render_list, second)))


def test_a_custom_scene_is_drawn_again_in_another_video():
    render_list, _, second = _render_two_builds(template="custom", page_text=PAGE_WITHOUT_SEED)
    harness.check("custom code may read the video's name, so it is never reused from another video",
                  render_list == ["video-19", "video-20"] and second["fromCache"] is False, str((render_list, second)))


def test_a_clip_made_before_the_cache_named_its_build_says_so():
    real_cache_dir = scene_build_service.RENDER_CACHE_DIR
    scene_build_service.RENDER_CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        scene_dir = Path(tempfile.mkdtemp()) / "video-20" / "05_scenes" / SLUG
        scene_dir.mkdir(parents=True)
        timeline = {"template": "screen_recording", "scene": SLUG}
        key = scene_build_service._build_cache_key(timeline=timeline, custom_code=None)
        entry = scene_build_service.RENDER_CACHE_DIR / key
        entry.mkdir(parents=True)
        (entry / "video.mp4").write_text("{}", encoding="utf-8")
        (entry / scene_validator.LAYOUT_REPORT_FILE).write_text("{}", encoding="utf-8")
        outcome = scene_build_service._render_with_cache(scene_dir=scene_dir, timeline=timeline, custom_code=None)
    finally:
        scene_build_service.RENDER_CACHE_DIR = real_cache_dir
    harness.check("an entry with no build name is reused as an earlier build's",
                  (outcome["fromCache"], outcome["reusedFrom"]) == (True, "an earlier build"), str(outcome))


def _read_place_on_disk(path: Path) -> int:
    """Give me the place on the Mac's disk where the file's first bytes lie; two files that share their space have the same."""

    with open(path, "rb") as file:
        os.fsync(file.fileno())
        answer = fcntl.fcntl(file.fileno(), MAC_READ_PLACE_COMMAND, bytes(PLACE_ANSWER.size))

    return PLACE_ANSWER.unpack(answer)[2]


def test_a_reused_scene_takes_no_second_place_on_the_disk_defect():
    # Defect: every drawn scene lay twice on the disk, in the video's folder and in the cache; the disk ran full, and a
    # build that had drawn all its scenes stopped while it put them together.
    # Fix: on a Mac the cache and the video's folder share the scene's space; elsewhere the copy is a plain one.
    real_cache_dir = scene_build_service.RENDER_CACHE_DIR
    scene_build_service.RENDER_CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        scene_dir = Path(tempfile.mkdtemp()) / "video-20" / "05_scenes" / SLUG
        scene_dir.mkdir(parents=True)
        timeline = {"template": "screen_recording", "scene": SLUG}
        entry = scene_build_service.RENDER_CACHE_DIR / scene_build_service._build_cache_key(timeline=timeline, custom_code=None)
        entry.mkdir(parents=True)
        (entry / "video.mp4").write_bytes(os.urandom(1_000_000))
        (entry / scene_validator.LAYOUT_REPORT_FILE).write_text("{}", encoding="utf-8")
        scene_build_service._render_with_cache(scene_dir=scene_dir, timeline=timeline, custom_code=None)
    finally:
        scene_build_service.RENDER_CACHE_DIR = real_cache_dir

    kept, copy = entry / "video.mp4", scene_dir / "video.mp4"
    harness.check("the copy is the same clip", copy.read_bytes() == kept.read_bytes(), "")
    if sys.platform == "darwin":
        harness.check("both lie at one place", _read_place_on_disk(path=copy) == _read_place_on_disk(path=kept), "")
    copy.write_bytes(b"drawn again")
    harness.check("a change of the copy leaves the kept clip alone", kept.stat().st_size == 1_000_000, str(kept.stat().st_size))


def test_no_file_outside_a_template_page_reads_the_video_name():
    # the render cache leaves the video's name out of a scene's key unless the scene's own page reads it, so the shared
    # kit, the runner and the Manim side must never read it themselves
    reader_list = []
    for path in [*scene_render_service.RENDERER_DIR.glob("*.py"), *scene_build_service.WEB_RENDERER_DIR.rglob("*")]:
        if path.suffix not in scene_build_service.WEB_RENDERER_SUFFIXES | {".py"} or path.is_dir():
            continue
        if scene_build_service.WEB_TEMPLATES_DIR_NAME in path.parent.parts and path.suffix == ".html":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            is_comment = line.strip().startswith(("//", "#", "*", "/*"))
            is_log_line = "console.log(" in line                # the runner names the scene in its log, which draws nothing
            if not is_comment and ("videoSeed" in line or ("timeline.scene" in line and not is_log_line)):
                reader_list.append(f"{path.name}: {line.strip()}")
    harness.check("only template pages read the video's name and the scene's name", reader_list == [], str(reader_list))


class _Log:
    """The run's log, keeping every line it is given."""

    def __init__(self) -> None:
        self.line_list: list[str] = []

    def info(self, text: str) -> None:
        self.line_list.append(text)


def test_the_build_log_says_which_scene_was_reused_from_which_video():
    real_render, real_validate = scene_build_service.render_scene_from_record, build_command.validation_service.validate_rerendered_scene
    real_job = build_command.work_one_node.build_scene_job
    log = _Log()
    store = SimpleNamespace(set_item_status=lambda *args, **kwargs: None)
    ctx = SimpleNamespace(repository=Path("."), module="00_input.json", paths=None, ignore=None, store=store, log=log)
    build_command.work_one_node.build_scene_job = lambda ctx, slug: SimpleNamespace(inputs={})
    scene_build_service.render_scene_from_record = lambda ctx, request, is_object_check_on: {
        "ok": True, "fromCache": True, "reusedFrom": "video-19"}
    build_command.validation_service.validate_rerendered_scene = lambda ctx, request: SimpleNamespace(
        findings=[], is_acceptable=True)
    try:
        is_accepted = build_command._render_scene(ctx, SLUG, position=3)
    finally:
        scene_build_service.render_scene_from_record = real_render
        build_command.validation_service.validate_rerendered_scene = real_validate
        build_command.work_one_node.build_scene_job = real_job
    harness.check("the scene is accepted", is_accepted is True)
    harness.check("the log says scene 3 was reused from video-19",
                  "      scene 3 reused from video-19" in log.line_list, str(log.line_list))
