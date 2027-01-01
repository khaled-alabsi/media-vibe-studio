"""No video has a whoosh, and a video whose playbook has no sound effects has none at all. The timeline below has the shape
the scene compile gives a `motion` scene (animations with a start, `data` with its moves)."""

from __future__ import annotations

from support import harness

from services import sound_effect_service
from services import studio_project_service

SCENE_START = 10.0
WHO_IS_PROJECT = {"playbook": "who-is", "videoStyle": "quotation", "music": "a-track", "scenes": []}


def _motion_scene() -> dict:
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 5)]
    move_list = [{"object": "photo", "animation": number, "kind": "move"} for number in range(2, 4)]
    event_list = [{"animation": 4, "action": "highlight", "start": 9.0}]

    return {"template": "motion", "animations": animation_list, "events": event_list, "data": {"moves": move_list}}


def test_no_scene_arrival_no_moving_photo_and_no_set_of_effects_makes_a_whoosh_defect():
    # Defect: every video whooshed as a scene opened and as a photo moved in. It was made quieter once, and the owner heard
    # it again in a finished Short: "never use the hoosh sound effect". The fix takes the sound out of every set.
    planned = sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": _motion_scene()}])
    harness.check("the scene arrives and its photos move in with no sound, and the highlight still dings",
                  planned == [(SCENE_START + 9.0, "glass-ding")], str(planned))
    whoosh_list = [(set_id, effect) for set_id, sound_set in sound_effect_service.SOUND_SETS.items()
                   for effect in [sound_set["arrival"], *sound_set["actions"].values(), *sound_set["verdict"].values()]
                   if "whoosh" in effect or "swoosh" in effect]
    harness.check("no set of sound effects holds a whoosh or a swoosh", whoosh_list == [], str(whoosh_list))


def test_a_video_whose_playbook_has_no_sound_effects_is_built_with_none_defect():
    # Defect: the who-is playbook said "No sound effects", and the build laid the standard set on every video of it all the
    # same. The fix: its workflow sets `no_sound_effects`, and the build and the preview take the silent set for it.
    direction = studio_project_service._build_direction({**WHO_IS_PROJECT, "style": "whiteboard"}, [])
    harness.check("the build's direction of a who-is video names the silent set", direction.get("soundSet") == "none",
                  str(direction.get("soundSet")))
    planned = sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": _motion_scene()}],
                                                     sound_set=direction["soundSet"])
    harness.check("the silent set lays nothing, not even a ding", planned == [], str(planned))
    harness.check("a project with no playbook keeps the set it chose",
                  studio_project_service.find_sound_set({"soundSet": "arcade"}) == "arcade", "")
    harness.check("a project with no playbook and no choice keeps the standard set",
                  studio_project_service.find_sound_set({}) == "", "")


def test_a_who_is_project_that_asks_for_sound_effects_is_refused():
    refusal_list = studio_project_service.list_playbook_design_refusals({**WHO_IS_PROJECT, "soundSet": "arcade"})
    harness.check("the refusal names the set and the playbook that has none",
                  any("'arcade'" in refusal and "the playbook who-is" in refusal for refusal in refusal_list), str(refusal_list))
    for allowed in ("", "none"):
        refusal_list = studio_project_service.list_playbook_design_refusals({**WHO_IS_PROJECT, "soundSet": allowed})
        harness.check(f"the choice {allowed!r} is not refused", not any("sound effects" in refusal for refusal in refusal_list),
                      str(refusal_list))
