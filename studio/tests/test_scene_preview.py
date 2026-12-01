"""Feature: the live view's timeline comes from d2v's own code, and d2v's checks show their problems beside the scene."""

import json

import repo_paths
import scene_preview_service
import studio_server

TALL = (1080, 1920)                                           # a Short's frame


def _load_example_scene(template: str) -> dict:
    contract = json.loads((repo_paths.TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))
    animation_count = max(event["animation"] for event in contract["example"]["events"])
    animation_list = [{"words": "A short sentence for this animation.", "mood": "calm", "events": []} for _ in range(animation_count)]
    for event in contract["example"]["events"]:
        animation_list[event["animation"] - 1]["events"].append({key: value for key, value in event.items() if key != "animation"})

    return {"id": "scene-1", "title": "A pie of visits", "template": template, "data": contract["example"]["data"],
            "animations": animation_list}


def test_a_scene_built_from_the_tool_example_gives_a_timeline_with_every_event_start():
    preview = scene_preview_service.build_scene_preview(scene=_load_example_scene(template="pie"), resolution=TALL,
                                                        style_name="whiteboard")

    assert preview["findings"] == []
    assert preview["timeline"]["template"] == "pie"
    assert preview["timeline"]["resolution"] == [1080, 1920]
    assert all("start" in event for event in preview["timeline"]["events"])
    assert preview["style"]["NAME"] == "whiteboard"
    assert [animation["index"] for animation in preview["timing"]["animations"]] == [1, 2]


def test_a_title_too_long_and_data_of_the_wrong_shape_show_as_problems_not_a_crash():
    scene = _load_example_scene(template="pie")
    scene["title"] = "x" * 60
    scene["data"] = {"slices": [{"id": "only", "label": "One", "value": 1}]}

    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="dark")

    assert preview["timeline"] is None
    finding_text = " ".join(finding["detail"] for finding in preview["findings"])
    assert "60 characters" in finding_text


def test_an_action_the_tool_does_not_have_is_a_problem_of_the_scene():
    scene = _load_example_scene(template="pie")
    scene["animations"][0]["events"] = [{"action": "fly_away", "targets": []}]

    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="dark")

    assert preview["timeline"] is None
    assert preview["findings"][0]["code"] == scene_preview_service.SCHEMA_FINDING_CODE


def test_a_picture_path_on_this_machine_becomes_a_path_the_page_asks_the_server_for_defect():
    # The defect: a picture the program found (a scene's photo, the owner's screenshot) was handed to the live view as its
    # disk path, so the motion tool showed empty frames; the path was cut at the repository written with "/" and mapped
    # to "/assets/...", a path the server does not serve, and on Windows ("C:\...") it was not cut at all.
    # The fix: any path inside the repository, written the way this machine writes it, becomes "/media-vibe-studio/...".
    picture_path = str(repo_paths.REPO_ROOT / "assets" / "presenters" / "young-woman.png")
    posix_path = (repo_paths.REPO_ROOT / ".cache" / "pictures" / "a.jpg").as_posix()

    servable = scene_preview_service._make_paths_servable(value={"items": [{"src": picture_path}, {"src": posix_path}],
                                                                 "n": 1, "words": "Claude Haiku"})

    assert servable == {"items": [{"src": "/media-vibe-studio/assets/presenters/young-woman.png"},
                                  {"src": "/media-vibe-studio/.cache/pictures/a.jpg"}], "n": 1, "words": "Claude Haiku"}
    assert studio_server.find_static_file(url_path=servable["items"][0]["src"]) is not None


def test_a_picture_the_project_keeps_is_drawn_in_the_live_view_by_its_media_address_defect(tmp_path):
    # The defect: a screenshot uploaded to the project and named `resource:<file>` in a motion scene was refused in the
    # live view ("names no picture the owner gave for this video"): the live view never told d2v the project's pictures.
    # The fix: the live view compiles with the project's media folder and hands the picture out by its media address.
    project_dir = tmp_path / "benchmark"
    (project_dir / "media").mkdir(parents=True)
    (project_dir / "media" / "picture-0123456789abcdef.png").write_bytes(
        (repo_paths.REPO_ROOT / "assets" / "presenters" / "young-woman.png").read_bytes())
    scene = {"id": "scene-1", "title": "A step of the app", "template": "motion",
             "data": {"look": "clean", "objects": [{"id": "pc", "src": "resource:picture-0123456789abcdef.png",
                                                    "width": 1100, "height": 688, "x": 700, "y": 560, "faces": "none"}]},
             "animations": [{"words": "I opened the page on the PC.", "mood": "calm",
                             "events": [{"action": "show", "targets": ["pc"]}]}]}

    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=(1920, 1080), style_name="dark",
                                                        project_dir=project_dir)

    assert preview["findings"] == []
    assert preview["timeline"]["data"]["objects"][0]["src"] == "/api/projects/benchmark/media/picture-0123456789abcdef.png"


def test_the_live_view_keeps_the_board_clear_of_the_face_where_the_video_shows_it_defect():
    # Defect: the live view's timeline had no presenterBox, so the board laid words out over the whole frame and a new
    # word landed on the face; the video's build gives the page that box, so the video kept clear of it.
    # Fix: the preview adds the same place the video's build adds, from the scene's avatar.
    from services import avatar_look_service

    scene = _load_example_scene(template="chalkboard")
    scene["avatar"] = {"shape": avatar_look_service.CIRCLE, "corner": "bottom-left", "size": "large"}
    place = avatar_look_service.find_avatar_place(is_tall=True, corner="bottom-left", size="large")

    timeline = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="chalkboard")["timeline"]

    assert timeline["presenterBox"] == avatar_look_service.find_scene_avatar_box(format_name="shorts", kind_name="video",
                                                                                 place=place)
    scene["avatar"] = {"shape": avatar_look_service.NO_AVATAR}
    timeline = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="chalkboard")["timeline"]
    assert "presenterBox" not in timeline and "presenterFace" not in timeline, "a scene with no face keeps the whole board"
