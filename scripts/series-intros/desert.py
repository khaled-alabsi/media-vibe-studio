"""The desert of the Stargate start intro as one 3D scene, rendered with Cycles on a clear sky.

    Blender -b -P desert.py -- <textures folder> <out folder> <frame,frame,...>     desert-<frame>.png

The sand, the stone door and the light on them are those of `../stargate-doorway/render_door.py`, so the intro and the
style's scenes are one desert: here nobody stands in it and nobody has walked it, sand is blown against the door's feet,
the light stands deep behind the door and reaches through the air and dust onto the sand, and the name rises out of that
light. The camera flies low over the ripples towards the door and comes to rest. The sky is left clear, for the photo of
the night sky that the page puts behind it.
The textures folder holds coast_sand_01_diff_2k.jpg, rock_face_03_diff_2k.jpg and eso-milky-way.jpg.
"""

import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "stargate-doorway")]
import parts  # noqa: E402
import render_door  # noqa: E402

NAME, FPS = "STARGATE", 30
NAME_WIDE_PX, NAME_FOOT_Y, NAME_TALLER = 840, 1500, 1.9
NAME_FROM_SECONDS, NAME_UP_SECONDS = 1.45, 0.5              # it rises out of the light and stands from about 1.9 s
FLIGHT_SECONDS = 2.3                                        # then the camera rests
FLIGHT_BACK, FLIGHT_LOW = 7.0, 0.55                         # metres: where the flight starts behind and below the rest
DRIFT_HIGH, DRIFT_WIDE = 0.5, 0.85                          # metres: the sand blown against each foot of the door
BEAM_WATTS = 5200                                           # the light through the door onto the sand
LIGHT_DEPTH = 1.6                                         # metres the light stands behind the middle of the stones

bare_sand_height = render_door.sand_height


def drifted_sand_height(x, y):
    height = bare_sand_height(x, y)
    foot_away = parts.DOOR_AWAY - 0.9
    for side in (-1, 1):
        foot_aside = side * (parts.DOOR_HALF + parts.PIER * 0.6)
        height += DRIFT_HIGH * np.exp(-(((x - foot_aside) / DRIFT_WIDE) ** 2) - ((y - foot_away) / DRIFT_WIDE) ** 2)

    return height


def deepen_the_light():
    """White far in the middle of the door, falling off to pale blue where it meets the stones."""
    nodes = bpy.data.materials["portal"].node_tree.nodes
    ramp = next(node for node in nodes if node.type == "VALTORGB").color_ramp
    ramp.elements[0].position, ramp.elements[0].color = 0.0, (1.0, 1.0, 1.0, 1)
    ramp.elements[1].position, ramp.elements[1].color = 1.0, (0.05, 0.11, 0.26, 1)
    ramp.elements.new(0.34).color = (0.62, 0.74, 1.0, 1)
    ramp.elements.new(0.66).color = (0.18, 0.31, 0.62, 1)
    next(node for node in nodes if node.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 3.6


def add_air():
    """Thin haze before the door, which shows the beam, and fine dust drifting in it."""
    haze = bpy.data.materials.new("haze")
    haze.use_nodes = True
    nodes, links = haze.node_tree.nodes, haze.node_tree.links
    nodes.remove(next(node for node in nodes if node.type == "BSDF_PRINCIPLED"))
    scatter = nodes.new("ShaderNodeVolumeScatter")
    scatter.inputs["Density"].default_value = 0.0018
    scatter.inputs["Anisotropy"].default_value = 0.55
    scatter.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1)
    links.new(scatter.outputs[0], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Volume"])
    parts.add_box((0, parts.DOOR_AWAY - 7.5, 4.0), (9.0, 13.0, 8.4), haze)
    glint = parts.make_glow("dust", (0.8, 0.88, 1.0), 2.2)
    chance = random.Random(91)
    mesh = bpy.data.meshes.new("mote")
    mesh.from_pydata([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [],
                     [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    mesh.materials.append(glint)
    mote_list = []
    for _ in range(420):
        mote = bpy.data.objects.new("mote", mesh)
        bpy.context.collection.objects.link(mote)
        away = chance.uniform(12, parts.DOOR_AWAY - 0.8)
        spread = 0.7 + (parts.DOOR_AWAY - away) * 0.13
        mote.location = (chance.gauss(0, spread * 0.6), away, abs(chance.gauss(0.6, 1.9)))
        mote.scale = (chance.choice((0.004, 0.005, 0.006, 0.011)),) * 3
        mote_list.append(mote)

    return mote_list


def add_name():
    away = parts.FOCAL_PX * parts.EYE_HIGH / (NAME_FOOT_Y - parts.HORIZON_Y)
    text = bpy.data.curves.new("name", "FONT")
    text.body, text.font = NAME, bpy.data.fonts.load(str(parts.FONT))
    text.align_x, text.align_y, text.size = "CENTER", "BOTTOM_BASELINE", 1.0
    thing = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(thing)
    thing.rotation_euler = (np.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    text.size = NAME_WIDE_PX * away / parts.FOCAL_PX / thing.dimensions.x
    text.extrude, text.bevel_depth, text.bevel_resolution = text.size * 0.12, text.size * 0.016, 3
    text.materials.append(parts.make_surface("letter", (0.80, 0.82, 0.86), 0.45, 0.30, grime=0.25, bump=0.2, grain=18))
    thing.scale = (1, NAME_TALLER, 1)
    thing.location = (0, away, -0.02)
    letters = bpy.data.collections.new("letters")
    bpy.context.scene.collection.children.link(letters)
    letters.objects.link(thing)
    # a light of their own on their faces, so they read at once; the gate's light catches their edges by itself
    for where, watts in (((1.8, away - 4.0, 2.6), 110), ((-2.4, away - 3.0, 1.2), 40)):
        before = set(bpy.context.scene.collection.all_objects)
        parts.add_area(Vector(where), (0, away, 0.45), watts, (0.95, 0.96, 1.0), 2.0, 1.2)
        lamp = next(iter(set(bpy.context.scene.collection.all_objects) - before))
        lamp.light_linking.receiver_collection = letters

    return thing


def ease(share):
    share = min(1.0, max(0.0, share))
    return share * share * (3 - 2 * share)


def main():
    textures, out, frames = sys.argv[sys.argv.index("--") + 1:]
    textures, out = Path(textures).resolve(), Path(out).resolve()
    render_door.sand_height = drifted_sand_height
    render_door.list_prints = lambda: []
    render_door.add_man = lambda *_given: None
    parts.PORTAL_DEPTH = LIGHT_DEPTH
    scene = render_door.build(textures, "a")
    for lamp in [thing for thing in scene.collection.objects if thing.type == "LIGHT" and thing.data.type == "AREA"]:
        bpy.data.objects.remove(lamp)                       # the light comes from behind the door, so it makes a path
    before = set(scene.collection.objects)
    parts.add_area((0, parts.DOOR_AWAY + 1.2, 4.2), (0, 9.0, 0.0), BEAM_WATTS,(0.82, 0.90, 1.0), parts.DOOR_HALF * 1.9, 6.0)
    beam = next(iter(set(scene.collection.objects) - before)).data
    parts.add_area((0, parts.DOOR_AWAY - 1.2, 3.0), (0, parts.DOOR_AWAY - 7, 0.0), 160,(0.75, 0.85, 1.0), 2.6, 3.0)
    parts.add_sun((0.9, -0.35, 0.45), 1.3, (0.62, 0.74, 1.0), 0.02)          # more moon on the stones' faces
    sand_only = bpy.data.collections.new("sand only")                         # the long bright path from the door to the eye
    scene.collection.children.link(sand_only)
    for ground in ("near", "middle"):
        sand_only.objects.link(bpy.data.objects[ground])
    for away, long, watts in ((17.0, 14.0, 230), (8.0, 10.0, 70)):
        before_path = set(scene.collection.objects)
        parts.add_area((0, away, 0.9), (0, away, 0.0), watts, (0.82, 0.90, 1.0), 1.3, long)
        next(iter(set(scene.collection.objects) - before_path)).light_linking.receiver_collection = sand_only
    # the sand flies past the camera from behind its place of rest too
    sand = bpy.data.materials["sand"]
    render_door.add_grid("behind", np.arange(-7.0, 7.02, 0.03), np.arange(-5.0, 2.61, 0.03), sand, drifted_sand_height)
    deepen_the_light()
    mote_list = add_air()
    name = add_name()
    camera = scene.camera
    rest_height, name_height = camera.location.z, name.location.z
    mote_home_list = [mote.location.copy() for mote in mote_list]
    scene.render.film_transparent = True
    scene.cycles.samples = 96
    scene.cycles.volume_bounces = 0
    scene.render.use_persistent_data = True
    for frame in [int(value) for value in frames.split(",")]:
        seconds = frame / FPS
        short = (1 - min(1.0, seconds / FLIGHT_SECONDS)) ** 2.2              # how much of the flight is left
        camera.location = (0, -FLIGHT_BACK * short, rest_height - FLIGHT_LOW * short)
        beam.energy = BEAM_WATTS *(0.45 + 0.55 * ease((seconds - 0.2) / 1.6))
        up = ease((seconds - NAME_FROM_SECONDS) / NAME_UP_SECONDS)
        name.location.z = name_height - (1 - up) * 1.2                       # out of the sand's light
        name.hide_render = up <= 0
        for number, (mote, home) in enumerate(zip(mote_list, mote_home_list)):
            mote.location = home + Vector((np.sin(seconds * 1.1 + number) * 0.05, 0, seconds * (0.02 + number % 7 * 0.008)))
        scene.render.filepath = str(out / f"desert-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)


main()
