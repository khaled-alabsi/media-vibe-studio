"""A scene that names an announcer style is narrated through the opening and a scene that does not is narrated as before; a
studio project's script carries the style and each line's kind, name and spelling, and a project that cannot be spoken as an
opening is refused by name before anything runs."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from support import announcer_fakes
from support import harness

from models import output_contract
from models.run_errors import BadTarget
from services import narration_service
from services import studio_project_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

STYLE_ID = "arena-model-showdown"
LINE_TEXT_LIST = ["Tonight, in the oldest hall in town.", "Who is ready for the fight?", "Qwen three point six!"]
KIND_LIST = ["hush", "louder", "name"]
NEXT_TEXT = "Now the numbers."
RATE = 24000                                                  # the rate the stand-in voice speaks at: the scenes' common rate


def _build_script_animation(text: str, **extra) -> dict:
    return {"text": text, "cue": "", "mood": "calm", "speaker": "narrator", "term": "", "repeat": 1, "hold": 0.0, **extra}


def _build_script() -> dict:
    opening = [_build_script_animation(text, announcerKind=kind) for text, kind in zip(LINE_TEXT_LIST, KIND_LIST)]
    opening[2].update({"announcerName": "Qwen", "announcerSpelling": "Qwhen"})

    return {"schemaVersion": 1, "characters": [],
            "scenes": [{"id": "s01-open", "announcer": STYLE_ID, "animations": opening},
                       {"id": "s02-next", "animations": [_build_script_animation(NEXT_TEXT)]}]}


def test_an_announcer_scene_is_narrated_as_an_opening_and_the_next_scene_is_narrated_as_before():
    with announcer_fakes.serving_announcer_voice(answer_list=LINE_TEXT_LIST + [NEXT_TEXT], rate=RATE,
                                                 engine_name_list=("zonos3", "chatterbox")) as (request_list, _):
        timing = narration_service.narrate_script(script=_build_script(), language="en", output_root=Path(tempfile.mkdtemp()))
    opening, plain = timing["scenes"]
    harness.check("the opening's timing names its style and its 3 lines", opening["announcer"]["style"] == STYLE_ID
                  and len(opening["animations"]) == 3, str(opening["announcer"]))
    harness.check("the name's check is in its line", opening["animations"][2]["nameCheck"]["state"] == "passed",
                  str(opening["animations"][2].get("nameCheck")))
    harness.check("the next scene is narrated as before: no announcer record, its own check", "announcer" not in plain
                  and "announcerKind" not in plain["animations"][0] and plain["animations"][0]["voiceCheck"]["state"] == "passed",
                  str(plain["animations"][0]))
    harness.check("both scenes are at one rate, so the video can join them", opening["sampleRate"] == plain["sampleRate"] == RATE,
                  str((opening["sampleRate"], plain["sampleRate"])))
    harness.check("the video's first scene leads in with the narration's quiet before the opening's own",
                  opening["animations"][0]["start"] > 0.5, str(opening["animations"][0]["start"]))
    harness.check("the narration lasts both scenes", abs(timing["totalSeconds"] - (opening["duration"] + plain["duration"])) < 0.01,
                  str(timing["totalSeconds"]))
    zonos_request_list = [request for request in request_list if request.engine == "zonos3"]
    harness.check("the opening's 3 lines were spoken by ZONOS3-Mini with the style's seed", len(zonos_request_list) == 3
                  and all(request.seed for request in zonos_request_list), str(len(zonos_request_list)))


def _make_project() -> dict:
    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Model showdown", "long", "admin")
    scene = project["scenes"][0]
    scene["announcer"] = STYLE_ID
    scene["animations"] = [{"words": text, "mood": "calm", "events": [{"action": "show", "targets": []}], "announcerKind": kind}
                           for text, kind in zip(LINE_TEXT_LIST, KIND_LIST)]
    scene["animations"][2].update({"announcerName": "Qwen", "announcerSpelling": "Qwhen"})

    return project


def test_a_studio_projects_script_carries_the_announcer_style_and_each_lines_kind_name_and_spelling():
    project = _make_project()
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    studio_project_service.write_run_folder(project, output_file, "studio-build")
    script = json.loads((output_file.with_suffix("") / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    scene = script["scenes"][0]
    harness.check("the scene names the style", scene["announcer"] == STYLE_ID, str(scene))
    harness.check("each line carries its kind", [animation["announcerKind"] for animation in scene["animations"]] == KIND_LIST,
                  str(scene["animations"]))
    harness.check("the name line carries the name and the spelling", scene["animations"][2]["announcerName"] == "Qwen"
                  and scene["animations"][2]["announcerSpelling"] == "Qwhen", str(scene["animations"][2]))
    harness.check("a line with no name carries none", "announcerName" not in scene["animations"][0], str(scene["animations"][0]))


def test_a_project_that_cannot_be_spoken_as_an_opening_is_refused_by_name_before_anything_runs():
    unknown_style = _make_project()
    unknown_style["scenes"][0]["announcer"] = "no-such-style"
    no_kind = _make_project()
    del no_kind["scenes"][0]["animations"][1]["announcerKind"]
    name_not_in_words = _make_project()
    name_not_in_words["scenes"][0]["animations"][2]["announcerName"] = "Haiku"
    plain = _make_project()
    del plain["scenes"][0]["announcer"]
    for project, expected in ((unknown_style, "no-such-style"), (no_kind, "animation 2"), (name_not_in_words, "Haiku")):
        try:
            studio_project_service.check_project(project)
            harness.check(f"{expected} is refused", False, "the project was accepted")
        except BadTarget as refused:
            harness.check(f"{expected} is refused and named", expected in str(refused), str(refused))
    studio_project_service.check_project(plain)
    harness.check("a scene with no announcer style is accepted whatever its animations carry", True)
