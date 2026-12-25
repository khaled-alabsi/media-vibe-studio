"""Draw a shot of the night train.

    Blender -b -P shots.py -- <shot> <output folder> <scale in percent> <first> <last> <step>

draws the frames <first> to <last> of a shot as pictures (30 a second). Each shot is a place of its own the train rides through.
"""

import json
import math
import random
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import role_things  # noqa: E402
import train_parts as parts  # noqa: E402

RATE = 30
SPEED = 15.0  # metres a second


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_up_picture(scale):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, scale
    scene.render.fps = RATE
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.eevee.taa_render_samples = 48
    scene.eevee.use_raytracing = True
    scene.eevee.volumetric_tile_size = "4"
    scene.eevee.volumetric_samples = 96
    scene.eevee.volumetric_start, scene.eevee.volumetric_end = 0.5, 160
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.28
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    return scene


def set_sky(low, high, strength=1.0):
    """Give the world a sky that goes from the horizon's colour to the colour above."""
    world = bpy.data.worlds.new("night")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, apart, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(where.outputs["Generated"], apart.inputs["Vector"])
    links.new(apart.outputs["Z"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[0].position = (*low, 1), 0.0
    ramp.color_ramp.elements[1].color, ramp.color_ramp.elements[1].position = (*high, 1), 0.45
    links.new(ramp.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = strength


def add_light(kind, energy, colour, place, aim=(0, 0, 0), size=1.0):
    from mathutils import Vector

    light = bpy.data.lights.new(kind, kind)
    light.energy, light.color = energy, colour
    if kind == "SUN":
        light.angle = math.radians(1.2)
    elif kind == "AREA":
        light.size = size
    else:
        light.shadow_soft_size = size
    thing = bpy.data.objects.new(kind, light)
    bpy.context.collection.objects.link(thing)
    thing.location = place
    thing.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    return thing


def add_camera(place, aim, lens):
    from mathutils import Vector

    camera = bpy.data.cameras.new("camera")
    camera.lens, camera.sensor_fit, camera.sensor_height, camera.clip_end = lens, "VERTICAL", 36, 3000
    thing = bpy.data.objects.new("camera", camera)
    bpy.context.collection.objects.link(thing)
    thing.location = place
    thing.rotation_euler = (Vector(aim) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = thing
    return thing


def make_gravel():
    """Return a surface of small broken stones, each with a shade and a slant of its own."""
    material = bpy.data.materials.new("gravel")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = nodes["Principled BSDF"]
    where, cell, shade, raise_node = (nodes.new(f"ShaderNode{kind}") for kind in ("TexCoord", "TexVoronoi", "ValToRGB", "Bump"))
    links.new(where.outputs["Object"], cell.inputs["Vector"])
    cell.inputs["Scale"].default_value = 11
    links.new(cell.outputs["Color"], shade.inputs["Fac"])
    shade.color_ramp.elements[0].color, shade.color_ramp.elements[1].color = (0.018, 0.017, 0.016, 1), (0.10, 0.093, 0.085, 1)
    links.new(shade.outputs["Color"], surface.inputs["Base Color"])
    links.new(cell.outputs["Distance"], raise_node.inputs["Height"])
    raise_node.invert = True
    raise_node.inputs["Strength"].default_value, raise_node.inputs["Distance"].default_value = 1.0, 0.09
    links.new(raise_node.outputs["Normal"], surface.inputs["Normal"])
    surface.inputs["Roughness"].default_value = 0.6
    return material


def add_track(surfaces, low, high, bed=True):
    ground = parts.make_vehicle("track")
    for side in (-0.76, 0.76):
        parts.add_box(ground, surfaces["steel"], (low, side - 0.035, -0.12), (high, side + 0.035, 0), 0)
        parts.add_box(ground, surfaces["iron"], (low, side - 0.075, -0.16), (high, side + 0.075, -0.1), 0)
    wood = parts.make_material("sleeper", (0.05, 0.035, 0.025), roughness=0.8, bump=0.6)
    for number in range(int((high - low) / 0.66)):
        parts.add_box(ground, wood, (low + number * 0.66, -1.3, -0.28), (low + number * 0.66 + 0.25, 1.3, -0.14), 0.02)
    if bed:
        stone = make_gravel()
        parts.add_box(ground, stone, (low, -2.2, -0.6), (high, 2.2, -0.2), 0)
        # the bed slopes down at both sides
        for side in (-1, 1):
            parts.add_arch(ground, stone, "X", (side * 2.2, -0.62), (0.9, 0.42), low, high, 0.4, angles=(0, 180), steps=2)
    parts.close_vehicle(ground)
    return ground


def make_steam_material():
    """Return a soft cloud: thick in its middle, torn at its edge, thinner as its thing's `age` grows."""
    material = bpy.data.materials.new("steam")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    where, noise, length = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    links.new(where.outputs["Object"], length.inputs[0])
    shift, about = nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeObjectInfo")
    shift.operation = "ADD"
    links.new(where.outputs["Object"], shift.inputs[0])
    links.new(about.outputs["Random"], shift.inputs[1])
    links.new(shift.outputs[0], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.9, 5
    # density = clamp(1 - length + (noise - 0.5) * 1.5) * colour alpha
    maths = {}
    for name, operation, second in (("centre", "SUBTRACT", 0.5), ("tear", "MULTIPLY", 1.9), ("body", "SUBTRACT", None), ("sum", "ADD", None), ("fade", "MULTIPLY", None),
                                    ("thick", "MULTIPLY", 1.0)):
        maths[name] = nodes.new("ShaderNodeMath")
        maths[name].operation = operation
        if second is not None:
            maths[name].inputs[1].default_value = second
    links.new(noise.outputs["Fac"], maths["centre"].inputs[0])
    links.new(maths["centre"].outputs[0], maths["tear"].inputs[0])
    maths["body"].inputs[0].default_value = 0.86
    links.new(length.outputs["Value"], maths["body"].inputs[1])
    links.new(maths["body"].outputs[0], maths["sum"].inputs[0])
    links.new(maths["tear"].outputs[0], maths["sum"].inputs[1])
    maths["sum"].use_clamp = True
    links.new(maths["sum"].outputs[0], maths["fade"].inputs[0])
    links.new(about.outputs["Alpha"], maths["fade"].inputs[1])
    links.new(maths["fade"].outputs[0], maths["thick"].inputs[0])
    cloud = nodes.new("ShaderNodeVolumePrincipled")
    cloud.inputs["Color"].default_value = (0.93, 0.93, 0.95, 1)
    cloud.inputs["Anisotropy"].default_value = 0.35
    links.new(maths["thick"].outputs[0], cloud.inputs["Density"])
    links.new(cloud.outputs[0], nodes["Material Output"].inputs["Volume"])
    return material


class Steam:
    """Puffs that leave the chimney, stay behind the train, grow, rise and thin out."""

    def __init__(self, count=26, every=1.25, thickness=2.6):
        self.every, self.thickness = every, thickness
        material = make_steam_material()
        self.puff_list = []
        for number in range(count):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.25)
            puff = bpy.context.object
            puff.data.materials.append(material)
            puff.visible_shadow = False
            self.puff_list.append(puff)

    def move(self, chimney_x, chimney_z=4.3, wind=-1.6):
        latest = math.floor(chimney_x / self.every)
        for number, puff in enumerate(self.puff_list):
            birth = latest - number
            chance = random.Random(birth * 31 + 7)
            behind = chimney_x - birth * self.every
            age = behind / SPEED
            size = 0.36 + 1.55 * (1 - math.exp(-age * 1.15)) + chance.uniform(-0.08, 0.14)
            puff.location = (birth * self.every + age * wind + chance.uniform(-0.15, 0.15), age * chance.uniform(-0.35, 0.5),
                             chimney_z + 2.6 * (1 - math.exp(-age * 1.6)) + chance.uniform(-0.12, 0.12))
            puff.scale = (size * 1.35, size, size)
            puff.rotation_euler = (chance.uniform(0, 6), chance.uniform(0, 6) + age * 0.5, chance.uniform(0, 6))
            puff.color = (1, 1, 1, self.thickness * math.exp(-age * 1.0) / max(0.6, size))


def build_train(surfaces, carriages):
    """Return a function that puts the whole train at a place, counted at the engine's middle."""
    engine, engine_wheels, move_rods = parts.build_engine(surfaces)
    follower_list = []
    for number in range(carriages):
        carriage, wheel_list = parts.build_carriage(surfaces, seed=number + 3)
        follower_list.append((carriage, wheel_list, -21.4 - number * 17.75))

    def place(x):
        engine.location.x = x
        parts.turn_wheels(engine_wheels, x)
        move_rods(x)
        for carriage, wheel_list, behind in follower_list:
            carriage.location.x = x + behind
            parts.turn_wheels(wheel_list, x)

    return place


def add_haze(thickness, colour=(0.75, 0.82, 1.0), height=120):
    """Fill the air with a thin mist, so far things grow pale and the lamps throw beams; under a wide open sky it needs more `height`, or its top edge shows."""
    # a box of mist: mist without an end would swallow the sky, the moon and the sun
    material = bpy.data.materials.new("haze")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    mist = nodes.new("ShaderNodeVolumePrincipled")
    mist.inputs["Color"].default_value = (*colour, 1)
    mist.inputs["Density"].default_value = thickness
    mist.inputs["Anisotropy"].default_value = 0.4
    links.new(mist.outputs[0], nodes["Material Output"].inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 40, 0))
    box = bpy.context.object
    box.scale = (420, 220, height)
    box.data.materials.append(material)
    box.visible_shadow = False
    return box


def add_plane(name, colour, height, roughness, wet=0.0, wave=0.0, wave_scale=1.0, stretch=(1, 1, 1), size=1600):
    """Add wide flat ground or water; `wet` lays puddles on it and `wave` ripples."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = (*colour, 1)
    surface.inputs["Roughness"].default_value = roughness
    where, squeeze = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    squeeze.inputs["Scale"].default_value = stretch
    links.new(where.outputs["Object"], squeeze.inputs["Vector"])
    if wet:
        patch, spread = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
        patch.inputs["Scale"].default_value, patch.inputs["Detail"].default_value = 0.42, 5
        spread.inputs["From Min"].default_value, spread.inputs["From Max"].default_value = 0.5 - wet * 0.12, 0.5 + wet * 0.1
        spread.inputs["To Min"].default_value, spread.inputs["To Max"].default_value = 0.04, roughness
        links.new(squeeze.outputs[0], patch.inputs["Vector"])
        links.new(patch.outputs["Fac"], spread.inputs["Value"])
        links.new(spread.outputs["Result"], surface.inputs["Roughness"])
        grain, raise_node, much = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump"), nodes.new("ShaderNodeMapRange")
        grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 7, 8
        much.inputs["From Min"].default_value, much.inputs["From Max"].default_value = 0.1, roughness
        links.new(squeeze.outputs[0], grain.inputs["Vector"])
        links.new(spread.outputs["Result"], much.inputs["Value"])
        links.new(much.outputs["Result"], raise_node.inputs["Strength"])
        raise_node.inputs["Distance"].default_value = 0.12
        links.new(grain.outputs["Fac"], raise_node.inputs["Height"])
        links.new(raise_node.outputs["Normal"], surface.inputs["Normal"])
    if wave:
        ripple, raise_node = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
        ripple.noise_dimensions = "4D"
        ripple.inputs["Scale"].default_value, ripple.inputs["Detail"].default_value = wave_scale, 4
        raise_node.inputs["Strength"].default_value, raise_node.inputs["Distance"].default_value = wave, 0.25
        links.new(squeeze.outputs[0], ripple.inputs["Vector"])
        links.new(ripple.outputs["Fac"], raise_node.inputs["Height"])
        links.new(raise_node.outputs["Normal"], surface.inputs["Normal"])
        material["ripple"] = ripple.name
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, height))
    bpy.context.object.data.materials.append(material)
    return material


def make_masonry(name, colour, block, joint=0.018, uneven=0.45):
    """Return a wall of stone blocks or bricks (`block`: how long and how high one is), each a little lighter or darker."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = nodes["Principled BSDF"]
    where, apart, along, flat = (nodes.new(f"ShaderNode{kind}") for kind in ("TexCoord", "SeparateXYZ", "Math", "CombineXYZ"))
    links.new(where.outputs["Object"], apart.inputs[0])
    links.new(apart.outputs["X"], along.inputs[0])
    links.new(apart.outputs["Y"], along.inputs[1])
    links.new(along.outputs[0], flat.inputs["X"])
    links.new(apart.outputs["Z"], flat.inputs["Y"])
    wall = nodes.new("ShaderNodeTexBrick")
    links.new(flat.outputs[0], wall.inputs["Vector"])
    wall.inputs["Color1"].default_value = (*[part * (1 + uneven) for part in colour], 1)
    wall.inputs["Color2"].default_value = (*[part * (1 - uneven) for part in colour], 1)
    wall.inputs["Mortar"].default_value = (*[part * 0.3 for part in colour], 1)
    wall.inputs["Scale"].default_value = 1
    wall.inputs["Brick Width"].default_value, wall.inputs["Row Height"].default_value = block
    wall.inputs["Mortar Size"].default_value = joint
    dirt, mixed = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMix")
    dirt.inputs["Scale"].default_value, dirt.inputs["Detail"].default_value = 0.8, 9
    links.new(where.outputs["Object"], dirt.inputs["Vector"])
    mixed.data_type, mixed.blend_type = "RGBA", "MULTIPLY"
    mixed.inputs["Factor"].default_value = 0.8
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.66
    ramp.color_ramp.elements[0].color = (0.22, 0.22, 0.24, 1)
    links.new(dirt.outputs["Fac"], ramp.inputs["Fac"])
    links.new(wall.outputs["Color"], mixed.inputs["A"])
    links.new(ramp.outputs["Color"], mixed.inputs["B"])
    links.new(mixed.outputs["Result"], surface.inputs["Base Color"])
    grain, sum_node, raise_node = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeBump")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 5 / block[1] * 0.4, 8
    links.new(where.outputs["Object"], grain.inputs["Vector"])
    sum_node.operation = "SUBTRACT"
    links.new(grain.outputs["Fac"], sum_node.inputs[0])
    links.new(wall.outputs["Fac"], sum_node.inputs[1])
    links.new(sum_node.outputs[0], raise_node.inputs["Height"])
    raise_node.inputs["Strength"].default_value, raise_node.inputs["Distance"].default_value = 0.8, 0.05 * min(1, block[1] / 0.4)
    links.new(raise_node.outputs["Normal"], surface.inputs["Normal"])
    surface.inputs["Roughness"].default_value = 0.8
    return material


def move_water(material, second):
    material.node_tree.nodes[material["ripple"]].inputs["W"].default_value = second * 0.55


def add_hills(name, colour, low, high, steps, height, seed, base=0.0, scale=0.012, shape=None, opening=None):
    """Add uneven land over a piece of ground; `shape` may change the height at a place, and `opening` leaves out a face by its corners."""
    from mathutils import Vector, noise

    material = parts.make_material(name, colour, roughness=0.95, bump=1.0)
    corner_list, face_list = [], []
    across, deep = steps
    for row in range(deep + 1):
        for column in range(across + 1):
            x, y = low[0] + (high[0] - low[0]) * column / across, low[1] + (high[1] - low[1]) * row / deep
            rise = noise.fractal(Vector((x * scale + seed, y * scale, seed)), 0.9, 2.1, 6) * height
            z = base + rise
            corner_list.append((x, y, shape(x, y, z) if shape else z))
    for row in range(deep):
        for column in range(across):
            corner = row * (across + 1) + column
            face = (corner, corner + 1, corner + across + 2, corner + across + 1)
            if not (opening and opening([corner_list[one] for one in face])):
                face_list.append(face)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corner_list, [], face_list)
    mesh.shade_smooth()
    mesh.materials.append(material)
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))
    return corner_list


def add_moon(place, size, colour=(1.0, 0.93, 0.78), strength=3.2):
    """Add a full moon with its dark seas."""
    material = bpy.data.materials.new("moon")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    glow, seas, ramp = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB")
    where = nodes.new("ShaderNodeTexCoord")
    links.new(where.outputs["Object"], seas.inputs["Vector"])
    seas.inputs["Scale"].default_value, seas.inputs["Detail"].default_value = 1.7, 7
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.38, (*[part * 0.42 for part in colour], 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.6, (*colour, 1)
    links.new(seas.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], glow.inputs["Color"])
    glow.inputs["Strength"].default_value = strength
    links.new(glow.outputs[0], nodes["Material Output"].inputs["Surface"])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=place)
    moon = bpy.context.object
    moon.scale = (size, size, size)
    moon.data.materials.append(material)
    moon.visible_shadow = False


def add_stars(count, seed, distance=900, low=0.08):
    chance, sky = random.Random(seed), parts.make_vehicle("stars")
    star = parts.make_material("star", (1, 1, 1), glow=(0.85, 0.9, 1.0), glow_strength=2.2)
    for _ in range(count):
        turn, up = chance.uniform(0.1, math.pi - 0.1), math.asin(chance.uniform(low, 0.95))
        place = (math.cos(turn) * math.cos(up) * distance, math.sin(turn) * math.cos(up) * distance, math.sin(up) * distance)
        parts.add_ball(sky, star, place, 0.42 + chance.random() ** 5 * 0.9)
    parts.close_vehicle(sky)


def add_stones(low, high, count, seed):
    """Lay loose stones along the track, near the viewer."""
    chance, bed = random.Random(seed), parts.make_vehicle("stones")
    stone = parts.make_material("stone", (0.075, 0.07, 0.066), roughness=0.55, bump=0.6)
    for _ in range(count * 4):
        y = chance.uniform(-3.1, 2.2)
        rise = -0.19 if y > -2.0 else -0.19 - (abs(y) - 2.0) * 0.4
        parts.add_lump(bed, stone, (chance.uniform(low, high), y, rise + chance.uniform(-0.03, 0.02)), chance.uniform(0.035, 0.075), chance)
    parts.close_vehicle(bed)


def add_house(town, surfaces, brick, slate, x, y, wide, deep, tall, chance):
    """Add a small house with a pitched roof, a chimney and windows, some of them lit."""
    parts.add_box(town, brick, (x, y, -1), (x + wide, y + deep, tall), 0)
    parts.add_arch(town, slate, "X", (y + deep / 2, tall - 0.05), (deep / 2 + 0.4, deep * 0.42), x - 0.2, x + wide + 0.2, 0.25, steps=2)
    parts.add_box(town, brick, (x + wide * 0.75, y + deep * 0.4, tall), (x + wide * 0.75 + 0.7, y + deep * 0.6, tall + deep * 0.6), 0)
    for floor in range(max(1, int(tall / 2.8))):
        for bay in range(max(1, int(wide / 2.4))):
            left, low = x + 0.7 + bay * 2.4, 0.9 + floor * 2.8
            pane = surfaces["window"] if chance.random() < 0.45 else surfaces["black"]
            parts.add_box(town, surfaces["cream"], (left - 0.1, y - 0.1, low - 0.1), (left + 1.1, y + 0.02, low + 1.6), 0)
            for part in range(4):
                parts.add_box(town, pane, (left + part % 2 * 0.52, y - 0.13, low + part // 2 * 0.77), (left + part % 2 * 0.52 + 0.47, y - 0.08, low + part // 2 * 0.77 + 0.71), 0)


def shot_mills(surfaces):
    """The train comes past at the edge of a mill town: chimneys and lit windows behind it, the engine close to the viewer, the ground wet."""
    set_sky((0.30, 0.13, 0.085), (0.012, 0.024, 0.075), 0.8)
    add_haze(0.0016, (1.0, 0.86, 0.76))
    add_plane("wet ground", (0.025, 0.023, 0.02), -0.6, 0.55, wet=1.0)
    add_track(surfaces, -160, 90)
    add_stones(-6, 26, 5200, 5)
    brick = make_masonry("brick", (0.13, 0.05, 0.034), (0.5, 0.17), 0.012)
    slate = parts.make_material("slate", (0.03, 0.033, 0.04), roughness=0.35, bump=0.5)
    pale = parts.make_material("dim window", (0.6, 0.5, 0.35), glow=(1.0, 0.55, 0.22), glow_strength=1.1)
    chance = random.Random(12)
    town = parts.make_vehicle("town")
    for number in range(8):
        x, y, wide, tall = -170 + number * 34 + chance.uniform(-4, 4), chance.uniform(62, 95), chance.uniform(20, 28), chance.uniform(15, 21)
        parts.add_box(town, brick, (x, y, -1), (x + wide, y + 14, tall), 0)
        parts.add_box(town, slate, (x - 0.4, y - 0.4, tall), (x + wide + 0.4, y + 14, tall + 0.6), 0)
        for floor in range(int((tall - 1) / 3.4)):
            for bay in range(int((wide - 1) / 1.9)):
                pane = chance.choices((surfaces["window"], pale, surfaces["black"]), (0.35, 0.3, 0.35))[0]
                left, low = x + 0.8 + bay * 1.9, 1.3 + floor * 3.4
                for part in range(6):
                    parts.add_box(town, pane, (left + part % 2 * 0.55, y - 0.07, low + part // 2 * 0.72), (left + part % 2 * 0.55 + 0.49, y + 0.1, low + part // 2 * 0.72 + 0.66), 0)
        chimney_x, top = x + wide * chance.uniform(0.2, 0.8), tall + chance.uniform(26, 48)
        parts.add_tube(town, brick, (chimney_x, y + 7, 0), (chimney_x, y + 7, top), 2.0, 1.15, sides=32)
        parts.add_ring(town, brick, (chimney_x, y + 7, top - 1.2), 1.25, 0.22, "Z", sides=32)
    for number in range(26):
        add_house(town, surfaces, brick, slate, -120 + number * 7.4, 30 + chance.uniform(0, 2), 7.2, 7, 5.6 + chance.uniform(-0.3, 0.5), chance)
    for x in (-32, -8, 16, 40):
        parts.add_tube(town, surfaces["iron"], (x, 5.2, -0.6), (x, 5.2, 4.6), 0.09, 0.06)
        parts.add_box(town, surfaces["lamp"], (x - 0.17, 5.03, 4.6), (x + 0.17, 5.37, 5.05), 0.02)
        add_light("POINT", 700, (1.0, 0.66, 0.34), (x, 5.2, 4.8), size=0.2)
    parts.close_vehicle(town)
    add_light("SUN", 1.4, (0.55, 0.68, 1.0), (-30, -26, 40), (0, 0, 0))
    add_light("AREA", 1500, (1.0, 0.66, 0.38), (13, -9, 7), (4, 0, 2), 1.6)
    add_light("AREA", 3600, (0.42, 0.58, 1.0), (0, 13, 9), (-3, 0, 2.5), 5)
    place, steam = build_train(surfaces, 3), Steam()
    camera = add_camera((10.2, -5.0, 0.75), (3.4, 0, 3.0), 25)

    def move(second):
        x = -12 + second * 9.5
        place(x)
        steam.move(x + 4.2)
        camera.location.x = 10.2 + second * 1.1

    return move, 2.6


def add_viaduct(stone, low, high, bay, foot, depth=2.3):
    """Add a stone bridge of round arches under the track."""
    bridge = parts.make_vehicle("viaduct")
    span = bay * 0.40
    parts.add_box(bridge, stone, (low, -depth - 0.25, -1.1), (high, depth + 0.25, -0.62), 0.03)
    for side in (-1, 1):
        parts.add_box(bridge, stone, (low, side * depth - 0.2, -0.62), (high, side * depth + 0.2, 0.35), 0.03)
        parts.add_box(bridge, stone, (low, side * depth - 0.28, 0.35), (high, side * depth + 0.28, 0.5), 0.03)
    for number in range(int((high - low) / bay) + 1):
        x = low + number * bay
        half = (bay - 2 * span) / 2
        parts.add_box(bridge, stone, (x - half, -depth, foot), (x + half, depth, -1.1 - span), 0.05)
        parts.add_box(bridge, stone, (x - half - 0.15, -depth - 0.15, -1.5 - span), (x + half + 0.15, depth + 0.15, -1.1 - span), 0.03)
        # the wall over each arch: steps cut to the round of the arch
        middle = x + bay / 2
        parts.add_arch(bridge, stone, "Y", (middle, -1.1 - span), (span + 0.35, span + 0.35), -depth - 0.1, depth + 0.1, 0.4, steps=30)
        for step in range(40):
            left = middle - bay / 2 + step * bay / 40
            away = abs(left + bay / 80 - middle)
            rise = math.sqrt(max(0, span ** 2 - away ** 2)) if away < span else 0
            parts.add_box(bridge, stone, (left, -depth, -1.1 - span + rise), (left + bay / 40, depth, -1.0), 0)
    parts.close_vehicle(bridge)


def add_firs(place_list, chance):
    wood = parts.make_material("fir", (0.008, 0.017, 0.012), roughness=0.95, bump=1.0)
    forest = parts.make_vehicle("forest")
    for x, y, z in place_list:
        tall = chance.uniform(7, 15)
        for step in range(7):
            low = z + tall * (0.08 + step * 0.13)
            parts.add_tube(forest, wood, (x, y, low), (x, y, low + tall * 0.24), tall * 0.17 * (1 - step / 7.6), 0.02, sides=9)
    parts.close_vehicle(forest)


def shot_valley(surfaces):
    """The train crosses a high stone viaduct over a misty valley, the full moon behind it."""
    set_sky((0.04, 0.075, 0.14), (0.004, 0.010, 0.034), 0.75)
    add_haze(0.0013, (0.7, 0.82, 1.0))
    add_stars(420, 3, low=0.2)
    add_moon((-215, 640, 335), 50)
    stone = make_masonry("viaduct stone", (0.20, 0.18, 0.15), (1.3, 0.55), 0.035)
    add_track(surfaces, -150, 150)
    add_viaduct(stone, -150, 150, 11, -46)

    def valley_shape(x, y, z):
        return z - 34 * math.exp(-((x + y * 0.12) / 62) ** 2) + max(0, y - 60) * 0.16

    corner_list = add_hills("hills", (0.014, 0.026, 0.02), (-330, -70), (330, 420), (150, 110), 26, 4.0, -12, shape=valley_shape)
    chance = random.Random(8)
    near = [corner for corner in corner_list if -30 < corner[1] < 200 and abs(corner[0]) < 170 and abs(corner[1]) > 6]
    add_firs([(x + chance.uniform(-2, 2), y + chance.uniform(-2, 2), z - 0.5) for x, y, z in chance.sample(near, min(520, len(near)))], chance)
    add_light("SUN", 2.6, (0.62, 0.76, 1.0), (60, 190, 120), (0, 0, 0))
    add_light("SUN", 0.5, (0.5, 0.62, 1.0), (-60, -120, 60), (0, 0, 0))
    place, steam = build_train(surfaces, 4), Steam(count=34, every=1.5, thickness=2.4)
    camera = add_camera((25, -47, -15), (5, 0, -1.5), 30)

    def move(second):
        x = -8 + second * 13
        place(x)
        steam.move(x + 4.2)
        camera.location.x = 25 + second * 1.5

    return move, 2.6


def shot_river(surfaces):
    """The train runs over a low bridge of an old town; its lit windows, the spire and the evening sky lie in the river."""
    set_sky((0.42, 0.16, 0.17), (0.03, 0.022, 0.10), 0.9)
    add_haze(0.0009, (1.0, 0.8, 0.86))
    water = add_plane("river", (0.004, 0.006, 0.012), -5.2, 0.03, wave=0.16, wave_scale=0.55, stretch=(0.45, 1.3, 1))
    stone = make_masonry("town stone", (0.23, 0.17, 0.12), (1.0, 0.4), 0.025)
    slate = parts.make_material("slate", (0.035, 0.03, 0.04), roughness=0.45, bump=0.5)
    add_track(surfaces, -150, 150)
    add_viaduct(stone, -150, 150, 9, -8)
    chance, town = random.Random(21), parts.make_vehicle("town")
    parts.add_box(town, stone, (-190, 58, -7), (190, 60, -2.6), 0)
    parts.add_box(town, stone, (-190, 60, -7), (190, 160, -2.8), 0)
    x = -120
    while x < 120:
        wide = chance.uniform(7, 11)
        tall = chance.uniform(6.5, 11)
        add_house(town, surfaces, stone, slate, x, 64 + chance.uniform(0, 5), wide, 9, tall, chance)
        x += wide + 0.3
    # the church: nave, tower and spire
    parts.add_box(town, stone, (-2, 84, -3), (26, 95, 15), 0)
    parts.add_arch(town, slate, "X", (89.5, 15), (6, 6.5), -2, 26, 0.3, steps=2)
    parts.add_box(town, stone, (-9, 85, -3), (-1, 93, 27), 0.1)
    parts.add_tube(town, slate, (-5, 89, 27), (-5, 89, 56), 4.9, 0.08, sides=8)
    for corner in ((-8.4, 85.6), (-1.6, 85.6)):
        parts.add_tube(town, stone, (*corner, 26), (*corner, 32), 0.7, 0.05, sides=8)
    for low in (12, 19):
        parts.add_box(town, surfaces["window"], (-5.8, 84.9, low), (-4.2, 84.98, low + 4), 0)
    for lamp_x in range(-90, 100, 15):
        parts.add_tube(town, surfaces["iron"], (lamp_x, 59, -2.6), (lamp_x, 59, 1.4), 0.09)
        parts.add_ball(town, surfaces["lamp"], (lamp_x, 59, 1.6), 0.3)
    parts.close_vehicle(town)
    add_light("SUN", 1.5, (1.0, 0.55, 0.42), (-120, 170, 38), (0, 0, 0))
    add_light("SUN", 0.8, (0.52, 0.5, 1.0), (30, -80, 50), (0, 0, 0))
    place, steam = build_train(surfaces, 3), Steam(thickness=2.2)
    camera = add_camera((9, -25, -3.7), (3.2, 0, 0.3), 27)

    def move(second):
        x = -7 + second * 11.5
        place(x)
        steam.move(x + 4.2)
        move_water(water, second)
        camera.location.x = 9 + second * 0.8

    return move, 2.6


def add_palm(grove, trunk, leaf, x, y, z, tall, chance):
    """Add one tall palm: a thin bent trunk with rings and a crown of hanging fronds made of single leaves."""
    lean, way = chance.uniform(0.6, 2.0), chance.uniform(0, math.tau)
    spot = lambda share: (x + math.cos(way) * lean * share ** 2, y + math.sin(way) * lean * share ** 2, z + tall * share)  # noqa: E731
    for step in range(16):
        parts.add_tube(grove, trunk, spot(step / 16), spot((step + 1.05) / 16), 0.2 - step * 0.005, 0.17 - step * 0.005, sides=12)
    top = spot(1)
    for number in range(30):
        turn, up, reach = number * 2.4 + chance.uniform(-0.2, 0.2), chance.uniform(-0.35, 1.25), chance.uniform(2.7, 3.7)
        before = top
        for step in range(1, 31):
            share = step / 30
            away, rise = reach * (share - 0.12 * share ** 2) * math.cos(up * 0.6), reach * (math.sin(up) * share - 1.05 * share ** 2.3)
            after = (top[0] + math.cos(turn) * away, top[1] + math.sin(turn) * away, top[2] + rise)
            parts.add_tube(grove, leaf, before, after, 0.035, 0.028, sides=5)
            size = (0.95 * math.sin(math.pi * min(1, share * 0.86 + 0.12)) ** 0.7 + 0.12) * chance.uniform(0.85, 1.1)
            for side in (-1, 1):
                hang, ahead = chance.uniform(0.25, 0.75), chance.uniform(0.45, 0.8)
                tip = (after[0] - math.sin(turn) * side * size * 0.7 + math.cos(turn) * size * ahead, after[1] + math.cos(turn) * side * size * 0.7 + math.sin(turn) * size * ahead,
                       after[2] - size * hang)
                half_way = tuple((one + other) / 2 + (0.06 * size if axis == 2 else 0) for axis, (one, other) in enumerate(zip(after, tip)))
                parts.add_tube(grove, leaf, after, half_way, 0.012, 0.04, sides=4)
                parts.add_tube(grove, leaf, half_way, tip, 0.04, 0.002, sides=4)
            before = after


def shot_palms(surfaces):
    """The train runs along the ocean in the last sun, palms between it and the viewer."""
    set_sky((1.0, 0.36, 0.10), (0.10, 0.045, 0.17), 1.0)
    add_haze(0.0007, (1.0, 0.72, 0.5))
    water = add_plane("ocean", (0.01, 0.012, 0.02), -2.6, 0.06, wave=0.34, wave_scale=0.5, stretch=(0.35, 1.5, 1), size=3000)
    add_moon((-430, 950, 78), 52, colour=(1.0, 0.42, 0.10), strength=5)
    sand = parts.make_material("sand", (0.16, 0.10, 0.06), roughness=0.9, bump=0.8)
    shore = parts.make_vehicle("shore")
    parts.add_box(shore, sand, (-260, -40, -4), (260, 6.5, -0.58), 0.3)
    parts.close_vehicle(shore)
    add_track(surfaces, -150, 150)
    add_stones(-25, 30, 2600, 9)
    chance, grove = random.Random(17), parts.make_vehicle("grove")
    trunk = parts.make_material("palm trunk", (0.06, 0.04, 0.028), roughness=0.9, bump=1.0)
    leaf = parts.make_material("palm leaf", (0.02, 0.045, 0.016), roughness=0.5)
    for x, y, tall in ((-9.5, 5.2, 11), (0.8, 5.0, 13.2), (8.6, 5.6, 10.4), (17, 5.2, 12), (-20, 5.4, 12.5), (27, 5.0, 11), (4.6, -6.6, 8.6), (-31, 5.2, 11.5)):
        add_palm(grove, trunk, leaf, x, y, -0.7, tall, chance)
    parts.close_vehicle(grove)
    add_light("SUN", 5.0, (1.0, 0.45, 0.16), (-430, 950, 78), (0, 0, 0))
    add_light("SUN", 0.9, (0.62, 0.5, 1.0), (30, -80, 60), (0, 0, 0))
    place, steam = build_train(surfaces, 3), Steam(thickness=1.9)
    camera = add_camera((12.8, -16.0, 6.0), (3.6, 0, 5.0), 27)

    def move(second):
        x = -9 + second * 11.5
        place(x)
        steam.move(x + 4.2)
        move_water(water, second)
        camera.location.x = 13.5 + second * 0.8

    return move, 2.6


def add_tower(town, surfaces, wall, dim, x, y, wide, deep, tall, chance):
    """Add a tower of a big city that steps back twice on its way up, with rows of windows, many of them lit."""
    low = -12
    for number, share in enumerate((0.62, 0.86, 1.0)):
        inset, top = number * wide * 0.12, tall * share
        parts.add_box(town, wall, (x + inset, y + inset, low), (x + wide - inset, y + deep - inset, top), 0.1)
        first = max(low, -4.4)
        for floor in range(int((top - first) / 3.2)):
            for bay in range(int((wide - 2 * inset - 1) / 2.0)):
                pane = chance.choices((surfaces["window"], dim, None), (0.34, 0.26, 0.4))[0]
                if pane:
                    left, foot = x + inset + 0.8 + bay * 2.0, first + 0.9 + floor * 3.2
                    parts.add_box(town, pane, (left, y + inset - 0.06, foot), (left + 1.15, y + inset + 0.1, foot + 1.75), 0)
        low = top
    # the shops at the street: wide lit panes under an awning
    for bay in range(int((wide - 1) / 4.2)):
        left = x + 0.7 + bay * 4.2
        for part in range(3):
            parts.add_box(town, surfaces["window"] if bay % 3 else dim, (left + part * 1.15, y - 0.08, -8.2), (left + part * 1.15 + 1.05, y + 0.1, -5.9), 0)
        parts.add_box(town, surfaces["iron"], (left - 0.2, y - 1.5, -5.75), (left + 3.6, y, -5.55), 0.02)
    if chance.random() < 0.5:
        parts.add_tube(town, surfaces["iron"], (x + wide / 2, y + deep / 2, tall), (x + wide / 2, y + deep / 2, tall + 14), 0.35, 0.04, sides=10)


def shot_city(surfaces):
    """The train runs on an iron railway high over a wet street, the lit towers of a big city behind it."""
    set_sky((0.30, 0.15, 0.13), (0.010, 0.018, 0.060), 0.8)
    add_haze(0.0014, (1.0, 0.84, 0.78), height=1400)
    add_plane("wet street", (0.014, 0.014, 0.016), -9.0, 0.3, wet=1.0)
    add_track(surfaces, -160, 160, bed=False)
    chance, town = random.Random(31), parts.make_vehicle("town")
    wall = make_masonry("tower stone", (0.105, 0.085, 0.075), (1.6, 0.7), 0.03)
    dim = parts.make_material("dim window", (0.6, 0.5, 0.35), glow=(1.0, 0.62, 0.30), glow_strength=1.4)
    for row, (near, least, most) in enumerate(((34, 16, 40), (70, 45, 92), (120, 80, 150))):
        x = -150 - row * 20
        while x < 160 + row * 20:
            wide = chance.uniform(13, 22)
            add_tower(town, surfaces, wall, dim, x, near + chance.uniform(0, 8), wide, chance.uniform(13, 20), chance.uniform(least, most), chance)
            x += wide + chance.uniform(1.5, 5)
    # the iron railway: girders with crossed bars, on pairs of riveted legs
    iron = parts.make_material("bridge iron", (0.035, 0.055, 0.052), metallic=0.4, roughness=0.42, grime=0.3, bump=0.25)
    for side in (-2.1, 2.1):
        for height in (-0.45, -2.0):
            parts.add_box(town, iron, (-160, side - 0.16, height - 0.13), (160, side + 0.16, height + 0.13), 0)
        for number in range(200):
            x = -160 + number * 1.6
            for one, other in ((-0.45, -2.0), (-2.0, -0.45)):
                parts.add_tube(town, iron, (x, side, one), (x + 1.6, side, other), 0.05, sides=6)
        for number in range(27):
            x = -156 + number * 12
            parts.add_box(town, iron, (x - 0.28, side - 0.28, -9), (x + 0.28, side + 0.28, -2.0), 0.03)
            parts.add_arch(town, iron, "Y", (x, -3.6), (2.6, 1.6), side - 0.1, side + 0.1, 0.16, angles=(0, 180), steps=14)
    # street lamps with a lantern each, on both pavements
    for x, y in [*((x, 9) for x in range(-90, 100, 18)), (-6.5, -8), (8.6, -8.6)]:
        parts.add_tube(town, surfaces["iron"], (x, y, -9), (x, y, -8.2), 0.2, 0.12)
        parts.add_tube(town, surfaces["iron"], (x, y, -8.2), (x, y, -4.9), 0.08, 0.06)
        parts.add_box(town, surfaces["lamp"], (x - 0.2, y - 0.2, -4.8), (x + 0.2, y + 0.2, -4.2), 0.03)
        parts.add_box(town, surfaces["iron"], (x - 0.27, y - 0.27, -4.9), (x + 0.27, y + 0.27, -4.8), 0.02)
        parts.add_tube(town, surfaces["iron"], (x, y, -4.2), (x, y, -3.85), 0.32, 0.03, sides=4)
        add_light("POINT", 420, (1.0, 0.68, 0.36), (x, y - 0.4, -4.5), size=0.25)
    parts.close_vehicle(town)
    add_light("SUN", 1.2, (0.55, 0.66, 1.0), (40, -70, 60), (0, 0, 0))
    front = add_light("AREA", 2600, (1.0, 0.70, 0.42), (8, -14, 3), (2, 0, 1), 4)
    front.data.volume_factor = 0  # it lights the train only: in the haze it drew a pale square on the sky
    place, steam = build_train(surfaces, 3), Steam(thickness=2.0)
    camera = add_camera((13, -21, -6.6), (3.0, 0, 3.2), 25)

    def move(second):
        x = -8 + second * 11.5
        place(x)
        steam.move(x + 4.2)
        camera.location.x = 13 + second * 1.0

    return move, 2.6


def find_ground(corner_list, x, y):
    """Return how high the land made by `add_hills` stands nearest to a place."""
    return min(corner_list, key=lambda corner: (corner[0] - x) ** 2 + (corner[1] - y) ** 2)[2]


def shot_desert(surfaces):
    """The train crosses a red desert in the last light: flat-topped rocks far behind it, tall cactuses near the viewer."""
    set_sky((0.95, 0.42, 0.20), (0.05, 0.07, 0.24), 0.9)
    add_haze(0.0008, (1.0, 0.72, 0.52), height=1400)
    add_track(surfaces, -160, 160)
    add_stones(-22, 30, 2600, 14)

    def table_rock(x, y, z):
        height = z
        for middle_x, middle_y, reach, top in ((-150, 330, 62, 78), (40, 400, 78, 96), (185, 300, 40, 62), (-20, 520, 60, 120)):
            away = math.hypot((x - middle_x) / 1.5, y - middle_y) + 7 * math.sin(x * 0.11) + 5 * math.sin(y * 0.17)
            foot = max(0, 1 - away / (reach * 1.9)) * top * 0.42
            height = max(height, z + foot, z + top if away < reach else -9)
        return height if abs(y) > 6 else -0.75

    corner_list = add_hills("red sand", (0.30, 0.095, 0.040), (-420, -60), (420, 640), (240, 220), 2.2, 6.0, -0.9, scale=0.03, shape=table_rock)
    near_list = [corner for corner in corner_list if abs(corner[0]) < 45 and -24 < corner[1] < 8]
    chance, plants = random.Random(41), parts.make_vehicle("plants")
    green = parts.make_material("cactus", (0.030, 0.062, 0.026), roughness=0.7, bump=0.9)
    # what lies before the viewer: broken red stones, round cactuses and dry grass
    stone = parts.make_material("red stone", (0.20, 0.070, 0.034), roughness=0.85, bump=0.9)
    straw = parts.make_material("dry grass", (0.34, 0.20, 0.075), roughness=0.9)
    for number in range(620):
        x, y = chance.uniform(-20, 26), chance.uniform(-15.5, -3.4)
        parts.add_lump(plants, stone, (x, y, find_ground(near_list, x, y)), 0.04 + chance.random() ** 4 * 0.2, chance)
    for number in range(150):
        x, y = chance.uniform(-20, 26), chance.uniform(-13.5, -3.6)
        foot = find_ground(near_list, x, y) - 0.1
        if number % 6 == 0:
            size = chance.uniform(0.2, 0.42)
            parts.add_ball(plants, green, (x, y, foot + size * 0.8), (size, size, size * 1.1))
            continue
        for _ in range(26):
            turn, lean, tall = chance.uniform(0, math.tau), chance.uniform(0.05, 0.34), chance.uniform(0.35, 0.75)
            parts.add_tube(plants, straw, (x + math.cos(turn) * 0.05, y + math.sin(turn) * 0.05, foot),
                           (x + math.cos(turn) * lean, y + math.sin(turn) * lean, foot + tall), 0.012, 0.002, sides=4)
    for x, y, tall in ((11.8, -10.4, 4.9),(4.4, -9.0, 3.6), (-12, 9, 6.5), (20, 13, 6), (-30, 18, 6.8), (34, 24, 6.5), (6, 30, 7)):
        for turn in range(12):
            angle = turn / 12 * math.tau
            parts.add_tube(plants, green, (x + math.cos(angle) * 0.2, y + math.sin(angle) * 0.2, -1), (x + math.cos(angle) * 0.17, y + math.sin(angle) * 0.17, tall - 1), 0.085, 0.07, sides=8)
        parts.add_ball(plants, green, (x, y, tall - 1), (0.25, 0.25, 0.3))
        for side in (-1, 1):
            height, out = tall * chance.uniform(0.36, 0.55) - 1, 0.95
            parts.add_tube(plants, green, (x, y, height), (x + side * out, y, height + 0.18), 0.17, sides=14)
            parts.add_ball(plants, green, (x + side * out, y, height + 0.18), 0.18)
            parts.add_tube(plants, green, (x + side * out, y, height + 0.18), (x + side * out, y, height + tall * 0.3), 0.18, 0.15, sides=14)
            parts.add_ball(plants, green, (x + side * out, y, height + tall * 0.3), (0.155, 0.155, 0.2))
    wood = parts.make_material("pole", (0.05, 0.032, 0.02), roughness=0.85, bump=0.6)
    for number in range(12):
        x = -150 + number * 27
        parts.add_tube(plants, wood, (x, 6.4, -1), (x, 6.4, 7.6), 0.14, 0.1, sides=12)
        for height in (6.3, 7.1):
            parts.add_box(plants, wood, (x - 0.07, 5.5, height), (x + 0.07, 7.3, height + 0.14), 0.01)
            for side in (5.6, 7.2):
                parts.add_tube(plants, surfaces["iron"], (x, side, height + 0.2), (x + 27, side, height + 0.2), 0.014, sides=5)
    parts.close_vehicle(plants)
    add_light("SUN", 5.2, (1.0, 0.50, 0.22), (-260, -120, 62), (0, 0, 0))
    add_light("SUN", 0.8, (0.5, 0.55, 1.0), (60, -60, 80), (0, 0, 0))
    place, steam = build_train(surfaces, 3), Steam(thickness=2.0)
    camera = add_camera((11.5, -17.5, 1.7), (3.0, 0, 5.6), 25)

    def move(second):
        x = -9 + second * 11.5
        place(x)
        steam.move(x + 4.2)
        camera.location.x = 11.5 + second * 0.9

    return move, 2.6


def add_near_fir(forest, needles, snow, x, y, z, tall, chance):
    """Add one fir near enough to see its branches: rings of single hanging branches with twigs, snow lying along each branch."""
    thick = tall / 1.9  # the branches' thickness below is that of a fir of 1.9 metres
    parts.add_tube(forest, needles, (x, y, z - 0.2), (x, y, z + tall), 0.05 * thick, 0.01, sides=8)
    for ring in range(15):
        share = ring / 15
        height, reach = z + tall * (0.10 + 0.86 * share), tall * 0.34 * (1 - share) ** 0.85 + 0.05
        for number in range(13):
            turn, far = (number + ring * 0.38) / 13 * math.tau + chance.uniform(-0.12, 0.12), reach * chance.uniform(0.82, 1.1)
            way = (math.cos(turn), math.sin(turn))
            tip = (x + way[0] * far, y + way[1] * far, height - far * chance.uniform(0.28, 0.48))
            parts.add_tube(forest, needles, (x, y, height), tip, 0.022 * thick, 0.006 * thick, sides=5)
            for step in (0.35, 0.55, 0.75, 0.92):
                at = tuple(start + (end - start) * step for start, end in zip((x, y, height), tip))
                for side in (-1, 1):
                    size = far * (1.12 - step) * 0.52
                    twig = (at[0] + (way[0] * 0.6 - way[1] * side) * size, at[1] + (way[1] * 0.6 + way[0] * side) * size, at[2] - size * 0.35)
                    parts.add_tube(forest, needles, at, twig, 0.016 * thick, 0.004 * thick, sides=4)
                    parts.add_tube(forest, snow, (at[0], at[1], at[2] + 0.016 * thick), (twig[0], twig[1], twig[2] + 0.014 * thick), 0.019 * thick, 0.006 * thick, sides=5)
            parts.add_tube(forest, snow, (x, y, height + 0.02 * thick), (tip[0], tip[1], tip[2] + 0.02 * thick), 0.026 * thick, 0.010 * thick, sides=6)


def shot_snow(surfaces):
    """The train ploughs through deep snow in a blue evening, firs heavy with snow on both sides and white mountains behind."""
    set_sky((0.30, 0.27, 0.42), (0.020, 0.045, 0.14), 0.9)
    add_haze(0.0016, (0.82, 0.88, 1.0))
    add_stars(260, 5, low=0.35)
    add_track(surfaces, -160, 160, bed=False)

    def land(x, y, z):
        if abs(y) < 2.1:
            return -0.24
        if y < 0:  # the viewer's side lies lower, so the wheels stand free
            return -0.35 - min(1, (abs(y) - 2.1) / 2.5) * 0.35 + (z - 0.7) * 0.4
        return min(z, -0.1 + (abs(y) - 2.1) * 0.5) + max(0, y - 70) * 0.42 * (1 + 0.5 * math.sin(x * 0.021) + 0.3 * math.sin(x * 0.047 + 1))

    corner_list = add_hills("snow", (0.62, 0.68, 0.80), (-300, -60), (300, 420), (260, 300), 3.0, 9.0, 0.7, scale=0.03, shape=land)
    chance, forest = random.Random(23), parts.make_vehicle("snow forest")
    fir = parts.make_material("fir", (0.010, 0.022, 0.017), roughness=0.95, bump=1.0)
    white = parts.make_material("snow on a branch", (0.66, 0.72, 0.84), roughness=0.8, bump=0.6)
    near = [corner for corner in corner_list if 10 < corner[1] < 150 and abs(corner[0]) < 130]
    near_list = [corner for corner in corner_list if abs(corner[0]) < 45 and -20 < corner[1] < 0]
    for x, y, tall in ((10.6, -6.0, 1.9), (5.6, -6.6, 1.5), (4.4, -5.7, 2.2), (14.2, -5.8, 1.7), (0.4, -5.4, 2.0)):
        add_near_fir(forest, fir, white, x, y, find_ground(near_list, x, y), tall, chance)
    for x, y, z in [*chance.sample(near, 210), (-13, 7.5, 0.8), (24, 8.5, 0.8)]:
        tall = chance.uniform(7, 14) if y > 9 else chance.uniform(5.5, 7.5)
        if y < 40 and abs(x) < 45:
            add_near_fir(forest, fir, white, x, y, z - 0.4, tall, chance)
            continue
        for step in range(10):
            # each ring of branches hangs a little askew, its snow lying on top and the dark needles showing only under it
            low, wide = z - 0.4 + tall * (0.08 + step * 0.092), tall * 0.18 * (1 - step / 10.8) * chance.uniform(0.86, 1.1)
            aside = (x + chance.uniform(-0.09, 0.09) * wide, y + chance.uniform(-0.09, 0.09) * wide)
            parts.add_tube(forest, fir, (*aside, low), (x, y, low + tall * 0.17), wide, 0.02, sides=11)
            parts.add_tube(forest, white, (*aside, low + tall * 0.009), (x, y, low + tall * 0.19), wide * chance.uniform(0.95, 1.0), 0.02, sides=11)
    # a fence with snow on its rails, and clods the plough threw
    wood = parts.make_material("fence", (0.055, 0.036, 0.024), roughness=0.85, bump=0.7)
    before = None
    for number in range(28):
        x, y = -24 + number * 2.1, -4.3 + math.sin(number * 0.7) * 0.12
        foot = find_ground(near_list, x, y)
        parts.add_tube(forest, wood, (x, y, foot - 0.3), (x + chance.uniform(-0.05, 0.05), y, foot + 0.95), 0.07, 0.06, sides=9)
        parts.add_ball(forest, white, (x, y, foot + 0.97), (0.11, 0.11, 0.08))
        if before:
            for height in (0.4, 0.75):
                one, other = (before[0], before[1], before[2] + height), (x, y, foot + height)
                parts.add_tube(forest, wood, one, other, 0.045, sides=7)
                parts.add_tube(forest, white, (one[0], one[1], one[2] + 0.04), (other[0], other[1], other[2] + 0.04), 0.036, sides=7)
        before = (x, y, foot)
    for _ in range(420):
        x, y = chance.uniform(-22, 28), -2.3 - chance.random() ** 1.6 * 7
        parts.add_lump(forest, white, (x, y, find_ground(near_list, x, y)), 0.025 + chance.random() ** 3 * 0.06, chance)
    parts.close_vehicle(forest)
    add_light("SUN", 2.2, (0.62, 0.74, 1.0), (-70, -60, 90), (0, 0, 0))
    add_light("SUN", 1.3, (1.0, 0.62, 0.52), (150, 260, 40), (0, 0, 0))
    add_light("AREA", 1500, (1.0, 0.66, 0.38), (12, -9, 6), (4, 0, 2), 2)
    place, steam = build_train(surfaces, 3), Steam(thickness=2.4)
    camera = add_camera((11.6, -11.5, 2.4), (3.4, 0, 3.4), 25)

    def move(second):
        x = -10 + second * 10.5
        place(x)
        steam.move(x + 4.2)
        camera.location.x = 11.6 + second * 1.0

    return move, 2.6


def shot_tunnel(surfaces):
    """The last carriages roll into a dark tunnel in the rock, and the red lamp at the end goes out of sight."""
    set_sky((0.035, 0.06, 0.12), (0.004, 0.009, 0.03), 0.9)
    mist = add_haze(0.0022, (0.75, 0.84, 1.0))
    mist.location.x, mist.scale.x = 14.0 - 100, 200  # it ends at the tunnel's mouth, so the inside stays black
    add_stars(260, 5, low=0.25)
    rock = make_masonry("portal stone", (0.17, 0.155, 0.135), (1.0, 0.42), 0.03)
    add_plane("wet ground", (0.022, 0.022, 0.021), -0.6, 0.5, wet=0.8)
    add_track(surfaces, -120, 60)
    add_stones(-22, 14, 4200, 6)
    wall_x = 14.0
    portal = parts.make_vehicle("portal")
    parts.add_arch(portal, rock, "X", (0, 2.6), (3.6, 3.4), wall_x - 0.5, wall_x + 1.0, 0.75, steps=40)
    parts.add_arch(portal, surfaces["black"], "X", (0, 2.6), (3.0, 2.8), wall_x + 0.2, wall_x + 60, 0.2, steps=40)
    for side in (-1, 1):
        low, high = sorted((side * 2.85, side * 3.6))
        parts.add_box(portal, rock, (wall_x - 0.5, low, -0.6), (wall_x + 1.0, high, 2.6), 0.04)
        low, high = sorted((side * 2.85, side * 3.05))
        parts.add_box(portal, surfaces["black"], (wall_x, low, -0.6), (wall_x + 60, high, 2.65), 0)
        low, high = sorted((side * 5.0, side * 6.4))
        parts.add_box(portal, rock, (wall_x - 1.0, low, -0.6), (wall_x + 1.0, high, 8.6), 0.06)
        parts.add_box(portal, rock, (wall_x - 1.2, low - 0.2, 8.6), (wall_x + 1.0, high + 0.2, 9.1), 0.06)
    parts.add_box(portal, surfaces["black"], (wall_x + 58, -4, -1), (wall_x + 59, 4, 7), 0)
    for step in range(60):
        left = -5.2 + step * 10.4 / 60
        away = abs(left + 10.4 / 120)
        low = 2.6 + 3.3 * math.sqrt(max(0, 1 - (away / 3.5) ** 2)) if away < 3.5 else -0.6
        parts.add_box(portal, rock, (wall_x, left, low), (wall_x + 0.9, left + 10.4 / 60, 8.0), 0)
    parts.add_box(portal, rock, (wall_x - 0.35, -5.4, 7.6), (wall_x + 1.0, 5.4, 8.2), 0.05)
    parts.add_box(portal, rock, (wall_x - 0.1, -5.4, 8.2), (wall_x + 1.0, 5.4, 9.0), 0.05)
    parts.add_tube(portal, surfaces["iron"], (wall_x - 1.0, -5.7, 5.0), (wall_x - 1.7, -5.7, 5.3), 0.05)
    parts.add_box(portal, surfaces["lamp"], (wall_x - 1.85, -5.85, 4.75), (wall_x - 1.55, -5.55, 5.2), 0.03)
    parts.close_vehicle(portal)
    add_light("POINT", 900, (1.0, 0.6, 0.28), (wall_x - 1.9, -5.9, 4.9), size=0.15)

    def rock_shape(x, y, z):
        far = max(0, x - wall_x - 0.4)
        side = max(0, abs(y) - 6.0)
        height = z * min(1, far / 12) + min(16, far * 0.55) + 8.0
        if x < wall_x + 0.3:
            return -8
        return max(height, 8.6) if abs(y) < 6.5 else height + side * 0.1

    corner_list = add_hills("rock", (0.05, 0.052, 0.055), (wall_x - 0.4, -110), (wall_x + 90, 130), (90, 220), 9, 7.0, 0, scale=0.05, shape=rock_shape,
                            opening=lambda corners: any(abs(y) < 4.5 for _, y, _ in corners) and min(z for _, _, z in corners) < 0)
    chance = random.Random(3)
    high_list = [corner for corner in corner_list if corner[0] > wall_x + 7 and corner[2] > 9]
    add_firs([(x, y, z - 0.6) for x, y, z in chance.sample(high_list, 240)], chance)
    add_light("SUN", 1.7, (0.55, 0.7, 1.0), (-60, -50, 70), (0, 0, 0))
    place, steam = build_train(surfaces, 3), Steam(count=30, every=1.8, thickness=2.4)
    tail = parts.make_material("tail lamp", (1, 0.05, 0.03), glow=(1.0, 0.03, 0.015), glow_strength=45)
    end = parts.make_vehicle("tail")
    for side in (-1.0, 1.0):
        parts.add_ball(end, tail, (0, side, 1.65), 0.11)
        parts.add_ring(end, surfaces["brass"], (-0.02, side, 1.65), 0.13, 0.025)
    parts.close_vehicle(end)
    red = add_light("POINT", 160, (1.0, 0.06, 0.03), (0, 0, 1.65), size=0.1)
    camera = add_camera((-5.5, -6.6, 1.5), (12.5, 0, 3.7), 24)

    def move(second):
        end_x = -4.0 + second * 11.5
        x = end_x + 8.6 + 21.4 + 2 * 17.75
        place(x)
        end.location.x = end_x
        red.location.x = end_x - 0.6
        steam.move(min(x + 4.2, wall_x - 1 + second * 2))
        camera.location.x = -5.5 + second * 0.9

    return move, 2.6


CARRIAGE_WINDOWS = 8          # as many roles as the tool `train_roles` takes
CARRIAGE_SECONDS = 4.6        # the carriage stands after this time ...
CARRIAGE_REST_SECONDS = 0.9   # ... and the camera comes to rest this much later


def paint_front(surfaces):
    """Paint white what stands in front of a role's thing, and black what stands behind it: the page cuts the thing's picture by it."""
    for material in bpy.data.materials:
        material.use_nodes = True
        nodes, links = material.node_tree.nodes, material.node_tree.links
        nodes.clear()
        light, out = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
        is_behind = material.name in role_things.BEHIND_LIST
        light.inputs["Color"].default_value = (0, 0, 0, 1) if is_behind else (1, 1, 1, 1)
        links.new(light.outputs[0], out.inputs["Surface"])
    scene = bpy.context.scene
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.eevee.use_raytracing = False


def write_window_places(side, count, move, seconds, path):
    """Write where the floor of each window stands in each picture, and how many pixels one metre is there."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    scene, picture_list = bpy.context.scene, []
    low = role_things.WINDOW[1]
    for frame in range(round(seconds * RATE)):
        move(frame / RATE)
        bpy.context.view_layer.update()
        window_list = []
        for number in range(count):
            foot = Vector((side.location.x - number * role_things.STEP, role_things.THING_Y, low + side.location.z))
            one, other = (world_to_camera_view(scene, scene.camera, foot + Vector((shift, 0, 0))) for shift in (0, 1))
            window_list.append([round(one.x * 1080, 1), round((1 - one.y) * 1920, 1), round((other.x - one.x) * 1080, 1)])
        picture_list.append(window_list)
    # a script and no data file: a page opened from the disk may load a script, never read a file
    path.write_text("window.TRAIN_CARRIAGE = " + json.dumps({"rate": RATE, "windows": picture_list}, separators=(",", ":")) + ";\n", encoding="utf-8")


def shot_carriage(surfaces, is_front=False):
    """A carriage rolls past a wet platform at night, slows and stands: each lit window waits for the thing of one role."""
    set_sky((0.02, 0.03, 0.06), (0.004, 0.007, 0.02), 0.8)
    add_plane("wet platform", (0.03, 0.03, 0.032), 0.0, 0.5, wet=1.0)
    paving = make_masonry("paving", (0.05, 0.05, 0.055), (0.9, 0.6), 0.02)
    paving.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.12
    platform = parts.make_vehicle("platform")
    parts.add_box(platform, paving, (-40, -9, 0.1), (40, -1.75, 0.86), 0.03)
    parts.add_box(platform, surfaces["cream"], (-40, -2.05, 0.855), (40, -1.9, 0.864), 0)
    parts.close_vehicle(platform)
    side, wheel_list = role_things.build_role_carriage(surfaces, CARRIAGE_WINDOWS)
    # the platform's lamps, which slide over the paint as the carriage passes under them
    for x in (-5.5, 1.9, 9.3):
        add_light("AREA", 210, (1.0, 0.74, 0.46), (x, -4.6, 6.4), (x, -1.4, 2.6), 0.9)
    add_light("AREA", 260, (0.45, 0.6, 1.0), (-7, -7, 5.5), (0, -1.4, 2.6), 4)
    # a large warm surface behind the viewer: without it brass, gold and silver mirror only the dark
    soft = add_light("AREA", 170, (1.0, 0.80, 0.58), (2.5, -9.5, 4.4), (0, -1.4, 2.7), 5)
    soft.data.shape, soft.data.specular_factor = "DISK", 0.55
    camera = add_camera((0.55, -7.6, 2.55), (0.0, -1.4, 2.62), 56)
    last = (CARRIAGE_WINDOWS - 1) * role_things.STEP
    seconds = CARRIAGE_SECONDS + CARRIAGE_REST_SECONDS

    def move(second):
        share = min(1, max(0, second / CARRIAGE_SECONDS))
        x = -2.6 + (last + 2.6) * (1 - (1 - share) ** 2.1)
        side.location = (x, 0, 0.006 * math.sin(second * 21) * (1 - share))
        parts.turn_wheels(wheel_list, x)
        way = min(1, max(0, second / seconds))
        camera.location.x = 0.55 - 0.46 * way * way * (3 - 2 * way)
        camera.rotation_euler.z = math.atan2(camera.location.x, 6.2)

    if is_front:
        paint_front(surfaces)
    else:
        write_window_places(side, CARRIAGE_WINDOWS, move, seconds, Path(__file__).parents[2] / "assets" / "night-train" / "carriage-windows.js")
    return move, seconds


def shot_front(surfaces):
    """The same move once more, white where a curtain or a frame stands in front of a role's thing."""
    return shot_carriage(surfaces, is_front=True)


SHOTS = {"carriage": shot_carriage, "front": shot_front, "mills": shot_mills, "valley": shot_valley, "river": shot_river, "palms": shot_palms,
         "city": shot_city, "desert": shot_desert, "snow": shot_snow, "tunnel": shot_tunnel}


def main():
    shot, folder, scale, first, last, step = sys.argv[sys.argv.index("--") + 1:]
    clear_scene()
    scene = set_up_picture(int(scale))
    move, seconds = SHOTS[shot](parts.list_materials())

    # each frame is placed by hand, and the frames beside it too, so the picture has the blur of a moving train
    def place_frame(at_scene, *_):
        move((at_scene.frame_current + at_scene.frame_subframe) / RATE)

    bpy.app.handlers.frame_change_pre.append(place_frame)
    print(f"{shot}: {seconds} seconds, {int(seconds * RATE)} frames", flush=True)
    for frame in range(int(first), int(last) + 1, int(step)):
        began = time.time()
        scene.frame_set(frame)
        scene.render.filepath = str(Path(folder).resolve() / f"{shot}-{frame:04d}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"frame {frame}: {time.time() - began:.1f} s", flush=True)


main()
