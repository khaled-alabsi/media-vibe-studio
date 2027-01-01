"""`run --request <folder>` on the folder the studio exports for the agent (way A): the run follows the owner's studio
project, so his scenes, words, actions and each scene's avatar are kept, and no check asks for a scene or an animation he did
not build. The request folders are made with the studio's own `export_service`, so the files are the ones the studio
writes."""

import json
import logging
import sys
import tempfile
from pathlib import Path

from support import fakes
from support import harness
from support import kokoro_voice

import cli
from cli import run_command
from models import output_contract
from models.chain_call_result import ChainCallResult
from models.run_errors import BadTarget
from models.run_paths import RunPaths
from steps import chain_dispatch_service
from services import studio_project_service
from services import video_format_service
from validators import outline_validator
from validators import script_validator

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import export_service  # noqa: E402  the studio's own request folder writer
import project_store  # noqa: E402  the studio's own project file writer

PIE_DATA = {"donut": True, "centre": {"value": "48,000", "caption": "visits a month"},
            "slices": [{"id": "search", "label": "Search", "value": 52}, {"id": "social", "label": "Social", "value": 21},
                       {"id": "direct", "label": "Direct", "value": 27}]}
OWNER_WORDS = ["Welcome to the traffic report.", "Search brings more than half of the visits.",
               "Social and direct share the rest."]


def _make_project(kind: str = "short") -> dict:
    """A project the studio made and the owner filled in: a one-animation opening card with a large circle face, and a pie
    scene of two animations with no avatar. It has no introduction and no summary: it is the two scenes he built."""

    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Traffic report", kind, "admin")
    project["scenes"][0]["animations"] = [{"words": OWNER_WORDS[0], "mood": "warm",
                                      "events": [{"action": "show", "targets": []}]}]
    project["scenes"][0]["avatar"] = {"shape": "circle", "corner": "top-right", "size": "large"}
    project["scenes"].append({"id": "scene-2", "title": "Traffic sources", "template": "pie", "data": PIE_DATA,
                              "animations": [{"words": OWNER_WORDS[1], "mood": "happy",
                                         "events": [{"action": "highlight", "targets": ["search"]}]},
                                        {"words": OWNER_WORDS[2], "mood": "calm",
                                         "events": [{"action": "highlight", "targets": ["social", "direct"]}]}],
                              "avatar": {"shape": "none"}})
    project_store.save_project(projects_dir, project["folder"], project, "admin")
    project["projects_dir"] = str(projects_dir)

    return project


def _export_folder(project: dict) -> Path:
    """The request folder the studio's export writes for the project."""

    stored = {key: value for key, value in project.items() if key != "projects_dir"}
    export = export_service.export_project(Path(project["projects_dir"]), stored)

    return Path(export["path"])


def _parse_run_line(extra: list[str]) -> object:
    args = cli.build_parser().parse_args(["run", *extra])
    args.logger = logging.getLogger("follow-test")
    args.logger.setLevel(logging.INFO)
    args.logger.propagate = False

    return args


def _start(request_folder: Path,
           extra: list[str]) -> tuple[Path, dict]:
    """Start a run on the folder as `run --request` does; give me the run folder and the input it wrote."""

    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    args = _parse_run_line(["--request", str(request_folder), "--output", str(output_file), *extra])
    paths = run_command.resolve_paths(args)
    run_input, _ = run_command._resolve_run_input(paths, args)

    return paths.output_root, run_input


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_run_on_the_studios_export_keeps_the_owners_scenes_and_animations_and_adds_none_defect():
    # Defect: the video made from the export had an introduction and a summary scene the owner never made, and the
    # script grew three animations he never wrote. Fix: the run's outline, script and direction are written from the
    # project itself, so each has exactly the owner's scenes and animations.
    root, run_input = _start(_export_folder(_make_project()), [])
    outline = _read_json(root / output_contract.LOOP_ITEMS_FILE)
    harness.check("the outline has the owner's two scenes, in his tools and no other",
                  [(item["slug"], item["kind"], item["role"]) for item in outline["items"]]
                  == [("s01-traffic-report", "chapter", "body"), ("s02-traffic-sources", "pie", "body")],
                  str(outline["items"]))
    script = _read_json(root / output_contract.SCRIPT_FILE)
    harness.check("the script holds the owner's words, one animation each, and no animation more",
                  [[animation["text"] for animation in scene["animations"]] for scene in script["scenes"]]
                  == [[OWNER_WORDS[0]], [OWNER_WORDS[1], OWNER_WORDS[2]]], str(script["scenes"]))
    direction = _read_json(root / output_contract.DIRECTION_FILE)
    harness.check("the direction has a shot for each of his animations",
                  [len(scene["shots"]) for scene in direction["scenes"]] == [1, 2], str(direction["scenes"]))
    harness.check("the run is marked as following a studio project, and still has its workers",
                  run_input["isStudioProject"] is True and run_input["isWorkerFree"] is False, str(run_input)[:300])


def test_the_projects_set_of_sound_effects_reaches_the_runs_direction():
    root, run_input = _start(_export_folder({**_make_project(), "soundSet": "arcade"}), [])
    direction = _read_json(root / output_contract.DIRECTION_FILE)
    harness.check("the arcade bleeps chosen in the studio are the run's sound effects", direction.get("soundSet") == "arcade",
                  str(direction.get("soundSet")))


def test_the_projects_arcade_look_and_game_sounds_reach_the_runs_direction():
    root, run_input = _start(_export_folder({**_make_project(), "style": "arcade", "soundSet": "game"}), [])
    direction = _read_json(root / output_contract.DIRECTION_FILE)
    harness.check("the arcade look chosen in the studio is the run's look", direction.get("style") == "arcade", str(direction.get("style")))
    harness.check("the game sounds chosen in the studio are the run's sound effects", direction.get("soundSet") == "game",
                  str(direction.get("soundSet")))


def test_the_projects_old_screen_filter_and_a_scenes_own_choice_reach_the_runs_direction():
    project = {**_make_project(), "screenFilter": "old_screen"}
    project["scenes"][1] = {**project["scenes"][1], "screenFilter": "off"}
    root, run_input = _start(_export_folder(project), [])
    direction = _read_json(root / output_contract.DIRECTION_FILE)
    harness.check("the filter chosen for the whole project is the direction's", direction.get("screen_filter") == "old_screen",
                  str(direction.get("screen_filter")))
    harness.check("the first scene follows the project, the second keeps its picture plain",
                  [scene.get("screen_filter") for scene in direction["scenes"]] == [None, "off"], str(direction["scenes"]))


def test_a_followed_outline_is_judged_without_the_introduction_and_summary_check_defect():
    # Defect: the outline check refused an outline with no introduction first and no summary last, so the agent had to
    # add two scenes to the owner's. Fix: a run that follows a studio project skips that one check; every other run
    # keeps it.
    root, run_input = _start(_export_folder(_make_project()), [])
    paths = RunPaths(repository=root, module=output_contract.INPUT_FILE, output_root_override=root)
    allowed = video_format_service.find_allowed_templates(run_input)
    followed = outline_validator.validate_outline_file(paths, run_input, allowed)
    harness.check("the followed outline passes the roles check", "OUTLINE_ROLES" not in harness.codes(followed),
                  followed.render_summary())
    other = outline_validator.validate_outline_file(paths, {**run_input, "isStudioProject": False}, allowed)
    harness.check("the same outline in a run the workers plan is still refused for its roles",
                  "OUTLINE_ROLES" in harness.codes(other), other.render_summary())


def test_a_followed_introduction_may_have_one_animation_defect():
    # Defect: a one-animation opening scene was refused until it had four animations, so three animations the owner never wrote were
    # added. Fix: a run that follows a studio project does not ask an introduction for four animations; any other run does.
    root, run_input = _start(_export_folder(_make_project()), [])
    outline_path = root / output_contract.LOOP_ITEMS_FILE
    outline = _read_json(outline_path)
    outline["items"][0]["role"] = "intro"
    outline_path.write_text(json.dumps(outline), encoding="utf-8")
    paths = RunPaths(repository=root, module=output_contract.INPUT_FILE, output_root_override=root)
    followed = script_validator.validate_script_file(paths, run_input)
    harness.check("the followed script's one-animation opening passes", "SCRIPT_INTRO" not in harness.codes(followed),
                  followed.render_summary())
    other = script_validator.validate_script_file(paths, {**run_input, "isStudioProject": False})
    harness.check("the same script in a run the workers write is refused for its short introduction",
                  "SCRIPT_INTRO" in harness.codes(other), other.render_summary())


def test_each_scenes_avatar_choice_reaches_the_run_defect():
    # Defect: the avatar's shape, corner and size were not passed to the video (the director's answer has only a
    # layout), so a face stood on every scene, also on the one the owner gave none. Fix: the run's input holds each
    # scene's own look from the project, which the scene drawing and the assembly read.
    root, run_input = _start(_export_folder(_make_project()), [])
    looks = run_input["studioAvatars"]
    harness.check("scene 1 keeps its large circle at the top right",
                  (looks["s01-traffic-report"]["shape"], looks["s01-traffic-report"]["corner"],
                   looks["s01-traffic-report"]["size"]) == ("circle", "top-right", "large"), str(looks))
    harness.check("scene 2 has no avatar", looks["s02-traffic-sources"] == {"shape": "none"}, str(looks))
    harness.check("the presenter is the face of the scene that shows one", run_input["presenter"] == "young-woman",
                  run_input["presenter"])
    harness.check("the video is the project's tall shape", run_input["videoFormat"] == "shorts"
                  and run_input["outputKind"] == "video")


def test_a_followed_run_takes_the_projects_shape_and_refuses_what_it_cannot_follow():
    folder = _export_folder(_make_project("long"))
    _, run_input = _start(folder, [])
    harness.check("a Long project is a wide video even though the settings make tall ones",
                  run_input["videoFormat"] == "landscape", run_input["videoFormat"])
    refused = []
    for extra, name in ((["--format", "shorts"], "another shape"), (["--kind", "silent"], "a silent video")):
        try:
            _start(folder, extra)
        except BadTarget as why:
            refused.append((name, str(why)))
    harness.check("another --format and another --kind are refused by name",
                  [name for name, _ in refused] == ["another shape", "a silent video"], str(refused))
    harness.check("the refusal names the project's shape", "a long" in refused[0][1] or "long" in refused[0][1],
                  refused[0][1])


def test_a_request_folder_without_a_studio_project_is_planned_by_workers_as_before():
    folder = Path(tempfile.mkdtemp())
    (folder / "request.md").write_text("# Video request\n\n## The video\n\nIdea: how a kettle works\n"
                                       "Length in seconds: 60\n", encoding="utf-8")
    root, run_input = _start(folder, [])
    harness.check("no plan file is written for the workers' phases", not (root / output_contract.LOOP_ITEMS_FILE).exists())
    harness.check("the run is not a followed project", run_input["isStudioProject"] is False
                  and run_input["studioAvatars"] == {})


def test_the_followed_plan_is_the_runs_own_and_asks_no_planner_or_director():
    root, _ = _start(_export_folder(_make_project()), [])
    paths = RunPaths(repository=root, module=output_contract.INPUT_FILE, output_root_override=root)
    args = _parse_run_line(["--request", "x", "--output", str(root.with_suffix(".mp4"))])
    store = run_command._open_run(paths, args)
    run_command._record_followed_plan(paths=paths, store=store)
    harness.check("the outline, the script and the direction are complete, the voice and the scenes are not",
                  [store.get_phase(name) for name in ("enumerate", "script", "direct", "narrate", "work")]
                  == ["complete", "complete", "complete", "pending", "pending"],
                  str(store.data.get("phases")))
    harness.check("the two scenes wait to be drawn", sorted(store.list_items()) == ["s01-traffic-report", "s02-traffic-sources"]
                  and {item["status"] for item in store.list_items().values()} == {"pending"}, str(store.list_items()))


def test_a_run_on_a_studio_export_takes_the_projects_playbook_style_and_type_defect():
    # Defect: `run --request` on a Studio project's export built its workflow from `--playbook`, `--style` and `--type`
    # only, so a project made in the who-is place style with its horror type ran on the base steps alone.
    # Fix: each of the three the line does not name is taken from the project; a name on the line wins.
    project = {**_make_project(), "playbook": "who-is", "videoStyle": "who-is-place", "videoType": "horror"}
    folder = _export_folder(project)
    for extra, expected in (([], ("who-is", "who-is-place", "horror")),
                            (["--type", "vacation"], ("who-is", "who-is-place", "vacation"))):
        output_file = Path(tempfile.mkdtemp()) / "video.mp4"
        args = _parse_run_line(["--request", str(folder), "--output", str(output_file), *extra])
        paths = run_command.resolve_paths(args)
        paths.output_root.mkdir(parents=True, exist_ok=True)
        names = run_command._find_workflow_names(args=args)
        harness.check(f"the run's workflow names with {extra or 'no name on the line'}",
                      (names["playbook"] or "", names["style"] or "", names["video_type"] or "") == expected, str(names))


def test_a_new_video_takes_its_styles_default_type_and_a_project_keeps_its_own():
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    for extra, expected in ((["--topic", "Chuck Norris", "--style", "who-is-actor"], "film-set"),
                            (["--topic", "Chuck Norris", "--style", "who-is-actor", "--type", "film-reel"], "film-reel"),
                            (["--topic", "the news", "--style", "news"], "")):
        names = run_command._find_workflow_names(args=_parse_run_line([*extra, "--output", str(output_file)]))
        harness.check(f"the type of a new video made with {extra}", names["video_type"] == expected, str(names))
    project = {**_make_project(), "playbook": "who-is", "videoStyle": "who-is-actor", "videoType": ""}
    args = _parse_run_line(["--request", str(_export_folder(project)), "--output", str(output_file)])
    names = run_command._find_workflow_names(args=args)
    harness.check("a project that names no type keeps the style as it is written", names["video_type"] == "", str(names))


def test_the_studio_project_in_a_request_folder_is_found_by_its_file_name():
    folder = _export_folder(_make_project())
    harness.check("found", studio_project_service.find_project_file(folder) == folder / "studio-project.json")
    harness.check("none in an empty folder", studio_project_service.find_project_file(Path(tempfile.mkdtemp())) is None)


def test_a_followed_scene_is_drawn_from_the_owners_spec_with_no_scene_worker_defect():
    # Defect: every scene of the video made from the export was written again by the scene designer, who could change
    # the owner's data and animations. Fix: the scene is drawn from the spec the project wrote, judged by the checks and
    # looked at by the reviewer; the scene designer is asked only when a check or the reviewer refuses it.
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    root = output_file.with_suffix("")
    args = _parse_run_line(["--request", str(_export_folder(_make_project())), "--output", str(output_file), "--to", "5"])
    called_roles: list[str] = []
    real_invoke = chain_dispatch_service.invoke_chain

    def _no_host(model, role, job_kind, messages, attempt_dir=None):
        called_roles.append(role)

        return ChainCallResult(outcome="error", detail="no host in this test", duration_s=0.0, model="none")

    chain_dispatch_service.invoke_chain = _no_host
    try:
        with kokoro_voice.speak_english_with_kokoro():
            exit_code = run_command.cmd_run(args, model=fakes.scripted(fakes.says("unused")))
    finally:
        chain_dispatch_service.invoke_chain = real_invoke
    harness.check("the run reached the end of the scene phase", exit_code == 0, f"exit {exit_code}")
    harness.check("no scene designer was asked", "storyboarder" not in called_roles, str(called_roles))
    harness.check("no planner, scriptwriter or director was asked",
                  not {"planner", "scriptwriter", "director"} & set(called_roles), str(called_roles))
    harness.check("the reviewer looked at each of the two scenes", called_roles.count("reviewer") == 2, str(called_roles))
    spec = _read_json(root / output_contract.ITEMS_DIR_NAME / "s02-traffic-sources.json")
    harness.check("the owner's pie data is untouched", spec["web_data"] == PIE_DATA, str(spec)[:200])
    run_state = _read_json(next((root / output_contract.RUNS_DIR_NAME).glob(f"*/{output_contract.RUN_STATE_FILE}")))
    written_list = sorted(slug for slug, item in run_state["items"].items() if item["status"] == "written")
    harness.check("both scenes were written", written_list == ["s01-traffic-report", "s02-traffic-sources"],
                  str(run_state["items"]))
