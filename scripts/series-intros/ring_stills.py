"""Two stills of the Stargate intro's ring at night, for the videos' own scenes, on a clear sky.

    Blender -b -P ring_stills.py -- <textures folder> <out folder> <front,side>     ring-<view>.png

The ring, the sand, the sky's light and every lamp are those of `desert.py`, with no sign on a stone, nobody there and
soft mist of light inside the still ring. `front` looks straight at the whole ring; `side` looks at it from the right.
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
# the light in the ring for the stills, calmer than at the intro's end, so it reads as mist with depth
STILL_MIST_STRENGTH = (0.42, 1.0)
STILL_MIST_COLOUR_LIST = [(0.2, (0.95, 0.97, 1.0, 1)), (0.72, (0.60, 0.74, 0.95, 1)), (1.05, (0.22, 0.34, 0.58, 1))]
MIST_COVER = (0.58, 0.96)                           # how much of the sky the thinnest and the thickest patch hide
FILL_SHARE = 0.16                                   # how much of the intro's light from the ring falls on the sand


def thin_the_mist(sheet):
    """Let the sky show faintly through the thin patches of the mist, so the ring holds a haze and no solid disc."""
    nodes, links = sheet.data.materials[0].node_tree.nodes, sheet.data.materials[0].node_tree.links
    cloud = next(node for node in nodes if node.type == "TEX_NOISE")
    blend = next(node for node in nodes if node.type == "MIX_SHADER")
    cover = nodes.new("ShaderNodeMapRange")
    cover.interpolation_type = "SMOOTHSTEP"
    cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = 0.3, 0.7
    cover.inputs["To Min"].default_value, cover.inputs["To Max"].default_value = MIST_COVER
    links.new(cloud.outputs["Fac"], cover.inputs["Value"])
    links.new(cover.outputs["Result"], blend.inputs["Fac"])


def build_view(textures, view):
    """The whole scene as one view's camera sees it."""
    (camera_aside, camera_before), camera_high, horizon_y = VIEW_DICT[view]
    scene = desert.build_desert(textures)
    desert.add_ring(textures, [])
    desert.MIST_STRENGTH, desert.MIST_COLOUR_LIST = STILL_MIST_STRENGTH, STILL_MIST_COLOUR_LIST
    _fill, drift, sheet = desert.add_mist()
    drift.default_value = 0.6
    thin_the_mist(sheet)
    # the ground at the right, which only the side view sees
    sand = bpy.data.objects["near"].data.materials[0]
    render_door.add_grid("side", np.arange(7.0, 18.0, 0.025), np.arange(-2.0, 16.02, 0.025), sand, desert.drifted_sand_height)
    for light, full in desert.add_fill_lamps(scene):
        light.energy = full * FILL_SHARE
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
