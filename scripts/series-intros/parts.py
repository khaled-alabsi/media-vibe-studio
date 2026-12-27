"""The 3D parts of a series' start intro, rendered with Cycles on a clear ground, in the frame of the video (1080 x 1920).

    Blender -b -P parts.py -- name <"STAR TREK"> <name.png>
    Blender -b -P parts.py -- ship <folder> <frame,frame,...>     ship-<frame>.png and ship-<frame>.json (where its engines glow)
    Blender -b -P parts.py -- door <door.png>                     the stone door with its light
    Blender -b -P parts.py -- spill <spill.png>                   what the door's light lays on flat sand, to lay over the dunes

The ship and the door are our own design: no shape, emblem or mark of any series.
"""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

FRAME_WIDE, FRAME_HIGH = 1080, 1920
FPS, FRAME_COUNT = 30, 90
LENS_MM, SENSOR_MM = 45.0, 36.0
FOCAL_PX = LENS_MM / SENSOR_MM * FRAME_HIGH
FONT = Path(__file__).resolve().parents[2] / "assets/downloaded/fonts/Inter-Bold.ttf"
NAME_WIDE_PX = 840                                     # 120 px in from each side (constitution rule 8)
NAME_MIDDLE_Y = {"STAR TREK": 520, "STARGATE": 1385}   # above the planet; over the sand


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = FRAME_WIDE, FRAME_HIGH
    scene.render.film_transparent = True
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return scene


def add_camera(height=0.0, horizon_y=FRAME_HIGH / 2):
    camera = bpy.data.cameras.new("eye")
    camera.lens, camera.sensor_height, camera.sensor_fit = LENS_MM, SENSOR_MM, "VERTICAL"
    camera.shift_y = (horizon_y - FRAME_HIGH / 2) / FRAME_HIGH
    thing = bpy.data.objects.new("eye", camera)
    bpy.context.collection.objects.link(thing)
    thing.location, thing.rotation_euler = (0, 0, height), (math.pi / 2, 0, 0)
    bpy.context.scene.camera = thing
    return thing


def add_sun(towards, strength, colour, angle=0.01):
    light = bpy.data.lights.new("sun", "SUN")
    light.energy, light.color, light.angle = strength, colour, angle
    thing = bpy.data.objects.new("sun", light)
    bpy.context.collection.objects.link(thing)
    thing.rotation_euler = (-Vector(towards)).to_track_quat("-Z", "Y").to_euler()


def add_area(where, aim, watts, colour, size_x, size_y):
    light = bpy.data.lights.new("area", "AREA")
    light.energy, light.color, light.shape, light.size, light.size_y = watts, colour, "RECTANGLE", size_x, size_y
    thing = bpy.data.objects.new("area", light)
    bpy.context.collection.objects.link(thing)
    thing.location = where
    thing.rotation_euler = (Vector(aim) - Vector(where)).to_track_quat("-Z", "Y").to_euler()


def set_world(colour, strength):
    world = bpy.data.worlds.new("around")
    bpy.context.scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (*colour, 1)
    background.inputs["Strength"].default_value = strength


def make_surface(name, colour, metallic, roughness, *, grime=0.0, panels=0.0, bump=0.0, grain=40.0):
    """A surface with wear: patches of darker dirt, plates with seams between them, and a fine uneven relief."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    where = nodes.new("ShaderNodeNewGeometry")
    last_colour = nodes.new("ShaderNodeRGB")
    last_colour.outputs[0].default_value = (*colour, 1)
    last = last_colour.outputs[0]

    def darken(last, factor_socket, amount):
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        scale = nodes.new("ShaderNodeMath")
        scale.operation = "MULTIPLY"
        scale.inputs[1].default_value = amount
        links.new(factor_socket, scale.inputs[0])
        links.new(scale.outputs[0], mix.inputs["Factor"])
        links.new(last, mix.inputs["A"])
        mix.inputs["B"].default_value = (0.12, 0.11, 0.10, 1)
        return mix.outputs["Result"]

    height = None
    if panels:
        bricks = nodes.new("ShaderNodeTexBrick")
        turned = nodes.new("ShaderNodeVectorMath")
        turned.operation = "ADD"
        shear = nodes.new("ShaderNodeVectorMath")
        shear.operation = "MULTIPLY"
        shear.inputs[1].default_value = (0.0, 0.7, 0.0)
        links.new(where.outputs["Position"], shear.inputs[0])
        swap = nodes.new("ShaderNodeSeparateXYZ")
        links.new(where.outputs["Position"], swap.inputs[0])
        flat = nodes.new("ShaderNodeCombineXYZ")
        side = nodes.new("ShaderNodeMath")
        links.new(swap.outputs["Y"], side.inputs[0])
        links.new(swap.outputs["Z"], side.inputs[1])
        links.new(swap.outputs["X"], flat.inputs["X"])
        links.new(side.outputs[0], flat.inputs["Y"])
        links.new(flat.outputs[0], bricks.inputs["Vector"])
        bricks.inputs["Scale"].default_value = 1.0
        bricks.inputs["Brick Width"].default_value = 0.62
        bricks.inputs["Row Height"].default_value = 0.24
        bricks.inputs["Mortar Size"].default_value = 0.006
        bricks.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1)
        bricks.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1)
        bricks.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1)
        plate_tone = nodes.new("ShaderNodeRGBToBW")
        links.new(bricks.outputs["Color"], plate_tone.inputs[0])
        last = darken(last, plate_tone.outputs[0], panels)
        last = darken(last, bricks.outputs["Fac"], 0.85)
        seam = nodes.new("ShaderNodeMath")
        seam.operation = "SUBTRACT"
        seam.inputs[0].default_value = 1.0
        links.new(bricks.outputs["Fac"], seam.inputs[1])
        height = seam.outputs[0]
    if grime:
        patches = nodes.new("ShaderNodeTexNoise")
        patches.inputs["Scale"].default_value = 1.3
        patches.inputs["Detail"].default_value = 12
        patches.inputs["Roughness"].default_value = 0.7
        links.new(where.outputs["Position"], patches.inputs["Vector"])
        ramp = nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.45, 0.68
        links.new(patches.outputs["Fac"], ramp.inputs["Value"])
        last = darken(last, ramp.outputs["Result"], grime)
    links.new(last, shader.inputs["Base Color"])
    if bump:
        fine = nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = grain
        fine.inputs["Detail"].default_value = 8
        links.new(where.outputs["Position"], fine.inputs["Vector"])
        relief = nodes.new("ShaderNodeBump")
        relief.inputs["Strength"].default_value = bump
        relief.inputs["Distance"].default_value = 0.03
        links.new(fine.outputs["Fac"], relief.inputs["Height"])
        if height is not None:
            seams = nodes.new("ShaderNodeBump")
            seams.inputs["Strength"].default_value = 0.8
            seams.inputs["Distance"].default_value = 0.015
            links.new(height, seams.inputs["Height"])
            links.new(relief.outputs["Normal"], seams.inputs["Normal"])
            relief = seams
        links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    return material


def make_glow(name, colour, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Emission Color"].default_value = (*colour, 1)
    shader.inputs["Emission Strength"].default_value = strength
    return material


def add_solid(name, point_list, face_list, material, bevel=0.0, parent=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_list, [], face_list)
    mesh.update()
    mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    if bevel:
        edge = thing.modifiers.new("edge", "BEVEL")
        edge.width, edge.segments = bevel, 2
    if parent:
        thing.parent = parent
    return thing


def add_box(middle, size, material, bevel=0.0, parent=None):
    x, y, z = (part / 2 for part in size)
    point_list = [(dx * x, dy * y, dz * z) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    face_list = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    thing = add_solid("box", point_list, face_list, material, bevel, parent)
    thing.location = middle
    return thing


def add_tube(start, end, radius, material, sides=16, parent=None, end_radius=None):
    way = Vector(end) - Vector(start)
    end_radius = radius if end_radius is None else end_radius
    ring = [(math.cos(2 * math.pi * step / sides), math.sin(2 * math.pi * step / sides)) for step in range(sides)]
    point_list = [(radius * c, radius * s, 0) for c, s in ring] + [(end_radius * c, end_radius * s, way.length) for c, s in ring]
    face_list = [(step, (step + 1) % sides, sides + (step + 1) % sides, sides + step) for step in range(sides)]
    face_list += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    thing = add_solid("tube", point_list, face_list, material, 0.0, parent)
    thing.location = start
    thing.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    return thing


# ---------- the ship: a blunt head, a narrow waist held by girders, a broad engine block with side pods and four engines ----------
HULL = [  # along its length: x, half width, top, bottom
    (5.3, 0.36, 0.18, -0.16), (4.6, 0.80, 0.40, -0.34), (2.7, 0.88, 0.42, -0.38), (1.9, 0.40, 0.24, -0.22),
    (-0.7, 0.40, 0.26, -0.24), (-1.5, 1.08, 0.54, -0.48), (-3.5, 1.20, 0.58, -0.52), (-4.3, 1.00, 0.46, -0.42),
]


def hull_ring(x, half, top, bottom):
    return [(x, -half, 0.05), (x, -half * 0.62, top * 0.78), (x, -half * 0.22, top), (x, half * 0.22, top), (x, half * 0.62, top * 0.78),
            (x, half, 0.05), (x, half, -0.08), (x, half * 0.55, bottom), (x, -half * 0.55, bottom), (x, -half, -0.08)]


def hull_at(x):
    for (near_x, *near), (far_x, *far) in zip(HULL, HULL[1:]):
        if far_x <= x <= near_x:
            share = (near_x - x) / (near_x - far_x)
            return [a + (b - a) * share for a, b in zip(near, far)]
    return list(HULL[-1][1:])


def build_ship():
    ship = bpy.data.objects.new("ship", None)
    bpy.context.collection.objects.link(ship)
    plate = make_surface("plate", (0.42, 0.44, 0.47), 0.75, 0.42, grime=0.55, panels=0.35, bump=0.25, grain=55)
    dark = make_surface("dark", (0.11, 0.115, 0.125), 0.8, 0.5, grime=0.5, panels=0.3, bump=0.35, grain=30)
    pale = make_surface("pale", (0.62, 0.62, 0.60), 0.55, 0.38, grime=0.45, panels=0.2, bump=0.2, grain=60)
    mark = make_surface("mark", (0.36, 0.10, 0.04), 0.4, 0.45, grime=0.6, bump=0.3)
    warm, cold = make_glow("warm window", (1.0, 0.70, 0.35), 7.0), make_glow("cold window", (0.62, 0.80, 1.0), 6.0)
    fire = make_glow("engine", (0.35, 0.65, 1.0), 26.0)
    chance = random.Random(17)

    point_list, face_list, sides = [], [], 10
    for x, half, top, bottom in HULL:
        point_list += hull_ring(x, half, top, bottom)
    for part in range(len(HULL) - 1):
        for step in range(sides):
            a, b = part * sides + step, part * sides + (step + 1) % sides
            face_list.append((a, a + sides, b + sides, b))
    face_list += [tuple(range(sides)), tuple(reversed(range(len(point_list) - sides, len(point_list))))]
    add_solid("hull", point_list, face_list, plate, 0.018, ship)

    # the dark trench along each side, with its rows of windows
    for side in (-1, 1):
        for step in range(64):
            x = -4.0 + step * 0.12
            half, top, bottom = hull_at(x + 0.06)
            add_box((x + 0.06, side * (half - 0.005), -0.015), (0.125, 0.04, 0.10), dark, 0.0, ship)
            for row, height in enumerate((0.012, -0.04)):
                if x < 3.6 and chance.random() < (0.62 if row == 0 else 0.4):
                    add_box((x + 0.06, side * (half + 0.018), height), (0.045, 0.012, 0.018), warm if chance.random() < 0.75 else cold, 0.0, ship)

    # small machinery over the deck and the belly: boxes, pipes, hatches
    for _ in range(1500):
        x = chance.uniform(-4.1, 3.4)
        half, top, bottom = hull_at(x)
        across = chance.uniform(-0.6, 0.6)
        on_top = chance.random() < 0.72
        level = (top if abs(across) < 0.22 else top - (top * 0.22) * (abs(across) - 0.22) / 0.40) if on_top else bottom
        if not on_top and abs(across) > 0.55:
            continue
        length, width = chance.choice((0.04, 0.07, 0.11, 0.18, 0.30)), chance.choice((0.03, 0.05, 0.09, 0.14))
        high = chance.choice((0.012, 0.02, 0.035, 0.06)) * (1.0 if chance.random() < 0.96 else 2.4)
        material = chance.choices((plate, dark, pale, mark), weights=(55, 28, 15, 2))[0]
        add_box((x, across * half, level + (high / 2 - 0.006) * (1 if on_top else -1)), (length, width, high), material, 0.006, ship)
    for _ in range(90):
        x = chance.uniform(-3.9, 2.4)
        half, top, _bottom = hull_at(x)
        across = chance.uniform(-0.2, 0.2) * half
        add_tube((x, across, top + 0.015), (x + chance.uniform(0.25, 0.9), across, hull_at(min(5.0, x + 0.6))[1] + 0.015), 0.012, dark, 8, ship)

    # the girders that hold the waist, and the tanks between them
    for side in (-1, 1):
        for level in (0.30, -0.28):
            add_tube((2.4, side * 0.72, level), (-1.6, side * 0.84, level), 0.035, pale, 10, ship)
        for step in range(8):
            x = 2.1 - step * 0.48
            add_tube((x, side * 0.74, 0.30), (x - 0.48, side * 0.76, -0.28), 0.018, dark, 8, ship)
            add_tube((x, side * 0.74, -0.28), (x, side * 0.36, -0.05), 0.022, dark, 8, ship)
        for x in (1.0, 0.2, -0.6):
            add_tube((x, side * 0.55, 0.0), (x - 0.6, side * 0.55, 0.0), 0.17, pale, 16, ship)

    # a low bridge house on the head and another on the engine block, with windows and antennae
    for x, half_long, half_wide, low, high, material in ((3.7, 0.55, 0.30, 0.40, 0.58, pale), (-2.5, 0.75, 0.40, 0.55, 0.76, plate)):
        add_box((x, 0, (low + high) / 2), (half_long * 2, half_wide * 2, high - low), material, 0.07, ship)
        for side in (-1, 1):
            for step in range(int(half_long * 14)):
                if chance.random() < 0.7:
                    add_box((x - half_long + 0.1 + step * 0.135, side * (half_wide + 0.004), (low + high) / 2), (0.05, 0.012, 0.028), warm, 0.0, ship)
        for _ in range(40):
            add_box((x + chance.uniform(-half_long, half_long) * 0.9, chance.uniform(-half_wide, half_wide) * 0.85, high + 0.012),
                    (chance.uniform(0.04, 0.16), chance.uniform(0.03, 0.09), chance.uniform(0.015, 0.05)), chance.choice((plate, dark)), 0.005, ship)
    for x, y, tall in ((-2.8, 0.1, 0.7), (-3.05, -0.14, 0.45), (-2.55, 0.0, 0.28), (3.2, 0.0, 0.3), (-3.9, 0.5, 0.35)):
        add_tube((x, y, hull_at(x)[1]), (x, y, max(hull_at(x)[1], 0.76 if -3.2 < x < -1.8 else 0.0) + tall), 0.014, dark, 8, ship, 0.004)
    add_tube((5.3, 0, 0), (6.5, 0, 0), 0.022, dark, 8, ship, 0.004)

    # two side pods on short stubs, and the keel below
    for side in (-1, 1):
        add_box((-2.4, side * 1.42, -0.12), (1.3, 0.80, 0.12), dark, 0.03, ship)
        add_tube((-3.6, side * 1.92, -0.12), (-1.2, side * 1.92, -0.12), 0.24, plate, 12, ship)
        add_tube((-1.2, side * 1.92, -0.12), (-0.7, side * 1.92, -0.12), 0.24, pale, 12, ship, 0.07)
        for x in (-3.3, -2.8, -2.0, -1.5):
            add_tube((x, side * 1.92, -0.12), (x + 0.09, side * 1.92, -0.12), 0.265, dark, 12, ship)
    add_solid("keel", [(1.2, 0, -0.38), (-3.4, 0, -0.5), (-3.9, 0, -1.25), (-2.9, 0, -1.25), (1.2, 0.04, -0.38), (-3.4, 0.09, -0.5),
                       (-3.9, 0.05, -1.25), (-2.9, 0.05, -1.25)],
              [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (3, 2, 6, 7), (2, 1, 5, 6)], plate, 0.015, ship)

    engines = [(-4.42, -0.66, 0.02, 0.30), (-4.42, 0.66, 0.02, 0.30), (-3.66, -1.92, -0.12, 0.17), (-3.66, 1.92, -0.12, 0.17)]
    for x, y, z, radius in engines:
        add_tube((x + 0.32, y, z), (x - 0.12, y, z), radius * 0.92, dark, 24, ship, radius * 1.12)
        add_tube((x - 0.121, y, z), (x - 0.135, y, z), radius * 0.82, fire, 24, ship)
        for step in range(12):
            angle = 2 * math.pi * step / 12
            add_box((x + 0.05, y + math.cos(angle) * radius * 1.07, z + math.sin(angle) * radius * 1.07), (0.3, 0.03, 0.03), pale, 0.005, ship)
    return ship, [Vector((x - 0.14, y, z)) for x, y, z, _radius in engines]


def place_on_screen(screen_x, screen_y, away):
    return Vector(((screen_x - FRAME_WIDE / 2) * away / FOCAL_PX, away, -(screen_y - FRAME_HIGH / 2) * away / FOCAL_PX))


SHIP_FROM_SECONDS, SHIP_SECONDS = 0.45, 1.45


def ship_place(seconds):
    share = min(1.0, max(0.0, (seconds - SHIP_FROM_SECONDS) / SHIP_SECONDS))
    eased = 1 - (1 - share) ** 2.4
    late = max(0.0, seconds - SHIP_FROM_SECONDS - SHIP_SECONDS)
    start, end = place_on_screen(-520, 1150, 17.0), place_on_screen(600, 1400, 40.0)
    return start.lerp(end, eased) + (end - start) * 0.05 * late


def render_ship(folder, frame_list):
    scene = clear_scene()
    scene.cycles.samples = 64
    camera = add_camera()
    ship, engines = build_ship()
    set_world((0.05, 0.07, 0.12), 0.5)
    add_sun((0.9, -0.35, 0.45), 6.0, (1.0, 0.95, 0.86), 0.009)            # the sun on the right, as on the planet
    add_sun((0.3, -0.2, -1.0), 0.7, (1.0, 0.72, 0.45), 0.6)               # the planet's warm light from below
    add_sun((-0.8, 0.4, 0.5), 1.1, (0.45, 0.6, 1.0), 0.3)                 # a cool edge from behind
    ship.rotation_euler = Euler((math.radians(17), math.radians(-7), math.radians(33)), "XYZ")
    for frame in range(FRAME_COUNT):
        ship.location = ship_place(frame / FPS)
        ship.keyframe_insert("location", frame=frame)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.45
    for frame in frame_list:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        scene.render.filepath = str(folder / f"ship-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)
        glow_list = []
        for point in engines:
            seen = world_to_camera_view(scene, camera, ship.matrix_world @ point)
            glow_list.append([seen.x * FRAME_WIDE, (1 - seen.y) * FRAME_HIGH, 0.2 * FOCAL_PX / max(1.0, seen.z)])
        (folder / f"ship-{frame:03d}.json").write_text(json.dumps(glow_list), encoding="utf-8")


# ---------- the name, solid metal ----------
def add_sky_to_mirror():
    """Metal shows what is around it: a dark floor, a warm line at the horizon and a pale sky give the letters their gloss."""
    nodes, links = bpy.context.scene.world.node_tree.nodes, bpy.context.scene.world.node_tree.links
    where, apart, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], apart.inputs["Vector"])
    reach = nodes.new("ShaderNodeMapRange")
    reach.inputs["From Min"].default_value, reach.inputs["From Max"].default_value = -0.5, 0.5
    links.new(apart.outputs["Z"], reach.inputs["Value"])
    links.new(reach.outputs["Result"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.25, (0.02, 0.03, 0.07, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.95, (0.55, 0.65, 0.95, 1)
    for position, colour in ((0.44, (0.10, 0.11, 0.16, 1)), (0.52, (1.2, 0.85, 0.55, 1)), (0.60, (0.07, 0.09, 0.16, 1))):
        ramp.color_ramp.elements.new(position).color = colour
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])

def render_name(words, path):
    scene = clear_scene()
    add_camera()
    away = 40.0
    text = bpy.data.curves.new("name", "FONT")
    text.body = words.replace(" ", "\n")
    text.font = bpy.data.fonts.load(str(FONT))
    text.align_x, text.align_y, text.space_line, text.size = "CENTER", "CENTER", 0.86, 1.0
    thing = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(thing)
    thing.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    text.size = NAME_WIDE_PX * away / FOCAL_PX / thing.dimensions.x
    text.extrude, text.bevel_depth, text.bevel_resolution = text.size * 0.11, text.size * 0.014, 3
    text.offset = -text.size * 0.012
    text.materials.append(make_surface("letter", (0.72, 0.74, 0.78), 0.85, 0.34, grime=0.3, bump=0.18, grain=18))
    thing.location = place_on_screen(FRAME_WIDE / 2, NAME_MIDDLE_Y[words], away)
    set_world((0.0, 0.0, 0.0), 1.0)
    add_sky_to_mirror()
    add_sun((0.75, -0.6, 0.35), 1.6, (1.0, 0.90, 0.76), 0.05)
    add_sun((-0.5, -0.3, -0.6), 0.9, (0.45, 0.6, 1.0), 0.4)
    add_area(thing.location + Vector((-2, -9, 6)), thing.location, 320, (0.92, 0.95, 1.0), 14, 2)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ---------- the door: two stone piers and a lintel with real thickness, its light inside ----------
EYE_HIGH, HORIZON_Y = 1.6, 1050
DOOR_AWAY, DOOR_HALF, DOOR_HIGH, PIER = 25.6, 1.75, 8.0, 0.95
PORTAL_DEPTH = 0.75                                    # how far the light stands behind the middle of the stones


def rough_block(middle, size, material, chance):
    thing = add_box(middle, size, material)
    edge = thing.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments = 0.07, 2
    fine = thing.modifiers.new("fine", "SUBSURF")
    fine.subdivision_type, fine.levels, fine.render_levels = "SIMPLE", 5, 5
    for scale, strength in ((0.7, 0.09), (0.16, 0.035)):
        noise = bpy.data.textures.new("stone", "CLOUDS")
        noise.noise_scale, noise.noise_depth = scale, 4
        push = thing.modifiers.new("worn", "DISPLACE")
        push.texture, push.strength, push.mid_level, push.texture_coords = noise, strength, 0.5, "GLOBAL"
    thing.rotation_euler = (chance.uniform(-0.008, 0.008), chance.uniform(-0.008, 0.008), chance.uniform(-0.012, 0.012))


def build_door():
    stone = make_surface("stone", (0.34, 0.29, 0.23), 0.0, 0.8, grime=0.75, bump=1.0, grain=7)
    chance = random.Random(5)
    row_high = DOOR_HIGH / 6
    for side in (-1, 1):
        for row in range(6):
            wide = PIER * chance.uniform(0.95, 1.08)
            rough_block((side * (DOOR_HALF + wide / 2), DOOR_AWAY, row_high * (row + 0.5) - 0.15), (wide, 1.7, row_high - 0.035), stone, chance)
        rough_block((side * (DOOR_HALF + PIER * 0.62), DOOR_AWAY, 0.05), (PIER * 1.6, 2.3, 0.6), stone, chance)
    for part, share in ((-1, 0.36), (0, 0.28), (1, 0.36)):
        wide = (DOOR_HALF * 2 + PIER * 2.5) * share
        middle_x = part * (DOOR_HALF * 2 + PIER * 2.5) * 0.32
        rough_block((middle_x, DOOR_AWAY, DOOR_HIGH + 0.42 + (0.06 if part == 0 else 0)), (wide - 0.03, 1.95, 1.15), stone, chance)
    rough_block((0, DOOR_AWAY, DOOR_HIGH + 1.2), (DOOR_HALF * 2 + PIER * 3.0, 2.15, 0.34), stone, chance)


def make_portal():
    """The light in the door: steady smooth white, brightest deep in its middle. No swirl and no ripple on it, which would
    make it the gate of one series."""
    material = bpy.data.materials.new("portal")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    where = nodes.new("ShaderNodeNewGeometry")
    off_middle = nodes.new("ShaderNodeVectorMath")
    off_middle.operation = "SUBTRACT"
    off_middle.inputs[1].default_value = (0, DOOR_AWAY + PORTAL_DEPTH, DOOR_HIGH * 0.45)
    links.new(where.outputs["Position"], off_middle.inputs[0])
    measured = nodes.new("ShaderNodeVectorMath")                          # the distance, a door narrower than it is tall
    measured.operation = "MULTIPLY"
    measured.inputs[1].default_value = (1 / DOOR_HALF, 0, 2 / DOOR_HIGH)
    links.new(off_middle.outputs[0], measured.inputs[0])
    length = nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    links.new(measured.outputs[0], length.inputs[0])
    reach = nodes.new("ShaderNodeMapRange")
    reach.inputs["From Min"].default_value, reach.inputs["From Max"].default_value = 0.0, 1.35
    links.new(length.outputs["Value"], reach.inputs["Value"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    links.new(reach.outputs["Result"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.1, (1.0, 1.0, 1.0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 1.0, (0.36, 0.38, 0.42, 1)
    links.new(ramp.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = 1.3
    return material


def set_door_light():
    add_area((0, DOOR_AWAY - 0.2, DOOR_HIGH * 0.47), (0, 0, DOOR_HIGH * 0.2), 2600, (0.70, 0.84, 1.0), DOOR_HALF * 1.9, DOOR_HIGH * 0.95)


def render_door(path):
    scene = clear_scene()
    add_camera(EYE_HIGH, HORIZON_Y)
    scene.render.resolution_percentage = 200                              # the camera comes close to it
    scene.cycles.samples = 64
    build_door()
    wide, deep = DOOR_HALF + 0.3, DOOR_AWAY + PORTAL_DEPTH             # set back, so the stones' inner sides show its depth
    add_solid("light", [(-wide, deep, -0.1), (wide, deep, -0.1), (wide, deep, DOOR_HIGH + 0.3), (-wide, deep, DOOR_HIGH + 0.3)],
              [(0, 1, 2, 3)], make_portal())
    set_world((0.015, 0.025, 0.06), 1.0)
    add_sun((0.9, -0.35, 0.45), 4.0, (0.62, 0.74, 1.0), 0.02)             # the moon from the right
    add_sun((-0.8, -0.5, 0.15), 0.5, (1.0, 0.75, 0.55), 0.3)              # a last warm edge of the day on the left
    set_door_light()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render_spill(path):
    scene = clear_scene()
    add_camera(EYE_HIGH, HORIZON_Y)
    scene.cycles.samples = 64
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    sand = make_surface("sand", (0.8, 0.8, 0.8), 0.0, 1.0)
    add_solid("ground", [(-60, 4, 0), (60, 4, 0), (60, 80, 0), (-60, 80, 0)], [(0, 1, 2, 3)], sand)
    build_door()
    for thing in bpy.context.scene.objects:
        if thing.type == "MESH" and thing.name != "ground":
            thing.visible_camera = False                                   # only their shadows are wanted
    set_world((0, 0, 0), 0.0)
    set_door_light()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    what, *rest = sys.argv[sys.argv.index("--") + 1:]
    if what == "name":
        render_name(rest[0], Path(rest[1]).resolve())
    elif what == "ship":
        render_ship(Path(rest[0]).resolve(), [int(frame) for frame in rest[1].split(",")])
    elif what == "door":
        render_door(Path(rest[0]).resolve())
    elif what == "spill":
        render_spill(Path(rest[0]).resolve())
    else:
        raise SystemExit(f"unknown part {what}")


if __name__ == "__main__":                              # another scene script imports the door and its light
    main()
