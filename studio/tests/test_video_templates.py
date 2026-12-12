"""Feature: start from a template. A video style can bring a template (`agent-context/styles/examples/<style>/template/`): every
user sees it on the start screen and starts their own project from it, and the template never changes."""

import json
import threading
from pathlib import Path

import pytest

import repo_paths
import studio_server
import thumbnail_service
import video_template_store
from studio_errors import StudioRequestError
from test_studio_server import USERS, _call, _log_in

ACTOR_STYLE = "who-is-actor"
SCENE_TITLE_CHARS = 48                                    # the limit the page's "Name in the scene list" box shows


def _read_template_files(style_name: str) -> dict[str, bytes]:
    folder = video_template_store.find_template_dir(style_name=style_name)

    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_every_template_folder_of_the_styles_is_listed_with_its_first_scene():
    template_list = video_template_store.list_templates()

    folder_name_list = sorted(file.parent.parent.name for file in (repo_paths.D2V_DIR / "agent-context" / "styles" / "examples").glob("*/template/project.json"))
    actor = next(entry for entry in template_list if entry["styleName"] == ACTOR_STYLE)
    content = json.loads((video_template_store.find_template_dir(style_name=ACTOR_STYLE) / "project.json").read_text(encoding="utf-8"))
    assert sorted(entry["styleName"] for entry in template_list) == folder_name_list
    assert actor["title"] == "Who is actor", "the card says what the video is; the row's heading says it is a template"
    assert actor["kind"] == "short" and actor["sceneCount"] == len(content["scenes"])
    assert actor["firstScene"] == content["scenes"][0] and actor["resolution"] == content["resolution"]


def test_starting_from_a_template_makes_the_users_own_project_with_every_scene_and_picture(tmp_path):
    before = _read_template_files(style_name=ACTOR_STYLE)

    first = video_template_store.start_from_template(projects_dir=tmp_path, style_name=ACTOR_STYLE, user_name="sara")
    second = video_template_store.start_from_template(projects_dir=tmp_path, style_name=ACTOR_STYLE, user_name="sara")

    content = json.loads(before["project.json"])
    media_name_set = {Path(name).name for name in before if Path(name).parent.name == "media"}
    copied_name_set = {file.name for file in (tmp_path / first["folder"] / "media").iterdir()}
    assert first["owner"] == "sara" and first["name"] == "Who is actor" and second["name"] == "Who is actor 2"
    assert first["scenes"] == content["scenes"]
    assert first["videoStyle"] == ACTOR_STYLE and first["concept"] == "who-is", "the build's checks of the style read these two"
    assert copied_name_set == media_name_set
    assert _read_template_files(style_name=ACTOR_STYLE) == before


def test_a_template_lists_every_file_its_scenes_use_and_its_scene_names_fit_defect():
    # the actor template's interview clip stood in red as "not in this project", and two scene names were over the page's limit
    # of 48 characters; the template now lists the clip beside its pictures, and the two names are shorter
    for entry in video_template_store.list_templates():
        template_dir = video_template_store.find_template_dir(style_name=entry["styleName"])
        content = json.loads((template_dir / "project.json").read_text(encoding="utf-8"))
        listed_name_set = {picture["file"] for picture in content["pictures"]}
        kept_name_set = {file.name for file in (template_dir / "media").iterdir()}
        long_title_list = [scene["title"] for scene in content["scenes"] if len(scene["title"]) > SCENE_TITLE_CHARS]
        assert listed_name_set == kept_name_set
        assert long_title_list == []


@pytest.mark.parametrize("style_name", ["no-such-style", "news", "..", "../who-is-actor"])
def test_a_style_with_no_template_and_a_name_that_climbs_out_are_refused(tmp_path, style_name):
    with pytest.raises(StudioRequestError, match="template"):
        video_template_store.start_from_template(projects_dir=tmp_path, style_name=style_name, user_name="sara")

    assert list(tmp_path.iterdir()) == []


def test_a_templates_picture_is_drawn_from_the_templates_own_media(tmp_path):
    item = {"videoTemplate": ACTOR_STYLE}

    picture_dir = thumbnail_service._find_picture_dir(item=item, projects_dir=tmp_path)

    assert picture_dir == video_template_store.find_template_dir(style_name=ACTOR_STYLE) / "media"


def test_the_page_lists_the_templates_and_starts_a_project_and_both_calls_need_a_login(tmp_path):
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(USERS), encoding="utf-8")
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()
    server = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=projects_dir, users_file=users_file)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    try:
        server_url = f"http://127.0.0.1:{server.server_address[1]}"
        cookie = _log_in(server_url=server_url, user_name="sara")
        listed_status, listed = _call(url=f"{server_url}/api/video-templates", cookie=cookie)
        started_status, started = _call(url=f"{server_url}/api/video-templates/{ACTOR_STYLE}/start", method="POST", body={}, cookie=cookie)
        opened_status, opened = _call(url=f"{server_url}/api/projects/{started['folder']}", cookie=cookie)
        missing_status, missing = _call(url=f"{server_url}/api/video-templates/news/start", method="POST", body={}, cookie=cookie)
        refused_list = _call(url=f"{server_url}/api/video-templates")[0]
        refused_start = _call(url=f"{server_url}/api/video-templates/{ACTOR_STYLE}/start", method="POST", body={})[0]
    finally:
        server.shutdown()
        server.server_close()

    assert listed_status == 200 and ACTOR_STYLE in [entry["styleName"] for entry in listed]
    assert started_status == 201 and started["owner"] == "sara"
    assert opened_status == 200 and opened["scenes"] == started["scenes"]
    assert missing_status == 400 and "template" in missing["error"]
    assert refused_list == 401 and refused_start == 401
