"""The things that stand in the windows of the opening's carriage, one for each role, and the carriage side around them."""

import math

import bpy
import train_parts as parts

STEP = 2.1                 # from the middle of one window to the next
WINDOW = (0.80, 1.86, 3.86)  # half its width, its lower and its upper edge
SIDE_Y = -1.42             # the outer face of the carriage


def list_role_materials():
    make = parts.make_material
    return {
        "gold": make("gold", (0.95, 0.60, 0.16), metallic=1, roughness=0.16, grime=0.07),
        "silver": make("silver", (0.80, 0.81, 0.84), metallic=1, roughness=0.12, grime=0.05),
        "blade": make("blade", (0.34, 0.41, 0.52), metallic=1, roughness=0.16),    # bluish, since the warm lamp turns a grey blade to wood
        "leather": make("leather", (0.035, 0.014, 0.008), roughness=0.5, bump=0.7),
        "velvet": make("velvet", (0.20, 0.006, 0.014), roughness=0.85, bump=0.4),
        "wax": make("wax", (0.85, 0.74, 0.55), roughness=0.45, glow=(1.0, 0.5, 0.18), glow_strength=0.12),
        "flame": make("flame", (1, 0.7, 0.3), glow=(1.0, 0.55, 0.16), glow_strength=40),
        "flame edge": make("flame edge", (1, 0.4, 0.08), glow=(1.0, 0.36, 0.0), glow_strength=1.1),
        "flame heart": make("flame heart", (1, 0.7, 0.3), glow=(1.0, 0.72, 0.10), glow_strength=2.2),
        "ruby": make("ruby", (0.4, 0.0, 0.012), roughness=0.05, coat=1.0),
        "wood": make("dark wood", (0.075, 0.028, 0.012), roughness=0.28, coat=0.7, grime=0.1, bump=0.15),
        "floor": make("compartment wood", (0.075, 0.028, 0.012), roughness=0.28, coat=0.7, grime=0.1, bump=0.15),
        "planet": make("planet", (0.72, 0.42, 0.20), roughness=0.55, bump=0.5),
        "paper": make("wall cloth", (0.42, 0.20, 0.075), roughness=0.8, bump=0.25),
        "seat": make("seat", (0.02, 0.02, 0.022), roughness=0.45, bump=0.4),
    }


def add_scales(stand, stuff, x, y, z):
    gold = stuff["gold"]
    parts.add_tube(stand, stuff["wood"], (x, y, z), (x, y, z + 0.07), 0.24, 0.21, bevel=0.012)
    parts.add_tube(stand, gold, (x, y, z + 0.07), (x, y, z + 0.13), 0.13, 0.05, bevel=0.01)
    parts.add_tube(stand, gold, (x, y, z + 0.1), (x, y, z + 1.2), 0.026, 0.018)
    for height in (0.4, 0.8):
        parts.add_ball(stand, gold, (x, y, z + height), (0.045, 0.045, 0.03))
    parts.add_ball(stand, gold, (x, y, z + 1.27), 0.062)
    parts.add_tube(stand, gold, (x - 0.52, y, z + 1.05), (x, y, z + 1.17), 0.012, 0.024)
    parts.add_tube(stand, gold, (x + 0.52, y, z + 1.29), (x, y, z + 1.17), 0.012, 0.024)
    for side, top in ((-1, 1.05), (1, 1.29)):
        middle_x, low = x + side * 0.52, z + top - 0.66
        for number in range(3):
            angle = number / 3 * math.tau + 0.5
            parts.add_tube(stand, gold, (middle_x, y, z + top), (middle_x + math.cos(angle) * 0.2, y + math.sin(angle) * 0.2, low), 0.0045, sides=8)
        parts.add_ring(stand, gold, (middle_x, y, low), 0.205, 0.01, "Z")
        parts.add_tube(stand, gold, (middle_x, y, low - 0.075), (middle_x, y, low), 0.08, 0.205)


def add_crown(stand, stuff, x, y, z):
    gold = stuff["gold"]
    parts.add_tube(stand, stuff["velvet"], (x, y, z), (x, y, z + 0.16), 0.5, 0.44, bevel=0.05)
    low = z + 0.2
    parts.add_ball(stand, stuff["velvet"], (x, y, low + 0.2), (0.35, 0.35, 0.34))
    for height in (0.02, 0.17):
        parts.add_ring(stand, gold, (x, y, low + height), 0.40, 0.024, "Z")
    parts.add_tube(stand, gold, (x, y, low + 0.02), (x, y, low + 0.17), 0.402, 0.41)
    # the eight points: one sheet of gold round the band whose upper edge rises to a tip and falls again
    steps = 192
    with parts.open_mesh(stand, gold) as mesh:
        row_list = []
        for step in range(steps):
            angle = step / steps * math.tau
            near = abs(((angle - math.pi / 8) / (math.tau / 8) + 0.5) % 1 - 0.5) * 2
            rise = 0.05 + 0.42 * (1 - near) ** 1.25
            foot, top = 0.408, 0.408 + 0.062 * rise / 0.47
            row_list.append([mesh.verts.new((x + math.cos(angle) * wide, y + math.sin(angle) * wide, low + height))
                             for wide, height in ((foot, 0.15), (top, 0.15 + rise), (top - 0.018, 0.15 + rise), (foot - 0.018, 0.15))])
        for step in range(steps):
            one, other = row_list[step], row_list[(step + 1) % steps]
            for corner in range(4):
                after = (corner + 1) % 4
                mesh.faces.new((one[corner], other[corner], other[after], one[after]))
    for number in range(8):
        angle = number / 8 * math.tau + math.pi / 8
        across, deep = math.cos(angle), math.sin(angle)
        tip = (x + across * 0.47, y + deep * 0.47, low + 0.62)
        parts.add_ball(stand, stuff["silver"], (tip[0], tip[1], tip[2] + 0.03), 0.045)
        parts.add_ball(stand, stuff["ruby"], (x + across * 0.42, y + deep * 0.42, low + 0.095), (0.04, 0.04, 0.05))


def add_dagger(stand, stuff, x, y, z):
    lean = math.radians(20)
    way = (math.sin(lean), math.cos(lean))
    spot = lambda along, across=0.0: (x - 0.2 + way[0] * along + way[1] * across, y, z + 0.06 + way[1] * along - way[0] * across)  # noqa: E731
    parts.add_box(stand, stuff["wood"], (x - 0.45, y - 0.2, z), (x + 0.45, y + 0.2, z + 0.06), 0.015)
    parts.add_tube(stand, stuff["wood"], (x + 0.06, y + 0.12, z + 0.04), (x + 0.06, y + 0.05, z + 0.72), 0.03, 0.022)
    parts.add_tube(stand, stuff["blade"], spot(0), spot(0.18), 0.002, 0.062, sides=4)
    parts.add_tube(stand, stuff["blade"], spot(0.18), spot(0.86), 0.062, 0.078, sides=4)
    parts.add_tube(stand, stuff["gold"], spot(0.88, -0.24), spot(0.88, 0.24), 0.03, bevel=0.01)
    for end in (-0.25, 0.25):
        parts.add_ball(stand, stuff["gold"], spot(0.88, end), 0.046)
    parts.add_tube(stand, stuff["leather"], spot(0.9), spot(1.22), 0.04, 0.036)
    for step in range(9):
        parts.add_tube(stand, stuff["gold"], spot(0.93 + step * 0.032), spot(0.937 + step * 0.032), 0.044)
    parts.add_ball(stand, stuff["gold"], spot(1.27), 0.068)
    parts.add_ball(stand, stuff["ruby"], (spot(1.27)[0], y - 0.052, spot(1.27)[2]), 0.032)


def add_candle(stand, stuff, x, y, z):
    gold = stuff["gold"]
    parts.add_tube(stand, gold, (x, y, z), (x, y, z + 0.03), 0.3, 0.38, bevel=0.008)
    parts.add_ring(stand, gold, (x, y, z + 0.04), 0.38, 0.018, "Z")
    parts.add_tube(stand, gold, (x, y, z + 0.03), (x, y, z + 0.2), 0.14, 0.12, bevel=0.015)
    parts.add_ring(stand, gold, (x + 0.47, y, z + 0.1), 0.1, 0.018, "Y")
    parts.add_tube(stand, stuff["wax"], (x, y, z + 0.14), (x, y, z + 0.86), 0.095, 0.085, bevel=0.015)
    for angle, long in ((4.2, 0.2), (4.9, 0.34), (5.6, 0.14)):
        across, deep = math.cos(angle) * 0.088, math.sin(angle) * 0.088
        parts.add_tube(stand, stuff["wax"], (x + across, y + deep, z + 0.86), (x + across, y + deep, z + 0.86 - long), 0.014, 0.02, sides=16)
        parts.add_ball(stand, stuff["wax"], (x + across, y + deep, z + 0.86 - long), 0.023)
    parts.add_tube(stand, stuff["leather"], (x, y, z + 0.86), (x, y, z + 0.92), 0.006, sides=8)
    # an orange flame with a yellow heart before it: one flame in the brightest colour is a white hole in the picture
    parts.add_turned(stand, stuff["flame edge"], (x, y, z + 0.89), (x + 0.02, y, z + 1.2), [(0.0, 0.006), (0.12, 0.034), (0.3, 0.05), (0.5, 0.042), (0.75, 0.02), (1.0, 0.001)])
    parts.add_turned(stand, stuff["flame heart"], (x, y - 0.034, z + 0.9), (x + 0.008, y - 0.034, z + 1.07), [(0.0, 0.004), (0.2, 0.024), (0.45, 0.03), (0.75, 0.016), (1.0, 0.001)])


def add_wheelchair(stand, stuff, x, y, z):
    silver, seat = stuff["silver"], stuff["seat"]
    for side in (-0.22, 0.22):
        depth = y + side
        wheel = y + side * 1.36                     # the big wheel turns outside the frame, so no bar cuts through its tyre
        for radius, thick, material in ((0.345, 0.02, seat), (0.315, 0.01, silver)):
            parts.add_ring(stand, material, (x - 0.1, wheel, z + 0.36), radius, thick, "Y")
        parts.add_ring(stand, silver, (x - 0.1, wheel + (0.035 if side > 0 else -0.035), z + 0.36), 0.285, 0.008, "Y")
        for number in range(20):
            angle = number / 20 * math.tau
            parts.add_tube(stand, silver, (x - 0.1, wheel, z + 0.36), (x - 0.1 + math.cos(angle) * 0.32, wheel, z + 0.36 + math.sin(angle) * 0.32), 0.0035, sides=6)
        parts.add_tube(stand, silver, (x - 0.1, wheel + side * 0.12, z + 0.36), (x - 0.1, depth, z + 0.36), 0.035)
        parts.add_ring(stand, seat, (x + 0.42, depth, z + 0.1), 0.085, 0.02, "Y", sides=32)
        parts.add_tube(stand, silver, (x + 0.42, depth, z + 0.1), (x + 0.4, depth, z + 0.3), 0.014)
        bar_list = [((-0.2, 0.42), (-0.32, 1.12)), ((-0.32, 1.12), (-0.47, 1.14)), ((-0.24, 0.52), (0.36, 0.52)), ((0.36, 0.52), (0.5, 0.12)), ((0.5, 0.12), (0.66, 0.1)),
                    ((-0.27, 0.76), (0.24, 0.76)), ((0.24, 0.76), (0.28, 0.52)), ((-0.1, 0.36), (0.42, 0.3)), ((-0.2, 0.42), (-0.1, 0.36))]
        for (one_x, one_z), (other_x, other_z) in bar_list:
            parts.add_tube(stand, silver, (x + one_x, depth, z + one_z), (x + other_x, depth, z + other_z), 0.017, sides=20)
            parts.add_ball(stand, silver, (x + other_x, depth, z + other_z), 0.018)
        parts.add_box(stand, seat, (x - 0.24, depth - 0.03, z + 0.77), (x + 0.2, depth + 0.03, z + 0.81), 0.015)
        parts.add_tube(stand, seat, (x - 0.35, depth, z + 1.123), (x - 0.5, depth, z + 1.145), 0.026)
        parts.add_box(stand, seat, (x + 0.48, depth - 0.07, z + 0.08), (x + 0.68, depth + 0.07, z + 0.1), 0.008)
    parts.add_box(stand, seat, (x - 0.24, y - 0.21, z + 0.51), (x + 0.36, y + 0.21, z + 0.58), 0.025)
    parts.add_box(stand, seat, (x - 0.33, y - 0.21, z + 0.6), (x - 0.27, y + 0.21, z + 1.05), 0.025)


def add_rocket(stand, stuff, x, y, z):
    """A silver rocket on a bent brass stand, and a planet with its ring behind it."""
    silver, lean = stuff["silver"], math.radians(32)
    way = (math.sin(lean), math.cos(lean))
    spot = lambda along, across=0.0, deep=0.0: (x - 0.42 + way[0] * along + way[1] * across, y + deep, z + 0.32 + way[1] * along - way[0] * across)  # noqa: E731
    parts.add_tube(stand, stuff["wood"], (x - 0.1, y, z), (x - 0.1, y, z + 0.05), 0.3, 0.27, bevel=0.012)
    parts.add_tube(stand, stuff["gold"], (x - 0.1, y + 0.02, z + 0.04), spot(0.42), 0.014)
    outline = [(0.0, 0.06), (0.08, 0.085), (0.25, 0.122), (0.45, 0.135), (0.65, 0.118), (0.82, 0.078), (0.94, 0.036), (1.02, 0.003)]
    parts.add_turned(stand, silver, spot(0.0), spot(1.0), outline)
    for along in (0.25, 0.66):
        parts.add_tube(stand, stuff["ruby"], spot(along), spot(along + 0.025), 0.128 if along < 0.5 else 0.119)
    parts.add_ring(stand, stuff["gold"], spot(0.55, 0, -0.128), 0.045, 0.012, "Y")
    parts.add_ball(stand, stuff["flame"], spot(0.55, 0, -0.118), (0.038, 0.012, 0.038))
    for number in range(4):
        angle = number / 4 * math.tau + 0.4
        across, deep = math.cos(angle), math.sin(angle)
        # a solid swept blade: its edge as (along the body, away from its middle), drawn once on each side
        edge_list = [(0.36, 0.10), (0.22, 0.165), (0.08, 0.225), (-0.06, 0.262), (-0.19, 0.275), (-0.19, 0.25), (-0.08, 0.20), (0.0, 0.135), (0.05, 0.06)]
        with parts.open_mesh(stand, stuff["ruby"]) as mesh:
            side_list = []
            for thick in (-0.011, 0.011):
                side_list.append([mesh.verts.new(spot(along, across * out - deep * thick, deep * out + across * thick)) for along, out in edge_list])
            mesh.faces.new(side_list[0])
            mesh.faces.new(list(reversed(side_list[1])))
            for corner in range(len(edge_list)):
                following = (corner + 1) % len(edge_list)
                mesh.faces.new((side_list[0][following], side_list[0][corner], side_list[1][corner], side_list[1][following]))
    parts.add_tube(stand, stuff["gold"], spot(0.02), spot(-0.075), 0.042, 0.068)
    planet = (x + 0.49, y + 0.18, z + 1.12)
    parts.add_ball(stand, stuff["planet"], planet, 0.19)
    ring = parts.make_child(stand, "planet ring")
    ring.location, ring.rotation_euler = planet, (math.radians(-20), math.radians(16), 0)    # nearly from its edge: from the front it is a target
    for wide in (0.24, 0.26, 0.28, 0.30):
        parts.add_ring(ring, stuff["gold"], (0, 0, 0), wide, 0.009, "Z", sides=96)
    parts.close_vehicle(ring)
    parts.add_tube(stand, stuff["gold"], (planet[0], planet[1], z), (planet[0], planet[1], planet[2] - 0.17), 0.012)
    parts.add_tube(stand, stuff["wood"], (planet[0], planet[1], z), (planet[0], planet[1], z + 0.04), 0.13, 0.11, bevel=0.01)


# the things a window can hold, by the name `piece.py` draws them under; a video's new role gets a function here
THINGS = {"scales": add_scales, "crown": add_crown, "dagger": add_dagger, "candle": add_candle, "wheelchair": add_wheelchair, "rocket": add_rocket}
THING_Y = SIDE_Y + 0.62                             # a thing stands this far behind the glass
BEHIND_LIST = ["compartment wood", "wall cloth"]    # the names of the surfaces seen behind a thing; all others stand in front of it


def add_curtain(side, stuff, x, edge):
    """Add one heavy curtain in folds, held back by a gold cord at two thirds of its height."""
    corner_list, face_list, folds, rows = [], [], 64, 40
    half, low, high = WINDOW
    for row in range(rows + 1):
        up = row / rows
        height = low - 0.05 + (high - low + 0.15) * up
        waist = math.exp(-((up - 0.36) / 0.16) ** 2)
        wide = 0.50 - 0.30 * waist - 0.10 * (1 - up)
        for fold in range(folds + 1):
            share = fold / folds
            corner_list.append((x + edge * (half + 0.1 - share * wide), SIDE_Y + 0.34 + 0.045 * math.sin(share * 34 + up * 2.0) * (1 - 0.4 * waist), height))
    for row in range(rows):
        for fold in range(folds):
            corner = row * (folds + 1) + fold
            face_list.append((corner, corner + 1, corner + folds + 2, corner + folds + 1))
    mesh = bpy.data.meshes.new("curtain")
    mesh.from_pydata(corner_list, [], face_list)
    mesh.shade_smooth()
    mesh.materials.append(stuff["velvet"])
    parts.hang_mesh(mesh, side)
    parts.add_tube(side, stuff["gold"], (x + edge * (half + 0.1), SIDE_Y + 0.27, low + 0.72), (x + edge * (half - 0.14), SIDE_Y + 0.27, low + 0.64), 0.022)


def list_compartment_lights(x):
    """Return the lights of the compartment whose window stands at x: kind, strength, colour, place and size."""
    _, low, high = WINDOW
    return [("AREA", 26, (1.0, 0.62, 0.30), (x, SIDE_Y + 0.55, high + 0.05), 0.7), ("POINT", 9, (1.0, 0.56, 0.24), (x + 0.45, SIDE_Y + 0.25, low + 1.5), 0.12),
            ("POINT", 7, (1.0, 0.82, 0.6), (x - 0.3, SIDE_Y - 0.5, low + 0.9), 0.35)]


def add_compartment_lights(parent, x):
    for kind, energy, colour, place, size in list_compartment_lights(x):
        light = bpy.data.lights.new("compartment", kind)
        light.energy, light.color = energy, colour
        if kind == "AREA":
            light.size = size
        else:
            light.shadow_soft_size = size
        thing = bpy.data.objects.new("compartment", light)
        bpy.context.collection.objects.link(thing)
        thing.parent, thing.location = parent, place


def build_role_carriage(surfaces, count):
    """Return the carriage of the opening with `count` tall lit windows, empty: window 0 at x = 0, the others behind it."""
    stuff, side = list_role_materials(), parts.make_vehicle("role carriage")
    maroon, brass, cream, black = (surfaces[name] for name in ("maroon", "brass", "cream", "black"))
    half, low, high = WINDOW
    left, right = -(count - 1) * STEP - 4 * STEP, 5 * STEP
    inner = SIDE_Y + 0.09
    # the side: below, above and between the windows, with raised panels and brass lines
    parts.add_box(side, maroon, (left, SIDE_Y, 0.95), (right, inner, low), 0.01)
    parts.add_box(side, maroon, (left, SIDE_Y, high), (right, inner, 4.3), 0.01)
    middle_list = [-number * STEP for number in range(-4, count + 4)]
    for x in middle_list:
        parts.add_box(side, maroon, (x + half, SIDE_Y, low - 0.02), (x + STEP - half, inner, high + 0.02), 0.01)
        gap = STEP - 2 * half
        parts.add_box(side, brass, (x + half + gap / 2 - 0.1, SIDE_Y - 0.012, low + 0.5), (x + half + gap / 2 + 0.1, SIDE_Y + 0.02, high - 0.5), 0.01)
        parts.add_box(side, maroon, (x + half + gap / 2 - 0.085, SIDE_Y - 0.02, low + 0.515), (x + half + gap / 2 + 0.085, SIDE_Y + 0.02, high - 0.515), 0.01)
        parts.add_box(side, brass, (x - 0.86, SIDE_Y - 0.012, 1.12), (x + 0.86, SIDE_Y + 0.02, 1.66), 0.012)
        parts.add_box(side, maroon, (x - 0.845, SIDE_Y - 0.02, 1.135), (x + 0.845, SIDE_Y + 0.02, 1.645), 0.012)
        # the frame with round corners, in brass, and the lip of dark wood inside it
        for thick, out, material in ((0.05, 0.035, brass), (0.03, -0.05, stuff["wood"])):
            for corner_x, corner_z, start in ((half - 0.16, high - 0.16, 0), (-half + 0.16, high - 0.16, 90), (-half + 0.16, low + 0.16, 180), (half - 0.16, low + 0.16, 270)):
                parts.add_arch(side, material, "Y", (x + corner_x, corner_z), (0.16 + thick / 2, 0.16 + thick / 2), SIDE_Y - out, SIDE_Y + 0.05, thick, angles=(start, start + 90), steps=14)
                parts.add_arch(side, maroon, "Y", (x + corner_x, corner_z), (0.236, 0.236), SIDE_Y + 0.001, inner, 0.075, angles=(start, start + 90), steps=14)
            for edge in (-1, 1):
                one, other = sorted((x + edge * (half - thick / 2), x + edge * (half + thick / 2)))
                parts.add_box(side, material, (one, SIDE_Y - out, low + 0.16), (other, SIDE_Y + 0.05, high - 0.16), 0)
                height = low if edge < 0 else high
                parts.add_box(side, material, (x - half + 0.16, SIDE_Y - out, height - thick / 2), (x + half - 0.16, SIDE_Y + 0.05, height + thick / 2), 0)
    for height in (1.0, 1.76, 4.0, 4.2):
        parts.add_tube(side, brass, (left, SIDE_Y - 0.004, height), (right, SIDE_Y - 0.004, height), 0.014, sides=16)
    for number in range(int((right - left) / 0.14)):
        for height in (1.05, 4.1):
            parts.add_ball(side, brass, (left + number * 0.14, SIDE_Y - 0.002, height), 0.011)
    parts.add_box(side, cream, (left, SIDE_Y - 0.006, 4.02), (right, SIDE_Y + 0.02, 4.08), 0)
    parts.add_arch(side, surfaces["roof"], "X", (0, 4.3), (1.56, 0.62), left, right)
    parts.add_tube(side, brass, (left, SIDE_Y - 0.1, 4.31), (right, SIDE_Y - 0.1, 4.31), 0.03)
    parts.add_box(side, black, (left, SIDE_Y + 0.2, 0.62), (right, 1.2, 0.98), 0.02)
    # the compartments: a floor, a cloth wall, curtains and lamps; what stands behind a role's thing has the surfaces of BEHIND_LIST
    parts.add_box(side, stuff["floor"], (left, inner, low - 0.06), (right, 0.3, low), 0)
    parts.add_box(side, stuff["paper"], (left, -0.32, low), (right, -0.28, high + 0.3), 0)
    parts.add_box(side, stuff["floor"], (left, -0.36, low), (right, -0.32, low + 0.35), 0.01)
    parts.add_box(side, stuff["floor"], (left, inner, high + 0.12), (right, 0.3, high + 0.16), 0)
    for x in middle_list:
        parts.add_box(side, stuff["wood"], (x + STEP / 2 - 0.05, inner, low), (x + STEP / 2 + 0.05, 0.2, high + 0.2), 0.01)
        for edge in (-1, 1):
            add_curtain(side, stuff, x, edge)
        add_compartment_lights(side, x)
    wheel_list = []
    for number in range(10):
        x = left + 1.2 + number * STEP
        wheel_list.append((parts.add_wheel(side, surfaces, x, -0.78, 0.5, 12, surfaces["iron"]), 0.5))
        parts.add_box(side, surfaces["iron"], (x - 0.2, -1.16, 0.4), (x + 0.2, -0.98, 0.72), 0.03)
        parts.add_box(side, black, (x - 1.0, -1.1, 0.5), (x + 1.0, -1.0, 0.66), 0.03)
    parts.close_vehicle(side)
    return side, wheel_list
