"""A scene drawn on another machine: its pictures are named by their place there, and the drawing that comes back is taken by the next build."""

import contextlib
import io
import json
import sys
import tarfile
import tempfile
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

from support import harness

import config

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "scripts"))

import draw_container_scenes_here  # noqa: E402
import draw_scenes_elsewhere  # noqa: E402
from steps import scene_build_service  # noqa: E402
from validators import scene_validator  # noqa: E402

REMOTE_SCENE = PureWindowsPath("D:\\draw\\jobs\\s01")


def _make_scene(root: Path) -> tuple[Path, dict]:
    """A scene's folder as a build leaves it after it opened the page, with one picture; give me the folder and the timeline."""

    scene_dir = root / "video-1" / "05_scenes" / "s01-the-ride"
    scene_dir.mkdir(parents=True)
    picture = root / "face.jpg"
    picture.write_bytes(b"a picture")
    timeline = {"template": "highway_photo", "scene": "s01-the-ride", "duration": 2.0,
                "data": {"photos": [{"id": "face", "src": str(picture), "caption": "Dennis Hopper"}]}}
    (scene_dir / "web-timeline.json").write_text(json.dumps({**timeline, "openOnly": True}), encoding="utf-8")
    (scene_dir / "web-style.json").write_text("{}", encoding="utf-8")

    return scene_dir, timeline


def test_a_packed_scene_names_its_pictures_by_their_place_on_the_other_machine():
    with tempfile.TemporaryDirectory() as folder:
        scene_dir, _ = _make_scene(Path(folder))
        packed = draw_scenes_elsewhere._pack_scene(scene_dir=scene_dir, remote_scene=REMOTE_SCENE)
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        sent = json.loads(archive.extractfile("web-timeline.json").read())
        photo = sent["data"]["photos"][0]
        picture_name = PureWindowsPath(photo["src"]).name
        picture_bytes = archive.extractfile(picture_name).read()

    harness.check("the picture is named in the scene's folder there", PureWindowsPath(photo["src"]).parent == REMOTE_SCENE, photo["src"])
    harness.check("the picture itself is sent", picture_bytes == b"a picture", str(picture_bytes))
    harness.check("words stay as they are", photo["caption"] == "Dennis Hopper", photo["caption"])
    harness.check("the scene is drawn, not only opened", "openOnly" not in sent, str(sent))


def test_a_scene_the_build_only_measured_is_drawn_elsewhere_defect():
    # Defect: the build came to open a scene's page under another mark, `layoutOnly`, and a scene sent to another machine kept it: that
    # machine made no video, and the build looked for the drawing under another name. Fix: both marks are taken out in one place.
    with tempfile.TemporaryDirectory() as folder:
        scene_dir, timeline = _make_scene(Path(folder))
        opened_text = json.dumps({**timeline, "layoutOnly": True})
        (scene_dir / "web-timeline.json").write_text(opened_text, encoding="utf-8")
        packed = draw_scenes_elsewhere._pack_scene(scene_dir=scene_dir, remote_scene=REMOTE_SCENE)
        read_folder = scene_build_service.find_drawing_folder(scene_build_service.read_opened_timeline(opened_text))
        right_folder = scene_build_service.find_drawing_folder(timeline)
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        sent = json.loads(archive.extractfile("web-timeline.json").read())

    harness.check("the sent scene is drawn, not only measured", "layoutOnly" not in sent, str(sent))
    harness.check("its drawing stands where the build looks", read_folder == right_folder, f"{read_folder} {right_folder}")


def test_a_containers_scene_finds_its_files_here_and_keeps_its_drawings_name():
    timeline = {"template": "stage_3d", "duration": 2.0, "data": {"objects": [{"id": "jaw", "src": "/app/output/cave/full/video-3/00_resources/jaw.stl"}],
                                                                   "backdrop": "/app/assets/fonts/none.ttf", "when": "June 2026"}}
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as other_folder:
        for each in (folder, other_folder):
            jaw = Path(each) / "output/cave/full/video-3/00_resources/jaw.stl"
            jaw.parent.mkdir(parents=True)
            jaw.write_bytes(b"a jaw")
        placed = draw_container_scenes_here.place_files_here(value=timeline, build_folder=Path(folder))
        placed_elsewhere = draw_container_scenes_here.place_files_here(value=timeline, build_folder=Path(other_folder))
        is_jaw_here = Path(placed["data"]["objects"][0]["src"]).read_bytes() == b"a jaw"
        name_list = [scene_build_service.find_drawing_folder(each).name for each in (placed, placed_elsewhere)]

    harness.check("the build's files to fetch are found", draw_container_scenes_here.list_build_files(timeline) == ["/app/output/cave/full/video-3/00_resources/jaw.stl"])
    harness.check("a build's file is read in the folder it was fetched to", is_jaw_here, str(placed))
    harness.check("the program's own file is read in this program", placed["data"]["backdrop"] == str(config.PLAYBOOK_ROOT / "assets/fonts/none.ttf"), str(placed))
    harness.check("words stay as they are", placed["data"]["when"] == "June 2026")
    harness.check("the drawing has the same name wherever the file lies", name_list[0] == name_list[1], str(name_list))
    harness.check("the 3D stage is drawn where a graphics card is", draw_container_scenes_here.needs_graphics_card("stage_3d"))
    harness.check("a film reel is left to the build", not draw_container_scenes_here.needs_graphics_card("film_reel"))


def test_a_containers_closing_photo_brings_its_cut_out_person_defect():
    # Defect: a photo whose person comes forward failed to draw here, or was drawn with another cut-out than the build's, so the build did
    # not take it. Fix: what the build cut out is fetched with its pictures.
    cutout = "/app/.cache/cutouts/4410-server.png"
    timeline = {"template": "depth_photo", "data": {"src": "/app/output/pill/full/video-1/00_resources/hiker.jpg", "cutout": {"src": cutout}}}
    placed = draw_container_scenes_here.place_files_here(value=timeline, build_folder=Path("/fetched"))

    harness.check("the cut-out is fetched", cutout in draw_container_scenes_here.list_build_files(timeline))
    harness.check("the page reads the fetched one", placed["data"]["cutout"]["src"] == "/fetched/.cache/cutouts/4410-server.png", str(placed))


def test_a_named_scene_the_container_has_drawn_is_passed_over_defect():
    # Defect: asked for all scenes of a second version, the drawing stopped at the first one the build still had from its first version,
    # and no other scene was drawn here. Fix: a named scene the build did not open is said and passed over.
    drawn_list = []
    real_run, real_draw, real_argv = draw_container_scenes_here._run_there, draw_container_scenes_here._draw_scene, sys.argv
    scenes_dir = "/app/output/fire/full/video-2/05_scenes"
    draw_container_scenes_here._run_there = lambda container_command, args: f"{scenes_dir}/s02-taken-fire/open-timeline.json\n".encode()
    draw_container_scenes_here._draw_scene = lambda scene_name, there_dir, args: drawn_list.append(scene_name) is None
    sys.argv = ["draw_container_scenes_here.py", "me@there", "/videos", "fire", "2", "s09-the-question", "s02-taken-fire"]
    try:
        exit_code = draw_container_scenes_here.main()
    finally:
        draw_container_scenes_here._run_there, draw_container_scenes_here._draw_scene, sys.argv = real_run, real_draw, real_argv

    harness.check("only the scene the build opened is drawn", drawn_list == ["s02-taken-fire"], str(drawn_list))
    harness.check("a scene the build has already is no failure", exit_code == 0, str(exit_code))


def test_a_scene_is_left_to_the_build_when_this_disk_is_nearly_full_defect():
    # Defect: scenes were drawn here on a disk with no room left; each one failed halfway with "no space left on device", after it had taken
    # the last room from everybody else's work. Fix: the free room is read before each scene, and without enough the build draws it.
    drawn_list = []
    real_run, real_draw, real_argv = draw_container_scenes_here._run_there, draw_container_scenes_here._draw_scene, sys.argv
    real_usage = draw_container_scenes_here.shutil.disk_usage
    scenes_dir = "/app/output/dots/full/video-1/05_scenes"
    free_mb_list = [900, 120]
    draw_container_scenes_here._run_there = lambda container_command, args: f"{scenes_dir}/s01/open-timeline.json\n{scenes_dir}/s02/open-timeline.json\n".encode()
    draw_container_scenes_here._draw_scene = lambda scene_name, there_dir, args: drawn_list.append(scene_name) is None
    draw_container_scenes_here.shutil.disk_usage = lambda path: SimpleNamespace(free=free_mb_list.pop(0) * 1024 * 1024)
    sys.argv = ["draw_container_scenes_here.py", "me@there", "/videos", "dots", "1"]
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            exit_code = draw_container_scenes_here.main()
    finally:
        draw_container_scenes_here._run_there, draw_container_scenes_here._draw_scene, sys.argv = real_run, real_draw, real_argv
        draw_container_scenes_here.shutil.disk_usage = real_usage

    harness.check("the scene with room is drawn, the one without is not", drawn_list == ["s01"], str(drawn_list))
    harness.check("the free room is said", "s02: left to the build, since this disk has only 120 MB free" in printed.getvalue(), printed.getvalue())
    harness.check("the scene counts as not drawn", exit_code == 1, str(exit_code))


def test_the_other_machine_gets_the_libraries_the_pages_load_defect():
    # Defect: every scene failed on a machine whose folder held Playwright alone ("gsap is not defined").
    # Fix: the first call sends each library a page names, beside the fonts and surfaces.
    real_asset_list = draw_scenes_elsewhere.ASSET_FOLDER_LIST
    draw_scenes_elsewhere.ASSET_FOLDER_LIST = []
    try:
        packed = draw_scenes_elsewhere._pack_program(is_with_assets=True)
        packed_plain = draw_scenes_elsewhere._pack_program(is_with_assets=False)
    finally:
        draw_scenes_elsewhere.ASSET_FOLDER_LIST = real_asset_list
    with tarfile.open(fileobj=io.BytesIO(packed)) as archive:
        name_set = set(archive.getnames())
    with tarfile.open(fileobj=io.BytesIO(packed_plain)) as archive:
        plain_name_set = set(archive.getnames())

    for library_file in ("node_modules/gsap/dist/gsap.min.js", "node_modules/three/build/three.module.js"):
        harness.check(f"{library_file} is sent with the assets", library_file in name_set, f"{len(name_set)} files")
        harness.check(f"{library_file} is not sent again without them", library_file not in plain_name_set, f"{len(plain_name_set)} files")


def test_the_next_build_takes_the_drawing_that_came_back():
    real_cache_dir = scene_build_service.RENDER_CACHE_DIR
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        draw_scenes_elsewhere._add_text(archive=archive, name=scene_validator.LAYOUT_REPORT_FILE, text="{}")
        draw_scenes_elsewhere._add_text(archive=archive, name="video.mp4", text="the drawn clip")
    with tempfile.TemporaryDirectory() as folder:
        scene_build_service.RENDER_CACHE_DIR = Path(folder) / "render"
        try:
            scene_dir, timeline = _make_scene(Path(folder))
            draw_scenes_elsewhere._keep_drawing(target=scene_build_service.find_drawing_folder(timeline),
                                                archive_bytes=buffer.getvalue(),
                                                build_name="video-1")
            outcome = scene_build_service._render_with_cache(scene_dir=scene_dir, timeline=timeline, custom_code=None)
            clip = (scene_dir / "video.mp4").read_text(encoding="utf-8")
        finally:
            scene_build_service.RENDER_CACHE_DIR = real_cache_dir

    harness.check("the build draws nothing and takes it", outcome.get("reusedFrom") == "video-1", str(outcome))
    harness.check("the clip is the one that came back", clip == "the drawn clip", clip)
