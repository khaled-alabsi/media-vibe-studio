"""Feature: the live view's timeline comes from d2v's own code, and d2v's checks show their problems beside the scene."""

import json

import repo_paths
import scene_preview_service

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


def test_a_picture_path_on_this_machine_becomes_a_path_the_page_asks_the_server_for():
    picture_path = f"{repo_paths.REPO_ROOT}/media-vibe-studio/assets/presenters/young-woman.png"

    servable = scene_preview_service._make_paths_servable(value={"items": [{"src": picture_path}], "n": 1})

    assert servable == {"items": [{"src": "/media-vibe-studio/assets/presenters/young-woman.png"}], "n": 1}
