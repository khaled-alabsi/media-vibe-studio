"""Once the voice is made, each stretch of a scene in which nothing new comes on screen for more than 7 seconds is named, so its
plan gets a picture or a move before the scene is drawn."""

import json
import tempfile
from pathlib import Path

from support import harness

from services import studio_project_service
from services import unchanged_picture_service

SLUG = "s02-story"


def _find_stretches(event_dict: dict[int, list[float]],
                    template: str = "spotlight_photo",
                    photo_start: int = 1) -> list[str]:
    """Plan a scene of four sentences of 4 seconds with an event at each share in `event_dict`, its second photo at the sentence
    `photo_start`, and give me the stretches named."""

    output_root = Path(tempfile.mkdtemp())
    (output_root / "items").mkdir()
    planned_list = [{"animation": number, "events": [{"action": "focus", "at": share} for share in event_dict.get(number, [])]}
                    for number in range(1, 5)]
    scene_spec = {"template": template, "animations": planned_list,
                  "web_data": {"photos": [{"src": "resource:a.jpg", "from_animation": 1}, {"src": "resource:b.jpg", "from_animation": photo_start}]}}
    (output_root / "items" / f"{SLUG}.json").write_text(json.dumps(scene_spec), encoding="utf-8")
    animation_list = [{"index": number, "start": 4.0 * (number - 1), "end": 4.0 * number, "text": f"Sentence {number}."} for number in range(1, 5)]
    timing = {"scenes": [{"slug": SLUG, "duration": 16.0, "animations": animation_list},
                         {"slug": "s03-not-planned", "duration": 30.0, "animations": []}]}

    return unchanged_picture_service.find_unchanged_stretches(timing=timing, output_root=output_root)


def test_a_picture_that_stays_too_long_is_named_before_the_drawing_defect():
    # Defect: a photo with no move stood under two sentences of a Short, and it was seen only on the stills of the built video,
    # after every scene had been drawn. Fix: the seconds are read from the voice and the plan, right after the voice is made.
    note_list = _find_stretches({1: [0.0], 4: [0.5]})
    harness.check("the stretch of 14 seconds is named with its scene, its seconds and its words",
                  len(note_list) == 1 and SLUG in note_list[0] and "0.0 to 14.0" in note_list[0] and "Sentence 3." in note_list[0], str(note_list))


def _find_same_picture(template: str,
                       web_data: dict,
                       events: list[dict]) -> list[str]:
    """Plan a scene of one spoken stretch of 20 seconds with the events given, and give me the stretches named."""

    output_root = Path(tempfile.mkdtemp())
    (output_root / "items").mkdir()
    scene_spec = {"template": template, "animations": [{"animation": 1, "events": events}], "web_data": web_data}
    (output_root / "items" / f"{SLUG}.json").write_text(json.dumps(scene_spec), encoding="utf-8")
    timing = {"scenes": [{"slug": SLUG, "duration": 20.0, "animations": [{"index": 1, "start": 0.0, "end": 20.0, "text": "One."}]}]}

    return unchanged_picture_service.find_unchanged_stretches(timing=timing, output_root=output_root)


def test_one_picture_with_only_words_coming_in_is_named_defect():
    # Defect: a director's portrait stood 20 seconds in a Short while his name and his words came in over it, and the check
    # counted each of them as something new. Fix: words over a picture no longer count as a new picture.
    words = [{"action": "author", "at": share} for share in (0.0, 0.25, 0.5, 0.75)]
    card_list = _find_same_picture("text_card", {"face": {"src": "resource:a.jpg"}}, words)
    harness.check("a face on a card for 20 seconds is named", len(card_list) == 1 and "one picture stays" in card_list[0], str(card_list))

    footage = {"footage": [{"id": "a", "kind": "photo"}, {"id": "b", "kind": "photo"}]}
    first = [{"action": "show", "targets": ["a"], "at": 0.0}]
    labels = [{"action": "text", "targets": ["t"], "at": share} for share in (0.3, 0.6, 0.9)]
    shot_list = _find_same_picture("footage_mix", footage, first + labels)
    harness.check("one photo under three labels is named", len(shot_list) == 1 and "0.0 to 20.0" in shot_list[0], str(shot_list))
    harness.check("a second photo in the middle passes",
                  _find_same_picture("footage_mix", footage, first + [{"action": "show", "targets": ["b"], "at": 0.5}] + labels) == [])


def test_a_caption_that_says_the_spoken_words_again_is_named_defect():
    # Defect: a Short laid "No money for coffee" over a bench while the voice said those words, one of 16 captions.
    # Fix: a phrase that only repeats its sentence is named; a name or a place alone may repeat.
    output_root = Path(tempfile.mkdtemp())
    (output_root / "items").mkdir()
    events = [{"action": "text", "targets": [key], "at": 0.1} for key in ("coffee", "name")]
    scene_spec = {"template": "spotlight_photo", "animations": [{"animation": 1, "events": events}],
                  "web_data": {"texts": [{"id": "coffee", "text": "No money for coffee"}, {"id": "name", "text": "Marie Goetze"}]}}
    (output_root / "items" / f"{SLUG}.json").write_text(json.dumps(scene_spec), encoding="utf-8")
    words = "With no money for coffee, Marie Goetze sat down."
    timing = {"scenes": [{"slug": SLUG, "duration": 4.0, "animations": [{"index": 1, "start": 0.0, "end": 4.0, "text": words}]}]}
    note_list = unchanged_picture_service.find_unchanged_stretches(timing=timing, output_root=output_root)
    harness.check("the phrase is named and the person's name passes",
                  len(note_list) == 1 and "No money for coffee" in note_list[0], str(note_list))


def test_a_photo_held_too_long_is_named_from_the_words_before_any_voice_defect():
    # Defect: a video made again in another language held one photo for 11 seconds, and it was seen only after its voice was made.
    # Fix: the same stretches are found from the project's words at the language's planning pace.
    long_line = " ".join(["kelime"] * 15)
    first = {"words": long_line, "events": [{"action": "focus", "targets": ["a"], "at": 0.1}]}
    project = {"language": "tr", "scenes": [{"id": "s01", "template": "spotlight_photo", "data": {}, "animations": [first, {"words": long_line, "events": []}]}]}
    note_list = studio_project_service.list_held_pictures(project)
    harness.check("the scene that holds its photo over two sentences is named", len(note_list) == 1 and "s01" in note_list[0], str(note_list))

    project["scenes"][0]["animations"].pop()
    project["scenes"][0]["animations"][0]["events"].append({"action": "focus", "targets": ["b"], "at": 0.7})
    harness.check("one sentence with two moves passes", studio_project_service.list_held_pictures(project) == [])


def test_a_scene_with_a_change_at_every_sentence_or_two_passes():
    harness.check("moves close enough together pass", _find_stretches({1: [0.0], 2: [0.5], 4: [0.0]}) == [])
    harness.check("a new photo is a change too", _find_stretches({2: [0.5], 4: [0.8]}, photo_start=4) == [])
    harness.check("a card that writes every word as it is spoken always changes", _find_stretches({1: [0.0]}, template="transcript_quote") == [])
