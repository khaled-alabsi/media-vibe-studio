"""The `game` set of sound effects: the arcade bleeps, with the level-up fanfare for a good result and the falling bit-drop
for a bad one. A run chooses it with `sound_set` in the director's answer, which the program writes into the plan the
video's assembly reads, and the Studio's menu lists it."""

from __future__ import annotations

import json
import typing

from support import harness

import config
from cases import test_direction_plan as direction_plan       # the director's plan the rehearsal answers hold, and a run folder to write it in
from graph.nodes.retry_loop import attempt_request_builder
from schemas import direction_record
from services import chain_dispatch_service
from services import music_bed_service
from services import phase_file_service
from services import sound_effect_service

SCENE_START = 10.0
FIRST_WORD = 0.4
CABINET_TIMELINE = {"template": "game_cabinet",
                    "animations": [{"index": 1, "start": FIRST_WORD, "end": 3.4}, {"index": 2, "start": 3.9, "end": 6.9}],
                    "data": {"name": "Game", "stamps": [{"id": "wow", "text": "words", "mood": "good"},
                                                         {"id": "hmm", "text": "words", "mood": "bad"}]},
                    "events": [{"animation": 1, "action": "show", "targets": [], "start": FIRST_WORD},
                               {"animation": 2, "action": "stamp", "targets": ["wow"], "start": 3.9}]}


def _write_plan_and_read_it_back(sound_set: str | None) -> dict:
    ctx = direction_plan._load_run_context()
    plan = direction_plan._plan()
    if sound_set is not None:
        plan["sound_set"] = sound_set
    chain_dispatch_service.RECORD_WRITERS["direct"](attempt_request_builder.build_standalone_request(ctx, "direct"), plan)

    return json.loads(phase_file_service.build_phase_file_path(ctx.paths, direction_plan.DIRECT).read_text(encoding="utf-8"))


def test_the_game_set_sounds_the_level_up_for_a_good_result_and_the_bit_drop_for_a_bad_one_and_the_arcade_bleeps_between():
    game = sound_effect_service.SOUND_SETS["game"]
    arcade = sound_effect_service.SOUND_SETS["arcade"]

    harness.check("a good result is the level-up fanfare", game["verdict"]["good"] == "arcade-level-up", str(game["verdict"]))
    harness.check("a bad result is the falling bit-drop", game["verdict"]["bad"] == "arcade-bit-drop", str(game["verdict"]))
    harness.check("a scene arrives with the arcade opening bleep", game["arrival"] == arcade["arrival"] == "arcade-open", str(game["arrival"]))
    harness.check("what moves sounds as the arcade set's bleeps", game["actions"] == arcade["actions"], str(game["actions"]))
    harness.check("the arcade set keeps its own power-up for a good result", arcade["verdict"]["good"] == "arcade-power-up", str(arcade["verdict"]))
    harness.check("the menu lists the game set with a title of its own",
                  any(entry["id"] == "game" and entry["title"] and entry["title"] != arcade["title"]
                      for entry in sound_effect_service.list_sound_sets()), str(sound_effect_service.list_sound_sets()))


def test_a_good_stamp_sounds_the_level_up_and_a_bad_stamp_the_bit_drop_in_the_game_set():
    good_timeline = {**CABINET_TIMELINE}
    bad_timeline = {**CABINET_TIMELINE, "events": [CABINET_TIMELINE["events"][0],
                                                   {"animation": 2, "action": "stamp", "targets": ["hmm"], "start": 3.9}]}

    def plan(timeline: dict, sound_set: str) -> list[str]:
        return [effect for _, effect in sorted(sound_effect_service.build_effect_plan(
            scene_list=[{"start": SCENE_START, "timeline": timeline}], sound_set=sound_set))]

    harness.check("a good stamp sounds the level-up", "arcade-level-up" in plan(good_timeline, "game"), str(plan(good_timeline, "game")))
    harness.check("a bad stamp sounds the bit-drop", "arcade-bit-drop" in plan(bad_timeline, "game"), str(plan(bad_timeline, "game")))
    harness.check("the arcade set's good stamp is still the power-up", "arcade-level-up" not in plan(good_timeline, "arcade"),
                  str(plan(good_timeline, "arcade")))


def test_every_effect_the_game_set_names_is_in_the_sound_library():
    index = {sound["id"]: sound for sound in json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
             if sound["kind"] == "effect"}
    game = sound_effect_service.SOUND_SETS["game"]
    named = {game["arrival"], *game["actions"].values(), *game["verdict"].values()}

    harness.check("each effect has its entry and its file", all(name in index and (music_bed_service.SOUND_DIR / index[name]["file"]).is_file()
                                                              for name in named), str(sorted(named)))


def test_the_director_may_choose_the_sound_set_and_only_one_the_program_has():
    choices = set(typing.get_args(direction_record.DirectionRecord.model_fields["sound_set"].annotation)) - {""}
    schema = json.loads((config.PLAYBOOK_ROOT / "schemas" / "direction.schema.json").read_text(encoding="utf-8"))

    harness.check("the answer accepts `game` and leaves the set out by default",
                  direction_record.DirectionRecord(sound_set="game", cast=[], scenes=[]).sound_set == "game"
                  and direction_record.DirectionRecord(cast=[], scenes=[]).sound_set == "", "")
    harness.check("the answer's choices are exactly the sets the program has (a new set is offered with no second list)",
                  choices == set(sound_effect_service.SOUND_SETS), f"{sorted(choices)} against {sorted(sound_effect_service.SOUND_SETS)}")
    harness.check("the answer schema on disk lists game", "game" in schema["properties"]["sound_set"]["enum"],
                  str(schema["properties"].get("sound_set")))
    try:
        direction_record.DirectionRecord(sound_set="chime", cast=[], scenes=[])
    except ValueError:
        refused = True
    else:
        refused = False
    harness.check("a set the program does not have is refused", refused)
    direct_text = (config.PLAYBOOK_ROOT / "agent-context" / "instructions" / "direct.md").read_text(encoding="utf-8")
    harness.check("the director is told the sets and when `game` fits", "`sound_set`" in direct_text and "`game`" in direct_text
                  and "level-up" in direct_text, "direct.md")


def test_the_sound_set_the_director_chose_is_written_into_the_plan_the_assembly_reads():
    chosen = _write_plan_and_read_it_back(sound_set="game")
    unchosen = _write_plan_and_read_it_back(sound_set="")
    untouched = _write_plan_and_read_it_back(sound_set=None)

    harness.check("a chosen set is written as soundSet", chosen.get("soundSet") == "game", str(chosen.get("soundSet")))
    harness.check("an empty choice writes no soundSet, so the standard set stays", "soundSet" not in unchosen, str(unchosen.get("soundSet")))
    harness.check("an answer without the choice writes none either", "soundSet" not in untouched, str(untouched.get("soundSet")))
    harness.check("the written plan's choice makes the assembly's own plan sound the level-up",
                  "arcade-level-up" in [effect for _, effect in sound_effect_service.build_effect_plan(
                      scene_list=[{"start": SCENE_START, "timeline": CABINET_TIMELINE}], sound_set=chosen["soundSet"])])
