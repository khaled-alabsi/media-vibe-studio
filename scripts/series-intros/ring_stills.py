"""Two stills of the Stargate intro's ring at night, for the videos' own scenes, on a clear sky.

    Blender -b -P ring_stills.py -- <textures folder> <out folder> <front,side>     ring-<view>.png

The ring, the sand, the sky's light and every lamp are those of `desert.py`, with no mark on a stone and the light inside
the still ring full. `front` looks straight at the whole ring with nobody there; `side` looks from the right past five
small dark figures who walk towards it. The sky is left clear for the photo of the night sky.
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desert  # noqa: E402
import parts  # noqa: E402
import render_door  # noqa: E402

# metres of the camera from the ring's middle (aside, before), its height, and the picture row of its horizon
VIEW_DICT = {"front": ((0.0, 22.9), 1.0, 1136),
             "side": ((13.0, 22.5), 1.4, 1018)}
FIGURE_HIGH = 1.15                                  # metres: about a fifth of the ring's height in the picture
# how far each figure stands from the side camera towards the ring, how far to the side, and the share of its stride
FIGURE_LIST = [(20.6, -2.5, 0.9), (19.6, -1.2, -0.7), (20.9, 0.0, 0.5), (19.4, 1.2, -1.0), (20.4, 2.5, 0.8)]

# one figure 1.75 m high seen from behind: its joints (aside, forward, up) with the body's half width there
JOINT_LIST = [((0.0, 0.0, 0.92), 0.15), ((0.0, 0.02, 1.22), 0.15), ((0.0, 0.03, 1.45), 0.2), ((0.0, 0.03, 1.55), 0.06),
              ((-0.11, 0.0, 0.88), 0.1), ((-0.13, 0.12, 0.48), 0.075), ((-0.14, 0.22, 0.04), 0.06),
              ((0.11, 0.0, 0.88), 0.1), ((0.13, -0.1, 0.5), 0.075), ((0.14, -0.3, 0.1), 0.06),
              ((-0.24, 0.02, 1.42), 0.075), ((-0.31, -0.06, 1.14), 0.05), ((-0.33, -0.1, 0.86), 0.04),
              ((0.24, 0.02, 1.42), 0.075), ((0.31, 0.06, 1.14), 0.05), ((0.33, 0.14, 0.88), 0.04)]
BONE_LIST = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 6), (0, 7), (7, 8), (8, 9), (2, 10), (10, 11), (11, 12), (2, 13),
             (13, 14), (14, 15)]


def add_figure(where, yaw, stride, material):
    """One plain dark walking figure with its back to the camera: no uniform, no helmet and nothing carried."""
    share = FIGURE_HIGH / 1.75
    turn = Matrix.Rotation(yaw, 3, "Z")
    point_list = []
    for (aside, forward, up), _half in JOINT_LIST:
        point_list.append(tuple(where + turn @ (Vector((aside, forward * stride, up)) * share)))
    mesh = bpy.data.meshes.new("figure")
    mesh.from_pydata(point_list, BONE_LIST, [])
    mesh.materials.append(material)
    thing = bpy.data.objects.new("figure", mesh)
    bpy.context.collection.objects.link(thing)
    thing.modifiers.new("body", "SKIN")
    for place, (_point, half) in enumerate(JOINT_LIST):
        skin = mesh.skin_vertices[0].data[place]
        skin.radius = (half * share, half * share * 0.75)
        skin.use_root = place == 0
    smooth = thing.modifiers.new("smooth", "SUBSURF")
    smooth.levels, smooth.render_levels = 2, 2
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.12 * share,
                                          location=where + Vector((0.0, 0.0, 1.66 * share)))
    bpy.context.object.data.materials.append(material)


def add_figures(camera_aside, camera_before, scene):
    """The five figures between the side camera and the ring, and the low light that throws their shadows towards it."""
    camera_place = Vector((camera_aside, parts.DOOR_AWAY - camera_before, 0.0))
    towards = Vector((-camera_aside, camera_before, 0.0)).normalized()
    across = Vector((towards.y, -towards.x, 0.0))
    yaw = math.atan2(camera_aside, camera_before)
    material = parts.make_surface("figure", (0.006, 0.007, 0.01), 0.0, 0.7)
    for away, aside, stride in FIGURE_LIST:
        where = camera_place + towards * away + across * aside
        ground = desert.drifted_sand_height(np.array([where.x]), np.array([where.y]))
        where.z = float(ground[0])
        add_figure(where=where, yaw=yaw, stride=stride, material=material)
    before = set(scene.collection.all_objects)
    parts.add_area((0.0, parts.DOOR_AWAY - 0.8, 1.7), tuple(camera_place + towards * 18.0), 420, (0.85, 0.92, 1.0), 0.5, 0.5)
    next(iter(set(scene.collection.all_objects) - before)).visible_camera = False


def build_view(textures, view):
    """The whole scene as one view's camera sees it."""
    (camera_aside, camera_before), camera_high, horizon_y = VIEW_DICT[view]
    scene = desert.build_desert(textures)
    desert.add_ring(textures, [])
    fill, drift, _sheet = desert.add_mist()
    fill.default_value, drift.default_value = 1.0, 0.6
    # the ground at the right, which only the side view sees
    sand = bpy.data.objects["near"].data.materials[0]
    render_door.add_grid("side", np.arange(7.0, 18.0, 0.025), np.arange(-2.0, 16.02, 0.025), sand, desert.drifted_sand_height)
    desert.add_fill_lamps(scene)
    desert.add_stone_light(scene)
    desert.add_front_sand_light(scene)
    for mote in desert.add_uneven_air():
        mote.hide_render = True
    camera = scene.camera
    camera.location = (camera_aside, parts.DOOR_AWAY - camera_before, camera_high)
    camera.rotation_euler = (math.pi / 2, 0.0, math.atan2(camera_aside, camera_before))
    camera.data.shift_y = (horizon_y - parts.FRAME_HIGH / 2) / parts.FRAME_HIGH
    if view == "side":
        add_figures(camera_aside, camera_before, scene)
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
