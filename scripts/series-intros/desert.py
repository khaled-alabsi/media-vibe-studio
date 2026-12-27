"""The desert of the Stargate start intro as one 3D scene, rendered with Cycles on a clear sky.

    Blender -b -P desert.py -- <textures folder> <out folder> <frame,frame,...>     desert-<frame>.png

The gate is our own build of an upright ring of rough stone blocks on a low stone base, as the intro's copyright review
allows it: the whole ring turns as one piece, always the same way, and stops three times; each time a mason's mark of our
own comes to the bottom and lights warm white out of the base, and stays lit as it travels on; after the third stop a soft
even light like mist brightens inside the still ring. The settings below hold every choice that review may change. The
sand and rock surfaces are laid by the helpers of `../stargate-doorway/render_door.py`; the ring, the ground's shape, the
sky that lights it and every lamp are this file's own. Nobody stands in this desert. The camera flies low towards the
ring from one side and comes to rest, and the name rises out of the sand's light. The sky is left clear, for the photo of
the night sky that the page puts behind it.
The textures folder holds coast_sand_01_diff_2k.jpg, rock_face_03_diff_2k.jpg and eso-milky-way.jpg.
"""

import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "stargate-doorway")]
import parts  # noqa: E402
import render_door  # noqa: E402

NAME, FPS, SAMPLES = "STARGATE", 30, 48
NAME_WIDE_PX, NAME_FOOT_Y, NAME_TALLER = 840, 1710, 1.5
NAME_FROM_SECONDS, NAME_UP_SECONDS = 2.25, 0.45             # it stands from about 2.7 s and is held to the end
FLIGHT_SECONDS = 2.3                                        # then the camera rests
FLIGHT_BACK, FLIGHT_LOW = 6.0, 0.25                         # metres: where the flight starts behind and below the rest
CAMERA_HIGH, CAMERA_ASIDE, CAMERA_AHEAD = 0.7, -6.0, 5.5    # metres: low, to one side, and close enough that the ring
HORIZON_Y = 1245                                            # fills most of the width with its foot in the lower third
DRIFT_HIGH, DRIFT_WIDE = 0.75, 1.1                          # metres: the sand blown against each end of the base
BEAM_WATTS = 5200                                           # the mist's light onto the sand
FAR_WATTS = 1800                                            # a soft fill on the ground behind the ring, set by looking
STONE_LIGHT_WATTS, RIM_LIGHT_WATTS = 2400, 4200             # moonlight on the ring alone
FRONT_SAND_WATTS = 260                                      # moonlight on the near sand alone
RING_OUT, RING_IN, RING_MIDDLE_HIGH = 4.0, 2.95, 4.2        # metres: taller than three people, resting in its base
RING_BLOCKS = 12
BASE_HALF = 2.6                                             # metres from the middle to each end of the low base
SAND_TILE, STONE_TILE = 1.7, 1.6                            # metres one picture of the texture covers
NEAR_STEP = 0.018                                           # metres between the points of the near sand

# ---------- the dialling ----------
TURN_LIST = [(0.10, 0.60), (0.80, 1.30), (1.50, 2.00)]      # seconds from and to of each turn; a stop follows each
TURN_LEAST_DEGREES = 40                                     # no turn is shorter than this
FILL_FROM_SECONDS, FILL_SECONDS = 2.05, 0.6                 # the mist brightens after the third stop
MARK_HALF = 0.4                                             # metres: half a mark's height and width, about half a block
MARK_WIDE, MARK_DEEP = 0.11, 0.13                           # metres: how wide a chisel cut is at the face, and how deep
MARK_BOTTOM_WIDE, MARK_PROUD = 0.035, 0.2                   # metres: its width at the bottom, and how far the cutter
MARK_COLOUR, MARK_GLOW, MARK_LIGHT_WATTS, BASE_LIGHT_WATTS = (1.0, 0.52, 0.18), 2.2, 3, 160       # starts before the face
MARK_WALL_SHARE = 0.08                                      # how much of the glow the slopes of a cut give
MARK_POOL_WATTS = 140                                       # the light a lit mark throws down onto the sand
MIST_COLOUR_LIST = [(0.45, (0.96, 0.98, 1.0, 1)), (0.82, (0.70, 0.80, 0.97, 1)), (1.05, (0.36, 0.50, 0.76, 1))]
MIST_STRENGTH = (1.1, 1.8)                                  # of its thinner and its thicker patches


def draw_arc(middle_x, middle_y, radius, from_degrees, to_degrees):
    """The points of a curved cut."""
    steps = max(2, int(abs(to_degrees - from_degrees) / 15))
    angle_list = [math.radians(from_degrees + (to_degrees - from_degrees) * step / steps) for step in range(steps + 1)]

    return [(middle_x + radius * math.cos(angle), middle_y + radius * math.sin(angle)) for angle in angle_list]


# mason's marks of our own: separate cuts that never touch, cross or point at one middle, of uneven lengths and slants, so
# that none forms a letter, a digit, a star, a cross, a crescent or any other known sign, however the ring has turned or
# mirrored it
MARK_SHAPE_LIST = [
    [[(-0.75, -0.35), (0.05, 0.75)], [(0.0, -0.75), (0.7, 0.15)], [(-0.8, 0.45), (-0.55, 0.8)]],
    [draw_arc(0.9, 0.1, 1.6, 155, 200), [(-0.05, 0.75), (0.7, 0.6)], [(0.05, -0.05), (0.75, -0.7)]],
    [[(-0.8, 0.6), (0.1, 0.8)], [(-0.55, -0.15), (0.35, 0.3)], [(-0.05, -0.8), (0.75, -0.25)]],
    [[(-0.75, -0.7), (-0.65, 0.45)], [(-0.15, 0.75), (0.7, 0.55)], [(0.0, -0.75), (0.7, -0.1)]],
    [[(-0.8, -0.1), (-0.35, 0.75)], [(0.1, 0.75), (0.25, 0.0)], [(-0.45, -0.6), (0.5, -0.7)], [(0.65, -0.2), (0.8, 0.45)]],
    [draw_arc(-1.2, -0.7, 1.3, 25, 70), draw_arc(1.9, 0.1, 1.55, 150, 180), [(-0.75, -0.75), (-0.1, -0.6)]],
    [[(-0.8, 0.3), (-0.45, 0.8)], draw_arc(-0.75, -0.9, 1.35, 22, 68), [(0.45, 0.8), (0.8, 0.0)]],
]
MARK_BLOCK_LIST = [0, 2, 3, 5, 7, 8, 10]                    # which blocks carry a mark, at uneven gaps


def drifted_sand_height(x, y):
    """The ground's height: wind ripples near, dunes far off, and sand blown against the base."""
    noise = render_door.smooth_noise
    far = np.clip((y - 34) / 40, 0, 1)
    height = noise(x, y, 2.6, 1) * 0.05 + noise(x, y, 0.8, 2) * 0.018
    height += far * (noise(x, y * 1.6, 26, 3) * 3.4 + noise(x, y, 9, 4) * 0.9 + far * 0.6)
    # low dunes with soft crests between the eye and the far ones, none under the eye or under the ring
    open_ground = np.clip((y - 9) / 6, 0, 1) * np.clip((np.hypot(x, y - parts.DOOR_AWAY) - 8) / 5, 0, 1)
    swell = 0.5 + 0.5 * np.sin((y * 0.8 - x * 0.6) / 7.5 * 2 * math.pi + noise(x, y, 6, 8) * 5)
    height += open_ground * (swell ** 2.2) * 0.28                          # never high enough to hide the ring's foot
    bend = noise(x, y, 1.7, 5) * 3.4 + noise(x, y, 0.45, 6) * 0.9
    wave = (y * 0.6 + x * 0.8) / 0.27 * 2 * math.pi + bend * 1.7           # across the eye's way, never level stripes
    crest = (0.5 + 0.5 * np.sin(wave + 0.55 * np.sin(wave))) ** 1.5         # a long back and a short steep front
    height += crest * np.clip(0.75 + noise(x, y, 2.1, 7), 0.3, 1) * np.clip(1 - (y - 24) / 22, 0, 1) * 0.045
    foot_away = parts.DOOR_AWAY - 1.0
    for side in (-1, 0, 1):
        foot_aside = side * (BASE_HALF + 0.3)
        high = DRIFT_HIGH if side else DRIFT_HIGH * 0.35
        height += high * np.exp(-(((x - foot_aside) / DRIFT_WIDE) ** 2) - ((y - foot_away) / DRIFT_WIDE) ** 2)

    return height


def add_milky_way(textures, strength):
    """The Milky Way photo all round the scene, dim, which is the light the stones and the sand get from the sky."""
    world = bpy.data.worlds.new("milky way")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes["Background"]
    where = nodes.new("ShaderNodeTexCoord")
    turn = nodes.new("ShaderNodeMapping")
    turn.vector_type = "TEXTURE"
    turn.inputs["Rotation"].default_value = (math.radians(-8), math.radians(-58), math.radians(-90))
    links.new(where.outputs["Generated"], turn.inputs["Vector"])
    sky = nodes.new("ShaderNodeTexEnvironment")
    sky.image = render_door.load_picture(textures / "eso-milky-way.jpg")
    links.new(turn.outputs["Vector"], sky.inputs["Vector"])
    curve = nodes.new("ShaderNodeGamma")
    curve.inputs["Gamma"].default_value = 1.35                      # the faint glow goes darker, the stars stay
    links.new(sky.outputs["Color"], curve.inputs["Color"])
    links.new(curve.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = strength


def add_lamp(kind, where, watts, colour):
    """One small lamp, which the camera never sees."""
    light = bpy.data.lights.new("lamp", kind)
    light.energy, light.color = watts, colour
    lamp = bpy.data.objects.new("lamp", light)
    bpy.context.collection.objects.link(lamp)
    lamp.location = where
    lamp.visible_camera = False

    return lamp


def add_block(inner, outer, start, end, deep, material):
    """One stone of the upright ring, from the angle `start` to `end`, rough on every side."""
    steps = max(2, int(math.degrees(end - start) / 2) + 1)
    angle_list = [start + (end - start) * step / steps for step in range(steps + 1)]
    corner_list = [(inner, -deep / 2), (outer, -deep / 2), (outer, deep / 2), (inner, deep / 2)]
    point_list = [(radius * math.cos(angle), parts.DOOR_AWAY + aside, RING_MIDDLE_HIGH + radius * math.sin(angle))
                  for angle in angle_list for radius, aside in corner_list]
    face_list = [(4 * step + side, 4 * step + (side + 1) % 4, 4 * step + 4 + (side + 1) % 4, 4 * step + 4 + side)
                 for step in range(steps) for side in range(4)]
    face_list += [(3, 2, 1, 0), tuple(range(4 * steps, 4 * steps + 4))]
    block = parts.add_solid("block", point_list, face_list, material, 0.04)
    fine = block.modifiers.new("fine", "SUBSURF")
    fine.subdivision_type, fine.levels, fine.render_levels = "SIMPLE", 4, 4
    for scale, strength in ((0.6, 0.11), (0.14, 0.04)):
        noise = bpy.data.textures.new("wear", "CLOUDS")
        noise.noise_scale, noise.noise_depth = scale, 4
        push = block.modifiers.new("worn", "DISPLACE")                   # by its own places, so it turns with the stone
        push.texture, push.strength, push.mid_level, push.texture_coords = noise, strength, 0.5, "LOCAL"
    chips = bpy.data.textures.new("chips", "VORONOI")                      # flat broken faces, as a chisel leaves them
    chips.noise_scale = 0.3
    push = block.modifiers.new("chipped", "DISPLACE")
    push.texture, push.strength, push.mid_level, push.texture_coords = chips, 0.06, 0.45, "LOCAL"

    return block


def add_mark(shape, angle, face_away, block, wall_material, floor_material):
    """Cut one mark into the front of its block, its foot towards the ring's middle. Gives back the hidden cutting
    pieces, which must turn with the block."""
    radius = (RING_IN + RING_OUT) / 2
    out_way = Vector((math.cos(angle), 0.0, math.sin(angle)))
    along_way = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    middle = Vector((0.0, face_away, RING_MIDDLE_HIGH)) + out_way * radius
    cutters = bpy.data.collections.new("mark cutters")
    bpy.context.scene.collection.children.link(cutters)
    cut_list = []
    for line in shape:
        for start, end in zip(line, line[1:]):
            first = middle - along_way * (start[0] * MARK_HALF) - out_way * (start[1] * MARK_HALF)
            last = middle - along_way * (end[0] * MARK_HALF) - out_way * (end[1] * MARK_HALF)
            way = (last - first).normalized()
            aside = way.cross(Vector((0.0, 1.0, 0.0)))
            longer = way * (MARK_WIDE * 0.2)                                # the pieces of one curve run into each other
            # a V cut: the sides slope from wider than the mark, before the face, to a narrow bottom
            half_bottom = MARK_BOTTOM_WIDE / 2
            half_front = MARK_WIDE / 2 + (MARK_WIDE / 2 - half_bottom) * MARK_PROUD / MARK_DEEP
            point_list = []
            for half, away in ((half_front, -MARK_PROUD), (half_bottom, MARK_DEEP)):
                side = aside * half
                corner_list = [first - longer - side, first - longer + side, last + longer + side, last + longer - side]
                point_list += [tuple(corner + Vector((0.0, away, 0.0))) for corner in corner_list]
            face_list = [(3, 2, 1, 0), (4, 5, 6, 7), (1, 5, 4, 0), (2, 6, 5, 1), (3, 7, 6, 2), (0, 4, 7, 3)]    # faces outwards
            cut = parts.add_solid("cutter", point_list, face_list, wall_material)
            cut.data.materials.append(floor_material)
            cut.data.polygons[1].material_index = 1                         # the floor of the cut holds the light
            cutters.objects.link(cut)
            cut_list.append(cut)
    carve = block.modifiers.new("carved", "BOOLEAN")
    carve.operation, carve.operand_type, carve.collection = "DIFFERENCE", "COLLECTION", cutters
    carve.solver, carve.material_mode, carve.use_self = "EXACT", "TRANSFER", True

    return cut_list


def calculate_turn_by_stop(mark_angle_list):
    """Which mark comes to the bottom at each stop, and how far the ring has turned by then, always the same way."""
    turned = 0.0
    stop_list = []
    lit_set = set()
    for _ in TURN_LIST:
        step_dict = {number: (1.5 * math.pi - angle - turned) % (2 * math.pi)
                     for number, angle in enumerate(mark_angle_list) if number not in lit_set}
        long_enough = {number: step for number, step in step_dict.items() if step >= math.radians(TURN_LEAST_DEGREES)}
        number = min(long_enough, key=long_enough.get)
        turned += long_enough[number]
        lit_set.add(number)
        stop_list.append((number, turned))

    return stop_list


def add_ring(textures):
    """The turning ring with its marks, on its low base. Gives back the wheel that turns, the three stops and each
    mark's glow and lamp."""
    ring_stone = render_door.make_textured("ring rock", textures, "rock_face_03", STONE_TILE, (0.46, 0.41, 0.35), 0.9, True, True)
    base_stone = render_door.make_textured("base rock", textures, "rock_face_03", STONE_TILE, (0.42, 0.38, 0.33), 0.9, True)
    mark_stone = render_door.make_textured("mark rock", textures, "rock_face_03", STONE_TILE, (0.40, 0.35, 0.29), 0.95, True, True)
    chance = random.Random(23)
    centre = Vector((0.0, parts.DOOR_AWAY, RING_MIDDLE_HIGH))
    wheel = bpy.data.objects.new("wheel", None)
    bpy.context.collection.objects.link(wheel)
    wheel.location = centre
    width_list = [chance.uniform(0.75, 1.3) for _ in range(RING_BLOCKS)]
    start = 0.4
    turning_list = []
    mark_angle_list = []
    glow_list = []
    cut_list = []
    carved_list = []
    for number, width in enumerate(width_list):
        end = start + 2 * math.pi * width / sum(width_list)
        outer = RING_OUT - chance.uniform(0.0, 0.14)                       # no two blocks were hewn alike
        deep = chance.uniform(0.66, 0.76)
        block = add_block(RING_IN, outer, start + 0.007, end - 0.007, deep, ring_stone)
        turning_list.append(block)
        if number in MARK_BLOCK_LIST:
            place = len(mark_angle_list)
            angle = (start + end) / 2
            mark_angle_list.append(angle)
            face_away = parts.DOOR_AWAY - deep / 2
            material_list = [mark_stone.copy() for _part in ("wall", "floor")]     # the same rock, darker, as a fresh cut
            strength_list = []
            for material in material_list:
                shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
                shader.inputs["Emission Color"].default_value = (*MARK_COLOUR, 1)
                strength_list.append(shader.inputs["Emission Strength"])
            cut_list += add_mark(MARK_SHAPE_LIST[place], angle, face_away, block, *material_list)
            carved_list.append(block)
            radius = (RING_IN + RING_OUT) / 2
            lamp = add_lamp("POINT", Vector((radius * math.cos(angle), face_away - 0.3, RING_MIDDLE_HIGH + radius * math.sin(angle))),
                            0.0, MARK_COLOUR)
            turning_list.append(lamp)
            pool = add_lamp("AREA", centre, 0.0, MARK_COLOUR)              # it shines straight down, wherever its mark is
            pool.data.size = 0.5
            glow_list.append((*strength_list, lamp.data, pool, angle))
        start = end
    # cut the marks once and keep the carved stone: a cut made anew for each picture takes minutes, and a render leaves
    # hidden cutting pieces out
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for block in carved_list:
        mesh = bpy.data.meshes.new_from_object(block.evaluated_get(depsgraph), preserve_all_data_layers=True, depsgraph=depsgraph)
        block.modifiers.clear()
        block.data = mesh
    for cut in cut_list:
        bpy.data.objects.remove(cut)
    for thing in turning_list:
        thing.parent = wheel
        thing.matrix_parent_inverse = Matrix.Translation(-centre)

    # one cradle hewn to the ring's curve and broken in the middle, on a low flat stone
    for from_degrees, to_degrees in ((224, 267), (268.5, 316)):
        add_block(RING_OUT - 0.1, RING_OUT + 0.8, math.radians(from_degrees), math.radians(to_degrees), 1.35, base_stone)
    for aside, high, size in ((0.0, -0.2, (6.4, 2.3, 0.5)), (-3.7, -0.02, (0.8, 1.2, 0.4)), (3.55, -0.08, (0.6, 1.0, 0.3))):
        parts.rough_block((aside, parts.DOOR_AWAY + chance.uniform(-0.1, 0.1), high), size, base_stone, chance)

    return wheel, calculate_turn_by_stop(mark_angle_list), glow_list


def add_mist():
    """The light in the still ring, like lit mist: mostly white, pale blue only near the stone. Gives back how far it has
    brightened (0 to 1), how far it has drifted, and the sheet."""
    material = bpy.data.materials.new("mist")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Specular IOR Level"].default_value = 0.0

    def work(operation, first, second=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for index, value in enumerate(value for value in (first, second) if value is not None):
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])

        return node.outputs[0]

    where = nodes.new("ShaderNodeNewGeometry")
    off_middle = nodes.new("ShaderNodeVectorMath")
    off_middle.operation = "SUBTRACT"
    off_middle.inputs[1].default_value = (0, parts.DOOR_AWAY, RING_MIDDLE_HIGH)
    links.new(where.outputs["Position"], off_middle.inputs[0])
    length = nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    links.new(off_middle.outputs[0], length.inputs[0])
    drift = nodes.new("ShaderNodeValue")
    cloud = nodes.new("ShaderNodeTexNoise")
    cloud.noise_dimensions = "4D"
    cloud.inputs["Scale"].default_value = 0.55
    cloud.inputs["Detail"].default_value = 5.0
    cloud.inputs["Roughness"].default_value = 0.62
    links.new(where.outputs["Position"], cloud.inputs["Vector"])
    links.new(drift.outputs[0], cloud.inputs["W"])
    reach = work("ADD", work("DIVIDE", length.outputs["Value"], RING_IN),
                 work("MULTIPLY", work("SUBTRACT", cloud.outputs["Fac"], 0.5), 0.45))
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    links.new(reach, ramp.inputs["Fac"])
    first_stop, middle_stop, last_stop = MIST_COLOUR_LIST
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = first_stop
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = last_stop
    ramp.color_ramp.elements.new(middle_stop[0]).color = middle_stop[1]
    links.new(ramp.outputs["Color"], shader.inputs["Emission Color"])
    thickness = nodes.new("ShaderNodeMapRange")                            # thicker and thinner patches of the mist
    thickness.inputs["From Min"].default_value, thickness.inputs["From Max"].default_value = 0.35, 0.68
    thickness.inputs["To Min"].default_value, thickness.inputs["To Max"].default_value = MIST_STRENGTH
    links.new(cloud.outputs["Fac"], thickness.inputs["Value"])
    links.new(thickness.outputs["Result"], shader.inputs["Emission Strength"])
    fill = nodes.new("ShaderNodeValue")
    clear = nodes.new("ShaderNodeBsdfTransparent")
    blend = nodes.new("ShaderNodeMixShader")
    links.new(fill.outputs[0], blend.inputs["Fac"])
    links.new(clear.outputs[0], blend.inputs[1])
    links.new(shader.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Surface"])
    point_list = [(RING_IN * math.cos(2 * math.pi * step / 128), parts.DOOR_AWAY, RING_MIDDLE_HIGH + RING_IN * math.sin(2 * math.pi * step / 128))
                  for step in range(128)]
    sheet = parts.add_solid("mist", point_list, [tuple(range(128))], material)

    return fill.outputs[0], drift.outputs[0], sheet


def build_desert(textures):
    """The sand, the sky's light and a low moon, seen by the intro's camera from low down and to one side."""
    scene = parts.clear_scene()
    scene.cycles.transparent_max_bounces = 16
    camera = parts.add_camera(CAMERA_HIGH, HORIZON_Y)
    camera.location = (CAMERA_ASIDE, CAMERA_AHEAD, CAMERA_HIGH)
    camera.rotation_euler = (math.pi / 2, 0.0, math.atan2(CAMERA_ASIDE, parts.DOOR_AWAY - CAMERA_AHEAD))
    sand = render_door.make_textured("sand", textures, "coast_sand_01", SAND_TILE, (0.62, 0.60, 0.62), 0.55, False)
    near_across = np.arange(-12.0, 7.0 + NEAR_STEP, NEAR_STEP)
    render_door.add_grid("near", near_across, np.arange(2.0, 16.0 + NEAR_STEP, NEAR_STEP), sand, drifted_sand_height)
    render_door.add_grid("middle", np.arange(-22, 20.05, 0.05), np.arange(16.0, 34.05, 0.05), sand, drifted_sand_height)
    render_door.add_grid("far", np.arange(-160, 160.5, 0.5), np.arange(34.0, 230.5, 0.5), sand, drifted_sand_height)
    # the sand flies past the camera from behind its place of rest too
    render_door.add_grid("behind", np.arange(-16.0, 7.02, 0.03), np.arange(-6.0, 2.01, 0.03), sand, drifted_sand_height)
    add_milky_way(textures, 0.42)
    parts.add_sun((0.95, 0.1, 0.16), 3.2, (0.55, 0.70, 1.0), 0.02)           # a low moon from the right draws the ripples
    parts.add_sun((0.9, -0.35, 0.45), 1.3, (0.62, 0.74, 1.0), 0.02)          # more moon on the stones' faces
    parts.add_sun((-0.55, -0.75, 0.5), 0.5, (0.55, 0.68, 1.0), 0.05)         # a little on the side the camera sees

    return scene


def add_uneven_air():
    """Uneven haze before the ring, which shows the beam, and fine dust drifting in it."""
    haze = bpy.data.materials.new("haze")
    haze.use_nodes = True
    nodes, links = haze.node_tree.nodes, haze.node_tree.links
    nodes.remove(next(node for node in nodes if node.type == "BSDF_PRINCIPLED"))
    scatter = nodes.new("ShaderNodeVolumeScatter")
    where = nodes.new("ShaderNodeNewGeometry")
    patches = nodes.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 0.45
    patches.inputs["Detail"].default_value = 2.0
    links.new(where.outputs["Position"], patches.inputs["Vector"])
    thickness = nodes.new("ShaderNodeMapRange")
    thickness.inputs["From Min"].default_value, thickness.inputs["From Max"].default_value = 0.4, 0.66
    thickness.inputs["To Min"].default_value, thickness.inputs["To Max"].default_value = 0.0, 0.0045
    links.new(patches.outputs["Fac"], thickness.inputs["Value"])
    links.new(thickness.outputs["Result"], scatter.inputs["Density"])
    scatter.inputs["Anisotropy"].default_value = 0.55
    scatter.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1)
    links.new(scatter.outputs[0], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Volume"])
    parts.add_box((0, parts.DOOR_AWAY - 7.5, 4.0), (9.0, 13.0, 8.4), haze)
    glint = parts.make_glow("dust", (0.8, 0.88, 1.0), 2.2)
    chance = random.Random(91)
    mesh = bpy.data.meshes.new("mote")
    mesh.from_pydata([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [],
                     [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    mesh.materials.append(glint)
    mote_list = []
    for _ in range(420):
        mote = bpy.data.objects.new("mote", mesh)
        bpy.context.collection.objects.link(mote)
        away = chance.uniform(12, parts.DOOR_AWAY - 0.8)
        spread = 0.7 + (parts.DOOR_AWAY - away) * 0.13
        mote.location = (chance.gauss(0, spread * 0.6), away, abs(chance.gauss(0.6, 1.9)))
        mote.scale = (chance.choice((0.004, 0.005, 0.006, 0.011)),) * 3
        mote_list.append(mote)

    return mote_list


def add_name(camera):
    """The name on the sand, square to the camera where it comes to rest."""
    away = parts.FOCAL_PX * CAMERA_HIGH / (NAME_FOOT_Y - HORIZON_Y)
    yaw = Matrix.Rotation(camera.rotation_euler.z, 3, "Z")
    rest = Vector((camera.location.x, camera.location.y, 0.0))
    text = bpy.data.curves.new("name", "FONT")
    text.body, text.font = NAME, bpy.data.fonts.load(str(parts.FONT))
    text.align_x, text.align_y, text.size = "CENTER", "BOTTOM_BASELINE", 1.0
    thing = bpy.data.objects.new("name", text)
    bpy.context.collection.objects.link(thing)
    thing.rotation_euler = (np.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    text.size = NAME_WIDE_PX * away / parts.FOCAL_PX / thing.dimensions.x
    text.extrude, text.bevel_depth, text.bevel_resolution = text.size * 0.12, text.size * 0.016, 3
    text.materials.append(parts.make_surface("letter", (0.80, 0.82, 0.86), 0.45, 0.30, grime=0.25, bump=0.2, grain=18))
    thing.scale = (1, NAME_TALLER, 1)
    thing.rotation_euler = (np.pi / 2, 0, camera.rotation_euler.z)
    thing.location = rest + yaw @ Vector((0.0, away, -0.02))
    letters = bpy.data.collections.new("letters")
    bpy.context.scene.collection.children.link(letters)
    letters.objects.link(thing)
    # a light of their own on their faces, so they read at once
    for (aside, ahead, high), watts in (((1.3, away - 2.9, 1.9), 60), ((-1.7, away - 2.2, 0.9), 22)):
        before = set(bpy.context.scene.collection.all_objects)
        parts.add_area(rest + yaw @ Vector((aside, ahead, high)), rest + yaw @ Vector((0.0, away, 0.33)), watts,
                       (0.95, 0.96, 1.0), 1.4, 0.9)
        lamp = next(iter(set(bpy.context.scene.collection.all_objects) - before))
        lamp.light_linking.receiver_collection = letters

    return thing


def add_stone_light(scene):
    """Moonlight on the ring and its base alone: a cool key from the front left, and from the side and a little behind,
    which draws a bright rim round the ring against the sky."""
    stone_only = bpy.data.collections.new("stone only")
    scene.collection.children.link(stone_only)
    for thing in scene.collection.objects:
        if thing.type == "MESH" and thing.name.split(".")[0] in ("block", "box"):
            stone_only.objects.link(thing)
    for where, watts in (((-11.0, parts.DOOR_AWAY - 7.0, 11.0), STONE_LIGHT_WATTS),
                         ((10.0, parts.DOOR_AWAY + 3.5, 9.0), RIM_LIGHT_WATTS),
                         ((-10.0, parts.DOOR_AWAY + 3.0, 6.0), RIM_LIGHT_WATTS / 2)):
        before = set(scene.collection.objects)
        parts.add_area(where, (0.0, parts.DOOR_AWAY, RING_MIDDLE_HIGH), watts, (0.66, 0.76, 1.0), 1.5, 1.5)
        lamp = next(iter(set(scene.collection.objects) - before))
        lamp.visible_camera = False
        lamp.light_linking.receiver_collection = stone_only


def add_front_sand_light(scene):
    """A low moonlight on the near sand alone, raking from the right, so a phone shows its ripples."""
    near_only = bpy.data.collections.new("near sand only")
    scene.collection.children.link(near_only)
    for ground in ("behind", "near"):
        near_only.objects.link(bpy.data.objects[ground])
    before = set(scene.collection.objects)
    parts.add_area((5.0, 10.0, 2.2), (-6.0, 10.0, 0.0), FRONT_SAND_WATTS, (0.66, 0.76, 1.0), 3.0, 1.5)
    lamp = next(iter(set(scene.collection.objects) - before))
    lamp.visible_camera = False
    lamp.light_linking.receiver_collection = near_only


def add_fill_lamps(scene):
    """The lamps that carry the mist's light onto the sand, each with its full strength."""
    before = set(scene.collection.objects)
    parts.add_area((0, parts.DOOR_AWAY - 0.6, RING_MIDDLE_HIGH), (0, 9.0, 0.0), BEAM_WATTS, (0.82, 0.90, 1.0), 4.0, 4.0)
    parts.add_area((0, parts.DOOR_AWAY - 1.2, 3.0), (0, parts.DOOR_AWAY - 7, 0.0), 160, (0.75, 0.85, 1.0), 2.6, 3.0)
    lamp_list = list(set(scene.collection.objects) - before)
    for lamp in lamp_list:
        lamp.visible_camera = False
    sand_only = bpy.data.collections.new("sand only")                         # the long bright path from the ring to the eye
    scene.collection.children.link(sand_only)
    for ground in ("near", "middle"):
        sand_only.objects.link(bpy.data.objects[ground])
    for away, long, watts in ((17.0, 14.0, 230), (8.0, 10.0, 70)):
        before_path = set(scene.collection.objects)
        parts.add_area((0, away, 0.9), (0, away, 0.0), watts, (0.82, 0.90, 1.0), 1.3, long)
        path = next(iter(set(scene.collection.objects) - before_path))
        path.light_linking.receiver_collection = sand_only
        lamp_list.append(path)
    far_only = bpy.data.collections.new("sand fill")                        # behind the ring no light falls, which would
    scene.collection.children.link(far_only)                                # draw a dark straight band under the far dunes;
    for ground in ("behind", "near", "middle", "far"):                      # every ground gets it, so no edge shows
        far_only.objects.link(bpy.data.objects[ground])
    before_far = set(scene.collection.objects)
    parts.add_area((0, parts.DOOR_AWAY + 1.0, 10.0), (0, parts.DOOR_AWAY + 3.0, 0.0), FAR_WATTS, (0.62, 0.74, 1.0), 40.0, 8.0)
    next(iter(set(scene.collection.objects) - before_far)).light_linking.receiver_collection = far_only

    return [(lamp.data, lamp.data.energy) for lamp in lamp_list]


def ease(share):
    share = min(1.0, max(0.0, share))
    return share * share * (3 - 2 * share)


def calculate_dialling(seconds, stop_list):
    """How far the ring has turned at this moment, and how brightly each stop's mark is lit (0 to 1)."""
    turned = 0.0
    before = 0.0
    lit_dict = {}
    for (start, end), (number, turned_at_stop) in zip(TURN_LIST, stop_list):
        turned += (turned_at_stop - before) * ease((seconds - start) / (end - start))
        lit_dict[number] = ease((seconds - end) / 0.15)
        before = turned_at_stop

    return turned, lit_dict


def main():
    textures, out, frames = sys.argv[sys.argv.index("--") + 1:]
    textures, out = Path(textures).resolve(), Path(out).resolve()
    scene = build_desert(textures)
    wheel, stop_list, glow_list = add_ring(textures)
    fill, drift, sheet = add_mist()
    fill_lamp_list = add_fill_lamps(scene)
    add_stone_light(scene)
    add_front_sand_light(scene)
    base_light = add_lamp("AREA", (0.0, parts.DOOR_AWAY - 0.85, 0.42), 0.0, MARK_COLOUR)
    base_light.rotation_euler = (math.radians(155), 0.0, 0.0)                # up at the ring's foot and a little back
    base_light.data.size = 1.2
    mote_list = add_uneven_air()
    camera = scene.camera
    name = add_name(camera)
    rest, name_height = camera.location.copy(), name.location.z
    ahead = Matrix.Rotation(camera.rotation_euler.z, 3, "Z") @ Vector((0.0, 1.0, 0.0))
    mote_home_list = [mote.location.copy() for mote in mote_list]
    scene.render.film_transparent = True
    scene.cycles.samples = SAMPLES
    scene.cycles.volume_bounces = 0
    scene.render.use_persistent_data = True
    for frame in [int(value) for value in frames.split(",")]:
        seconds = frame / FPS
        short = (1 - min(1.0, seconds / FLIGHT_SECONDS)) ** 2.2              # how much of the flight is left
        camera.location = rest - ahead * (FLIGHT_BACK * short) - Vector((0.0, 0.0, FLIGHT_LOW * short))
        turned, lit_dict = calculate_dialling(seconds, stop_list)
        wheel.rotation_euler = (0.0, -turned, 0.0)
        for number, (wall, floor, lamp, pool, angle) in enumerate(glow_list):
            lit = lit_dict.get(number, 0.0)
            floor.default_value = MARK_GLOW * lit
            wall.default_value = MARK_GLOW * MARK_WALL_SHARE * lit
            lamp.energy = MARK_LIGHT_WATTS * lit
            radius = (RING_IN + RING_OUT) / 2
            pool.location = (radius * math.cos(angle + turned), parts.DOOR_AWAY - 0.95,
                             RING_MIDDLE_HIGH + radius * math.sin(angle + turned) - 0.3)
            pool.data.energy = MARK_POOL_WATTS * lit
        rise_list = [ease((seconds - end) / 0.12) * (1 - ease((seconds - end - 0.18) / 0.3)) for _start, end in TURN_LIST]
        base_light.data.energy = BASE_LIGHT_WATTS * max(rise_list)
        filled = ease((seconds - FILL_FROM_SECONDS) / FILL_SECONDS)
        fill.default_value = filled
        sheet.hide_render = filled <= 0
        for mote in mote_list:
            mote.hide_render = filled <= 0                                   # dust shows only in the mist's light
        for light, full in fill_lamp_list:
            light.energy = full * filled
        drift.default_value = seconds * 0.22                                 # the mist changes slowly, in place
        up = ease((seconds - NAME_FROM_SECONDS) / NAME_UP_SECONDS)
        name.location.z = name_height - (1 - up) * 1.2                       # out of the sand's light
        name.hide_render = up <= 0
        for number, (mote, home) in enumerate(zip(mote_list, mote_home_list)):
            mote.location = home + Vector((np.sin(seconds * 1.1 + number) * 0.05, 0, seconds * (0.02 + number % 7 * 0.008)))
        scene.render.filepath = str(out / f"desert-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)


main()
