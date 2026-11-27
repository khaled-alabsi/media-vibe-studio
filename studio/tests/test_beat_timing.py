"""Feature: each beat's length comes from its words at the voice's pace, before any voice is made; the page keeps a
copy of the same numbers for the scene list's lengths."""

import re

import beat_timing_service
import repo_paths


def test_a_beat_lasts_its_words_at_the_voice_pace_and_beats_are_parted_by_a_pause():
    timing = beat_timing_service.estimate_scene_timing(slug="s1", beat_text_list=["one two three four five six seven "
                                                                                   "eight nine ten eleven twelve " * 1
                                                                                   + "thirteen fourteen fifteen", ""])

    first, second = timing["beats"]
    assert first == {"index": 1, "start": 0.0, "end": round(15 / beat_timing_service.WORDS_PER_SECOND, 3),
                     "words": 15}
    assert second["start"] == round(first["end"] + beat_timing_service.BEAT_GAP_SECONDS, 3)
    assert second["end"] - second["start"] == beat_timing_service.EMPTY_BEAT_SECONDS
    assert timing["duration"] == round(second["end"] + beat_timing_service.BEAT_GAP_SECONDS, 3)


def test_the_page_copy_of_the_pace_numbers_matches_the_server():
    page_source = (repo_paths.WEB_DIR / "src" / "project_model.js").read_text(encoding="utf-8")

    for name in ("WORDS_PER_SECOND", "BEAT_GAP_SECONDS", "EMPTY_BEAT_SECONDS"):
        page_value = float(re.search(rf"export const {name} = ([0-9.]+);", page_source).group(1))
        assert page_value == getattr(beat_timing_service, name), name
