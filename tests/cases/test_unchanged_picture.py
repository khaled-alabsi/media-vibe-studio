"""Once the voice is made, each stretch of a scene in which nothing new comes on screen for more than 7 seconds is named, so its
plan gets a picture or a move before the scene is drawn."""

import json
import tempfile
from pathlib import Path

from support import harness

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


def test_a_scene_with_a_change_at_every_sentence_or_two_passes():
    harness.check("moves close enough together pass", _find_stretches({1: [0.0], 2: [0.5], 4: [0.0]}) == [])
    harness.check("a new photo is a change too", _find_stretches({2: [0.5], 4: [0.8]}, photo_start=4) == [])
    harness.check("a card that writes every word as it is spoken always changes", _find_stretches({1: [0.0]}, template="transcript_quote") == [])
