"""The desert of the Stargate start intro as one 3D scene, rendered with Cycles.

    Blender -b -P desert.py -- <textures folder> <still.png> [STARGATE]     the name stands in the sand when it is given

The sand, the stone door, the sky and the light are those of `../stargate-doorway/render_door.py`, so the intro and the
style's scenes are one desert: here nobody stands in it, nobody has walked it, sand is blown against the door's feet, the
stars are fewer and dimmer beside the bright door, and the name stands large in the sand in the door's light.
The textures folder holds coast_sand_01_diff_2k.jpg, rock_face_03_diff_2k.jpg and eso-milky-way.jpg.
"""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "stargate-doorway")]
import parts  # noqa: E402
import render_door  # noqa: E402

PICTURE_PERCENT = 150                       # the camera comes close to the door
NAME_WIDE_PX, NAME_FOOT_Y, NAME_TALLER = 840, 1500, 1.9
DRIFT_HIGH, DRIFT_WIDE = 0.5, 0.85          # metres: the sand blown against each foot of the door

bare_sand_height = render_door.sand_height
dim_sky = render_door.set_sky


def drifted_sand_height(x, y):
    height = bare_sand_height(x, y)
    foot_away = parts.DOOR_AWAY - 0.9
    for side in (-1, 1):
        foot_aside = side * (parts.DOOR_HALF + parts.PIER * 0.6)
        height += DRIFT_HIGH * np.exp(-(((x - foot_aside) / DRIFT_WIDE) ** 2) - ((y - foot_away) / DRIFT_WIDE) ** 2)

    return height


def set_quiet_sky(assets, strength):
    dim_sky(assets, strength * 1.2)
    for node in bpy.context.scene.world.node_tree.nodes:
        if node.type == "GAMMA":
            node.inputs["Gamma"].default_value = 1.6            # fewer stars than in the style's stills stay to be seen


def add_name(words):
    away = parts.FOCAL_PX * parts.EYE_HIGH / (NAME_FOOT_Y - parts.HORIZON_Y)
    text = bpy.data.curves.new("name", "FONT")
    text.body, text.font = words, bpy.data.fonts.load(str(parts.FONT))
    text.align_x, text.align_y, text.size = "CENTER", "BOTTOM_BASELINE", 1.0
    thing = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(thing)
    thing.rotation_euler = (np.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    text.size = NAME_WIDE_PX * away / parts.FOCAL_PX / thing.dimensions.x
    text.extrude, text.bevel_depth, text.bevel_resolution = text.size * 0.12, text.size * 0.016, 3
    text.materials.append(parts.make_surface("letter", (0.62, 0.64, 0.68), 0.55, 0.32, grime=0.3, bump=0.2, grain=18))
    thing.scale = (1, NAME_TALLER, 1)
    thing.location = (0, away, -0.02)
    # the door stands behind the letters and lights their edges; a soft share of its light comes back onto their faces
    for where, watts in (((0, away + 2.2, 2.2), 90), ((-1.6, away - 3.0, 2.4), 45)):
        parts.add_area(Vector(where), (0, away, 0.4), watts, (0.85, 0.92, 1.0), 2.5, 1.0)


def main():
    value_list = sys.argv[sys.argv.index("--") + 1:]
    textures, still = Path(value_list[0]).resolve(), Path(value_list[1]).resolve()
    render_door.sand_height = drifted_sand_height
    render_door.set_sky = set_quiet_sky
    render_door.list_prints = lambda: []
    render_door.add_man = lambda *_given: None
    scene = render_door.build(textures, "a")
    parts.add_sun((0.9, -0.35, 0.45), 1.3, (0.62, 0.74, 1.0), 0.02)        # more moon on the stones' faces
    for node in bpy.data.materials["portal"].node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            node.inputs["Emission Strength"].default_value = 3.2           # the door outshines everything round it
    if len(value_list) > 2:
        add_name(value_list[2])
    scene.cycles.samples = 128
    scene.render.resolution_percentage = PICTURE_PERCENT
    scene.render.filepath = str(still)
    bpy.ops.render.render(write_still=True)


main()
