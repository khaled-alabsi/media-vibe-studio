"""The sound effects a video hears on a scene's arrival and on a verdict: the arrival effect is laid just before the first
word so it is heard and not hidden under it, and a verdict (a lineup's `result`, a game cabinet's `stamp`) sounds bright
when it is good and low when it is bad, in every set of sound effects. The timelines below have the shape the Studio's
scene compile gives (events with `targets` and a `start`, `data` with its sides and stamps)."""

from __future__ import annotations

from support import harness

from services import sound_effect_service

SCENE_START = 10.0
FIRST_WORD = 0.4                                              # the second of the scene its first word is heard at
LEAD = 0.15                                                   # seconds an effect starts before the word or the verdict it marks
VERDICT_GAP = 0.6                                             # seconds between a bright and a low verdict sound of one result


def _animations(first_word: float = FIRST_WORD) -> list[dict]:
    return [{"index": 1, "start": first_word, "end": first_word + 3.0},
            {"index": 2, "start": first_word + 3.5, "end": first_word + 6.5},
            {"index": 3, "start": first_word + 7.0, "end": first_word + 10.0}]


def _lineup(result_kind_list: list, result_targets: list[str], first_word: float = FIRST_WORD) -> dict:
    """A lineup the way the compile gives it: a `result` event in animation 3 and the sides' own `result_kind`s (None
    leaves the key out, as a side that never chose one is stored)."""

    side_list = []
    for number, kind in enumerate(result_kind_list, start=1):
        side = {"id": f"side{number}", "name": f"Side {number}", "result": "words"}
        if kind is not None:
            side["result_kind"] = kind
        side_list.append(side)
    return {"template": "lineup", "animations": _animations(first_word), "data": {"sides": side_list, "layout": "row"},
            "events": [{"animation": 1, "action": "show", "targets": [], "start": first_word},
                       {"animation": 3, "action": "result", "targets": result_targets, "start": first_word + 7.0}]}


def _cabinet(stamp_list: list[tuple[str, str]], stamped: list[str]) -> dict:
    return {"template": "game_cabinet", "animations": _animations(),
            "data": {"name": "Game", "stamps": [{"id": stamp_id, "text": "words", "mood": mood} for stamp_id, mood in stamp_list]},
            "events": [{"animation": 1, "action": "show", "targets": [], "start": FIRST_WORD},
                       {"animation": 3, "action": "stamp", "targets": stamped, "start": FIRST_WORD + 7.0}]}


def _plan(timeline: dict, sound_set: str = "arcade") -> list[tuple[float, str]]:
    return sorted((round(time, 3), effect) for time, effect in
                  sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": timeline}],
                                                         sound_set=sound_set))


def test_a_scene_arrival_effect_starts_just_before_the_first_word_so_it_is_not_hidden_under_it_defect():
    # Defect: the arrival bleep was laid at the second the first word starts, 0.1 s long and 18 dB under the voice, so
    # the voice covered it and a video in the arcade set sounded as if it had no effects. The fix lays it LEAD seconds
    # before the first word, and never before the scene's own start.
    planned = _plan(_lineup(["good", "good"], ["side1"]))
    harness.check("the arrival bleep starts 0.15 s before the first word", planned[0] ==
                  (round(SCENE_START + FIRST_WORD - LEAD, 3), "arcade-open"), str(planned))
    early_word = _plan(_lineup(["good", "good"], ["side1"], first_word=0.05))
    harness.check("a word heard before the lead is over does not move the bleep before the scene starts",
                  early_word[0] == (SCENE_START, "arcade-open"), str(early_word))
    standard = _plan(_lineup(["good", "good"], ["side1"]), sound_set="standard")
    harness.check("a scene of the standard set arrives with no sound, and its good result still chimes",
                  [effect for _, effect in standard] == ["confirm-chime"], str(standard))


def test_a_good_lineup_result_sounds_bright_and_a_bad_one_low_in_the_arcade_set_defect():
    # Defect: a lineup's `result` made no sound at all, whatever the result was. The fix gives a good result the
    # set's bright effect and a bad one its low effect, at the second the result starts.
    verdict_time = round(SCENE_START + FIRST_WORD + 7.0 - LEAD, 3)
    good = _plan(_lineup(["good", "bad"], ["side1"]))
    harness.check("a good side's result sounds the power-up", (verdict_time, "arcade-power-up") in good, str(good))
    bad = _plan(_lineup(["good", "bad"], ["side2"]))
    harness.check("a bad side's result sounds the drop", (verdict_time, "arcade-bit-drop") in bad, str(bad))
    harness.check("a bad side's result does not sound the power-up", all(effect != "arcade-power-up" for _, effect in bad),
                  str(bad))
    unset = _plan(_lineup([None, None], ["side1"]))
    harness.check("a side that never chose a result kind counts as good, as its form says",
                  (verdict_time, "arcade-power-up") in unset, str(unset))
    nobody = _plan(_lineup(["good", "good"], ["nobody"]))
    harness.check("a result naming no side of the scene makes no verdict sound",
                  all(effect not in ("arcade-power-up", "arcade-bit-drop") for _, effect in nobody), str(nobody))


def test_a_result_with_no_target_covers_every_side_and_sounds_once_per_tone_defect():
    # Defect: see above. A `result` with no target lights every side; one bright and one low sound are enough for good
    # and bad sides together, and the low one follows the bright one by the gap between two verdicts.
    verdict_time = round(SCENE_START + FIRST_WORD + 7.0 - LEAD, 3)
    mixed = _plan(_lineup(["good", "bad", "bad"], []))
    verdict_list = [(time, effect) for time, effect in mixed if effect in ("arcade-power-up", "arcade-bit-drop")]
    harness.check("good and bad sides together sound the bright effect, then the low one a gap later", verdict_list ==
                  [(verdict_time, "arcade-power-up"),
                   (round(verdict_time + VERDICT_GAP, 3), "arcade-bit-drop")], str(verdict_list))
    all_bad = _plan(_lineup(["bad", "bad"], []))
    harness.check("two bad sides sound the low effect once", [effect for _, effect in all_bad].count("arcade-bit-drop") == 1,
                  str(all_bad))


def test_a_game_cabinet_stamp_sounds_bright_when_its_mood_is_good_and_low_when_bad_defect():
    # Defect: a game cabinet's verdict stamp landed in silence. The fix sounds the stamp's own mood: bright for good, low
    # for bad, at the second the stamp lands.
    verdict_time = round(SCENE_START + FIRST_WORD + 7.0 - LEAD, 3)
    stamp_list = [("wow", "good"), ("hmm", "bad")]
    good = _plan(_cabinet(stamp_list, ["wow"]))
    harness.check("a good stamp sounds the power-up", (verdict_time, "arcade-power-up") in good, str(good))
    bad = _plan(_cabinet(stamp_list, ["hmm"]))
    harness.check("a bad stamp sounds the drop", (verdict_time, "arcade-bit-drop") in bad, str(bad))
    text_card = {"template": "text_card", "animations": _animations(), "data": {"mode": "myth_fact"},
                 "events": [{"animation": 3, "action": "stamp", "targets": [], "start": FIRST_WORD + 7.0}]}
    harness.check("a stamp of a template with no verdict moods (a myth card's MYTH stamp) stays quiet",
                  all(effect not in ("arcade-power-up", "arcade-bit-drop") for _, effect in _plan(text_card)),
                  str(_plan(text_card)))


def test_the_standard_set_has_a_bright_and_a_low_verdict_effect_and_every_verdict_effect_is_a_library_file_defect():
    # Defect: the sets had no verdict effects. The fix gives each set a bright and a low one that exist in the library.
    verdict_time = round(SCENE_START + FIRST_WORD + 7.0 - LEAD, 3)
    good = _plan(_cabinet([("wow", "good")], ["wow"]), sound_set="standard")
    bad = _plan(_cabinet([("hmm", "bad")], ["hmm"]), sound_set="standard")
    harness.check("the standard set sounds its chime for a good stamp", (verdict_time, "confirm-chime") in good, str(good))
    harness.check("the standard set sounds its thud for a bad stamp", (verdict_time, "impact-soft") in bad, str(bad))
    missing_list = [effect for sound_set in sound_effect_service.SOUND_SETS.values() for effect in sound_set["verdict"].values()
                    if effect != sound_effect_service.NO_EFFECT and not sound_effect_service._find_effect_file(effect).is_file()]
    harness.check("every verdict effect of every set is a file of the sound library", not missing_list, str(missing_list))
    harness.check("every set names a good and a bad verdict effect",
                  all(set(sound_set["verdict"]) == {"good", "bad"} for sound_set in sound_effect_service.SOUND_SETS.values()))


def test_verdict_effects_do_not_use_up_the_two_highlight_bleeps_defect():
    # Defect: see above. A verdict sound must not count as a highlight, or a scene with a verdict would lose a highlight
    # ding; and the verdict must still sound when two highlights already used up their limit.
    animations = [{"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2} for index in (1, 2, 3, 4, 5)]
    timeline = {"template": "game_cabinet", "animations": animations,
                "data": {"stamps": [{"id": "wow", "text": "words", "mood": "good"}]},
                "events": [{"animation": 2, "action": "highlight", "targets": [], "start": 2.0},
                           {"animation": 3, "action": "highlight", "targets": [], "start": 4.0},
                           {"animation": 4, "action": "highlight", "targets": [], "start": 6.0},
                           {"animation": 5, "action": "stamp", "targets": ["wow"], "start": 8.0}]}
    effect_list = [effect for _, effect in _plan(timeline)]
    harness.check("two highlights still sound, the third does not", effect_list.count("arcade-power-up") == 3
                  and effect_list.count("arcade-open") == 1, str(effect_list))
