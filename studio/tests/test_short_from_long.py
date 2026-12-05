"""Feature: a Short made from a finished long video. The new project is a tall copy that keeps only the scenes asked for,
with every setting and look of the long one; the long project stays as it was."""

import json

import pytest

import project_store
from studio_errors import StudioAccessError, StudioRequestError
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers

OWNER = "admin"
OTHER = "sara"
PICTURE = "picture-0123456789abcdef.png"
OTHER_PICTURE = "picture-fedcba9876543210.png"
FACE = "face-1111222233334444.png"


def _scene(number: int, words: str, picture: str = "") -> dict:
    return {"id": f"scene-{number}", "title": f"Part {number}", "template": "text_card",
            "data": {"text": f"Part {number}", **({"picture": picture} if picture else {})},
            "animations": [{"words": words, "mood": "excited", "events": [{"action": "show", "targets": []}]}],
            "avatar": {"shape": "circle", "corner": "bottom-right", "size": "small"}, "style": "neon"}


def _make_long(tmp_path) -> dict:
    """A finished long video of four scenes, with project settings, two made pictures and a made face."""

    long_project = project_store.create_project(projects_dir=tmp_path, project_name="Visits by city", kind="long", owner=OWNER)
    media_dir = tmp_path / "visits-by-city" / "media"
    media_dir.mkdir()
    for name in (PICTURE, OTHER_PICTURE, FACE):
        (media_dir / name).write_bytes(name.encode("utf-8"))
    filled = {**long_project, "language": "de", "voice": "pocket-jean@1.2", "voiceEffect": "megaphone", "style": "blueprint",
              "face": f"made:{FACE}", "music": "calm-piano", "soundSet": "soft", "styleColours": {"accent": "#ff8800"},
              "personality": "iri", "scenes": [_scene(1, "One two three.", PICTURE), _scene(2, "Four five."), _scene(3, "Six seven eight nine.", OTHER_PICTURE),
                         _scene(4, "Ten.")]}

    return project_store.save_project(projects_dir=tmp_path, folder_name="visits-by-city", project=filled, user_name=OWNER)


def test_a_short_keeps_the_chosen_scenes_in_the_given_order_and_every_setting_in_a_tall_frame(tmp_path):
    long_project = _make_long(tmp_path)

    short = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city",
                                                  scene_number_list=[3, 1], user_name=OWNER)

    assert short["name"] == "Visits by city (Short)" and short["folder"] == "visits-by-city-short"
    assert short["kind"] == "short" and short["resolution"] == [1080, 1920]
    assert [scene["id"] for scene in short["scenes"]] == ["scene-3", "scene-1"]
    assert short["scenes"][0] == long_project["scenes"][2], "words, actions, content, look and avatar come along unchanged"
    for key in ("language", "voice", "voiceEffect", "style", "face", "music", "soundSet", "styleColours", "personality"):
        assert short[key] == long_project[key], key
    assert short["owner"] == OWNER and short["sharedWith"] == [] and "revision" not in short
    assert json.loads((tmp_path / "visits-by-city-short" / "project.json").read_text(encoding="utf-8")) == short


def test_the_made_files_the_kept_scenes_and_the_face_use_come_along_and_the_others_stay_behind(tmp_path):
    _make_long(tmp_path)

    project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1, 2],
                                          user_name=OWNER)

    short_media = sorted(path.name for path in (tmp_path / "visits-by-city-short" / "media").iterdir())
    assert short_media == [FACE, PICTURE]
    assert (tmp_path / "visits-by-city-short" / "media" / PICTURE).read_bytes() == PICTURE.encode("utf-8")


def test_the_long_project_is_not_changed_by_making_a_short(tmp_path):
    long_project = _make_long(tmp_path)
    long_file = tmp_path / "visits-by-city" / "project.json"
    before = long_file.read_bytes()

    short = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[2],
                                                  user_name=OWNER)
    short["scenes"][0]["animations"][0]["words"] = "Changed in the Short."

    assert long_file.read_bytes() == before
    assert project_store.load_project(projects_dir=tmp_path, folder_name="visits-by-city", user_name=OWNER)["scenes"] == long_project["scenes"]
    assert sorted(path.name for path in (tmp_path / "visits-by-city" / "media").iterdir()) == sorted([PICTURE, OTHER_PICTURE, FACE])


def test_a_given_name_is_used_and_a_second_default_name_counts_up(tmp_path):
    _make_long(tmp_path)

    named = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1],
                                                  user_name=OWNER, short_name="  Cities in 30 seconds ")
    first = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1],
                                                  user_name=OWNER)
    second = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1],
                                                   user_name=OWNER)

    assert named["name"] == "Cities in 30 seconds" and named["folder"] == "cities-in-30-seconds"
    assert [first["name"], second["name"]] == ["Visits by city (Short)", "Visits by city (Short 2)"]
    with pytest.raises(StudioRequestError, match="exists"):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1],
                                              user_name=OWNER, short_name="cities in 30 seconds")


def test_no_scene_a_missing_scene_and_a_scene_named_twice_are_refused_by_name(tmp_path):
    _make_long(tmp_path)

    with pytest.raises(StudioRequestError, match="at least one scene"):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[], user_name=OWNER)
    with pytest.raises(StudioRequestError, match="no scene \"5\""):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1, 5], user_name=OWNER)
    with pytest.raises(StudioRequestError, match="no scene \"0\""):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[0], user_name=OWNER)
    with pytest.raises(StudioRequestError, match="Scene 2 is in the list twice"):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[2, 2], user_name=OWNER)
    assert not (tmp_path / "visits-by-city-short").exists()


def test_a_user_without_access_cannot_make_a_short_and_a_shared_user_owns_theirs(tmp_path):
    _make_long(tmp_path)

    with pytest.raises(StudioAccessError):
        project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1], user_name=OTHER)
    project_store.share_project(projects_dir=tmp_path, folder_name="visits-by-city", user_name=OWNER, shared_with=[OTHER],
                                known_user_names=[OWNER, OTHER])
    short = project_store.make_short_from_project(projects_dir=tmp_path, folder_name="visits-by-city", scene_number_list=[1], user_name=OTHER)

    assert short["owner"] == OTHER and short["sharedWith"] == []


def test_the_page_calls_the_short_route_and_gets_the_new_project_back(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    status, long_project = _call(url=f"{server_url}/api/projects", method="POST", body={"name": "Tall tale", "kind": "long"}, cookie=cookie)
    assert status == 201
    scenes = [_scene(1, "One two three."), _scene(2, "Four five.")]
    status, saved = _call(url=f"{server_url}/api/projects/tall-tale", method="PUT", body={**long_project, "scenes": scenes}, cookie=cookie)
    assert status == 200

    status, short = _call(url=f"{server_url}/api/projects/tall-tale/short", method="POST", body={"scenes": [2]}, cookie=cookie)
    refused_status, refused = _call(url=f"{server_url}/api/projects/tall-tale/short", method="POST", body={"scenes": "all"}, cookie=cookie)

    assert status == 201 and short["folder"] == "tall-tale-short" and short["kind"] == "short"
    assert [scene["id"] for scene in short["scenes"]] == ["scene-2"]
    assert refused_status == 400 and "scene numbers" in refused["error"]
    status, reopened = _call(url=f"{server_url}/api/projects/tall-tale-short", cookie=cookie)
    assert status == 200 and reopened["resolution"] == [1080, 1920]
