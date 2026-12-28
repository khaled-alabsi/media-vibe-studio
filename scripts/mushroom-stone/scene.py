"""The mushroom that lifts a paving stone, seen from the ground, rendered with Cycles.

    python scripts/mushroom-stone/fetch_assets.py <models folder>
    blender -b -P scripts/mushroom-stone/scene.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures: yard-000 to yard-100 (how far the mushroom has grown, in percent: at 0 the stone lies flat on it, at 100 the cap is open in the sun
and holds the stone up like a lid), meadow (a ring of mushrooms of every age in the grass before hills, the paving stone among them).
The stone always rests on the cap: its slope is worked out from the grown mushroom. One unit is ten centimetres.
Stone, soil, moss, grass and skies: Poly Haven, CC0. The mushroom is this file's own.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector, noise

ASSETS, OUT, SAMPLES, *PICTURE_LIST = sys.argv[sys.argv.index("--") + 1:]
ASSETS, OUT = Path(ASSETS).resolve(), Path(OUT).resolve()
WIDTH, HEIGHT = 1206, 2144                                   # larger than the frame, since the tool's camera goes nearer
SLAB_WIDE, SLAB_DEEP, SLAB_HIGH, JOINT = 4.2, 3.6, 0.55, 0.28
# grown: how tall the mushroom is, how far its cap has opened (0 a button, 1 flat), its size, how far it leans back under the stone in degrees
GROWTH = [(0.0, (0.02, 0.0, 0.55, 0.0)), (0.2, (0.45, 0.0, 0.75, 0.0)), (0.6, (1.30, 0.05, 0.90, -8.0)), (1.0, (1.95, 0.45, 0.90, -24.0))]
FOOT = Vector((0.0, 0.70, 0.0))                            # where the mushroom stands under the stone
SKIES = {"town": ("cambridge", 0.9, 205), "meadow": ("autumn_hilly_field", 1.0, 120)}


def find_shader(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def make_surface(name, folder, tile, tint=(1, 1, 1), depth=0.0):
    """Give me a material from a folder of Poly Haven pictures, one picture every `tile` units, with real relief when `depth` is set."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    links.new(place.outputs["Object"], scale.inputs["Vector"])

    def load(kind, is_colour):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(ASSETS / folder / f"{kind}.jpg"), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if is_colour else "Non-Color"
        node.projection, node.projection_blend = "BOX", 0.2
        links.new(scale.outputs["Vector"], node.inputs["Vector"])
        return node.outputs["Color"]

    mix = nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    next(socket for socket in mix.inputs if socket.name == "Factor" and socket.type == "VALUE").default_value = 1.0
    colour_input_list = [socket for socket in mix.inputs if socket.type == "RGBA"]
    links.new(load("Diffuse", True), colour_input_list[0])
    colour_input_list[1].default_value = (*tint, 1)
    links.new(next(socket for socket in mix.outputs if socket.type == "RGBA"), shader.inputs["Base Color"])
    links.new(load("Rough", False), shader.inputs["Roughness"])
    bump = nodes.new("ShaderNodeNormalMap")
    bump.inputs["Strength"].default_value = 1.0
    links.new(load("nor_gl", False), bump.inputs["Color"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    if depth:
        relief = nodes.new("ShaderNodeDisplacement")
        relief.inputs["Scale"].default_value = depth
        links.new(load("Displacement", False), relief.inputs["Height"])
        links.new(relief.outputs["Displacement"], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Displacement"])
        material.displacement_method = "BOTH"
    return material


def make_mushroom_skin(name, low, high, threads, scales, darker_middle, dark_from, dark_to, bump_depth):
    """Give me the skin of a mushroom: a dark and a pale colour mixed by fine threads that run from the middle to the edge, and by small scales.

    `threads` and `scales` are how much of each it has, `darker_middle` how much darker the middle of the cap is. Both follow the places
    `turn_profile` writes on the thing, so the skin grows with it."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)

    def add_noise(place_name, repeat, detail):
        place, scale, noise_node = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeTexNoise")
        place.attribute_name = place_name
        scale.inputs["Scale"].default_value = repeat
        noise_node.inputs["Scale"].default_value, noise_node.inputs["Detail"].default_value, noise_node.inputs["Roughness"].default_value = 1.0, detail, 0.62
        links.new(place.outputs["Vector"], scale.inputs["Vector"])
        links.new(scale.outputs["Vector"], noise_node.inputs["Vector"])
        return noise_node.outputs["Fac"]

    def add_weighted(before, value, weight):
        step = nodes.new("ShaderNodeMath")
        step.operation = "MULTIPLY_ADD"
        links.new(value, step.inputs[0])
        step.inputs[1].default_value = weight
        if before is not None:
            links.new(before, step.inputs[2])
        else:
            step.inputs[2].default_value = 0.0
        return step.outputs["Value"]

    away = nodes.new("ShaderNodeAttribute")
    away.attribute_name = "away"
    thread_noise = add_noise(place_name="round", repeat=(26, 26, 3.0), detail=8)
    fine = nodes.new("ShaderNodeMath")                        # what both the colour and the relief follow
    fine.operation = "ADD"
    links.new(add_weighted(before=None, value=thread_noise, weight=threads), fine.inputs[0])
    links.new(add_weighted(before=None, value=add_noise(place_name="across", repeat=(17, 17, 5), detail=10), weight=scales), fine.inputs[1])
    together = nodes.new("ShaderNodeMath")
    together.operation = "SUBTRACT"
    links.new(add_weighted(before=fine.outputs["Value"], value=away.outputs["Fac"], weight=darker_middle), together.inputs[0])
    together.inputs[1].default_value = darker_middle * 0.6
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = dark_from, dark_to
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*high, 1)
    links.new(together.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.8, bump_depth
    links.new(fine.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    shader.inputs["Roughness"].default_value = 0.7
    shader.inputs["Subsurface Weight"].default_value = 0.25
    shader.inputs["Subsurface Radius"].default_value = (0.9, 0.5, 0.3)
    return material


def add_mesh(name, point_list, face_list, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_list, [], face_list)
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    return thing


def turn_profile(name, profile, material, wobble, seed, ring_count=96):
    """Turn a line of (radius, height) points round the upright axis, a little uneven as a grown thing is."""
    point_list, face_list = [], []
    round_list, across_list, away_list = [], [], []          # where each point lies on the skin, the same however far the thing has grown
    widest = max(radius for radius, _ in profile)
    for row, (radius, high) in enumerate(profile):
        along, share = row / (len(profile) - 1), radius / widest
        for step in range(ring_count):
            angle = 2 * math.pi * step / ring_count
            sway = 1 + wobble * noise.noise(Vector((math.cos(angle) * 1.3 + seed, math.sin(angle) * 1.3, along * 2.4)))
            lift = wobble * 0.55 * radius * noise.noise(Vector((math.cos(angle) * 1.7, math.sin(angle) * 1.7 + seed, 3.0)))
            point_list.append((radius * sway * math.cos(angle), radius * sway * math.sin(angle), high + lift))
            round_list += [math.cos(angle), math.sin(angle), along + seed]
            across_list += [share * math.cos(angle), share * math.sin(angle), along + seed]
            away_list.append(share)
    for row in range(len(profile) - 1):
        for step in range(ring_count):
            after = (step + 1) % ring_count
            face_list.append((row * ring_count + step, row * ring_count + after,
                              (row + 1) * ring_count + after, (row + 1) * ring_count + step))
    thing = add_mesh(name=name, point_list=point_list, face_list=face_list, material=material)
    thing.data.attributes.new("round", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", round_list)
    thing.data.attributes.new("across", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", across_list)
    thing.data.attributes.new("away", "FLOAT", "POINT").data.foreach_set("value", away_list)
    return thing


def add_mushroom(place, high, opened, skins, seed, lean=0.0, size=1.0):
    """Grow a mushroom `high` units tall at `place`, its cap `opened` from 0 (a closed button) to 1 (flat, the gills in the light)."""
    cap_skin, stem_skin, gill_skin = skins
    cap_wide = (0.78 + 0.72 * opened) * size
    cap_high = (0.86 - 0.34 * opened) * size
    edge_drop = (0.62 - 0.55 * opened) * size
    stem_wide = (0.30 - 0.03 * opened) * size
    stem_top = high - cap_high * 0.55
    holder = bpy.data.objects.new("mushroom", None)
    bpy.context.collection.objects.link(holder)

    # 1. the cap's skin, from the top down to its rolled edge
    top_line = []
    for step in range(25):
        angle = math.pi / 2 * step / 24
        top_line.append((max(cap_wide * math.sin(angle) ** 0.92, 0.002), stem_top + cap_high * (math.cos(angle) ** 0.9 if step < 24 else 0)))
    for step in range(1, 9):
        angle = math.pi / 2 * step / 8
        top_line.append((cap_wide * (1 - 0.10 * (1 - math.cos(angle)) - 0.16 * (1 - opened) * step / 8), stem_top - edge_drop * 0.42 * math.sin(angle)))
    part_list = [turn_profile(name="cap", profile=top_line, material=cap_skin, wobble=0.07, seed=seed)]

    # 2. the gills, thin blades from the stem to the edge
    edge_radius, edge_height = top_line[-1]
    point_list, face_list = [], []
    for step in range(150):
        angle, reach = 2 * math.pi * step / 150, (0.55 if step % 2 else 0.0)
        inner = stem_wide * 0.9 + (edge_radius - stem_wide) * reach
        for radius, height in ((inner, stem_top + cap_high * 0.42), (inner, stem_top + cap_high * 0.10), (edge_radius * 0.72, edge_height + 0.02 * size),
                               (edge_radius * 0.98, edge_height + 0.05 * size), (edge_radius * 0.96, stem_top + cap_high * 0.16)):
            point_list.append((radius * math.cos(angle), radius * math.sin(angle), height))
        face_list.append(tuple(range(step * 5, step * 5 + 5)))
    part_list.append(add_mesh(name="gills", point_list=point_list, face_list=face_list, material=gill_skin))

    # 3. the stem with its thicker foot and, once the cap is open, the torn ring round it
    foot = -0.5
    stem_line = [(stem_wide * (1.0 + 0.55 * (1 - share) ** 3 + 0.05 * math.sin(share * 9)), foot + (stem_top + cap_high * 0.3 - foot) * share)
                 for share in (step / 22 for step in range(23))]
    part_list.append(turn_profile(name="stem", profile=stem_line, material=stem_skin, wobble=0.10, seed=seed + 5))
    if opened > 0.5:
        ring_line = [(stem_wide * 1.0, stem_top - 0.42 * size), (stem_wide * 1.32, stem_top - 0.50 * size), (stem_wide * 1.52, stem_top - 0.66 * size),
                     (stem_wide * 1.46, stem_top - 0.68 * size), (stem_wide * 1.0, stem_top - 0.56 * size)]
        part_list.append(turn_profile(name="ring", profile=ring_line, material=stem_skin, wobble=0.25, seed=seed + 9))
    for part in part_list:
        part.parent = holder
    holder.location, holder.rotation_euler = place, Euler((math.radians(lean), 0, 0))
    return [holder.matrix_basis @ corner.co for corner in part_list[0].data.vertices]


def find_slope(cap_point_list):
    """Give me how far the stone is turned up when it lies on the cap, in radians: the steepest line from its far edge over any point of the cap."""
    steepest = max(math.atan2(point.z, SLAB_DEEP - point.y) for point in cap_point_list)

    return max(steepest, math.radians(0.5))


def find_growth(grown):
    """Give me the mushroom's height, opening, size and lean at `grown`, from 0 to 1."""
    for (before, low), (after, high) in zip(GROWTH, GROWTH[1:]):
        if grown <= after:
            share = (grown - before) / (after - before)
            return [start + (end - start) * share for start, end in zip(low, high)]
    return GROWTH[-1][1]


def add_crumbs(centre, spread, count, material, seed, big=0.09, lowest=0.0):
    """Scatter crumbs of soil round `centre`, more of them near it."""
    chance = random.Random(seed)
    for _ in range(count):
        angle, away = chance.uniform(0, 2 * math.pi), abs(chance.gauss(0, spread))
        size = big * chance.uniform(0.25, 1.0) ** 1.6
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size, location=(centre[0] + math.cos(angle) * away,
                                              centre[1] + math.sin(angle) * away * 0.8, centre[2] + lowest + size * 0.5))
        crumb = bpy.context.object
        crumb.scale = (1, chance.uniform(0.6, 1.0), chance.uniform(0.5, 0.9))
        for corner in crumb.data.vertices:
            corner.co *= 1 + 0.35 * noise.noise(corner.co * (3 / size) * 0.4 + Vector((seed + away, angle, 0)))
        crumb.data.materials.append(material)


def make_slab_shape(material, seed, fineness):
    """Give me the shape of one worn paving stone, finished, so that many stones share it and the memory stays small."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -SLAB_DEEP / 2, SLAB_HIGH / 2))
    slab = bpy.context.object
    slab.scale = (SLAB_WIDE, SLAB_DEEP, SLAB_HIGH)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    slab.data.materials.append(material)
    edge = slab.modifiers.new("edge", "BEVEL")
    edge.width, edge.segments = 0.09, 4
    fine = slab.modifiers.new("fine", "SUBSURF")
    fine.subdivision_type, fine.levels, fine.render_levels = "SIMPLE", fineness, fineness
    worn = bpy.data.textures.new(f"worn{seed}", "CLOUDS")
    worn.noise_scale, worn.noise_depth = 0.8, 4
    wear = slab.modifiers.new("wear", "DISPLACE")
    wear.texture, wear.strength, wear.mid_level = worn, 0.08, 0.5
    offset = bpy.data.objects.new(f"offset{seed}", None)       # another piece of the same cloud wears each shape
    bpy.context.collection.objects.link(offset)
    offset.location = (seed * 7.3, seed * 3.1, 0)
    wear.texture_coords, wear.texture_coords_object = "OBJECT", offset
    for face in slab.data.polygons:
        face.use_smooth = True
    bpy.context.view_layer.update()
    shape = bpy.data.meshes.new_from_object(slab.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(slab)
    return shape


def add_slab(low, shape):
    """Lay a paving stone whose near left corner on the ground is `low`; its own origin is the middle of its far lower edge."""
    slab = bpy.data.objects.new("slab", shape)
    bpy.context.collection.objects.link(slab)
    slab.location = (low[0] + SLAB_WIDE / 2, low[1] + SLAB_DEEP, low[2])
    return slab


def cut_leaves_out(material):
    """Make the black ground round a plant's photographed leaves see-through: the `.jpg` pictures of these models carry no mask."""
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    if not shader.inputs["Base Color"].links:
        return
    colour = shader.inputs["Base Color"].links[0].from_socket
    parts, brightest, mask = nodes.new("ShaderNodeSeparateColor"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
    brightest.operation, mask.operation = "MAXIMUM", "GREATER_THAN"
    mask.inputs[1].default_value = 0.012
    links.new(colour, parts.inputs[0])
    links.new(parts.outputs[0], brightest.inputs[0])
    links.new(parts.outputs[1], brightest.inputs[1])
    links.new(brightest.outputs["Value"], mask.inputs[0])
    links.new(mask.outputs["Value"], shader.inputs["Alpha"])


def import_model(name):
    """Bring in a Poly Haven model and give me its parts, taken out of the picture: `scatter` sets copies of them."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / name / f"{name}.gltf"))
    part_list = [thing for thing in bpy.data.objects if thing not in before and thing.type == "MESH"]
    for material in {slot.material for part in part_list for slot in part.material_slots}:
        cut_leaves_out(material=material)
    for part in part_list:
        matrix = part.matrix_world.copy()
        part.parent = None
        part.data.transform(matrix)
        part.matrix_world = Matrix()
        middle = sum((Vector(corner) for corner in part.bound_box), Vector()) / 8
        lowest = min(corner[2] for corner in part.bound_box)
        part.data.transform(Matrix.Translation((-middle.x, -middle.y, -lowest)))
        part.data.transform(Matrix.Scale(1 / max(part.dimensions), 4))      # one unit at its longest, so `scatter` names real sizes
        part.hide_render = True
        part.location = (0, 0, -50)
    return part_list


def scatter(part_list, place_list, size, seed):
    chance = random.Random(seed)
    for place in place_list:
        source = chance.choice(part_list)
        copy = bpy.data.objects.new(source.name, source.data)
        bpy.context.collection.objects.link(copy)
        copy.location = place
        grown = size * chance.uniform(0.7, 1.25)
        copy.scale = (grown, grown, grown)
        copy.rotation_euler = Euler((chance.uniform(-0.12, 0.12), chance.uniform(-0.12, 0.12), chance.uniform(0, 6.28)))


def add_ground(name, material, wide, high, uneven):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=wide, location=(0, wide * 0.28, high))
    ground = bpy.context.object
    ground.name = name
    for corner in ground.data.vertices:
        corner.co.z += uneven * noise.fractal(Vector((corner.co.x * 0.18, corner.co.y * 0.18, 2.0)), 1.0, 2.0, 4)
    ground.data.materials.append(material)
    for face in ground.data.polygons:
        face.use_smooth = True
    return ground


def light_scene(kind, sun_turn, sun_high, sun_power):
    file_name, strength, turn = SKIES[kind]
    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    picture = nodes.new("ShaderNodeTexEnvironment")
    picture.image = bpy.data.images.load(str(ASSETS / "skies" / f"{file_name}.hdr"))
    place, turned = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    turned.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    links.new(place.outputs["Generated"], turned.inputs["Vector"])
    links.new(turned.outputs["Vector"], picture.inputs["Vector"])
    back = next(node for node in nodes if node.type == "BACKGROUND")
    back.inputs["Strength"].default_value = strength
    links.new(picture.outputs["Color"], back.inputs["Color"])
    bpy.ops.object.light_add(type="SUN", rotation=Euler((math.radians(90 - sun_high), 0, math.radians(sun_turn))))
    sun = bpy.context.object.data
    sun.energy, sun.angle, sun.color = sun_power, math.radians(1.2), (1.0, 0.86, 0.66)


def set_camera(place, target, lens, sharp_at, opening):
    camera = bpy.data.cameras.new("camera")
    thing = bpy.data.objects.new("camera", camera)
    bpy.context.collection.objects.link(thing)
    thing.location = place
    thing.rotation_euler = (Vector(target) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    camera.lens, camera.sensor_fit, camera.sensor_height = lens, "VERTICAL", 36
    camera.dof.use_dof = True
    camera.dof.focus_distance = (Vector(sharp_at) - Vector(place)).length
    camera.dof.aperture_fstop = opening
    bpy.context.scene.camera = thing


def make_skins():
    cap = make_mushroom_skin(name="cap skin", low=(0.20, 0.105, 0.05), high=(0.66, 0.53, 0.37), threads=0.55, scales=0.45, darker_middle=0.16,
                             dark_from=0.38, dark_to=0.61, bump_depth=0.035)
    stem = make_mushroom_skin(name="stem skin", low=(0.50, 0.40, 0.28), high=(0.76, 0.68, 0.55), threads=0.6, scales=0.4, darker_middle=0.0,
                              dark_from=0.36, dark_to=0.56, bump_depth=0.02)
    gills = bpy.data.materials.new("gill skin")
    gills.use_nodes = True
    find_shader(gills).inputs["Base Color"].default_value = (0.30, 0.165, 0.12, 1)
    find_shader(gills).inputs["Roughness"].default_value = 0.8

    return cap, stem, gills


def build_yard(grown):
    """The paving of a town yard; the stone in the middle is the one the mushroom lifts, `grown` from 0 to 1."""
    high, opened, size, lean = find_growth(grown=grown)
    stone = make_surface(name="stone", folder="rock_pitted_mossy", tile=5.0, tint=(0.52, 0.64, 0.76))
    soil = make_surface(name="soil", folder="brown_mud_leaves_01", tile=6.0, tint=(0.62, 0.55, 0.50), depth=0.25)
    crumb = make_surface(name="crumb", folder="brown_mud_leaves_01", tile=2.0, tint=(0.42, 0.35, 0.30))
    add_ground(name="soil", material=soil, wide=60, high=-0.12, uneven=0.10)
    chance = random.Random(4)

    # 1. the paving round the stone, each slab a little out of level
    near_shape_list = [make_slab_shape(material=stone, seed=seed, fineness=5) for seed in range(3)]
    far_shape_list = [make_slab_shape(material=stone, seed=seed, fineness=3) for seed in range(3, 6)]
    for row in range(-2, 8):
        shift = (SLAB_WIDE + JOINT) / 2 if row % 2 else 0.0
        for column in range(-4, 5):
            if row == 0 and column == 0:
                continue
            low = (-SLAB_WIDE / 2 + column * (SLAB_WIDE + JOINT) + shift, row * (SLAB_DEEP + JOINT), chance.uniform(-0.05, 0.05))
            slab = add_slab(low=low, shape=(near_shape_list if row < 2 else far_shape_list)[(row * 2 + column) % 3])
            slab.rotation_euler = Euler((chance.uniform(-0.012, 0.012), chance.uniform(-0.012, 0.012), chance.uniform(-0.01, 0.01)))

    # 2. the mushroom, a second small one beside it once there is room, and the soil they broke
    skins = make_skins()
    cap_point_list = add_mushroom(place=FOOT, high=high, opened=opened, skins=skins, seed=3, lean=lean, size=size)
    late = max(0.0, grown - 0.4) / 0.6
    if late:
        add_mushroom(place=FOOT + Vector((-1.0, -0.1, 0)), high=0.1 + 0.75 * late, opened=0.0, skins=skins, seed=8, lean=-3, size=0.35 + 0.2 * late)
    add_crumbs(centre=(FOOT.x, FOOT.y - 0.35, -0.10), spread=0.42, count=230, material=crumb, seed=2, big=0.12)
    add_crumbs(centre=(FOOT.x - 0.4, FOOT.y - 0.7, -0.10), spread=1.0, count=150, material=crumb, seed=4)

    # 3. the stone, lying on the cap
    slab = add_slab(low=(-SLAB_WIDE / 2, 0.0, 0.0), shape=make_slab_shape(material=stone, seed=9, fineness=6))
    slope = find_slope(cap_point_list=cap_point_list)
    slab.rotation_euler = Euler((-slope, 0, 0))
    print("the stone stands at", round(math.degrees(slope), 1), "degrees", flush=True)

    # 4. moss and small green in the joints
    moss, weed = import_model("moss_01"), import_model("celandine_01")
    joint_list = [(chance.uniform(-7, 7), -JOINT / 2 + chance.uniform(-0.06, 0.06), 0.10) for _ in range(46)]
    joint_list += [(side * (SLAB_WIDE + JOINT) / 2, chance.uniform(-0.2, 9), 0.10) for side in (-1, 1) for _ in range(26)]
    joint_list = [place for place in joint_list if not (abs(place[0]) < 1.5 and place[1] < 0.6)]
    scatter(part_list=moss, place_list=[(across, deep, 0.34) for across, deep, _ in joint_list], size=0.75, seed=5)
    scatter(part_list=weed, place_list=[(-3.1, -0.15, 0.3), (3.3, -0.1, 0.3), (-2.3, 3.7, 0.3), (4.6, 3.7, 0.3)], size=1.3, seed=7)

    light_scene(kind="town", sun_turn=-58 + 16 * grown, sun_high=20 + 8 * grown, sun_power=1.2 + 4.0 * grown)     # the sun comes out as it grows
    set_camera(place=(-1.0, -8.6, 2.1), target=(0.05, 1.0, 1.75), lens=43, sharp_at=(0, 0.3, 1.0), opening=0.9)


def build_meadow():
    """A ring of open mushrooms in short grass, the hills behind."""
    grass_ground = make_surface(name="meadow", folder="leafy_grass", tile=7.0, tint=(0.75, 0.85, 0.6), depth=0.2)
    add_ground(name="meadow", material=grass_ground, wide=120, high=0.0, uneven=0.5)
    skins, chance = make_skins(), random.Random(12)

    # 1. the ring, buttons and open caps side by side, none touching another
    standing_list = []
    while len(standing_list) < 21:
        angle, away = chance.uniform(0, 2 * math.pi), 6.0 * chance.uniform(0.90, 1.12)
        age = chance.random()
        size = 0.35 + 0.65 * age + chance.uniform(-0.08, 0.08)
        place = Vector((away * math.cos(angle), 5.6 + away * math.sin(angle), 0.0))
        reach = (0.78 + 0.72 * age) * size
        if abs(place.x) < 2.0 and place.y < 3.0:             # the stone is seen between them
            continue
        if any((place - other).length < (reach + other_reach) * 1.12 for other, other_reach in standing_list):
            continue
        standing_list.append((place, reach))
        add_mushroom(place=place, high=(1.0 + 1.35 * age) * size + 0.25, opened=max(0.0, age * 1.25 - 0.25), skins=skins, seed=len(standing_list) + 20,
                     lean=chance.uniform(-9, 9), size=size)

    # 2. the paving stone, sunk into the grass in the middle of them
    stone = make_surface(name="stone", folder="rock_pitted_mossy", tile=5.0, tint=(0.52, 0.64, 0.76))
    slab = add_slab(low=(-SLAB_WIDE / 2, 1.9, -0.02), shape=make_slab_shape(material=stone, seed=9, fineness=6))
    slab.rotation_euler = Euler((math.radians(-4), math.radians(5), math.radians(17)))

    # 3. grass, thicker round each stem, and none on the stone
    grass = import_model("grass_medium_01")
    place_list = [(chance.uniform(-16, 16), chance.uniform(-6, 34), 0.0) for _ in range(5200)]
    for place, reach in standing_list:
        place_list += [(place.x + chance.gauss(0, 0.45), place.y + chance.gauss(0, 0.45), 0.0) for _ in range(16)]
    place_list = [place for place in place_list if not (abs(place[0]) < 2.7 and 1.2 < place[1] < 6.4)]
    scatter(part_list=grass, place_list=place_list, size=1.35, seed=9)
    light_scene(kind="meadow", sun_turn=-50, sun_high=24, sun_power=4.2)
    set_camera(place=(-0.6, -9.6, 5.0), target=(0.0, 4.6, 2.4), lens=38, sharp_at=(0, 1.5, 1.0), opening=1.8)


def draw_picture(picture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if picture == "meadow":
        build_meadow()
    else:
        build_yard(grown=int(picture.removeprefix("yard-")) / 100)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = int(SAMPLES), True
    scene.cycles.device = "CPU"
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100 if int(SAMPLES) >= 100 else 45
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.1
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(OUT / f"{picture}.jpg")
    bpy.ops.render.render(write_still=True)
    print("drawn", scene.render.filepath, flush=True)


for wanted in PICTURE_LIST:
    draw_picture(picture=wanted)
