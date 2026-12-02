"""Feature: ready-made scenes sit in the studio beside its tools. The page lists them hottest first by a hidden score it
never sees, and using one copies its recordings into the project and gives the scene."""

import json

import pytest

import scene_template_service
import thumbnail_service
from studio_errors import StudioRequestError

SCENE = {"title": "Benchmarking", "template": "versus", "data": {"sides": []}, "animations": [], "pictures": ["recording-a.mp4"]}


def _write_template(root, folder: str, name: str, hot, files: tuple[str, ...] = ()) -> None:
    (root / folder).mkdir()
    for file_name in files:
        (root / folder / file_name).write_bytes(b"recording")
    template = {"name": name, "hint": f"about {name}", "scene": SCENE, "pictures": [{"file": file, "prompt": file} for file in files]}
    if hot is not None:
        template["hot"] = hot
    (root / folder / "template.json").write_text(json.dumps(template), encoding="utf-8")


@pytest.fixture
def templates(tmp_path, monkeypatch):
    root = tmp_path / "scene_templates"
    root.mkdir()
    monkeypatch.setattr(scene_template_service, "TEMPLATES_FOLDER", root)

    return root


def test_the_hottest_scene_comes_first_and_a_scene_with_no_score_counts_as_zero(templates):
    _write_template(templates, "cold", "Cold one", hot=None)
    _write_template(templates, "five", "Five", hot=5)
    _write_template(templates, "ten", "Ten", hot=10)
    _write_template(templates, "also-five", "Also five", hot=5)

    name_list = [entry["name"] for entry in scene_template_service.list_scene_templates()]

    assert name_list == ["Ten", "Also five", "Five", "Cold one"]


def test_the_hot_score_is_never_given_to_the_page(templates):
    _write_template(templates, "ten", "Ten", hot=10)

    (entry,) = scene_template_service.list_scene_templates()

    assert "hot" not in entry and "hot" not in json.dumps(entry)


def test_using_a_scene_copies_its_recordings_into_the_project_and_gives_the_scene_its_new_id(templates, tmp_path):
    _write_template(templates, "boards", "Boards", hot=10, files=("recording-a.mp4",))
    projects = tmp_path / "projects"
    (projects / "mine").mkdir(parents=True)

    made = scene_template_service.use_scene_template(projects_dir=projects, project_folder="mine", template_folder="boards",
                                                     scene_id="scene-7")

    assert (projects / "mine" / "media" / "recording-a.mp4").read_bytes() == b"recording"
    assert made["scene"]["id"] == "scene-7" and made["scene"]["template"] == "versus"
    assert made["pictures"] == [{"file": "recording-a.mp4", "prompt": "recording-a.mp4"}]


def test_a_saved_scene_comes_back_with_its_look_accent_and_recordings_and_starts_at_hot_zero(templates, tmp_path):
    projects = tmp_path / "projects"
    (projects / "mine" / "media").mkdir(parents=True)
    (projects / "mine" / "media" / "recording-a.mp4").write_bytes(b"recording")
    scene = {**SCENE, "id": "scene-3", "titleIsDefault": True}

    saved = scene_template_service.save_scene_as_template(
        projects_dir=projects, project_folder="mine", scene=scene, name="Light two boards", hint="Two boards in the light look",
        style="whiteboard", accent="#201a8a", picture_list=[{"file": "recording-a.mp4", "prompt": "haiku.mp4"}])

    assert saved == {"folder": "light-two-boards"}
    stored = json.loads((templates / "light-two-boards" / "template.json").read_text(encoding="utf-8"))
    assert stored["hot"] == 0 and stored["accent"] == "#201a8a"
    assert stored["scene"]["style"] == "whiteboard" and "id" not in stored["scene"] and "titleIsDefault" not in stored["scene"]
    assert (templates / "light-two-boards" / "recording-a.mp4").read_bytes() == b"recording"
    (entry,) = scene_template_service.list_scene_templates()
    assert entry["accent"] == "#201a8a" and entry["name"] == "Light two boards"
    made = scene_template_service.use_scene_template(projects_dir=projects, project_folder="mine",
                                                     template_folder="light-two-boards", scene_id="scene-9")
    assert made["accent"] == "#201a8a" and made["scene"]["style"] == "whiteboard"


def test_saving_under_a_name_already_taken_keeps_both_and_an_empty_name_is_refused(templates, tmp_path):
    projects = tmp_path / "projects"
    (projects / "mine" / "media").mkdir(parents=True)
    arguments = dict(projects_dir=projects, project_folder="mine", scene=SCENE, hint="", style="dark", accent="", picture_list=[])

    first = scene_template_service.save_scene_as_template(name="Boards", **arguments)
    second = scene_template_service.save_scene_as_template(name="Boards", **arguments)

    assert first["folder"] == "boards" and second["folder"] == "boards-2"
    with pytest.raises(StudioRequestError, match="name"):
        scene_template_service.save_scene_as_template(name="  ", **arguments)


def test_a_scene_nobody_made_is_refused_with_a_way_on(templates, tmp_path):
    with pytest.raises(StudioRequestError, match="Reload the page"):
        scene_template_service.use_scene_template(projects_dir=tmp_path, project_folder="mine", template_folder="nothing",
                                                  scene_id="scene-1")


def test_a_ready_made_scenes_picture_is_drawn_with_its_own_recordings_defect(templates, tmp_path):
    # The defect: the picture of a ready-made scene with a recording was blank in the picker, because thumbnails read a
    # scene's recordings only from a project's media folder, and a scene not yet in a project has none.
    _write_template(templates, "boards", "Boards", hot=10, files=("recording-a.mp4",))

    picture_dir = thumbnail_service._find_picture_dir(item={"sceneTemplate": "boards"}, projects_dir=tmp_path)

    assert picture_dir == templates / "boards"
    assert thumbnail_service._find_picture_dir(item={"sceneTemplate": "../boards"}, projects_dir=tmp_path) is None


def test_a_saved_scene_keeps_the_projects_music_and_gives_it_back(templates, tmp_path):
    projects = tmp_path / "projects"
    (projects / "mine" / "media").mkdir(parents=True)

    scene_template_service.save_scene_as_template(
        projects_dir=projects, project_folder="mine", scene={**SCENE, "id": "scene-3"}, name="Arcade", hint="", style="whiteboard",
        accent="", picture_list=[], music="arcade-8-bit-loop")

    (entry,) = scene_template_service.list_scene_templates()
    assert entry["music"] == "arcade-8-bit-loop"
    made = scene_template_service.use_scene_template(projects_dir=projects, project_folder="mine", template_folder="arcade",
                                                     scene_id="scene-9")
    assert made["music"] == "arcade-8-bit-loop"
