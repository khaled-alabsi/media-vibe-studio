"""A `focus` of a photo scene whose camera hardly moves, since the photo is too small to come closer, is refused by the build's
project check, before the voice, by the page's own numbers."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness

from services import studio_project_service

SMALL_PHOTO = (1028, 1048)                                 # it covers the tall frame only enlarged, so the page never zooms in on it
LARGE_PHOTO = (1844, 1808)                                 # the same page zooms in on this one
LOW_MIDDLE_BOX = {"x": 0.3, "y": 0.62, "w": 0.4, "h": 0.32}    # the box a Short's camera went to with nothing to see
LEFT_BOX = {"x": 0.02, "y": 0.4, "w": 0.2, "h": 0.2}          # a part at the photo's side: the camera crosses the photo to it


def _list_refusals(photo_size: tuple[int, int],
                   box: dict,
                   action: str = "focus",
                   is_short_hold: bool = False) -> list[str]:
    """Give me the check's refusals of a photo scene whose second photo of this size has an event at this box; that photo stays for
    three sentences, or for two when `is_short_hold`."""

    scene = {"id": "s03-families", "title": "The families", "template": "spotlight_photo",
             "data": {"light": "none",
                      "photos": [{"src": "resource:first.png", "from_animation": 1}, {"src": "resource:rock.png", "from_animation": 2}],
                      "spots": [{"id": "fibre", **box}]},
             "animations": [{"words": "Families came.", "events": [{"action": "wide", "targets": [], "at": 0.0}]},
                            {"words": "Two boys chewed that asbestos like gum.", "events": []},
                            {"words": "One of them later died of mesothelioma, a cancer that asbestos causes.",
                             "events": [{"action": action, "targets": ["fibre"], "at": 0.7}]},
                            *([] if is_short_hold else [{"words": "The other had not got that disease by twenty nineteen.",
                                                         "events": []}])]}
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        Image.new(mode="RGB", size=(2000, 3200), color=(90, 90, 90)).save(fp=media_dir / "first.png")
        Image.new(mode="RGB", size=photo_size, color=(90, 90, 90)).save(fp=media_dir / "rock.png")

        return studio_project_service.list_hidden_photo_focus_refusals(project={"kind": "short", "scenes": [scene]},
                                                                       media_dir=media_dir)


def test_a_photo_too_small_for_its_camera_move_is_refused_before_the_voice_defect():
    # Defect: a Short's camera went to a part of a photo 1048 px tall and nothing moved, so the picture stood still for 13 seconds;
    # the build refused it only at the drawing, after the voice was spoken.
    # Fix: the project check works the move out from the photo's size and the page's own numbers, and refuses it before the voice.
    small_list = _list_refusals(photo_size=SMALL_PHOTO, box=LOW_MIDDLE_BOX)
    harness.check("a move nobody sees is refused, naming the scene, the part, the photo and its size",
                  len(small_list) == 1 and all(part in small_list[0] for part in ("The families", "fibre", "rock.png", "1028 x 1048")),
                  str(small_list))
    large_list = _list_refusals(photo_size=LARGE_PHOTO, box=LOW_MIDDLE_BOX)
    harness.check("the same part of a photo large enough to come closer is not refused", large_list == [], str(large_list))
    side_list = _list_refusals(photo_size=SMALL_PHOTO, box=LEFT_BOX)
    harness.check("a small photo the camera crosses to a part at its side is not refused", side_list == [], str(side_list))
    short_list = _list_refusals(photo_size=SMALL_PHOTO, box=LOW_MIDDLE_BOX, is_short_hold=True)
    harness.check("the same unseen move on a photo that goes in time is not refused", short_list == [], str(short_list))
    label_list =_list_refusals(photo_size=SMALL_PHOTO, box=LOW_MIDDLE_BOX, action="label")
    harness.check("a label, which moves no camera, is not refused", label_list == [], str(label_list))
