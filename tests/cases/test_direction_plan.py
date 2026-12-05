"""The director's plan: the cast every scene draws, each scene's template and one shot per animation, and the checks that
judge it against the outline and the script before any scene is drawn."""

import copy
import json
import logging
import tempfile
import typing
from pathlib import Path

from support import fixtures as fx
from support import harness
from support import pipeline_fakes

from agent_client.attempt_budget import AttemptBudget
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from schemas import direction_record
from services import chain_dispatch_service
from services import phase_file_service
from services import run_input_service
from services import template_data_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from utils import mermaid_parse_utils
from validators import direction_validator

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
ALLOWED = ["title", "agenda", "bullets", "diagram", "sequence", "log", "equation", "plot"]   # all but `custom`
DIAGRAM_SCENE = 2                                             # the rehearsal plan's diagram scene, after the agenda
BULLETS_SCENE = 4                                             # its summary, a bullets scene
DIRECT = output_contract.PHASE_NUMBERS["direct"]


def _load_run_context() -> RunContext:
    """A run folder holding the coffee story's outline and script, written by the program's own record writers."""

    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    identity = RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                           output_root=str(paths.output_root))
    store = RunStore.create(tmp / "run.json", identity, budgets={"maxAttempts": 2}, models=[])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=tmp,
                     log=logging.getLogger("test"), budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList())
    request = RunInputRequest(topic="How a coffee order flows", document=None, duration_s=40.0, language="en",
                              output_file=paths.output_root / "video.mp4")
    run_input_service.write_run_input(paths.output_root, request)
    for kind in ("outline", "script"):
        chain_dispatch_service.RECORD_WRITERS[kind](attempt_request_builder.build_standalone_request(ctx, kind),
                                                    ANSWERS[kind])

    return ctx


def _judge(direction: dict) -> set[str]:
    """Write a plan into a fresh run folder and give me the codes its check reports."""

    ctx = _load_run_context()
    phase_file_service.write_phase_file(ctx.paths, DIRECT, {"schemaVersion": 1, **direction})

    return harness.codes(direction_validator.validate_direction_file(ctx.paths, ALLOWED))


def _plan() -> dict:
    return copy.deepcopy(ANSWERS["direction"])


def test_the_director_is_told_the_characters_and_who_says_each_line():
    # Defect: the director never saw the script's characters, so a talking character was cast as a bare head in one
    # scene and a stick figure in another. Fix: the request names them and marks each line a character says.
    from prompts import direction_messages
    ctx = _load_run_context()
    outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))
    first = outline["items"][0]["slug"]
    timing = {"scenes": [{"slug": item["slug"], "animations": [
        {"index": 1, "seconds": 2.0, "text": "Hello there.", "cue": "a cafe", "speaker": "narrator"},
        {"index": 2, "seconds": 2.0, "text": "Where is my coffee?", "cue": "Ayse waves", "speaker": "ayse"}]}
        for item in outline["items"]]}
    inputs = {"outline": outline, "timing": timing, "allowed": ALLOWED, "output_kind": "video",
              "characters": [{"id": "ayse", "name": "Ayşe", "voice": "female"}]}
    request = attempt_request_builder.build_standalone_request(ctx, "direct", inputs=inputs)
    text = direction_messages.build_direction_messages(request)[1].content
    harness.check("the characters are listed", "ayse (Ayşe, female)" in text, text[:600])
    harness.check("a character's line names its speaker, the narrator's does not",
                  "animation 2 (2.0 s), said by ayse:" in text and "animation 1 (2.0 s): " in text, first)


def test_the_rehearsal_plan_passes_every_check():
    harness.check("a plan that follows the outline and the script passes", _judge(_plan()) == set(), str(_judge(_plan())))


def test_the_director_picks_a_music_track_from_the_library_or_none():
    harness.check("a library track passes", _judge({**_plan(), "music": "lofi-ukulele-loop"}) == set())
    harness.check("no music passes", _judge({**_plan(), "music": ""}) == set())
    harness.check("a track the library lacks is refused", _judge({**_plan(), "music": "loud-rock"}) == {"DIRECTION_MUSIC"})


def test_a_missing_plan_is_refused_by_name():
    ctx = _load_run_context()
    report = direction_validator.validate_direction_file(ctx.paths, ALLOWED)
    harness.check("no plan on disk is C_MISSING", harness.codes(report) == {"C_MISSING"}, str(harness.codes(report)))


def test_the_plan_lists_the_outline_scenes_in_order():
    plan = _plan()
    plan["scenes"].reverse()
    harness.check("scenes out of order are refused", "DIRECTION_SCENES" in _judge(plan))


def test_every_cast_id_is_its_own_usable_id():
    duplicate, spaced, underscored = _plan(), _plan(), _plan()
    duplicate["cast"].append(dict(duplicate["cast"][0]))
    spaced["cast"][0]["id"] = "ticket rail"
    underscored["cast"].append({**underscored["cast"][0], "id": "ticket_rail_2"})
    harness.check("a cast id used twice is refused", "DIRECTION_CAST_ID" in _judge(duplicate))
    harness.check("a cast id with a space is refused", "DIRECTION_CAST_ID" in _judge(spaced))
    harness.check("an id of letters, digits and `_` passes", "DIRECTION_CAST_ID" not in _judge(underscored))


def test_a_cast_label_fits_one_diagram_label_line():
    too_long, at_limit = _plan(), _plan()
    too_long["cast"][0]["label"] = "x" * (template_data_service.MAX_LABEL_CHARS + 1)
    at_limit["cast"][0]["label"] = "x" * template_data_service.MAX_LABEL_CHARS
    harness.check("a label one character over the diagram limit is refused", "DIRECTION_CAST_LABEL" in _judge(too_long))
    harness.check("a label at the limit passes", "DIRECTION_CAST_LABEL" not in _judge(at_limit))


def test_a_scene_template_is_one_the_run_allows():
    plan = _plan()
    plan["scenes"][DIAGRAM_SCENE]["template"] = "custom"
    harness.check("a template the run does not allow is refused", "DIRECTION_TEMPLATE" in _judge(plan))


def test_the_agenda_scene_and_only_it_is_drawn_as_an_agenda():
    moved, borrowed = _plan(), _plan()
    moved["scenes"][1]["template"] = "title"
    borrowed["scenes"][DIAGRAM_SCENE]["template"] = "agenda"
    harness.check("the agenda scene drawn as a title is refused", "DIRECTION_TEMPLATE" in _judge(moved))
    harness.check("a body scene drawn as an agenda is refused", "DIRECTION_TEMPLATE" in _judge(borrowed))


def test_every_animation_of_the_script_gets_one_shot():
    plan = _plan()
    plan["scenes"][DIAGRAM_SCENE]["shots"].pop()
    harness.check("a scene missing its last animation's shot is refused", "DIRECTION_SHOTS" in _judge(plan))


def test_a_term_is_marked_only_the_first_time_it_is_used_defect():
    # Defect: the voice said the same term deeper, louder and with an echo every time an animation marked it. Fix: the writer
    # keeps the mark of a term's first use in the video and empties every later one.
    scenes = [{"id": "s01", "animations": [{"text": "A worker does one job.", "term": "worker", "cue": "a"}]},
              {"id": "s02", "animations": [{"text": "The worker writes.", "term": "Worker", "cue": "b"},
                                      {"text": "Then a check runs.", "term": "check", "cue": "c"}]},
              {"id": "s03", "animations": [{"text": "Each check reads files.", "term": "check", "cue": "d"}]}]
    cleaned = chain_dispatch_service.clear_unspoken_terms(scenes)
    marks = [[animation["term"] for animation in scene["animations"]] for scene in cleaned]
    harness.check("only the first use of each term stays marked", marks == [["worker"], ["", "check"], [""]], str(marks))


def test_a_stop_label_over_the_limit_is_cut_at_a_word_before_the_check_defect():
    # Defect: the planner wrote "Final Assembly & Safety Nets" (28 characters) for a stop twice, and whole outlines were
    # refused for it. Fix: the writer cuts a label to 24 characters at a word boundary.
    agenda = {"stops": [{"label": "Final Assembly & Safety Nets", "scenes": ["s03"]}, {"label": "Short one", "scenes": ["s04"]},
                        {"label": "Supercalifragilisticexpialidocious", "scenes": ["s05"]}]}
    cut = chain_dispatch_service.shorten_stop_labels(agenda, 24)
    labels = [stop["label"] for stop in cut["stops"]]
    joined = chain_dispatch_service.shorten_stop_labels({"stops": [{"label": "Voice, Direction and Casting",
                                                                    "scenes": ["s05"]}]}, 24)
    harness.check("a cut never leaves a joining word at the end", joined["stops"][0]["label"] == "Voice, Direction",
                  str(joined))
    harness.check("long labels are cut, short ones stay, scenes stay",
                  labels == ["Final Assembly & Safety", "Short one", "Supercalifragilisticexpial"[:24]]
                  and cut["stops"][0]["scenes"] == ["s03"], str(labels))


def test_a_term_the_animation_never_says_is_cleared_before_the_check_defect():
    # Defect: the scriptwriter marked the term 'timing' in an animation that said "the animation's length", and whole scripts were
    # refused for it (rounds 12 and 13). Fix: the writer empties a term its animation's text never says.
    scenes = [{"id": "s01", "animations": [{"text": "The voice gives every animation its length.", "term": "timing", "cue": "a"},
                                      {"text": "An animation has a length.", "term": "length", "cue": "b"},
                                      {"text": "No term here.", "term": "", "cue": "c"}]}]
    cleaned = chain_dispatch_service.clear_unspoken_terms(scenes)
    harness.check("the unspoken term is emptied, the spoken one and the empty one stay",
                  [animation["term"] for animation in cleaned[0]["animations"]] == ["", "length", ""], str(cleaned))


def test_a_cast_id_with_a_hyphen_is_cleaned_before_the_check_defect():
    # Defect: the director wrote `d2v-system` and `worker-icon` for 22 cast ids (the scene ids it sees are kebab-case)
    # and the whole plan was refused. Fix: the writer turns a hyphen into `_` in the cast and in every shot.
    cast = [{"id": "d2v-system", "label": "D2V"}, {"id": "worker icon", "label": "Worker"}, {"id": "cook", "label": "C"}]
    scenes = [{"template": "diagram", "shots": [{"animation": 1, "on_screen": ["d2v-system", "cook"]}]}]
    new_cast, new_scenes = chain_dispatch_service.clean_cast_ids(cast, scenes)
    harness.check("ids and shots follow", [member["id"] for member in new_cast] == ["d2v_system", "worker_icon", "cook"]
                  and new_scenes[0]["shots"][0]["on_screen"] == ["d2v_system", "cook"], str(new_cast) + str(new_scenes))
    clash = [{"id": "a-b", "label": "x"}, {"id": "a_b", "label": "y"}]
    harness.check("two ids that would become one stay as written", chain_dispatch_service.clean_cast_ids(clash, [])[0] == clash)


def test_a_shot_puts_only_cast_members_on_screen_and_only_where_the_template_draws_them():
    unknown, in_bullets = _plan(), _plan()
    unknown["scenes"][DIAGRAM_SCENE]["shots"][0]["on_screen"].append("waiter")
    in_bullets["scenes"][BULLETS_SCENE]["shots"][0]["on_screen"] = [in_bullets["cast"][0]["id"]]
    harness.check("an id the cast does not hold is refused", "DIRECTION_SHOT_CAST" in _judge(unknown))
    harness.check("a cast member on screen in a bullets scene is refused", "DIRECTION_SHOT_CAST" in _judge(in_bullets))


def test_a_scene_puts_no_more_cast_on_screen_than_its_template_holds():
    plan = _plan()
    extra = [{"id": f"party{number}", "label": f"Party {number}", "style": "muted", "shape": "box",
              "stands_for": "a party"} for number in range(template_data_service.MAX_PARTICIPANTS + 1)]
    plan["cast"].extend(extra)
    plan["scenes"][DIAGRAM_SCENE]["template"] = "sequence"
    plan["scenes"][DIAGRAM_SCENE]["shots"][-1]["on_screen"] = [member["id"] for member in extra]
    harness.check("a sequence scene with one participant too many is refused", "DIRECTION_SCENE_CAST" in _judge(plan))


def test_cast_members_a_director_lists_in_a_scene_that_draws_none_are_cleared_by_the_program_defect():
    # Defect: round 12's director listed cast members on screen in six `motion` scenes, which draw no cast; its plan was
    # refused 20 times in one attempt, and the compile step would refuse the same names later as a part the spec never
    # draws. Fix: the program empties `on_screen` in a scene whose template draws no cast, and says nothing; the shot's
    # action still says what appears.
    plan = _plan()
    scene = plan["scenes"][DIAGRAM_SCENE]
    scene["template"] = "motion"
    scene["shots"][0]["on_screen"] = [plan["cast"][0]["id"]]
    ctx = _load_run_context()
    request = attempt_request_builder.build_standalone_request(ctx, "direct")
    chain_dispatch_service.RECORD_WRITERS["direct"](request, plan)
    written = json.loads(phase_file_service.build_phase_file_path(ctx.paths, DIRECT).read_text(encoding="utf-8"))
    harness.check("a motion scene's shots show no cast on disk",
                  all(shot["on_screen"] == [] for shot in written["scenes"][DIAGRAM_SCENE]["shots"]))
    harness.check("the plan the program wrote passes its check",
                  "DIRECTION_SHOT_CAST" not in harness.codes(direction_validator.validate_direction_file(ctx.paths,
                                                                                                         ALLOWED)))
    other = _load_run_context()
    chain_dispatch_service.RECORD_WRITERS["direct"](attempt_request_builder.build_standalone_request(other, "direct"),
                                                    _plan())
    kept = json.loads(phase_file_service.build_phase_file_path(other.paths, DIRECT).read_text(encoding="utf-8"))
    harness.check("a diagram scene keeps its cast on screen",
                  any(shot["on_screen"] for scene in kept["scenes"] if scene["template"] == "diagram"
                      for shot in scene["shots"]))


def test_the_screen_filter_the_director_chose_for_the_whole_video_is_written_into_the_plan_defect():
    # Defect: the director answered `screen_filter: "old_screen"` for the whole video, and the plan the program wrote
    # held no filter, so no scene was drawn on the old tube television (only a scene's own choice survived). Fix: a
    # non-empty `screen_filter` of the answer is written into the plan beside the look and the music.
    chosen, unchosen = _plan(), _plan()
    chosen["screen_filter"] = "old_screen"
    unchosen["screen_filter"] = ""
    for name, plan in (("chosen", chosen), ("unchosen", unchosen)):
        ctx = _load_run_context()
        chain_dispatch_service.RECORD_WRITERS["direct"](attempt_request_builder.build_standalone_request(ctx, "direct"), plan)
        written = json.loads(phase_file_service.build_phase_file_path(ctx.paths, DIRECT).read_text(encoding="utf-8"))
        if name == "chosen":
            harness.check("a filter the director chose is in the plan the scenes read", written.get("screen_filter") == "old_screen",
                          str(sorted(written)))
        else:
            harness.check("an empty choice writes no filter", "screen_filter" not in written, str(sorted(written)))


def test_a_shot_action_of_any_length_passes_and_an_empty_one_is_refused_defect():
    # Defect: the director's plan was refused for a shot's action of 16 words, though a longer description of what
    # changes breaks nothing. Fix: only an action with no words is refused.
    wordy, empty = _plan(), _plan()
    wordy["scenes"][DIAGRAM_SCENE]["shots"][0]["action"] = " ".join(["word"] * 40)
    empty["scenes"][DIAGRAM_SCENE]["shots"][0]["action"] = " "
    harness.check("an action of forty words passes", "DIRECTION_ACTION" not in _judge(wordy))
    harness.check("an empty action is refused", "DIRECTION_ACTION" in _judge(empty))


def test_the_cast_shapes_are_the_shapes_the_diagram_parser_draws():
    parser_shapes = {shape for _opener, _closer, shape in mermaid_parse_utils.SHAPE_BRACKETS}
    schema_shapes = set(typing.get_args(direction_record.CastShape))
    harness.check("every cast shape is one the parser draws, and every parser shape can be cast",
                  schema_shapes == parser_shapes, f"schema {sorted(schema_shapes)}, parser {sorted(parser_shapes)}")
