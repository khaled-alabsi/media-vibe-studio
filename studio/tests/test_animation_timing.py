"""Feature: each animation's length comes from its words at the voice's pace, before any voice is made; the page keeps a
copy of the same numbers for the scene list's lengths."""

import re

import animation_timing_service
import export_service
import repo_paths
import scene_preview_service


def test_an_animation_lasts_its_words_at_the_voice_pace_and_animations_are_parted_by_a_pause():
    timing = animation_timing_service.estimate_scene_timing(slug="s1", animation_text_list=["one two three four five six seven "
                                                                                   "eight nine ten eleven twelve " * 1
                                                                                   + "thirteen fourteen fifteen", ""])

    first, second = timing["animations"]
    assert first == {"index": 1, "start": 0.0, "end": round(15 / animation_timing_service.WORDS_PER_SECOND, 3),
                     "words": 15}
    assert second["start"] == round(first["end"] + animation_timing_service.ANIMATION_GAP_SECONDS, 3)
    assert second["end"] - second["start"] == animation_timing_service.EMPTY_ANIMATION_SECONDS
    assert timing["duration"] == round(second["end"] + animation_timing_service.ANIMATION_GAP_SECONDS, 3)


def test_a_silent_animation_lasts_its_own_seconds_in_the_scene_timing_defect():
    # Defect: an animation with no words always lasted 2 s in the scene's timing, so a scene could not hold a 4 s game film with no voice.
    # Fix: an animation with no words and a `seconds` holds that long (kept between 0.5 and 15 s); with words the voice decides.
    scene = {"id": "s1", "animations": [{"words": "one two three"}, {"words": "[excited]", "seconds": 4}, {"words": ""},
                                        {"words": "four five six", "seconds": 9}, {"words": "", "seconds": 40},
                                        {"words": "", "seconds": 0.1}]}

    timing = animation_timing_service.estimate_timing_for_scene(scene=scene)

    length_list = [round(animation["end"] - animation["start"], 3) for animation in timing["animations"]]
    pace = animation_timing_service.WORDS_PER_SECOND
    assert length_list == [round(3 / pace, 3), 4.0, animation_timing_service.EMPTY_ANIMATION_SECONDS, round(3 / pace, 3),
                           animation_timing_service.MAX_SILENT_SECONDS, animation_timing_service.MIN_SILENT_SECONDS]
    second = timing["animations"][1]
    assert second["words"] == 0
    assert timing["animations"][2]["start"] == round(second["end"] + animation_timing_service.ANIMATION_GAP_SECONDS, 3)
    assert scene_preview_service.estimate_timing(scene=scene) == timing, "the live view's estimate reads the same seconds"
    assert export_service._build_scene_seconds(scene=scene) == timing["duration"], "the export's length reads the same seconds"


def test_an_animation_with_no_words_lasts_until_its_actions_have_ended_defect():
    # Defect: each wordless animation held 2 s, so a memorial ended before the name came and a belt before its first item.
    # Fix: the tool's contract says what an action needs (`silent_seconds`); own seconds and words win over it, and a tool without it keeps 2 s.
    belt = {"id": "s1", "template": "conveyor", "data": {"stations": [{"id": "a", "seconds": 0.6}, {"id": "b", "seconds": 1.8}]},
            "animations": [{"words": "", "events": [{"action": "start"}]}, {"words": "", "events": [{"action": "highlight", "targets": ["a"]}]},
                           {"words": "", "seconds": 3, "events": [{"action": "start"}]}]}
    ring = {"id": "s2", "template": "cycle", "data": {"stages": [{"id": str(number)} for number in range(8)]},
            "animations": [{"words": "", "events": [{"action": "show"}]}, {"words": "", "events": [{"action": "show", "targets": ["1"], "seconds": 2}]}]}
    plain = {"id": "s3", "template": "no_such_tool", "data": {}, "animations": [{"words": "", "events": [{"action": "show"}]}]}

    length_list = [[round(animation["end"] - animation["start"], 3) for animation in animation_timing_service.estimate_timing_for_scene(scene=scene)["animations"]]
                   for scene in (belt, ring, plain)]

    assert length_list == [[7.0, 2.0, 3.0], [3.65, 2.85], [2.0]]


def test_the_page_copy_of_the_pace_numbers_matches_the_server():
    page_source = (repo_paths.WEB_DIR / "src" / "project_model.js").read_text(encoding="utf-8")

    for name in ("WORDS_PER_SECOND", "ANIMATION_GAP_SECONDS", "EMPTY_ANIMATION_SECONDS", "MIN_SILENT_SECONDS", "MAX_SILENT_SECONDS"):
        page_value = float(re.search(rf"export const {name} = ([0-9.]+);", page_source).group(1))
        assert page_value == getattr(animation_timing_service, name), name
