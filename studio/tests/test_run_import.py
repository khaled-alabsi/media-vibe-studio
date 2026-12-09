"""Feature: a video made on the command line brought into the studio. Its run folder becomes a project with the scenes'
tools, content, words, moods and actions, and each photo is kept in the project's media with its credit, under a name a
sample keeps."""

import json
from pathlib import Path

import pytest

import credits_service
import project_store
import run_import_service
from studio_errors import StudioRequestError

PHOTO_BYTES = b"\xff\xd8\xff\xe0" + b"0" * 64             # the start of a JPEG is enough: the import only copies it
CREDIT = "Chuck Norris smiling | 2008 | Craig Michaud | CC BY 3.0 | https://commons.wikimedia.org/wiki/File:Norrishuckabee.JPG"


def _write_json(path: Path,
                content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")


def _make_run(tmp_path: Path,
              photo_name: str,
              is_photo_kept: bool) -> Path:
    """Give me a finished run folder of one upright scene that paints in `photo_name`, with the request's credits README."""

    request_dir = tmp_path / "input" / "who-is-test"
    (request_dir / "resources").mkdir(parents=True)
    (request_dir / "resources" / "README.md").write_text(f"# Pictures\n\n- `{photo_name}` | {CREDIT}\n", encoding="utf-8")
    run_dir = tmp_path / "output" / "who-is-test-v1"
    _write_json(path=run_dir / "00_input.json",
                content={"topic": "Who is Test Person? A short life", "language": "en", "request": {"folder": str(request_dir)}})
    _write_json(path=run_dir / "06_report.json", content={"media": {"video": {"width": 1080, "height": 1920}}})
    _write_json(path=run_dir / "02_script.json",
                content={"scenes": [{"id": "s01-the-man-behind-the-jokes",
                                     "animations": [{"text": "He was an actor.", "mood": "calm"},
                                                    {"text": "", "mood": "calm"}]}]})
    _write_json(path=run_dir / "items" / "s01-the-man-behind-the-jokes.json",
                content={"template": "brush_photo", "header": "",
                         "web_data": {"src": f"resource:{photo_name}", "spots": [{"id": "face", "x": 0.2}]},
                         "animations": [{"animation": 1, "events": [{"action": "paint_in", "targets": [], "at": None}]},
                                        {"animation": 2, "events": [{"action": "scribble_note", "targets": ["face"],
                                                                     "at": 0.4, "text": None}]}]})
    if is_photo_kept:
        (run_dir / "00_resources").mkdir()
        (run_dir / "00_resources" / photo_name).write_bytes(PHOTO_BYTES)

    return run_dir


def test_a_run_becomes_a_project_with_its_scene_words_actions_and_credited_photo(tmp_path):
    run_dir = _make_run(tmp_path=tmp_path, photo_name="norris-2008-huckabee-event.jpg", is_photo_kept=True)
    projects_dir = tmp_path / "projects"

    project = run_import_service.import_run_as_project(projects_dir=projects_dir, run_dir=run_dir, owner="admin",
                                                       voice="velvet:jane", project_name="")

    saved = json.loads((projects_dir / project["folder"] / "project.json").read_text(encoding="utf-8"))
    scene = saved["scenes"][0]
    picture = saved["pictures"][0]
    assert (saved["name"], saved["kind"], saved["voice"]) == ("Who is Test Person", "short", "velvet:jane")
    assert scene["template"] == "brush_photo" and scene["titleIsDefault"] is True and "titleLine" not in scene
    assert scene["data"]["src"] == f"resource:{picture['file']}" and scene["pictures"] == [picture["file"]]
    assert [animation["words"] for animation in scene["animations"]] == ["He was an actor.", ""]
    assert scene["animations"][0]["events"] == [{"action": "paint_in"}]
    assert scene["animations"][1]["events"] == [{"action": "scribble_note", "targets": ["face"], "at": 0.4}]
    assert scene["animations"][1]["seconds"] == run_import_service.SILENT_SECONDS
    assert picture["credit"] == CREDIT and picture["prompt"] == "norris-2008-huckabee-event.jpg"
    assert (projects_dir / project["folder"] / "media" / picture["file"]).read_bytes() == PHOTO_BYTES


def test_a_scene_keeps_the_headline_the_run_printed_and_a_scene_with_none_prints_none_defect(tmp_path):
    run_dir = _make_run(tmp_path=tmp_path, photo_name="caine-2002.jpg", is_photo_kept=True)
    item_file = run_dir / "items" / "s01-the-man-behind-the-jokes.json"
    item = json.loads(item_file.read_text(encoding="utf-8"))
    item_file.write_text(json.dumps({**item, "header": "Academy Awards", "header_line": "two Oscars"}), encoding="utf-8")

    project = run_import_service.import_run_as_project(projects_dir=tmp_path / "projects", run_dir=run_dir, owner="admin",
                                                       voice="velvet:jane", project_name="")

    scene = project["scenes"][0]
    assert (scene["title"], scene["titleIsDefault"], scene["titleLine"]) == ("Academy Awards", False, "two Oscars")


def test_an_imported_photo_is_kept_when_the_project_becomes_a_sample(tmp_path):
    run_dir = _make_run(tmp_path=tmp_path, photo_name="ryan-oklahoma-town-2017.jpg", is_photo_kept=True)
    projects_dir = tmp_path / "projects"
    project = run_import_service.import_run_as_project(projects_dir=projects_dir, run_dir=run_dir, owner="admin",
                                                       voice="velvet:jane", project_name="Who is Test")
    sample_dir = tmp_path / "sample"

    project_store.copy_made_files(source_dir=projects_dir / project["folder"], target_dir=sample_dir, project=project)

    assert (sample_dir / "media" / project["pictures"][0]["file"]).read_bytes() == PHOTO_BYTES


def test_the_credits_list_each_shown_photo_the_voice_engine_and_the_photos_with_no_credit(tmp_path):
    run_dir = _make_run(tmp_path=tmp_path, photo_name="norris-2008-huckabee-event.jpg", is_photo_kept=True)
    project = run_import_service.import_run_as_project(projects_dir=tmp_path / "projects", run_dir=run_dir, owner="admin",
                                                       voice="velvet:jane", project_name="")
    uncredited = {"file": "picture-0000000000000000.jpg", "prompt": "no-credit.jpg", "credit": ""}
    project["pictures"].append(uncredited)
    project["scenes"][0]["pictures"].append(uncredited["file"])

    credits = credits_service.build_credits(project=project)

    assert f"- {CREDIT}" in credits["text"]
    assert '- Narrator voice: VelvetVoice by Yatharth Sharma (CC BY 4.0), voice "Jane".' in credits["text"]
    assert credits["missing"] == ["no-credit.jpg"]


def test_a_run_whose_photo_is_missing_is_refused_by_the_photo_name(tmp_path):
    run_dir = _make_run(tmp_path=tmp_path, photo_name="lost-photo.jpg", is_photo_kept=False)

    with pytest.raises(StudioRequestError, match="lost-photo.jpg"):
        run_import_service.import_run_as_project(projects_dir=tmp_path / "projects", run_dir=run_dir, owner="admin",
                                                 voice="velvet:jane", project_name="")
