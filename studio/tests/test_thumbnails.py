"""Feature: the small pictures of scenes are drawn by the tool pages themselves (no model), kept by what they show, and a
scene the tools cannot draw yet gives its reason instead of a picture."""

import json

import pytest

import repo_paths
import thumbnail_service

JPEG_START = b"\xff\xd8\xff"
TALL = [1080, 1920]


def _load_example_scene(template: str) -> dict:
    contract = json.loads((repo_paths.TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))
    animation_count = max(event["animation"] for event in contract["example"]["events"])
    animation_list = [{"words": "", "mood": "calm", "events": []} for _ in range(animation_count)]
    for event in contract["example"]["events"]:
        animation_list[event["animation"] - 1]["events"].append({key: value for key, value in event.items() if key != "animation"})

    return {"id": "scene-1", "title": "A pie of visits", "template": template, "data": contract["example"]["data"],
            "animations": animation_list}


def test_a_scene_is_drawn_once_by_its_tool_page_and_the_same_scene_is_not_drawn_again(tmp_path, monkeypatch):
    item = {"scene": _load_example_scene(template="pie"), "resolution": TALL, "style": "whiteboard"}

    first = thumbnail_service.make_thumbnails(item_list=[item], projects_dir=tmp_path)
    picture = thumbnail_service.read_thumbnail(key=first[0]["key"], projects_dir=tmp_path)
    monkeypatch.setattr(thumbnail_service, "_draw_stills", lambda **_: pytest.fail("the same scene was drawn again"))
    second = thumbnail_service.make_thumbnails(item_list=[item], projects_dir=tmp_path)

    assert picture.startswith(JPEG_START)
    assert second == first


def test_a_look_and_an_accent_colour_each_make_their_own_picture(tmp_path):
    scene = _load_example_scene(template="pie")
    plain = {"scene": scene, "resolution": TALL, "style": "whiteboard"}
    other_look = {**plain, "style": "chalkboard"}
    other_accent = {**plain, "colours": {"accent": "#2a9d8f"}}

    answer_list = thumbnail_service.make_thumbnails(item_list=[plain, other_look, other_accent], projects_dir=tmp_path)

    key_list = [answer["key"] for answer in answer_list]
    assert len(set(key_list)) == 3


def test_a_change_the_picture_does_not_show_keeps_it_but_a_changed_title_does_not(tmp_path):
    scene = _load_example_scene(template="pie")
    with_face = {**scene, "avatar": {"shape": "circle", "corner": "top-left", "size": "small"}}
    retitled = {**scene, "title": "Another title"}
    item_list = [{"scene": candidate, "resolution": TALL, "style": "dark"} for candidate in (scene, with_face, retitled)]

    answer_list = thumbnail_service.make_thumbnails(item_list=item_list, projects_dir=tmp_path)

    assert answer_list[0] == answer_list[1]
    assert answer_list[2]["key"] != answer_list[0]["key"]


def test_a_scene_the_tools_cannot_draw_yet_gives_its_reason_and_the_others_are_still_drawn(tmp_path):
    good = _load_example_scene(template="pie")
    broken = {**good, "title": "x" * 60}

    answer_list = thumbnail_service.make_thumbnails(item_list=[{"scene": broken, "resolution": TALL, "style": "dark"},
                                                               {"scene": good, "resolution": TALL, "style": "dark"}],
                                                    projects_dir=tmp_path)

    assert "60 characters" in answer_list[0]["error"]
    assert "key" in answer_list[1]


def test_a_scene_that_makes_the_builder_raise_gives_its_reason_and_never_sinks_the_other_pictures_defect(tmp_path):
    # Defect: the tool picker asked for six pictures at once, one scene (a tool whose example holds no "foot") raised a KeyError, the server
    # answered 400 for the whole call and the other five pictures were never drawn. Now that scene has its own error and the rest are drawn.
    good = _load_example_scene(template="pie")
    without_animations = {key: value for key, value in good.items() if key != "animations"}
    without_resolution = {"scene": good, "style": "dark"}

    answer_list = thumbnail_service.make_thumbnails(
        item_list=[{"scene": without_animations, "resolution": TALL, "style": "dark"}, without_resolution,
                   {"scene": good, "resolution": TALL, "style": "dark"}],
        projects_dir=tmp_path)

    assert "cannot be drawn" in answer_list[0]["error"]
    assert "cannot be drawn" in answer_list[1]["error"] and "resolution" in answer_list[1]["error"]
    assert "key" in answer_list[2]


def test_a_picture_the_project_keeps_is_drawn_in_its_scene_picture_defect(tmp_path):
    # The defect: a scene showing an uploaded screenshot (`resource:<file>`) had an empty picture in the scene list: the
    # thumbnails never told d2v the project's pictures, so d2v refused the name.
    # The fix: the item names its project, and the scene is compiled with the project's media folder.
    from PIL import Image

    media_dir = tmp_path / "benchmark" / "media"
    media_dir.mkdir(parents=True)
    Image.new("RGB", (1100, 688), (230, 20, 20)).save(media_dir / "picture-0123456789abcdef.png")
    scene = {"id": "scene-1", "title": "A step of the app", "template": "motion",
             "data": {"look": "clean", "objects": [{"id": "pc", "src": "resource:picture-0123456789abcdef.png",
                                                    "width": 1100, "height": 688, "x": 960, "y": 560, "faces": "none"}]},
             "animations": [{"words": "I opened the page on the PC.", "mood": "calm",
                             "events": [{"action": "show", "targets": ["pc"]}]}]}

    answer = thumbnail_service.make_thumbnails(item_list=[{"scene": scene, "resolution": [1920, 1080], "style": "dark",
                                                           "folder": "benchmark"}], projects_dir=tmp_path)[0]

    assert "key" in answer, answer
    picture = Image.open(tmp_path / thumbnail_service.THUMBNAIL_DIR_NAME / f"{answer['key']}.jpg").convert("RGB")
    red, green, blue = picture.getpixel((picture.width // 2, int(picture.height * 560 / 1080)))
    assert red > 180 and green < 90 and blue < 90, "the kept picture shows in the middle of the scene's picture"


def test_a_picture_name_that_is_not_ours_is_refused(tmp_path):
    with pytest.raises(thumbnail_service.StudioRequestError):
        thumbnail_service.read_thumbnail(key="../../etc/passwd", projects_dir=tmp_path)
