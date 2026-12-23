"""A picture from space with a painted hole is refused by the build's project check, before the voice."""

import inspect
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

from cli import build_command
from services import studio_project_service

PICTURE_HEIGHT, PICTURE_WIDTH = 320, 180


def _list_refusals(flat_row_count: int,
                   template: str = "place_dive",
                   difference_count: int = 12) -> list[str]:
    """Give me the check's refusals of a scene whose picture is water in `difference_count` shades, its lowest rows painted flat."""

    noise_array = np.random.default_rng(seed=1).integers(low=0, high=difference_count, size=(PICTURE_HEIGHT, PICTURE_WIDTH, 1))
    picture_array = (np.array([12, 24, 48]) + noise_array).astype(np.uint8)
    picture_array[PICTURE_HEIGHT - flat_row_count:] = (24, 44, 77)
    scene = {"id": "s02-where", "title": "Where it is", "template": template,
             "data": {"pictures": [{"id": "w70", "src": "resource:sea.png", "width_km": 70}]}, "animations": []}
    with tempfile.TemporaryDirectory() as folder_name:
        Image.fromarray(picture_array).save(Path(folder_name) / "sea.png")

        return studio_project_service.list_flat_space_picture_refusals(project={"kind": "short", "scenes": [scene]},
                                                                       media_dir=Path(folder_name))


def test_a_picture_from_space_with_a_painted_wedge_is_refused_defect():
    # Defect: the fall onto an island crossed a flat blue wedge, a hole the map fills with paint over open sea, and only a look
    # at the finished video found it. Fix: the project check measures the area of one single colour before the voice.
    refusal_list = _list_refusals(flat_row_count=80)
    harness.check("a picture painted flat over a quarter of its area is refused by its name",
                  len(refusal_list) == 1 and "sea.png" in refusal_list[0] and "25%" in refusal_list[0], str(refusal_list))


def test_real_water_and_other_tools_are_not_refused():
    harness.check("open water with its small differences passes", _list_refusals(flat_row_count=0) == [], "")
    harness.check("a small flat part passes", _list_refusals(flat_row_count=30) == [], "")
    calm_list = _list_refusals(flat_row_count=0, difference_count=3)
    harness.check("calm open sea, a third of it one colour in single points, passes", calm_list == [], str(calm_list))
    harness.check("a picture of another tool is not measured", _list_refusals(flat_row_count=80, template="text_card") == [], "")


def test_the_build_asks_for_painted_space_pictures():
    source = inspect.getsource(build_command.cmd_build)
    harness.check("the build command runs the check", "list_flat_space_picture_refusals(project=project, media_dir=media_dir)" in source, "")
