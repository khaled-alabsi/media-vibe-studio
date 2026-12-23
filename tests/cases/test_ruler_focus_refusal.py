"""A time ruler's `focus` box the camera cannot come closer to is refused by the build's project check, before the voice, by
the page's own numbers."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness

from services import studio_project_service

TALL_PHOTO = (1800, 3200)     # a 9:16 photo with room to come closer: a box over 0.326 of its height leaves the page's camera no room


def _list_refusals(focus_height: float,
                   action: str = "focus",
                   photo_size: tuple[int, int] = TALL_PHOTO) -> list[str]:
    """Give me the check's refusals of a ruler scene whose second frame has a focus box this tall."""

    box = {"x": 0.4, "y": 0.2, "w": 0.4, "h": focus_height}
    scene = {"id": "s04-the-fall", "title": "The fall", "template": "year_ruler",
             "data": {"frames": [{"id": "film", "src": "resource:film.png", "year": 1994},
                                 {"id": "jump", "src": "resource:jump.png", "year": 1995, "focus": box}]},
             "animations": [{"words": "His horse stopped.", "events": [{"action": action, "targets": ["jump"], "at": 0.1}]}]}
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for name in ("film.png", "jump.png"):
            Image.new(mode="RGB", size=photo_size, color=(90, 90, 90)).save(fp=media_dir / name)

        return studio_project_service.list_ruler_focus_refusals(project={"kind": "short", "scenes": [scene]},
                                                                media_dir=media_dir)


def test_a_ruler_focus_box_too_tall_is_refused_before_the_voice_defect():
    # Defect: a focus box 0.36 of a drawing's height was refused only at the drawing, after the voice was spoken and nine
    # minutes of build, and the same refusal had cost another Short its build before. Fix: the project check works the
    # camera's room out from the page's own numbers and the photo's size, and refuses the box before the voice.
    tall_list = _list_refusals(focus_height=0.36)
    harness.check("a box 0.36 of a tall photo's height is refused, naming the scene, the frame and the tallest box that works",
                  len(tall_list) == 1 and "The fall" in tall_list[0] and "jump" in tall_list[0] and "at most 0.32" in tall_list[0],
                  str(tall_list))
    low_list = _list_refusals(focus_height=0.28)
    harness.check("a box 0.28 of a large photo's height is not refused", low_list == [], str(low_list))
    unused_list = _list_refusals(focus_height=0.36, action="show")
    harness.check("a tall box no focus uses is not refused, as the page does not refuse it", unused_list == [], str(unused_list))


def _list_unnamed(words: str,
                  named_by: str | None) -> list[str]:
    """Give me the check's refusals of a ruler scene whose camera goes to a part named by `named_by` while `words` are spoken."""

    box = {"x": 0.3, "y": 0.55, "w": 0.4, "h": 0.25, **({} if named_by is None else {"named_by": named_by})}
    scene = {"id": "s02-life", "title": "The life", "template": "year_ruler",
             "data": {"frames": [{"id": "home", "src": "resource:house.jpg", "year": 1989, "focus": box}]},
             "animations": [{"words": words, "events": [{"action": "focus", "targets": ["home"], "at": 0.6}]}]}

    return studio_project_service.list_unnamed_focus_refusals(project={"kind": "short", "scenes": [scene]})


def test_a_focus_on_a_part_no_spoken_word_names_is_refused_defect():
    # Defect: the camera dropped to the door of a house while the voice spoke of somebody's mother: the move was there only to
    # fill a long sentence, and nothing asked its maker for a reason. Fix: a focus box carries the spoken words that name its
    # part, and the project check refuses one with none, or with words its sentence does not hold.
    words = "Her mother, Lesley, had been a soap opera actress."
    no_reason_list = _list_unnamed(words=words, named_by=None)
    harness.check("a focus with no words that name its part is refused, naming the scene and the frame",
                  len(no_reason_list) == 1 and "The life" in no_reason_list[0] and "home" in no_reason_list[0], str(no_reason_list))
    unspoken_list = _list_unnamed(words=words, named_by="the door")
    harness.check("words the sentence does not hold are refused by name", len(unspoken_list) == 1 and "the door" in unspoken_list[0],
                  str(unspoken_list))
    part_list = _list_unnamed(words=words, named_by="act")
    harness.check("a piece of a spoken word names nothing", len(part_list) == 1, str(part_list))
    spoken_list = _list_unnamed(words="They painted the door red.", named_by="The door")
    harness.check("a focus on the part the sentence names passes", spoken_list == [], str(spoken_list))
    comma_list = _list_unnamed(words=words, named_by="mother Lesley")
    harness.check("a comma between the words does not matter", comma_list == [], str(comma_list))


def _list_unnamed_on_photo(words: str,
                           named_by: str | None,
                           template: str) -> list[str]:
    """Give me the check's refusals of a photo scene made with `template` whose camera goes to a rock while `words` are spoken."""

    box = {"id": "ledge", "x": 0.32, "y": 0.24, "w": 0.2, "h": 0.2, **({} if named_by is None else {"named_by": named_by})}
    if template == "footage_mix":
        data = {"footage": [{"id": "gorge", "kind": "photo", "src": "resource:gorge.png", "boxes": [box]}]}
    else:
        data = {"src": "resource:gorge.png", "spots": [box]}
    scene = {"id": "s03-families", "title": "The families", "template": template, "data": data,
             "animations": [{"words": words, "events": [{"action": "focus", "targets": ["ledge"], "at": 0.3}]}]}

    return studio_project_service.list_unnamed_focus_refusals(project={"kind": "short", "scenes": [scene]})


def test_a_camera_move_to_a_rock_while_the_voice_names_a_person_is_refused_defect():
    # Defect: a place Short showed a gorge and zoomed in on a rock ledge while the voice said a woman's name, so the camera
    # seemed to move at random; the check asked only the time ruler for the words that name the part. Fix: every photo tool
    # whose camera goes to a box asks for them.
    words = "In nineteen fifty, Olga Soter arrived with her husband and children."
    for template in ("spotlight_photo", "footage_mix"):
        no_reason_list = _list_unnamed_on_photo(words=words, named_by=None, template=template)
        harness.check(f"{template}: a move to a part with no words that name it is refused, naming the scene and the part",
                      len(no_reason_list) == 1 and "The families" in no_reason_list[0] and "ledge" in no_reason_list[0],
                      str(no_reason_list))
        unspoken_list = _list_unnamed_on_photo(words=words, named_by="the ledge", template=template)
        harness.check(f"{template}: words the sentence does not hold are refused by name",
                      len(unspoken_list) == 1 and "the ledge" in unspoken_list[0], str(unspoken_list))
        spoken_list = _list_unnamed_on_photo(words="The miners slept under the ledge.", named_by="the ledge", template=template)
        harness.check(f"{template}: a move to the part the sentence names passes", spoken_list == [], str(spoken_list))


def test_the_light_on_the_face_of_the_person_told_of_needs_no_words_defect():
    # Defect: the check for camera moves refused the light that falls on a person's own face in their portrait, since a life's
    # sentences say "he" and name no face. Fix: a box marked as a face is left to the checker who reads the words.
    scene = {"id": "s01-opening", "title": "The opening", "template": "spotlight_photo",
             "data": {"src": "resource:portrait.png", "spots": [{"id": "face", "x": 0.3, "y": 0.2, "w": 0.3, "h": 0.3, "person": True}]},
             "animations": [{"words": "He left school at fifteen.", "events": [{"action": "focus", "targets": ["face"], "at": 0.0}]}]}
    refusal_list = studio_project_service.list_unnamed_focus_refusals(project={"kind": "short", "scenes": [scene]})
    harness.check("the light on the person's face passes with no `named_by`", refusal_list == [], str(refusal_list))


def test_a_ruler_photo_too_small_for_a_focus_is_refused_before_the_voice():
    small_list = _list_refusals(focus_height=0.2, photo_size=(700, 1244))
    harness.check("a photo the camera would show the pixels of is refused, naming its size",
                  len(small_list) == 1 and "700 x 1244" in small_list[0] and "too small" in small_list[0], str(small_list))
