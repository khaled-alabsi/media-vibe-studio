"""The night train as solid things: an express steam engine, its tender and its sleeping carriages.

One unit is one metre. The train stands along x and looks to the right, the rails lie at height 0. Every builder hangs its parts on one empty,
so a shot moves a whole vehicle by moving that empty.
"""

import math
import random
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Matrix, Vector

DRIVER_RADIUS = 0.98
BOGIE_RADIUS = 0.46
CARRIAGE_RADIUS = 0.48


def make_material(name, colour, metallic=0.0, roughness=0.5, coat=0.0, glow=None, glow_strength=0.0, grime=0.0, bump=0.0):
    """Return a painted, metal or glowing surface; `grime` mixes in uneven roughness and `bump` a fine unevenness."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    surface = nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value = (*colour, 1)
    surface.inputs["Metallic"].default_value = metallic
    surface.inputs["Roughness"].default_value = roughness
    surface.inputs["Coat Weight"].default_value = coat
    surface.inputs["Coat Roughness"].default_value = 0.08
    if glow:
        surface.inputs["Emission Color"].default_value = (*glow, 1)
        surface.inputs["Emission Strength"].default_value = glow_strength
    if grime:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2.3
        noise.inputs["Detail"].default_value = 9
        spread = nodes.new("ShaderNodeMapRange")
        spread.inputs["To Min"].default_value = max(0.03, roughness - grime)
        spread.inputs["To Max"].default_value = min(1, roughness + grime)
        links.new(noise.outputs["Fac"], spread.inputs["Value"])
        links.new(spread.outputs["Result"], surface.inputs["Roughness"])
    if bump:
        fine = nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 14
        fine.inputs["Detail"].default_value = 6
        raise_node = nodes.new("ShaderNodeBump")
        raise_node.inputs["Strength"].default_value = bump
        raise_node.inputs["Distance"].default_value = 0.02
        links.new(fine.outputs["Fac"], raise_node.inputs["Height"])
        links.new(raise_node.outputs["Normal"], surface.inputs["Normal"])
    return material


def list_materials():
    """Return the train's surfaces by their name."""
    return {
        "green": make_material("engine green", (0.006, 0.045, 0.022), roughness=0.24, coat=0.8, grime=0.1),
        "black": make_material("smokebox black", (0.008, 0.008, 0.009), roughness=0.42, grime=0.18, bump=0.15),
        "steel": make_material("polished steel", (0.55, 0.56, 0.58), metallic=1, roughness=0.22, grime=0.12),
        "iron": make_material("dark iron", (0.05, 0.05, 0.055), metallic=0.9, roughness=0.48, grime=0.2, bump=0.2),
        "brass": make_material("brass", (0.80, 0.50, 0.16), metallic=1, roughness=0.18, grime=0.08),
        "copper": make_material("copper", (0.78, 0.34, 0.17), metallic=1, roughness=0.2, grime=0.08),
        "red": make_material("buffer red", (0.35, 0.012, 0.01), roughness=0.3, coat=0.6, grime=0.1),
        "maroon": make_material("carriage maroon", (0.105, 0.008, 0.012), roughness=0.2, coat=1.0, grime=0.08),
        "cream": make_material("carriage cream", (0.62, 0.48, 0.27), roughness=0.25, coat=0.8, grime=0.08),
        "roof": make_material("carriage roof", (0.045, 0.045, 0.05), roughness=0.55, grime=0.2, bump=0.2),
        "coal": make_material("coal", (0.012, 0.012, 0.013), roughness=0.35, bump=0.8),
        "window": make_material("lit window", (0.9, 0.6, 0.3), roughness=0.4, glow=(1.0, 0.52, 0.17), glow_strength=5.0),
        "lamp": make_material("lamp", (1, 0.9, 0.7), glow=(1.0, 0.80, 0.50), glow_strength=60),
        "fire": make_material("fire light", (1, 0.4, 0.1), glow=(1.0, 0.27, 0.05), glow_strength=14),
    }


# the parts of each vehicle, gathered until `close_vehicle` makes them one mesh for each surface
part_store = {}
wheel_store = {}


@contextmanager
def open_mesh(parent, material):
    """Give an empty mesh to build one part in, then add its corners and faces to the vehicle's list of that surface.

    Blender walks through the whole mesh at each step, so one growing mesh for a whole town takes minutes.
    """
    mesh = bmesh.new()
    yield mesh
    corner_list, face_list = part_store.setdefault(parent.name, {}).setdefault(material.name, ([], []))
    first = len(corner_list)
    mesh.verts.index_update()
    corner_list.extend(tuple(corner.co) for corner in mesh.verts)
    face_list.extend(tuple(corner.index + first for corner in face.verts) for face in mesh.faces)
    mesh.free()


def close_vehicle(vehicle):
    """Turn the gathered parts of a vehicle into things that hang on it; returns their meshes."""
    mesh_list = []
    for material_name, (corner_list, face_list) in part_store.pop(vehicle.name, {}).items():
        mesh = bpy.data.meshes.new(f"{vehicle.name} {material_name}")
        mesh.from_pydata(corner_list, [], face_list)
        mesh.materials.append(bpy.data.materials[material_name])
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=math.radians(38))
        hang_mesh(mesh, vehicle)
        mesh_list.append(mesh)
    return mesh_list


def hang_mesh(mesh, vehicle):
    thing = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(thing)
    thing.parent = vehicle


def make_child(parent, name):
    child = make_vehicle(name)
    child.parent = parent
    return child


def add_box(parent, material, low, high, bevel=0.015):
    middle = Vector([(one + other) / 2 for one, other in zip(low, high)])
    size = [abs(other - one) for one, other in zip(low, high)]
    with open_mesh(parent, material) as mesh:
        bmesh.ops.create_cube(mesh, size=1, matrix=Matrix.Translation(middle) @ Matrix.Diagonal((*size, 1)))
        if bevel:
            bmesh.ops.bevel(mesh, geom=list(mesh.edges), offset=min(bevel, min(size) * 0.45), segments=2, profile=0.6, affect="EDGES")


def add_tube(parent, material, start, end, radius, end_radius=None, sides=64, bevel=0.0):
    """Add a round bar or a cone between two points."""
    begin, stop = Vector(start), Vector(end)
    way = stop - begin
    place = Matrix.Translation((begin + stop) / 2) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4()
    with open_mesh(parent, material) as mesh:
        bmesh.ops.create_cone(mesh, cap_ends=True, segments=sides, radius1=radius, radius2=radius if end_radius is None else end_radius, depth=way.length, matrix=place)
        if bevel:
            rim_list = [edge for edge in mesh.edges if any(len(face.verts) > 4 for face in edge.link_faces)]
            bmesh.ops.bevel(mesh, geom=rim_list, offset=bevel, segments=2, profile=0.6, affect="EDGES")


def add_turned(parent, material, start, end, outline, sides=96, steps=10):
    """Add one smooth round body between two points; the outline names its half width at each share of the way."""
    begin, stop = Vector(start), Vector(end)
    way = stop - begin
    turn = way.to_track_quat("Z", "Y")
    point_list = [outline[0], *outline, outline[-1]]
    row_list = []
    with open_mesh(parent, material) as mesh:
        for number in range(1, len(point_list) - 2):
            before, one, other, after = (Vector(point) for point in point_list[number - 1:number + 3])
            is_last = number == len(point_list) - 3
            for step in range(steps + is_last):
                share = step / steps
                # a curve that runs through every point of the outline without a corner
                along, wide = 0.5 * (2 * one + (other - before) * share + (2 * before - 5 * one + 4 * other - after) * share ** 2
                                     + (3 * one - before - 3 * other + after) * share ** 3)
                row = []
                for side in range(sides):
                    angle = side / sides * math.tau
                    row.append(mesh.verts.new(begin + way * along + turn @ Vector((math.cos(angle) * wide, math.sin(angle) * wide, 0))))
                row_list.append(row)
        for row, next_row in zip(row_list, row_list[1:]):
            for side in range(sides):
                next_side = (side + 1) % sides
                mesh.faces.new((row[side], row[next_side], next_row[next_side], next_row[side]))


def add_ring(parent, material, centre, radius, thickness, axis="X", sides=72):
    around, row_list = 12, []
    with open_mesh(parent, material) as mesh:
        for step in range(sides):
            angle = step / sides * math.tau
            row = []
            for number in range(around):
                bend = number / around * math.tau
                away, along = radius + math.cos(bend) * thickness, math.sin(bend) * thickness
                one, other = math.cos(angle) * away, math.sin(angle) * away
                place = {"X": (along, one, other), "Y": (other, along, one), "Z": (one, other, along)}[axis]
                row.append(mesh.verts.new(Vector(centre) + Vector(place)))
            row_list.append(row)
        for step in range(sides):
            for number in range(around):
                next_row, next_number = row_list[(step + 1) % sides], (number + 1) % around
                mesh.faces.new((row_list[step][number], next_row[number], next_row[next_number], row_list[step][next_number]))


def add_ball(parent, material, centre, size):
    size = size if isinstance(size, (tuple, list)) else (size, size, size)
    small = max(size) < 0.06
    with open_mesh(parent, material) as mesh:
        bmesh.ops.create_uvsphere(mesh, u_segments=12 if small else 40, v_segments=8 if small else 20, radius=1,
                                  matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*size, 1)))


def add_arch(parent, material, axis, centre, radii, low, high, thickness=0.06, angles=(0, 180), steps=48):
    """Add a bent sheet along x or y, such as a roof or a wheel's guard: a part of an oval of the given two radii, seen along the axis."""
    ring_list = []
    with open_mesh(parent, material) as mesh:
        for step in range(steps + 1):
            angle = math.radians(angles[0] + (angles[1] - angles[0]) * step / steps)
            ring = []
            for along, less in ((low, 0), (high, 0), (high, thickness), (low, thickness)):
                across, up = math.cos(angle) * (radii[0] - less), math.sin(angle) * (radii[1] - less)
                place = (along, centre[0] + across, centre[1] + up) if axis == "X" else (centre[0] + across, along, centre[1] + up)
                ring.append(mesh.verts.new(place))
            ring_list.append(ring)
        for one, other in zip(ring_list, ring_list[1:]):
            for number in range(4):
                after = (number + 1) % 4
                mesh.faces.new((one[number], one[after], other[after], other[number]))
        mesh.faces.new(ring_list[0])
        mesh.faces.new(ring_list[-1])
        bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))


def add_lump(parent, material, centre, size, chance):
    """Add one uneven piece of coal."""
    turn = Matrix.Rotation(chance.uniform(0, 6), 4, "X") @ Matrix.Rotation(chance.uniform(0, 6), 4, "Z")
    with open_mesh(parent, material) as mesh:
        bmesh.ops.create_icosphere(mesh, subdivisions=1, radius=size, matrix=Matrix.Translation(centre) @ turn)
        for corner in mesh.verts:
            corner.co += Vector([chance.uniform(-0.22, 0.22) * size for _ in range(3)])


def add_wheel(parent, surfaces, x, y, radius, spokes, colour, weight=False):
    """Add one spoked wheel that turns about its own middle; returns the empty that turns it."""
    turner = make_child(parent, "wheel")
    turner.location = (x, y, radius)
    outside = -1 if y < 0 else 1
    kind = (radius, spokes, colour.name, outside, weight)
    if kind in wheel_store:
        for mesh in wheel_store[kind]:
            hang_mesh(mesh, turner)
        return turner
    add_ring(turner, surfaces["steel"], (0, 0, 0), radius - 0.035, 0.045, "Y")
    add_ring(turner, colour, (0, 0, 0), radius - 0.105, 0.05, "Y")
    add_tube(turner, surfaces["steel"], (0, -outside * 0.09, 0), (0, -outside * 0.02, 0), radius + 0.03)
    add_tube(turner, colour, (0, -0.07, 0), (0, 0.07, 0), radius * 0.2, bevel=0.01)
    add_tube(turner, surfaces["steel"], (0, 0, 0), (0, outside * 0.11, 0), radius * 0.09)
    for number in range(spokes):
        angle = number / spokes * math.tau
        add_tube(turner, colour, (math.cos(angle) * radius * 0.17, 0, math.sin(angle) * radius * 0.17),
                 (math.cos(angle) * (radius - 0.1), 0, math.sin(angle) * (radius - 0.1)), 0.034, 0.024, sides=12)
    if weight:
        for step in range(9):
            angle = math.pi * (0.8 + step * 0.05) + math.pi / 2
            add_box(turner, colour, (math.cos(angle) * radius * 0.72 - 0.09, -0.04, math.sin(angle) * radius * 0.72 - 0.09),
                    (math.cos(angle) * radius * 0.72 + 0.09, 0.04, math.sin(angle) * radius * 0.72 + 0.09))
    wheel_store[kind] = close_vehicle(turner)
    return turner


def make_vehicle(name):
    vehicle = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(vehicle)
    return vehicle


def turn_wheels(wheel_list, travelled):
    """Turn each wheel as far as the vehicle has rolled."""
    for wheel, radius in wheel_list:
        wheel.rotation_euler = (0, travelled / radius, 0)


def build_engine(surfaces):
    """Return the engine with its tender, its turning wheels and the rods that go with them."""
    engine = make_vehicle("engine")
    wheel_list, driver_list = [], [-2.35, -0.15, 2.05]
    green, black, steel, iron, brass, red = (surfaces[name] for name in ("green", "black", "steel", "iron", "brass", "red"))
    # frame, running board and buffer beam
    add_box(engine, black, (-5.2, -0.62, 0.75), (5.5, 0.62, 1.4))
    for side in (-1, 1):
        add_box(engine, black, (-3.4, side * 1.16 - 0.2, 1.98), (5.2, side * 1.16 + 0.2, 2.04), 0.01)
        add_box(engine, red, (-3.4, side * 1.37 - 0.015, 1.86), (5.2, side * 1.37 + 0.015, 2.05), 0.006)
    add_box(engine, red, (5.42, -1.3, 0.92), (5.56, 1.3, 1.42), 0.02)
    for side in (-0.88, 0.88):
        add_tube(engine, black, (5.5, side, 1.17), (5.95, side, 1.17), 0.12, 0.09)
        add_tube(engine, steel, (5.93, side, 1.17), (6.0, side, 1.17), 0.25, 0.24, bevel=0.015)
    add_tube(engine, iron, (5.56, 0, 1.14), (5.8, 0, 1.08), 0.05)
    add_ring(engine, iron, (5.86, 0, 0.98), 0.12, 0.03, "Y")
    # boiler, its bands, smokebox and door
    add_tube(engine, green, (-2.2, 0, 2.86), (3.35, 0, 2.86), 0.96, 0.88)
    for x in (-2.1, -1.0, 0.1, 1.2, 2.3, 3.3):
        add_ring(engine, brass, (x, 0, 2.86), 0.96 - (x + 2.2) / 5.55 * 0.08 + 0.004, 0.018)
    add_tube(engine, black, (3.35, 0, 2.86), (5.0, 0, 2.86), 0.93)
    add_ring(engine, black, (5.0, 0, 2.86), 0.9, 0.05)
    add_ball(engine, black, (4.99, 0, 2.86), (0.17, 0.74, 0.74))
    add_ring(engine, steel, (5.03, 0, 2.86), 0.75, 0.022)
    add_tube(engine, steel, (5.12, 0, 2.86), (5.26, 0, 2.86), 0.06)
    add_tube(engine, steel, (5.24, 0, 2.86), (5.24, 0.24, 2.98), 0.018, sides=12)
    add_tube(engine, steel, (5.28, 0, 2.86), (5.28, -0.1, 2.6), 0.018, sides=12)
    for height in (2.55, 3.17):
        add_box(engine, steel, (5.03, -0.7, height - 0.03), (5.16, 0.28, height + 0.03), 0.01)
    for step in range(28):
        angle = step / 28 * math.tau
        add_ball(engine, black, (5.03, math.cos(angle) * 0.86, 2.86 + math.sin(angle) * 0.86), 0.022)
    # firebox, chimney, dome, whistle and safety valves
    add_box(engine, green, (-3.75, -0.98, 1.4), (-2.15, 0.98, 3.0), 0.05)
    add_tube(engine, green, (-3.75, 0, 2.86), (-2.15, 0, 2.86), 0.99)
    add_tube(engine, black, (4.2, 0, 3.7), (4.2, 0, 4.18), 0.27, 0.24)
    add_tube(engine, black, (4.2, 0, 3.66), (4.2, 0, 3.86), 0.42, 0.26)
    add_ring(engine, surfaces["copper"], (4.2, 0, 4.2), 0.255, 0.05, "Z")
    add_tube(engine, surfaces["copper"], (4.2, 0, 4.1), (4.2, 0, 4.25), 0.26, 0.29)
    add_tube(engine, black, (4.2, 0, 4.2), (4.2, 0, 4.262), 0.2)
    add_tube(engine, brass, (0.9, 0, 3.6), (0.9, 0, 3.98), 0.36, 0.33)
    add_ball(engine, brass, (0.9, 0, 3.96), (0.33, 0.33, 0.24))
    add_ring(engine, brass, (0.9, 0, 3.78), 0.38, 0.02, "Z")
    add_box(engine, brass, (-2.6, -0.22, 3.7), (-2.1, 0.22, 3.98), 0.06)
    for side in (-0.1, 0.1):
        add_tube(engine, brass, (-2.35, side, 3.95), (-2.35, side, 4.12), 0.045)
    # handrails, pipes and lamps
    for side in (-1, 1):
        add_tube(engine, steel, (-2.1, side * 1.03, 3.2), (4.9, side * 1.0, 3.2), 0.02, sides=16)
        for x in (-1.6, 0.2, 2.0, 3.8):
            add_ball(engine, steel, (x, side * 1.0, 3.2), 0.035)
        add_tube(engine, surfaces["copper"], (-2.1, side * 0.99, 2.5), (3.0, side * 0.95, 2.5), 0.028, sides=16)
        add_tube(engine, steel, (4.5, side * 0.35, 2.2), (4.5, side * 1.05, 1.5), 0.2)
        # the cylinder that pushes the wheels
        add_tube(engine, green, (3.35, side * 1.16, 1.08), (4.6, side * 1.16, 1.08), 0.36, bevel=0.02)
        for x in (3.35, 4.6):
            add_ring(engine, brass, (x, side * 1.16, 1.08), 0.34, 0.025)
        add_tube(engine, steel, (4.6, side * 1.16, 1.08), (4.68, side * 1.16, 1.08), 0.3, bevel=0.02)
        add_box(engine, green, (3.45, side * 1.16 - 0.3, 1.35), (4.5, side * 1.16 + 0.3, 1.9), 0.04)
        add_box(engine, steel, (2.2, side * 1.22 - 0.05, 1.27), (3.35, side * 1.22 + 0.05, 1.33), 0.008)
        add_box(engine, steel, (2.2, side * 1.22 - 0.05, 0.83), (3.35, side * 1.22 + 0.05, 0.89), 0.008)
        add_tube(engine, iron, (5.25, side * 0.88, 2.05), (5.25, side * 0.88, 2.3), 0.07)
        add_box(engine, black, (5.12, side * 0.88 - 0.13, 2.1), (5.36, side * 0.88 + 0.13, 2.42), 0.02)
        add_ring(engine, brass, (5.37, side * 0.88, 2.26), 0.1, 0.018)
        add_ball(engine, surfaces["lamp"], (5.36, side * 0.88, 2.26), (0.03, 0.095, 0.095))
    add_box(engine, black, (4.85, -0.14, 3.76), (5.1, 0.14, 4.08), 0.02)
    add_ring(engine, brass, (5.11, 0, 3.92), 0.11, 0.02)
    add_ball(engine, surfaces["lamp"], (5.1, 0, 3.92), (0.03, 0.105, 0.105))
    # the cab, open at the back, with a window on each side and the fire's light inside
    for side in (-1, 1):
        outer = side * 1.32
        add_box(engine, green, (-5.2, min(outer, outer - side * 0.05), 1.4), (-3.75, max(outer, outer - side * 0.05), 2.85), 0.015)
        for low, high in ((-5.2, -5.02), (-4.5, -4.36), (-3.88, -3.75)):
            add_box(engine, green, (low, min(outer, outer - side * 0.05), 2.8), (high, max(outer, outer - side * 0.05), 3.75), 0.012)
        for low, high in ((2.83, 2.88), (3.55, 3.6)):
            add_box(engine, brass, (-5.2, outer - 0.03, low), (-3.75, outer + 0.03, high), 0.008)
        add_box(engine, brass, (-4.95, outer - 0.035, 2.05), (-4.0, outer + 0.035, 2.4), 0.02)
        add_box(engine, red, (-4.92, outer - 0.042, 2.08), (-4.03, outer + 0.042, 2.37), 0.02)
    add_box(engine, green, (-3.8, -1.32, 1.4), (-3.74, 1.32, 3.75), 0.01)
    add_arch(engine, surfaces["roof"], "X", (0, 3.7), (1.42, 0.5), -5.5, -3.65)
    add_tube(engine, surfaces["fire"], (-3.82, 0, 2.1), (-3.84, 0, 2.1), 0.3)
    glow = bpy.data.lights.new("fire glow", "POINT")
    glow.energy, glow.color, glow.shadow_soft_size = 130, (1, 0.36, 0.1), 0.25
    glow_thing = bpy.data.objects.new("fire glow", glow)
    bpy.context.collection.objects.link(glow_thing)
    glow_thing.parent, glow_thing.location = engine, (-4.5, 0, 2.6)
    # wheels
    for x in driver_list:
        for side in (-0.8, 0.8):
            wheel_list.append((add_wheel(engine, surfaces, x, side, DRIVER_RADIUS, 18, red, weight=True), DRIVER_RADIUS))
        for side in (-1, 1):
            # the guard over the wheel rises above the running board
            low, high = sorted((side * 0.97, side * 1.3))
            add_arch(engine, green, "Y", (x, 2.0), (0.62, 0.24), low, high, 0.2, steps=28)
            add_arch(engine, brass, "Y", (x, 2.0), (0.63, 0.25), *sorted((side * 1.3, side * 1.315)), 0.03, steps=28)
    for x in (3.35, 4.75):
        for side in (-0.76, 0.76):
            wheel_list.append((add_wheel(engine, surfaces, x, side, BOGIE_RADIUS, 10, red), BOGIE_RADIUS))
    # the rods, moved by `move_rods`
    rod_list = []
    for side in (-1, 1):
        y = side * 1.02
        coupling, main, piston = (make_child(engine, name) for name in ("coupling rod", "main rod", "piston"))
        half_length = (driver_list[-1] - driver_list[0]) / 2
        add_box(coupling, steel, (-half_length - 0.12, y - 0.03, -0.055), (half_length + 0.12, y + 0.03, 0.055), 0.012)
        for x in (-half_length, 0, half_length):
            add_tube(coupling, steel, (x, y - 0.05, 0), (x, y + 0.05, 0), 0.12, bevel=0.01)
        add_box(main, steel, (-1.35, side * 1.12 - 0.035, -0.07), (1.35, side * 1.12 + 0.035, 0.07), 0.012)
        add_box(piston, steel, (-0.2, side * 1.2 - 0.09, 0.87), (0.2, side * 1.2 + 0.09, 1.29), 0.02)
        add_tube(piston, steel, (0.2, side * 1.16, 1.08), (1.55, side * 1.16, 1.08), 0.045, sides=24)
        for rod in (coupling, main, piston):
            close_vehicle(rod)
        rod_list.append((side, coupling, main, piston))

    def move_rods(travelled):
        crank = 0.33
        for side, coupling, main, piston in rod_list:
            angle = -travelled / DRIVER_RADIUS + (math.pi / 2 if side > 0 else 0)
            pin = (math.cos(angle) * crank, math.sin(angle) * crank)
            coupling.location.x = (driver_list[0] + driver_list[-1]) / 2 + pin[0]
            coupling.location.z = DRIVER_RADIUS + pin[1]
            pin_x, pin_z = driver_list[1] + pin[0], DRIVER_RADIUS + pin[1]
            head_x = pin_x + math.sqrt(2.62 ** 2 - (1.08 - pin_z) ** 2)
            piston.location.x = head_x
            main.location.x, main.location.z = (pin_x + head_x) / 2, (pin_z + 1.08) / 2
            main.rotation_euler = (0, -math.atan2(1.08 - pin_z, head_x - pin_x), 0)

    # the tender with its coal
    add_box(engine, black, (-12.2, -1.1, 0.85), (-5.75, 1.1, 1.35), 0.02)
    add_box(engine, green, (-12.1, -1.34, 1.35), (-5.8, 1.34, 3.0), 0.06)
    for side in (-1, 1):
        for height in (1.52, 2.82):
            add_box(engine, brass, (-11.95, side * 1.345 - 0.008, height), (-5.95, side * 1.345 + 0.008, height + 0.03), 0.004)
        for x in (-11.95, -5.98):
            add_box(engine, brass, (x, side * 1.345 - 0.008, 1.52), (x + 0.03, side * 1.345 + 0.008, 2.85), 0.004)
        for x in (-10.9, -8.95, -7.0):
            wheel_list.append((add_wheel(engine, surfaces, x, side * 0.8, 0.6, 12, red), 0.6))
            add_box(engine, black, (x - 0.22, side * 1.16 - 0.08, 0.4), (x + 0.22, side * 1.16 + 0.08, 0.85), 0.03)
    lump_random = random.Random(4)
    for _ in range(150):
        x, y = lump_random.uniform(-10.6, -6.1), lump_random.uniform(-1.05, 1.05)
        add_lump(engine, surfaces["coal"], (x, y, 2.98 + 0.42 * (1 - abs(y) / 1.2) + lump_random.uniform(-0.08, 0.08)), lump_random.uniform(0.1, 0.24), lump_random)
    # the light the lamps throw ahead
    ahead = bpy.data.lights.new("head light", "SPOT")
    ahead.energy, ahead.color, ahead.spot_size, ahead.spot_blend, ahead.shadow_soft_size = 9000, (1, 0.82, 0.55), math.radians(34), 0.8, 0.12
    ahead_thing = bpy.data.objects.new("head light", ahead)
    bpy.context.collection.objects.link(ahead_thing)
    ahead_thing.parent, ahead_thing.location, ahead_thing.rotation_euler = engine, (5.5, 0, 3.2), (0, -math.radians(84), 0)
    close_vehicle(engine)
    return engine, wheel_list, move_rods


def build_carriage(surfaces, seed=1):
    """Return one sleeping carriage, 17 metres long, its middle at 0."""
    carriage = make_vehicle("carriage")
    wheel_list = []
    maroon, cream, brass, black = (surfaces[name] for name in ("maroon", "cream", "brass", "black"))
    half, side_y = 8.5, 1.42
    add_box(carriage, black, (-half, -1.2, 0.8), (half, 1.2, 1.12), 0.02)
    light_random = random.Random(seed)
    window_list = [-7.05 + number * 1.41 for number in range(11)]
    for side in (-1, 1):
        inner, outer = sorted((side * side_y, side * (side_y - 0.08)))
        add_box(carriage, maroon, (-half, inner, 1.1), (half, outer, 2.1), 0.02)
        add_box(carriage, cream, (-half, inner, 3.08), (half, outer, 3.45), 0.02)
        edges = [-half] + [value for x in window_list for value in (x - 0.5, x + 0.5)] + [half]
        for low, high in zip(edges[::2], edges[1::2]):
            add_box(carriage, cream, (low, inner, 2.05), (high, outer, 3.12), 0.02)
        for height in (1.18, 2.02, 3.14, 3.4):
            add_box(carriage, brass, (-half + 0.05, side * (side_y + 0.004) - 0.01, height), (half - 0.05, side * (side_y + 0.004) + 0.01, height + 0.025), 0.004)
        for x in window_list:
            for low, high in (((x - 0.5, 2.1), (x + 0.5, 2.14)), ((x - 0.5, 3.04), (x + 0.5, 3.08)), ((x - 0.5, 2.1), (x - 0.46, 3.08)), ((x + 0.46, 2.1), (x + 0.5, 3.08))):
                add_box(carriage, brass, (low[0], side * (side_y + 0.005) - 0.02, low[1]), (high[0], side * (side_y + 0.005) + 0.02, high[1]), 0.008)
            strength = light_random.choice((4.2, 5.0, 5.6, 3.4, 1.2))
            pane = make_material(f"lit window {strength}", (0.9, 0.6, 0.3), roughness=0.4, glow=(1.0, 0.50, 0.16), glow_strength=strength)
            add_box(carriage, pane, (x - 0.5, side * (side_y - 0.14) - 0.01, 2.08), (x + 0.5, side * (side_y - 0.14) + 0.01, 3.1), 0)
            for edge in (-1, 1):
                drawn = light_random.uniform(0.1, 0.22)
                add_box(carriage, surfaces["red"], (min(x + edge * 0.5, x + edge * (0.5 - drawn)), side * (side_y - 0.1) - 0.012, 2.1),
                        (max(x + edge * 0.5, x + edge * (0.5 - drawn)), side * (side_y - 0.1) + 0.012, 3.1), 0.01)
    add_arch(carriage, surfaces["roof"], "X", (0, 3.42), (1.52, 0.6), -half, half)
    for edge in (-half, half - 0.05):
        add_arch(carriage, surfaces["roof"], "X", (0, 3.42), (1.5, 0.58), edge, edge + 0.05, 0.57)
    add_box(carriage, maroon, (-half, -side_y, 1.1), (-half + 0.08, side_y, 3.45), 0.02)
    add_box(carriage, maroon, (half - 0.08, -side_y, 1.1), (half, side_y, 3.45), 0.02)
    add_box(carriage, black, (-half - 0.6, -0.6, 1.1), (-half, 0.6, 3.2), 0.03)
    for x in (-6, -3, 0, 3, 6):
        add_tube(carriage, surfaces["iron"], (x, 0, 3.98), (x, 0, 4.12), 0.14, 0.16)
    for middle in (-6.2, 6.2):
        for side in (-1, 1):
            add_box(carriage, black, (middle - 1.5, side * 1.05 - 0.06, 0.42), (middle + 1.5, side * 1.05 + 0.06, 0.78), 0.04)
            for x in (middle - 1.05, middle + 1.05):
                wheel_list.append((add_wheel(carriage, surfaces, x, side * 0.78, CARRIAGE_RADIUS, 10, surfaces["iron"]), CARRIAGE_RADIUS))
                add_box(carriage, surfaces["iron"], (x - 0.16, side * 1.12 - 0.08, 0.34), (x + 0.16, side * 1.12 + 0.08, 0.62), 0.03)
    close_vehicle(carriage)
    return carriage, wheel_list
