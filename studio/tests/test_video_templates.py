"""Feature: start from a template. A video style can bring a template (`agent-context/styles/examples/<style>/template/`), and
each of its tastes one of its own (`.../<style>/tastes/<taste>/template/`): every user sees each on the start screen and starts
their own project from it, which names the template's style and taste, and the template never changes."""

import json
import shutil
import threading
from pathlib import Path

import pytest

import project_store
import repo_paths
import studio_server
import thumbnail_service
import video_template_store
from studio_errors import StudioRequestError
from test_studio_server import USERS, _call, _log_in

ACTOR_STYLE = "who-is-actor"
SCENE_TITLE_CHARS = 48                                    # the limit the page's "Name in the scene list" box shows
QUIET_TASTE = "quiet-room"                                # a taste of the actor style that brings its own template, only in the fixture
PLACE_STYLE = "who-is-place"                              # a style that brings only taste templates, in the fixture
PLACE_TASTE_LIST = ["horror", "vacation"]                 # the fixture's taste templates of that style


def _read_template_files(style_name: str,
                         taste_name: str = "") -> dict[str, bytes]:
    folder = video_template_store.find_template_dir(style_name=style_name, taste_name=taste_name)

    return {str(path.relative_to(folder)): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def _copy_template(target_dir: Path,
                   name: str) -> None:
    """Copy the actor template into `target_dir`, named `name` as its own template file would name it."""

    shutil.copytree(video_template_store.find_template_dir(style_name=ACTOR_STYLE), target_dir)
    project_file = target_dir / "project.json"
    content = json.loads(project_file.read_text(encoding="utf-8"))
    project_file.write_text(json.dumps({**content, "name": f"{name}{video_template_store.NAME_ENDING}"}), encoding="utf-8")


@pytest.fixture
def taste_examples(tmp_path, monkeypatch):
    """An examples folder as the styles keep it: the actor style with its own template and one taste's template, a style
    with only taste templates, a taste folder with no template and a style folder with no template at all."""

    examples_dir = tmp_path / "examples"
    _copy_template(target_dir=examples_dir / ACTOR_STYLE / "template", name="Who is actor")
    _copy_template(target_dir=examples_dir / ACTOR_STYLE / "tastes" / QUIET_TASTE / "template", name="Who is actor, in a quiet room")
    for taste_name in PLACE_TASTE_LIST:
        _copy_template(target_dir=examples_dir / PLACE_STYLE / "tastes" / taste_name / "template", name=f"Who is place, {taste_name}")
    (examples_dir / PLACE_STYLE / "tastes" / "special" / "notes").mkdir(parents=True)
    (examples_dir / "news" / "1-opening").mkdir(parents=True)
    monkeypatch.setattr(video_template_store, "EXAMPLES_DIR", examples_dir)

    return examples_dir


def test_every_template_folder_of_the_styles_and_their_tastes_is_listed_with_its_first_scene():
    template_list = video_template_store.list_templates()

    examples_dir = repo_paths.D2V_DIR / "agent-context" / "styles" / "examples"
    style_pair_list = [(file.parent.parent.name, "") for file in examples_dir.glob("*/template/project.json")]
    taste_pair_list = [(file.parents[3].name, file.parents[1].name) for file in examples_dir.glob("*/tastes/*/template/project.json")]
    actor = next(entry for entry in template_list if entry["styleName"] == ACTOR_STYLE and entry["tasteName"] == "")
    content = json.loads((video_template_store.find_template_dir(style_name=ACTOR_STYLE) / "project.json").read_text(encoding="utf-8"))
    assert sorted((entry["styleName"], entry["tasteName"]) for entry in template_list) == sorted(style_pair_list + taste_pair_list)
    assert actor["title"] == "Who is actor", "the card says what the video is; the row's heading says it is a template"
    assert actor["kind"] == "short" and actor["sceneCount"] == len(content["scenes"])
    assert actor["firstScene"] == content["scenes"][0] and actor["resolution"] == content["resolution"]


def test_a_tastes_template_is_its_own_card_and_a_style_with_only_taste_templates_shows_only_those(taste_examples):
    template_list = video_template_store.list_templates()

    card_list = [(entry["styleName"], entry["tasteName"], entry["title"]) for entry in template_list]
    assert card_list == [("who-is-actor", "", "Who is actor"),
                         ("who-is-actor", QUIET_TASTE, "Who is actor, in a quiet room"),
                         ("who-is-place", "horror", "Who is place, horror"),
                         ("who-is-place", "vacation", "Who is place, vacation")], \
        "each template is a card by its own name; a taste folder with no template and a style with none show no card"


def test_starting_from_a_tastes_template_makes_a_project_that_names_its_style_and_its_taste(taste_examples, tmp_path):
    projects_dir = tmp_path / "projects"
    before = _read_template_files(style_name=PLACE_STYLE, taste_name="vacation")

    project = video_template_store.start_from_template(projects_dir=projects_dir, style_name=PLACE_STYLE, taste_name="vacation",
                                                       user_name="sara")
    plain = video_template_store.start_from_template(projects_dir=projects_dir, style_name=ACTOR_STYLE, user_name="sara")

    media_name_set = {Path(name).name for name in before if Path(name).parent.name == "media"}
    saved = json.loads((projects_dir / project["folder"] / "project.json").read_text(encoding="utf-8"))
    assert project["name"] == "Who is place, vacation" and project["owner"] == "sara"
    assert (saved["videoStyle"], saved["taste"]) == (PLACE_STYLE, "vacation"), "the build reads the style and the taste from the project"
    assert {file.name for file in (projects_dir / project["folder"] / "media").iterdir()} == media_name_set
    assert (plain["videoStyle"], "taste" in plain) == (ACTOR_STYLE, False), "the style's own template makes a project with no taste"
    assert _read_template_files(style_name=PLACE_STYLE, taste_name="vacation") == before


def test_the_project_store_keeps_the_taste_wherever_it_keeps_the_style(taste_examples, tmp_path):
    projects_dir = tmp_path / "projects"
    project = video_template_store.start_from_template(projects_dir=projects_dir, style_name=PLACE_STYLE, taste_name="horror",
                                                       user_name="sara")

    saved = project_store.save_project(projects_dir=projects_dir, folder_name=project["folder"], project=project, user_name="sara")
    short = project_store.make_short_from_project(projects_dir=projects_dir, folder_name=project["folder"], scene_number_list=[1],
                                                  user_name="sara")
    loaded = project_store.load_project(projects_dir=projects_dir, folder_name=project["folder"], user_name="sara")

    for kept in (saved, short, loaded):
        assert (kept["videoStyle"], kept["taste"]) == (PLACE_STYLE, "horror")


@pytest.mark.parametrize("taste_name", ["no-such-taste", "special", "..", "../template", "Horror", "horror/../vacation"])
def test_a_taste_with_no_template_and_a_taste_name_that_climbs_out_are_refused(taste_examples, tmp_path, taste_name):
    projects_dir = tmp_path / "projects"

    with pytest.raises(StudioRequestError, match="template"):
        video_template_store.start_from_template(projects_dir=projects_dir, style_name=PLACE_STYLE, taste_name=taste_name, user_name="sara")

    assert not projects_dir.exists()


def test_a_tastes_template_picture_is_drawn_from_that_templates_own_media(taste_examples, tmp_path):
    item = {"videoTemplate": ACTOR_STYLE, "videoTemplateTaste": QUIET_TASTE}

    picture_dir = thumbnail_service._find_picture_dir(item=item, projects_dir=tmp_path)

    assert picture_dir == taste_examples / ACTOR_STYLE / "tastes" / QUIET_TASTE / "template" / "media"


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
        template_dir = video_template_store.find_template_dir(style_name=entry["styleName"], taste_name=entry["tasteName"])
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


def test_the_page_lists_a_tastes_template_and_starts_a_project_from_it(taste_examples, tmp_path):
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(USERS), encoding="utf-8")
    projects_dir = tmp_path / "projects"
    projects_dir.mkdir()
    server = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=projects_dir, users_file=users_file)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    try:
        server_url = f"http://127.0.0.1:{server.server_address[1]}"
        cookie = _log_in(server_url=server_url, user_name="sara")
        listed = _call(url=f"{server_url}/api/video-templates", cookie=cookie)[1]
        started_status, started = _call(url=f"{server_url}/api/video-templates/{PLACE_STYLE}/start", method="POST",
                                        body={"taste": "horror"}, cookie=cookie)
        missing_status, missing = _call(url=f"{server_url}/api/video-templates/{PLACE_STYLE}/start", method="POST",
                                        body={"taste": "special"}, cookie=cookie)
        styleless_status = _call(url=f"{server_url}/api/video-templates/{PLACE_STYLE}/start", method="POST", body={}, cookie=cookie)[0]
    finally:
        server.shutdown()
        server.server_close()

    assert [(entry["styleName"], entry["tasteName"]) for entry in listed if entry["styleName"] == PLACE_STYLE] == \
        [(PLACE_STYLE, "horror"), (PLACE_STYLE, "vacation")]
    assert started_status == 201 and (started["name"], started["videoStyle"], started["taste"]) == ("Who is place, horror", PLACE_STYLE, "horror")
    assert missing_status == 400 and "template" in missing["error"]
    assert styleless_status == 400, "the style brings no template of its own, only its tastes' templates"
