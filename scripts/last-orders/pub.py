"""Still pictures of a pub counter at night: a disguise lies beside two drinks, then only the empty glasses are left. They test the design
"Gone before anyone looked".

    .venv/bin/python scripts/last-take/fetch_assets.py <models folder> pub
    blender -b -P scripts/last-orders/pub.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures: hiding (a leather cap and mirrored sunglasses lie alone on the counter), there (they lie between a white wine and a beer), gone (both
glasses are empty and the disguise is not there any more), side-there and side-gone (the last two seen from the left, closer).
The tool `pub_counter` shows four of them from `assets/pub-counter/`.
Models and surfaces: Poly Haven, CC0. The counter, the lamps, the cap, the sunglasses and the glasses are this file's own.
"""

import math
import random
import sys
from pathlib import Path

import bpy

PROGRAM_ROOT = next(folder for folder in Path(__file__).resolve().parents if (folder / "main.py").is_file())
sys.path.insert(0, str(PROGRAM_ROOT / "scripts" / "last-take"))

import studio  # noqa: E402

COUNTER_HIGH, COUNTER_DEEP, PUB_WIDE = 1.06, 0.58, 4.0      # metres; the guests stand at y below 0, the shelves are behind the counter
MIDDLE = PUB_WIDE / 2
SHELF_WALL = 1.75
SHELF_HIGH_LIST = [1.02, 1.42, 1.80]
LAMP_LIST = [MIDDLE - 0.24, MIDDLE + 0.24]
LAMP_DEEP, LAMP_HIGH = 0.80, 1.66
BOTTLE_KIND_LIST = ["alsace", "bordeaux", "burgundy", "champagne"]
# For each picture: what the two glasses hold (None: no glasses yet), whether the cap and the sunglasses lie there, and where the camera stands.
STATE_DICT = {"hiding": {"drinks": None, "is_hidden": True, "camera": "front"},
              "there": {"drinks": "full", "is_hidden": True, "camera": "front"},
              "gone": {"drinks": "empty", "is_hidden": False, "camera": "front"},
              "side-there": {"drinks": "full", "is_hidden": True, "camera": "side"},
              "side-gone": {"drinks": "empty", "is_hidden": False, "camera": "side"}}
CAMERA_DICT = {"front": {"place": (MIDDLE + 0.02, -1.10, 1.56), "towards": (MIDDLE, 0.55, 1.22), "lens": 46, "sharp_at": (MIDDLE, 0.12, COUNTER_HIGH + 0.04)},
               "side": {"place": (MIDDLE - 0.86, -0.52, 1.34), "towards": (MIDDLE + 0.17, 0.42, 1.13), "lens": 38, "sharp_at": (MIDDLE - 0.02, 0.20, COUNTER_HIGH + 0.06)}}


def make_materials():
    leather = studio.make_surface(name="cap-leather", folder="fabric_leather_02", tile=0.25, tint=(0.16, 0.15, 0.15))
    return {"counter": studio.make_surface(name="counter", folder="rosewood_veneer1", tile=0.9, tint=(0.80, 0.62, 0.52)),
            "wood": studio.make_surface(name="wood", folder="dark_wood", tile=1.0, tint=(0.75, 0.55, 0.45)),
            "leather": leather,
            "brass": studio.make_plain(name="brass", colour=(0.80, 0.55, 0.24), rough=0.22, metal=1.0),
            "gold": studio.make_plain(name="gold", colour=(0.92, 0.70, 0.36), rough=0.14, metal=1.0),
            "lens": studio.make_plain(name="lens", colour=(0.10, 0.11, 0.12), rough=0.02, metal=1.0),
            "mirror": studio.make_plain(name="mirror", colour=(0.72, 0.70, 0.68), rough=0.06, metal=1.0),
            "green": studio.make_plain(name="green", colour=(0.012, 0.055, 0.035), rough=0.20),
            "bulb": studio.make_plain(name="bulb", colour=(1.0, 0.74, 0.42), glow=9.0),
            "glass": studio.make_plain(name="glass", colour=(1.0, 1.0, 1.0), rough=0.0, clear=1.0),
            "wine": studio.make_plain(name="wine", colour=(0.96, 0.80, 0.30), rough=0.0, clear=1.0),
            "beer": studio.make_plain(name="beer", colour=(0.86, 0.40, 0.06), rough=0.0, clear=1.0),
            "foam": studio.make_plain(name="foam", colour=(0.92, 0.86, 0.74), rough=0.9),
            "mat": studio.make_plain(name="mat", colour=(0.34, 0.23, 0.13), rough=0.95)}


def build_counter(surface):
    """The counter with its brass rail in front, the shelves with the mirror behind it, and the floor."""
    studio.add_box(name="floor", low=(-1, -4, -0.1), high=(PUB_WIDE + 1, 3, 0), material=surface["wood"])
    studio.add_box(name="top", low=(-1, -0.03, COUNTER_HIGH - 0.055), high=(PUB_WIDE + 1, COUNTER_DEEP, COUNTER_HIGH), material=surface["counter"],
                   round_edge=0.018)
    studio.add_box(name="front", low=(-1, 0.05, 0), high=(PUB_WIDE + 1, 0.10, COUNTER_HIGH - 0.05), material=surface["wood"])
    for step in range(-2, 12):
        left = step * 0.45
        studio.add_box(name="panel", low=(left + 0.05, 0.028, 0.18), high=(left + 0.40, 0.052, COUNTER_HIGH - 0.17), material=surface["counter"], round_edge=0.012)
    studio.add_rod(name="rail", start=(-1, -0.075, COUNTER_HIGH - 0.13), end=(PUB_WIDE + 1, -0.075, COUNTER_HIGH - 0.13), radius=0.019, material=surface["brass"])
    for step in range(-1, 6):
        spot = 0.35 + step * 0.9
        studio.add_rod(name="rail-arm", start=(spot, -0.075, COUNTER_HIGH - 0.13), end=(spot, 0.06, COUNTER_HIGH - 0.13), radius=0.010, material=surface["brass"])

    studio.add_box(name="wall", low=(-1, SHELF_WALL + 0.02, 0), high=(PUB_WIDE + 1, SHELF_WALL + 0.12, 3.2), material=surface["wood"])
    studio.add_box(name="mirror", low=(MIDDLE - 1.35, SHELF_WALL, 1.02), high=(MIDDLE + 1.35, SHELF_WALL + 0.02, 2.35), material=surface["mirror"])
    studio.add_box(name="cabinet", low=(-1, SHELF_WALL - 0.42, 0), high=(PUB_WIDE + 1, SHELF_WALL, 0.98), material=surface["wood"])
    for high in SHELF_HIGH_LIST:
        studio.add_box(name="shelf", low=(MIDDLE - 1.40, SHELF_WALL - 0.20, high - 0.035), high=(MIDDLE + 1.40, SHELF_WALL, high), material=surface["counter"],
                       round_edge=0.006)
    for left in (MIDDLE - 1.42, MIDDLE + 1.34):
        studio.add_box(name="post", low=(left, SHELF_WALL - 0.22, 0.95), high=(left + 0.08, SHELF_WALL + 0.01, 2.42), material=surface["counter"], round_edge=0.01)
    studio.add_box(name="crown", low=(MIDDLE - 1.48, SHELF_WALL - 0.26, 2.40), high=(MIDDLE + 1.48, SHELF_WALL + 0.02, 2.52), material=surface["counter"], round_edge=0.02)


def add_bottles():
    """Fill the shelves with the four wine bottles, again and again in another order, with gaps as in a used bar."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(studio.ASSETS / "wine_bottles_01" / "wine_bottles_01.gltf"))
    bottle_list = [thing for thing in bpy.data.objects if thing not in before and thing.type == "MESH"]
    for high in SHELF_HIGH_LIST:
        left = MIDDLE - 1.30
        while left < MIDDLE + 1.28:
            if random.random() > 0.16:
                bottle = random.choice(bottle_list).copy()
                bpy.context.collection.objects.link(bottle)
                bottle.location = (left, SHELF_WALL - 0.10 + random.uniform(-0.02, 0.02), high)
                bottle.rotation_mode = "XYZ"
                bottle.rotation_euler = (0, 0, random.uniform(-math.pi, math.pi))      # labels look every way, as in a bar in use
            left += random.uniform(0.088, 0.115)
    for bottle in bottle_list:
        bottle.hide_render = True


def add_lamp(x, surface):
    """A green dome on a brass rod over the counter."""
    place = (x, LAMP_DEEP, LAMP_HIGH)
    dome = studio.turn_profile(name="dome", profile=[(0.150, 0), (0.146, 0.030), (0.122, 0.080), (0.075, 0.118), (0.030, 0.134), (0.030, 0.160)],
                               material=surface["green"], place=place)
    dome.modifiers.new("thick", "SOLIDIFY").thickness = 0.004
    studio.turn_profile(name="dome-ring", profile=[(0.148, -0.004), (0.154, -0.004), (0.154, 0.006), (0.148, 0.006)], material=surface["brass"], place=place)
    studio.add_rod(name="lamp-rod", start=(x, LAMP_DEEP, LAMP_HIGH + 0.15), end=(x, LAMP_DEEP, 3.2), radius=0.007, material=surface["brass"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.040, location=(x, LAMP_DEEP, LAMP_HIGH + 0.018))
    bpy.context.object.data.materials.append(surface["bulb"])
    studio.add_light(kind="AREA", place=(x, LAMP_DEEP, LAMP_HIGH - 0.03), watts=9, colour=(1.0, 0.72, 0.42), size=0.20, towards=(x, LAMP_DEEP, 0))


def add_cap(place, turn, surface):
    """A soft leather cap with a stiff peak, as bikers and soldiers wear it: the front of the crown stands up, the back falls."""
    count = 128
    profile = [(0.088, 0.004), (0.093, 0.0), (0.094, 0.036), (0.099, 0.042), (0.118, 0.060), (0.129, 0.076), (0.128, 0.086), (0.112, 0.094), (0.070, 0.0985), (0.030, 0.100), (0.0005, 0.1002)]
    point_list, face_list = [], []
    for radius, height in profile:
        for step in range(count):
            angle = 2 * math.pi * step / count
            x, y = radius * math.cos(angle), radius * 1.10 * math.sin(angle)
            lift = max(0.0, (height - 0.040) / 0.055)
            crease = 0.0032 * lift * min(1.0, (radius / 0.115) ** 3) * (math.sin(5 * angle + 0.6) + 0.6 * math.sin(11 * angle + 2.0))
            point_list.append((x, y, height + lift * (-0.20 * y - 0.35 * max(0.0, abs(x) - 0.06)) + crease))
    for row in range(len(profile) - 1):
        for step in range(count):
            following = (step + 1) % count
            face_list.append((row * count + step, row * count + following, (row + 1) * count + following, (row + 1) * count + step))
    mesh = bpy.data.meshes.new("cap")
    mesh.from_pydata(point_list, [], face_list)
    mesh.materials.append(surface["leather"])
    mesh.shade_smooth()
    crown = bpy.data.objects.new("cap", mesh)
    bpy.context.collection.objects.link(crown)
    crown.modifiers.new("soft", "SUBSURF").render_levels = 2

    rows, columns = 9, 48
    peak_points = []
    for row in range(rows):
        for column in range(columns):
            across = -1 + 2 * column / (columns - 1)
            angle = math.radians(-90 + 68 * across)
            out = row / (rows - 1) * 0.058 * math.sqrt(max(0.0, 1 - across ** 2 * 0.98))
            peak_points.append(((0.093 + out) * math.cos(angle), (0.102 + out) * math.sin(angle), 0.010 - 4.2 * out ** 2 - 0.10 * out + 0.004 * across ** 2))
    peak_faces = [(row * columns + column, row * columns + column + 1, (row + 1) * columns + column + 1, (row + 1) * columns + column)
                  for row in range(rows - 1) for column in range(columns - 1)]
    peak_mesh = bpy.data.meshes.new("peak")
    peak_mesh.from_pydata(peak_points, [], peak_faces)
    peak_mesh.materials.append(studio.make_plain(name="peak", colour=(0.012, 0.012, 0.013), rough=0.24))
    peak_mesh.shade_smooth()
    peak = bpy.data.objects.new("peak", peak_mesh)
    bpy.context.collection.objects.link(peak)
    peak.modifiers.new("thick", "SOLIDIFY").thickness = 0.003

    strap_line = [(0.097 * math.cos(math.radians(angle)), 0.106 * math.sin(math.radians(angle)), 0.017) for angle in range(-158, -21, 8)]
    strap = studio.add_curve(name="strap", point_list=strap_line, radius=0.0036, material=surface["leather"])
    button_list = []
    for angle in (-158, -22):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(0.097 * math.cos(math.radians(angle)), 0.106 * math.sin(math.radians(angle)), 0.017))
        bpy.context.object.data.materials.append(surface["gold"])
        button_list.append(bpy.context.object)

    return studio.hold_together(name="cap-holder", part_list=[crown, peak, strap, *button_list], place=place, turn=turn)


def add_sunglasses(place, turn, surface):
    """Pilot's sunglasses with thin golden wire, open, standing on their lenses and the ends of their arms."""
    part_list = []
    for side in (-1, 1):
        outline = []
        for step in range(64):
            angle = 2 * math.pi * step / 64
            flat = 0.62 if math.sin(angle) > 0 else 1.0                                   # nearly straight along the brow, a drop below
            z = 0.0250 * math.copysign(abs(math.sin(angle)) ** flat, math.sin(angle))
            low_share = max(0.0, -z / 0.0250)
            x = 0.0300 * math.copysign(abs(math.cos(angle)) ** 0.85, math.cos(angle)) * (1 - 0.30 * low_share) + 0.0065 * low_share
            outline.append((side * (0.0365 + x), 0.0, z + 0.0255))
        middle = (side * 0.0370, -0.0035, 0.0265)
        mesh = bpy.data.meshes.new("lens")
        inner = [tuple(m + (p - m) * 0.55 - (0.0028 if axis == 1 else 0) for axis, (p, m) in enumerate(zip(point, middle))) for point in outline]
        mesh.from_pydata([*outline, *inner, middle], [],
                         [(step, (step + 1) % 64, 64 + (step + 1) % 64, 64 + step) for step in range(64)] + [(64 + step, 64 + (step + 1) % 64, 128) for step in range(64)])
        mesh.materials.append(surface["lens"])
        mesh.shade_smooth()
        lens = bpy.data.objects.new("lens", mesh)
        bpy.context.collection.objects.link(lens)
        rim = studio.add_curve(name="rim", point_list=outline, radius=0.0011, material=surface["gold"], is_closed=True)
        arm = studio.add_curve(name="arm", radius=0.0012, material=surface["gold"],
                               point_list=[(side * 0.0650, 0, 0.040), (side * 0.0690, 0.004, 0.040), (side * 0.0700, 0.050, 0.036), (side * 0.0690, 0.098, 0.030),
                                           (side * 0.0670, 0.122, 0.018), (side * 0.0660, 0.134, 0.002)])
        part_list += [lens, rim, arm]
    part_list.append(studio.add_curve(name="bridge", point_list=[(-0.0100, 0, 0.034), (0, -0.002, 0.036), (0.0100, 0, 0.034)], radius=0.0011, material=surface["gold"]))
    part_list.append(studio.add_curve(name="bar", point_list=[(-0.0200, 0, 0.0475), (0, -0.002, 0.0490), (0.0200, 0, 0.0475)], radius=0.0011, material=surface["gold"]))

    return studio.hold_together(name="sunglasses", part_list=part_list, place=place, turn=turn)


def add_mat(x, y, surface):
    """A round beer mat; gives back the height of its top."""
    studio.turn_profile(name="mat", profile=[(0, 0.0022), (0.047, 0.0022), (0.0475, 0.0012), (0.0475, 0)], material=surface["mat"], place=(x, y, COUNTER_HIGH))

    return COUNTER_HIGH + 0.0024


def add_wine_glass(place, is_full, surface):
    x, y, z = place
    studio.turn_profile(name="wine-glass", material=surface["glass"], place=(x, y, z),
                        profile=[(0, 0.0), (0.034, 0.0), (0.0345, 0.002), (0.012, 0.007), (0.0042, 0.016), (0.0038, 0.070), (0.007, 0.080), (0.026, 0.096), (0.0365, 0.120),
                                 (0.0375, 0.140), (0.0325, 0.178), (0.0315, 0.179), (0.0308, 0.178), (0.0358, 0.140), (0.0348, 0.121), (0.025, 0.0985), (0, 0.086)])
    if is_full:
        studio.turn_profile(name="wine", profile=[(0, 0.0864), (0.0248, 0.0989), (0.0346, 0.1212), (0.0354, 0.136), (0, 0.136)], material=surface["wine"], place=(x, y, z))


def add_foam_head(place, radius, surface):
    """The top of the foam: a low dome, uneven with bubbles of several sizes."""
    rings, count = 40, 160
    spot_list = [(random.uniform(-1, 1) * radius, random.uniform(-1, 1) * radius, random.uniform(0.0015, 0.0055)) for _ in range(260)]
    point_list = []
    for ring in range(rings + 1):
        out = radius * ring / rings
        for step in range(count):
            angle = 2 * math.pi * step / count
            x, y = out * math.cos(angle), out * math.sin(angle)
            bubble = max((math.sqrt(size ** 2 - (x - left) ** 2 - (y - deep) ** 2) for left, deep, size in spot_list
                          if (x - left) ** 2 + (y - deep) ** 2 < size ** 2), default=0.0)
            point_list.append((x, y, 0.0085 * math.sqrt(max(0.0, 1 - (ring / rings) ** 3)) + 0.45 * bubble * (1 - (ring / rings) ** 6)))
    face_list = [(ring * count + step, ring * count + (step + 1) % count, (ring + 1) * count + (step + 1) % count, (ring + 1) * count + step)
                 for ring in range(rings) for step in range(count)]
    mesh = bpy.data.meshes.new("foam-head")
    mesh.from_pydata(point_list, [], face_list)
    mesh.materials.append(surface["foam"])
    mesh.shade_smooth()
    head = bpy.data.objects.new("foam-head", mesh)
    bpy.context.collection.objects.link(head)
    head.location = place


def add_foam_trace(place, surface):
    """What dries on the inside of an empty beer glass: torn lace under the rim and a little foam at the foot."""
    x, y, z = place
    patch_list = []
    for middle, spread, amount in ((0.118, 0.010, 420), (0.088, 0.008, 200), (0.018, 0.004, 260)):
        for _ in range(amount):
            angle = random.uniform(0, 2 * math.pi)
            if math.sin(3 * angle + 40 * middle) + 0.5 * math.sin(7 * angle) < -0.15:      # torn: whole parts of the ring have run down
                continue
            patch_list.append((angle, random.gauss(middle, spread / 2), random.uniform(0.0004, 0.0017)))
    point_list, face_list = [], []
    for angle, height, size in patch_list:
        height = min(max(height, 0.0135), 0.146)
        radius = 0.0381 + (height - 0.113) * 0.032 if height > 0.113 else 0.0334 + (height - 0.093) * 0.24 if height > 0.093 else 0.0282 + (height - 0.012) * 0.0642
        first = len(point_list)
        for corner in range(8):
            turn = 2 * math.pi * corner / 8
            here = angle + size * math.cos(turn) / radius
            point_list.append((x + (radius - 0.0003) * math.cos(here), y + (radius - 0.0003) * math.sin(here), z + height + size * math.sin(turn)))
        face_list.append(tuple(range(first, first + 8)))
    mesh = bpy.data.meshes.new("foam-trace")
    mesh.from_pydata(point_list, [], face_list)
    mesh.materials.append(surface["foam"])
    bpy.context.collection.objects.link(bpy.data.objects.new("foam-trace", mesh))


def add_beer_glass(place, is_full, surface):
    x, y, z = place
    studio.turn_profile(name="beer-glass", material=surface["glass"], place=(x, y, z),
                        profile=[(0, 0), (0.029, 0), (0.030, 0.002), (0.0355, 0.092), (0.0405, 0.112), (0.0415, 0.150), (0.0405, 0.1515), (0.0393, 0.150), (0.0383, 0.113), (0.0334, 0.093),
                                 (0.0282, 0.012), (0, 0.010)])
    if is_full:
        studio.turn_profile(name="beer", profile=[(0, 0.0102), (0.0280, 0.0122), (0.0332, 0.093), (0.0381, 0.113), (0.0386, 0.128), (0, 0.128)], material=surface["beer"], place=(x, y, z))
        studio.turn_profile(name="foam", profile=[(0, 0.1282), (0.0386, 0.1282), (0.0390, 0.148)], material=surface["foam"], place=(x, y, z))
        add_foam_head(place=(x, y, z + 0.148), radius=0.0390, surface=surface)
    else:
        add_foam_trace(place=(x, y, z), surface=surface)


def set_light(is_there):
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (0.20, 0.16, 0.20, 1), 0.10
    studio.add_light(kind="AREA", place=(MIDDLE - 2.2, -1.2, 2.3), watts=60, colour=(1.0, 0.16, 0.20), size=0.9, towards=(MIDDLE, 0.4, 1.0))
    studio.add_light(kind="AREA", place=(MIDDLE + 2.0, -1.6, 2.2), watts=22, colour=(0.42, 0.55, 1.0), size=1.2, towards=(MIDDLE, 0.4, 1.0))
    studio.add_light(kind="AREA", place=(MIDDLE, SHELF_WALL - 0.24, 2.38), watts=20 if is_there else 7, colour=(1.0, 0.68, 0.36), size=0.5,
                     towards=(MIDDLE, SHELF_WALL - 0.05, 1.0))
    for thing in bpy.data.objects:
        if thing.type == "LIGHT":                          # no light is seen itself; leather and brass still mirror all but the one at the shelves
            thing.visible_camera = thing.visible_transmission = False
            thing.visible_glossy = thing.location.y < SHELF_WALL - 0.5


def draw(picture):
    state = STATE_DICT[picture]
    is_there = state["is_hidden"]
    studio.WIDTH, studio.HEIGHT = 1206, 2144                                    # room for the tool's slow camera
    random.seed(11)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    surface = make_materials()
    build_counter(surface)
    add_bottles()
    for x in LAMP_LIST:
        add_lamp(x=x, surface=surface)
    if state["drinks"]:
        is_full = state["drinks"] == "full"
        add_wine_glass(place=(MIDDLE + 0.205, 0.24, COUNTER_HIGH - 0.0004), is_full=is_full, surface=surface)
        add_beer_glass(place=(MIDDLE - 0.205, 0.24, add_mat(x=MIDDLE - 0.205, y=0.24, surface=surface)), is_full=is_full, surface=surface)
    if is_there:
        add_cap(place=(MIDDLE - 0.01, 0.38, COUNTER_HIGH + 0.006), turn=(0, 0, 14), surface=surface)
        add_sunglasses(place=(MIDDLE + 0.01, 0.045, COUNTER_HIGH + 0.0006), turn=(0, 0, -24), surface=surface)
    set_light(is_there=is_there)
    studio.aim_camera(**CAMERA_DICT[state["camera"]])
    bpy.context.scene.camera.data.dof.aperture_fstop = 1.8                      # the shelves melt into lights and colours
    studio.write_picture(picture)


for picture_name in studio.PICTURE_LIST:
    draw(picture_name)
