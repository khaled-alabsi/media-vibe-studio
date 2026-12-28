"""A big old globe: hidden in a closet as a present, then on a table with four name flags in it, rendered with Cycles.

    .venv/bin/python scripts/hidden-globe/fetch_assets.py <models folder>
    .venv/bin/python scripts/hidden-globe/make_globe_map.py <map picture> <models folder>/globe Susy Livy Clara Jean
    blender -b -P scripts/hidden-globe/scene.py -- <models folder> <out folder> <samples> <picture> [<picture> ...]

Pictures: door-000 to door-100 (how far the closet's door has opened, in percent), and flags-000 to flags-400: the hundreds say how many of
the four things have happened (Susy's flag has fallen, Livy's has fallen, Clara's has gone over the sea to Berlin, Jean's has fallen), the
rest how far the next one is. One unit is one centimetre. The surfaces: Poly Haven, CC0. The map: Stieler's Hand-Atlas, 1894.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

ASSETS, OUT, SAMPLES, *PICTURE_LIST = sys.argv[sys.argv.index("--") + 1:]
ASSETS, OUT = Path(ASSETS).resolve(), Path(OUT).resolve()
WIDTH, HEIGHT = 1080, 1920
BALL = 20.0                                                  # the globe's radius
LEAN = math.radians(23.5)                                    # a globe's axis leans by this much, here towards the viewer
MIDDLE_LONGITUDE = -36.0                                     # the middle of the Atlantic looks at the viewer
CONNECTICUT, BERLIN = (41.3, -73.4), (52.5, 13.4)            # latitude and longitude
FLAG_WIDE, FLAG_HIGH = 9.6, 4.16
# Each flag's pole at home: how long it is, how it leans to the side and towards the viewer, and how far it stands from the others.
HOME_DICT = {"susy": (22.5, -0.34, 0.34, -0.8), "livy": (17.6, -0.12, 0.45, 0.3), "clara": (13.0, 0.12, 0.62, 1.1), "jean": (9.4, 0.40, 1.0, 1.9)}
FALL_DICT = {"susy": ((-20.5, -13.0), 12), "livy": ((-4.5, -25.0), -6), "jean": ((13.0, -20.0), 9)}      # where on the table each one ends, and how it is turned
ORDER = ["susy", "livy", "clara", "jean"]


def find_shader(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def make_surface(name, folder, tile, tint=(1, 1, 1)):
    """Give me a material from the three pictures of a surface, one picture every `tile` units, stained with the colour `tint`."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place, scale = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    links.new(place.outputs["Object"], scale.inputs["Vector"])
    for kind in ("Diffuse", "Rough", "nor_gl"):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(ASSETS / folder / f"{kind}.jpg"), check_existing=True)
        node.projection, node.projection_blend = "BOX", 0.2
        links.new(scale.outputs["Vector"], node.inputs["Vector"])
        if kind == "Diffuse":
            stain = nodes.new("ShaderNodeVectorMath")
            stain.operation = "MULTIPLY"
            stain.inputs[1].default_value = tint
            links.new(node.outputs["Color"], stain.inputs[0])
            links.new(stain.outputs["Vector"], shader.inputs["Base Color"])
            continue
        node.image.colorspace_settings.name = "Non-Color"
        if kind == "Rough":
            links.new(node.outputs["Color"], shader.inputs["Roughness"])
        else:
            bump = nodes.new("ShaderNodeNormalMap")
            links.new(node.outputs["Color"], bump.inputs["Color"])
            links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    return material


def make_plain(name, colour, rough, metal=0.0, coat=0.0, sheen=0.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = find_shader(material)
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = rough, metal
    shader.inputs["Coat Weight"].default_value, shader.inputs["Sheen Weight"].default_value = coat, sheen

    return material


def make_brass():
    """Give me brass that hands have touched for years: bright, with duller patches."""
    material = make_plain(name="brass", colour=(0.74, 0.52, 0.22), rough=0.28, metal=1.0)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    cloud, span = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 0.5, 6.0
    span.inputs["To Min"].default_value, span.inputs["To Max"].default_value = 0.16, 0.48
    links.new(cloud.outputs["Fac"], span.inputs["Value"])
    links.new(span.outputs["Result"], find_shader(material).inputs["Roughness"])

    return material


def make_picture_material(name, path, rough, coat=0.0):
    material = make_plain(name=name, colour=(1, 1, 1), rough=rough, coat=coat)
    node = material.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path), check_existing=True)
    material.node_tree.links.new(node.outputs["Color"], find_shader(material).inputs["Base Color"])

    return material


def add_mesh(name, point_list, face_list, material, is_smooth=True, corner_list=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_list, [], face_list)
    if corner_list:
        layer = mesh.uv_layers.new(name="picture")
        for face in mesh.polygons:
            for loop in face.loop_indices:
                layer.data[loop].uv = corner_list[mesh.loops[loop].vertex_index]
    for face in mesh.polygons:
        face.use_smooth = is_smooth
    mesh.materials.append(material)
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)

    return thing


def add_box(name, size, place, material, edge=0.25):
    bpy.ops.mesh.primitive_cube_add(size=1, location=place)
    box = bpy.context.object
    box.name, box.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    soft = box.modifiers.new("edge", "BEVEL")
    soft.width, soft.segments = edge, 4
    box.data.materials.append(material)

    return box


def add_turned(name, outline_list, material, turns=72):
    """Turn an outline of (radius, height) round the upright line, as a lathe does."""
    point_list = [(radius * math.cos(turn * math.tau / turns), radius * math.sin(turn * math.tau / turns), high)
                  for radius, high in outline_list for turn in range(turns)]
    face_list = [(row * turns + turn, row * turns + (turn + 1) % turns, (row + 1) * turns + (turn + 1) % turns, (row + 1) * turns + turn)
                 for row in range(len(outline_list) - 1) for turn in range(turns)]

    return add_mesh(name=name, point_list=point_list, face_list=face_list, material=material)


def find_ball_spot(latitude, longitude, far=BALL):
    """Where a place on the earth is, seen from the ball's middle, once the globe is turned and leans."""
    high, round_ = math.radians(latitude), math.radians(longitude - MIDDLE_LONGITUDE - 90)
    spot = Vector((math.cos(high) * math.cos(round_), math.cos(high) * math.sin(round_), math.sin(high))) * far

    return Matrix.Rotation(LEAN, 3, "X") @ spot


def add_ball(middle):
    """The ball itself, with the old map round it, its brass arm at the right side, and the axis' two knobs."""
    across, down = 192, 96
    point_list, corner_list = [], []
    for row in range(down + 1):
        for column in range(across + 1):
            latitude, longitude = 90 - 180 * row / down, -180 + 360 * column / across
            point_list.append(find_ball_spot(latitude=latitude, longitude=longitude))
            corner_list.append((column / across, 1 - row / down))
    wide = across + 1
    face_list = [(row * wide + column, (row + 1) * wide + column, (row + 1) * wide + column + 1, row * wide + column + 1)
                 for row in range(down) for column in range(across)]
    paper = make_picture_material(name="map", path=ASSETS / "globe" / "ball.jpg", rough=0.38, coat=0.25)
    add_mesh(name="ball", point_list=point_list, face_list=face_list, material=paper, corner_list=corner_list).location = middle

    brass, lean = make_brass(), Matrix.Rotation(LEAN, 3, "X")
    point_list, steps = [], 96
    for step in range(steps + 1):
        turn = math.pi / 2 - math.pi * step / steps
        for far, side in ((BALL + 1.3, -0.55), (BALL + 2.2, -0.55), (BALL + 2.2, 0.55), (BALL + 1.3, 0.55)):
            point_list.append(lean @ Vector((far * math.cos(turn), side, far * math.sin(turn))))
    face_list = [(step * 4 + edge, step * 4 + (edge + 1) % 4, step * 4 + 4 + (edge + 1) % 4, step * 4 + 4 + edge) for step in range(steps) for edge in range(4)]
    face_list += [(0, 1, 2, 3), tuple(steps * 4 + edge for edge in (3, 2, 1, 0))]
    arm = add_mesh(name="arm", point_list=point_list, face_list=face_list, material=brass, is_smooth=False)
    arm.location = middle
    arm.modifiers.new("edge", "BEVEL").width = 0.12
    for end in (1, -1):
        knob = add_turned(name="knob", outline_list=[(0.0, 0), (0.75, 0), (0.75, 2.0), (1.15, 2.2), (1.15, 2.9), (0.6, 3.5), (0.0, 3.6)], material=brass)
        knob.matrix_world = Matrix.Translation(middle) @ (lean @ Matrix.Rotation(0 if end == 1 else math.pi, 3, "X")).to_4x4() @ Matrix.Translation((0, 0, BALL - 0.2))


def add_stand(middle, ground):
    """The turned wooden foot, up to the arm's lowest point."""
    high = middle[2] - ground - (BALL - 0.1)
    wood = make_surface(name="stand", folder="american_walnut_veneer", tile=30, tint=(1.05, 0.50, 0.24))
    find_shader(wood).inputs["Coat Weight"].default_value = 0.5
    outline = [(0, 0), (12.5, 0), (13, 0.5), (12.8, 1.4), (11.6, 1.9), (10.6, 2.0), (10.2, 2.7), (7.0, 3.6), (4.0, 4.6), (2.5, 6.0), (2.1, 7.4),
               (3.2, 8.4), (3.5, 9.3), (3.0, 10.2), (1.9, 10.8), (1.7, 11.8), (2.6, 12.6), (3.4, 13.2), (4.6, 13.9), (4.8, 14.6), (4.2, 14.7), (0, 14.2)]
    stand = add_turned(name="stand", outline_list=[(radius, up * high / 14.2) for radius, up in outline], material=wood)
    stand.location = (middle[0], middle[1], ground)
    cup = add_turned(name="cup", outline_list=[(4.7, 14.3), (5.1, 14.5), (5.15, 15.0), (4.8, 15.1), (4.5, 14.8)], material=make_brass())
    cup.location, cup.scale = stand.location, (1, 1, high / 14.2)


def make_silk():
    """Give me red silk: soft, with the fine ribs of a woven ribbon."""
    material = make_plain(name="silk", colour=(0.42, 0.010, 0.016), rough=0.5, sheen=0.12)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    rib, bump = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    rib.inputs["Scale"].default_value, rib.inputs["Detail"].default_value = 2.2, 9.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.05
    links.new(rib.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], find_shader(material).inputs["Normal"])

    return material


def add_strip(name, line, half_wide, material):
    """Lay a flat ribbon along a line of (point, direction across the ribbon)."""
    point_list = [Vector(point) + Vector(across).normalized() * half_wide * side for point, across in line for side in (-1, 1)]
    face_list = [(step * 2, step * 2 + 1, step * 2 + 3, step * 2 + 2) for step in range(len(line) - 1)]
    strip = add_mesh(name=name, point_list=point_list, face_list=face_list, material=material)
    strip.modifiers.new("thick", "SOLIDIFY").thickness = 0.03

    return strip


def add_loose_ribbon(silk):
    """The same ribbon, untied, lying in soft waves on the table behind the flags."""
    line = []
    for step in range(121):
        share = step / 120
        turn = share * 9.5
        point = (13 + 17 * share + 1.6 * math.sin(turn * 1.3), -3.5 - 5.5 * math.sin(turn * 0.62) + 2.5 * share, 0.9 + 0.75 * math.sin(turn * 1.9) ** 2)
        line.append((point, (0.25 * math.sin(turn), 1.0, 0.55 * math.cos(turn * 1.9))))
    add_strip(name="loose ribbon", line=line, half_wide=1.15, material=silk)


def add_parcel(place, size, turned, silk_colour):
    """A present in brown paper with a string round it and no name on it."""
    paper = make_plain(name="wrapping", colour=(0.42, 0.27, 0.15), rough=0.75)
    nodes, links = paper.node_tree.nodes, paper.node_tree.links
    crease, bump = nodes.new("ShaderNodeTexVoronoi"), nodes.new("ShaderNodeBump")
    crease.inputs["Scale"].default_value = 0.35
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.35
    links.new(crease.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], find_shader(paper).inputs["Normal"])
    string = make_plain(name="string", colour=silk_colour, rough=0.6)
    wide, deep, high = size
    parcel = [add_box(name="parcel", size=size, place=(0, 0, high / 2), material=paper, edge=0.35),
              add_box(name="string", size=(0.7, deep + 0.3, high + 0.3), place=(-wide * 0.12, 0, high / 2), material=string, edge=0.1),
              add_box(name="string", size=(wide + 0.3, 0.7, high + 0.3), place=(0, deep * 0.05, high / 2), material=string, edge=0.1)]
    for part in parcel:
        part.matrix_world = Matrix.Translation(place) @ Matrix.Rotation(math.radians(turned), 4, "Z") @ part.matrix_world


def add_books(place):
    """Three old books in a pile."""
    x, y, z = place
    for wide, deep, high, turned, colour in ((25, 18, 4.2, 4, (0.10, 0.035, 0.03)), (23, 16.5, 3.4, -5, (0.045, 0.085, 0.06)), (20, 14, 2.8, 9, (0.16, 0.10, 0.045))):
        cloth, pages = make_plain(name="cloth", colour=colour, rough=0.75), make_plain(name="pages", colour=(0.72, 0.63, 0.46), rough=0.9)
        part_list = [add_box(name="pages", size=(wide - 1.0, deep - 1.0, high - 0.7), place=(0.3, 0, high / 2), material=pages, edge=0.1)]
        part_list += [add_box(name="cover", size=(wide, deep, 0.35), place=(0, 0, up), material=cloth, edge=0.12) for up in (0.18, high - 0.18)]
        part_list.append(add_box(name="spine", size=(wide, 0.4, high), place=(0, -deep / 2, high / 2), material=cloth, edge=0.15))
        for part in part_list:
            part.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turned), 4, "Z") @ part.matrix_world
        z += high


def add_ribbon(middle):
    """A red silk ribbon crosswise round the ball, and a bow on top of it."""
    silk = make_silk()
    for turned in (0.32, 0.32 + math.pi / 2):
        point_list, steps = [], 160
        for step in range(steps):
            turn = step * math.tau / steps
            for side in (-1.15, 1.15):
                point_list.append(Matrix.Rotation(turned, 3, "Z") @ Vector((side, (BALL + 0.14) * math.cos(turn), (BALL + 0.14) * math.sin(turn))))
        face_list = [(step * 2, step * 2 + 1, (step * 2 + 3) % (steps * 2), (step * 2 + 2) % (steps * 2)) for step in range(steps)]
        band = add_mesh(name="band", point_list=point_list, face_list=face_list, material=silk)
        band.location = middle
        band.modifiers.new("thick", "SOLIDIFY").thickness = 0.03

    top = Vector(middle) + Vector((0, -4.6, BALL - 0.2))
    for side in (1, -1):
        for size, up, forward in ((9.0, 4.2, -1.0), (6.4, 5.6, 0.8)):                          # two loops to each side
            point_list, steps = [], 48
            for step in range(steps + 1):
                turn = step * math.tau / steps
                wide, high = size * (1 - math.cos(turn)) / 2, up * math.sin(turn) * (0.35 + 0.65 * (1 - math.cos(turn)) / 2)
                for deep in (-1.25, 1.25):
                    pinch = 0.35 + 0.65 * math.sin(turn / 2)
                    flat = Vector((side * wide, forward + deep * pinch, high * 0.62 + wide * 0.10))
                    point_list.append(Matrix.Rotation(math.radians(-52), 3, "X") @ flat + Vector((0, 0, 1.4)))        # one looks into the loops from the front
            face_list = [(step * 2, step * 2 + 1, step * 2 + 3, step * 2 + 2) for step in range(steps)]
            loop = add_mesh(name="loop", point_list=point_list, face_list=face_list, material=silk)
            loop.location = top
            loop.modifiers.new("thick", "SOLIDIFY").thickness = 0.03
        line = []
        for step in range(41):                                                                # one loose end to each side, hanging down over the ball
            share = step / 40
            down, apart = 0.18 + 0.42 * share, 0.55 + 0.25 * share
            spot = Vector((side * math.sin(apart) * math.sin(down), -math.cos(apart) * math.sin(down) - 0.12, math.cos(down)))
            line.append((Vector(middle) + spot.normalized() * (BALL + 0.35 + 0.45 * math.sin(share * 7) ** 2), (1.0, side * 0.5, 0)))
        add_strip(name="end", line=line, half_wide=1.1, material=silk)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, location=top + Vector((0, -0.4, 1.0)))
    knot = bpy.context.object
    knot.scale = (1.0, 0.9, 0.8)
    bpy.ops.object.shade_smooth()
    knot.data.materials.append(silk)


def add_flag(name, foot, tip, lying=0.0):
    """One pin with a paper flag at its upper end, its name to the viewer: `foot` is the pin's point, `tip` its brass head, and `lying`
    how far (0 to 1) it has come to rest on the table, where the paper curls up at its free end."""
    foot, tip = Vector(foot), Vector(tip)
    along = (tip - foot).normalized()
    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=(tip - foot).length, location=(foot + tip) / 2, vertices=20)
    pin = bpy.context.object
    pin.rotation_euler = along.to_track_quat("Z", "Y").to_euler()
    pin.data.materials.append(make_plain(name="pin", colour=(0.75, 0.55, 0.26), rough=0.25, metal=1.0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.42, location=tip)
    bpy.ops.object.shade_smooth()
    bpy.context.object.data.materials.append(pin.data.materials[0])

    out = Vector((0, -0.93, 0.36)).lerp(Vector((0, -0.42, 1)), lying)
    side = along.cross(out).normalized() * -1                                  # the flag flies to the right of its pin
    if side.x < 0:
        side = -side
    out = side.cross(along).normalized() * -1
    if out.dot(Vector((0, -1, 1))) < 0:
        out = -out
    across, down = 40, 8
    point_list, corner_list = [], []
    for row in range(down + 1):
        for column in range(across + 1):
            right, up = column / across, 1 - row / down
            wave = 0.35 * math.sin(right * 5.2 + 0.4) * right + 0.10 * math.sin(right * 11 + up * 2) * right
            wave += lying * (1.5 * right ** 2.4 + 0.5 * math.sin(right * 4.4 + len(name)) * right)
            point = tip + side * (right * FLAG_WIDE) + along * ((up - 1) * FLAG_HIGH - 0.35) + out * (wave + 0.12)
            point.z = max(point.z, 0.12)                                                      # paper lies on the table, never in it
            point_list.append(point)
            corner_list.append((right, up))
    wide = across + 1
    face_list = [(row * wide + column, (row + 1) * wide + column, (row + 1) * wide + column + 1, row * wide + column + 1)
                 for row in range(down) for column in range(across)]
    paper = make_picture_material(name=f"flag {name}", path=ASSETS / "globe" / f"flag-{name}.png", rough=0.8)
    flag = add_mesh(name=f"flag {name}", point_list=point_list, face_list=face_list, material=paper, corner_list=corner_list)
    flag.modifiers.new("thick", "SOLIDIFY").thickness = 0.03


def ease(share):
    return share * share * (3 - 2 * share)


def place_flags(middle, happened):
    """Put every flag where it is once `happened` of the four things have happened (1.5: Livy's flag is half way down)."""
    middle = Vector(middle)
    for number, name in enumerate(ORDER):
        long, lean, near, step = HOME_DICT[name]
        share = min(1.0, max(0.0, happened - number))
        foot = middle + find_ball_spot(latitude=CONNECTICUT[0] + 1.2 * math.sin(step * 5), longitude=CONNECTICUT[1] - 4.0 + 3.2 * step)
        up = Vector((lean, -near, 1.0)).normalized()
        if name == "clara":
            there = middle + find_ball_spot(latitude=BERLIN[0], longitude=BERLIN[1])
            way = ease(share)                                                                 # over the Atlantic, close above the water
            foot = foot.lerp(there, way) + Vector((0, -9.0, 1.0)) * math.sin(way * math.pi)
            up = up.lerp(Vector((-0.30, -0.35, 1.0)).normalized(), way).normalized()
            add_flag(name=name, foot=foot, tip=foot + up * long)
            continue
        if share == 0:
            add_flag(name=name, foot=foot, tip=foot + up * long)
            continue

        # It tips over sideways and forward, slides off the ball and comes to rest on the table.
        (x, y), turned = FALL_DICT[name]
        lying = Vector((math.cos(math.radians(100 + turned)), math.sin(math.radians(100 + turned)), 0.0))
        end_foot = Vector((x, y, 0.55)) - lying * long / 2
        fall = share ** 1.7
        place = foot.lerp(end_foot, share)
        place.z = foot.z + 2.0 * math.sin(share * math.pi) * (1 - share) + (end_foot.z - foot.z) * fall
        place.y = foot.y + (end_foot.y - foot.y) * min(1.0, share * 1.25) ** 0.8 - (15.0 if name == "susy" else 4.0) * math.sin(share * math.pi) ** 0.8      # before the ball, never through it
        heading = up.lerp(lying, ease(min(1.0, share * 1.15))).normalized()
        add_flag(name=name, foot=place, tip=place + heading * long, lying=ease(share))


def add_light(kind, place, target, power, size, colour):
    bpy.ops.object.light_add(type=kind, location=place)
    light = bpy.context.object
    light.rotation_euler = (Vector(target) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    light.data.energy, light.data.color, light.data.size = power, colour, size


def light_room(strength):
    world = bpy.data.worlds.new("room")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    back.inputs["Color"].default_value, back.inputs["Strength"].default_value = (0.86, 0.91, 1.0, 1), strength


def set_camera(place, target, lens, sharp_at, stop):
    place, target = Vector(place), Vector(target)
    camera = bpy.data.cameras.new("camera")
    thing = bpy.data.objects.new("camera", camera)
    bpy.context.collection.objects.link(thing)
    thing.location, thing.rotation_euler = place, (target - place).to_track_quat("-Z", "Y").to_euler()
    camera.lens, camera.sensor_fit, camera.sensor_height = lens, "VERTICAL", 36
    camera.dof.use_dof, camera.dof.focus_distance, camera.dof.aperture_fstop = True, (Vector(sharp_at) - place).length, stop
    bpy.context.scene.camera = thing


def make_wall():
    """Give me a wall painted in a warm pale green, a little uneven as plaster is."""
    material = make_plain(name="wall", colour=(0.60, 0.62, 0.50), rough=0.9)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    cloud, bump = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 0.35, 8.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.25, 0.4
    links.new(cloud.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], find_shader(material).inputs["Normal"])

    return material


def add_winter_window(middle, far):
    """A wall behind the table with a tall white window in it, and behind the panes a grey sky over snow."""
    wall, paint = make_wall(), make_plain(name="paint", colour=(0.80, 0.78, 0.72), rough=0.42)
    wide, low, high = 62.0, 18.0, 190.0
    add_box(name="wall", size=(300, 8, 500), place=(middle - wide / 2 - 150, far, 100), material=wall)
    add_box(name="wall", size=(300, 8, 500), place=(middle + wide / 2 + 150, far, 100), material=wall)
    add_box(name="wall", size=(wide + 2, 8, 200), place=(middle, far, low - 100), material=wall)
    for x in (-wide / 2, 0, wide / 2):
        add_box(name="frame", size=(6 if x else 3.4, 7, high), place=(middle + x, far - 2, low + high / 2), material=paint, edge=0.6)
    for z in range(int(low), int(low + high), 44):
        add_box(name="frame", size=(wide, 6, 6 if z == int(low) else 3.0), place=(middle, far - 1.8, z), material=paint, edge=0.6)
    add_box(name="sill", size=(wide + 16, 16, 3), place=(middle, far - 8, low - 3), material=paint, edge=0.8)

    outside = bpy.data.materials.new("outside")
    outside.use_nodes = True
    nodes, links = outside.node_tree.nodes, outside.node_tree.links
    shine, place, axis, tone = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    links.new(place.outputs["Generated"], axis.inputs["Vector"])
    links.new(axis.outputs["Y"], tone.inputs["Fac"])
    first, last = tone.color_ramp.elements
    first.position, first.color, last.position, last.color = 0.30, (0.90, 0.93, 1.0, 1), 1.0, (0.62, 0.71, 0.84, 1)
    hills = tone.color_ramp.elements.new(0.37)                                                # a line of bare woods between the snow and the sky
    hills.color = (0.30, 0.33, 0.38, 1)
    tone.color_ramp.elements.new(0.45).color = (0.70, 0.77, 0.88, 1)
    links.new(tone.outputs["Color"], shine.inputs["Color"])
    shine.inputs["Strength"].default_value = 1.5
    links.new(shine.outputs["Emission"], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(middle, far + 60, 100), rotation=(math.pi / 2, 0, 0))
    view = bpy.context.object
    view.scale = (400, 300, 1)
    view.data.materials.append(outside)


def build_closet(opened):
    """A white panelled closet in a pale wall: its door swings open by `opened` (0 to 1), and the globe with its ribbon stands inside."""
    paint, wall = make_plain(name="paint", colour=(0.80, 0.78, 0.72), rough=0.42), make_wall()
    planks = make_surface(name="planks", folder="oak_veneer_01", tile=95, tint=(0.62, 0.50, 0.40))
    floor = make_surface(name="floor", folder="oak_veneer_01", tile=80, tint=(0.7, 0.62, 0.55))
    wide, high, deep, shelf = 62.0, 134.0, 60.0, 46.0
    add_box(name="floor", size=(400, 400, 2), place=(0, -60, -1), material=floor)
    for x in (-(wide / 2 + 100), wide / 2 + 100):
        add_box(name="wall", size=(200, 6, 300), place=(x, 3, 150), material=wall)
    add_box(name="wall", size=(wide + 2, 6, 188), place=(0, 3, high + 94), material=wall)
    for x in (-(wide / 2 + 3), wide / 2 + 3):
        add_box(name="frame", size=(7, 4, high + 7), place=(x, -1, high / 2 + 3.5), material=paint, edge=0.8)
    add_box(name="frame", size=(wide + 13, 4, 7), place=(0, -1, high + 3.5), material=paint, edge=0.8)
    add_box(name="back", size=(wide + 4, 2, high + 6), place=(0, deep, high / 2), material=planks)
    for x in (-(wide / 2 + 1), wide / 2 + 1):
        add_box(name="side", size=(2, deep, high + 6), place=(x, deep / 2 + 2, high / 2), material=planks)
    add_box(name="top", size=(wide + 4, deep, 2), place=(0, deep / 2 + 2, high + 1), material=planks)
    add_box(name="shelf", size=(wide, deep - 6, 2.6), place=(0, deep / 2 + 5, shelf - 1.3), material=planks)

    hinge = bpy.data.objects.new("hinge", None)
    bpy.context.collection.objects.link(hinge)
    hinge.location, hinge.rotation_euler = (wide / 2, 0.5, 0), Euler((0, 0, math.radians(-4 - 104 * opened) * -1))
    part_list = [((wide, 2.4, high), (-wide / 2, 0, high / 2))]
    for z, tall in ((high * 0.26, high * 0.36), (high * 0.72, high * 0.40)):
        part_list += [((wide * 0.70, 1.0, tall), (-wide / 2, -1.3, z)), ((wide * 0.58, 1.4, tall - wide * 0.12), (-wide / 2, -1.7, z))]
    for size, place in part_list:
        add_box(name="door", size=size, place=place, material=paint, edge=0.6).parent = hinge
    knob = add_turned(name="handle", outline_list=[(0, 0), (1.0, 0), (0.9, 2.2), (2.4, 3.0), (2.7, 4.2), (2.0, 5.3), (0, 5.6)], material=make_brass())
    knob.parent, knob.location, knob.rotation_euler = hinge, (-wide + 5, -1.2, high * 0.47), Euler((math.pi / 2, 0, 0))

    red, green, white = (0.40, 0.012, 0.02), (0.03, 0.12, 0.06), (0.75, 0.70, 0.60)             # what the other presents are tied with
    add_parcel(place=(-19, 24, 0.2), size=(20, 26, 13), turned=8, silk_colour=green)
    add_parcel(place=(-17, 26, 13.4), size=(15, 18, 8), turned=-12, silk_colour=red)
    add_parcel(place=(11, 22, 0.2), size=(27, 22, 19), turned=-6, silk_colour=white)
    add_parcel(place=(22, 42, shelf), size=(13, 14, 17), turned=10, silk_colour=green)
    middle = (-2, 27, shelf + 40)
    add_ball(middle=middle)
    add_stand(middle=middle, ground=shelf)
    add_ribbon(middle=middle)
    light_room(strength=0.55)
    add_light(kind="AREA", place=(-70, -190, 150), target=(0, 25, 82), power=430000, size=50, colour=(1.0, 0.95, 0.87))
    set_camera(place=(-6, -168, 104), target=(0, 10, 81), lens=54, sharp_at=(0, 10, 86), stop=1.6)


def build_table(happened):
    """The same globe on an oak table by a tall window on a winter day, with the four flags."""
    oak = make_surface(name="table", folder="oak_veneer_01", tile=75, tint=(0.80, 0.62, 0.46))
    add_box(name="table", size=(190, 160, 5), place=(0, -17, -2.5), material=oak, edge=0.7)
    add_winter_window(middle=30, far=108)
    middle = (0, 6, 40)
    add_ball(middle=middle)
    add_stand(middle=middle, ground=0)
    add_loose_ribbon(silk=make_silk())
    add_books(place=(-33, 34, 0))
    place_flags(middle=middle, happened=happened)
    light_room(strength=0.75)
    add_light(kind="AREA", place=(-105, -60, 105), target=(0, 0, 32), power=250000, size=46, colour=(1.0, 0.96, 0.90))
    set_camera(place=(0, -146, 78), target=(0, 0, 25.5), lens=48.5, sharp_at=(0, -14, 40), stop=2.0)


def use_fastest_chip(scene):
    """Draw on the graphics chip when the machine has one Cycles knows, else on the processor."""
    settings = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA"):
        try:
            settings.compute_device_type = kind
        except TypeError:
            continue                                                                          # this Blender was built without that kind of chip
        settings.get_devices()
        for device in settings.devices:
            device.use = device.type == kind
        if any(device.use for device in settings.devices):
            scene.cycles.device = "GPU"
            return
    scene.cycles.device = "CPU"


def draw_picture(picture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    kind, number = picture.split("-")
    if kind == "door":
        build_closet(opened=ease(int(number) / 100))
    else:
        build_table(happened=int(number) / 100)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_fastest_chip(scene=scene)
    scene.cycles.samples, scene.cycles.use_denoising = int(SAMPLES), True
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100 if int(SAMPLES) >= 48 else 50
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 93
    scene.render.filepath = str(OUT / f"{picture}.jpg")
    bpy.ops.render.render(write_still=True)
    print("drawn", scene.render.filepath, flush=True)


for wanted in PICTURE_LIST:
    draw_picture(picture=wanted)
