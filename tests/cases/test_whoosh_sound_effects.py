"""The whoosh a video hears when a scene or a photo comes in: quiet, and once per scene after its arrival at most. The
timeline below has the shape the scene compile gives a `motion` scene (animations with a start, `data` with its moves)."""

from __future__ import annotations

import numpy as np

from support import harness

from services import sound_effect_service

SCENE_START = 10.0
RATE = 8000


def _motion_scene() -> dict:
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 5)]
    move_list = [{"object": "photo", "animation": number, "kind": "move"} for number in range(2, 5)]

    return {"template": "motion", "animations": animation_list, "events": [], "data": {"moves": move_list}}


def test_a_scene_whose_photos_move_in_every_animation_whooshes_once_after_its_arrival_defect():
    # Defect: the owner heard a wind sound on every scene and every photo that moved in ("too loud and used too
    # much"); a motion scene of four animations whooshed four times. The fix keeps the arrival whoosh and one more.
    planned = sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": _motion_scene()}])
    whoosh_list = [effect for _, effect in planned if effect in sound_effect_service.WHOOSH_EFFECTS]
    harness.check("the arrival and one move whoosh, the other two moves are quiet", len(whoosh_list) == 2,
                  str(planned))


def test_a_whoosh_is_28_db_under_the_voice_and_a_ding_stays_18_db_under_it_defect():
    # Defect: the whoosh was 18 dB under the narration's peak and the owner heard it as too loud. The fix lays every
    # whoosh 10 dB lower (half as loud to a listener); a ding and an arcade bleep keep their level.
    voice = np.zeros(RATE * 4, dtype=np.float32)
    voice[0] = 1.0
    for effect_id, expected_db in (("whoosh-soft", -28), ("glass-ding", -18)):
        mixed = sound_effect_service.add_effects(narration=voice, rate=RATE, planned=[(1.0, effect_id)])
        effect_peak = float(np.max(np.abs(mixed[RATE:])))
        measured_db = round(20 * np.log10(effect_peak), 1)
        harness.check(f"{effect_id} peaks {expected_db} dB under the voice", abs(measured_db - expected_db) < 0.2,
                      f"measured {measured_db} dB")
