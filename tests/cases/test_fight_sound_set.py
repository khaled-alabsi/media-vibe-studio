"""The `fight` set of sound effects, for a model benchmark told as a title fight: a ring bell opens each scene, a cymbal crash
sounds a round won and a slam a round lost, with the arcade bleeps between. Its sounds are the announcer library's, so the effect
loader must find a sound of that kind too; a result badge of a `versus` scene sounds the tone it shows."""

from __future__ import annotations

import json

import numpy as np

from support import harness

from schemas import direction_record
from services import music_bed_service
from services import sound_effect_service

SCENE_START = 10.0
FIRST_WORD = 0.4
VERSUS_TIMELINE = {"template": "versus",
                   "animations": [{"index": 1, "start": FIRST_WORD, "end": 3.4}, {"index": 2, "start": 3.9, "end": 6.9}],
                   "data": {"sides": [{"id": "haiku", "name": "Claude Haiku", "result_kind": "good"},
                                      {"id": "qwen", "name": "Qwen", "result_kind": "bad"}]},
                   "events": [{"animation": 1, "action": "show", "targets": [], "start": FIRST_WORD},
                              {"animation": 2, "action": "result", "targets": [], "start": 3.9}]}


def _plan_effects(timeline: dict,
                  sound_set: str) -> list[str]:
    return [effect for _, effect in sorted(sound_effect_service.build_effect_plan(
        scene_list=[{"start": SCENE_START, "timeline": timeline}], sound_set=sound_set))]


def test_the_fight_set_opens_a_scene_with_the_ring_bell_and_sounds_a_cymbal_for_a_won_round_and_a_slam_for_a_lost_one():
    fight = sound_effect_service.SOUND_SETS["fight"]
    arcade = sound_effect_service.SOUND_SETS["arcade"]

    harness.check("a scene arrives with the ring bell", fight["arrival"] == "announcer-ring-bell-one", str(fight["arrival"]))
    harness.check("a won round sounds a cymbal crash", fight["verdict"]["good"] == "announcer-cymbal-crash", str(fight["verdict"]))
    harness.check("a lost round sounds a slam", fight["verdict"]["bad"] == "announcer-slam", str(fight["verdict"]))
    harness.check("what moves sounds as the arcade set's bleeps", fight["actions"] == arcade["actions"], str(fight["actions"]))
    harness.check("the menu lists the fight set with a title of its own",
                  any(entry["id"] == "fight" and entry["title"] and entry["title"] != arcade["title"]
                      for entry in sound_effect_service.list_sound_sets()), str(sound_effect_service.list_sound_sets()))


def test_every_sound_the_fight_set_names_is_in_the_sound_library_with_its_file():
    index = {sound["id"]: sound for sound in json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]}
    fight = sound_effect_service.SOUND_SETS["fight"]
    named = {fight["arrival"], *fight["actions"].values(), *fight["verdict"].values()}

    harness.check("each sound has its entry and its file", all(name in index and (music_bed_service.SOUND_DIR / index[name]["file"]).is_file()
                                                              for name in named), str(sorted(named)))


def test_a_round_the_versus_scene_shows_won_sounds_the_cymbal_and_one_it_shows_lost_the_slam_in_the_fight_set():
    plan = _plan_effects(timeline=VERSUS_TIMELINE, sound_set="fight")
    arcade_plan = _plan_effects(timeline=VERSUS_TIMELINE, sound_set="arcade")

    harness.check("the scene opens with the ring bell", plan[0] == "announcer-ring-bell-one", str(plan))
    harness.check("the good side's badge sounds the cymbal crash", "announcer-cymbal-crash" in plan, str(plan))
    harness.check("the bad side's badge sounds the slam, after the cymbal", plan.index("announcer-slam") > plan.index("announcer-cymbal-crash"), str(plan))
    harness.check("the arcade set sounds both badges as its own power-up and bit-drop",
                  "arcade-power-up" in arcade_plan and "arcade-bit-drop" in arcade_plan, str(arcade_plan))


def test_a_lineup_result_still_sounds_its_tones_after_versus_was_added():
    lineup = {"template": "lineup", "animations": [{"index": 1, "start": FIRST_WORD, "end": 3.0}, {"index": 2, "start": 3.5, "end": 6.0}],
              "data": {"sides": [{"id": "a", "result_kind": "good"}, {"id": "b", "result_kind": "good"}]},
              "events": [{"animation": 2, "action": "result", "targets": [], "start": 3.5}]}

    plan = _plan_effects(timeline=lineup, sound_set="fight")

    harness.check("two good sides sound one cymbal crash", plan.count("announcer-cymbal-crash") == 1, str(plan))


def test_the_director_may_choose_the_fight_set_and_the_answer_accepts_exactly_the_sets_the_program_has():
    choices = set(direction_record.SoundSet.__args__) - {""}

    harness.check("the answer accepts `fight`", direction_record.DirectionRecord(sound_set="fight", cast=[], scenes=[]).sound_set == "fight", "")
    harness.check("the answer's choices are the program's sets", choices == set(sound_effect_service.SOUND_SETS), str(sorted(choices)))


def test_the_effect_loader_finds_a_sound_of_the_announcer_kind_and_lays_the_ring_bell_at_its_time():
    rate = 24000
    narration = (0.3 * np.sin(2 * np.pi * 200 * np.arange(rate * 4) / rate)).astype(np.float32)

    mixed = sound_effect_service.add_effects(narration=narration, rate=rate, planned=[(2.0, "announcer-ring-bell-one")])

    harness.check("the bell is added after the time it was planned for", float(np.max(np.abs(mixed[:rate * 2] - narration[:rate * 2]))) < 1e-6
                  and float(np.max(np.abs(mixed[rate * 2:] - narration[rate * 2:]))) > 0.001, "")
