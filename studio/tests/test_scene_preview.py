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


def _build_recording_scene(event_list: list[dict]) -> tuple[dict, dict]:
    """Give me a screen recording scene whose second animation (a 2.4 s sentence, from 3.0 s to 5.4 s) holds `event_list`,
    and its timing."""

    contract = json.loads((repo_paths.TEMPLATES_DIR / "screen_recording.contract.json").read_text(encoding="utf-8"))
    scene = {"id": "scene-1", "title": "The play", "template": "screen_recording", "data": contract["example"]["data"],
             "animations": [{"words": "Here I play it.", "mood": "calm", "events": [{"action": "play"}]},
                            {"words": "The round ends with seven hundred points.", "mood": "calm", "events": event_list}]}
    timing = {"slug": "scene-1", "duration": 7.0, "animations": [{"index": 1, "start": 0.0, "end": 2.0},
                                                                 {"index": 2, "start": 3.0, "end": 5.4}]}

    return scene, timing


def test_the_actions_of_a_sentence_start_with_its_first_words_not_spread_over_the_sentence_defect():
    # The defect: a sentence with four actions (clear, play, pause, point) started them a quarter of the sentence apart,
    # so the circle round a place and its words came 1.8 s after the sentence began, near its end. The fix: the studio
    # gives each action with no `at` a start in the sentence's first moments, in the order written.
    scene, timing = _build_recording_scene(event_list=[{"action": "clear"}, {"action": "play", "jump_to": 5.0},
                                                       {"action": "pause"}, {"action": "point", "targets": ["title-box"]}])

    timeline, finding_list = scene_preview_service.compile_scene_timeline(scene=scene, timing=timing, resolution=(1920, 1080),
                                                                          style_name="dark", fps=30)

    assert finding_list == []
    start_list = [event["start"] for event in timeline["events"] if event["animation"] == 2]
    assert start_list == sorted(start_list), "the actions keep the order they were written in"
    assert start_list[0] == 3.0, "the first action starts with the sentence's first word"
    assert start_list[-1] - 3.0 <= 0.3, f"the circle is drawn within 0.3 s of the sentence's start, not at {start_list[-1]}"


def test_an_action_with_its_own_at_keeps_it_and_the_ones_written_before_it_never_start_after_it():
    scene, timing = _build_recording_scene(event_list=[{"action": "clear"}, {"action": "play"},
                                                       {"action": "pause", "at": 0.01},
                                                       {"action": "point", "targets": ["title-box"], "at": 0.5},
                                                       {"action": "clear"}])

    timeline, finding_list = scene_preview_service.compile_scene_timeline(scene=scene, timing=timing, resolution=(1920, 1080),
                                                                          style_name="dark", fps=30)

    assert finding_list == []
    start_list = [event["start"] for event in timeline["events"] if event["animation"] == 2]
    assert start_list[2] == 3.024 and start_list[3] == 4.2, "an `at` of the owner's places the action at that share"
    assert start_list[:2] == [3.0, 3.024], "the actions before it come no later than it"
    assert start_list[4] >= 4.2, "the action after it comes after it"


def test_the_video_build_gets_the_same_start_for_every_action_as_the_preview_defect():
    # The defect: the fast preview and the full video each handed the actions to d2v as written, which spreads them over
    # the sentence; one rule has to reach both. The fix: both build the scene's actions with the one function.
    from services import studio_project_service

    scene, _timing = _build_recording_scene(event_list=[{"action": "clear"}, {"action": "caption", "text": "The end"},
                                                        {"action": "point", "targets": ["title-box"]}])

    spec = studio_project_service._build_scene_spec(scene=scene)

    second_events = spec["animations"][1]["events"]
    assert [event["at"] for event in second_events if event["action"] != "caption"] == [0.0, 0.04]
    assert [event["at"] for event in second_events if event["action"] == "caption"] == [None], "a caption names the whole sentence"
