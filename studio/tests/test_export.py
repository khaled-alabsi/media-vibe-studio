"""Feature: way A, export for the agent: the project becomes the request folder d2v and the media-vibe-studio skill read."""

import json
import zipfile
import io

import pytest

import export_service
import project_store
import repo_paths
import scene_preview_service  # noqa: F401  puts d2v's packages on the path
from services import request_folder_service  # d2v's own reader of a request folder


def _make_two_scene_project(projects_dir) -> dict:
    """The opening card, and a pie scene built from the tool's own example, with words, moods and an action."""

    project = project_store.create_project(projects_dir=projects_dir, project_name="Visits by city", kind="short",
                                           owner="admin")
    project["scenes"][0]["animations"] = [{"words": "Welcome to the visits report.", "mood": "happy",
                                      "events": [{"action": "show", "targets": []}]}]
    contract = json.loads((repo_paths.TEMPLATES_DIR / "pie.contract.json").read_text(encoding="utf-8"))
    animation_count = max(event["animation"] for event in contract["example"]["events"])
    animation_list = [{"words": f"Animation {number} of the pie says one thing.", "mood": "serious", "events": []}
                 for number in range(1, animation_count + 1)]
    for event in contract["example"]["events"]:
        animation_list[event["animation"] - 1]["events"].append({key: value for key, value in event.items() if key != "animation"})
    project["scenes"].append({"id": "scene-2", "title": "A pie of visits", "template": "pie",
                              "data": contract["example"]["data"], "animations": animation_list,
                              "avatar": {"shape": "circle", "corner": "top-right", "size": "small", "face": "young-woman"}})

    return project


def test_the_export_is_a_request_folder_d2v_reads_with_the_owners_choices(tmp_path):
    project = _make_two_scene_project(projects_dir=tmp_path)

    result = export_service.export_project(projects_dir=tmp_path, project=project)

    request = request_folder_service.read_request(folder=tmp_path / "visits-by-city" / "request")
    assert result["sceneCount"] == 2
    assert result["files"] == ["request.md", "studio-project.json"]
    assert request["language"] == "en"
    assert "Visits by city" in request["idea"]
    assert request["durationSeconds"] > 0
    script_text = request["sections"]["scriptwriter"]
    assert "Welcome to the visits report. [said happy]" in script_text
    assert "Animation 1 of the pie says one thing. [said serious]" in script_text
    director_text = request["sections"]["director"]
    assert "1. Visits by city: chapter" in director_text and "2. A pie of visits: pie" in director_text
    assert "circle, top-right, small, face young-woman" in director_text
    designer_text = request["sections"]["sceneDesigner"]
    assert "### Scene 2: A pie of visits (pie)" in designer_text
    assert '"slices"' in designer_text            # the pie's content is in the request as the owner filled it


def test_the_whole_project_travels_with_the_request_under_a_name_d2v_does_not_read_as_its_own(tmp_path):
    project = _make_two_scene_project(projects_dir=tmp_path)

    export_service.export_project(projects_dir=tmp_path, project=project)

    folder = tmp_path / "visits-by-city" / "request"
    assert json.loads((folder / "studio-project.json").read_text(encoding="utf-8")) == project
    assert not (folder / "project.json").exists()    # d2v reads that name as a step-by-step project


def test_a_picture_of_the_owners_goes_into_resources_and_a_missing_one_is_named(tmp_path):
    project = _make_two_scene_project(projects_dir=tmp_path)
    project["scenes"][1]["data"] = {**project["scenes"][1]["data"], "logo": "resource:logo.png",
                                    "other": "resource:gone.png"}
    resource_dir = tmp_path / "visits-by-city" / "resources"
    resource_dir.mkdir()
    (resource_dir / "logo.png").write_bytes(b"png")

    result = export_service.export_project(projects_dir=tmp_path, project=project)

    assert "resources/logo.png" in result["files"]
    assert result["missingPictures"] == ["gone.png"]


def test_exporting_again_replaces_the_folder_so_nothing_old_is_left(tmp_path):
    project = _make_two_scene_project(projects_dir=tmp_path)
    export_service.export_project(projects_dir=tmp_path, project=project)
    old_file = tmp_path / "visits-by-city" / "request" / "old.txt"
    old_file.write_text("old", encoding="utf-8")

    export_service.export_project(projects_dir=tmp_path, project=project)

    assert not old_file.exists()


def test_the_zip_holds_the_request_folder_under_the_project_name(tmp_path):
    project = _make_two_scene_project(projects_dir=tmp_path)

    payload = export_service.build_export_zip(projects_dir=tmp_path, project=project)

    names = zipfile.ZipFile(io.BytesIO(payload)).namelist()
    assert "visits-by-city/request.md" in names and "visits-by-city/studio-project.json" in names


@pytest.mark.parametrize("words", ["", "   "])
def test_an_animation_with_no_words_asks_the_scriptwriter_for_a_sentence(tmp_path, words):
    project = _make_two_scene_project(projects_dir=tmp_path)
    project["scenes"][0]["animations"][0]["words"] = words

    markdown = export_service.build_request_markdown(project=project)

    assert "no words yet: write one sentence for this animation" in markdown
