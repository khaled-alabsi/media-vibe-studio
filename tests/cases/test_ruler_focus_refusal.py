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


def test_a_ruler_photo_too_small_for_a_focus_is_refused_before_the_voice():
    small_list = _list_refusals(focus_height=0.2, photo_size=(700, 1244))
    harness.check("a photo the camera would show the pixels of is refused, naming its size",
                  len(small_list) == 1 and "700 x 1244" in small_list[0] and "too small" in small_list[0], str(small_list))
