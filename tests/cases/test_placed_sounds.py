"""A scene can name sounds of its own (`sounds` on a Studio project scene and in the direction the build reads), each laid at
one moment of one animation: cards put on a table, where the picture shows the table.

The cases check what a project may name, the moment each sound gets in the video, its loudness under the voice and its soft
ends, and how the Studio project carries the list; no case starts FFmpeg."""

from __future__ import annotations

import numpy as np

from support import harness

from services import placed_sound_service
from services import studio_project_service

RATE = 1000
CARDS = {"file": "resource:cards.wav", "animation": 2, "at": 0.5, "level": -18, "shows": "the officers' cards on the table"}
# one scene that starts 10 s into the video: its second animation runs from 4 to 8 s of it
PLACED_LIST = [{"slug": "s01-table", "start": 10.0, "seconds": 9.0}]
TIMING_BY_SLUG = {"s01-table": {"animations": [{"start": 0.0, "end": 4.0}, {"start": 4.0, "end": 8.0}]}}


def _make_project(sound: dict) -> dict:
    return {"scenes": [{"title": "The table", "template": "spotlight_photo", "sounds": [sound],
                        "animations": [{"words": "One."}, {"words": "Two."}]}]}


def _list_refusals(**changes: object) -> list[str]:
    return placed_sound_service.list_refusals(_make_project({**CARDS, **changes}))


def test_a_right_sound_is_taken():
    harness.check("a sound with a file, an animation, a moment and what shows it is taken", _list_refusals() == [], str(_list_refusals()))


def test_a_sound_the_picture_does_not_show_is_refused():
    refusal_list = _list_refusals(shows=" ")
    harness.check("one refusal asks what on the picture makes the sound",
                  len(refusal_list) == 1 and "what on the picture makes it" in refusal_list[0], str(refusal_list))


def test_a_wrong_file_animation_moment_or_level_is_refused_by_name():
    for changes, words in (({"file": "cards.wav"}, "resource:<file>"), ({"animation": 3}, "animation 3"),
                           ({"animation": 0}, "animation 0"), ({"at": 1.0}, "`at`"), ({"at": "soon"}, "`at`"),
                           ({"level": 0}, "`level`"), ({"level": None}, "`level`")):
        refusal_list = _list_refusals(**changes)
        harness.check(f"{changes} is refused once and named", len(refusal_list) == 1 and words in refusal_list[0], str(refusal_list))


def test_a_sound_gets_its_moment_in_the_video():
    direction = {"scenes": [{"id": "s01-table", "sounds": [CARDS]}, {"id": "s02-quiet"}]}
    planned = placed_sound_service.build_sound_plan(placed=PLACED_LIST, timing_by_slug=TIMING_BY_SLUG, direction=direction)
    harness.check("half way through the animation from 4 to 8 s, 10 s into the video, is second 16",
                  planned == [(16.0, "cards.wav", -18.0)], str(planned))


def test_a_sound_lies_under_the_voice_and_starts_and_ends_softly():
    voice = np.zeros(4 * RATE, dtype=np.float32)
    voice[:RATE] = 0.5
    sound = np.ones(RATE, dtype=np.float32)
    mixed = placed_sound_service.lay_sounds(narration=voice, rate=RATE, sound_list=[(2.0, sound, -20.0)])
    laid = mixed[2 * RATE:3 * RATE]
    harness.check("its loudest moment lies 20 dB under the voice's", abs(float(laid.max()) - 0.05) < 0.001, str(laid.max()))
    harness.check("it starts and ends at nothing", laid[0] == 0 and abs(float(laid[-1])) < 0.001, f"{laid[0]} {laid[-1]}")
    harness.check("the voice and the silence around it stay as they were",
                  bool(np.array_equal(mixed[:2 * RATE], voice[:2 * RATE]) and not mixed[3 * RATE:].any()), "changed")


def test_a_sound_past_the_end_is_faded_out_at_the_end_defect():
    # defect: a sound longer than the rest of the video stopped at full loudness on the last sample
    # fix: the part that still fits gets the soft end
    voice = np.full(RATE, 0.5, dtype=np.float32)
    mixed = placed_sound_service.lay_sounds(narration=voice, rate=RATE, sound_list=[(0.5, np.ones(5 * RATE, dtype=np.float32), -6.0)])
    harness.check("the video keeps its length", len(mixed) == RATE, str(len(mixed)))
    harness.check("the last sample holds the voice alone", abs(float(mixed[-1]) - 0.5) < 0.001, str(mixed[-1]))


def test_a_studio_scenes_sounds_reach_the_direction():
    project = _make_project(CARDS)
    direction = studio_project_service._build_direction(project, ["s01-table"])
    harness.check("the direction holds the scene's sounds", direction["scenes"][0].get("sounds") == [CARDS], str(direction["scenes"]))


def test_a_sound_with_no_credit_is_refused():
    project = {**_make_project(CARDS), "playbook": "film-and-series-character"}
    refusal_list = studio_project_service.list_missing_credit_refusals(project)
    harness.check("the sound's file needs a credit like a picture's", len(refusal_list) == 1 and "cards.wav" in refusal_list[0],
                  str(refusal_list))
