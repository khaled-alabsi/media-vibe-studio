"""The pictures of the tool `lamp_room` (`renderer_web/templates/lamp_room.html`), rendered with Cycles into `assets/lamp-room/`.

    python scripts/lamp-room/fetch_assets.py <models folder>
    blender -b -P scripts/lamp-room/room.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures by day: home (the furnished room), chairs (the cabinet and the clock are gone), table (the chairs are gone too), empty
(everything is gone but the lamp). Seen from a child's bed: dark (the lamp is out), night (the lamp is on, cloth lies on the table),
first (one small dress of that cloth hangs on the wall), morning (two hang there as the day begins, and the lamp is still on).
Models and surfaces: Poly Haven, CC0. The cloth, the dresses, the thread and the peg rail are this file's own.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

ASSETS, OUT, SAMPLES, *PICTURE_LIST = sys.argv[sys.argv.index("--") + 1:]
ASSETS, OUT = Path(ASSETS).resolve(), Path(OUT).resolve()
WIDTH, HEIGHT = 1206, 2144                                   # larger than the frame, since the tool's camera goes nearer
ROOM_WIDE, ROOM_DEEP, ROOM_HIGH = 3.0, 3.0, 2.75            # metres; x from 0, y from 0 to the back wall, the camera at y below 0
WINDOW_FROM, WINDOW_TO, WINDOW_SILL, WINDOW_HEAD = 1.35, 2.45, 0.9, 2.25
TABLE_PLACE, TABLE_TOP = (1.3, 2.05, 0), 0.76
LAMP_PLACE = (1.55, 2.2, TABLE_TOP)
LAMP_COLOUR = (1.0, 0.70, 0.40)
DAY_COLOUR = (0.88, 0.94, 1.0)
DAY_PICTURES = ("home", "chairs", "table", "empty")
LAMP_WATTS = {"night": 58, "first": 58, "morning": 40}
CLOCK_TIME = {"home": (10, 10), "dark": (8, 50), "night": (11, 20), "first": (2, 35), "morning": (6, 5)}
CABINET_WIDE = 1.23                                         # metres, as `add_model` prints it for a height of 1.22


def find_shader(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def make_surface(name, folder, tile, tint=None, stripes=None):
    """Give me a material from a folder of Poly Haven pictures, one picture every `tile` metres.

    `stripes` (two colours) lays a printed wallpaper stripe over the surface's own bumps."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place = nodes.new("ShaderNodeTexCoord")
    scale = nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    links.new(place.outputs["Object"], scale.inputs["Vector"])

    def load(kind, colour):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(ASSETS / folder / f"{kind}.jpg"), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        node.projection = "BOX"
        node.projection_blend = 0.15
        links.new(scale.outputs["Vector"], node.inputs["Vector"])
        return node

    def multiply(first, second):
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        next(socket for socket in mix.inputs if socket.name == "Factor" and socket.type == "VALUE").default_value = 1.0
        colour_inputs = [socket for socket in mix.inputs if socket.type == "RGBA"]
        links.new(first, colour_inputs[0])
        if isinstance(second, tuple):
            colour_inputs[1].default_value = (*second, 1)
        else:
            links.new(second, colour_inputs[1])
        return next(socket for socket in mix.outputs if socket.type == "RGBA")

    colour = load("Diffuse", True).outputs["Color"]
    if tint:
        colour = multiply(colour, tint)
    if stripes:
        wave = nodes.new("ShaderNodeTexWave")
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 1.0
        flat = nodes.new("ShaderNodeMapping")
        flat.inputs["Scale"].default_value = (4.2, 4.2, 0.0)
        links.new(place.outputs["Object"], flat.inputs["Vector"])
        links.new(flat.outputs["Vector"], wave.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*stripes[0], 1), (*stripes[1], 1)
        ramp.color_ramp.elements[1].position = 0.5
        links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        colour = multiply(colour, ramp.outputs["Color"])
    links.new(colour, shader.inputs["Base Color"])
    links.new(load("Rough", False).outputs["Color"], shader.inputs["Roughness"])
    bump = nodes.new("ShaderNodeNormalMap")
    bump.inputs["Strength"].default_value = 0.6
    links.new(load("nor_gl", False).outputs["Color"], bump.inputs["Color"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def make_plain(name, colour, rough=0.7):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = find_shader(material)
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = rough
    return material


def add_box(name, low, high, material):
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    bpy.ops.mesh.primitive_cube_add(size=1, location=middle)
    box = bpy.context.object
    box.name, box.scale = name, [b - a for a, b in zip(low, high)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    box.data.materials.append(material)
    return box


def add_mesh(name, point_list, face_list, material, place, turn=0.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_list, [], face_list)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    thing.location, thing.rotation_euler = place, Euler((0, 0, math.radians(turn)))
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    return thing


def add_model(name, place, turn=0.0, high=None):
    """Stand a Poly Haven model with its foot at `place`, turned by `turn` degrees, `high` metres tall when named."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / name / f"{name}.gltf"))
    part_list = [thing for thing in bpy.data.objects if thing not in before]
    holder = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(holder)
    for part in part_list:
        if part.parent is None:
            part.parent = holder
    bpy.context.view_layer.update()
    corner_list = [part.matrix_world @ Vector(corner) for part in part_list if part.type == "MESH" for corner in part.bound_box]
    low = [min(corner[axis] for corner in corner_list) for axis in range(3)]
    top = [max(corner[axis] for corner in corner_list) for axis in range(3)]
    size = high / (top[2] - low[2]) if high else 1.0
    holder.scale = (size, size, size)
    holder.rotation_euler = Euler((0, 0, math.radians(turn)))
    foot = Vector(((low[0] + top[0]) / 2, (low[1] + top[1]) / 2, low[2])) * size
    foot.rotate(holder.rotation_euler)
    holder.location = Vector(place) - foot
    print(name, "stands", [round((b - a) * size, 2) for a, b in zip(low, top)])
    return holder


def set_clock(holder, hour, minute):
    """Turn the hands of the mantel clock model, which stand at three o'clock in its file."""
    middle_high, hand_y = 0.0915, (-0.0484, -0.0469)
    clock = next(part for part in holder.children_recursive if part.type == "MESH" and "glass" not in part.name)
    mesh, group_of = clock.data, {}

    def find_group(corner):
        while group_of.setdefault(corner, corner) != corner:
            corner = group_of[corner]
        return corner

    corner_list = [tuple(round(value, 5) for value in point.co) for point in mesh.vertices]
    for edge in mesh.edges:
        first, second = (find_group(corner_list[index]) for index in edge.vertices)
        group_of[first] = second
    part_list = {}
    for index, corner in enumerate(corner_list):
        part_list.setdefault(find_group(corner), []).append(index)
    hand_list = []
    for index_list in part_list.values():
        point_list = [mesh.vertices[index].co for index in index_list]
        if len(index_list) > 300 and all(hand_y[0] < point.y < hand_y[1] for point in point_list):
            hand_list.append((max(point.z for point in point_list) - middle_high, index_list))
    if len(hand_list) != 2:
        raise SystemExit(f"The clock model should have two hands, and {len(hand_list)} were found.")
    minute_hand, hour_hand = (index_list for _, index_list in sorted(hand_list, key=lambda hand: hand[0], reverse=True))
    for index_list, degrees in ((minute_hand, minute * 6), (hour_hand, (hour % 12 + minute / 60) * 30 - 90)):
        turn = math.radians(degrees)
        for index in index_list:
            point = mesh.vertices[index].co
            across, up = point.x, point.z - middle_high
            point.x = across * math.cos(turn) + up * math.sin(turn)
            point.z = middle_high + up * math.cos(turn) - across * math.sin(turn)


def find_top(x, y, from_high=1.4):
    """Say how high the first thing below this spot is."""
    graph = bpy.context.evaluated_depsgraph_get()
    is_hit, spot, *_ = bpy.context.scene.ray_cast(graph, Vector((x, y, from_high)), Vector((0, 0, -1)))
    return spot.z if is_hit else 0.0


def add_scissors(place, turn, steel, black):
    """Lay a tailor's pair of scissors, a little open, on the table."""
    holder = bpy.data.objects.new("scissors", None)
    bpy.context.collection.objects.link(holder)
    for side in (-1, 1):
        outline = [(0.0, 0.135), (side * 0.010, 0.060), (side * 0.011, 0.0), (side * 0.006, -0.050), (-side * 0.004, -0.050), (-side * 0.006, 0.0)]
        low, high = 0.002 + 0.002 * (side > 0), 0.004 + 0.002 * (side > 0)
        count = len(outline)
        face_list = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))]
        face_list += [(step, (step + 1) % count, count + (step + 1) % count, count + step) for step in range(count)]
        blade = add_mesh("blade", [(x, y, low) for x, y in outline] + [(x, y, high) for x, y in outline], face_list, steel, (0, 0, 0), side * 13)
        for face in blade.data.polygons:
            face.use_smooth = False
        bpy.ops.mesh.primitive_torus_add(major_radius=0.021, minor_radius=0.0042, major_segments=64, location=(side * 0.012, -0.072, 0.005))
        ring = bpy.context.object
        ring.scale = (0.85, 1.25, 1.0)
        ring.data.materials.append(black)
        ring.parent, blade.parent = blade, holder
        for face in ring.data.polygons:
            face.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.004, depth=0.003, location=(0, 0, 0.007))
    bpy.context.object.data.materials.append(steel)
    bpy.context.object.parent = holder
    holder.location, holder.rotation_euler = place, Euler((0, 0, math.radians(turn)))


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


def drop_cloth(place, size, material, falls_on, turn=0.0):
    """Let a flat piece of cloth fall on the things below it, and keep it where it comes to rest."""
    count = 70
    point_list = [((column / count - 0.5) * size[0], (row / count - 0.5) * size[1], 0.01 * math.sin(column * 0.5) * math.cos(row * 0.37))
                  for row in range(count + 1) for column in range(count + 1)]
    face_list = [(row * (count + 1) + column, row * (count + 1) + column + 1, (row + 1) * (count + 1) + column + 1,
                  (row + 1) * (count + 1) + column) for row in range(count) for column in range(count)]
    cloth_thing = add_mesh("cloth", point_list, face_list, material, place, turn)
    for thing in falls_on:
        for part in [thing, *thing.children_recursive]:
            if part.type == "MESH":
                part.modifiers.new("collision", "COLLISION")
                part.collision.thickness_outer = 0.006
                part.collision.cloth_friction = 60
    cloth = cloth_thing.modifiers.new("cloth", "CLOTH")
    cloth.settings.quality, cloth.settings.mass = 8, 0.25
    cloth.settings.tension_stiffness = cloth.settings.compression_stiffness = 15
    cloth.settings.bending_stiffness = 0.12
    cloth.collision_settings.distance_min = 0.004
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = 0.004
    cloth.point_cache.frame_end = 80
    for frame in range(1, 81):
        bpy.context.scene.frame_set(frame)
    for thing in bpy.context.selected_objects:
        thing.select_set(False)
    bpy.context.view_layer.objects.active = cloth_thing
    cloth_thing.select_set(True)
    bpy.ops.object.modifier_apply(modifier="cloth")
    cloth_thing.modifiers.new("thick", "SOLIDIFY").thickness = 0.002
    smooth = cloth_thing.modifiers.new("smooth", "SUBSURF")
    smooth.levels = smooth.render_levels = 1


def blend(table, height):
    for (low, value), (top, next_value) in zip(table, table[1:]):
        if low <= height <= top:
            part = (height - low) / (top - low)
            part = part * part * (3 - 2 * part)
            return value + (next_value - value) * part
    return table[-1][1]


def add_dress(place, size, material, trim, wood, seed=0.0, turn=0.0):
    """Hang a child's dress on a wooden hanger: a gathered skirt, a sash, puffed sleeves and a collar in `trim`. `place` is its hook."""
    before = set(bpy.data.objects)
    long = 0.80 * size
    wide_table = [(0.0, 0.29), (0.35, 0.22), (0.56, 0.135), (0.62, 0.135), (0.85, 0.165), (0.95, 0.14), (1.0, 0.06)]
    deep_table = [(0.0, 0.10), (0.35, 0.085), (0.56, 0.05), (0.62, 0.05), (0.85, 0.055), (0.95, 0.035), (1.0, 0.03)]
    rows, columns = 90, 200
    point_list = []
    for row in range(rows + 1):
        height = row / rows
        fold = 0.042 * (1 - height / 0.57) ** 0.7 if height < 0.57 else 0.004 if height < 0.95 else 0.0
        for column in range(columns):
            angle = 2 * math.pi * column / columns
            sway = 0.5 * math.sin(height * 4 + seed)
            ripple = (math.sin(angle * 9 + seed + sway) + 0.45 * math.sin(angle * 16 + 2 * seed + 1.3)
                      + 0.5 * math.sin(angle * 4 + seed * 3 + sway))
            wide = (blend(wide_table, height) + fold * ripple * 0.6) * size
            deep = (blend(deep_table, height) + fold * ripple) * size
            hem = 0.010 * math.sin(angle * 6 + seed) * (1 - height) ** 4
            point_list.append((wide * math.cos(angle), deep * math.sin(angle), height * long + hem))
    face_list = [(row * columns + column, row * columns + (column + 1) % columns, (row + 1) * columns + (column + 1) % columns,
                  (row + 1) * columns + column) for row in range(rows) for column in range(columns)]
    foot = Vector((0, 0, -long - 0.10))
    dress = add_mesh("dress", point_list, face_list, material, foot)
    dress.data.materials.append(trim)
    for face in dress.data.polygons:
        height = (face.index // columns + 0.5) / rows
        face.material_index = 1 if 0.565 <= height <= 0.615 or height >= 0.945 else 0
    dress.modifiers.new("thick", "SOLIDIFY").thickness = 0.003
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=foot + Vector((side * 0.170 * size, 0, 0.85 * long)))
        sleeve = bpy.context.object
        sleeve.scale = (0.062 * size, 0.055 * size, 0.092 * size)
        sleeve.rotation_euler = Euler((0, math.radians(-side * 24), 0))
        for point in sleeve.data.vertices:
            turn = math.atan2(point.co.y, point.co.x)
            point.co *= 1 + 0.06 * math.sin(turn * 11 + seed) * (1 - abs(point.co.z))
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        sleeve.data.materials.append(material)
        for face in sleeve.data.polygons:
            face.use_smooth = True
    hanger = foot + Vector((0, 0, long + 0.005))
    add_box("hanger", hanger + Vector((-0.045 * size, -0.008, -0.01)), hanger + Vector((0.045 * size, 0.008, 0.008)), wood)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.003, depth=0.10, location=hanger + Vector((0, 0, 0.055)))
    bpy.context.object.data.materials.append(wood)
    holder = bpy.data.objects.new("dress-holder", None)
    bpy.context.collection.objects.link(holder)
    for part in set(bpy.data.objects) - before - {holder}:
        part.parent = holder
    holder.location, holder.rotation_euler = Vector(place) - Vector((0, 0.15 * size, 0)), Euler((0, 0, math.radians(turn)))


def add_thread(place, colour, wood):
    """Stand a wooden reel of thread on the table."""
    for low, high, radius, material in ((0, 0.006, 0.017, wood), (0.006, 0.040, 0.0135, colour), (0.040, 0.046, 0.017, wood)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=high - low, location=Vector(place) + Vector((0, 0, (low + high) / 2)))
        bpy.context.object.data.materials.append(material)


def build_shell(wood, wall, white):
    """The room: a floor, a back wall, two side walls, a window on the left and a skirting board. The front stays open."""
    add_box("floor", (-0.1, -3.0, -0.1), (ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, 0), wood)
    add_box("back", (-0.1, ROOM_DEEP, 0), (ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, ROOM_HIGH), wall)
    add_box("right", (ROOM_WIDE, -3.0, 0), (ROOM_WIDE + 0.1, ROOM_DEEP, ROOM_HIGH), wall)
    add_box("left-front", (-0.1, -3.0, 0), (0, WINDOW_FROM, ROOM_HIGH), wall)
    add_box("left-back", (-0.1, WINDOW_TO, 0), (0, ROOM_DEEP, ROOM_HIGH), wall)
    add_box("left-under", (-0.1, WINDOW_FROM, 0), (0, WINDOW_TO, WINDOW_SILL), wall)
    add_box("left-over", (-0.1, WINDOW_FROM, WINDOW_HEAD), (0, WINDOW_TO, ROOM_HIGH), wall)
    add_box("ceiling", (-0.1, -3.0, ROOM_HIGH), (ROOM_WIDE + 0.1, ROOM_DEEP + 0.1, ROOM_HIGH + 0.1), white)
    add_box("skirting", (0, ROOM_DEEP - 0.02, 0), (ROOM_WIDE, ROOM_DEEP, 0.16), white)
    add_box("skirting-right", (ROOM_WIDE - 0.02, -3.0, 0), (ROOM_WIDE, ROOM_DEEP, 0.16), white)
    add_box("picture-rail", (0, ROOM_DEEP - 0.025, 2.30), (ROOM_WIDE, ROOM_DEEP, 2.35), white)
    for name, low, high in (("front", WINDOW_FROM - 0.08, WINDOW_FROM), ("back", WINDOW_TO, WINDOW_TO + 0.08)):
        add_box(f"frame-{name}", (-0.1, low, WINDOW_SILL), (0.03, high, WINDOW_HEAD + 0.08), white)
    add_box("sill", (-0.1, WINDOW_FROM - 0.1, WINDOW_SILL - 0.04), (0.09, WINDOW_TO + 0.1, WINDOW_SILL), white)
    middle = (WINDOW_FROM + WINDOW_TO) / 2
    add_box("bar-up", (-0.07, middle - 0.02, WINDOW_SILL), (-0.04, middle + 0.02, WINDOW_HEAD), white)
    add_box("bar-across", (-0.07, WINDOW_FROM, 1.56), (-0.04, WINDOW_TO, 1.60), white)


def add_peg_rail(wood):
    add_box("rail", (0.30, ROOM_DEEP - 0.03, 2.02), (1.60, ROOM_DEEP, 2.11), wood)
    for place in (0.57, 0.88, 1.18, 1.48):
        add_box("peg", (place - 0.011, ROOM_DEEP - 0.19, 2.055), (place + 0.011, ROOM_DEEP - 0.03, 2.077), wood)


def add_unfaded_wall(low, high, material):
    """Show the fresher wallpaper where a piece of furniture kept the light off it; its stripes go on in the wall's own."""
    middle = Vector((ROOM_WIDE / 2, ROOM_DEEP + 0.05, ROOM_HIGH / 2))
    corner_list = [Vector((x, ROOM_DEEP - 0.001, z)) - middle for x, z in
                   ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
    add_mesh("unfaded", corner_list, [(0, 1, 2, 3)], material, middle)


def set_sky(colour, strength):
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (*colour, 1), strength


def aim_camera(place, towards, lens):
    data = bpy.data.cameras.new("camera")
    data.lens, data.sensor_fit, data.sensor_height, data.sensor_width = lens, "VERTICAL", 36, 24
    camera = bpy.data.objects.new("camera", data)
    camera.location = place
    camera.rotation_euler = (Vector(towards) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(camera)
    bpy.context.scene.camera = camera


def light_day(sun_watts, sky, sun_colour=(1.0, 0.94, 0.84)):
    set_sky(colour=DAY_COLOUR, strength=sky)
    add_light("AREA", (-1.6, 1.5, 2.9), sun_watts, sun_colour, size=0.5, towards=(1.5, 2.2, 0.5))
    add_light("AREA", (1.5, -2.6, 2.3), sun_watts * 0.07, (1.0, 0.97, 0.92), size=2.2, towards=(1.5, 2.6, 1.0))


def turn_profile(name, profile, material, place):
    """Turn a line of (radius, height) points round the upright axis, as a lathe does."""
    count = 96
    point_list = [(radius * math.cos(2 * math.pi * step / count), radius * math.sin(2 * math.pi * step / count), height)
                  for radius, height in profile for step in range(count)]
    face_list = [(row * count + step, row * count + (step + 1) % count, (row + 1) * count + (step + 1) % count, (row + 1) * count + step)
                 for row in range(len(profile) - 1) for step in range(count)]
    return add_mesh(name, point_list, face_list, material, place)


def add_lamp(place, watts=0):
    """An oil lamp of about 1900: a brass foot, a painted font, a milk-glass shade and a clear chimney. Lit when it has watts."""
    brass = make_plain("brass", (0.62, 0.40, 0.14), rough=0.28)
    find_shader(brass).inputs["Metallic"].default_value = 1.0
    font = make_plain("font", (0.09, 0.22, 0.24), rough=0.15)
    clear = make_plain("clear", (1.0, 1.0, 1.0), rough=0.02)
    find_shader(clear).inputs["Alpha"].default_value = 0.16
    milk = make_plain("milk", (0.95, 0.92, 0.86), rough=0.25)
    if watts:
        find_shader(milk).inputs["Emission Color"].default_value = (1.0, 0.72, 0.42, 1)
        find_shader(milk).inputs["Emission Strength"].default_value = 3.2
    turn_profile("lamp-foot", [(0, 0), (0.075, 0), (0.077, 0.008), (0.060, 0.020), (0.030, 0.034), (0.017, 0.055), (0.015, 0.090), (0.024, 0.105),
                               (0.030, 0.112)], brass, place)
    turn_profile("lamp-font", [(0.030, 0.112), (0.058, 0.128), (0.070, 0.152), (0.066, 0.178), (0.046, 0.196), (0.026, 0.203)], font, place)
    turn_profile("lamp-burner", [(0.026, 0.203), (0.030, 0.210), (0.030, 0.226), (0.022, 0.240), (0.020, 0.250)], brass, place)
    shade = turn_profile("lamp-shade", [(0.128, 0.262), (0.126, 0.275), (0.112, 0.305), (0.086, 0.338), (0.058, 0.362), (0.040, 0.372), (0.038, 0.384)],
                         milk, place)
    shade.modifiers.new("thick", "SOLIDIFY").thickness = 0.003
    chimney = turn_profile("lamp-chimney", [(0.021, 0.250), (0.030, 0.285), (0.026, 0.330), (0.019, 0.380), (0.018, 0.470)], clear, place)
    chimney.modifiers.new("thick", "SOLIDIFY").thickness = 0.0015
    if watts:
        chimney.visible_shadow = shade.visible_shadow = False
        add_light("POINT", (place[0], place[1], place[2] + 0.29), watts, LAMP_COLOUR, size=0.05)


def add_bed(place, cloth_material, white, wide=0.9):
    """A bed that stands along the room, seen by the child who lies in it: a blanket falls over the child's legs and feet."""
    add_model("old_bed_frame", place, turn=0, high=1.0)
    mattress = add_box("mattress", (place[0] - wide / 2 + 0.05, place[1] - 0.88, 0.36), (place[0] + wide / 2 - 0.05, place[1] + 0.86, 0.52), white)
    round_edge = mattress.modifiers.new("round", "BEVEL")
    round_edge.width, round_edge.segments = 0.06, 8
    under_list = [mattress]
    for side, foot_y in ((-1, 0.50), (1, 0.44)):
        for middle, scale in (((side * 0.105, foot_y, 0.60), (0.050, 0.055, 0.115)), ((side * 0.09, foot_y - 0.42, 0.555), (0.060, 0.45, 0.055))):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=Vector(place) + Vector(middle))
            bpy.context.object.scale = scale
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            under_list.append(bpy.context.object)
    drop_cloth((place[0], place[1] - 0.05, 0.76), (1.02, 1.55), cloth_material, under_list)


def draw(picture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    boards = make_surface("boards", "wood_floor_worn", 1.8, tint=(0.80, 0.74, 0.68))
    wall = make_surface("wall", "painted_plaster_wall", 2.0, stripes=((0.93, 0.90, 0.80), (0.62, 0.74, 0.70)))
    gingham = make_surface("gingham", "gingham_check", 0.16)
    linen = make_surface("linen", "rough_linen", 0.35, tint=(1.0, 0.97, 0.90))
    white = make_plain("white", (0.82, 0.79, 0.72))
    wood = make_plain("wood", (0.20, 0.10, 0.05), rough=0.45)
    red = make_plain("red", (0.55, 0.07, 0.06))
    green = make_plain("green", (0.06, 0.22, 0.12))
    build_shell(wood=boards, wall=wall, white=white)
    add_peg_rail(wood)
    is_day = picture in DAY_PICTURES
    if is_day:
        light_day(sun_watts=520, sky=1.6)
    elif picture == "morning":
        light_day(sun_watts=430, sky=1.5, sun_colour=(1.0, 0.86, 0.72))
    else:
        set_sky(colour=(0.20, 0.30, 0.55), strength=0.7)
    if picture == "empty":
        add_lamp((1.45, 1.95, 0))
    else:
        table = add_model("round_wooden_table_01", TABLE_PLACE, high=TABLE_TOP)
        add_lamp(LAMP_PLACE, watts=LAMP_WATTS.get(picture, 0))
        if picture != "table":
            add_model("painted_wooden_chair_01", (2.12, 1.75, 0), turn=-70, high=0.94)
            add_model("painted_wooden_chair_01", (0.60, 1.78, 0), turn=62, high=0.94)
        if picture not in ("table", "chairs"):
            add_model("painted_wooden_cabinet", (2.35, 2.66, 0), high=1.22)
            set_clock(add_model("mantel_clock_01", (2.35, 2.62, 1.22), high=0.22), *CLOCK_TIME[picture])
    if picture in ("chairs", "table", "empty"):
        fresh_wall = make_surface("fresh-wall", "painted_plaster_wall", 2.0, stripes=((1.0, 0.98, 0.91), (0.46, 0.68, 0.64)))
        add_unfaded_wall((2.35 - CABINET_WIDE / 2, 0.16), (2.35 + CABINET_WIDE / 2, 1.22), fresh_wall)
    if not is_day:
        for place, colour in (((1.02, 1.80, TABLE_TOP), red), ((1.10, 1.74, TABLE_TOP), green), ((1.70, 1.86, TABLE_TOP), red)):
            add_thread(place, colour, wood)
        if picture in ("first", "morning"):
            add_dress((0.57, ROOM_DEEP - 0.02, 2.07), 1.0, gingham, white, wood, seed=0.4, turn=-9)
        if picture == "morning":
            add_dress((1.18, ROOM_DEEP - 0.02, 2.07), 0.80, gingham, red, wood, seed=2.1, turn=13)
        else:
            size = (0.50, 0.70) if picture == "first" else (0.72, 0.95)
            drop_cloth((1.22, 1.72, TABLE_TOP + 0.10), size, gingham, [table, bpy.data.objects["floor"]], turn=12)
        steel, black = make_plain("steel", (0.55, 0.55, 0.56), rough=0.25), make_plain("black", (0.02, 0.02, 0.02), rough=0.35)
        find_shader(steel).inputs["Metallic"].default_value = 1.0
        spot = (1.58, 1.76)
        add_scissors((*spot, find_top(*spot) + 0.002), 58, steel, black)
        add_bed((1.45, -0.75, 0), linen, white)
        aim_camera(place=(1.45, -1.75, 1.50), towards=(1.42, 2.3, 0.92), lens=33)
    else:
        aim_camera(place=(1.55, -1.75, 1.40), towards=(1.45, 2.5, 1.02), lens=35)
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
    scene.view_settings.exposure = 0.65 if is_day else 0.35
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 92
    scene.render.filepath = str(OUT / f"{picture}.jpg")
    bpy.ops.render.render(write_still=True)


for picture_name in PICTURE_LIST:
    draw(picture_name)
