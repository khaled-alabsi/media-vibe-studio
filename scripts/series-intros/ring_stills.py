"""Two stills of the Stargate intro's ring at night, for the videos' own scenes, on a clear sky.

    Blender -b -P ring_stills.py -- <textures folder> <out folder> <front,side>     ring-<view>.png

The ring, the sand, the sky's light, the mist in the ring and every lamp are those of `desert.py` at the intro's end,
with no sign on a stone and nobody there. `front` looks straight at the whole ring; `side` looks at it from the right.
The sky is left clear for the photo of the night sky.
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desert  # noqa: E402
import parts  # noqa: E402
import render_door  # noqa: E402

# metres of the camera from the ring's middle (aside, before), its height, and the picture row of its horizon
VIEW_DICT = {"front": ((0.0, 22.9), 1.0, 1136),
             "side": ((13.0, 22.5), 1.4, 1018)}


def build_view(textures, view):
    """The whole scene as one view's camera sees it."""
    (camera_aside, camera_before), camera_high, horizon_y = VIEW_DICT[view]
    scene = desert.build_desert(textures)
    desert.add_ring(textures, [])
    for fill, drift, _sheet in desert.add_mist():
        fill.default_value, drift.default_value = 1.0, 0.6
    # the ground at the right, which only the side view sees
    sand = bpy.data.objects["near"].data.materials[0]
    render_door.add_grid("side", np.arange(7.0, 18.0, 0.025), np.arange(-2.0, 16.02, 0.025), sand, desert.drifted_sand_height)
    desert.add_fill_lamps(scene)
    desert.add_stone_light(scene)
    desert.add_front_sand_light(scene)
    camera = scene.camera
    camera.location = (camera_aside, parts.DOOR_AWAY - camera_before, camera_high)
    camera.rotation_euler = (math.pi / 2, 0.0, math.atan2(camera_aside, camera_before))
    camera.data.shift_y = (horizon_y - parts.FRAME_HIGH / 2) / parts.FRAME_HIGH
    scene.render.film_transparent = True
    scene.cycles.samples = desert.SAMPLES
    scene.cycles.volume_bounces = 0

    return scene


def main():
    textures, out, views = sys.argv[sys.argv.index("--") + 1:]
    for view in views.split(","):
        scene = build_view(Path(textures).resolve(), view)
        scene.render.filepath = str(Path(out).resolve() / f"ring-{view}.png")
        bpy.ops.render.render(write_still=True)


main()
