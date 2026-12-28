"""The mushroom that lifts a paving stone, seen from the ground, rendered with Cycles.

    python scripts/mushroom-stone/fetch_assets.py <models folder>
    blender -b -P scripts/mushroom-stone/scene.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures: closed (the stone lies flat, only a crack of dark along one edge), bump (its front edge stands a little up, something pale is
under it), lifted (the mushroom stands in the gap and holds the stone up), open (the stone lies aside, the mushroom is open in the sun),
meadow (a ring of open mushrooms in the grass before hills). One unit is ten centimetres.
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
# how far the slab's front edge is turned up in degrees, how tall the mushroom is, how far its cap has opened (0 a button, 1 flat)
STATES = {"closed": (0.6, 0.0, 0.0), "bump": (9.0, 0.44, 0.0), "lifted": (31.0, 1.62, 0.12), "open": (None, 2.7, 0.85)}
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


def make_mushroom_skin(name, low, high, fibre, dark_from, dark_to, bump_depth):
    """Give me the skin of a mushroom: a dark and a pale colour mixed by the fine structure named in `fibre`.

    `fibre` is how often the structure repeats across, round and up the thing: (9, 9, 9) gives scales, (14, 14, 1.2) gives upright threads."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place, scale = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = fibre
    links.new(place.outputs["Object"], scale.inputs["Vector"])
    fine, wide = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value, fine.inputs["Roughness"].default_value = 1.0, 12, 0.68
    fine.inputs["Distortion"].default_value = 0.0
    wide.inputs["Scale"].default_value, wide.inputs["Detail"].default_value = 1.1, 3
    links.new(scale.outputs["Vector"], fine.inputs["Vector"])
    links.new(place.outputs["Object"], wide.inputs["Vector"])
    together = nodes.new("ShaderNodeMath")
    together.operation = "MULTIPLY_ADD"
    together.inputs[1].default_value = 0.2                   # little of the wide cloud: more of it reads as marble
    links.new(wide.outputs["Fac"], together.inputs[0])
    weaker = nodes.new("ShaderNodeMath")
    weaker.operation = "MULTIPLY"
    weaker.inputs[1].default_value = 0.8
    links.new(fine.outputs["Fac"], weaker.inputs[0])
    links.new(weaker.outputs["Value"], together.inputs[2])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = dark_from, dark_to
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*high, 1)
    links.new(together.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.8, bump_depth
    links.new(fine.outputs["Fac"], bump.inputs["Height"])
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
    for radius, high in profile:
        for step in range(ring_count):
            angle = 2 * math.pi * step / ring_count
            sway = 1 + wobble * noise.noise(Vector((math.cos(angle) * 1.3 + seed, math.sin(angle) * 1.3, high * 1.2)))
            lift = wobble * 0.55 * radius * noise.noise(Vector((math.cos(angle) * 1.7, math.sin(angle) * 1.7 + seed, 3.0)))
            point_list.append((radius * sway * math.cos(angle), radius * sway * math.sin(angle), high + lift))
    for row in range(len(profile) - 1):
        for step in range(ring_count):
            after = (step + 1) % ring_count
            face_list.append((row * ring_count + step, row * ring_count + after,
                              (row + 1) * ring_count + after, (row + 1) * ring_count + step))
    return add_mesh(name=name, point_list=point_list, face_list=face_list, material=material)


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
    holder.location, holder.rotation_euler = place, Euler((math.radians(lean), math.radians(lean * 0.6), seed))
    return holder, stem_top + cap_high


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
    wear.texture, wear.strength, wear.mid_level = worn, 0.13, 0.5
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
    cap = make_mushroom_skin(name="cap skin", low=(0.17, 0.085, 0.04), high=(0.62, 0.47, 0.31), fibre=(13, 13, 9), dark_from=0.41, dark_to=0.56, bump_depth=0.06)
    stem = make_mushroom_skin(name="stem skin", low=(0.36, 0.26, 0.17), high=(0.72, 0.62, 0.48), fibre=(11, 11, 1.1), dark_from=0.38, dark_to=0.56, bump_depth=0.05)
    gills = make_mushroom_skin(name="gill skin", low=(0.20, 0.10, 0.07), high=(0.42, 0.25, 0.18), fibre=(3, 3, 3), dark_from=0.4, dark_to=0.6, bump_depth=0.01)

    return cap, stem, gills


def build_yard(picture):
    """The paving of a town yard; the stone in the middle is the one that is lifted."""
    turned_up, high, opened = STATES[picture]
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

    # 2. the stone itself: turned up at its far edge, or thrown aside on its neighbour
    slab = add_slab(low=(-SLAB_WIDE / 2, 0.0, 0.0), shape=make_slab_shape(material=stone, seed=9, fineness=6))
    if turned_up is None:
        slab.location = (2.35, 5.1, 0.95)
        slab.rotation_euler = Euler((math.radians(-13), math.radians(17), math.radians(-22)))
    else:
        slab.rotation_euler = Euler((math.radians(-turned_up), 0, 0))

    # 3. the mushroom under it, with a second small one beside it once there is room
    skins = make_skins()
    if high:
        foot = Vector((0.0, 0.85, 0.0))
        add_mushroom(place=foot, high=high, opened=opened, skins=skins, seed=3, lean=0 if turned_up else 2)
        if picture in ("lifted", "open"):
            add_mushroom(place=foot + Vector((-1.05, 0.25, 0)), high=high * 0.42, opened=0.0, skins=skins, seed=8, lean=-4, size=0.62)
        add_crumbs(centre=(foot.x, foot.y - 0.5, -0.05), spread=1.0, count=170, material=crumb, seed=2)
    if picture == "lifted":
        add_crumbs(centre=(0.2, -0.5, 0.0), spread=0.9, count=60, material=crumb, seed=6, big=0.06, lowest=0.02)

    # 4. moss and small green in the joints
    moss, weed = import_model("moss_01"), import_model("celandine_01")
    joint_list = [(chance.uniform(-7, 7), -JOINT / 2 + chance.uniform(-0.06, 0.06), 0.10) for _ in range(46)]
    joint_list += [(side * (SLAB_WIDE + JOINT) / 2, chance.uniform(-0.2, 9), 0.10) for side in (-1, 1) for _ in range(26)]
    joint_list = [place for place in joint_list if not (high and abs(place[0]) < 1.5 and place[1] < 0.6)]
    scatter(part_list=moss, place_list=[(across, deep, 0.34) for across, deep, _ in joint_list], size=0.75, seed=5)
    scatter(part_list=weed, place_list=[(-3.1, -0.15, 0.3), (3.3, -0.1, 0.3), (-2.3, 3.7, 0.3), (4.6, 3.7, 0.3)], size=1.3, seed=7)

    is_open = picture == "open"
    light_scene(kind="town", sun_turn=-58 if not is_open else -42, sun_high=20 if not is_open else 27, sun_power=3.2 if not is_open else 4.4)
    set_camera(place=(-1.0, -8.6, 2.1), target=(0.05, 1.0, 1.75), lens=43, sharp_at=(0, 0.3, 1.0), opening=0.9)


def build_meadow():
    """A ring of open mushrooms in short grass, the hills behind."""
    grass_ground = make_surface(name="meadow", folder="leafy_grass", tile=7.0, tint=(0.75, 0.85, 0.6), depth=0.2)
    add_ground(name="meadow", material=grass_ground, wide=120, high=0.0, uneven=0.5)
    skins, chance = make_skins(), random.Random(12)
    ring_wide = 5.2
    for step in range(15):
        angle = 2 * math.pi * step / 15 + chance.uniform(-0.09, 0.09)
        away = ring_wide * chance.uniform(0.94, 1.06)
        size = chance.uniform(0.72, 1.12)
        add_mushroom(place=(away * math.cos(angle), 4.4 + away * math.sin(angle), 0.0), high=2.3 * size, opened=chance.uniform(0.55, 1.0), skins=skins,
                     seed=step + 20, lean=chance.uniform(-7, 7), size=size)
    grass = import_model("grass_medium_01")
    place_list = [(chance.uniform(-16, 16), chance.uniform(-5, 34), 0.0) for _ in range(5200)]
    scatter(part_list=grass, place_list=place_list, size=1.5, seed=9)
    light_scene(kind="meadow", sun_turn=-50, sun_high=24, sun_power=4.2)
    set_camera(place=(-0.6, -8.2, 3.3), target=(0.1, 4.0, 2.7), lens=36, sharp_at=(0, 0.2, 1.8), opening=1.6)


def draw_picture(picture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if picture == "meadow":
        build_meadow()
    else:
        build_yard(picture=picture)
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
