"""A blow of the drawn fight is heard at the moment it lands: the fight tool's data names the sounds of each blow and their
second in its clip, and the video's effect plan lays them there, unless the next blow has already taken the screen."""

from __future__ import annotations

from support import harness

from services import sound_effect_service

SCENE_START = 10.0
ONSET_LIMIT_S = 0.02                          # a hit that starts later than this is heard after the eye saw it
RATE = 44100


def _make_fight(second_strike: float) -> dict:
    """A fight scene with a jab said at second 1 and a kick said at `second_strike`; the jab lands 0.5 s into its clip and
    its second sound, a fall, comes 2 s into it."""

    jab = {"id": "jab", "sounds": [{"sound": "head", "at": 0.5}, {"sound": "fall", "at": 2.0}]}
    kick = {"id": "kick", "sounds": [{"sound": "leg", "at": 1.0}]}
    events = [{"action": "strike", "targets": ["jab"], "start": 1.0, "animation": 1},
              {"action": "strike", "targets": ["kick"], "start": second_strike, "animation": 2}]

    return {"template": "duel_fight", "data": {"moves": [jab, kick]}, "events": events,
            "animations": [{"index": 1, "start": 0.0}, {"index": 2, "start": second_strike}]}


def _plan(second_strike: float,
          sound_set: str = sound_effect_service.DEFAULT_SOUND_SET) -> list[tuple[float, str]]:
    scene = {"start": SCENE_START, "timeline": _make_fight(second_strike)}
    planned = sound_effect_service.build_effect_plan(scene_list=[scene], sound_set=sound_set)

    return sorted((round(time, 3), effect) for time, effect in planned)


def test_each_sound_of_a_blow_lies_at_its_second_of_the_clip() -> None:
    harness.check("the jab, the fall and the kick are heard where their clips show them",
                  _plan(second_strike=4.0) == [(11.5, "hit-head"), (13.0, "hit-fall"), (15.0, "hit-leg")], str(_plan(second_strike=4.0)))


def test_a_sound_the_next_blow_has_taken_off_the_screen_is_not_laid() -> None:
    harness.check("the fall that would come after the kick's clip took over is left out",
                  _plan(second_strike=2.5) == [(11.5, "hit-head"), (13.5, "hit-leg")], str(_plan(second_strike=2.5)))


def test_a_video_with_no_sound_effects_hears_no_blow() -> None:
    harness.check("the silent set lays nothing", _plan(second_strike=4.0, sound_set="none") == [], str(_plan(4.0, "none")))


def test_every_hit_sound_starts_at_once() -> None:
    for effect in sound_effect_service.IMPACT_EFFECTS.values():
        samples = sound_effect_service._load_effect(effect_id=effect, rate=RATE)
        loud_list = [number for number, sample in enumerate(samples) if abs(sample) > 0.1 * float(abs(samples).max())]
        onset = loud_list[0] / RATE
        harness.check(f"{effect} is heard from its first moment", onset < ONSET_LIMIT_S, f"onset {onset:.3f} s")
