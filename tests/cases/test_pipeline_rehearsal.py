"""A whole video made through every real step (graph, validators, Kokoro, Manim, ffmpeg) from scripted answers.

The model is the only fake. One scene's first answer names an id that does not exist: the loop must reject it, tell
the next attempt why, and accept the corrected answer, while every other scene passes first time.
"""

import json
import logging
import re
import tempfile
from pathlib import Path

from support import harness
from support import kokoro_voice
from support import pipeline_fakes

import config
from agent_client.attempt_budget import AttemptBudget
from graph import graph_assembly
from graph import graph_state
from graph.nodes import finalize_run_node
from models import output_contract
from models import output_kind
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from models.run_paths import RunPaths
from services import agenda_return_service
from services import call_log_service
from services import icon_library_service
from services import run_input_service
from services import run_paths_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from validators import final_video_validator
from validators import still_image_validator

RUN_ID = "rehearsal"                                          # the run folder's name under `_runs/`
EXPECTED_SLUGS = ["s01-intro", "s02-agenda", "s03-order-path", "s04-order-line", "s05-summary"]
# the outline's scene targets (48 s), the agenda's two returns and the opening silence (5.6 s) come to about it, and
# the script's 55 s of narration with them is within 10%
DURATION_S = 58.0
FRAME_S = 1.0 / 30                                            # one frame of the finished video


def _run_pipeline_of_kind(kind: str,
                          duration_s: float,
                          output_name: str,
                          answers_file: Path) -> tuple[Path, dict, pipeline_fakes.PipelineChatModel, RunStore]:
    """A whole run of one output kind from scripted answers, into a fresh folder."""

    root = Path(tempfile.mkdtemp())
    output_file = root / output_name
    output_root = output_file.with_suffix("")
    output_root.mkdir()
    run_input_service.write_run_input(output_root, RunInputRequest(topic="How a coffee order flows", document=None,
                                                                   duration_s=duration_s, language="en",
                                                                   output_file=output_file, output_kind=kind))
    paths = RunPaths(repository=output_root, module=output_contract.INPUT_FILE, output_root_override=output_root)
    run_paths_service.ensure_run_paths(paths)
    store = RunStore.create(paths.run_state(RUN_ID), RunIdentity.for_run(RUN_ID, paths), budgets={"maxAttempts": 3},
                            models=[])
    model = pipeline_fakes.build_pipeline_model(answers_file)
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                     run_dir=paths.run_dir(RUN_ID), log=logging.getLogger("rehearsal"),
                     budget=AttemptBudget(1, 1, 1, 1), ignore=IgnoreList(), model=model)
    every_phase = graph_state.new_run_state(min(output_contract.PHASE_FILES), max(output_contract.PHASE_FILES))
    # the scripted video opens on a title card, a template the program keeps from workers unless a request names it
    blocked_list = config.settings.render.worker_blocked_templates
    config.settings.render.worker_blocked_templates = []
    try:
        with kokoro_voice.speak_english_with_kokoro():
            final = graph_assembly.build_graph(ctx).invoke(every_phase, {"recursion_limit": 500})
    finally:
        config.settings.render.worker_blocked_templates = blocked_list

    return output_root, final, model, store


def _run_pipeline() -> tuple[Path, dict, pipeline_fakes.PipelineChatModel, RunStore]:
    return _run_pipeline_of_kind(output_kind.VIDEO, DURATION_S, "coffee.mp4", pipeline_fakes.ANSWERS_FILE)


OUTPUT_ROOT, FINAL, MODEL, STORE = _run_pipeline()


def test_every_phase_completes_and_every_scene_is_written():
    harness.check("phases", all(status == "complete" for status in FINAL["phases"].values()), str(FINAL["phases"]))
    harness.check("written", sorted(FINAL["written"]) == EXPECTED_SLUGS, str(FINAL["written"]))
    harness.check("blocked", FINAL["blocked"] == [], str(FINAL["blocked"]))


def test_the_calls_are_one_outline_one_script_and_its_fact_check_one_plan_five_specs_two_repairs_six_reviews():
    kinds = [call["kind"] for call in MODEL.calls]
    counts = {kind: kinds.count(kind)
              for kind in ("outline", "script", "fact-check", "direct", "casting", "visualize", "enhance", "review",
                           "final-review")}
    harness.check("call counts", counts == {"outline": 1, "script": 1, "fact-check": 1, "direct": 1, "casting": 2,
                                            "visualize": 5, "enhance": 2, "review": 6, "final-review": 2}, str(counts))


def test_every_call_counts_in_the_run_totals_critics_and_reviewers_too():
    run_dir = RunPaths(repository=OUTPUT_ROOT, module=output_contract.INPUT_FILE,
                       output_root_override=OUTPUT_ROOT).run_dir(RUN_ID)
    run_dir_metrics = call_log_service.read_call_metrics(run_dir)
    harness.check("one cost line per model call", len(run_dir_metrics) == len(MODEL.calls),
                  f"{len(run_dir_metrics)} lines, {len(MODEL.calls)} calls")
    kinds = sorted(row.get("kind", "") for row in run_dir_metrics if row.get("kind"))
    harness.check("the critics' and reviewers' lines name their kind",
                  kinds == ["casting"] * 2 + ["fact-check"] + ["final-review"] * 2 + ["review"] * 6, str(kinds))


def test_the_final_critic_sees_every_cut_with_a_still_on_each_side():
    final = [call for call in MODEL.calls if call["kind"] == "final-review"][0]
    cut_count = final["human"].count("Cut ")
    harness.check("four cuts between five scenes, each named", cut_count == 4 and "from s01-intro to s02-agenda"
                  in final["human"], final["human"][:500])
    harness.check("and the video's last still, which no cut shows", "Last still of s05-summary" in final["human"],
                  final["human"][-400:])
    review = json.loads((OUTPUT_ROOT / output_contract.FINAL_REVIEW_FILE).read_text(encoding="utf-8"))
    harness.check("its last round's answer is written beside the report", review["summary"] == "every cut flows now",
                  str(review))


def test_a_major_issue_at_a_cut_sends_its_scene_back_once_with_the_critics_finding():
    repairs = [call for call in MODEL.calls if call["kind"] == "enhance" and call["slug"] == "s05-summary"]
    harness.check("one repair of the scene the critic named", len(repairs) == 1, str(len(repairs)))
    harness.check("the repair is told the cut's issue and its fix",
                  "CUT_ISSUE" in repairs[0]["human"] and "empty screen" in repairs[0]["human"]
                  and "the moment the scene starts" in repairs[0]["human"], repairs[0]["human"][-400:])
    harness.check("it comes after the final review", [call["kind"] for call in MODEL.calls].index("final-review")
                  < MODEL.calls.index(repairs[0]), "order")
    item = STORE.get_item("s05-summary")
    harness.check("the store says it was sent back and is still written",
                  item.get("sentBackByFinalReview") is True and item["status"] == "written", str(item))


def test_the_final_critic_judges_again_after_the_repairs_and_the_repair_hears_every_issue_of_its_scene_defect():
    # Defect: a final critic found 18 faults, 14 of them major, in eight scenes; the program sent back only the first
    # one, for one try, and never asked the critic again. The fix sends back every scene with a major fault, with all
    # of that scene's faults, and asks the critic again after the repairs, up to the rounds the constitution names.
    reviews = [call for call in MODEL.calls if call["kind"] == "final-review"]
    harness.check("a second final review after the repair, which finds nothing", len(reviews) == 2, str(len(reviews)))
    repair = [call for call in MODEL.calls if call["kind"] == "enhance" and call["slug"] == "s05-summary"][0]
    harness.check("the repair is told the scene's minor issue beside its major one",
                  "close to the bottom edge" in repair["human"], repair["human"][-600:])


def test_every_scene_with_a_major_issue_is_sent_back_with_all_its_issues_defect():
    # Defect: only the first major issue of the final review was acted on; a second scene's major fault was only
    # recorded. The fix groups the issues by scene and sends back every scene that has a major one.
    clips = [{"slug": "s01-intro", "isFallback": False}, {"slug": "s02-agenda", "isFallback": False},
             {"slug": "s03-order-path", "isFallback": True}]
    review = {"issues": [{"severity": "major", "scene_to_redo": "s01-intro", "detail": "a"},
                         {"severity": "minor", "scene_to_redo": "s01-intro", "detail": "b"},
                         {"severity": "major", "scene_to_redo": "s02-agenda", "detail": "c"},
                         {"severity": "minor", "scene_to_redo": "s02-agenda", "detail": "d"},
                         {"severity": "major", "scene_to_redo": "s03-order-path", "detail": "e"}]}
    found = finalize_run_node.find_scenes_to_repair(review, clips)
    details = {slug: [issue["detail"] for issue in issue_list] for slug, issue_list in found.items()}
    harness.check("both drawn scenes with a major issue, each with all its issues; the text card none",
                  details == {"s01-intro": ["a", "b"], "s02-agenda": ["c", "d"]}, str(details))
    only_minor = {"issues": [{"severity": "minor", "scene_to_redo": "s01-intro", "detail": "b"}]}
    harness.check("a scene with only minor issues stays", finalize_run_node.find_scenes_to_repair(only_minor, clips) == {},
                  "")


def test_a_minor_issue_or_a_text_card_sends_nothing_back():
    clips = [{"slug": "s01-intro", "isFallback": False}, {"slug": "s03-order-path", "isFallback": True}]
    minor = {"issues": [{"severity": "minor", "scene_to_redo": "s01-intro"}]}
    on_card = {"issues": [{"severity": "major", "scene_to_redo": "s03-order-path"}]}
    harness.check("a minor issue", finalize_run_node._find_major_issue(minor, clips) is None, "")
    harness.check("a major issue on a text card", finalize_run_node._find_major_issue(on_card, clips) is None, "")
    harness.check("no answer", finalize_run_node._find_major_issue(None, clips) is None, "")


def test_the_scene_designer_works_from_the_directors_template_cast_and_shots():
    first = [call for call in MODEL.calls if call["kind"] == "visualize" and call["slug"] == "s04-order-line"][0]
    harness.check("the template is the director's", "Template: log (the director's choice)" in first["human"],
                  first["human"][:400])
    harness.check("the cast is named with its id", 'C: "Cashier"' in first["human"], first["human"][:600])
    harness.check("each animation carries its shot, never the scriptwriter's cue",
                  "shot: the cashier adds a new order at the end" in first["human"] and "cue:" not in first["human"],
                  first["human"][:900])


def test_the_director_is_offered_no_icons_and_an_icon_a_plan_names_still_reaches_the_diagram():
    # the owner wants no icons: the director's request lists none, while a plan that names one is still drawn
    direct = [call for call in MODEL.calls if call["kind"] == "direct"][0]
    harness.check("the director's request lists no icons", "Icons" not in direct["human"], direct["human"][:600])
    timeline = json.loads((OUTPUT_ROOT / output_contract.SCENES_DIR_NAME / "s03-order-path" / "timeline.json")
                          .read_text(encoding="utf-8"))
    icons = {node["id"]: Path(node["icon"]).stem for node in timeline["data"]["nodes"] if node.get("icon")}
    if not icon_library_service.is_installed():
        return
    harness.check("each cast member's icon is on its diagram node, the recast one's new icon too",
                  icons == {"C": "cash-register", "R": "receipt", "B": "coffee"}, str(icons))
    row_scene = json.loads((OUTPUT_ROOT / output_contract.SCENES_DIR_NAME / "s04-order-line" / "timeline.json")
                           .read_text(encoding="utf-8"))
    actor_icons = {actor["id"]: Path(actor["icon"]).stem for actor in row_scene["data"]["actors"] if actor.get("icon")}
    harness.check("the writer and reader beside a row of cells carry their icons too",
                  actor_icons == {"C": "cash-register", "B": "coffee"}, str(actor_icons))


def test_the_casting_agent_sees_every_icon_and_its_recast_look_is_written_into_the_plan():
    if not icon_library_service.is_installed():
        harness.check("without the icon library no look is judged",
                      not (OUTPUT_ROOT / output_contract.CASTING_FILE).exists())
        return
    first, second = [call for call in MODEL.calls if call["kind"] == "casting"]
    harness.check("the first call names each icon with what it stands for",
                  "Look: `icon:ticket`" in first["human"] and "stands for \"where tickets wait\"" in first["human"],
                  first["human"][:600])
    harness.check("the second call shows only the recast member's new look, beside the look it replaces",
                  "Look: `icon:receipt`" in second["human"] and "It replaces `icon:ticket`" in second["human"]
                  and "icon:cash-register" not in second["human"], second["human"][:600])
    cast = {member["id"]: member for member in
            json.loads((OUTPUT_ROOT / output_contract.DIRECTION_FILE).read_text(encoding="utf-8"))["cast"]}
    harness.check("the plan holds the chosen looks", cast["R"]["look"] == "icon:receipt" and cast["R"]["icon"] == "receipt"
                  and cast["C"]["look"] == "icon:cash-register" and "look" not in cast["line"], str(cast))
    record = json.loads((OUTPUT_ROOT / output_contract.CASTING_FILE).read_text(encoding="utf-8"))
    rows = {row["id"]: row for row in record["members"]}
    harness.check("the record keeps both turns", rows["R"]["decision"] == "recast"
                  and rows["R"]["second"]["decision"] == "keep" and rows["R"]["final_look"] == "icon:receipt",
                  str(rows["R"]))


def test_the_reviewer_hears_the_narration_and_sees_the_planned_picture_never_a_cue():
    review = [call for call in MODEL.calls if call["kind"] == "review"][0]
    harness.check("the planned picture is labelled apart from the narration",
                  "Narration:" in review["human"] and "Planned picture:" in review["human"], review["human"][:400])
    harness.check("no cue is sent as if it were spoken", "Cue:" not in review["human"], review["human"][:400])


def test_the_rejected_scene_is_repaired_with_edits_to_its_last_spec_and_the_reason():
    repair = [call for call in MODEL.calls if call["kind"] == "enhance" and call["slug"] == "s03-order-path"][0]
    harness.check("retry note", "YOUR PREVIOUS ANSWER WAS REJECTED" in repair["human"], repair["human"][-300:])
    harness.check("names the unknown id", "EVENT_TARGET_UNKNOWN" in repair["human"] and "Waiter" in repair["human"],
                  repair["human"][-300:])
    harness.check("shows the refused spec's source with numbered lines", "  1 | flowchart LR" in repair["human"],
                  repair["human"][:1500])
    accepted = json.loads((OUTPUT_ROOT / output_contract.ITEMS_DIR_NAME / "s03-order-path.json").read_text(encoding="utf-8"))
    harness.check("the accepted spec is the refused one with animation 1 edited",
                  accepted["animations"][0]["events"][0]["targets"] == ["C"]
                  and accepted["diagram_source"] == pipeline_fakes.build_pipeline_model().answers["visuals"][
                      "s03-order-path"]["diagram_source"], str(accepted["animations"][0]))


def test_the_finished_video_passes_its_checks_and_matches_the_narration():
    video = config.settings.video
    report = final_video_validator.validate_final_video(RunPaths(OUTPUT_ROOT, "x", OUTPUT_ROOT), video.width,
                                                        video.height, video.fps, config.settings.output_kinds.gif_width)
    harness.check("final video valid", report.ok, report.render_summary())
    summary = json.loads((OUTPUT_ROOT / output_contract.SUMMARY_FILE).read_text(encoding="utf-8"))
    timing = json.loads((OUTPUT_ROOT / output_contract.TIMING_FILE).read_text(encoding="utf-8"))
    harness.check("no fallback scene", summary["fallbackScenes"] == [], str(summary["fallbackScenes"]))
    return_seconds = sum(scene["seconds"] for scene in summary["scenes"] if "agendaReturn" in scene)
    harness.check("length is the narration's and the agenda returns'",
                  abs(summary["totalSeconds"] - timing["totalSeconds"] - return_seconds) < 0.2,
                  f"{summary['totalSeconds']} vs {timing['totalSeconds']} + {return_seconds}")
    harness.check("subtitles cover every animation", summary["cueCount"] >= 10, str(summary["cueCount"]))


def _read_cue_starts(subtitle_file: Path) -> list[float]:
    """Give me the second each subtitle cue of an SRT file starts."""

    starts = []
    for hours, minutes, seconds, millis in re.findall(r"^(\d+):(\d+):(\d+),(\d+) -->", subtitle_file.read_text(encoding="utf-8"),
                                                      flags=re.MULTILINE):
        starts.append(int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000)

    return starts


def test_the_agenda_comes_back_before_each_later_stop_silent_and_adds_only_its_own_seconds():
    # The owner asked for an agenda after the intro that comes back as "you are here" at the start of each later part.
    # It is a silent insert between two scenes, so every scene keeps its narration and its timing.
    summary = json.loads((OUTPUT_ROOT / output_contract.SUMMARY_FILE).read_text(encoding="utf-8"))
    timing = json.loads((OUTPUT_ROOT / output_contract.TIMING_FILE).read_text(encoding="utf-8"))
    order = [scene["slug"] for scene in summary["scenes"]]
    harness.check("a return before the first scene of the second and of the third stop",
                  order == ["s01-intro", "s02-agenda", "s03-order-path", "s02-agenda-return-2", "s04-order-line",
                            "s02-agenda-return-3", "s05-summary"], str(order))
    returns = [scene for scene in summary["scenes"] if "agendaReturn" in scene]
    harness.check("each return lasts its own seconds",
                  [scene["agendaReturn"] for scene in returns] == [2, 3]
                  and all(abs(scene["seconds"] - agenda_return_service.RETURN_SECONDS) < FRAME_S for scene in returns),
                  str(returns))
    duration_dict = {scene["slug"]: scene["duration"] for scene in timing["scenes"]}
    scene_seconds = {scene["slug"]: scene["seconds"] for scene in summary["scenes"] if "agendaReturn" not in scene}
    harness.check("every scene is as long as its narration, within a frame",
                  all(abs(scene_seconds[slug] - duration_dict[slug]) <= FRAME_S for slug in duration_dict),
                  f"{scene_seconds} vs {duration_dict}")
    cue_starts = _read_cue_starts(OUTPUT_ROOT.with_suffix(".srt"))
    spoken_in_return = [start for start in cue_starts for scene in returns
                        if scene["start"] <= start < scene["start"] + scene["seconds"]]
    harness.check("no words are said or shown while a return plays", spoken_in_return == [], str(spoken_in_return))
    return_timeline = json.loads((OUTPUT_ROOT / "06_assembly" / agenda_return_service.RETURN_DIR_NAME / "stop-03"
                                  / "timeline.json").read_text(encoding="utf-8"))
    harness.check("a return draws the agenda scene's own route, at its stop",
                  return_timeline["data"]["look"] == "road_trip" and return_timeline["data"]["step"] == 3
                  and [stop["label"] for stop in return_timeline["data"]["stops"]]
                  == ["The order's path", "Waiting in line", "The whole trip"], str(return_timeline["data"]))


def test_the_directors_style_reaches_every_scene():
    direction = json.loads((OUTPUT_ROOT / output_contract.DIRECTION_FILE).read_text(encoding="utf-8"))
    styles = {slug: json.loads((OUTPUT_ROOT / output_contract.SCENES_DIR_NAME / slug / "timeline.json").read_text(encoding="utf-8"))
              .get("style") for slug in EXPECTED_SLUGS}
    harness.check("the plan keeps the director's style", direction.get("style") == "whiteboard", str(direction.get("style")))
    harness.check("every scene is drawn in it", set(styles.values()) == {"whiteboard"}, str(styles))


def test_no_scene_fell_back_to_a_text_card():
    cards = sorted(OUTPUT_ROOT.glob(f"{output_contract.SCENES_DIR_NAME}/*/card/video.mp4"))
    harness.check("no card clip on disk", cards == [], str(cards))


def test_a_scene_redone_with_a_reason_is_repaired_from_its_accepted_spec_defect():
    # Defect: `run --item <scene>` asked the designer for the scene from nothing: the redo knew neither the spec it
    # replaced nor why. Fix: with `--reason`, the accepted spec goes to the repairer with the reason as its finding.
    # Runs last: it redoes s04 in the finished rehearsal folder, with its own fake so the counts above stay true.
    paths = RunPaths(repository=OUTPUT_ROOT, module=output_contract.INPUT_FILE, output_root_override=OUTPUT_ROOT)
    model = pipeline_fakes.build_pipeline_model()
    store = RunStore.create(paths.run_state("redo"), RunIdentity.for_run("redo", paths), budgets={"maxAttempts": 3},
                            models=[])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                     run_dir=paths.run_dir("redo"), log=logging.getLogger("rehearsal"),
                     budget=AttemptBudget(1, 1, 1, 1), ignore=IgnoreList(), model=model,
                     selected_slugs=["s05-summary"], redo_reason="the last point should come first")
    work = output_contract.PHASE_NUMBERS["work"]
    graph_assembly.build_graph(ctx).invoke(graph_state.new_run_state(work, work), {"recursion_limit": 100})
    first = [call for call in model.calls if call["slug"] == "s05-summary"][0]
    harness.check("the redo is a repair, not a new design", first["kind"] == "enhance", first["kind"])
    harness.check("it carries the reason", "REDO_REQUEST" in first["human"]
                  and "the last point should come first" in first["human"], first["human"][-400:])


def _count_calls(model: pipeline_fakes.PipelineChatModel) -> dict[str, int]:
    kinds = [call["kind"] for call in model.calls]

    return {kind: kinds.count(kind) for kind in sorted(set(kinds))}


def test_an_image_run_goes_through_every_phase_and_ends_with_one_full_size_png():
    output_root, final, model, _store = _run_pipeline_of_kind(output_kind.IMAGE, 0.0, "coffee.png",
                                                              pipeline_fakes.IMAGE_ANSWERS_FILE)
    harness.check("image: every phase completes", all(status == "complete" for status in final["phases"].values()),
                  str(final["phases"]))
    harness.check("image: its one scene is written", final["written"] == ["s01-order-path"], str(final["written"]))
    harness.check("image: one call of each kind, and no final critic for a scene with no cut",
                  _count_calls(model) == {"casting": 1, "direct": 1, "fact-check": 1, "outline": 1, "review": 1,
                                          "script": 1, "visualize": 1}, str(_count_calls(model)))
    outline_call = next(call for call in model.calls if call["kind"] == "outline")
    harness.check("image: the planner is asked for one picture", outline_call["human"].startswith("Plan this picture."),
                  outline_call["human"][:200])
    timing = json.loads((output_root / output_contract.TIMING_FILE).read_text(encoding="utf-8"))
    harness.check("image: nothing is spoken", timing["voice"] == "none" and not (output_root / "03_audio").exists(),
                  str(timing)[:300])
    report = json.loads((output_root / output_contract.SUMMARY_FILE).read_text(encoding="utf-8"))
    picture = output_root.with_suffix(".png")
    harness.check("image: the report names the PNG, as the run input asked", report["kind"] == "image"
                  and report["image"] == str(picture) and picture.is_file(), str(report))
    video = config.settings.video
    checked = still_image_validator.validate_still_image(RunPaths(output_root, "x", output_root), video.width,
                                                         video.height)
    harness.check("image: the PNG is 1920 x 1080 and not blank", checked.ok, checked.render_summary())
    harness.check("image: no video is written for a picture", not output_root.with_suffix(".mp4").exists())


def test_a_silent_run_ends_with_an_mp4_with_no_sound_and_its_captions():
    output_root, final, model, _store = _run_pipeline_of_kind(output_kind.SILENT, DURATION_S, "coffee.mp4",
                                                              pipeline_fakes.ANSWERS_FILE)
    harness.check("silent: every phase completes", all(status == "complete" for status in final["phases"].values()),
                  str(final["phases"]))
    harness.check("silent: every scene is written", sorted(final["written"]) == EXPECTED_SLUGS, str(final["written"]))
    timing = json.loads((output_root / output_contract.TIMING_FILE).read_text(encoding="utf-8"))
    harness.check("silent: the animations are timed by reading, with no audio",
                  timing["timedBy"] == "reading time" and not (output_root / "03_audio").exists(), str(timing)[:300])
    final_call = next(call for call in model.calls if call["kind"] == "final-review")
    harness.check("silent: the final critic reads captions at the cuts",
                  "Caption before the cut" in final_call["human"] and "Heard" not in final_call["human"],
                  final_call["human"][:300])
    video = config.settings.video
    checked = final_video_validator.validate_final_video(RunPaths(output_root, "x", output_root), video.width,
                                                         video.height, video.fps, config.settings.output_kinds.gif_width)
    harness.check("silent: the finished MP4 passes its checks", checked.ok, checked.render_summary())
    report = json.loads((output_root / output_contract.SUMMARY_FILE).read_text(encoding="utf-8"))
    harness.check("silent: no sound track", report["kind"] == "silent" and report["media"]["audioStreams"] == [],
                  str(report["media"]))
    harness.check("silent: the subtitle file is written beside it",
                  output_root.with_suffix(".srt").read_text(encoding="utf-8").count("-->") >= 10)
