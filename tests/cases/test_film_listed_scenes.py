"""A filmed scene whose light flashes is filmed again, and its steadiest take is kept."""

import json
import sys
import tempfile
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import film_listed_scenes
import find_light_jumps

STEADY = find_light_jumps.LightRecord(largest_jump=0.4, flash_frames=[])


def _make_flash(largest_jump: float) -> find_light_jumps.LightRecord:
    return find_light_jumps.LightRecord(largest_jump=largest_jump, flash_frames=[28])


def _film_with(light_list: list[find_light_jumps.LightRecord],
               scene_extras: dict) -> tuple[list[int], str]:
    """Film one scene whose takes have the given light; give back the seeds that were filmed and the take that was kept."""

    seed_list = []
    kept_functions = (film_listed_scenes._film_take, film_listed_scenes.WORKS_FOLDER,
                      find_light_jumps.measure_light, find_light_jumps.describe_light)
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        scene = {"id": "h3-guard", "picture": "guard", "seed": 991, "prompt": "She boxes.", **scene_extras}
        (folder / "sport-style").mkdir()
        (folder / "sport-style" / "round-twelve.json").write_text(json.dumps({"ref_dir": folder_name, "scenes": [scene]}))

        def film_take(film: str, film_plan: dict, scene: dict, card_number: str) -> bool:
            seed_list.append(scene["seed"])
            (folder / "h3-guard.mp4").write_text(f"take {len(seed_list)}")
            return True

        film_listed_scenes._film_take = film_take
        film_listed_scenes.WORKS_FOLDER = folder
        find_light_jumps.measure_light = lambda clip_path: light_list[len(seed_list) - 1]
        find_light_jumps.describe_light = lambda clip_path: "light"
        try:
            harness.check("the scene is filmed", film_listed_scenes.film_scene(film="round-twelve", scene_id="h3-guard", card_number="0"))
            return seed_list, (folder / "h3-guard.mp4").read_text()
        finally:
            (film_listed_scenes._film_take, film_listed_scenes.WORKS_FOLDER,
             find_light_jumps.measure_light, find_light_jumps.describe_light) = kept_functions


def test_a_steady_scene_is_filmed_once():
    harness.check("one take", _film_with(light_list=[STEADY], scene_extras={}) == ([991], "take 1"))


def test_a_flashing_boxing_clip_is_filmed_again_defect():
    # A boxer flashed white in 40 of 124 frames, and only a person who looked at the clip saw it.
    # The queue now measures each clip's light and films it again with another seed.
    result = _film_with(light_list=[_make_flash(largest_jump=37.8), STEADY], scene_extras={})
    harness.check("a second take with another seed is kept", result == ([991, 10991], "take 2"))


def test_the_steadiest_of_three_flashing_takes_is_kept():
    light_list = [_make_flash(largest_jump=21.7), _make_flash(largest_jump=4.8), _make_flash(largest_jump=37.8)]
    result = _film_with(light_list=light_list, scene_extras={})
    harness.check("three takes, the steadiest is kept", result == ([991, 10991, 20991], "take 2"))


def test_lightning_that_is_meant_to_flash_is_filmed_once():
    result = _film_with(light_list=[_make_flash(largest_jump=6.5)], scene_extras={"light_changes": True})
    harness.check("one take", result == ([991], "take 1"))


def test_a_single_bright_frame_is_found_and_a_slow_change_is_not():
    harness.check("a bright frame", find_light_jumps.find_jumps(brightness=[20, 20, 58, 20, 20]).flash_frames == [1, 2, 3])
    harness.check("a slow change", find_light_jumps.find_jumps(brightness=[20, 24, 28, 32, 36]).flash_frames == [])
