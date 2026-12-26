"""A tall photo whose main face stands in the band a phone's player cuts off each side is named before the scenes are drawn."""

import tempfile
from pathlib import Path

from PIL import Image
from support import harness

from services import photo_face_service
from services import photo_side_service
from services import studio_project_service


def _list_notes(face_list: list[dict],
                template: str = "footage_mix",
                photo_size: tuple[int, int] = (1080, 1920),
                resolution: tuple[int, int] = (1080, 1920)) -> list[str]:
    """Give me the notes on a project with one scene of `template` that shows one photo of `photo_size` with these faces."""

    media_dir = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=photo_size, color=(120, 120, 120)).save(media_dir / "portrait.png")
    project = {"resolution": list(resolution),
               "scenes": [{"id": "s02-his-brother", "template": template, "data": {"shots": [{"src": "resource:portrait.png"}]}}]}
    real_find_photo_faces = photo_face_service.find_photo_faces
    photo_face_service.find_photo_faces = lambda photo: face_list
    try:
        return studio_project_service.list_side_face_notes(project=project, media_dir=media_dir)
    finally:
        photo_face_service.find_photo_faces = real_find_photo_faces


def test_a_face_in_the_band_phones_cut_off_is_named_defect():
    # Defect: the nose of a portrait and a wife's face stood within 100 px of the picture's side, where a phone's player cuts them off,
    # and it was seen only on the built video. Fix: the faces of each tall photo are read before the drawing, and such a photo is named.
    note_list = _list_notes([{"x": 0.62, "y": 0.2, "w": 0.34, "h": 0.3}])
    harness.check("a face too far right is named with its scene, its photo and its side",
                  len(note_list) == 1 and "s02-his-brother" in note_list[0] and "portrait.png" in note_list[0] and "right" in note_list[0],
                  str(note_list))
    note_list = _list_notes([{"x": 0.05, "y": 0.2, "w": 0.34, "h": 0.3}])
    harness.check("a face too far left is named with its side", len(note_list) == 1 and "left" in note_list[0], str(note_list))


def test_a_face_inside_the_band_passes():
    harness.check("a face in the middle passes", _list_notes([{"x": 0.3, "y": 0.2, "w": 0.4, "h": 0.3}]) == [])
    harness.check("a small face of the crowd at the side passes",
                  _list_notes([{"x": 0.3, "y": 0.2, "w": 0.4, "h": 0.3}, {"x": 0.01, "y": 0.5, "w": 0.05, "h": 0.04}]) == [])
    just_free_share = photo_side_service.CUT_SIDE_SHARE + 0.001
    harness.check("a face that starts right behind the band passes", _list_notes([{"x": just_free_share, "y": 0.2, "w": 0.4, "h": 0.3}]) == [])
    harness.check("a photo with no face passes", _list_notes([]) == [])


def test_only_a_photo_that_fills_a_tall_frame_is_looked_at():
    side_face_list = [{"x": 0.62, "y": 0.2, "w": 0.34, "h": 0.3}]
    harness.check("a wide photo, whose part the tool chooses, is left out", _list_notes(side_face_list, photo_size=(1600, 1200)) == [])
    harness.check("a tool that shows its photo small is left out", _list_notes(side_face_list, template="cell_wall") == [])
    harness.check("a wide video, which no phone cuts, is left out", _list_notes(side_face_list, resolution=(1920, 1080)) == [])


def test_what_the_frame_itself_cuts_counts_too():
    # a photo of 0.6 to 1 loses 3.1% of its width on each side in a frame of 0.5625 to 1
    harness.check("a face that is free of the band only on the whole photo is named",
                  len(_list_notes([{"x": 0.11, "y": 0.2, "w": 0.4, "h": 0.3}], photo_size=(1152, 1920))) == 1)
    harness.check("the same face on a photo of the frame's shape passes",
                  _list_notes([{"x": 0.11, "y": 0.2, "w": 0.4, "h": 0.3}]) == [])
