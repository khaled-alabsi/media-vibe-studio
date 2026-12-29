"""Still pictures of a recording room: a singer's microphone, a small glass and the tape machine, to test the design "Last take".

    .venv/bin/python scripts/last-take/fetch_assets.py <models folder>
    blender -b -P scripts/last-take/studio.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures: before (evening, the glass is full, the tape has just begun), after (morning, the glass is empty, the headphones lie on the
stool and the tape has nearly run through).
Models and surfaces: Poly Haven, CC0. The microphone, the headphones, the glass, the bottle and the tape machine are this file's own.
"""

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ASSETS, OUT, SAMPLES, *PICTURE_LIST = sys.argv[sys.argv.index("--") + 1:]
ASSETS, OUT = Path(ASSETS).resolve(), Path(OUT).resolve()
WIDTH, HEIGHT = 1080, 1920
ROOM_WIDE, ROOM_DEEP, ROOM_HIGH = 3.6, 3.4, 2.8             # metres; x from 0, y from 0 to the back wall, the camera at y below 0
WINDOW_FROM, WINDOW_TO, WINDOW_SILL, WINDOW_HEAD = 0.9, 2.5, 0.75, 2.35
STOOL_PLACE = (1.08, 0.80, 0)
MICROPHONE_PLACE = Vector((1.16, 0.38, 1.60))
MACHINE_PLACE = (1.66, 2.05, 0)
REEL_RADIUS, HUB_RADIUS = 0.148, 0.055
# For each picture: how much of the tape lies on the left reel, whether the glass is full, and where the headphones are.
STATE_DICT = {"before": {"left_part": 0.93, "is_full": True, "is_day": False, "phones": "hook"},
              "after": {"left_part": 0.12, "is_full": False, "is_day": True, "phones": "stool"}}


def find_shader(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def make_surface(name, folder, tile, tint=None):
    """Give me a material from a folder of Poly Haven pictures, one picture every `tile` metres."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place, scale = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    links.new(place.outputs["Object"], scale.inputs["Vector"])
    picture_dict = {}
    for kind in ("Diffuse", "Rough", "nor_gl"):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(ASSETS / folder / f"{kind}.jpg"), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if kind == "Diffuse" else "Non-Color"
        node.projection, node.projection_blend = "BOX", 0.15
        links.new(scale.outputs["Vector"], node.inputs["Vector"])
        picture_dict[kind] = node.outputs["Color"]
    colour = picture_dict["Diffuse"]
    if tint:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        next(socket for socket in mix.inputs if socket.name == "Factor" and socket.type == "VALUE").default_value = 1.0
        colour_inputs = [socket for socket in mix.inputs if socket.type == "RGBA"]
        links.new(colour, colour_inputs[0])
        colour_inputs[1].default_value = (*tint, 1)
        colour = next(socket for socket in mix.outputs if socket.type == "RGBA")
    links.new(colour, shader.inputs["Base Color"])
    links.new(picture_dict["Rough"], shader.inputs["Roughness"])
    bump = nodes.new("ShaderNodeNormalMap")
    bump.inputs["Strength"].default_value = 0.6
    links.new(picture_dict["nor_gl"], bump.inputs["Color"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    return material


def make_plain(name, colour, rough=0.6, metal=0.0, glow=0.0, clear=0.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = find_shader(material)
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Transmission Weight"].default_value = clear
    if glow:
        shader.inputs["Emission Color"].default_value = (*colour, 1)
        shader.inputs["Emission Strength"].default_value = glow

    return material


def make_all_materials():
    return {"floor": make_surface(name="floor", folder="wood_floor_worn", tile=1.8, tint=(0.95, 0.86, 0.76)),
            "oak": make_surface(name="oak", folder="oak_veneer_01", tile=0.9),
            "linen": make_surface(name="linen", folder="rough_linen", tile=0.35, tint=(1.0, 0.95, 0.86)),
            "white": make_plain(name="white", colour=(0.80, 0.78, 0.73)),
            "felt": make_plain(name="felt", colour=(0.035, 0.033, 0.030), rough=0.95),
            "black": make_plain(name="black", colour=(0.018, 0.018, 0.020), rough=0.42),
            "leather": make_plain(name="leather", colour=(0.030, 0.026, 0.024), rough=0.62),
            "steel": make_plain(name="steel", colour=(0.62, 0.62, 0.63), rough=0.24, metal=1.0),
            "nickel": make_plain(name="nickel", colour=(0.66, 0.62, 0.55), rough=0.30, metal=1.0),
            "reel": make_plain(name="reel", colour=(0.78, 0.79, 0.81), rough=0.33, metal=1.0),
            "tape": make_plain(name="tape", colour=(0.060, 0.027, 0.016), rough=0.36),
            "panel": make_plain(name="panel", colour=(0.42, 0.43, 0.42), rough=0.45),
            "body": make_plain(name="body", colour=(0.72, 0.70, 0.64), rough=0.55),
            "meter": make_plain(name="meter", colour=(1.0, 0.66, 0.24), glow=0.55),
            "red": make_plain(name="red", colour=(1.0, 0.02, 0.01), glow=1.6),
            "glass": make_plain(name="glass", colour=(1.0, 1.0, 1.0), rough=0.0, clear=1.0),
            "drink": make_plain(name="drink", colour=(0.98, 0.99, 1.0), rough=0.0, clear=1.0),
            "paper": make_plain(name="paper", colour=(0.90, 0.88, 0.82), rough=0.85)}


def add_box(name, low, high, material, round_edge=0.0):
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    bpy.ops.mesh.primitive_cube_add(size=1, location=middle)
    box = bpy.context.object
    box.name, box.scale = name, [b - a for a, b in zip(low, high)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    box.data.materials.append(material)
    if round_edge:
        bevel = box.modifiers.new("round", "BEVEL")
        bevel.width, bevel.segments = round_edge, 4

    return box


def turn_profile(name, profile, material, place):
    """Turn a line of (radius, height) points round the upright axis, as a lathe does."""
    count = 96
    point_list = [(radius * math.cos(2 * math.pi * step / count), radius * math.sin(2 * math.pi * step / count), height)
                  for radius, height in profile for step in range(count)]
    face_list = [(row * count + step, row * count + (step + 1) % count, (row + 1) * count + (step + 1) % count, (row + 1) * count + step)
                 for row in range(len(profile) - 1) for step in range(count)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_list, [], face_list)
    mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    thing.location = place
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(35))      # an edge of a tape or a cap stays an edge

    return thing


def add_rod(name, start, end, radius, material):
    """A round bar between two points."""
    start, end = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=(end - start).length, location=(start + end) / 2)
    rod = bpy.context.object
    rod.name, rod.rotation_euler = name, (end - start).to_track_quat("Z", "Y").to_euler()
    rod.data.materials.append(material)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(40))

    return rod


def add_curve(name, point_list, radius, material, is_closed=False):
    """A bent wire through the points."""
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 6
    line = data.splines.new("NURBS")
    line.points.add(len(point_list) - 1)
    for point, spot in zip(line.points, point_list):
        point.co = (*spot, 1)
    line.use_endpoint_u, line.use_cyclic_u, line.order_u = not is_closed, is_closed, 3
    data.materials.append(material)
    wire = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(wire)

    return wire


def hold_together(name, part_list, place, turn=(0, 0, 0)):
    """Hang all parts on one holder, so that they move and turn as one thing. The parts were built round (0, 0, 0)."""
    holder = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(holder)
    for part in part_list:
        if part.parent is None:
            part.parent = holder
    holder.location = place
    holder.rotation_euler = Euler([math.radians(angle) for angle in turn])

    return holder


def add_stool(place, high):
    """Stand the Poly Haven stool on the floor and give back the height of its seat."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "wooden_stool_01" / "wooden_stool_01.gltf"))
    part_list = [thing for thing in bpy.data.objects if thing not in before]
    bpy.context.view_layer.update()
    corner_list = [part.matrix_world @ Vector(corner) for part in part_list if part.type == "MESH" for corner in part.bound_box]
    low = [min(corner[axis] for corner in corner_list) for axis in range(3)]
    top = [max(corner[axis] for corner in corner_list) for axis in range(3)]
    size = high / (top[2] - low[2])
    holder = hold_together(name="stool", part_list=part_list, place=(0, 0, 0))
    holder.scale = (size, size, size)
    holder.location = Vector(place) - Vector(((low[0] + top[0]) / 2, (low[1] + top[1]) / 2, low[2])) * size
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    is_hit, spot, *_ = bpy.context.scene.ray_cast(graph, Vector((place[0], place[1], 1.6)), Vector((0, 0, -1)))
    print("stool seat at", round(spot.z, 3) if is_hit else None)

    return spot.z if is_hit else high


def build_room(surface):
    """A floor, a back wall of upright oak strips on dark felt, linen side walls and a wide window on the left."""
    white, linen = surface["white"], surface["linen"]
    add_box(name="floor", low=(-0.1, -3.2, -0.1), high=(ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, 0), material=surface["floor"])
    add_box(name="back", low=(-0.1, ROOM_DEEP, 0), high=(ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, ROOM_HIGH), material=surface["felt"])
    strip_wide, strip_gap = 0.052, 0.026
    for index in range(int(ROOM_WIDE / (strip_wide + strip_gap)) + 1):
        left = index * (strip_wide + strip_gap)
        add_box(name="strip", low=(left, ROOM_DEEP - 0.032, 0.10), high=(left + strip_wide, ROOM_DEEP, ROOM_HIGH), material=surface["oak"])
    add_box(name="skirting", low=(0, ROOM_DEEP - 0.045, 0), high=(ROOM_WIDE, ROOM_DEEP, 0.10), material=surface["oak"])
    add_box(name="right", low=(ROOM_WIDE, -3.2, 0), high=(ROOM_WIDE + 0.1, ROOM_DEEP, ROOM_HIGH), material=linen)
    add_box(name="ceiling", low=(-0.1, -3.2, ROOM_HIGH), high=(ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, ROOM_HIGH + 0.1), material=white)
    add_box(name="left-front", low=(-0.1, -3.2, 0), high=(0, WINDOW_FROM, ROOM_HIGH), material=linen)
    add_box(name="left-back", low=(-0.1, WINDOW_TO, 0), high=(0, ROOM_DEEP, ROOM_HIGH), material=linen)
    add_box(name="left-under", low=(-0.1, WINDOW_FROM, 0), high=(0, WINDOW_TO, WINDOW_SILL), material=linen)
    add_box(name="left-over", low=(-0.1, WINDOW_FROM, WINDOW_HEAD), high=(0, WINDOW_TO, ROOM_HIGH), material=linen)
    add_box(name="sill", low=(-0.1, WINDOW_FROM - 0.06, WINDOW_SILL - 0.04), high=(0.10, WINDOW_TO + 0.06, WINDOW_SILL), material=white)
    for middle in (WINDOW_FROM, (WINDOW_FROM + WINDOW_TO) / 2, WINDOW_TO):
        add_box(name="bar", low=(-0.08, middle - 0.025, WINDOW_SILL), high=(-0.03, middle + 0.025, WINDOW_HEAD), material=white)
    add_box(name="bar-top", low=(-0.08, WINDOW_FROM, WINDOW_HEAD - 0.05), high=(-0.03, WINDOW_TO, WINDOW_HEAD), material=white)


def add_microphone(place, surface):
    """A large studio microphone hanging head down in its spider, with a round pop screen before it, on a heavy stand with an arm."""
    x, y, z = place
    steel, nickel, black = surface["steel"], surface["nickel"], surface["black"]
    # 1. The body above, the woven head below.
    turn_profile(name="mic-body", profile=[(0, 0.190), (0.022, 0.190), (0.028, 0.184), (0.028, 0.030), (0.031, 0.026), (0.031, 0.014), (0.028, 0.010)],
                 material=nickel, place=place)
    turn_profile(name="mic-core", profile=[(0.022, 0.010), (0.022, -0.072), (0, -0.080)], material=black, place=place)
    ring_count, upright_count = 17, 44
    for row in range(ring_count):
        height = 0.008 - row * 0.0052
        radius = 0.0285 if height > -0.055 else 0.0285 * math.sqrt(max(0.02, 1 - ((height + 0.055) / 0.030) ** 2))
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.00075, major_segments=64, minor_segments=8, location=(x, y, z + height))
        bpy.context.object.data.materials.append(nickel)
    for step in range(upright_count):
        angle = 2 * math.pi * step / upright_count
        wire = []
        for row in range(12):
            height = 0.008 - row * 0.0078
            radius = 0.0285 if height > -0.055 else 0.0285 * math.sqrt(max(0.0, 1 - ((height + 0.055) / 0.030) ** 2))
            wire.append((x + radius * math.cos(angle), y + radius * math.sin(angle), z + height))
        add_curve(name="mic-wire", point_list=wire, radius=0.0007, material=nickel)
    # 2. The spider: two rings and the bands between them.
    for height, radius in ((0.075, 0.056), (0.150, 0.056)):
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=0.0032, major_segments=96, location=(x, y, z + height))
        bpy.context.object.data.materials.append(black)
    for step in range(8):
        angle, next_angle = 2 * math.pi * step / 8, 2 * math.pi * (step + 0.5) / 8
        for height in (0.075, 0.150):
            add_rod(name="band", start=(x + 0.056 * math.cos(angle), y + 0.056 * math.sin(angle), z + height),
                    end=(x + 0.029 * math.cos(next_angle), y + 0.029 * math.sin(next_angle), z + 0.1125), radius=0.0013, material=black)
    for angle in (0.4, 0.4 + math.pi):
        spot = (x + 0.056 * math.cos(angle), y + 0.056 * math.sin(angle))
        add_rod(name="spider-bar", start=(*spot, z + 0.075), end=(*spot, z + 0.150), radius=0.003, material=black)
    # 3. The arm, the post and the round foot.
    post = Vector((x - 0.62, y + 0.75, 0))
    joint, holder = post + Vector((0, 0, 1.96)), Vector((x - 0.052, y + 0.022, z + 0.150))
    away = (joint - holder).normalized()
    add_rod(name="arm", start=holder, end=joint + away * 0.34, radius=0.0085, material=steel)
    add_rod(name="weight", start=joint + away * 0.24, end=joint + away * 0.36, radius=0.030, material=black)
    add_rod(name="post", start=post, end=joint, radius=0.0125, material=steel)
    add_rod(name="joint", start=joint - Vector((0.03, 0, 0)), end=joint + Vector((0.03, 0, 0)), radius=0.024, material=black)
    turn_profile(name="foot", profile=[(0, 0.030), (0.03, 0.030), (0.15, 0.022), (0.165, 0.012), (0.165, 0)], material=black, place=post)
    # 4. The pop screen between the singer and the microphone.
    screen = Vector((x - 0.02, y - 0.125, z - 0.035))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.078, minor_radius=0.0042, major_segments=96, location=screen, rotation=(math.radians(90), 0, math.radians(-10)))
    bpy.context.object.data.materials.append(black)
    net = bpy.data.materials.new("net")
    net.use_nodes = True
    find_shader(net).inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    find_shader(net).inputs["Alpha"].default_value = 0.36
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=0.078, fill_type="NGON", location=screen, rotation=(math.radians(90), 0, math.radians(-10)))
    bpy.context.object.data.materials.append(net)
    add_curve(name="gooseneck", point_list=[screen + Vector((-0.078, 0.010, 0)), screen + Vector((-0.14, 0.02, 0.01)), screen + Vector((-0.20, 0.14, 0.10)),
                                            holder + away * 0.26], radius=0.0042, material=black)
    # 5. The cable falls from the body to the arm.
    add_curve(name="cable", point_list=[(x, y, z + 0.19), (x, y, z + 0.26), (x - 0.10, y + 0.08, z + 0.24), holder + away * 0.28 - Vector((0, 0, 0.05)),
                                        holder + away * 0.55 - Vector((0, 0, 0.03)), joint - Vector((0, 0.02, 0.06)), post + Vector((0.02, -0.02, 0.9)),
                                        post + Vector((0.03, -0.03, 0.02)), post + Vector((0.25, -0.35, 0.006)), post + Vector((0.9, -0.2, 0.006))],
              radius=0.0033, material=black)

    return holder + away * 0.20


def add_headphones(place, surface, turn):
    """Closed studio headphones, built with the band on top; `turn` lays them down."""
    black, leather, steel = surface["black"], surface["leather"], surface["steel"]
    part_list = []
    for side in (-1, 1):
        cup = turn_profile(name="cup", profile=[(0, 0.036), (0.020, 0.036), (0.034, 0.030), (0.041, 0.018), (0.042, 0)], material=black, place=(side * 0.076, 0, 0))
        cup.rotation_euler = Euler((0, math.radians(side * 90), 0))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.031, minor_radius=0.0125, major_segments=64, location=(side * 0.069, 0, 0), rotation=(0, math.radians(90), 0))
        pad = bpy.context.object
        pad.scale = (1.15, 1.0, 1.0)
        pad.data.materials.append(leather)
        part_list += [cup, pad, add_rod(name="slide", start=(side * 0.090, 0, 0.030), end=(side * 0.088, 0, 0.092), radius=0.0028, material=steel)]
    arch = [(0.088 * math.cos(math.radians(angle)), 0, 0.088 + 0.078 * math.sin(math.radians(angle))) for angle in range(0, 181, 12)]
    band = add_curve(name="band", point_list=arch, radius=0.0062, material=leather)
    band.scale = (1, 2.4, 1)
    part_list.append(band)

    return hold_together(name="headphones", part_list=part_list, place=place, turn=turn)


def add_glass(place, is_full, surface):
    """A small thick glass, full to the brim or empty."""
    turn_profile(name="glass", profile=[(0, 0), (0.0285, 0), (0.0300, 0.002), (0.0355, 0.088), (0.0350, 0.0895), (0.0338, 0.088), (0.0284, 0.017), (0, 0.015)],
                 material=surface["glass"], place=place)
    if is_full:
        turn_profile(name="drink", profile=[(0, 0.0152), (0.0282, 0.0172), (0.0326, 0.074), (0, 0.074)], material=surface["drink"], place=place)


def add_bottle(place, surface):
    """A clear bottle with a plain paper label and a steel cap."""
    turn_profile(name="bottle", profile=[(0, 0), (0.036, 0), (0.038, 0.004), (0.038, 0.170), (0.030, 0.200), (0.015, 0.222), (0.0145, 0.268), (0, 0.268)],
                 material=surface["glass"], place=place)
    turn_profile(name="label", profile=[(0.0385, 0.050), (0.0385, 0.128)], material=surface["paper"], place=place)
    turn_profile(name="cap", profile=[(0.0158, 0.244), (0.0162, 0.272), (0.014, 0.275), (0, 0.275)], material=surface["steel"], place=place)


def add_reel(place, tape_part, surface, turn):
    """A metal reel with three openings and the tape wound on it; `tape_part` says how much of the whole tape lies on this reel."""
    tape_radius = math.sqrt(HUB_RADIUS ** 2 + tape_part * ((REEL_RADIUS - 0.010) ** 2 - HUB_RADIUS ** 2))
    part_list = [turn_profile(name="tape-pack", profile=[(HUB_RADIUS, 0.006), (tape_radius, 0.006), (tape_radius, 0.054), (HUB_RADIUS, 0.054)],
                              material=surface["tape"], place=(0, 0, 0)),
                 turn_profile(name="hub", profile=[(0.012, 0.064), (HUB_RADIUS, 0.060), (HUB_RADIUS, 0)], material=surface["reel"], place=(0, 0, 0)),
                 turn_profile(name="hub-nut", profile=[(0, 0.084), (0.016, 0.084), (0.022, 0.078), (0.024, 0.060)], material=surface["black"], place=(0, 0, 0))]
    for height in (0.002,):                                 # no plate on top, as on many studio machines: the wound tape is seen
        bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=REEL_RADIUS, depth=0.0024, location=(0, 0, height))
        flange = bpy.context.object
        flange.data.materials.append(surface["reel"])
        for step in range(3):
            angle = math.radians(120 * step)
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.036, depth=0.03, location=(0.098 * math.cos(angle), 0.098 * math.sin(angle), height))
            cutter = bpy.context.object
            cutter.hide_render = True
            cut = flange.modifiers.new("cut", "BOOLEAN")
            cut.operation, cut.object = "DIFFERENCE", cutter
            part_list.append(cutter)
        part_list.append(flange)

    return hold_together(name="reel", part_list=part_list, place=place, turn=(0, 0, turn)), tape_radius


def add_tape_machine(place, left_part, surface):
    """A studio tape machine as tall as a table: a sloping deck with two reels, the heads between them and a row of lit meters above."""
    wide, deep = 0.74, 0.62
    x, y, _ = place
    # 1. The case, its feet and its front with the air slits.
    add_box(name="case", low=(x - wide / 2, y - deep / 2, 0.09), high=(x + wide / 2, y + deep / 2, 0.74), material=surface["body"], round_edge=0.012)
    for left in (-1, 1):
        add_box(name="side", low=(x + left * wide / 2 - 0.018, y - deep / 2 - 0.012, 0.07), high=(x + left * wide / 2 + 0.018, y + deep / 2, 0.80),
                material=surface["oak"], round_edge=0.006)
        for depth in (-0.22, 0.22):
            add_rod(name="wheel", start=(x + left * 0.31 - 0.015, y + depth, 0.04), end=(x + left * 0.31 + 0.015, y + depth, 0.04), radius=0.04, material=surface["black"])
    for row in range(7):
        add_box(name="slit", low=(x - 0.26, y - deep / 2 - 0.002, 0.18 + row * 0.028), high=(x + 0.26, y - deep / 2 + 0.01, 0.188 + row * 0.028), material=surface["black"])
    # 2. The deck with everything on it is built flat, then tilted towards the viewer.
    first_part = set(bpy.data.objects)
    add_box(name="deck", low=(-wide / 2 + 0.02, -0.30, -0.02), high=(wide / 2 - 0.02, 0.30, 0), material=surface["panel"], round_edge=0.004)
    left_reel, left_radius = add_reel(place=(-0.170, 0.125, 0.012), tape_part=left_part, surface=surface, turn=17)
    right_reel, right_radius = add_reel(place=(0.170, 0.125, 0.012), tape_part=1 - left_part, surface=surface, turn=49)
    add_box(name="heads", low=(-0.105, -0.185, 0), high=(0.105, -0.090, 0.062), material=surface["steel"], round_edge=0.008)
    add_box(name="heads-line", low=(-0.090, -0.187, 0.044), high=(0.090, -0.185, 0.052), material=surface["black"])
    roller_list = [(-0.225, -0.120), (0.225, -0.120)]
    for roller in roller_list:
        add_rod(name="roller", start=(*roller, 0), end=(*roller, 0.070), radius=0.021, material=surface["steel"])
    path = [(-0.170 - left_radius, 0.125), (-0.246, -0.120), (-0.225, -0.141), (-0.105, -0.080), (0.105, -0.080), (0.225, -0.141), (0.246, -0.120),
            (0.170 + right_radius, 0.125)]
    for start, end in zip(path, path[1:]):
        spot_list = [(*start, 0.018), (*end, 0.018), (*end, 0.066), (*start, 0.066)]
        mesh = bpy.data.meshes.new("tape-path")
        mesh.from_pydata(spot_list, [], [(0, 1, 2, 3)])
        mesh.materials.append(surface["tape"])
        bpy.context.collection.objects.link(bpy.data.objects.new("tape-path", mesh))
    for index in range(5):
        left = -0.115 + index * 0.048
        add_box(name="key", low=(left, -0.275, 0), high=(left + 0.038, -0.245, 0.012), material=surface["red"] if index == 4 else surface["black"], round_edge=0.003)
    deck_part_list = [thing for thing in bpy.data.objects if thing not in first_part]
    hold_together(name="deck-holder", part_list=deck_part_list, place=(x, y - 0.03, 0.90), turn=(38, 0, 0))
    # 3. The bridge with the meters stands behind the deck.
    add_box(name="bridge", low=(x - wide / 2, y + 0.20, 0.72), high=(x + wide / 2, y + 0.31, 1.46), material=surface["body"], round_edge=0.012)
    for row in range(2):
        for column in range(8):
            left, foot = x - 0.335 + column * 0.085, 1.215 + row * 0.105
            add_box(name="meter-frame", low=(left, y + 0.188, foot), high=(left + 0.075, y + 0.205, foot + 0.082), material=surface["black"], round_edge=0.003)
            add_box(name="meter", low=(left + 0.007, y + 0.184, foot + 0.026), high=(left + 0.068, y + 0.190, foot + 0.074), material=surface["meter"])
            lean = math.radians(random.uniform(-38, 24))
            add_rod(name="needle", start=(left + 0.0375, y + 0.182, foot + 0.022),
                    end=(left + 0.0375 + 0.044 * math.sin(lean), y + 0.182, foot + 0.022 + 0.044 * math.cos(lean)), radius=0.0008, material=surface["black"])


def add_light(kind, place, watts, colour, size=0.1, towards=None):
    data = bpy.data.lights.new("light", kind)
    data.energy, data.color = watts, colour
    if kind == "AREA":
        data.shape, data.size = "SQUARE", size
    else:
        data.shadow_soft_size = size
    light = bpy.data.objects.new("light", data)
    light.location = place
    if towards:
        light.rotation_euler = (Vector(towards) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(light)


def set_light(is_day):
    """Low morning sun through the window by day; a dusky blue window and warm lamps in the evening."""
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    sky = (0.86, 0.93, 1.0) if is_day else (0.16, 0.25, 0.46)
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (*sky, 1), 1.9 if is_day else 0.8
    if is_day:
        add_light(kind="AREA", place=(-3.4, 0.7, 3.0), watts=2300, colour=(1.0, 0.86, 0.68), size=0.35, towards=(1.5, 1.7, 0.8))
        add_light(kind="AREA", place=(0.05, -0.2, 2.0), watts=26, colour=(1.0, 0.90, 0.76), size=0.5, towards=(1.2, 0.5, 1.4))
        add_light(kind="AREA", place=(1.8, -2.8, 2.4), watts=22, colour=(1.0, 0.97, 0.92), size=2.2, towards=(1.8, 2.6, 1.0))
    else:
        add_light(kind="AREA", place=(1.0, -0.4, 2.7), watts=52, colour=(1.0, 0.70, 0.42), size=0.30, towards=(1.2, 0.8, 0.9))
        add_light(kind="AREA", place=(1.7, 1.1, 2.7), watts=26, colour=(1.0, 0.74, 0.48), size=0.35, towards=(1.66, 2.1, 0.9))
        add_light(kind="AREA", place=(1.8, -2.8, 2.4), watts=7, colour=(1.0, 0.84, 0.68), size=2.2, towards=(1.8, 2.6, 1.0))


def aim_camera(place, towards, lens, sharp_at):
    data = bpy.data.cameras.new("camera")
    data.lens, data.sensor_fit, data.sensor_height, data.sensor_width = lens, "VERTICAL", 36, 24
    data.dof.use_dof, data.dof.aperture_fstop = True, 5.6
    data.dof.focus_distance = (Vector(sharp_at) - Vector(place)).length
    camera = bpy.data.objects.new("camera", data)
    camera.location = place
    camera.rotation_euler = (Vector(towards) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(camera)
    bpy.context.scene.camera = camera


def write_picture(picture):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "METAL"
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", int(SAMPLES), True
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.45
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 92
    scene.render.filepath = str(OUT / f"{picture}.jpg")
    bpy.ops.render.render(write_still=True)


def draw(picture):
    state = STATE_DICT[picture]
    random.seed(7)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    surface = make_all_materials()
    build_room(surface)
    seat_high = add_stool(place=STOOL_PLACE, high=0.74)
    add_glass(place=(STOOL_PLACE[0] + 0.075, STOOL_PLACE[1] - 0.06, seat_high), is_full=state["is_full"], surface=surface)
    if state["is_full"]:
        add_bottle(place=(STOOL_PLACE[0] - 0.06, STOOL_PLACE[1] + 0.03, seat_high), surface=surface)
    hook = add_microphone(place=MICROPHONE_PLACE, surface=surface)
    if state["phones"] == "hook":
        add_headphones(place=hook - Vector((0, 0, 0.170)), surface=surface, turn=(0, 0, 60))
    else:
        add_headphones(place=(STOOL_PLACE[0] - 0.07, STOOL_PLACE[1] + 0.02, seat_high + 0.044), surface=surface, turn=(-90, 0, 200))
    add_tape_machine(place=MACHINE_PLACE, left_part=state["left_part"], surface=surface)
    set_light(is_day=state["is_day"])
    aim_camera(place=(1.27, -1.06, 1.60), towards=(1.36, 2.0, 1.04), lens=36, sharp_at=(1.2, 0.75, 1.2))
    write_picture(picture)


if __name__ == "__main__":                                  # another scene's script takes this file's parts without drawing the room
    for picture_name in PICTURE_LIST:
        draw(picture_name)
