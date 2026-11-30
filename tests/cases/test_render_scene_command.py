"""`mvs render-scene`: one scene rendered again from its spec on disk with no model call, its code checks printed,
and the render it replaces kept under `05_scenes/_edits/`."""

import json
import logging
import tempfile
from pathlib import Path

from support import harness
from support import pipeline_fakes

import cli
from cli import render_scene_command
from models import output_contract
from models import output_kind
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from models.run_paths import RunPaths
from services import chain_dispatch_service
from services import run_input_service
from services import scene_build_service
from services.run_store_service import RunStore

SLUG = "s05-summary"                                        # a bullets scene of the rehearsal's answers
RUN_ID = "20260101-000000"
SCENE_DURATION_S = 3.0


class _LineCatcher(logging.Handler):
    """Keeps every line the command prints, so a test reads what a person would see."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def _write_json(path: Path,
                payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _build_run_folder() -> Path:
    """A run folder whose phases 1 to 4 are written and whose one scene has an accepted spec; gives the video path."""

    answers = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
    output_file = Path(tempfile.mkdtemp()) / "coffee.mp4"
    output_root = output_file.with_suffix("")
    output_root.mkdir()
    run_input_service.write_run_input(output_root, RunInputRequest(topic="How a coffee order flows", document=None,
                                                                   duration_s=SCENE_DURATION_S, language="en",
                                                                   output_file=output_file,
                                                                   output_kind=output_kind.VIDEO))
    # the outline as phase 1 stores it: the planner's scenes become the items every later phase loops over
    outline_items = [{"slug": scene["id"], "index": position}
                     for position, scene in enumerate(answers["outline"]["scenes"], start=1)]
    _write_json(output_root / output_contract.LOOP_ITEMS_FILE, {**answers["outline"], "items": outline_items})
    animations = [{"index": 1, "start": 0.0, "end": 1.4, "text": "An order goes from the cashier to the barista."},
             {"index": 2, "start": 1.4, "end": SCENE_DURATION_S, "text": "Orders are served as they arrive."}]
    _write_json(output_root / output_contract.TIMING_FILE,
                {"scenes": [{"slug": SLUG, "duration": SCENE_DURATION_S, "animations": animations}]})
    # the scene step reads the script too: its characters talk on screen in their own place
    _write_json(output_root / output_contract.SCRIPT_FILE, answers["script"])
    _write_json(output_root / output_contract.DIRECTION_FILE, answers["direction"])
    _write_json(output_root / output_contract.ITEMS_DIR_NAME / f"{SLUG}.json", answers["visuals"][SLUG])
    paths = RunPaths(repository=output_root, module=output_contract.INPUT_FILE, output_root_override=output_root)
    store = RunStore.create(paths.run_state(RUN_ID), RunIdentity.for_run(RUN_ID, paths), budgets={}, models=[])
    store.seed_items([{"slug": SLUG, "index": 1}])
    store.set_item_status(SLUG, "written", attempts=1)

    return output_file


def _run_command(output_file: Path,
                 slug: str = SLUG) -> tuple[int, list[str], list[str]]:
    """The command line run as a person types it; gives its exit code, the lines it printed and every model call."""

    args = cli.build_parser().parse_args(["render-scene", "--output", str(output_file), "--item", slug])
    catcher = _LineCatcher()
    args.logger = logging.getLogger("render-scene-test")
    args.logger.setLevel(logging.INFO)
    args.logger.propagate = False
    args.logger.addHandler(catcher)
    model_calls: list[str] = []
    real_invoke = chain_dispatch_service.invoke_chain
    chain_dispatch_service.invoke_chain = lambda *call_args, **call_kwargs: model_calls.append(str(call_args[1]))
    try:
        exit_code = render_scene_command.cmd_render_scene(args)
    finally:
        chain_dispatch_service.invoke_chain = real_invoke
        args.logger.removeHandler(catcher)

    return exit_code, catcher.lines, model_calls


def _edit_spec(output_file: Path,
               spec: dict) -> None:
    _write_json(output_file.with_suffix("") / output_contract.ITEMS_DIR_NAME / f"{SLUG}.json", spec)


def _read_accepted_spec() -> dict:
    return json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))["visuals"][SLUG]


def _find_scene_dir(output_file: Path) -> Path:
    return output_file.with_suffix("") / output_contract.SCENES_DIR_NAME / SLUG


def _find_edits_dir(output_file: Path) -> Path:
    return output_file.with_suffix("") / output_contract.SCENES_DIR_NAME / scene_build_service.EDITS_DIR_NAME


def test_a_scene_is_rendered_from_its_spec_and_accepted_with_no_model_call():
    output_file = _build_run_folder()
    exit_code, lines, model_calls = _run_command(output_file)
    harness.check("exit 0", exit_code == 0, "\n".join(lines))
    harness.check("the clip is on disk", (_find_scene_dir(output_file) / "video.mp4").is_file())
    harness.check("the spec file it read is printed first", lines[0].startswith("spec")
                  and f"items/{SLUG}.json" in lines[0], "\n".join(lines))
    harness.check("the render time and the decision are printed",
                  any(line.startswith("render time: ") for line in lines)
                  and "accepted by the code checks" in lines, "\n".join(lines))
    harness.check("no model is called without --review", model_calls == [], str(model_calls))
    output_root = output_file.with_suffix("")
    store = RunStore.load_latest(RunPaths(output_root, output_contract.INPUT_FILE, output_root).runs_root)
    harness.check("the run store's item status is left as it was", store.get_item(SLUG)["status"] == "written"
                  and store.get_item(SLUG)["attempts"] == 1, str(store.get_item(SLUG)))


def test_a_blocked_scene_the_checks_now_accept_joins_the_video_defect():
    # Defect: a scene the run blocked was fixed and re-rendered here and accepted, but `--phase 6` still showed a text
    # card: the scene phase's file, which phase 6 reads, listed only the scenes the run had accepted. Fix: an accepted
    # render of a blocked scene marks it written and lists it in that file.
    output_file = _build_run_folder()
    output_root = output_file.with_suffix("")
    runs_root = RunPaths(output_root, output_contract.INPUT_FILE, output_root).runs_root
    RunStore.load_latest(runs_root).set_item_status(SLUG, "blocked", attempts=6, blockedReason="text off the frame")
    exit_code, lines, _ = _run_command(output_file)
    harness.check("exit 0", exit_code == 0, "\n".join(lines))
    harness.check("the scene is written in the store", RunStore.load_latest(runs_root).get_item(SLUG)["status"]
                  == "written", str(RunStore.load_latest(runs_root).get_item(SLUG)))
    scenes_file = json.loads((output_root / output_contract.RECORDS_FILE).read_text(encoding="utf-8"))
    harness.check("the scene phase's file lists it for phase 6",
                  [record["slug"] for record in scenes_file["records"]] == [SLUG], str(scenes_file))


def test_a_moving_scene_is_rendered_with_no_casting_call_without_review_defect():
    # Defect: `render-scene` on a moving scene asked the casting model (a host the run did not ask for) and refused the
    # scene it never rendered, although the command promises no model call without --review.
    output_file = _build_run_folder()
    direction_path = output_file.with_suffix("") / output_contract.DIRECTION_FILE
    direction = json.loads(direction_path.read_text(encoding="utf-8"))
    for scene in direction["scenes"]:
        if scene["id"] == SLUG:
            scene["template"] = "motion"
            scene["shots"] = [{**shot, "on_screen": []} for shot in scene["shots"]]
    _write_json(direction_path, direction)
    _edit_spec(output_file, {"template": "motion", "header": "Orders",
                             "web_data": {"objects": [{"id": "cup", "src": "icon:coffee", "x": 900, "y": 540,
                                                       "width": 200, "height": 200, "label": "Order"}]},
                             "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["cup"]}]},
                                       {"animation": 2, "events": [{"action": "highlight", "targets": ["cup"]}]}]})
    exit_code, lines, model_calls = _run_command(output_file)
    harness.check("no model is called for a moving scene without --review", model_calls == [], str(model_calls))
    harness.check("the moving scene is rendered", (_find_scene_dir(output_file) / "video.mp4").is_file(),
                  "\n".join(lines))


def test_an_edited_spec_is_rendered_again_and_the_old_render_is_kept():
    output_file = _build_run_folder()
    _run_command(output_file)
    first_clip = (_find_scene_dir(output_file) / "video.mp4").read_bytes()
    spec = _read_accepted_spec()
    spec["bullets"][1]["text"] = "Orders wait on the rail in arrival order"
    _edit_spec(output_file, spec)
    exit_code, lines, model_calls = _run_command(output_file)
    harness.check("the edited scene is accepted", exit_code == 0, "\n".join(lines))
    timeline_text = (_find_scene_dir(output_file) / "timeline.json").read_text(encoding="utf-8")
    harness.check("the new render holds the edited text", "Orders wait on the rail in arrival order" in timeline_text,
                  timeline_text[:400])
    kept = sorted(_find_edits_dir(output_file).glob(f"{SLUG}-*"))
    harness.check("each render-scene keeps one copy", len(kept) == 2, str(kept))
    harness.check("the copy holds the render it replaced", (kept[-1] / "video.mp4").read_bytes() == first_clip)
    harness.check("and the spec as it was on disk", json.loads((kept[-1] / f"{SLUG}.json").read_text(encoding="utf-8")) == spec,
                  str(kept[-1]))
    harness.check("the kept folder is printed", any(line.startswith("kept") and "_edits" in line for line in lines),
                  "\n".join(lines))
    harness.check("still no model call", model_calls == [], str(model_calls))


def test_a_spec_the_checks_refuse_prints_each_finding_with_its_fix_and_exits_1():
    output_file = _build_run_folder()
    spec = _read_accepted_spec()
    spec["animations"][1]["events"][0]["targets"] = ["b9"]
    _edit_spec(output_file, spec)
    exit_code, lines, _calls = _run_command(output_file)
    harness.check("exit 1", exit_code == 1, "\n".join(lines))
    harness.check("the finding is printed as CODE: detail, and its fix under it",
                  any(line.startswith("EVENT_TARGET_UNKNOWN: ") and "b9" in line for line in lines)
                  and any(line.startswith("  fix: ") for line in lines), "\n".join(lines))


def test_a_spec_that_does_not_parse_is_a_finding_not_a_crash():
    output_file = _build_run_folder()
    record_path = output_file.with_suffix("") / output_contract.ITEMS_DIR_NAME / f"{SLUG}.json"
    record_path.write_text("{\"template\": ", encoding="utf-8")
    exit_code, lines, _calls = _run_command(output_file)
    harness.check("exit 1 with the scene step's own code", exit_code == 1
                  and any(line.startswith("SPEC_SCHEMA: ") for line in lines), "\n".join(lines))


def test_a_scene_the_run_does_not_have_exits_2_and_names_the_run_s_scenes():
    output_file = _build_run_folder()
    exit_code, lines, _calls = _run_command(output_file, slug="s09-nothing")
    harness.check("exit 2", exit_code == 2, "\n".join(lines))
    harness.check("the message names the scenes it has", any(SLUG in line for line in lines), "\n".join(lines))
    harness.check("nothing is copied for a line that cannot be carried out", not _find_edits_dir(output_file).exists())


def test_a_scene_is_found_after_a_later_run_that_only_joined_the_video_defect():
    # Defect: after `run --phase 6` the newest run held no scenes, so render-scene said every scene was missing ("the
    # run has no scene 's04-district-race'. Its scenes: "). Fix: it takes the newest run that holds the scene.
    output_file = _build_run_folder()
    output_root = output_file.with_suffix("")
    paths = RunPaths(repository=output_root, module=output_contract.INPUT_FILE, output_root_override=output_root)
    join_only = RunStore.create(paths.run_state("20260101-000100"), RunIdentity.for_run("20260101-000100", paths),
                                budgets={}, models=[])
    join_only.save()
    exit_code, lines, _calls = _run_command(output_file)
    harness.check("the scene of the earlier run is rendered", exit_code == 0, "\n".join(lines))


def test_a_folder_with_no_run_exits_2():
    exit_code, lines, _calls = _run_command(Path(tempfile.mkdtemp()) / "nothing.mp4")
    harness.check("exit 2", exit_code == 2 and any("no run under" in line for line in lines), "\n".join(lines))
