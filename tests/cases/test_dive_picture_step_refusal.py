"""A fall from space whose next picture shows too little ground is refused by the build's project check, before the voice, by
the page's own numbers."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness

from services import studio_project_service


def _list_refusals(width_km_list: list[float],
                   picture_size: tuple[int, int]) -> list[str]:
    """Give me the check's refusals of a fall through pictures this many kilometres wide, each of this size in pixels."""

    picture_list = [{"id": f"w{number}", "src": f"resource:space-{number}.png", "width_km": width_km}
                    for number, width_km in enumerate(width_km_list)]
    scene = {"id": "s02-where", "title": "Where it is", "template": "place_dive",
             "data": {"name": "Pripyat", "lat": 51.4061, "lon": 30.0572, "pictures": picture_list},
             "animations": [{"words": "Pripyat lies in northern Ukraine.", "events": []}]}
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        for number in range(len(width_km_list)):
            Image.new(mode="RGB", size=picture_size, color=(60, 90, 60)).save(fp=media_dir / f"space-{number}.png")

        return studio_project_service.list_dive_picture_step_refusals(project={"kind": "short", "scenes": [scene]},
                                                                      media_dir=media_dir)


def test_a_fall_with_too_large_a_step_between_two_pictures_is_refused_before_the_voice_defect():
    # Defect: a fall went from a picture 40 km wide to one 10 km wide, and only the drawing refused the enlarged first picture,
    # after every line of the video was spoken. Fix: the project check works out from the page's own numbers and the pictures'
    # sizes how much the first picture is enlarged when the next one covers the frame, and refuses the step before the voice.
    far_list = _list_refusals(width_km_list=[40, 10], picture_size=(1080, 1920))
    harness.check("a step from 40 km to 10 km is refused, naming the scene, the picture and the kilometres it needs",
                  len(far_list) == 1 and "Where it is" in far_list[0] and "w1" in far_list[0] and "at least 20 km" in far_list[0],
                  str(far_list))
    near_list = _list_refusals(width_km_list=[40, 22, 11], picture_size=(1080, 1920))
    harness.check("the steps 40, 22 and 11 km are not refused", near_list == [], str(near_list))
    sharp_list = _list_refusals(width_km_list=[40, 10], picture_size=(2160, 3840))
    harness.check("the same step from a picture twice as sharp is not refused", sharp_list == [], str(sharp_list))
    single_list = _list_refusals(width_km_list=[20], picture_size=(1080, 1920))
    harness.check("a fall with one picture has no step to refuse", single_list == [], str(single_list))
