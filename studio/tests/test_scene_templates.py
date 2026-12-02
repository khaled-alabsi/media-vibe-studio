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
