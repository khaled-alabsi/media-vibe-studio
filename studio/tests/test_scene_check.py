"""Feature: the page lists what d2v refuses only once it draws a scene (a template page's own check of its content, the
layout check), beside the problems d2v's compile checks already show, so the owner reads the reason while editing."""

import copy
import json

from PIL import Image

import repo_paths
import scene_check_service
import scene_preview_service
from test_studio_server import _call, admin_cookie, server_url  # noqa: F401  the running server and its login

TALL = (1080, 1920)                                           # a Short's frame


def _example(template: str) -> dict:
    return json.loads((repo_paths.TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))["example"]


def _scene(template: str,
           data: dict,
           events: list[dict]) -> dict:
    animation_count = max(event["animation"] for event in events)
    animation_list = [{"words": "A short sentence for this animation.", "mood": "calm", "events": []} for _ in range(animation_count)]
    for event in events:
        animation_list[event["animation"] - 1]["events"].append({key: value for key, value in event.items() if key != "animation"})

    return {"id": "scene-1", "title": "A scene", "template": template, "data": data, "animations": animation_list}


def _hash_table_scene_naming_a_key_the_table_lacks() -> dict:
    return _scene("hash_table", _example("hash_table")["data"], [{"animation": 1, "action": "get", "targets": ["eagle"]}])


def _findings_of_the_page(scene: dict) -> list[dict]:
    """What the page lists: the live view's compile findings and, when the live view compiled the scene, the drawn scene's
    findings (the page asks for the drawing check only then)."""

    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=TALL, style_name="dark")
    drawn_list = scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark") if preview["timeline"] else []

    return preview["findings"] + drawn_list


def test_a_hash_table_step_naming_a_key_the_table_does_not_hold_yet_is_listed_with_its_reason():
    findings = _findings_of_the_page(_hash_table_scene_naming_a_key_the_table_lacks())

    assert [finding["code"] for finding in findings] == ["RENDER_FAILED"]
    assert findings[0]["detail"].startswith("get eagle, which is not in the table")


def test_a_hash_table_scene_that_d2v_draws_fine_lists_no_problem():
    scene = _scene("hash_table", _example("hash_table")["data"], [{"animation": 1, "action": "put", "targets": ["owl", 3]}])

    assert scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark") == []


def test_a_3d_sit_given_a_to_is_listed_with_its_reason():
    example = _example("scene_3d")
    data = copy.deepcopy(example["data"])
    data["moves"].append({"who": "lena", "animation": 1, "do": "sit", "to": [1, 1]})

    findings = _findings_of_the_page(_scene("scene_3d", data, example["events"]))

    assert [finding["code"] for finding in findings] == ["MOVE_UNSUITED"]
    assert "`sit` of lena has a `to`" in findings[0]["detail"]


def test_moving_pictures_placed_outside_a_short_frame_are_listed_with_their_reason():
    example = _example("motion")

    findings = _findings_of_the_page(_scene("motion", example["data"], example["events"] + [{"animation": 3, "action": "show", "targets": ["guest"]}]))

    assert {finding["code"] for finding in findings} == {"OBJECT_OUTSIDE_FRAME"}
    assert any("`guest` starts at 1450,700" in finding["detail"] for finding in findings)


def test_a_scene_that_did_not_change_is_not_drawn_again(monkeypatch):
    drawn = []
    real_render = scene_check_service.scene_render_service.render_scene
    monkeypatch.setattr(scene_check_service.scene_render_service, "render_scene",
                        lambda **arguments: drawn.append(1) or real_render(**arguments))
    scene = _hash_table_scene_naming_a_key_the_table_lacks()
    scene["id"] = "scene-cache-check"

    scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark")
    scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark")

    assert len(drawn) == 1


def test_a_fix_to_the_tools_page_checks_an_unchanged_scene_again_defect(monkeypatch):
    # Defect: after a template's label was made bigger, "Check scene" still said the label was 18 px tall, because the
    # findings were kept by the scene's content alone. Fix: the tool's page and the kit are part of the key.
    drawn = []
    monkeypatch.setattr(scene_check_service.scene_render_service, "render_scene",
                        lambda **arguments: drawn.append(1) or {"ok": False, "error": "Error: stand-in"})
    page_print = ["one"]
    monkeypatch.setattr(scene_check_service.preview_video_service, "find_template_fingerprint", lambda template: page_print[0])
    scene = _hash_table_scene_naming_a_key_the_table_lacks()
    scene["id"] = "scene-page-fix-check"

    scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark")
    page_print[0] = "two"
    scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark")

    assert len(drawn) == 2


def test_a_scene_with_a_picture_of_its_project_is_drawn_and_one_the_compile_refuses_is_said_so_defect(monkeypatch, tmp_path):
    # Defect: "Check scene" said nothing was wrong with every scene that shows a picture the project keeps, because the check
    # compiled the scene without the project's pictures, the compile refused it, and the refusal was thrown away.
    # Fix: the check takes the project's folder and draws the scene with its pictures; a scene the compile refuses gets one
    # finding that says it could not be drawn and why, never an empty list.
    (tmp_path / "media").mkdir()
    Image.new(mode="RGB", size=(1600, 2880), color=(120, 90, 160)).save(tmp_path / "media" / "photo.png")
    drawn = []
    monkeypatch.setattr(scene_check_service.scene_render_service, "render_scene",
                        lambda **arguments: drawn.append(1) or {"ok": False, "error": "Error: stand-in drawing"})
    data = {"src": "resource:photo.png", "spots": [{"id": "oia", "x": 0.3, "y": 0.3, "w": 0.3, "h": 0.15, "note": "Oia, 1956"}]}
    scene = _scene("spotlight_photo", data, [{"animation": 1, "action": "light_up", "targets": []},
                                             {"animation": 2, "action": "focus", "targets": ["oia"]}])
    scene["id"] = "scene-project-picture-check"

    with_folder = scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark", project_dir=tmp_path)
    without_folder = scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark")

    assert len(drawn) == 1
    assert [finding["code"] for finding in with_folder] == ["RENDER_FAILED"]
    assert with_folder[0]["detail"] == "stand-in drawing"
    assert [finding["code"] for finding in without_folder] == ["SCENE_NOT_DRAWN"]
    assert without_folder[0]["detail"].startswith("the scene could not be drawn: ")
    assert "resource:photo.png" in without_folder[0]["detail"]


def test_a_line_is_timed_by_its_spoken_length_from_the_projects_pre_video_defect(monkeypatch, tmp_path):
    # Defect: "Check scene" passed a 10 s clip under a line the voice spoke in 12.6 s, since it timed each line by its words at
    # 3.1 words a second; the build then refused the scene. Fix: a line the project's pre-video has spoken is timed by its
    # spoken seconds; a line it has not spoken is still timed by its words.
    spoken_line = "A short sentence for this animation."
    (tmp_path / "pre-video").mkdir()
    pre_video = {"scenes": [{"id": "scene-1", "lines": [{"words": spoken_line, "seconds": 12.6}]}]}
    (tmp_path / "pre-video" / "data.json").write_text(json.dumps(pre_video), encoding="utf-8")
    timing_list = []
    monkeypatch.setattr(scene_check_service.scene_preview_service, "compile_scene_timeline",
                        lambda **arguments: timing_list.append(arguments["timing"]) or (None, []))
    scene = _hash_table_scene_naming_a_key_the_table_lacks()
    scene["id"] = "scene-spoken-length-check"
    scene["animations"].append({"words": "Six words the pre video lacks.", "mood": "calm", "events": []})

    scene_check_service.check_scene(scene=scene, resolution=TALL, style_name="dark", project_dir=tmp_path)

    first, second = timing_list[0]["animations"]
    assert first["end"] - first["start"] == 12.6
    assert abs((second["end"] - second["start"]) - 6 / 3.1) < 0.01


def test_the_server_answers_a_check_with_d2vs_findings(server_url, admin_cookie):  # noqa: F811
    status, answer = _call(url=f"{server_url}/api/check", method="POST", cookie=admin_cookie,
                           body={"scene": _hash_table_scene_naming_a_key_the_table_lacks(), "resolution": list(TALL), "style": "dark"})

    assert status == 200
    assert [finding["code"] for finding in answer["findings"]] == ["RENDER_FAILED"]
    assert answer["findings"][0]["detail"].startswith("get eagle")


def test_a_venn_thing_in_the_same_circle_twice_is_listed_by_a_plain_sentence_and_not_a_stack_line_defect(monkeypatch):
    # Defect: a venn thing that named the same circle twice was listed under Problems as "at async main (/media-vibe-studio/renderer_web/render_web_clip.mjs:111:3)",
    # the last line of the page's error, which says nothing about the thing or the circle.
    # Fix: the contract says a thing's circles may not repeat (`uniqueItems`), so d2v's schema check refuses it with its own sentence before any drawing;
    # and the page itself, when it is handed such a scene, says which thing is in the same circle twice.
    example = _example("venn")
    data = copy.deepcopy(example["data"])
    data["items"][0]["in"] = ["cats", "cats"]

    findings = _findings_of_the_page(_scene("venn", data, example["events"]))

    assert [finding["code"] for finding in findings] == ["SPEC_SCHEMA"]
    assert "has non-unique elements" in findings[0]["detail"]

    real_compile = scene_check_service.scene_preview_service.compile_scene_timeline

    def compile_then_repeat_a_circle(**arguments):
        timeline, report = real_compile(**arguments)
        timeline["data"]["items"][0]["in"] = ["cats", "cats"]       # the page is handed the repeat, as an older catalogue would let through
        return timeline, report

    monkeypatch.setattr(scene_check_service.scene_preview_service, "compile_scene_timeline", compile_then_repeat_a_circle)
    valid = _scene("venn", example["data"], example["events"])
    valid["id"] = "scene-venn-repeat"

    page_findings = scene_check_service.check_scene(scene=valid, resolution=TALL, style_name="dark")

    assert [finding["code"] for finding in page_findings] == ["RENDER_FAILED"]
    assert page_findings[0]["detail"] == "a thing is in the same circle twice: purr"


def test_a_page_error_with_a_kind_in_front_is_listed_by_its_own_sentence_and_not_by_the_last_stack_line_defect():
    # Defect: the check took only an "Error: ..." line as the page's sentence, so a "TypeError: ..." error was listed by the stack's last line.
    # Fix: a line that ends an error name with "Error:" is the sentence, and a stack line ("at ...") is never listed when no line has one.
    output = ("page.evaluate: TypeError: undefined is not iterable (cannot read property Symbol(Symbol.iterator))\n"
              "    at file:///x/venn.html:207:24\n    at async main (/x/render_web_clip.mjs:111:3)")

    assert scene_check_service._refusal_text(output) == "undefined is not iterable (cannot read property Symbol(Symbol.iterator))"
    assert scene_check_service._refusal_text("browser closed\n    at async main (/x/render_web_clip.mjs:111:3)") == "browser closed"
    assert scene_check_service._refusal_text("") == "the renderer refused the scene and printed nothing"
