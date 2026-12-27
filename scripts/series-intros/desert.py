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
import ring_signs  # noqa: E402

NAME, FPS, SAMPLES = "STARGATE", 30, 48
NAME_WIDE_PX, NAME_FOOT_Y, NAME_TALLER = 830, 1710, 1.5
NAME_CLEAR = 0.075                                          # metres the letters' feet stand above the ripples' crests
NAME_FROM_SECONDS, NAME_UP_SECONDS = 2.25, 0.45             # it stands from about 2.7 s and is held to the end
FLIGHT_SECONDS = 2.3                                        # then the camera rests
FLIGHT_BACK, FLIGHT_LOW = 6.0, 0.25                         # metres: where the flight starts behind and below the rest
CAMERA_HIGH, CAMERA_ASIDE, CAMERA_AHEAD = 0.7, -6.0, 5.5    # metres: low, to one side, and close enough that the ring
HORIZON_Y = 1245                                            # fills most of the width with its foot in the lower third
DRIFT_HIGH, DRIFT_WIDE = 0.75, 1.1                          # metres: the sand blown against each end of the base
BEAM_WATTS = 900                                            # the mist's light onto the sand
POOL_WATTS = 650                                            # low light over the sand, whose ripples throw shadows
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
MARK_HALF = 0.46                                            # metres one unit of a sign covers, two thirds of a block
MARK_DEEP = 0.035                                           # metres a cut looks deep
WARM_WHITE = (1.0, 0.80, 0.56)
# every light of the ring is warm white, never orange or red: orange lights coming on round a turning ring are a film
# series' own look, and the law review refuses them
MARK_COLOUR, MARK_GLOW, MARK_HALO, BASE_LIGHT_WATTS = WARM_WHITE, 1.5, 3.2, 160
MARK_POOL_WATTS = 140                                       # the light a lit mark throws down onto the sand
# the light in the still ring: warm white, a little paler deep in its middle, no blue
MIST_COLOUR_LIST = [(0.2, (1.0, 0.90, 0.74, 1)), (0.62, (1.0, 0.86, 0.66, 1)), (0.98, (*WARM_WHITE, 1))]
# from far back to the front: how far behind the ring's middle a veil stands (metres), the share it hides at its thinnest
# and thickest patch, the strength of its light there, and the size of its patches (waves a metre)
VEIL_LIST = [(0.34, (0.82, 0.98), (0.95, 1.7), 0.55), (0.14, (0.0, 0.50), (1.1, 2.0), 0.95),
             (-0.08, (0.0, 0.32), (1.0, 1.8), 1.6)]
MIST_CORE = 3.0                                             # how much brighter each veil is in its middle, which shines
INNER_LAMPS, INNER_LAMP_WATTS = 16, 16                      # the light on the stones' inner faces


MARK_BLOCK_LIST = [0, 2, 3, 5, 8, 10]                       # which blocks carry a sign of `ring_signs`, at uneven gaps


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


def make_sign_material(place, angle, face_away, stone):
    """The stone's material with the sign of place `place` carved into its face at the block's angle, the sign's top
    towards the ring's middle. Gives back the material and the value that lights the sign (0 to 1)."""
    material = stone.copy()
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    stone_colour = shader.inputs["Base Color"].links[0].from_socket
    stone_normal = shader.inputs["Normal"].links[0].from_socket

    def work(operation, first, second=None):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        for index, value in enumerate(value for value in (first, second) if value is not None):
            if isinstance(value, (int, float)):
                node.inputs[index].default_value = value
            else:
                links.new(value, node.inputs[index])

        return node.outputs[0]

    def mix(first, second, share):
        node = nodes.new("ShaderNodeMix")
        node.data_type = "RGBA"
        links.new(share, node.inputs["Factor"])
        for name, value in (("A", first), ("B", second)):
            if isinstance(value, tuple):
                node.inputs[name].default_value = value
            else:
                links.new(value, node.inputs[name])

        return node.outputs["Result"]

    # 1. where a place of the stone lies in the sign: across it and towards the ring's middle, in the sign's units
    where = nodes.new("ShaderNodeTexCoord")
    apart = nodes.new("ShaderNodeSeparateXYZ")
    links.new(where.outputs["Object"], apart.inputs["Vector"])
    radius = (RING_IN + RING_OUT) / 2
    off_x = work("SUBTRACT", apart.outputs["X"], radius * math.cos(angle))
    off_z = work("SUBTRACT", apart.outputs["Z"], RING_MIDDLE_HIGH + radius * math.sin(angle))
    across = work("ADD", work("MULTIPLY", off_x, -math.sin(angle)), work("MULTIPLY", off_z, math.cos(angle)))
    inward = work("ADD", work("MULTIPLY", off_x, -math.cos(angle)), work("MULTIPLY", off_z, -math.sin(angle)))
    span = 2 * ring_signs.MASK_REACH * MARK_HALF
    flat = nodes.new("ShaderNodeCombineXYZ")
    links.new(work("ADD", work("DIVIDE", across, span), 0.5), flat.inputs["X"])
    links.new(work("ADD", work("DIVIDE", inward, span), 0.5), flat.inputs["Y"])
    picture = bpy.data.images.new(f"sign {place}", ring_signs.MASK_SIDE, ring_signs.MASK_SIDE, alpha=True, float_buffer=True)
    picture.colorspace_settings.name = "Non-Color"
    picture.pixels.foreach_set(ring_signs.build_mask(ring_signs.SIGN_LIST[place], 40 + place).ravel())
    picture.pack()
    mask = nodes.new("ShaderNodeTexImage")
    mask.image, mask.extension = picture, "CLIP"
    links.new(flat.outputs[0], mask.inputs["Vector"])
    channel = nodes.new("ShaderNodeSeparateColor")
    links.new(mask.outputs["Color"], channel.inputs[0])
    front = work("LESS_THAN", apart.outputs["Y"], face_away + 0.16)          # the face the camera sees, no other side
    cut = work("MULTIPLY", channel.outputs["Red"], front)
    near = work("MULTIPLY", channel.outputs["Green"], front)
    inside = work("MINIMUM", work("MULTIPLY", cut, 2.5), 1.0)
    # 2. the cut: the stone's own colour, darker, and its slopes drawn by the light
    dark = mix((0.0, 0.0, 0.0, 1), stone_colour, work("SUBTRACT", 1.0, work("MULTIPLY", inside, 0.62)))
    links.new(dark, shader.inputs["Base Color"])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 1.0
    relief.inputs["Distance"].default_value = MARK_DEEP
    links.new(work("MULTIPLY", inside, -1.0), relief.inputs["Height"])
    links.new(stone_normal, relief.inputs["Normal"])
    links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    # 3. the light: the whole floor glows, brightest in its middle, and a soft glow lies on the stone round the cut
    lit = nodes.new("ShaderNodeValue")
    lit.outputs[0].default_value = 0.0
    mark_colour = (*MARK_COLOUR, 1)
    stone_glow = nodes.new("ShaderNodeMix")
    stone_glow.data_type, stone_glow.blend_type = "RGBA", "MULTIPLY"
    stone_glow.inputs["Factor"].default_value = 1.0
    stone_glow.inputs["B"].default_value = mark_colour
    links.new(stone_colour, stone_glow.inputs["A"])
    links.new(mix(stone_glow.outputs["Result"], mark_colour, inside), shader.inputs["Emission Color"])
    floor = work("MULTIPLY", work("POWER", cut, 0.8), MARK_GLOW)
    halo = work("MULTIPLY", work("MULTIPLY", near, work("SUBTRACT", 1.0, inside)), MARK_HALO)
    links.new(work("MULTIPLY", work("ADD", floor, halo), lit.outputs[0]), shader.inputs["Emission Strength"])

    return material, lit.outputs[0]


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


def add_ring(textures, mark_block_list):
    """The turning ring, with a mark on each block of `mark_block_list`, on its low base. Gives back the wheel that turns,
    each mark's angle and each mark's glow and lamp."""
    ring_stone = render_door.make_textured("ring rock", textures, "rock_face_03", STONE_TILE, (0.46, 0.41, 0.35), 0.9, True, True)
    base_stone = render_door.make_textured("base rock", textures, "rock_face_03", STONE_TILE, (0.42, 0.38, 0.33), 0.9, True)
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
    for number, width in enumerate(width_list):
        end = start + 2 * math.pi * width / sum(width_list)
        outer = RING_OUT - chance.uniform(0.0, 0.14)                       # no two blocks were hewn alike
        deep = chance.uniform(0.66, 0.76)
        block = add_block(RING_IN, outer, start + 0.007, end - 0.007, deep, ring_stone)
        turning_list.append(block)
        if number in mark_block_list:
            place = len(mark_angle_list)
            angle = (start + end) / 2
            mark_angle_list.append(angle)
            material, lit_value = make_sign_material(place, angle, parts.DOOR_AWAY - deep / 2, ring_stone)
            block.data.materials[0] = material
            pool = add_lamp("AREA", centre, 0.0, MARK_COLOUR)              # it shines straight down, wherever its sign is
            pool.data.size = 0.5
            glow_list.append((lit_value, pool, angle))
        start = end
    for thing in turning_list:
        thing.parent = wheel
        thing.matrix_parent_inverse = Matrix.Translation(-centre)

    # one cradle hewn to the ring's curve and broken in the middle, on a low flat stone
    for from_degrees, to_degrees in ((224, 267), (268.5, 316)):
        add_block(RING_OUT - 0.1, RING_OUT + 0.8, math.radians(from_degrees), math.radians(to_degrees), 1.35, base_stone)
    for aside, high, size in ((0.0, -0.2, (6.4, 2.3, 0.5)), (-3.7, -0.02, (0.8, 1.2, 0.4)), (3.55, -0.08, (0.6, 1.0, 0.3))):
        parts.rough_block((aside, parts.DOOR_AWAY + chance.uniform(-0.1, 0.1), high), size, base_stone, chance)

    return wheel, mark_angle_list, glow_list


def add_veil(behind, cover_range, strength_range, waves, core):
    """One veil of lit mist in the still ring, soft towards the stone. Gives back the value that brightens it (0 to 1),
    the value that drifts it, and its sheet."""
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
    cloud.inputs["Scale"].default_value = waves
    cloud.inputs["Detail"].default_value = 6.0
    cloud.inputs["Roughness"].default_value = 0.62
    cloud.inputs["Distortion"].default_value = 0.6                          # drawn into wisps
    links.new(where.outputs["Position"], cloud.inputs["Vector"])
    links.new(drift.outputs[0], cloud.inputs["W"])
    off_share = work("DIVIDE", length.outputs["Value"], RING_IN)
    reach = work("ADD", off_share, work("MULTIPLY", work("SUBTRACT", cloud.outputs["Fac"], 0.5), 0.7))
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    links.new(reach, ramp.inputs["Fac"])
    first_stop, middle_stop, last_stop = MIST_COLOUR_LIST
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = first_stop
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = last_stop
    ramp.color_ramp.elements.new(middle_stop[0]).color = middle_stop[1]
    links.new(ramp.outputs["Color"], shader.inputs["Emission Color"])
    thickness = nodes.new("ShaderNodeMapRange")                            # thicker and thinner patches of the mist
    thickness.inputs["From Min"].default_value, thickness.inputs["From Max"].default_value = 0.35, 0.66
    thickness.inputs["To Min"].default_value, thickness.inputs["To Max"].default_value = strength_range
    links.new(cloud.outputs["Fac"], thickness.inputs["Value"])
    # brighter in the middle: 1 + core * exp(-(share / 0.5)^2)
    middle = work("EXPONENT", work("MULTIPLY", work("POWER", work("DIVIDE", off_share, 0.5), 2), -1.0))
    brighter = work("ADD", work("MULTIPLY", middle, core), 1.0)
    links.new(work("MULTIPLY", thickness.outputs["Result"], brighter), shader.inputs["Emission Strength"])
    cover = nodes.new("ShaderNodeMapRange")
    cover.interpolation_type = "SMOOTHSTEP"
    cover.inputs["From Min"].default_value, cover.inputs["From Max"].default_value = 0.36, 0.66
    cover.inputs["To Min"].default_value, cover.inputs["To Max"].default_value = cover_range
    links.new(cloud.outputs["Fac"], cover.inputs["Value"])
    edge = nodes.new("ShaderNodeMapRange")                                  # thins out towards the stone
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.72, 1.04
    edge.inputs["To Min"].default_value, edge.inputs["To Max"].default_value = 1.0, 0.0
    links.new(reach, edge.inputs["Value"])
    fill = nodes.new("ShaderNodeValue")
    fill.outputs[0].default_value = 0.0
    clear = nodes.new("ShaderNodeBsdfTransparent")
    blend = nodes.new("ShaderNodeMixShader")
    links.new(work("MULTIPLY", work("MULTIPLY", cover.outputs["Result"], edge.outputs["Result"]), fill.outputs[0]),
              blend.inputs["Fac"])
    links.new(clear.outputs[0], blend.inputs[1])
    links.new(shader.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Surface"])
    wide = RING_IN * 1.04                                                   # behind the ring's inner edge, seen from any side
    point_list = [(wide * math.cos(2 * math.pi * step / 128), parts.DOOR_AWAY + behind,
                   RING_MIDDLE_HIGH + wide * math.sin(2 * math.pi * step / 128)) for step in range(128)]
    sheet = parts.add_solid("mist", point_list, [tuple(range(128))], material)

    return fill.outputs[0], drift.outputs[0], sheet


def add_mist():
    """The light in the still ring, as veils of lit mist one behind the other. Gives back each veil's brightening value,
    drifting value and sheet."""

    return [add_veil(behind, cover_range, strength_range, waves, MIST_CORE)
            for behind, cover_range, strength_range, waves in VEIL_LIST]


def build_desert(textures):
    """The sand, the sky's light and a low moon, seen by the intro's camera from low down and to one side."""
    scene = parts.clear_scene()
    scene.cycles.transparent_max_bounces = 16
    camera = parts.add_camera(CAMERA_HIGH, HORIZON_Y)
    camera.location = (CAMERA_ASIDE, CAMERA_AHEAD, CAMERA_HIGH)
    camera.rotation_euler = (math.pi / 2, 0.0, math.atan2(CAMERA_ASIDE, parts.DOOR_AWAY - CAMERA_AHEAD))
    sand = render_door.make_textured("sand", textures, "coast_sand_01", SAND_TILE, (0.62, 0.60, 0.62), 0.55, False)
    # one mesh from behind the camera, where the sand flies past from, to the middle ground: two that meet show a crack
    near_across = np.arange(-16.0, 7.0 + NEAR_STEP, NEAR_STEP)
    near_away = np.concatenate((np.arange(-6.0, 2.0, 0.03), np.arange(2.0, 16.0 + NEAR_STEP, NEAR_STEP)))
    render_door.add_grid("near", near_across, near_away, sand, drifted_sand_height)
    render_door.add_grid("middle", np.arange(-22, 20.05, 0.05), np.arange(16.0, 34.05, 0.05), sand, drifted_sand_height)
    render_door.add_grid("far", np.arange(-160, 160.5, 0.5), np.arange(34.0, 230.5, 0.5), sand, drifted_sand_height)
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
    scatter.inputs["Color"].default_value = (*WARM_WHITE, 1)
    links.new(scatter.outputs[0], next(node for node in nodes if node.type == "OUTPUT_MATERIAL").inputs["Volume"])
    parts.add_box((0, parts.DOOR_AWAY - 7.5, 4.0), (9.0, 13.0, 8.4), haze)
    glint = parts.make_glow("dust", WARM_WHITE, 2.2)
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
    thing.location = rest + yaw @ Vector((0.0, away, NAME_CLEAR))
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
    near_only.objects.link(bpy.data.objects["near"])
    before = set(scene.collection.objects)
    parts.add_area((5.0, 10.0, 2.2), (-6.0, 10.0, 0.0), FRONT_SAND_WATTS, (0.66, 0.76, 1.0), 3.0, 1.5)
    lamp = next(iter(set(scene.collection.objects) - before))
    lamp.visible_camera = False
    lamp.light_linking.receiver_collection = near_only


def add_fill_lamps(scene):
    """The lamps that carry the mist's light onto the sand, each with its full strength."""
    before = set(scene.collection.objects)
    parts.add_area((0, parts.DOOR_AWAY - 0.6, RING_MIDDLE_HIGH), (0, 9.0, 0.0), BEAM_WATTS, WARM_WHITE, 4.0, 4.0)
    # round the inside of the ring, in front of the far veil, so the blocks' inner faces take the mist's light
    for step in range(INNER_LAMPS):
        angle = 2 * math.pi * step / INNER_LAMPS
        where = (math.cos(angle) * (RING_IN - 0.3), parts.DOOR_AWAY + 0.02,
                 RING_MIDDLE_HIGH + math.sin(angle) * (RING_IN - 0.3))
        add_lamp("POINT", where, INNER_LAMP_WATTS, WARM_WHITE).data.shadow_soft_size = 0.3
    lamp_list = list(set(scene.collection.objects) - before)
    for lamp in lamp_list:
        lamp.visible_camera = False
    sand_only = bpy.data.collections.new("sand only")                         # the long bright path from the ring to the eye
    scene.collection.children.link(sand_only)
    for ground in ("near", "middle"):
        sand_only.objects.link(bpy.data.objects[ground])
    for where, aim, watts, wide, long in (((0, 17.0, 0.9), (0, 17.0, 0.0), 60, 1.3, 14.0),
                                          ((0, 8.0, 0.9), (0, 8.0, 0.0), 20, 1.3, 10.0),
                                          ((0, parts.DOOR_AWAY - 1.6, 1.1), (0, 10.0, 0.0), POOL_WATTS, 3.2, 0.3)):
        before_path = set(scene.collection.objects)
        parts.add_area(where, aim, watts, WARM_WHITE, wide, long)
        path = next(iter(set(scene.collection.objects) - before_path))
        path.visible_camera = False
        path.light_linking.receiver_collection = sand_only
        lamp_list.append(path)
    far_only = bpy.data.collections.new("sand fill")                        # behind the ring no light falls, which would
    scene.collection.children.link(far_only)                                # draw a dark straight band under the far dunes;
    for ground in ("near", "middle", "far"):                                # every ground gets it, so no edge shows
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
    wheel, mark_angle_list, glow_list = add_ring(textures, MARK_BLOCK_LIST)
    stop_list = calculate_turn_by_stop(mark_angle_list)
    veil_list = add_mist()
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
        for number, (lit_value, pool, angle) in enumerate(glow_list):
            lit = lit_dict.get(number, 0.0)
            lit_value.default_value = lit
            radius = (RING_IN + RING_OUT) / 2
            pool.location = (radius * math.cos(angle + turned), parts.DOOR_AWAY - 0.95,
                             RING_MIDDLE_HIGH + radius * math.sin(angle + turned) - 0.3)
            pool.data.energy = MARK_POOL_WATTS * lit
        rise_list = [ease((seconds - end) / 0.12) * (1 - ease((seconds - end - 0.18) / 0.3)) for _start, end in TURN_LIST]
        base_light.data.energy = BASE_LIGHT_WATTS * max(rise_list)
        filled = ease((seconds - FILL_FROM_SECONDS) / FILL_SECONDS)
        for place, (fill, drift, sheet) in enumerate(veil_list):
            fill.default_value = filled
            sheet.hide_render = filled <= 0
            drift.default_value = seconds * 0.22 * (1 + place * 0.6)          # the mist changes slowly, in place
        for mote in mote_list:
            mote.hide_render = filled <= 0                                   # dust shows only in the mist's light
        for light, full in fill_lamp_list:
            light.energy = full * filled
        up = ease((seconds - NAME_FROM_SECONDS) / NAME_UP_SECONDS)
        name.location.z = name_height - (1 - up) * 1.2                       # out of the sand's light
        name.hide_render = up <= 0
        for number, (mote, home) in enumerate(zip(mote_list, mote_home_list)):
            mote.location = home + Vector((np.sin(seconds * 1.1 + number) * 0.05, 0, seconds * (0.02 + number % 7 * 0.008)))
        scene.render.filepath = str(out / f"desert-{frame:03d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":                              # `ring_stills.py` builds its pictures from the same scene
    main()
