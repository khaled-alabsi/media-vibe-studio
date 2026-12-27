"""A scene can be filmed with add-ons of its own, laid on the film model behind the one that makes it fast."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import make_moving_scenes_pc

SCENE = {"id": "h3-run", "picture": "run", "prompt": "She runs.", "seconds": 5, "seed": 7}


def test_a_scene_with_no_add_on_is_filmed_with_the_fast_one_alone():
    settings = make_moving_scenes_pc._build_settings(scene=SCENE, folder=Path("films"))
    harness.check("one add-on", settings["activated_loras"] == [make_moving_scenes_pc.H3_LORA])
    harness.check("its strength", settings["loras_multipliers"] == "1.0")


def test_the_add_ons_of_a_scene_stand_behind_the_fast_one_with_their_strengths():
    add_on_list = [{"file": "skin.safetensors", "strength": 1.0}, {"file": "weight.safetensors", "strength": 0.4}]
    settings = make_moving_scenes_pc._build_settings(scene={**SCENE, "add_ons": add_on_list}, folder=Path("films"))
    harness.check("the files in their order",
                  settings["activated_loras"] == [make_moving_scenes_pc.H3_LORA, "skin.safetensors", "weight.safetensors"])
    harness.check("one strength for each", settings["loras_multipliers"] == "1.0 1.0 0.4")
