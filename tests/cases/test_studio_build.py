"""`mvs build --project`: a Media Vibe Studio project turned into the run folder d2v reads, and into a video with no
worker. The projects are made with the studio's own `project_store`, so the file's shape is the one the studio writes."""

import copy
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness
from support import kokoro_voice

import cli
import config
from cli import build_command
from models import output_contract
from models.run_errors import BadTarget
from services import avatar_look_service
from steps import chain_dispatch_service
from services import presenter_place_service
from services import run_input_service
from services import script_validation_service
from services import studio_project_service
from services import workflow_compile_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

PIE_DATA = {"donut": True, "centre": {"value": "48,000", "caption": "visits a month"},
            "slices": [{"id": "search", "label": "Search", "value": 52}, {"id": "social", "label": "Social", "value": 21},
                       {"id": "direct", "label": "Direct", "value": 27}]}
PLACE_STYLE = "who-is-place"                                 # the style whose every type brings its own template
PLACE_PART_BY_SCENE = {"hook": 1, "where-dive": 2, "where-map": 2, "what-you-see": 3, "story-walk": 4, "story-press": 4,
                       "turning-point": 5, "fact-number": 6, "fact-made": 6, "fact-size": 6, "fact-picture": 6,
                       "going-there-map": 7, "going-there-numbers": 7, "today": 8, "closing": 8}   # each scene's part of the style, by the name in its id
PLACE_TOOLS = {"spotlight_photo", "place_dive", "map", "screen_recording", "clipping_photo", "footage_mix", "stat_blocks"}   # the tools the style's scene plan names


def _make_project(kind: str,
                  avatar: dict) -> tuple[dict, Path]:
    """A project the studio made: its opening title card and one pie scene, both with words in the narrator's plain
    reading (the tests turn it into a who-is project, whose lines carry no mood); gives it and its file."""

    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Traffic report", kind, "admin")
    project["scenes"][0]["animations"] = [{"words": "Welcome to the traffic report.", "mood": "neutral",
                                      "events": [{"action": "show", "targets": []}]}]
    project["scenes"].append({"id": "scene-2", "title": "Traffic sources", "template": "pie", "data": PIE_DATA,
                              "animations": [{"words": "Search brings more than half of the visits.", "mood": "neutral",
                                         "events": [{"action": "highlight", "targets": ["search"]}]}],
                              "avatar": avatar})
    project_store.save_project(projects_dir, project["folder"], project, "admin")

    return project, projects_dir / project["folder"] / project_store.PROJECT_FILE


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_folder(project: dict) -> tuple[Path, list[str]]:
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    slug_list = studio_project_service.write_run_folder(project, output_file, "studio-build")

    return output_file.with_suffix(""), slug_list


def test_the_project_is_written_as_the_files_every_run_reads():
    project, _ = _make_project("short", {"shape": "circle", "corner": "top-right", "size": "small"})
    project["scenes"][1]["animations"][0]["mood"] = "happy"   # a project with no playbook may give a line a mood
    root, slug_list = _write_folder(project)
    harness.check("the scenes' ids are s01-, s02- and the title's words",
                  slug_list == ["s01-traffic-report", "s02-traffic-sources"], str(slug_list))
    script = _read_json(root / output_contract.SCRIPT_FILE)
    harness.check("the script holds the owner's words and moods, one animation each",
                  [(animation["text"], animation["mood"]) for animation in script["scenes"][1]["animations"]]
                  == [("Search brings more than half of the visits.", "happy")], str(script["scenes"][1]))
    harness.check("the cue names the owner's action", script["scenes"][1]["animations"][0]["cue"] == "highlight search")
    direction = _read_json(root / output_contract.DIRECTION_FILE)
    harness.check("the direction has the owner's tool and a small shot per animation",
                  [(scene["template"], [shot["layout"] for shot in scene["shots"]]) for scene in direction["scenes"]]
                  == [("chapter", ["small"]), ("pie", ["small"])], str(direction["scenes"]))
    harness.check("the project's look and no music", direction["style"] == "dark" and direction["music"] == "")
    spec = _read_json(root / output_contract.ITEMS_DIR_NAME / "s02-traffic-sources.json")
    harness.check("the scene's spec has its header, its data and its events on animation 1",
                  spec["header"] == "Traffic sources" and spec["web_data"] == PIE_DATA
                  and spec["animations"][0]["events"][0]["action"] == "highlight", str(spec)[:300])
    run_input = run_input_service.read_run_input(root)
    harness.check("the run is a tall voiced video whose presenter is a still", run_input["videoFormat"] == "shorts"
                  and run_input["outputKind"] == "video" and run_input["presenterStage"] == "draft"
                  and run_input["isWorkerFree"] is True and run_input["profile"] == "studio-build")
    outline = _read_json(root / output_contract.LOOP_ITEMS_FILE)
    harness.check("the outline names the scenes in order with their tools",
                  [(item["slug"], item["kind"]) for item in outline["items"]]
                  == [("s01-traffic-report", "chapter"), ("s02-traffic-sources", "pie")], str(outline["items"]))


def test_an_animation_with_a_subtitle_of_its_own_is_written_with_it():
    # a video spoken in one language and read in another: `subtitle` holds the words shown, `words` the words spoken
    project, _ = _make_project("short", {"shape": "none", "corner": "top-right", "size": "small"})
    project["scenes"][1]["animations"][0]["subtitle"] = "Die Suche bringt mehr als die Hälfte."
    root, _ = _write_folder(project)
    script = _read_json(root / output_contract.SCRIPT_FILE)
    first, second = script["scenes"][0]["animations"][0], script["scenes"][1]["animations"][0]
    harness.check("the script keeps the spoken words and the subtitle beside them",
                  second["text"] == "Search brings more than half of the visits."
                  and second["subtitle"] == "Die Suche bringt mehr als die Hälfte.", str(second))
    harness.check("an animation with none gets none", "subtitle" not in first, str(first))


def test_the_build_is_told_the_longest_its_style_allows_defect():
    # Defect: a long place video's build drew on with 1149 s of narration under a 15-minute style, since the build was never
    # told the style's limit. Fix: the Studio writes the style's `longest_video_seconds` into the run's input as `longestSeconds`.
    project, _ = _make_project("long", {"shape": "none", "corner": "top-right", "size": "small"})
    # a who-is project as the build takes it: every scene with its context, its turn and no title, every line with its link,
    # and its background music
    scene_list = [{**scene, "context": "What the viewer knows when this scene starts.", "titleIsDefault": True,
                   "turn": "from full to dry"} for scene in copy.deepcopy(project["scenes"])]
    words_before = ""
    for animation in [animation for scene in scene_list for animation in scene["animations"] if animation["words"]]:
        animation["link"] = {"kind": "goes_on", "picksUp": words_before}
        words_before = animation["words"]
    styled_project = {**project, "playbook": "who-is", "videoStyle": "who-is-place_long_15", "scenes": scene_list,
                      "thread": "The lake was lost for cotton.", "music": "aral-sea-dark-central-asia"}
    styled_root, _ = _write_folder(styled_project)
    plain_root, _ = _write_folder(project)

    harness.check("the long place style allows 900 s", run_input_service.read_run_input(styled_root)["longestSeconds"] == 900,
                  str(run_input_service.read_run_input(styled_root).get("longestSeconds")))
    harness.check("a project with no playbook names no limit", run_input_service.read_run_input(plain_root)["longestSeconds"] == 0)


def test_a_long_project_is_wide_and_each_scenes_avatar_is_kept():
    project, _ = _make_project("long", {"shape": "circle", "corner": "bottom-left", "size": "small", "face": "man"})
    root, slug_list = _write_folder(project)
    run_input = run_input_service.read_run_input(root)
    harness.check("wide", run_input["videoFormat"] == "landscape")
    looks = run_input["studioAvatars"]
    harness.check("the opening scene keeps the kind's own look, large",
                  looks[slug_list[0]]["shape"] == "circle" and looks[slug_list[0]]["size"] == "large"
                  and looks[slug_list[0]]["corner"] == "bottom-right", str(looks[slug_list[0]]))
    harness.check("the second scene's circle, corner and face are the owner's",
                  (looks[slug_list[1]]["shape"], looks[slug_list[1]]["corner"], looks[slug_list[1]]["face"],
                   looks[slug_list[1]]["isDefault"]) == ("circle", "bottom-left", "man", False), str(looks[slug_list[1]]))


def test_the_build_refuses_a_drawn_picture_no_critic_checked_defect():
    # Defect: `mvs build` wrote the run folder of a project whose drawn pictures had no critic's words and whose type its
    # style does not have, since it checked only the scenes' shape; only `mvs run` read the project's whole check.
    # Fix: writing the run folder runs the project's whole check first.
    project, _ = _make_project("short", {"shape": "none", "corner": "top-right", "size": "small"})
    project["pictures"] = [{"file": "drawn.png", "credit": "Picture made by FLUX.2 klein", "drawn": True, "review": {}}]
    try:
        _write_folder(project)
    except BadTarget as refusal:
        harness.check("the refusal names the drawn picture", "'drawn.png'" in str(refusal), str(refusal))
        return
    harness.check("a drawn picture with no review is refused", False, "the run folder was written")


def test_the_build_refuses_a_music_track_the_library_does_not_hold_before_any_scene_defect():
    # Defect: a project named its music "slow-cinematic-piano.mp3", every scene was drawn, and only the assembly found
    # that the library knows the track as "slow-cinematic-piano". Fix: the project's check refuses it first.
    project, _ = _make_project("short", {"shape": "none", "corner": "top-right", "size": "small"})
    try:
        _write_folder({**project, "music": "slow-cinematic-piano.mp3"})
    except BadTarget as refusal:
        harness.check("the refusal names the track and the library's ids", "'slow-cinematic-piano.mp3'" in str(refusal)
                      and "slow-cinematic-piano," in str(refusal), str(refusal))
        return
    harness.check("an unknown music track is refused", False, "the run folder was written")


def test_a_scene_whose_avatar_is_a_box_is_refused_by_name_defect():
    # Defect: a scene of a Long video showed the talking face in a square frame, because its avatar said "box" and the
    # build drew it so. Fix: the face is always in a circle, so a scene whose avatar says "box" is refused by name.
    project, _ = _make_project("long", {"shape": "box", "corner": "bottom-left", "size": "small", "face": "man"})
    try:
        _write_folder(project)
    except BadTarget as refusal:
        harness.check("the refusal names the box and the shapes there are",
                      "'box'" in str(refusal) and "none, circle" in str(refusal), str(refusal))
        return
    harness.check("a box avatar is refused", False, "the run folder was written with a box avatar")


def test_a_scene_with_no_avatar_is_written_with_none():
    project, _ = _make_project("short", {"shape": "none"})
    root, slug_list = _write_folder(project)
    harness.check("none", run_input_service.read_run_input(root)["studioAvatars"][slug_list[1]] == {"shape": "none"})


def test_the_default_look_is_the_presenters_own_place():
    video = config.settings.video
    harness.check("tall: a small circle at the top right is where d2v's presenter stands",
                  avatar_look_service.find_avatar_place(is_tall=True, corner="top-right", size="small")
                  == presenter_place_service.find_presenter_place(video=video, is_tall=True)
                  and avatar_look_service.is_default_look(True, "top-right", "small"))
    harness.check("wide: a small circle at the bottom right is where it stands",
                  avatar_look_service.find_avatar_place(is_tall=False, corner="bottom-right", size="small")
                  == presenter_place_service.find_presenter_place(video=video, is_tall=False)
                  and avatar_look_service.is_default_look(False, "bottom-right", "small"))
    harness.check("another corner or a large circle is not the default",
                  not avatar_look_service.is_default_look(True, "top-left", "small")
                  and not avatar_look_service.is_default_look(True, "top-right", "large"))
    for corner in avatar_look_service.CORNERS:
        for size in avatar_look_service.SIZES:
            for is_tall in (True, False):
                left, top, side = avatar_look_service.find_avatar_place(is_tall=is_tall, corner=corner, size=size)
                width, height = (1080, 1920) if is_tall else (1920, 1080)
                harness.check(f"{'tall' if is_tall else 'wide'} {corner} {size} lies on the screen",
                              left >= 0 and top >= 0 and left + side <= width and top + side <= height,
                              f"{(left, top, side)}")


def test_what_no_video_can_be_made_from_is_refused_by_name():
    project, _ = _make_project("short", {"shape": "none"})
    project["scenes"][1]["animations"][0]["words"] = "  "
    for name, change, expected in (
            ("an animation with no words", lambda: None, "scene 2 (Traffic sources), animation 1 has no words"),
            ("a tool d2v does not have", lambda: project["scenes"][1].update(template="nope", animations=[
                {"words": "Hi.", "mood": "calm", "events": []}]), "uses the tool 'nope'"),
            ("a scene with no animation", lambda: project["scenes"][1].update(template="pie", animations=[]),
             "scene 2 (Traffic sources) has no animation")):
        change()
        try:
            _write_folder(project)
            message = ""
        except BadTarget as refused:
            message = str(refused)
        harness.check(f"{name} is refused", expected in message, message)


def test_a_project_with_no_scene_or_a_wrong_kind_is_refused():
    project, project_file = _make_project("short", {"shape": "none"})
    for name, change, expected in (("no scene", {"scenes": []}, "holds no scene"),
                                   ("a wrong kind", {"kind": "medium"}, "not one of")):
        broken = {**project, **change}
        broken_file = project_file.with_name(f"{name.replace(' ', '-')}.json")
        broken_file.write_text(json.dumps(broken), encoding="utf-8")
        try:
            studio_project_service.read_project(broken_file)
            message = ""
        except BadTarget as refused:
            message = str(refused)
        harness.check(f"{name} is refused", expected in message, message)


def test_a_short_whose_tool_does_not_fit_the_tall_frame_is_listed():
    project, _ = _make_project("short", {"shape": "none"})
    render = config.settings.render
    all_tall = render.tall_templates
    render.tall_templates = [name for name in all_tall if name != "pie"]     # as if the pie did not fit the tall frame
    try:
        harness.check("the scene is named with its tool",
                      any("pie" in line and "scene 2" in line
                          for line in studio_project_service.list_tall_template_refusals(project)))
    finally:
        render.tall_templates = all_tall
    harness.check("a template that fits is not listed", studio_project_service.list_tall_template_refusals(project) == [])
    project["kind"] = "long"
    harness.check("a Long has none", studio_project_service.list_tall_template_refusals(project) == [])


def _make_scene(title: str,
                template: str,
                action: str = "") -> dict:
    """A scene of `template` with one sentence, its one event `action` when one is given."""

    event_list = [{"action": action, "targets": ["face"]}] if action else []

    return {"title": title, "template": template, "data": {}, "animations": [{"words": "A sentence.", "events": event_list}]}


def test_a_video_that_uses_one_tool_too_much_is_refused_defect():
    # Defect: a who-is video of 16 scenes had 4 film reels and 4 spotlight photos, two brush scenes in a row passed, and a
    # brush could circle again and again: the constitution said "no one tool too much" with no number, so nobody counted.
    # Fix: a tool builds at most 2 scenes (one more for every 8 scenes of a long video), two scenes in a row never share a
    # tool, and the brush paints one circle in a whole video.
    tool_list = ["spotlight_photo", "film_reel", "text_card", "film_reel", "spotlight_photo", "film_reel", "memorial_photo"]
    scene_list = [_make_scene(title=f"scene {number}", template=tool) for number, tool in enumerate(tool_list, start=1)]
    refusal_list = studio_project_service.list_tool_use_refusals({"scenes": scene_list})
    harness.check("a tool that builds 3 of 7 scenes is refused, named with its count",
                  any("film_reel builds 3 of the 7 scenes" in line for line in refusal_list), str(refusal_list))
    harness.check("a tool that builds 2 scenes is not refused", not any("spotlight_photo builds" in line for line in refusal_list), str(refusal_list))
    in_a_row_list = [_make_scene(title="first", template="film_reel"), _make_scene(title="second", template="film_reel")]
    harness.check("two scenes in a row with the same tool are refused, both named",
                  any("'first' and 'second'" in line for line in studio_project_service.list_tool_use_refusals({"scenes": in_a_row_list})))
    arabic_scene_list = [{"id": "s01", "template": "boardgame_quote", "data": {"words": "لن أتوقف"}},
                         {"id": "s02", "template": "gramophone_quote", "data": {"words": "لن أتوقف"}},
                         {"id": "s03", "template": "boardgame_quote", "data": {"words": "I will not stop"}}]
    right_to_left_list = studio_project_service.list_right_to_left_refusals({"scenes": arabic_scene_list})
    harness.check("Arabic words are refused only in a tool that would place them left to right",
                  len(right_to_left_list) == 1 and "'s01'" in right_to_left_list[0], str(right_to_left_list))
    circle_list = [_make_scene(title="one", template="brush_photo", action="circle"), _make_scene(title="cut", template="text_card"),
                   _make_scene(title="two", template="brush_photo", action="circle")]
    harness.check("a second brush circle in the video is refused",
                  any("2 circles" in line for line in studio_project_service.list_tool_use_refusals({"scenes": circle_list})))
    eight_tool_list = ["film_reel", "text_card", "spotlight_photo", "memorial_photo", "pie", "globe", "timeline", "motion"]
    long_scene_list = [_make_scene(title=f"scene {number}", template=tool) for number, tool in enumerate(eight_tool_list * 3, start=1)]
    long_refusal_list = studio_project_service.list_tool_use_refusals({"scenes": long_scene_list})
    harness.check("a video of 24 scenes lets a tool build 3 scenes, one for every 8", long_refusal_list == [], str(long_refusal_list))
    template_file = config.PLAYBOOK_ROOT / "agent-context" / "styles" / "examples" / "who-is-actor" / "template" / "project.json"
    harness.check("the who-is actor template passes the check", studio_project_service.list_tool_use_refusals(json.loads(template_file.read_text())) == [],
                  str(studio_project_service.list_tool_use_refusals(json.loads(template_file.read_text()))))


def test_an_oscar_said_over_a_wall_of_records_is_refused_defect():
    # Defect: a singer Short said "won an Oscar" while the screen showed a record, though the style asked for the award itself.
    # Fix: the build refuses a sentence on the record wall that names another award than a record award.
    project, _ = _make_project(kind="short", avatar={"shape": "none", "corner": "top-right", "size": "small"})
    wall = {"id": "songs", "title": "The songs", "template": "gold_disc_wall",
            "data": {"genre": "rock", "artist": "The Singer", "records": [{"id": "one", "title": "One"}, {"id": "two", "title": "Two"}]},
            "avatar": {"shape": "none", "corner": "top-right", "size": "small"}}
    refused_dict = {"Their song won an Oscar in two thousand eight.": "Oscar", "The film took two Academy Awards.": "Academy Awards",
                    "It brought her an Emmy Award.": "Emmy", "The record won Grammys.": "Grammys"}
    for words, award in refused_dict.items():
        project["scenes"][1:] = [{**wall, "animations": [{"words": words, "mood": "neutral", "events": [{"action": "award", "targets": ["one"]}]}]}]
        message = ""
        try:
            studio_project_service.check_project(project)
        except BadTarget as error:
            message = str(error)
        harness.check(f"{words!r} over the wall is refused, with the award named", f"'songs' says '{award}'" in message, message)
    for words in ("She wrote it with Oscar Hammerstein.", "The album went gold.", "He won over the crowd."):
        project["scenes"][1:] = [{**wall, "animations": [{"words": words, "mood": "neutral", "events": [{"action": "award", "targets": ["one"]}]}]}]
        message = ""
        try:
            studio_project_service.check_project(project)
        except BadTarget as error:
            message = str(error)
        harness.check(f"{words!r} over the wall is not taken for an award", "wall of records" not in message, message)


def test_a_video_that_sweeps_from_photo_to_photo_again_and_again_is_refused_defect():
    # Defect: a quotation video about an actor swept, blurred like wind, to four photos one after the other; rule 37 named the
    # brush only, so nobody read it as a rule about the sweep. The owner: at most once in a video.
    # Fix: the build counts every `stop` after a tour scene's first photo and refuses a second sweep; the singer style, whose
    # life scene the owner likes with its sweeps, keeps them.
    def make_tour_project(stop_count: int,
                          video_style: str) -> dict:
        tour_scene = {**_make_scene(title="life", template="tour_photos"), "id": "s02-life"}
        tour_scene["animations"] = [{"words": "A sentence.", "events": [{"action": "stop", "targets": [f"stop-{number}"]}]}
                                    for number in range(stop_count)]
        project = {"scenes": [_make_scene(title="opening", template="spotlight_photo"), tour_scene]}

        return {**project, "playbook": "who-is", "videoStyle": video_style} if video_style else project

    refusal_list = studio_project_service.list_tool_use_refusals(make_tour_project(stop_count=5, video_style="quotation"))
    harness.check("four sweeps in a quotation video are refused, with their count and their scene",
                  len(refusal_list) == 1 and "comes 4 times" in refusal_list[0] and "s02-life" in refusal_list[0], str(refusal_list))
    harness.check("a video of no playbook is held to the same rule",
                  len(studio_project_service.list_tool_use_refusals(make_tour_project(stop_count=3, video_style=""))) == 1)
    harness.check("one sweep in a video passes",
                  studio_project_service.list_tool_use_refusals(make_tour_project(stop_count=2, video_style="quotation")) == [])
    harness.check("a singer's life scene keeps its sweeps",
                  studio_project_service.list_tool_use_refusals(make_tour_project(stop_count=5, video_style="who-is-singer")) == [])


def test_an_action_its_tool_does_not_have_is_refused_before_the_voice_is_spoken_defect():
    # Defect: a place Short gave a photo mix scene the spotlight's `wide` move; the build spoke the whole narration and drew
    # the other scenes before it refused that scene, about 25 minutes in. Fix: the build reads every event's action against
    # its tool before the voice and refuses an unknown one by name, with the tool's own actions.
    scene_list = [_make_scene(title="mix", template="footage_mix", action="wide"), _make_scene(title="light", template="spotlight_photo", action="wide")]
    refusal_list = studio_project_service.list_unknown_action_refusals({"scenes": scene_list})
    harness.check("the photo mix's `wide` is refused, naming the scene, the action and the tool's actions",
                  len(refusal_list) == 1 and "'mix'" in refusal_list[0] and "`wide`" in refusal_list[0] and "show" in refusal_list[0],
                  str(refusal_list))
    _, project_file = _make_project("short", {"shape": "circle", "corner": "top-right", "size": "small"})
    project = json.loads(project_file.read_text())
    project["scenes"][0]["animations"][0].setdefault("events", []).append({"action": "no_such_move", "targets": []})
    project_file.write_text(json.dumps(project))
    exit_code, lines, model_calls = _build(project_file, Path(tempfile.mkdtemp()) / "video.mp4")
    harness.check("the build stops before any voice, naming the unknown action",
                  exit_code != 0 and any("no_such_move" in line for line in lines) and not any("phase 3" in line for line in lines),
                  "\n".join(lines[-6:]))


def test_a_scene_that_shows_nothing_at_its_start_is_refused_before_any_drawing_defect():
    # Defect: a scene whose first sentence had no event was refused only at its own drawing, after four scenes had been drawn.
    # Fix: the build names every such scene before it draws one; the voice alone may still be made before the scenes are planned.
    scene_list = [_make_scene(title="planned", template="spotlight_photo", action="focus"), _make_scene(title="empty", template="clipping_photo"),
                  _make_scene(title="board", template="chalkboard")]
    for scene in scene_list:
        scene["id"] = scene["title"]
    refusal_list = studio_project_service.list_empty_opening_refusals({"scenes": scene_list})
    harness.check("only the scene with an empty start is named", len(refusal_list) == 1 and "'empty'" in refusal_list[0], str(refusal_list))
    _, project_file = _make_project("short", {"shape": "none"})
    project = json.loads(project_file.read_text())
    project["scenes"][0]["animations"][0]["events"] = []
    project_file.write_text(json.dumps(project))
    exit_code, lines, _ = _build(project_file, Path(tempfile.mkdtemp()) / "video.mp4")
    harness.check("the build stops before the voice and the drawing", exit_code != 0 and any("shows nothing in its first animation" in line for line in lines)
                  and not any("phase 3" in line for line in lines), "\n".join(lines[-4:]))


def test_a_build_on_a_nearly_full_disk_is_refused_before_its_voice_is_spoken_defect():
    # Defect: a place Short's build ran out of disk twice at its scene renders, each after about 20 minutes of voice and
    # drawing, and no video came out. Fix: a build refuses to start, naming the free space, when the disk holding the
    # project has less room than a build needs.
    _, project_file = _make_project("short", {"shape": "circle", "corner": "top-right", "size": "small"})
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    real_read = studio_project_service.read_free_bytes
    studio_project_service.read_free_bytes = lambda folder: 300 * 1024 ** 2
    try:
        exit_code, lines, model_calls = _build(project_file, output_file)
    finally:
        studio_project_service.read_free_bytes = real_read
    harness.check("the build stops before anything is made", exit_code == 2 and not output_file.with_suffix("").exists(),
                  f"{exit_code} {lines}")
    harness.check("it names the free space and what to do",
                  any("has 0.3 GB free and a build needs 2 GB" in line for line in lines), str(lines))
    harness.check("enough room lets it through",
                  studio_project_service.find_free_disk_refusal(project_file.parent) is None
                  or studio_project_service.read_free_bytes(project_file.parent) < studio_project_service.BUILD_FREE_DISK_BYTES)


def _make_tv_scene(play_animation: int,
                   clip_start: float,
                   film_sound: bool = False) -> dict:
    """A TV clip scene of two sentences of the voice and one of the clip's own sound, playing from `play_animation`."""

    animation_list = [{"words": "He was found at a reading.", "events": []},
                      {"words": "He told how that evening went.", "events": []},
                      {"words": "We have found the captain.", "recording": "resource:talk.mp4@61.2-68.9", "events": []}]
    animation_list[play_animation - 1]["events"] = [{"action": "play", "targets": []}]

    return {"title": "his own voice", "template": "screen_recording", "animations": animation_list,
            "data": {"src": "resource:talk.mp4", "layout": "tv", "clip_start": clip_start, "film_sound": film_sound}}


def test_a_recording_cut_longer_than_the_voice_step_takes_is_refused_before_the_build_defect():
    # Defect: a long video's project passed every check before the build with a recording cut of 22.4 s, and the voice step
    # refused it 7 minutes into the build, after other lines were spoken.
    # Fix: the project check refuses a cut the voice step would refuse, by the same rule, before anything is spoken.
    def make_project(recording: str) -> dict:
        return {"scenes": [{"title": "his own voice", "template": "screen_recording",
                            "animations": [{"words": "He told the room why.", "events": []},
                                           {"words": "", "recording": recording, "events": []}]}]}

    good_list = studio_project_service.list_recording_length_refusals(make_project("resource:talk.mp4@19.3-37.2"))
    harness.check("a cut of 17.9 s passes", good_list == [], str(good_list))
    long_list = studio_project_service.list_recording_length_refusals(make_project("resource:talk.mp4@19.3-41.7"))
    harness.check("a cut of 22.4 s is refused by its scene and its length", len(long_list) == 1 and "his own voice" in long_list[0]
                  and "22.4 s" in long_list[0], str(long_list))
    empty_list = studio_project_service.list_recording_length_refusals(make_project("resource:talk.mp4@30.0-30.0"))
    harness.check("a cut of no length is refused", len(empty_list) == 1, str(empty_list))


def test_a_tv_clip_that_plays_under_the_voice_or_out_of_step_is_refused_defect():
    # Defect: a TV clip of a talk started playing while the voice spoke, so the man on the TV talked with no sound, and its
    # sound came later from another second of the talk than the picture showed: picture and sound were out of step.
    # Fix: the clip plays only once the voice is done, at the sentence that carries its sound, from that sound's second.
    good_refusal_list = studio_project_service.list_recording_scene_refusals({"scenes": [_make_tv_scene(play_animation=3, clip_start=61.2)]})
    harness.check("a clip that plays with its own sound, from its sound's second, passes", good_refusal_list == [], str(good_refusal_list))
    under_voice_list = studio_project_service.list_recording_scene_refusals({"scenes": [_make_tv_scene(play_animation=1, clip_start=61.2)]})
    harness.check("a clip that plays while the voice speaks is refused", any("while the voice speaks" in line for line in under_voice_list),
                  str(under_voice_list))
    out_of_step_list = studio_project_service.list_recording_scene_refusals({"scenes": [_make_tv_scene(play_animation=3, clip_start=52.0)]})
    harness.check("a clip whose picture starts at another second than its sound is refused",
                  any("61.2" in line and "52" in line for line in out_of_step_list), str(out_of_step_list))
    two_sound_list = studio_project_service.list_recording_scene_refusals({"scenes": [_make_tv_scene(play_animation=3, clip_start=61.2,
                                                                                                    film_sound=True)]})
    harness.check("a clip that plays its sound twice is refused", any("twice" in line for line in two_sound_list), str(two_sound_list))


def test_a_tv_clip_that_follows_another_picture_is_checked_by_its_own_start_second_defect():
    # Defect: a TV scene that stood on a still of one film, then changed to the film of the person speaking, was refused: the
    # check read the start second of the scene's first film, not of the film on screen when the person speaks.
    # Fix: the check reads the film the last `next` brought in.
    scene = _make_tv_scene(play_animation=3, clip_start=58.5)
    scene["data"]["src"] = "resource:chickens.mp4"
    scene["data"]["clips"] = [{"id": "talk", "src": "resource:talk.mp4", "clip_start": 61.2}]
    scene["animations"][1]["events"] = [{"action": "next", "targets": ["talk"]}, {"action": "pause", "targets": []}]
    good_refusal_list = studio_project_service.list_recording_scene_refusals({"scenes": [scene]})
    harness.check("the second film, played from its sound's second, passes", good_refusal_list == [], str(good_refusal_list))
    scene["animations"][1]["events"][0]["targets"] = []
    unnamed_list = studio_project_service.list_recording_scene_refusals({"scenes": [scene]})
    harness.check("a `next` that names no clip brings in the next one", unnamed_list == [], str(unnamed_list))
    scene["data"]["clips"][0]["clip_start"] = 52.0
    out_of_step_list = studio_project_service.list_recording_scene_refusals({"scenes": [scene]})
    harness.check("the second film out of step with its sound is refused", any("61.2" in line and "52" in line for line in out_of_step_list),
                  str(out_of_step_list))
    scene["data"]["clips"][0]["clip_start"] = 61.2
    scene["animations"][1]["events"][1] = {"action": "play", "targets": []}
    under_voice_list = studio_project_service.list_recording_scene_refusals({"scenes": [scene]})
    harness.check("the second film playing under the voice is refused", any("while the voice speaks" in line for line in under_voice_list),
                  str(under_voice_list))
    scene["animations"][1]["events"].pop()
    unpaused_list = studio_project_service.list_recording_scene_refusals({"scenes": [scene]})
    harness.check("a `next` with no pause plays the film too, so it is refused under the voice",
                  any("while the voice speaks" in line for line in unpaused_list), str(unpaused_list))


def test_a_drawing_without_three_prompt_passes_three_checks_and_the_persons_photo_is_refused_defect():
    # Defect: an actor Short's drawings were made from one prompt and judged once: a figure seen from behind had another
    # man's hair, colour and build, and a sentence on plastic surgery got a man beside an empty bed; the owner found both.
    # Fix: a drawing is kept only after three passes on its prompt and three checks of the picture (real, fits the story,
    # its people), and a drawing of the video's person is drawn from a free photo of him as its reference.
    def build_review(check_list: list[dict]) -> dict:
        return {"critic_saw": "a man on a hospital ward", "accepted": True,
                "prompt_passes": ["first", "second", "third"], "checks": check_list,
                "self_check": [{"question": name, "answer": "a doctor marks a face", "passed": True}
                               for name in studio_project_service.DRAWING_SELF_CHECK_QUESTIONS]}

    passed_list = [{"pass": name, "critic_saw": "a doctor marks the face of a man for surgery", "passed": True}
                   for name in studio_project_service.DRAWING_CHECK_PASSES]
    failed_story_list = [{**check, "passed": check["pass"] != "story"} for check in passed_list]
    picture_list = [{"file": "real.jpg", "credit": "Photo by someone, CC BY-SA 4.0"},
                    {"file": "good.png", "credit": "Picture made by FLUX.2 klein", "drawn": True, "person": "the actor",
                     "reference": "real.jpg", "review": build_review(check_list=passed_list)},
                    {"file": "one-prompt.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
                     "review": {**build_review(check_list=passed_list), "prompt_passes": ["only one"]}},
                    {"file": "two-checks.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
                     "review": build_review(check_list=passed_list[:2])},
                    {"file": "bed.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
                     "review": build_review(check_list=failed_story_list)},
                    {"file": "no-reference.png", "credit": "Picture made by FLUX.2 klein", "drawn": True, "person": "the actor",
                     "review": build_review(check_list=passed_list)},
                    {"file": "drawn-reference.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
                     "person": "the actor", "reference": "good.png", "review": build_review(check_list=passed_list)}]
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list})
    refused_file_list = [picture["file"] for picture in picture_list
                         if any(repr(picture["file"]) in line for line in refusal_list)]

    harness.check("one prompt pass, two checks, a failed story check, no reference photo and a drawn reference are refused",
                  refused_file_list == ["one-prompt.png", "two-checks.png", "bed.png", "no-reference.png",
                                        "drawn-reference.png"], str(refusal_list))
    harness.check("the failed check is named", any("'story'" in line for line in refusal_list if "'bed.png'" in line),
                  str(refusal_list))


def test_a_drawing_made_by_code_passes_the_same_review_and_never_shows_the_videos_person():
    # A picture with no real person in it may be drawn by code (picture-protocol.md part 4): it passes the build on the
    # same review as a model's drawing, and one that names the video's person is refused, since code copies no one's
    # hair, head or build from a photo.
    review = {"critic_saw": "a motorbike on a night road at a hairpin bend", "accepted": True,
              "prompt_passes": ["a motorbike at night", "a motorbike leaning into a hairpin bend", "the same, wet road, one headlight"],
              "self_check": [{"question": name, "answer": "a motorbike at a bend, no rider's face", "passed": True}
                             for name in studio_project_service.DRAWING_SELF_CHECK_QUESTIONS],
              "checks": [{"pass": name, "critic_saw": "a motorbike leaning into a bend at night", "passed": True}
                         for name in studio_project_service.DRAWING_CHECK_PASSES]}
    code_credit = f"{studio_project_service.CODE_DRAWN_CREDIT} with Code2Image Master, style graphite"
    picture_list = [{"file": "real.jpg", "credit": "Photo by someone, CC BY-SA 4.0"},
                    {"file": "bend.png", "credit": code_credit, "drawn": True, "review": review},
                    {"file": "rider.png", "credit": code_credit, "drawn": True, "person": "the actor", "reference": "real.jpg",
                     "review": review}]
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list})

    harness.check("a drawing made by code with its whole review passes", not any("'bend.png'" in line for line in refusal_list),
                  str(refusal_list))
    harness.check("a drawing made by code that shows the video's person is refused, even with a real photo as reference",
                  any("'rider.png'" in line and "drawn by code" in line for line in refusal_list), str(refusal_list))


def test_a_drawing_its_maker_did_not_check_or_no_critic_held_against_its_prompt_is_refused_defect():
    # Defect: drawn people did not look like the person the video is about (another height, another build), and the
    # pictures missed what their prompts asked for: the maker never looked at its own picture, and no critic saw the
    # prompt a picture was drawn from. The owner: "the critical agent should see the prompt that used to generate the
    # images", and the maker "should validate the output images and ... ask itself couple of questions".
    # Fix: the picture protocol's self-check (shows, scene, person, look, body) and a critic's `prompt` check are kept in
    # the review, and the build refuses a drawing that lacks either or failed either.
    self_check_list = [{"question": name, "answer": "close enough: the window is smaller", "passed": True}
                       for name in studio_project_service.DRAWING_SELF_CHECK_QUESTIONS]
    check_list = [{"pass": name, "critic_saw": "a tall broad man at a window of stars", "passed": True}
                  for name in studio_project_service.DRAWING_CHECK_PASSES]

    def build_picture(file: str, self_list: list[dict], critic_list: list[dict]) -> dict:
        return {"file": file, "credit": "Picture made by FLUX.2 klein", "drawn": True,
                "review": {"critic_saw": "a captain on his bridge", "accepted": True,
                           "prompt_passes": ["first", "second", "third"], "self_check": self_list, "checks": critic_list}}

    picture_list = [build_picture("good.png", self_check_list, check_list),
                    build_picture("unchecked.png", [], check_list),
                    build_picture("no-person-line.png", [line for line in self_check_list if line["question"] != "person"],
                                  check_list),
                    build_picture("not-close.png", [{**line, "answer": "not close: no window", "passed": False}
                                                    if line["question"] == "scene" else line for line in self_check_list],
                                  check_list),
                    build_picture("no-prompt-check.png", self_check_list,
                                  [check for check in check_list if check["pass"] != "prompt"]),
                    build_picture("prompt-failed.png", self_check_list,
                                  [{**check, "passed": False} if check["pass"] == "prompt" else check
                                   for check in check_list])]
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list})
    refused_file_list = [picture["file"] for picture in picture_list
                         if any(repr(picture["file"]) in line for line in refusal_list)]

    harness.check("no self-check, a missing self-check question, a failed one, no prompt check and a failed one are "
                  "refused; a drawing with both passes",
                  refused_file_list == ["unchecked.png", "no-person-line.png", "not-close.png", "no-prompt-check.png",
                                        "prompt-failed.png"], str(refusal_list))
    harness.check("the missing self-check question and the failed one are named",
                  any("'person'" in line for line in refusal_list if "'no-person-line.png'" in line)
                  and any("'scene'" in line for line in refusal_list if "'not-close.png'" in line), str(refusal_list))
    harness.check("the missing prompt check is named",
                  any("'prompt'" in line for line in refusal_list if "'no-prompt-check.png'" in line), str(refusal_list))


def _list_best_of_tries_refusals(failed_check: str = "", failed_question: str = "", **review_change) -> list[str]:
    """Give me the build's refusals of one drawing kept as the best of six tries, with every try's score and the line
    naming who chose it; `failed_check` and `failed_question` fail one of its checks, `review_change` replaces or, with
    None, leaves out a field of its review."""
    review = {"critic_saw": "a man on a porch", "accepted": True, "best_of_tries": 6, "prompt_passes": ["a", "b", "c"],
              "self_check": [{"question": name, "answer": "seen", "passed": name != failed_question}
                             for name in studio_project_service.DRAWING_SELF_CHECK_QUESTIONS],
              "checks": [{"pass": name, "critic_saw": "seen", "passed": name != failed_check, "score": 4}
                         for name in studio_project_service.DRAWING_CHECK_PASSES],
              "try_scores": [{"file": "try1.png", "refused_by_maker": "two lids"}]
                            + [{"file": f"try{number}.png", "score": number} for number in range(2, 7)],
              "rule_42": "Put in by rule 42 on the choice of the video's maker: the closest to the sentence."}
    review.update(review_change)
    picture = {"file": "kept.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
               "review": {name: value for name, value in review.items() if value is not None}}
    return studio_project_service.list_drawn_picture_refusals({"pictures": [picture]})


def test_the_best_of_six_failed_tries_goes_in():
    # The owner: "Make it six try and if six try failed you ask the critical or you pick the one with the least critic,
    # the best image." With every try's score and who chose it, a failed story or prompt check goes in.
    for failed_check in ("story", "prompt", "real"):
        refusal_list = _list_best_of_tries_refusals(failed_check=failed_check)
        harness.check(f"the best of six whose {failed_check} check failed goes in", refusal_list == [], str(refusal_list))
    refusal_list = _list_best_of_tries_refusals(failed_question="look", law_level="LOW TO MODERATE", best_of_tries=8,
                                                try_scores=[{"score": 4}] * 8)
    harness.check("the best of eight with a failed look and a low law level goes in", refusal_list == [], str(refusal_list))


def test_the_best_of_six_needs_its_tries_scores_and_who_chose_it_defect():
    # Defect: a drawing of a boy making his sick mother laugh went in as "the best of six", with no record of the tries,
    # and the mother read as crying. A failed check goes in only with six tries, each try's score and who chose it.
    case_dict = {"five tries": {"best_of_tries": 5},
                 "no try scores": {"try_scores": None},
                 "five try scores": {"try_scores": [{"score": 4}] * 5},
                 "a try with neither score nor reason": {"try_scores": [{"score": 4}] * 5 + [{"file": "try6.png"}]},
                 "nobody named": {"rule_42": None}}
    for case_name, review_change in case_dict.items():
        for failed_check in ("story", "prompt"):
            refusal_list = _list_best_of_tries_refusals(failed_check=failed_check, **review_change)
            harness.check(f"the best of six with {case_name} and a failed {failed_check} check is refused",
                          any(f"'{failed_check}'" in line for line in refusal_list), str(refusal_list))


def test_the_best_of_six_never_keeps_wrong_people_a_face_letters_or_a_law_risk():
    refusal_list = _list_best_of_tries_refusals(failed_check="people")
    harness.check("a failed people check is never kept", any("'people'" in line for line in refusal_list),
                  str(refusal_list))
    refusal_list = _list_best_of_tries_refusals(failed_question="body")
    harness.check("a face, letters or a wrong body part are never kept", any("'body'" in line for line in refusal_list),
                  str(refusal_list))
    for law_level in ("MODERATE", "HIGH"):
        refusal_list = _list_best_of_tries_refusals(law_level=law_level)
        harness.check(f"a picture the law review rates {law_level} is refused",
                      any(law_level in line for line in refusal_list), str(refusal_list))


def test_a_drawing_shown_only_in_a_negative_sketch_strip_needs_no_critic():
    # The owner, of an actor Short's opening strip of role drawings in the negative look: "Since they are this negative
    # effect, so you don't need a critic." A drawing shown anywhere else still needs a fresh critic's accepted review.
    picture_list = [{"file": "role.png", "credit": "Picture made by FLUX.2 klein", "drawn": True},
                    {"file": "both.png", "credit": "Picture made by FLUX.2 klein", "drawn": True}]
    strip = {"template": "sketch_strip", "data": {"look": "negative", "sketches": [{"id": "a", "src": "resource:role.png"},
                                                                                   {"id": "b", "src": "resource:both.png"}]}}
    reel = {"template": "film_reel", "data": {"frames": [{"id": "f", "src": "resource:both.png"}]}}
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list, "scenes": [strip, reel]})
    harness.check("the strip-only drawing passes and the one also on the reel is refused",
                  not any("role.png" in line for line in refusal_list) and any("both.png" in line for line in refusal_list),
                  str(refusal_list))
    plain_strip = {"template": "sketch_strip", "data": {"look": "pencil", "sketches": [{"id": "a", "src": "resource:role.png"}]}}
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list[:1], "scenes": [plain_strip]})
    harness.check("a strip in another look still needs the critic", any("role.png" in line for line in refusal_list),
                  str(refusal_list))


def test_a_drawn_picture_no_fresh_critic_accepted_is_refused_defect():
    # Defect: a video's drawings went out checked only by the agent that ordered them: the owner recognised one role of
    # fourteen, and a drawing of the person's mother wore a headscarf a viewer reads as a religious veil.
    # Fix: a drawn picture is used only with a fresh critic's accepted review in the project (constitution rule 42).
    accepted_review = {"critic_saw": "a starship captain on his bridge", "accepted": True,
                       "prompt_passes": ["a captain on a bridge", "seen from behind, a man at a window of stars",
                                         "seen from behind, a man in a plain dark jacket at a wide window of stars"],
                       "checks": [{"pass": name, "critic_saw": "a man on a starship's bridge", "passed": True}
                                  for name in studio_project_service.DRAWING_CHECK_PASSES],
                       "self_check": [{"question": name, "answer": "a man at a window of stars", "passed": True}
                                      for name in studio_project_service.DRAWING_SELF_CHECK_QUESTIONS]}
    picture_list = [{"file": "photo.jpg", "credit": "Photo by someone, CC BY-SA 4.0"},
                    {"file": "bridge.png", "credit": "Picture made by FLUX.2 klein", "drawn": True, "review": accepted_review},
                    {"file": "mother.png", "credit": "Picture made by FLUX.2 klein", "drawn": True,
                     "review": {"critic_saw": "a veiled woman at a loom", "accepted": False}},
                    {"file": "reporter.png", "credit": "Picture made by FLUX.2 klein", "drawn": True},
                    {"file": "unmarked.png", "credit": "Picture made by FLUX.2 klein"},
                    {"file": "chair.png", "credit": "Illustration made by Ideogram 4.6 dev"},
                    {"file": "silent.png", "credit": "", "drawn": True, "review": {"critic_saw": "", "accepted": True}}]
    refusal_list = studio_project_service.list_drawn_picture_refusals({"pictures": picture_list})
    refused_file_list = [file for file in ("photo.jpg", "bridge.png", "mother.png", "reporter.png", "unmarked.png", "chair.png",
                                           "silent.png")
                         if any(file in line for line in refusal_list)]
    harness.check("a rejected, an unreviewed, an unmarked (picture or illustration) and a silent drawing are refused; a "
                  "photo and an accepted one pass",
                  refused_file_list == ["mother.png", "reporter.png", "unmarked.png", "chair.png", "silent.png"], str(refusal_list))
    harness.check("the refusal names the rule", all("rule 42" in line for line in refusal_list), str(refusal_list))
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    try:
        studio_project_service.check_project({**project, "pictures": picture_list})
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the drawings", "mother.png" in refused_text, refused_text)


def test_a_short_longer_than_90_seconds_is_built_with_a_warning():
    # The owner: "The video builder for short should return warning if the video time is more then 90 seconds".
    long_warning = build_command.find_long_short_warning(total_seconds=120.4,
                                                         is_short=True)
    harness.check("a Short of 120.4 s gets a warning naming its length and the 90 s",
                  "120.4 s" in long_warning and "90 s" in long_warning, long_warning)
    harness.check("a Short of 90 s or less gets none",
                  build_command.find_long_short_warning(total_seconds=90.0, is_short=True) == "", "")
    harness.check("a wide video of 300 s gets none",
                  build_command.find_long_short_warning(total_seconds=300.0, is_short=False) == "", "")
    harness.check("the length comes from the settings", config.settings.video.shorts_warning_seconds == 90.0,
                  str(config.settings.video.shorts_warning_seconds))


def test_a_who_is_video_with_no_music_is_refused_defect():
    # Defect: a who-is video went out with no background music; the owner: "No background's music", "Its a muss in
    # this playbook". Fix: the playbook's workflow sets its music, and the build refuses a project of that playbook without it.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    scene_list = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    silent_project = {**project, "playbook": "who-is", "music": "", "scenes": scene_list}
    refusal_list = studio_project_service.list_playbook_design_refusals(silent_project)
    harness.check("the missing music is refused, naming the playbook and the music",
                  len(refusal_list) == 1 and "music" in refusal_list[0] and "who-is" in refusal_list[0],
                  str(refusal_list))
    harness.check("a project the owner made in the studio, with no playbook, may have no music",
                  studio_project_service.list_playbook_design_refusals({**project, "music": ""}) == [], "")
    try:
        studio_project_service.check_project(silent_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the video without music, naming the playbook that asks for it",
                  "no background music, while the playbook who-is asks" in refused_text, refused_text)


def test_a_who_is_video_whose_narrator_acts_moods_is_refused_defect():
    # Defect: a long who-is video was spoken with a mood on every line (serious, sad, calm, surprised), so its scenes swung
    # between moods and sounded "collected from different movies", while the playbook asks for no moods at all.
    # Fix: the playbook's workflow sets `narrator_without_moods`, and the build refuses a line of it with another mood.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    first_scene = project["scenes"][0]
    sad_animation = {**first_scene["animations"][0], "words": "They were sent away.", "mood": "sad"}
    moody_scene = {**first_scene, "context": "The viewer knows the story so far.", "animations": [sad_animation]}
    moody_project = {**project, "playbook": "who-is", "music": "space-adventure-orchestra-loop", "scenes": [moody_scene]}
    refusal_list = studio_project_service.list_playbook_design_refusals(moody_project)
    harness.check("a line spoken sad is refused, naming the mood and the scene",
                  len(refusal_list) == 1 and "'sad'" in refusal_list[0] and first_scene["id"] in refusal_list[0],
                  str(refusal_list))
    plain_scene = {**moody_scene, "animations": [{**sad_animation, "mood": "neutral"}]}
    harness.check("a line in the narrator's plain reading passes",
                  studio_project_service.list_playbook_design_refusals({**moody_project, "scenes": [plain_scene]}) == [],
                  "")
    harness.check("a project with no playbook may give its lines moods",
                  studio_project_service.list_playbook_design_refusals({**moody_project, "playbook": ""}) == [], "")


def test_a_long_place_video_with_a_welcome_scene_after_its_introduction_is_refused_defect():
    # Defect: a long place video greeted its viewer in a scene of its own, with the video's stops as a route; the owner:
    # "I don't like the welcome scene ... we don't need this roadmap thing ... drop the welcome scene".
    # Fix: the long place style's workflow sets `welcome_scene` to false, and the build refuses a video of it whose
    # second scene is made with `agenda`.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    scene_list = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    long_project = {**project, "playbook": "who-is", "videoStyle": "who-is-place_long_15", "music": "x", "scenes": scene_list}
    harness.check("a video that goes from its introduction straight into the story passes it",
                  not any("welcome" in refusal for refusal in studio_project_service.list_playbook_design_refusals(long_project)),
                  str(studio_project_service.list_playbook_design_refusals(long_project)))
    welcome_scene = {**scene_list[1], "template": "agenda"}
    welcomed_project = {**long_project, "scenes": [scene_list[0], welcome_scene]}
    refusal_list = studio_project_service.list_playbook_design_refusals(welcomed_project)
    harness.check("a video whose second scene is an agenda welcome is refused, naming the style and what to do instead",
                  any("welcome scene" in refusal and "who-is-place_long_15" in refusal and "last part of the introduction" in refusal
                      for refusal in refusal_list),
                  str(refusal_list))


def _make_place_project(video_style: str) -> dict:
    """A who-is project of the place style `video_style` with two scenes that pass its design checks."""

    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    scene_list = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]

    return {**project, "playbook": "who-is", "videoStyle": video_style, "music": "x", "scenes": scene_list}


def test_a_quotation_or_actor_video_with_a_clapperboard_is_refused_defect():
    # Defect: a quotation video, and later an actor video, wrote the name on a film clapperboard inside a camera viewfinder; the
    # owner: "Also replace this movie scene tag. Or remove it.", then, of the actor video, "We don't use that shape anymore".
    # Fix: both styles' workflows name `set_take` in `tools_left_out`, and the build refuses a scene made with it.
    for video_style in ("quotation", "who-is-actor"):
        project = _make_place_project(video_style)
        clapperboard_scene = {**project["scenes"][1], "template": "set_take"}
        refusal_list = studio_project_service.list_playbook_design_refusals(
            {**project, "scenes": [project["scenes"][0], clapperboard_scene]})
        harness.check(f"a {video_style} video with a clapperboard scene is refused, naming the scene and the tool",
                      any("`set_take`" in refusal and clapperboard_scene["id"] in refusal for refusal in refusal_list),
                      str(refusal_list))


def test_a_discovery_video_in_the_look_of_an_actor_video_is_refused_defect():
    # Defect: every discovery video wore the actor videos' look, since nothing decided its own; the owner: "why you using same actor design
    # for discovery videos (tags, pills, film tabs)". Fix: the playbook's workflow sets `tag_look`, `words_without_box` and `tools_left_out`,
    # the build refuses a project that goes against them, and a version of a video accepted before keeps its look by `lookKeptWhy`.
    project = {**_make_place_project("discovery-known"), "playbook": "discovery"}
    photo_scene = {**project["scenes"][0], "template": "footage_mix", "data": {"footage": []}}
    reel_scene = {**project["scenes"][1], "template": "film_reel", "data": {"frames": []}}
    actor_look_project = {**project, "scenes": [photo_scene, reel_scene]}

    refusal_list = studio_project_service.list_playbook_design_refusals(actor_look_project)
    harness.check("a tag on the dark plate is refused, naming the scene and the look",
                  any(photo_scene["id"] in refusal and "`bare`" in refusal for refusal in refusal_list), str(refusal_list))
    harness.check("a film strip is refused", any("`film_reel`" in refusal for refusal in refusal_list), str(refusal_list))
    harness.check("its words stand with no box", not studio_project_service.has_caption_box(actor_look_project), "")

    bare_scene = {**photo_scene, "data": {"footage": [], "tag": {"look": "bare"}}}
    bare_list = studio_project_service.list_playbook_design_refusals({**project, "scenes": [bare_scene]})
    harness.check("the look of its own passes", not any("`bare`" in refusal or "film_reel" in refusal for refusal in bare_list), str(bare_list))

    kept_project = {**actor_look_project, "lookKeptWhy": "the Turkish version of a video accepted in this look"}
    kept_list = studio_project_service.list_playbook_design_refusals(kept_project)
    harness.check("another version of an accepted video keeps its look", not any("`bare`" in refusal or "film_reel" in refusal for refusal in kept_list),
                  str(kept_list))
    harness.check("and its box", studio_project_service.has_caption_box(kept_project), "")
    harness.check("a video of another playbook keeps the box", studio_project_service.has_caption_box(_make_place_project("who-is-actor")), "")


def test_the_run_remembers_whether_its_words_stand_in_a_box():
    output_root = Path(tempfile.mkdtemp())
    (output_root / output_contract.INPUT_FILE).write_text(json.dumps({"topic": "x", "language": "en"}), encoding="utf-8")
    for has_box in (False, True):
        run_input = run_input_service.write_studio_build(output_root=output_root, avatar_look_dict={}, profile_name="", voice="", has_caption_box=has_box)
        harness.check(f"the run's input says {has_box}", run_input[run_input_service.CAPTION_BOX_KEY] is has_box, str(run_input))


def test_a_place_video_with_a_brush_scene_is_refused_defect():
    # Defect: a long place video closed on a brush scene whose circle ringed a far shore and whose notes stood on sand
    # and open water; the owner: "What is this circle around what? Fuck this brush, it makes no sense. Don't use it again."
    # Fix: the long place style's workflow names `brush_photo` in `tools_left_out`, and the build refuses a scene made with it.
    place_project = _make_place_project("who-is-place_long_15")
    harness.check("a long place video with no brush scene passes it",
                  not any("brush_photo" in refusal for refusal in studio_project_service.list_playbook_design_refusals(place_project)),
                  str(studio_project_service.list_playbook_design_refusals(place_project)))
    brush_scene = {**place_project["scenes"][1], "template": "brush_photo"}
    brush_project = {**place_project, "scenes": [place_project["scenes"][0], brush_scene]}
    refusal_list = studio_project_service.list_playbook_design_refusals(brush_project)
    harness.check("a long place video with a brush scene is refused, naming the scene, the style and what to do",
                  any("`brush_photo`" in refusal and brush_scene["id"] in refusal and "who-is-place_long_15" in refusal
                      and "another tool" in refusal for refusal in refusal_list),
                  str(refusal_list))
    harness.check("a style that leaves no tool out may use the brush",
                  not any("brush_photo" in refusal for refusal in studio_project_service.list_playbook_design_refusals(
                      {**brush_project, "videoStyle": "who-is-place"})), "")


def test_a_long_place_video_that_says_goodbye_is_refused_defect():
    # Defect: a long place video ended on "Thank you for watching. Goodbye."; the owner: "No need for goodbye at the last
    # of the video, don't say goodbye, no need for that."
    # Fix: the long place style's workflow sets `goodbye_line` to false, and the build refuses a line that says goodbye.
    place_project = _make_place_project("who-is-place_long_15")
    harness.check("a video that ends on its story passes it",
                  not any("goodbye" in refusal for refusal in studio_project_service.list_playbook_design_refusals(place_project)),
                  str(studio_project_service.list_playbook_design_refusals(place_project)))
    last_scene = place_project["scenes"][1]
    goodbye_animation = {"words": "Thank you for watching. Goodbye.", "mood": "neutral", "events": []}
    goodbye_scene = {**last_scene, "animations": last_scene["animations"] + [goodbye_animation]}
    refusal_list = studio_project_service.list_playbook_design_refusals({**place_project,
                                                                        "scenes": [place_project["scenes"][0], goodbye_scene]})
    harness.check("a video whose last line thanks and says goodbye is refused, naming the scene and what to do",
                  any("goodbye" in refusal and last_scene["id"] in refusal and "who-is-place_long_15" in refusal
                      and "take the line out" in refusal for refusal in refusal_list),
                  str(refusal_list))
    harness.check("a style that sets nothing about the goodbye may say it",
                  not any("goodbye" in refusal for refusal in studio_project_service.list_playbook_design_refusals(
                      {**place_project, "videoStyle": "who-is-place", "scenes": [place_project["scenes"][0], goodbye_scene]})),
                  "")


def test_two_camera_moves_on_a_photo_right_after_each_other_are_refused_defect():
    # Defect: a photo scene moved the camera onto a sign at the last word of a sentence and on to another part 1.5 s
    # later, as the next sentence began; the owner: "zoom in into some sign, some image, and then zoomed out for no
    # reason, which make very stupid."
    # Fix: the build refuses two camera moves of a photo scene that start under 3 seconds apart.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    long_line = "While the island floods, their own atoll stands almost empty, and of its people today almost none lives at home."
    quick_animation_list = [{"words": long_line, "mood": "neutral",
                             "events": [{"action": "focus", "targets": ["sign"], "at": 0.965}]},
                            {"words": "Only a few caretakers stayed, and for many years one of them was a diver.", "mood": "neutral",
                             "events": [{"action": "focus", "targets": ["anchors"], "at": 0.125}]}]
    quick_scene = {"id": "scene-today", "title": "Today", "template": "spotlight_photo", "data": {}, "animations": quick_animation_list}
    refusal_list = studio_project_service.list_camera_move_refusals({**project, "scenes": [project["scenes"][0], quick_scene]})
    harness.check("the second move is refused, naming the scene, both sentences and what to do",
                  len(refusal_list) == 1 and "'scene-today'" in refusal_list[0] and "sentence 1" in refusal_list[0]
                  and "sentence 2" in refusal_list[0] and "3 seconds" in refusal_list[0], str(refusal_list))
    calm_animation_list = [{**quick_animation_list[0], "events": [{"action": "focus", "targets": ["sign"], "at": 0.1}]},
                           {**quick_animation_list[1], "events": [{"action": "focus", "targets": ["anchors"], "at": 0.5}]}]
    harness.check("two moves a sentence apart pass",
                  studio_project_service.list_camera_move_refusals(
                      {**project, "scenes": [project["scenes"][0], {**quick_scene, "animations": calm_animation_list}]}) == [], "")
    harness.check("a scene of another tool is not looked at",
                  studio_project_service.list_camera_move_refusals(
                      {**project, "scenes": [project["scenes"][0], {**quick_scene, "template": "pie"}]}) == [], "")


def test_the_camera_hold_is_counted_at_the_pace_of_the_projects_language_defect():
    # Defect: the check counted every sentence at the English pace (3.1 words a second), so an Arabic Short, whose voice speaks
    # 1.68 words a second (321 words in 191.2 s of Higgs speech), was refused for moves that lie 5 to 8 s apart in the real
    # voice. Fix: a language with a measured pace (Arabic) is counted at it.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    six_words = "one two three four five six"
    animation_list = [{"words": six_words, "mood": "neutral", "events": [{"action": "focus", "targets": ["sign"], "at": 0.1}]},
                      {"words": six_words, "mood": "neutral", "events": [{"action": "focus", "targets": ["anchors"], "at": 0.1}]}]
    scene = {"id": "scene-today", "title": "Today", "template": "spotlight_photo", "data": {}, "animations": animation_list}

    english = studio_project_service.list_camera_move_refusals({**project, "language": "en", "scenes": [scene]})
    arabic = studio_project_service.list_camera_move_refusals({**project, "language": "ar", "scenes": [scene]})

    harness.check("six words are 1.9 s at the English pace, so the second move is refused", len(english) == 1, str(english))
    harness.check("six words are 3.6 s at the Arabic pace, so the same moves pass", arabic == [], str(arabic))

    seven_words = {**scene, "animations": [{**animation, "words": f"{six_words} seven eight"} for animation in animation_list]}
    turkish = studio_project_service.list_camera_move_refusals({**project, "language": "tr", "scenes": [seven_words]})
    harness.check("eight words are 3.2 s at the Turkish pace (2.6 s at the English one), so the moves pass", turkish == [], str(turkish))


def _make_move_scene(word_count_list: list[int],
                     move_list: list[dict | None]) -> dict:
    """Give me a photo scene of sentences with so many words, each with its one camera move, or with none."""

    animation_list = []
    for word_count, move in zip(word_count_list, move_list, strict=True):
        animation_list.append({"words": " ".join(["word"] * word_count), "mood": "neutral", "events": [move] if move else []})

    return {"id": "scene-today", "title": "Today", "template": "spotlight_photo", "data": {}, "animations": animation_list}


def test_camera_moves_that_a_faster_language_brings_together_are_set_apart_defect():
    # Defect: a Short made again in Turkish was refused for five camera moves under 3 s apart, since its shorter sentences
    # brought the sample's moves together, and each one had to be moved by hand.
    # Fix: the moves are set apart as the project is made: the later one starts later, or the earlier one earlier, and a
    # pull-back for which neither has room goes.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    to_sign, to_anchors = {"action": "focus", "targets": ["sign"], "at": 0.1}, {"action": "focus", "targets": ["anchors"], "at": 0.1}
    pull_back = {"action": "wide", "targets": [], "at": 0.1}
    scene_dict = {"later": _make_move_scene(word_count_list=[6, 12], move_list=[to_sign, to_anchors]),
                  "earlier": _make_move_scene(word_count_list=[14, 4], move_list=[{**to_sign, "at": 0.8}, to_anchors]),
                  "gone": _make_move_scene(word_count_list=[5, 3], move_list=[to_sign, pull_back])}
    moved_dict, note_dict = {}, {}
    for name, scene in scene_dict.items():
        moved_dict[name], note_dict[name] = studio_project_service.space_camera_moves({**project, "language": "tr", "scenes": [scene]})

    refusal_dict = {name: studio_project_service.list_camera_move_refusals(moved) for name, moved in moved_dict.items()}
    harness.check("no move is refused any more", all(not refusal_list for refusal_list in refusal_dict.values()), str(refusal_dict))
    event_dict = {name: [animation["events"] for animation in moved["scenes"][0]["animations"]] for name, moved in moved_dict.items()}
    harness.check("the second move starts later where its sentence has room",
                  event_dict["later"][0][0]["at"] == 0.1 and 0.1 < event_dict["later"][1][0]["at"] <= 0.7, str(event_dict["later"]))
    harness.check("the first move starts earlier where the second sentence is too short",
                  event_dict["earlier"][0][0]["at"] < 0.8 and event_dict["earlier"][1][0]["at"] == 0.1, str(event_dict["earlier"]))
    harness.check("a pull-back with no room goes", event_dict["gone"][1] == [], str(event_dict["gone"]))
    harness.check("each change is told", all(len(note_list) == 1 for note_list in note_dict.values()), str(note_dict))
    harness.check("the project given in is not changed", scene_dict["later"]["animations"][1]["events"][0]["at"] == 0.1, "")


def test_a_label_goes_later_together_with_its_camera_move_defect():
    # Defect: a camera move was set later and the year written after it kept its place, so the scene was refused before its
    # drawing ("`at` 0.1 comes before the `at` 0.665 of an event written ahead of it").
    # Fix: what is written after a move in the same sentence keeps its distance to it, and what is written before never comes after it.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    scene = _make_move_scene(word_count_list=[6, 12], move_list=[{"action": "focus", "targets": ["anchors"], "at": 0.1},
                                                                 {"action": "focus", "targets": ["sign"], "at": 0.1}])
    label = {"action": "label", "targets": ["sign"], "at": 0.15}
    scene["animations"][1]["events"] = [{"action": "label", "targets": ["anchors"], "at": 0.05}, *scene["animations"][1]["events"], label]

    moved, _ = studio_project_service.space_camera_moves({**project, "language": "tr", "scenes": [scene]})

    before, move, after = moved["scenes"][0]["animations"][1]["events"]
    harness.check("the move went later", move["at"] > 0.15, str(move))
    harness.check("the label after it kept its distance", abs(after["at"] - move["at"] - 0.05) < 0.002, str(after))
    harness.check("the label before it stays", before["at"] == 0.05, str(before))


def test_a_clip_under_a_longer_sentence_of_another_language_is_slowed_defect():
    # Defect: a Short made again in Turkish was refused at its drawing, after its whole voice was made: its first scene showed a
    # clip of 4.2 s for 4.35 s, since the Turkish sentence over it is longer.
    # Fix: as the project is made, a clip that would end before the next picture comes is slowed so its seconds last.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    photo = {"id": "ship", "kind": "photo", "src": "resource:ship.jpg"}

    def make_scene(clip: dict, last_word_count: int, extra_event_list: list[dict]) -> dict:
        show_clip = {"action": "show", "targets": ["sea"], "at": 0.0}
        animation_list = [{"words": " ".join(["word"] * 9), "mood": "neutral", "events": [{"action": "show", "targets": ["ship"], "at": 0.0}]},
                          {"words": " ".join(["word"] * last_word_count), "mood": "neutral", "events": [show_clip, *extra_event_list]}]

        return {"id": "scene-sea", "title": "Sea", "template": "footage_mix", "data": {"footage": [photo, clip]}, "animations": animation_list}

    clip = {"id": "sea", "kind": "clip", "src": "resource:sea.mp4", "clip_start": 0, "clip_end": 4.2}
    back_to_photo = {"action": "show", "targets": ["ship"], "at": 0.5}
    scene_dict = {"short": make_scene(clip=clip, last_word_count=7, extra_event_list=[]),
                  "roomy": make_scene(clip={**clip, "clip_end": 12}, last_word_count=7, extra_event_list=[]),
                  "left early": make_scene(clip=clip, last_word_count=7, extra_event_list=[back_to_photo]),
                  "open end": make_scene(clip={"id": "sea", "kind": "clip", "src": "resource:sea.mp4"}, last_word_count=7, extra_event_list=[]),
                  "far too long": make_scene(clip=clip, last_word_count=60, extra_event_list=[])}
    slowed_dict, note_dict = {}, {}
    for name, scene in scene_dict.items():
        slowed, note_dict[name] = studio_project_service.slow_short_clips({**project, "language": "tr", "scenes": [scene]})
        slowed_dict[name] = slowed["scenes"][0]["data"]["footage"][1]

    # the seconds the refused video really showed it: from its sentence's start (5.058) to the scene's end (9.411)
    harness.check("the short clip lasts the time the refused video showed it", 4.2 / slowed_dict["short"]["speed"] > 9.411 - 5.058,
                  str(slowed_dict["short"]))
    for name in ("roomy", "left early", "open end"):
        harness.check(f"the clip stays as it is: {name}", "speed" not in slowed_dict[name] and note_dict[name] == [], str(note_dict[name]))
    harness.check("a clip is never slowed under the tool's least speed", slowed_dict["far too long"]["speed"] == 0.4, str(slowed_dict["far too long"]))
    harness.check("each change is told", len(note_dict["short"]) == 1 and len(note_dict["far too long"]) == 1, str(note_dict))
    harness.check("the project given in is not changed", "speed" not in clip, str(clip))


def test_a_camera_that_swings_back_and_forth_over_one_photo_is_refused_defect():
    # Defect: a place Short's camera crossed a shore panorama water (left), near bank, hills (middle), water again, torn
    # bank (right), hills again; the owner: "Never move left and right in image like drunk bitch".
    # Fix: the build refuses a photo whose camera comes back to a part it left or turns back across the photo.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    boxes = [{"id": "water", "x": 0.02, "y": 0.42, "w": 0.3, "h": 0.3}, {"id": "hills", "x": 0.35, "y": 0.1, "w": 0.3, "h": 0.3},
             {"id": "torn", "x": 0.65, "y": 0.35, "w": 0.3, "h": 0.3}]
    footage = [{"id": "shore", "kind": "photo", "src": "resource:shore.png", "move": "push_in", "boxes": boxes}]

    def make_scene(target_list: list[str]) -> dict:
        animation_list = [{"words": "The gas rolled down into the valleys below the lake.", "mood": "neutral",
                           "events": ([{"action": "show", "targets": ["shore"], "at": 0.0}] if number == 0 else [])
                           + [{"action": "focus", "targets": [target], "at": 0.1}]}
                          for number, target in enumerate(target_list)]
        return {"id": "scene-shore", "title": "Shore", "template": "footage_mix", "data": {"footage": footage},
                "animations": animation_list}

    swing_list = studio_project_service.list_camera_swing_refusals(
        {**project, "scenes": [project["scenes"][0], make_scene(["water", "hills", "water", "torn"])]})
    harness.check("a camera that goes back to the water is refused, naming the scene, the picture and the part",
                  len(swing_list) == 1 and "'scene-shore'" in swing_list[0] and "'water'" in swing_list[0]
                  and "shore.png" in swing_list[0], str(swing_list))
    turn_list = studio_project_service.list_camera_swing_refusals(
        {**project, "scenes": [project["scenes"][0], make_scene(["water", "torn", "hills"])]})
    harness.check("a camera that crosses right, then turns back left, is refused",
                  len(turn_list) == 1 and "'hills'" in turn_list[0] and "back" in turn_list[0], str(turn_list))
    harness.check("a camera that crosses the photo one way passes",
                  studio_project_service.list_camera_swing_refusals(
                      {**project, "scenes": [project["scenes"][0], make_scene(["torn", "hills", "water"])]}) == [], "")
    spot_scene = {"id": "scene-night", "title": "Night", "template": "spotlight_photo",
                  "data": {"photos": [{"src": "resource:a.png", "from_animation": 1}, {"src": "resource:b.png", "from_animation": 3}],
                           "spots": boxes},
                  "animations": [{"words": "One.", "mood": "neutral", "events": [{"action": "focus", "targets": ["water"], "at": 0.1}]},
                                 {"words": "Two.", "mood": "neutral", "events": [{"action": "focus", "targets": ["torn"], "at": 0.1}]},
                                 {"words": "Three.", "mood": "neutral", "events": [{"action": "focus", "targets": ["water"], "at": 0.1}]}]}
    harness.check("a part of the next photo may lie where the last one's camera already went",
                  studio_project_service.list_camera_swing_refusals({**project, "scenes": [spot_scene]}) == [], "")


def test_a_face_tour_that_swings_back_over_the_group_is_refused_defect():
    # Defect: a singer Short's tour of a band photo went to the man on the right, then to the man on the left, then over the
    # whole group to the right again within 11 seconds, and the check looked at two other photo tools only.
    # Fix: the check reads a face tour's visits and its closing walk over the group too.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    faces = [{"id": "todd", "name": "Todd", "x": 0.12, "y": 0.15, "w": 0.11, "h": 0.19},
             {"id": "brad", "name": "Brad", "x": 0.42, "y": 0.13, "w": 0.12, "h": 0.19},
             {"id": "matt", "name": "Matt", "x": 0.68, "y": 0.09, "w": 0.12, "h": 0.19}]

    def list_refusals(stop_list: list[str]) -> list[str]:
        event_list = [{"action": "overview", "targets": [], "at": 0.1} if stop == "overview"
                      else {"action": "visit", "targets": [stop], "at": 0.1} for stop in stop_list]
        scene = {"id": "scene-band", "title": "Band", "template": "face_tour", "data": {"src": "resource:band.png", "faces": faces},
                 "animations": [{"words": "One of the band.", "mood": "neutral", "events": [event]} for event in event_list]}
        return studio_project_service.list_camera_swing_refusals({**project, "resolution": [1080, 1920], "scenes": [scene]})

    turn_list = list_refusals(["brad", "matt", "todd"])
    harness.check("a tour that goes right, then back left, is refused by the face's name",
                  len(turn_list) == 1 and "'scene-band'" in turn_list[0] and "'todd'" in turn_list[0], str(turn_list))
    harness.check("a tour that comes back to a face is refused", len(list_refusals(["matt", "brad", "matt"])) == 1, "")
    closing_list = list_refusals(["matt", "todd", "overview"])
    harness.check("a closing walk back over a group the camera crossed already is refused",
                  len(closing_list) == 1 and "'overview'" in closing_list[0], str(closing_list))
    harness.check("a tour that goes one way passes", list_refusals(["matt", "brad", "todd"]) == [], "")
    harness.check("one face and then the walk over the group passes, from either side",
                  list_refusals(["todd", "overview"]) == [] and list_refusals(["matt", "overview"]) == [], "")


def test_a_video_whose_first_picture_is_a_drawing_is_refused_defect():
    # Defect: a place Short opened on a drawn night scene before any photo of the lake; the owner: "Never start with
    # drawing".
    # Fix: the build refuses a video whose first picture is a drawing (constitution rule 27).
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    footage = [{"id": "night", "kind": "photo", "src": "resource:night.png", "move": "push_in"},
               {"id": "rim", "kind": "photo", "src": "resource:rim.png", "move": "push_in"}]
    pictures = [{"file": "night.png", "drawn": True, "credit": "Drawing made for the video"},
                {"file": "rim.png", "credit": "Lake rim, public domain"}]

    def make_project(first: str) -> dict:
        other = "rim" if first == "night" else "night"
        hook = {"id": "hook", "title": "Hook", "template": "footage_mix", "data": {"footage": footage},
                "animations": [{"words": "In one night the lake killed.", "mood": "neutral",
                                "events": [{"action": "show", "targets": [first], "at": 0.0},
                                           {"action": "show", "targets": [other], "at": 0.6}]}]}
        return {**project, "pictures": pictures, "scenes": [hook] + project["scenes"][1:]}

    refusal_list = studio_project_service.list_drawn_opening_refusals(make_project("night"))
    harness.check("a video that shows a drawing first is refused, naming the drawing and what to do",
                  len(refusal_list) == 1 and "night.png" in refusal_list[0] and "real photo" in refusal_list[0], str(refusal_list))
    harness.check("a video that shows a photo first, and the drawing later, passes",
                  studio_project_service.list_drawn_opening_refusals(make_project("rim")) == [], "")


def test_an_actor_video_that_opens_on_the_silent_run_of_drawn_roles_is_built_defect():
    # Defect: the check against a drawn first picture, made for place videos, also refused the strip of drawn roles that
    # the actor style asks every video to open on, so no actor video could be built any more.
    # Fix: in a style with that strip, the silent run of the roles is passed over and the scene after it is judged.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    pictures = [{"file": "role.png", "drawn": True, "credit": "Drawing made for the video"},
                {"file": "face.jpg", "credit": "His face, public domain"}]
    strip = {"id": "roles", "template": "sketch_strip", "data": {"sketches": [{"id": "role", "src": "resource:role.png"}]},
             "animations": [{"words": "", "seconds": 4, "events": []}]}
    role_run = {**strip, "template": "role_run", "data": {"frames": [{"id": "role", "src": "resource:role.png"}]}}
    face = {"id": "opening", "template": "spotlight_photo", "data": {"src": "resource:face.jpg"}, "animations": []}
    drawn_face = {**face, "data": {"src": "resource:role.png"}}
    actor_project = {**project, "playbook": "who-is", "videoStyle": "who-is-actor", "pictures": pictures}

    def list_refusals(scenes: list[dict], **changed) -> list[str]:
        return studio_project_service.list_drawn_opening_refusals({**actor_project, "scenes": scenes, **changed})

    harness.check("the strip, then the actor's photo, passes", list_refusals([strip, face]) == [], "")
    harness.check("the film-set look's run of the roles, then his photo, passes",
                  list_refusals([role_run, face], videoType="film-set") == [], "")
    harness.check("a drawing right after the strip is refused", len(list_refusals([strip, drawn_face])) == 1, "")
    talking_strip = {**strip, "animations": [{"words": "He was a ranger.", "events": []}]}
    harness.check("a strip the voice speaks over is refused", len(list_refusals([talking_strip, face])) == 1, "")
    harness.check("a politician's video that opens on drawings is refused",
                  len(list_refusals([strip, face], videoStyle="who-is-politician")) == 1, "")


def test_every_design_may_open_an_actor_video_on_its_own_roles_defect():
    # Defect: an actor video in the night train design was refused for opening on a drawing, though its train of roles is the
    # opening its design asks for, since the new roles tool was missing from the list of tools that run the roles past.
    # Fix: the train's tool is on that list, and every tool named `<design>_roles` must be.
    roles_tool_set = {path.name.removesuffix(".contract.json") for path in (Path(__file__).resolve().parents[2] / "renderer_web" / "templates").glob("*_roles.contract.json")}
    harness.check("the designs' roles tools are found", "train_roles" in roles_tool_set, str(roles_tool_set))
    missing_list = sorted(roles_tool_set - set(studio_project_service.ROLE_RUN_TOOLS))
    harness.check("every design's roles tool may open an actor's video", missing_list == [], str(missing_list))


def test_a_long_actor_video_with_a_welcome_scene_after_its_introduction_is_refused_defect():
    # Defect: the long actor style asked for a welcome scene after the film strip and the introduction, a greeting over
    # a route of the video's stops, which the owner refused in a long video: "I don't like the welcome scene ... we
    # don't need this roadmap thing ... drop the welcome scene and merge it to the first scene".
    # Fix: the long actor style's workflow sets `welcome_scene` to false, and the build refuses a video of it whose
    # third scene is made with `agenda`.
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    scene = {**project["scenes"][0], "context": "The viewer knows the story so far."}
    strip_scene = {**scene, "id": "s00-strip", "template": "sketch_strip", "animations": [{"words": "", "seconds": 4, "events": []}]}
    introduction_scene = {**scene, "id": "s01-introduction", "template": "spotlight_photo"}
    welcome_scene = {**scene, "id": "s02-welcome", "template": "agenda"}
    life_scene = {**scene, "id": "s03-life", "template": "film_reel"}
    long_project = {**project, "playbook": "who-is", "videoStyle": "who-is-actor_long_15", "music": "x"}
    story_project = {**long_project, "scenes": [strip_scene, introduction_scene, life_scene]}
    refusal_list = studio_project_service.list_playbook_design_refusals(story_project)
    harness.check("a long actor video that goes from its introduction straight into the life passes it",
                  not any("welcome" in refusal for refusal in refusal_list),
                  str(refusal_list))
    welcomed_project = {**long_project, "scenes": [strip_scene, introduction_scene, welcome_scene]}
    refusal_list = studio_project_service.list_playbook_design_refusals(welcomed_project)
    harness.check("a video whose third scene is an agenda welcome is refused, naming the style and what to do instead",
                  any("welcome scene" in refusal and "who-is-actor_long_15" in refusal and "last part of the introduction" in refusal
                      for refusal in refusal_list),
                  str(refusal_list))
    harness.check("the long actor video still opens on the film strip",
                  studio_project_service.list_video_style_refusals(story_project) == []
                  and len(studio_project_service.list_video_style_refusals({**long_project, "scenes": [introduction_scene, life_scene]})) == 1,
                  "")
    harness.check("the long actor style allows 13 to 15 minutes",
                  (studio_project_service.find_shortest_seconds(story_project),
                   studio_project_service.find_longest_seconds(story_project)) == (780.0, 900.0),
                  "")


def test_an_imagined_fight_told_over_stills_with_little_fight_is_refused_defect():
    # Defect: a What If draft was a narrator explaining over still pictures, its fight a third of the video; the owner:
    # "It's not entertainment". Fix: the style `what-if-fight` asks for at least half of the video in `duel_fight`
    # scenes, counted from the words and the wordless exchanges, and the build refuses a video with less.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    scene = project["scenes"][0]
    words = "He steps in and the other one steps back again."                      # ten words
    talk_scene = {**scene, "id": "s01-facts", "template": "duel_files", "animations": [{"words": words, "events": []}]}
    short_fight = {**scene, "id": "s02-fight", "template": "duel_fight", "animations": [{"words": "He jabs.", "events": []}]}
    long_fight = {**short_fight, "animations": [{"words": "He jabs.", "events": []}, {"words": "", "seconds": 4, "events": []}]}
    fight_project = {**project, "playbook": "what-if", "videoStyle": "what-if-fight", "music": "x"}
    refusal_list = studio_project_service.list_playbook_design_refusals({**fight_project, "scenes": [talk_scene, short_fight]})
    harness.check("a video whose fight is under half of its length is refused, naming the tool, the share and the style",
                  any("duel_fight" in refusal and "16%" in refusal and "50%" in refusal and "what-if-fight" in refusal
                      for refusal in refusal_list),
                  str(refusal_list))
    refusal_list = studio_project_service.list_playbook_design_refusals({**fight_project, "scenes": [talk_scene, long_fight]})
    harness.check("a video whose fight, its wordless exchange counted, is over half of its length passes",
                  not any("duel_fight" in refusal for refusal in refusal_list),
                  str(refusal_list))


def test_a_place_video_speaks_in_its_first_second_defect():
    # Defect: every video waited the program's 2 s of silence before its first word, a place Short too, whose style asks
    # for the voice in the first second; its first fact came after 3 s. Fix: a style sets its own `lead_in_seconds`, which
    # the build writes into the run's input and the narration and the fast preview wait.
    place_project = {"playbook": "who-is", "videoStyle": "who-is-place", "videoType": "horror"}
    actor_project = {"playbook": "who-is", "videoStyle": "who-is-actor"}
    place_seconds = studio_project_service.find_lead_in_seconds(project=place_project)
    harness.check("a place video waits under a second before its first word", place_seconds < 1.0, str(place_seconds))
    actor_seconds = studio_project_service.find_lead_in_seconds(project=actor_project)
    harness.check("a style that sets none keeps the program's silence",
                  actor_seconds == config.settings.narration.lead_in_s,
                  str(actor_seconds))
    output_root = Path(tempfile.mkdtemp())
    json_store_path = output_root / output_contract.INPUT_FILE
    json_store_path.write_text(json.dumps({"topic": "x", "language": "en"}), encoding="utf-8")
    run_input = run_input_service.write_studio_build(output_root=output_root,
                                                     avatar_look_dict={},
                                                     profile_name="",
                                                     voice="",
                                                     lead_in_s=place_seconds)
    harness.check("the run reads the style's silence from its input",
                  run_input_service.find_lead_in_seconds(run_input=run_input) == place_seconds,
                  str(run_input))
    plain_input = run_input_service.write_studio_build(output_root=output_root,
                                                       avatar_look_dict={},
                                                       profile_name="",
                                                       voice="")
    harness.check("a run built again with no style's silence keeps the program's, not the earlier build's",
                  run_input_service.find_lead_in_seconds(run_input=plain_input) == config.settings.narration.lead_in_s,
                  str(plain_input))


def test_a_who_is_video_may_have_music_of_its_own_defect():
    # Defect: the build refused every who-is video whose music was not the one track made for an actor of space films,
    # while the playbook asks for new music that fits each person.
    # Fix: the playbook only asks that there is music; which track it is stays the video's own choice.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    for track_id in ("space-adventure-orchestra-loop", "wonder-adventure-orchestra-loop"):
        refusal_list = studio_project_service.list_playbook_design_refusals({**project, "playbook": "who-is", "music": track_id})
        harness.check(f"the music {track_id} passes", refusal_list == [], str(refusal_list))


def test_a_closing_question_asked_right_after_the_death_is_refused_defect():
    # Defect: a who-is video said the person died and asked "What is your favourite Patrick Stewart film?" in the same breath;
    # the owner: "The last question should have some time before it ... just make a new scene and ask".
    # Fix: the playbook sets the question's own last scene, and the build refuses a question with no own scene or no pause.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    *story_scene_list, last_scene = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    death_animation = {"words": "He died in 2026, aged eighty-six.", "events": []}
    question_animation = {"words": "What is your favourite Patrick Stewart film?", "events": []}
    pause_animation = {"words": "", "seconds": 1.5, "events": []}
    shared_scene = {**last_scene, "animations": [death_animation, question_animation]}
    shared_project = {**project, "playbook": "who-is", "music": "space-adventure-orchestra-loop",
                      "scenes": [*story_scene_list, shared_scene]}
    refusal_list = studio_project_service.list_closing_question_refusals(shared_project)
    harness.check("a question in the scene of the death is refused", len(refusal_list) == 1 and "own" in refusal_list[0],
                  str(refusal_list))
    death_scene = {**last_scene, "animations": [death_animation]}
    rushed_scene = {**last_scene, "id": "question", "animations": [question_animation]}
    rushed_project = {**shared_project, "scenes": [*story_scene_list, death_scene, rushed_scene]}
    rushed_refusal_list = studio_project_service.list_closing_question_refusals(rushed_project)
    harness.check("a question scene with no pause before the question is refused",
                  len(rushed_refusal_list) == 1 and "pause" in rushed_refusal_list[0], str(rushed_refusal_list))
    own_scene = {**rushed_scene, "animations": [pause_animation, question_animation]}
    own_project = {**shared_project, "scenes": [*story_scene_list, death_scene, own_scene]}
    harness.check("a question in its own last scene after a pause passes",
                  studio_project_service.list_closing_question_refusals(own_project) == [], "")
    harness.check("a project the owner made in the studio, with no playbook, is free",
                  studio_project_service.list_closing_question_refusals({**shared_project, "playbook": ""}) == [], "")
    try:
        studio_project_service.check_project(shared_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the question in the death's scene", "own" in refused_text, refused_text)


def test_a_part_that_goes_on_ends_on_the_words_that_say_so_defect():
    # Defect: in a video told in several parts, the words that it goes on could only stand in the scene before the closing
    # question, since the question had to be the last thing said; the owner: "at the end to be continue on part two".
    # Fix: a project with `nextPart` ends on its question, then on those words, which also stand on the picture.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    *story_scene_list, last_scene = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    pause_animation = {"words": "", "seconds": 1.5, "events": []}
    question_animation = {"words": "Would you have followed him?", "events": []}
    goes_on_animation = {"words": "The story goes on in part two.", "events": [{"action": "continued", "targets": []}]}
    label_data = {"continued": "To be continued in part 2"}
    part_scene = {**last_scene, "data": label_data, "animations": [pause_animation, question_animation, goes_on_animation]}
    part_project = {**project, "playbook": "film-and-series-character", "videoStyle": "star-trek", "nextPart": 2,
                    "scenes": [*story_scene_list, part_scene]}
    refusal_list = studio_project_service.list_closing_question_refusals(part_project)
    harness.check("a part that goes on ends on its question and then the words that say so", refusal_list == [], str(refusal_list))

    question_only_scene = {**part_scene, "animations": [pause_animation, question_animation]}
    question_only_project = {**part_project, "scenes": [*story_scene_list, question_only_scene]}
    question_only_refusal_list = studio_project_service.list_closing_question_refusals(question_only_project)
    harness.check("a part that goes on and ends on its question alone is refused",
                  len(question_only_refusal_list) == 1 and "part 2" in question_only_refusal_list[0], str(question_only_refusal_list))

    unlabelled_scene = {**part_scene, "data": {}}
    unlabelled_project = {**part_project, "scenes": [*story_scene_list, unlabelled_scene]}
    unlabelled_refusal_list = studio_project_service.list_closing_question_refusals(unlabelled_project)
    harness.check("the words on the picture are asked for",
                  len(unlabelled_refusal_list) == 1 and "continued" in unlabelled_refusal_list[0], str(unlabelled_refusal_list))

    last_part_project = {key: value for key, value in part_project.items() if key != "nextPart"}
    last_part_refusal_list = studio_project_service.list_closing_question_refusals(last_part_project)
    harness.check("the last part ends on its question alone", len(last_part_refusal_list) == 1, str(last_part_refusal_list))

    spoken_project = {**part_project, "thread": "He wanted to do right and it cost him."}
    link_refusal_list = script_validation_service.list_refusals(spoken_project)
    harness.check("the closing scene of a part needs no turn and no link",
                  not any(repr(part_scene["id"]) in refusal for refusal in link_refusal_list), str(link_refusal_list))


def test_an_arabic_part_that_goes_on_ends_on_its_question_and_says_so_defect():
    # Defect: the Arabic version of a video told in parts was refused, since the check looked for "?" and the English word "part"
    # only. Fix: the Arabic question mark counts, and the word for "part" is the one of the video's language, vowel marks or not.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    *story_scene_list, last_scene = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    animation_list = [{"words": "", "seconds": 1.5, "events": []},
                      {"words": "هَلْ كُنْتَ سَتَتْبَعُهُ؟", "events": []},
                      {"words": "وَتَسْتَمِرُّ الْقِصَّةُ فِي الْجُزْءِ الثَّانِي.", "events": [{"action": "continued", "targets": []}]}]
    part_scene = {**last_scene, "data": {"continued": "يتبع في الجزء الثاني"}, "animations": animation_list}
    part_project = {**project, "language": "ar", "playbook": "film-and-series-character", "videoStyle": "star-trek", "nextPart": 2,
                    "scenes": [*story_scene_list, part_scene]}
    refusal_list = studio_project_service.list_closing_question_refusals(part_project)
    harness.check("an Arabic part that goes on passes", refusal_list == [], str(refusal_list))

    english_label_scene = {**part_scene, "data": {"continued": "To be continued in part 2"}}
    english_label_project = {**part_project, "scenes": [*story_scene_list, english_label_scene]}
    label_refusal_list = studio_project_service.list_closing_question_refusals(english_label_project)
    harness.check("an Arabic video with the English label on its last picture is refused",
                  len(label_refusal_list) == 1 and "continued" in label_refusal_list[0], str(label_refusal_list))

    question_only_scene = {**part_scene, "animations": animation_list[:2]}
    question_only_project = {**part_project, "scenes": [*story_scene_list, question_only_scene]}
    question_only_refusal_list = studio_project_service.list_closing_question_refusals(question_only_project)
    harness.check("an Arabic part that ends on its question alone is refused",
                  len(question_only_refusal_list) == 1 and "part 2" in question_only_refusal_list[0], str(question_only_refusal_list))


def test_a_turkish_part_that_goes_on_ends_on_its_question_and_says_so_defect():
    # Defect: the Turkish versions of two videos told in parts were refused, since the check knew the word for "part" in English and Arabic only.
    # Fix: the Turkish word stands in `NEXT_PART_WORD_DICT` too.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    *story_scene_list, last_scene = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    animation_list = [{"words": "", "seconds": 1.5, "events": []},
                      {"words": "Siz masanızda Pikar'a bir yer ayırır mıydınız?", "events": []},
                      {"words": "Pikar'a ikinci bölümde devam ediyoruz.", "events": [{"action": "continued", "targets": []}]}]
    part_scene = {**last_scene, "data": {"continued": "Devamı 2. bölümde"}, "animations": animation_list}
    part_project = {**project, "language": "tr", "playbook": "film-and-series-character", "videoStyle": "star-trek", "nextPart": 2,
                    "scenes": [*story_scene_list, part_scene]}
    refusal_list = studio_project_service.list_closing_question_refusals(part_project)
    harness.check("a Turkish part that goes on passes", refusal_list == [], str(refusal_list))

    english_label_scene = {**part_scene, "data": {"continued": "To be continued in part 2"}}
    english_label_project = {**part_project, "scenes": [*story_scene_list, english_label_scene]}
    label_refusal_list = studio_project_service.list_closing_question_refusals(english_label_project)
    harness.check("a Turkish video with the English label on its last picture is refused",
                  len(label_refusal_list) == 1 and "continued" in label_refusal_list[0], str(label_refusal_list))


def test_a_series_video_opens_on_its_start_intro_and_a_photo_follows_it_defect():
    # Defect: a video about a film character had no start intro, and a check that looks at the first picture would have taken
    # an intro's drawing for it. The owner: "I want a start intro like two or three second max". Fix: the playbook asks for the
    # intro as the first scene, and the first picture that must be a real one is the one after it.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    intro_scene = {"id": "intro", "template": "screen_recording", "context": "The video starts.",
                   "data": {"src": "resource:series-intro.mp4", "layout": "full", "film_under_captions": True, "film_sound": True},
                   "animations": [{"words": "", "seconds": 2.8, "events": [{"action": "play", "targets": []}]}]}
    photo_scene = {"id": "opening", "template": "depth_photo", "data": {"src": "resource:drawn.png"}, "animations": []}
    series_project = {**project, "playbook": "film-and-series-character", "videoStyle": "star-trek",
                      "scenes": [intro_scene, photo_scene]}
    refusal_list = studio_project_service.list_start_intro_refusals(series_project)
    harness.check("a video that opens on its intro passes", refusal_list == [], str(refusal_list))

    bare_project = {**series_project, "scenes": [photo_scene]}
    bare_refusal_list = studio_project_service.list_start_intro_refusals(bare_project)
    harness.check("a video with no intro is refused", len(bare_refusal_list) == 1 and "series-intro" in bare_refusal_list[0],
                  str(bare_refusal_list))

    drawn_project = {**series_project, "pictures": [{"file": "drawn.png", "drawn": True}]}
    drawn_refusal_list = studio_project_service.list_drawn_opening_refusals(drawn_project)
    harness.check("a drawing right after the intro is still refused as the first picture",
                  len(drawn_refusal_list) == 1 and "drawn.png" in drawn_refusal_list[0], str(drawn_refusal_list))


def test_a_closing_question_over_a_flat_photo_is_refused_defect():
    # Defect: an actor's video asked its closing question over a plain photo, though the owner had asked for the last photo's person to
    # come forward out of a blurred background, always; only the quotation style's text said so.
    # Fix: the playbook names the tool of the closing question for every style, and the build refuses another one there.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    flat_scene = {**project["scenes"][-1], "id": "question", "template": "spotlight_photo"}
    flat_project = {**project, "playbook": "who-is", "videoStyle": "who-is-actor", "videoType": "film-set",
                    "scenes": [project["scenes"][0], flat_scene]}
    project_dir = Path(tempfile.mkdtemp())
    refusal_list = studio_project_service.list_closing_tool_refusals(project=flat_project,
                                                                     project_dir=project_dir)
    harness.check("a flat closing photo is refused, with the tool to use and the level that asks for it",
                  len(refusal_list) == 1 and "`depth_photo`" in refusal_list[0] and "the playbook who-is" in refusal_list[0],
                  str(refusal_list))
    deep_project = {**flat_project, "scenes": [project["scenes"][0], {**flat_scene, "template": "depth_photo"}]}
    deep_refusal_list = studio_project_service.list_closing_tool_refusals(project=deep_project,
                                                                          project_dir=project_dir)
    harness.check("the person coming forward passes", deep_refusal_list == [], str(deep_refusal_list))
    place_project = {**flat_project, "videoStyle": "who-is-place", "videoType": "horror"}
    place_refusal_list = studio_project_service.list_closing_tool_refusals(project=place_project,
                                                                           project_dir=project_dir)
    harness.check("a place video, which has no closing question, is free", place_refusal_list == [], str(place_refusal_list))
    finished_video = project_dir / "finished.mp4"
    finished_video.write_bytes(b"video")
    (project_dir / "flow").mkdir()
    (project_dir / "flow" / "version-of.md").write_text(f"{finished_video}\n", encoding="utf-8")
    version_refusal_list = studio_project_service.list_closing_tool_refusals(project=flat_project,
                                                                             project_dir=project_dir)
    harness.check("a new version of a finished video keeps the ending it has", version_refusal_list == [], str(version_refusal_list))


def test_a_photo_with_no_credit_is_refused_defect():
    # Defect: a new last scene showed a photo the project's credits never named, so the video nearly went up without naming
    # its photographer; it was found only by comparing the description with every file by hand.
    # Fix: the build refuses a workflow's project whose scene shows or plays a file with no credit in `pictures`.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    first_scene, *other_scene_list = [{**scene, "context": "The viewer knows the story so far."} for scene in project["scenes"]]
    photo_scene = {**first_scene, "data": {"src": "resource:memoir-evening.jpg"},
                   "animations": [{"words": "He spoke.", "recording": "resource:talk.mp4@61.2-68.9", "events": []}]}
    credited_list = [{"file": "memoir-evening.jpg", "credit": "Raph_PH | CC BY 2.0 | https://example.org/photo"},
                     {"file": "talk.mp4", "credit": "Cambridge Union | CC BY 3.0 | https://example.org/talk"}]
    credited_project = {**project, "playbook": "who-is", "scenes": [photo_scene, *other_scene_list], "pictures": credited_list}
    harness.check("a project whose files all have a credit passes",
                  studio_project_service.list_missing_credit_refusals(credited_project) == [], "")
    bare_project = {**credited_project, "pictures": [{"file": "memoir-evening.jpg", "credit": " "}]}
    refusal_list = studio_project_service.list_missing_credit_refusals(bare_project)
    harness.check("the photo with an empty credit and the recording with none are both refused by name",
                  len(refusal_list) == 2 and "memoir-evening.jpg" in refusal_list[0] and "talk.mp4'" in refusal_list[1],
                  str(refusal_list))
    harness.check("a project the owner made in the studio, with no playbook, is free",
                  studio_project_service.list_missing_credit_refusals({**bare_project, "playbook": ""}) == [], "")
    try:
        studio_project_service.check_project(bare_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the photo with no credit", "memoir-evening.jpg" in refused_text, refused_text)


def test_a_workflow_scene_with_no_context_is_refused_defect():
    # Defect: a card of the person's words on violence came two scenes after the story it belonged to, with nothing before
    # it, and the owner: "It was just out of context". No scene said what the viewer had to know before it.
    # Fix: every scene of a project a workflow made carries a `context`, and the build refuses one without (rule 43).
    project, _ = _make_project(kind="long",
                               avatar={"shape": "none"})
    first_scene, *other_scene_list = project["scenes"]
    scene_list = [{**first_scene, "context": "The opening: the viewer knows nothing yet."},
                  *({**scene, "context": " "} for scene in other_scene_list)]
    workflow_project = {**project, "playbook": "who-is", "scenes": scene_list}
    refusal_list = studio_project_service.list_scene_context_refusals(workflow_project)
    harness.check("each scene with an empty context is refused, the one with a context passes",
                  len(refusal_list) == len(other_scene_list) and not any(repr(first_scene["id"]) in line for line in refusal_list),
                  str(refusal_list))
    harness.check("the refusal names the rule", all("rule 43" in line for line in refusal_list), str(refusal_list))
    harness.check("a project the owner made in the studio, with no playbook, is not asked for a context",
                  studio_project_service.list_scene_context_refusals(project) == [], "")
    try:
        studio_project_service.check_project(workflow_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the scene with no context", "has no context" in refused_text,
                  refused_text)


def test_an_actor_video_with_no_film_strip_opening_is_refused_defect():
    # Defect: an actor's video opened straight on his photo, with no film strip of his roles before it; the owner: "we
    # forgot the intro that we used in the last film, which is a strip of film". The strip stood in the style's template,
    # and nothing said that every video keeps it.
    # Fix: the style's workflow asks for it, a project names its style, and the build refuses an actor video without it.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    photo_scene = {**project["scenes"][0], "template": "spotlight_photo"}
    strip_scene = {**project["scenes"][0], "id": "tape", "template": "sketch_strip", "animations": [{"words": "", "seconds": 4, "events": []}]}
    actor_project = {**project, "playbook": "who-is", "videoStyle": "who-is-actor", "scenes": [photo_scene]}
    refusal_list = studio_project_service.list_video_style_refusals(actor_project)
    harness.check("an actor video that opens on the photo is refused, naming the strip's tool",
                  len(refusal_list) == 1 and "sketch_strip" in refusal_list[0], str(refusal_list))
    late_project = {**actor_project, "scenes": [photo_scene, strip_scene]}
    harness.check("a strip that comes after the photo is refused too",
                  len(studio_project_service.list_video_style_refusals(late_project)) == 1, "")
    whole_project = {**actor_project, "scenes": [strip_scene, photo_scene]}
    harness.check("the strip, then the photo, passes",
                  studio_project_service.list_video_style_refusals(whole_project) == [], "")
    nameless_list = studio_project_service.list_video_style_refusals({**actor_project, "videoStyle": ""})
    harness.check("a who-is video that does not name its style is refused, naming the field and the actor style",
                  len(nameless_list) == 1 and "videoStyle" in nameless_list[0] and "who-is-actor" in nameless_list[0],
                  str(nameless_list))
    unknown_list = studio_project_service.list_video_style_refusals({**actor_project, "videoStyle": "who-is-nobody"})
    harness.check("a style that does not exist is refused by its name",
                  len(unknown_list) == 1 and "who-is-nobody" in unknown_list[0], str(unknown_list))
    harness.check("a politician's video needs no strip",
                  studio_project_service.list_video_style_refusals({**actor_project, "videoStyle": "who-is-politician"}) == [], "")
    harness.check("a project the owner made in the studio, with no playbook, is free",
                  studio_project_service.list_video_style_refusals(project) == [], "")
    try:
        studio_project_service.check_project(actor_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the video with no strip", "sketch_strip" in refused_text, refused_text)
    template_file = config.AGENT_CONTEXT_DIR / "styles" / "examples" / "who-is-actor" / "template" / "project.json"
    harness.check("the style's template, which a new actor video is copied from, names its style and opens on the strip",
                  studio_project_service.list_video_style_refusals(_read_json(template_file)) == [], "")


def _copy_context_with_type(type_text: str,
                             type_workflow: dict,
                             style_workflow: dict | None = None) -> Path:
    """A copy of the program's steps, playbooks, styles and types, with one more type of the politician style
    (`film-opening`), and the politician style's own workflow file when `style_workflow` is given."""

    context_dir = Path(tempfile.mkdtemp()) / "agent-context"
    for folder_name in ("steps", "playbooks", "types"):
        shutil.copytree(config.AGENT_CONTEXT_DIR / folder_name, context_dir / folder_name)
    (context_dir / "styles").mkdir()
    for style_file in (config.AGENT_CONTEXT_DIR / "styles").glob("*.md"):
        shutil.copy2(style_file, context_dir / "styles" / style_file.name)
    for workflow_file in (config.AGENT_CONTEXT_DIR / "styles").glob("*.workflow.json"):
        shutil.copy2(workflow_file, context_dir / "styles" / workflow_file.name)
    type_dir = context_dir / "types" / "who-is-politician"
    type_dir.mkdir(parents=True, exist_ok=True)
    (type_dir / "film-opening.md").write_text(type_text, encoding="utf-8")
    (type_dir / "film-opening.workflow.json").write_text(json.dumps(type_workflow), encoding="utf-8")
    if style_workflow is not None:
        (context_dir / "styles" / "who-is-politician.workflow.json").write_text(json.dumps(style_workflow), encoding="utf-8")

    return context_dir


def test_a_projects_type_counts_in_the_build_and_a_type_its_style_lacks_is_refused_by_the_styles_types():
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    photo_scene = {**project["scenes"][0], "template": "spotlight_photo"}
    politician_project = {**project, "playbook": "who-is", "videoStyle": "who-is-politician", "scenes": [photo_scene]}
    context_dir = _copy_context_with_type(type_text="# Type: film opening\n\nStyle: `who-is-politician`\n\nChanges: the opening.\n",
                                           type_workflow={"settings": {"design": {"opening_film_strip": True}}})
    real_context_dir = config.AGENT_CONTEXT_DIR
    config.AGENT_CONTEXT_DIR = context_dir
    try:
        plain_list = studio_project_service.list_video_style_refusals(politician_project)
        typed_list = studio_project_service.list_video_style_refusals({**politician_project, "videoType": "film-opening"})
    finally:
        config.AGENT_CONTEXT_DIR = real_context_dir
    harness.check("a politician's video with no type needs no film strip", plain_list == [], str(plain_list))
    harness.check("the type's own setting counts: its video must open on the film strip",
                  len(typed_list) == 1 and "sketch_strip" in typed_list[0], str(typed_list))

    language_model_project = {**project, "playbook": "benchmarking", "videoStyle": "large-language-model"}
    harness.check("a type the style has passes",
                  studio_project_service.list_video_style_refusals({**language_model_project, "videoType": "dual-retro"}) == [], "")
    unknown_list = studio_project_service.list_video_style_refusals({**language_model_project, "videoType": "no-such-type"})
    harness.check("a type the style does not have is refused in one sentence that names the style's types",
                  len(unknown_list) == 1 and "no-such-type" in unknown_list[0] and "cyber-retro, dual-retro" in unknown_list[0]
                  and "types/" not in unknown_list[0], str(unknown_list))
    typeless_style_list = studio_project_service.list_video_style_refusals({**politician_project, "videoType": "dual-retro"})
    harness.check("a type on a style that has no types is refused, saying the style has none",
                  len(typeless_style_list) == 1 and "has no types" in typeless_style_list[0], str(typeless_style_list))
    styleless_list = studio_project_service.list_video_style_refusals({**language_model_project, "videoStyle": "", "videoType": "dual-retro"})
    harness.check("a type with no style is refused, naming the field to set",
                  len(styleless_list) == 1 and "videoStyle" in styleless_list[0], str(styleless_list))


def test_an_actors_intro_film_strip_with_a_spoken_word_over_it_is_refused_and_a_silent_one_passes():
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    strip_scene = {**project["scenes"][0], "template": "sketch_strip",
                   "animations": [{"words": "He has played many roles.", "events": []}]}
    silent_scene = {**strip_scene, "animations": [{"words": "", "seconds": 4, "events": []}]}
    actor_project = {**project, "playbook": "who-is", "videoStyle": "who-is-actor"}
    spoken_list = studio_project_service.list_video_style_refusals({**actor_project, "scenes": [strip_scene]})
    silent_list = studio_project_service.list_video_style_refusals({**actor_project, "scenes": [silent_scene]})
    harness.check("an actor's film strip with a spoken word is refused in one sentence that says it is silent",
                  len(spoken_list) == 1 and "silent" in spoken_list[0], str(spoken_list))
    harness.check("an actor's film strip with no word passes", silent_list == [], str(silent_list))


def test_a_style_that_does_not_exist_with_a_type_is_refused_as_no_such_style_defect():
    # Defect: a project naming a style that does not exist, with a type, was refused as if the style "has no types".
    # Fix: the build first finds the style, and says it does not exist, naming the playbook's styles.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    nobody_project = {**project, "playbook": "who-is", "videoStyle": "who-is-nobody", "videoType": "vacation"}

    refusal_list = studio_project_service.list_video_style_refusals(nobody_project)

    playbook_style_list = workflow_compile_service.list_playbook_styles(context_dir=config.AGENT_CONTEXT_DIR, playbook="who-is")
    harness.check("the style is refused as missing, naming every style of the playbook, and never as having no types",
                  len(refusal_list) == 1 and "no style of that name" in refusal_list[0] and "has no types" not in refusal_list[0]
                  and ", ".join(playbook_style_list) in refusal_list[0], str(refusal_list))
    try:
        studio_project_service.check_project(nobody_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the whole build says it once and every other check of a design setting stays quiet",
                  refused_text.count("who-is-nobody") == 1, refused_text)


def test_a_types_workflow_that_switches_a_playbooks_design_settings_off_is_honoured_by_every_check():
    # The music, the closing question's own scene and the scene titles were checked from the playbook alone, so a style
    # or a type that changes them did not count; every check now reads the workflow of the playbook, style and type.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    politician_project = {**project, "playbook": "who-is", "videoStyle": "who-is-politician"}
    context_dir = _copy_context_with_type(type_text="# Type: film opening\n\nStyle: `who-is-politician`\n\nChanges: no music, no question.\n",
                                           type_workflow={"settings": {"design": {"background_music_required": False,
                                                                                   "closing_question_scene": False,
                                                                                   "no_scene_titles": False}}})
    real_context_dir = config.AGENT_CONTEXT_DIR
    config.AGENT_CONTEXT_DIR = context_dir
    try:
        plain_count_list = [len(check(politician_project)) for check in (studio_project_service.list_playbook_design_refusals,
                                                                         studio_project_service.list_closing_question_refusals,
                                                                         studio_project_service.list_scene_title_refusals)]
        typed_project = {**politician_project, "videoType": "film-opening"}
        typed_list = (studio_project_service.list_playbook_design_refusals(typed_project)
                       + studio_project_service.list_closing_question_refusals(typed_project)
                       + studio_project_service.list_scene_title_refusals(typed_project))
    finally:
        config.AGENT_CONTEXT_DIR = real_context_dir
    harness.check("with the style alone, the music, the closing question and the titles are each refused",
                  all(count > 0 for count in plain_count_list), str(plain_count_list))
    harness.check("the type that switches the three settings off is honoured by every check", typed_list == [], str(typed_list))


def test_each_design_refusal_names_the_playbook_style_or_type_its_setting_comes_from_defect():
    # Defect: the refusals of the music, the closing question's own scene and the scene titles said "every video of the
    # playbook ..." though the setting may come from the style or the type. Fix: each sentence names the level that set it.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    politician_project = {**project, "playbook": "who-is", "videoStyle": "who-is-politician"}
    switched_off = {"background_music_required": False, "closing_question_scene": False, "no_scene_titles": False}
    switched_on = {name: True for name in switched_off}
    context_dir = _copy_context_with_type(type_text="# Type: film opening\n\nStyle: `who-is-politician`\n\nChanges: music, question, titles.\n",
                                           type_workflow={"settings": {"design": switched_on}},
                                           style_workflow={"settings": {"design": switched_off}})
    checks = (studio_project_service.list_playbook_design_refusals, studio_project_service.list_closing_question_refusals,
              studio_project_service.list_scene_title_refusals)
    real_context_dir = config.AGENT_CONTEXT_DIR
    try:
        playbook_list = [refusal for check in checks for refusal in check(politician_project)]
        config.AGENT_CONTEXT_DIR = context_dir
        style_list = [refusal for check in checks for refusal in check(politician_project)]
        type_list = [refusal for check in checks for refusal in check({**politician_project, "videoType": "film-opening"})]
    finally:
        config.AGENT_CONTEXT_DIR = real_context_dir
    harness.check("set by the playbook, each of the three refusals names the playbook",
                  len(playbook_list) >= 3 and all("the playbook who-is" in refusal for refusal in playbook_list), str(playbook_list))
    harness.check("the style that switches them off is honoured", style_list == [], str(style_list))
    harness.check("set again by the type, each of the three refusals names the type and its style, never the playbook",
                  len(type_list) >= 3 and all("the type film-opening of the style who-is-politician" in refusal
                                               and "playbook" not in refusal for refusal in type_list), str(type_list))


def test_a_who_is_scene_that_prints_its_title_is_refused_defect():
    # Defect: a biography's film strip was drawn with the scene's name, "A film strip of his best known roles", across it,
    # though the playbook says that no scene shows a title; the style's template marked every scene's name to be shown.
    # Fix: the template marks no name to be shown, and the build refuses a who-is scene that prints its title.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    titled_scene = {**project["scenes"][0], "title": "His roles", "titleIsDefault": False}
    quiet_scene = {**project["scenes"][0], "id": "quiet", "titleIsDefault": True}
    who_is_project = {**project, "playbook": "who-is", "scenes": [titled_scene, quiet_scene]}
    refusal_list = studio_project_service.list_scene_title_refusals(who_is_project)
    harness.check("only the scene that prints its title is refused, by that title",
                  len(refusal_list) == 1 and "His roles" in refusal_list[0] and "titleIsDefault" in refusal_list[0],
                  str(refusal_list))
    harness.check("a project the owner made in the studio, with no playbook, may print its titles",
                  studio_project_service.list_scene_title_refusals({**who_is_project, "playbook": ""}) == [], "")
    try:
        studio_project_service.check_project(who_is_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check refuses the printed title", "His roles" in refused_text, refused_text)
    template_file = config.AGENT_CONTEXT_DIR / "styles" / "examples" / "who-is-actor" / "template" / "project.json"
    template_refusal_list = studio_project_service.list_scene_title_refusals(_read_json(template_file))
    harness.check("the actor style's template prints no title", template_refusal_list == [], str(template_refusal_list))


def test_every_type_of_the_place_style_has_a_template_the_build_accepts_in_the_styles_order():
    # A new place video starts as a copy of its type's template (constitution rule 39), so each template keeps the style's eight
    # parts in order, with the style's tools, and passes the checks the build runs on the actor template.
    type_list = sorted(path.stem for path in (config.AGENT_CONTEXT_DIR / "types" / PLACE_STYLE).glob("*.md"))
    harness.check("the place style has its four types", type_list == ["hidden-gem", "horror", "special", "vacation"], str(type_list))
    for type_name in type_list:
        template_file = config.AGENT_CONTEXT_DIR / "styles" / "examples" / PLACE_STYLE / "types" / type_name / "template" / "project.json"
        harness.check(f"the type {type_name} has a template", template_file.is_file(), str(template_file))
        template = _read_json(template_file)
        harness.check(f"the {type_name} template names the style, its type and the playbook",
                      (template["videoStyle"], template["videoType"], template["playbook"]) == (PLACE_STYLE, type_name, "who-is"),
                      str((template.get("videoStyle"), template.get("videoType"), template.get("playbook"))))
        for name, refusal_list in (("tool use", studio_project_service.list_tool_use_refusals(template)),
                                   ("style", studio_project_service.list_video_style_refusals(template)),
                                   ("printed title", studio_project_service.list_scene_title_refusals(template)),
                                   ("closing question", studio_project_service.list_closing_question_refusals(template)),
                                   ("tall frame", studio_project_service.list_tall_template_refusals(template)),
                                   ("context", studio_project_service.list_scene_context_refusals(template))):
            harness.check(f"the {type_name} template passes the build's {name} check", refusal_list == [], str(refusal_list))
        scene_name_list = [scene["id"].partition("-")[2] for scene in template["scenes"]]
        part_list = [PLACE_PART_BY_SCENE.get(name, 0) for name in scene_name_list]
        harness.check(f"the {type_name} template's scenes are the style's eight parts, in order",
                      part_list == sorted(part_list) and set(part_list) == set(range(1, 9)), str(scene_name_list))
        harness.check(f"the {type_name} template opens on the hook's photo, then the fall from space",
                      [scene["template"] for scene in template["scenes"][:2]] == ["spotlight_photo", "place_dive"], "")
        tool_set = {scene["template"] for scene in template["scenes"]}
        harness.check(f"the {type_name} template uses only the style's tools", tool_set <= PLACE_TOOLS, str(tool_set - PLACE_TOOLS))
        last_scene = template["scenes"][-1]
        spoken_list = [animation["words"] for animation in last_scene["animations"]]
        # Defect: the place video ended on a question to the viewer that "seems like pop up from nowhere". Fix: its last scene is
        # one closing line after a pause, which goes back to the opening's fact, and no question.
        harness.check(f"the {type_name} template's last scene is the closing line alone, after a pause, with no question",
                      scene_name_list[-1] == "closing" and len(spoken_list) == 2 and spoken_list[0] == ""
                      and "?" not in spoken_list[1], str(spoken_list))
        # The owner kept the closing that plays the fall backwards over the brush ("Look nice to me"): the closing is a
        # `place_dive` with one `rise` step on its pause, and no picture of it is painted in.
        rise_list = [event["action"] for event in last_scene["animations"][0].get("events", [])]
        harness.check(f"the {type_name} template closes with the fall played backwards, never the brush",
                      last_scene["template"] == "place_dive" and rise_list == ["rise"], str((last_scene["template"], rise_list)))


def test_a_scene_with_the_name_the_studio_gave_it_has_no_headline_defect():
    # Defect: every new scene of a studio project was called "New scene" and the video printed it as the scene's headline.
    # Fix: a scene marked titleIsDefault has an empty header in its spec; a scene whose title the owner changed, or one saved
    # before the mark existed, keeps its title as its header.
    project, _ = _make_project("short", {"shape": "none"})
    project["scenes"][1]["title"] = "Pie"
    project["scenes"][1]["titleIsDefault"] = True
    root, slug_list = _write_folder(project)
    untouched = _read_json(root / output_contract.ITEMS_DIR_NAME / f"{slug_list[1]}.json")
    first = _read_json(root / output_contract.ITEMS_DIR_NAME / f"{slug_list[0]}.json")
    harness.check("the untouched name is not the header", untouched["header"] == "", untouched["header"])
    harness.check("a scene with no mark keeps its title as the header", first["header"] == "Traffic report", first["header"])
    harness.check("a scene's headline rule is one function",
                  studio_project_service.find_scene_header({"title": "A", "titleIsDefault": True}) == ""
                  and studio_project_service.find_scene_header({"title": "A", "titleIsDefault": False}) == "A")


def test_the_tools_a_kind_can_use_are_those_drawn_for_its_frame():
    long_list = studio_project_service.list_tools_for_kind("long")
    short_list = studio_project_service.list_tools_for_kind("short")
    harness.check("a Short offers tools, and the card of words is one of them", "text_card" in short_list)
    harness.check("the tools of a Short that a Long does not offer are the ones drawn for the tall frame alone",
                  set(short_list) - set(long_list) == set(config.settings.render.tall_only_templates), str(set(short_list) - set(long_list)))
    config.settings.render.tall_templates, tall_templates = ["pie"], config.settings.render.tall_templates
    try:
        harness.check("a tool that does not fit the tall frame is left out of a Short, and kept in a Long",
                      studio_project_service.list_tools_for_kind("short") == ["pie"]
                      and studio_project_service.list_tools_for_kind("long") == long_list)
    finally:
        config.settings.render.tall_templates = tall_templates


def _build(project_file: Path,
           output_file: Path) -> tuple[int, list[str], list[str]]:
    """The command line run as the editor runs it; gives the exit code, the lines printed and every model call."""

    args = cli.build_parser().parse_args(["build", "--project", str(project_file), "--output", str(output_file)])
    lines: list[str] = []

    class _Catcher(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(record.getMessage())

    args.logger = logging.getLogger("build-test")
    args.logger.setLevel(logging.INFO)
    args.logger.propagate = False
    catcher = _Catcher()
    args.logger.addHandler(catcher)
    model_calls: list[str] = []
    real_invoke = chain_dispatch_service.invoke_chain
    chain_dispatch_service.invoke_chain = lambda *call_args, **call_kwargs: model_calls.append(str(call_args[1]))
    try:
        with kokoro_voice.speak_english_with_kokoro():
            exit_code = build_command.cmd_build(args)
    finally:
        chain_dispatch_service.invoke_chain = real_invoke
        args.logger.removeHandler(catcher)

    return exit_code, lines, model_calls


def _probe_size(video: Path) -> tuple[int, int]:
    shown = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    width, height = shown.stdout.strip().strip(",").split(",")

    return int(width), int(height)


def test_a_short_is_built_into_a_tall_video_with_voice_and_no_model_call():
    _, project_file = _make_project("short", {"shape": "circle", "corner": "top-left", "size": "small"})
    output_file = Path(tempfile.mkdtemp()) / "short.mp4"
    exit_code, lines, model_calls = _build(project_file, output_file)
    harness.check("exit 0", exit_code == 0, "\n".join(lines))
    harness.check("the video is 1080 x 1920", output_file.is_file() and _probe_size(output_file) == (1080, 1920))
    harness.check("each scene is named as it is drawn",
                  "  scene 1 of 2: s01-traffic-report" in lines and "  scene 2 of 2: s02-traffic-sources" in lines,
                  "\n".join(lines))
    harness.check("no model is called", model_calls == [], str(model_calls))
    harness.check("no final critic judged it", not (output_file.with_suffix("") / output_contract.FINAL_REVIEW_FILE).exists())
    exit_again, again_lines, _ = _build(project_file, output_file)
    harness.check("a finished video is never written over: exit 2", exit_again == 2 and any(
        "finished video" in line for line in again_lines), "\n".join(again_lines))


def test_a_long_is_built_into_a_wide_video_with_a_circle_avatar():
    _, project_file = _make_project("long", {"shape": "circle", "corner": "bottom-left", "size": "small"})
    output_file = Path(tempfile.mkdtemp()) / "long.mp4"
    exit_code, lines, model_calls = _build(project_file, output_file)
    harness.check("exit 0", exit_code == 0, "\n".join(lines))
    harness.check("the video is 1920 x 1080", output_file.is_file() and _probe_size(output_file) == (1920, 1080))
    harness.check("no model is called", model_calls == [], str(model_calls))


CARD_TOP_BELOW_FACE_PX = 36 + 24 + 6 + 64     # the face's margin, the card's inset, its border and its inner padding


def _overlaps(box: list[float],
              place: list[int]) -> bool:
    """Whether a text box [left, top, right, bottom] and the avatar's square (left, top, side) share any pixels."""

    left, top, side = place

    return box[0] < left + side and box[2] > left and box[1] < top + side and box[3] > top


def test_a_large_opening_face_keeps_clear_of_the_title_and_the_card_defect():
    # Defect: a Short's large opening face covered the title, and the card left small beside it let its label out over its
    # border. Fix: the face starts under the title, and the chapter card shrinks its words to fit inside its padding.
    project, project_file = _make_project("short", {"shape": "none"})
    project["name"] = project["scenes"][0]["title"] = "Adding two matrices"
    project["scenes"][0]["data"] = {"label": "Linear algebra", "title": "Adding two matrices",
                                    "subtitle": "one rule, entry by entry"}
    project_file.write_text(json.dumps(project), encoding="utf-8")
    output_file = Path(tempfile.mkdtemp()) / "opening.mp4"
    exit_code, lines, _ = _build(project_file, output_file)
    harness.check("exit 0", exit_code == 0, "\n".join(lines))
    root = output_file.with_suffix("")
    slug = "s01-adding-two-matrices"
    look = run_input_service.read_run_input(root)["studioAvatars"][slug]
    harness.check("the opening look is large and round, at the top right", (look["shape"], look["size"], look["corner"])
                  == ("circle", "large", "top-right"), str(look))
    report = _read_json(root / output_contract.SCENES_DIR_NAME / slug / "layout-report.json")
    text_list = [text for snapshot in report["snapshots"] for text in snapshot["texts"]]
    header_list = [text for text in text_list if text["id"] == "header"]
    harness.check("the scene's title was measured", bool(header_list), str({text["id"] for text in text_list}))
    for text in header_list:       # the card's own texts are measured before the page fits the card beside the face
        harness.check("the face does not cover the title", not _overlaps(text["box"], look["place"]),
                      f"{text['box']} under the face {look['place']}")
    # the card starts below the face and its margin; its label sits inside it, under its border and its padding
    card_inner_top = look["place"][1] + look["place"][2] + CARD_TOP_BELOW_FACE_PX
    label = next(text for text in text_list if text["id"] == "label")
    harness.check("the card's label is inside the card, under its border", label["box"][1] >= card_inner_top - 1,
                  f"label top {label['box'][1]}, the card's inside starts at {card_inner_top}")
    title = next(text for text in text_list if text["id"] == "title")
    harness.check("the card's title is inside the card, under its label", title["box"][1] >= label["box"][3],
                  f"{title['box']} under {label['box']}")
    # Defect: the card's words waited for the voice after the 2 s opening silence, so its empty border stood alone on
    # screen. Fix: a card shown on the first animation comes in from the first frame; at 1.5 s its title is drawn.
    left, top, right, bottom = (round(value) for value in title["box"])
    drawn = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1.5", "-i", str(output_file), "-frames:v", "1", "-vf",
                            f"crop={right - left}:{bottom - top}:{left}:{top},format=gray", "-f", "rawvideo", "-"],
                           capture_output=True)
    brightest = max(drawn.stdout, default=0)
    harness.check("the card's title is drawn before the first word is spoken", brightest > 180,
                  f"the brightest pixel in the title's box at 1.5 s is {brightest}")


def test_a_dive_city_too_near_its_place_is_refused_before_the_voice_defect():
    # The defect: three place Shorts named a city 61, 137 and 183 km from the place in their fall from space; the fall
    # refused each only at the drawing, after the voice was made. The fix: the project check, which runs before the
    # voice, works out the city's distance from the marker the way the fall does and refuses it there.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    dive_scene = {"id": "scene-2", "title": "Where it is", "template": "place_dive",
                  "data": {"name": "Plymouth", "country": "Montserrat", "lat": 16.7064, "lon": -62.2158,
                           "city": {"name": "Saint John's", "lat": 17.1274, "lon": -61.8468},
                           "pictures": [{"id": "w24", "src": "resource:dive-24km.jpg", "width_km": 24}]},
                  "animations": [{"words": "Saint John's is about sixty kilometres away.", "mood": "neutral",
                                  "events": [{"action": "city", "targets": [], "at": 0.05}]}],
                  "avatar": {"shape": "none"}}
    far_scene = {**dive_scene, "data": {**dive_scene["data"], "city": {"name": "San Juan", "lat": 18.4655, "lon": -66.1057}}}
    no_step_scene = {**dive_scene, "animations": [{"words": "Montserrat lies in the Caribbean.", "mood": "neutral",
                                                   "events": [{"action": "country", "targets": [], "at": 0.05}]}]}
    near_project = {**project, "scenes": [*project["scenes"], dive_scene]}
    far_project = {**project, "scenes": [*project["scenes"], far_scene]}
    no_step_project = {**project, "scenes": [*project["scenes"], no_step_scene]}

    near_list = studio_project_service.list_scene_data_refusals(near_project)
    far_list = studio_project_service.list_scene_data_refusals(far_project)
    no_step_list = studio_project_service.list_scene_data_refusals(no_step_project)

    harness.check("a city 61 km from the place, shown by a city step, is refused before the voice, by name",
                  len(near_list) == 1 and "Saint John's" in near_list[0] and "61 km" in near_list[0], str(near_list))
    harness.check("a city about 400 km from the place is not refused", far_list == [], str(far_list))
    harness.check("a near city that no step shows is not refused, as the fall does not refuse it",
                  no_step_list == [], str(no_step_list))


def test_a_scene_whose_data_breaks_its_tool_shape_is_refused_before_the_voice_defect():
    # The defect: two Shorts' scenes held 7 spots and 7 photos where the photo tool takes 6; each was refused only at the
    # drawing, after the voice was made. The fix: the project check, which runs before the voice, holds every scene's
    # data against its tool's shape.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    spot_list = [{"id": f"spot-{number}", "x": 0.1, "y": 0.1, "w": 0.2, "h": 0.2} for number in range(7)]
    spotlight_scene = {"id": "scene-3", "title": "The walk", "template": "spotlight_photo",
                       "data": {"src": "resource:walk.jpg", "light": "none", "spots": spot_list},
                       "animations": [{"words": "The town stood on old mud.", "mood": "neutral",
                                       "events": [{"action": "focus", "targets": ["spot-0"]}]}],
                       "avatar": {"shape": "none"}}
    over_project = {**project, "scenes": [*project["scenes"], spotlight_scene]}
    six_spot_scene = {**spotlight_scene, "data": {**spotlight_scene["data"], "spots": spot_list[:6]}}
    six_project = {**project, "scenes": [*project["scenes"], six_spot_scene]}

    over_list = studio_project_service.list_scene_data_refusals(over_project)
    six_list = studio_project_service.list_scene_data_refusals(six_project)

    harness.check("a scene with 7 spots is refused before the voice, naming the scene and the limit",
                  len(over_list) == 1 and "The walk" in over_list[0] and "at most 6" in over_list[0], str(over_list))
    harness.check("a scene with 6 spots is not refused", six_list == [], str(six_list))
    try:
        studio_project_service.check_project(over_project)
        refused_text = ""
    except BadTarget as error:
        refused_text = str(error)
    harness.check("the build's project check, which runs before the voice, refuses the 7 spots",
                  "at most 6" in refused_text, refused_text[:300])


def test_a_scene_of_films_gets_the_time_it_needs_to_be_drawn_defect():
    # The defect: a Short's scene of four films took 278 s to draw on a busy Mac, and the same scene of the next build was
    # stopped at 300 s while it was still being drawn, so the whole video was refused after its voice was made. The fix:
    # the build's settings give one scene as long as the Full video's settings do.
    saved_settings, saved_name = config.settings, config.PROFILE_NAME
    try:
        config.load_profile("studio-full")
        full_limit = config.settings.render.timeout_s
        config.settings = saved_settings
        config.load_profile("studio-build")
        build_limit = config.settings.render.timeout_s
    finally:
        config.settings, config.PROFILE_NAME = saved_settings, saved_name
        os.environ.pop(config.PROFILE_ENV_VAR, None)
    harness.check("a build gives one scene as long as the Full video does, over twice the 278 s measured",
                  build_limit == full_limit and build_limit > 2 * 278, f"build {build_limit} s, full {full_limit} s")


def test_a_photo_that_starts_at_an_animation_the_scene_lacks_is_refused_before_the_voice_defect():
    # The defect: an Arabic version of a Short joined two spoken sentences into one, so the brush scene's second photo
    # started at animation 2 of a scene with one animation; the drawing refused it, after the whole voice was made. The
    # fix: the project check also holds each scene's events and animations against its tool's contract, before the voice.
    project, _ = _make_project(kind="short",
                               avatar={"shape": "none"})
    photo_data = {"photos": [{"src": "resource:one.jpg", "from_animation": 1},
                             {"src": "resource:two.jpg", "from_animation": 2}],
                  "spots": [{"id": "split", "x": 0.5, "y": 0.3, "w": 0.2, "h": 0.15}]}
    first_animation = {"words": "In the year nineteen eighty-seven the sea split in two.", "mood": "neutral",
                       "events": [{"action": "paint_in", "targets": [], "at": 0.0}]}
    second_animation = {"words": "And the fishing ended.", "mood": "neutral",
                        "events": [{"action": "paint_in", "targets": [], "at": 0.0}]}
    one_animation_scene = {"id": "scene-4", "title": "The turning point", "template": "brush_photo", "data": photo_data,
                           "animations": [first_animation], "avatar": {"shape": "none"}}
    two_animation_scene = {**one_animation_scene, "animations": [first_animation, second_animation]}

    short_list = studio_project_service.list_scene_data_refusals({**project, "scenes": [*project["scenes"], one_animation_scene]})
    whole_list = studio_project_service.list_scene_data_refusals({**project, "scenes": [*project["scenes"], two_animation_scene]})

    harness.check("a photo that starts at animation 2 of a scene with one animation is refused before the voice, naming the scene",
                  len(short_list) == 1 and "The turning point" in short_list[0] and "animation 2" in short_list[0], str(short_list))
    harness.check("the same photos in a scene with two animations are not refused", whole_list == [], str(whole_list))
