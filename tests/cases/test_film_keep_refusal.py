"""A film frame's `keep` box wider or taller than the frame shows of its photo is refused by the build's project check, before
the voice, by the page's own numbers."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness

from services import studio_project_service

TALL_PHOTO = (1350, 2400)     # a 9:16 photo: the film frame of a Short, 728 x 1692, shows 76% of its width


def _list_refusals(keep_list: list[dict],
                   kind: str = "short",
                   marquee: dict | None = None,
                   photo_size: tuple[int, int] = TALL_PHOTO) -> list[str]:
    """Give me the check's refusals of a film scene with one frame for each box of `keep_list`."""

    frame_list = [{"id": f"frame{number}", "src": "resource:photo.png", "keep": keep}
                  for number, keep in enumerate(keep_list, start=1)]
    data = {"frames": frame_list, **({} if marquee is None else {"marquee": marquee})}
    scene = {"id": "s05-waiter", "title": "The waiter", "titleIsDefault": True, "template": "film_reel", "data": data,
             "animations": [{"words": "He read.", "events": [{"action": "roll", "targets": ["frame1"], "at": 0.0}]}]}
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        Image.new(mode="RGB", size=photo_size, color=(90, 90, 90)).save(fp=media_dir / "photo.png")

        return studio_project_service.list_film_keep_refusals(project={"kind": kind, "scenes": [scene]},
                                                              media_dir=media_dir)


def test_a_film_box_wider_than_its_frame_is_refused_before_the_voice_defect():
    # Defect: a box 94% of a photo's width was refused only when the scene was opened, after seven minutes of voice, and only
    # the first such box of a scene was named. Fix: the project check works out what each film frame shows of its photo from the
    # page's own numbers, and names every box that does not fit, with the largest that does.
    wide_box = {"x": 0.03, "y": 0.0, "w": 0.94, "h": 0.6}
    fitting_box = {"x": 0.13, "y": 0.0, "w": 0.75, "h": 0.6}
    refusal_list = _list_refusals(keep_list=[wide_box, fitting_box, wide_box])
    harness.check("both boxes too wide are refused, each by its frame, with the largest width that fits",
                  len(refusal_list) == 2 and "frame1" in refusal_list[0] and "frame3" in refusal_list[1]
                  and "at most 0.76" in refusal_list[0] and "The waiter" in refusal_list[0], str(refusal_list))
    fitting_list = _list_refusals(keep_list=[fitting_box])
    harness.check("a box the frame holds passes", fitting_list == [], str(fitting_list))


def test_a_film_box_one_pixel_wider_than_its_frame_is_refused_before_the_voice_defect():
    # Defect: a box less than a pixel wider than its film frame passed the project check and was refused at the drawing, after
    # four minutes of voice. Fix: the check allows half a pixel of the drawn photo, as the page does, no longer 0.1% of its side.
    portrait_size = (1920, 2675)   # the frame shows 59.94% of its width, so a box of 60% is 0.7 px too wide
    refusal_list = _list_refusals(keep_list=[{"x": 0.14, "y": 0.0, "w": 0.6, "h": 0.8}], photo_size=portrait_size)
    harness.check("a box less than a pixel too wide is refused with the largest width that fits",
                  len(refusal_list) == 1 and "at most 0.59" in refusal_list[0], str(refusal_list))


def test_a_film_box_taller_than_its_frame_is_refused():
    narrow_photo = (600, 2400)   # narrower than the film frame: its whole width shows, and 58% of its height
    refusal_list = _list_refusals(keep_list=[{"x": 0.1, "y": 0.1, "w": 0.8, "h": 0.8}], photo_size=narrow_photo)
    harness.check("a box too tall is refused with the largest height that fits",
                  len(refusal_list) == 1 and "at most 0.58" in refusal_list[0] and "height" in refusal_list[0], str(refusal_list))


def test_a_film_the_check_cannot_measure_is_left_to_the_page():
    wide_box = {"x": 0.03, "y": 0.0, "w": 0.94, "h": 0.6}
    wide_video_list = _list_refusals(keep_list=[wide_box], kind="long")
    harness.check("a wide video's frames, as wide as their photos, are left to the page", wide_video_list == [], str(wide_video_list))
    sign_list = _list_refusals(keep_list=[wide_box], marquee={"name": "Sir Michael Caine"})
    harness.check("a film under a sign, whose frames are shorter, is left to the page", sign_list == [], str(sign_list))
