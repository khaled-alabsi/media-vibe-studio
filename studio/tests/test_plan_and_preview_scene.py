"""Features of round 16: a plan of scenes from a topic written by the language model (against the fake model host, so no real
model is called), a scene's headline that stays empty while its title is the name the studio gave it, and the fast preview of
one scene alone."""

import json

import pytest

import maker_service
import preview_video_service
import scene_preview_service
from studio_errors import StudioHostError, StudioRequestError
from test_export import _make_two_scene_project
from test_maker import _call, _no_host_settings, _serve, fake_host, settings  # noqa: F401  the fixtures and helpers of the makers' tests

TOOL_LIST = [{"name": "pie", "useFor": "a pie of shares"}, {"name": "text_card", "useFor": "a card of words"},
             {"name": "bar_chart", "useFor": "bars compared"}]
TALL = (1080, 1920)


def test_a_scene_with_the_name_the_studio_gave_it_prints_no_headline_defect():
    # Defect: every new scene was called "New scene" and the video printed that as the scene's headline.
    # Fix: a scene marked `titleIsDefault` has an empty headline; a scene whose title the person changed prints it.
    contract = json.loads((scene_preview_service.repo_paths.TEMPLATES_DIR / "pie.contract.json").read_text(encoding="utf-8"))
    scene = {"id": "scene-2", "title": "Pie", "titleIsDefault": True, "template": "pie", "data": contract["example"]["data"],
             "animations": [{"words": "A sentence.", "mood": "calm", "events": [{"action": "show", "targets": []}]}]}

    untouched = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="dark")
    renamed = scene_preview_service.build_scene_preview(scene={**scene, "title": "Visits by city", "titleIsDefault": False},
                                                        resolution=TALL, style_name="dark")
    old_scene = {key: value for key, value in scene.items() if key != "titleIsDefault"}
    kept = scene_preview_service.build_scene_preview(scene=old_scene, resolution=TALL, style_name="dark")

    assert untouched["findings"] == [] and untouched["timeline"]["title"] == ""
    assert renamed["timeline"]["title"] == "Visits by city"
    assert kept["timeline"]["title"] == "Pie", "a project saved before round 16 keeps printing its titles"


def test_a_plan_is_read_from_the_json_with_the_tools_named_as_the_catalogue_spells_them():
    answer = ('<think>hm</think>```json\n{"scenes": [{"tool": "Bar Chart", "title": "Sales by month", "words": ["One.", " Two. "]},'
              ' {"tool": "nothing", "title": "T" , "words": "A lone sentence."}, "not a scene", {"tool": "pie", "words": []}]}\n```')

    plan = maker_service.parse_plan(answer_text=answer, tool_name_list=["pie", "text_card", "bar_chart"])

    assert plan == [{"tool": "bar_chart", "title": "Sales by month", "words": ["One.", "Two."]},
                    {"tool": "text_card", "title": "T", "words": ["A lone sentence."]},
                    {"tool": "pie", "title": "", "words": []}]
    assert maker_service.parse_plan(answer_text="no json here", tool_name_list=["pie"]) == []
    long_plan = {"scenes": [{"tool": "pie", "title": "x" * 80, "words": ["w" * 400] * 12} for _ in range(20)]}
    kept = maker_service.parse_plan(answer_text=json.dumps(long_plan), tool_name_list=["pie"])
    assert len(kept) == maker_service.MAX_PLAN_SCENES and len(kept[0]["title"]) == 48 and len(kept[0]["words"]) == 8 and len(kept[0]["words"][0]) == 300


def test_the_model_is_asked_to_plan_scenes_from_the_topic_with_the_tools_listed(fake_host, settings):  # noqa: F811
    plan = maker_service.plan_scenes(settings=settings, topic="How a heart pumps blood", language="de", kind="short",
                                     tool_list=TOOL_LIST)

    sent = fake_host.request_list[0]
    prompt = sent["messages"][-1]["content"]
    assert sent["path"] == "/v1/chat/completions" and sent["authorization"] == "Bearer secret"
    assert "Topic: How a heart pumps blood" in prompt and "spoken in German" in prompt and "tall, for phones" in prompt
    assert "pie: a pie of shares" in prompt and "bar_chart: bars compared" in prompt
    assert [scene["tool"] for scene in plan] == ["pie", "text_card", "bar_chart", "pie", "text_card"]
    assert plan[0] == {"tool": "pie", "title": "How a heart pumps blood: part 1",
                       "words": ["First sentence of part 1.", "Second sentence of part 1."]}
    assert plan[4]["words"] == ["One sentence that is no list."], "a tool named wrongly became a card of words"


def test_a_plan_without_a_topic_or_a_host_says_what_to_do_in_plain_words(settings):  # noqa: F811
    with pytest.raises(StudioRequestError, match="Write what the video is about"):
        maker_service.plan_scenes(settings=settings, topic="  ", language="en", kind="long", tool_list=TOOL_LIST)
    with pytest.raises(StudioHostError, match="No language model host is set"):
        maker_service.plan_scenes(settings=_no_host_settings(), topic="Hearts", language="en", kind="long", tool_list=TOOL_LIST)
    dead = maker_service.MakerSettings(**{**_no_host_settings().__dict__, "language_url": "http://127.0.0.1:1/v1"})
    with pytest.raises(StudioHostError, match="No language model host answers"):
        maker_service.plan_scenes(settings=dead, topic="Hearts", language="en", kind="long", tool_list=TOOL_LIST)


def test_the_api_plans_scenes_with_the_tools_the_kind_can_use(tmp_path, built_page, settings):  # noqa: F811
    server = _serve(tmp_path=tmp_path, settings=settings)
    try:
        _call(server, "projects", "POST", {"name": "Heart", "kind": "short"})
        status, _, raw = _call(server, "make/plan", "POST", {"folder": "heart", "topic": "How a heart pumps blood"})
        scene_list = json.loads(raw)["scenes"]
        assert status == 200 and len(scene_list) == 5
        status, _, raw = _call(server, "make/plan", "POST", {"folder": "heart", "topic": " "})
        assert status == 400 and "what the video is about" in json.loads(raw)["error"]
    finally:
        server.shutdown()
        server.server_close()


def test_the_fast_preview_of_one_scene_makes_that_scene_alone(tmp_path, monkeypatch):
    project = _make_two_scene_project(projects_dir=tmp_path)
    preview_video_service.JOB_DICT.clear()
    preview_video_service.THREAD_DICT.clear()
    seen_list = []

    def fake_make_preview(project, projects_dir, report, video_name=preview_video_service.VIDEO_FILE_NAME, draft_engine="kokoro"):
        seen_list.append([scene["id"] for scene in project["scenes"]])
        return {"videoSeconds": 1.0, "workSeconds": 1.0, "workPerVideoSecond": 1.0}

    monkeypatch.setattr(preview_video_service, "make_preview", fake_make_preview)

    one = preview_video_service.start_preview(project=project, projects_dir=tmp_path, scene_id="scene-2")
    preview_video_service.wait_for_job(project_folder=project["folder"])
    whole = preview_video_service.start_preview(project=project, projects_dir=tmp_path)
    preview_video_service.wait_for_job(project_folder=project["folder"])

    assert seen_list == [["scene-2"], ["scene-1", "scene-2"]]
    assert (one["total"], one["sceneId"]) == (1, "scene-2") and (whole["total"], whole["sceneId"]) == (2, "")
    with pytest.raises(StudioRequestError, match="no scene 'scene-9'"):
        preview_video_service.start_preview(project=project, projects_dir=tmp_path, scene_id="scene-9")
