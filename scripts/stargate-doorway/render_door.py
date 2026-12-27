"""A man before the door of light in a night desert, as one real 3D scene rendered with Cycles (1080 x 1920).

    Blender -b -P render_door.py -- <door-assets folder> <still.png> [man: a|b] [samples] [size in percent]

The sand is a relief with wind ripples and pressed boot prints, the stones are the intro's door with a photographed rock
surface, the door's light is what lights the sand and throws the man's shadow, the sky is a photo of the Milky Way. The
man is a soldier cut from a public domain photo (`cut_soldiers.py`). The door is our own design: two piers and a lintel,
a steady light, no ring, no swirl and no ripple.
"""

import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "series-intros"))
import parts  # noqa: E402

MAN_AWAY, MAN_ASIDE, MAN_HIGH = 9.6, 0.05, 1.76        # metres from the eye
SAND_TILE, STONE_TILE = 1.7, 1.6                       # metres one picture of the texture covers
NEAR_STEP = 0.018                                      # metres between the points of the near sand
PRINT_LONG, PRINT_WIDE, PRINT_DEEP, PRINT_RIM = 0.31, 0.125, 0.045, 0.018


def smooth_noise(x, y, size, seed):
    """Soft random heights between -1 and 1, one hill about `size` metres wide."""

    grid = np.random.default_rng(seed).uniform(-1, 1, (512, 512))
    u, v = x / size, y / size
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    s, t = u - i, v - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    low = grid[i % 512, j % 512] * (1 - s) + grid[(i + 1) % 512, j % 512] * s
    high = grid[i % 512, (j + 1) % 512] * (1 - s) + grid[(i + 1) % 512, (j + 1) % 512] * s

    return low * (1 - t) + high * t


def list_prints():
    """The way the man walked: from the lower edge of the picture to where he stands, left and right foot in turn."""

    chance = random.Random(3)
    step_list = []
    away = 3.6
    foot = -1
    while away < MAN_AWAY - 0.45:
        share = (away - 3.6) / (MAN_AWAY - 3.6)
        aside = MAN_ASIDE + (1 - share) ** 1.6 * -0.75 + foot * 0.13 + chance.uniform(-0.03, 0.03)
        step_list.append((aside, away, 0.11 * (1 - share) + chance.uniform(-0.07, 0.07)))
        away += 0.6 + chance.uniform(-0.05, 0.05)
        foot = -foot

    return step_list


def sand_height(x, y):
    """The ground's height: flat where the man walks and the door stands, dunes far off, wind ripples everywhere near."""

    far = np.clip((y - 34) / 40, 0, 1)
    height = smooth_noise(x, y, 2.6, 1) * 0.05 + smooth_noise(x, y, 0.8, 2) * 0.018
    height += far * (smooth_noise(x, y * 1.6, 26, 3) * 3.4 + smooth_noise(x, y, 9, 4) * 0.9 + far * 0.6)
    bend = smooth_noise(x, y, 1.7, 5) * 2.6 + smooth_noise(x, y, 0.45, 6) * 0.7
    wave = (y * 0.94 + x * 0.34) / 0.19 * 2 * math.pi + bend * 1.7
    crest = (0.5 + 0.5 * np.sin(wave + 0.55 * np.sin(wave))) ** 1.5          # a long back and a short steep front
    strength = np.clip(0.62 + smooth_noise(x, y, 2.1, 7), 0.15, 1) * np.clip(1 - (y - 14) / 22, 0, 1)
    height += crest * strength * 0.022
    for print_x, print_y, turn in list_prints():
        near = (np.abs(x - print_x) < 0.4) & (np.abs(y - print_y) < 0.4)
        if not near.any():
            continue
        dx, dy = x[near] - print_x, y[near] - print_y
        along = dx * math.sin(turn) + dy * math.cos(turn)
        across = dx * math.cos(turn) - dy * math.sin(turn)
        narrow = 1 - 0.22 * np.exp(-((along + PRINT_LONG * 0.06) / 0.04) ** 2)             # the waist of a boot
        reach = np.sqrt((along / (PRINT_LONG / 2)) ** 2 + (across / (PRINT_WIDE / 2 * narrow)) ** 2)
        inside = np.clip((1.12 - reach) / 0.34, 0, 1)
        tread = 0.004 * np.sin(along / 0.032 * 2 * math.pi) * (reach < 0.85)
        rim = np.exp(-((reach - 1.3) / 0.2) ** 2) * PRINT_RIM * (0.7 + 0.5 * smooth_noise(x[near], y[near], 0.05, 8))
        height[near] = height[near] * (1 - inside) + (-PRINT_DEEP + tread) * inside + rim

    return height


def add_grid(name, across_list, away_list, material, height_of):
    x, y = np.meshgrid(across_list, away_list)
    z = height_of(x, y)
    wide, deep = len(across_list), len(away_list)
    point_array = np.stack((x, y, z), axis=-1).reshape(-1, 3)
    corner = (np.arange(deep - 1)[:, None] * wide + np.arange(wide - 1)[None, :]).ravel()
    face_array = np.stack((corner, corner + 1, corner + wide + 1, corner + wide), axis=-1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(point_array.tolist(), [], face_array.tolist())
    mesh.update()
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)

    return thing


def load_picture(path, is_colour=True):
    picture = bpy.data.images.load(str(path))
    if not is_colour:
        picture.colorspace_settings.name = "Non-Color"

    return picture


def make_textured(name, assets, stem, tile, tint, bump_strength, is_boxed):
    """A surface with a photographed colour and relief, laid by the place in the world; `is_boxed` wraps it round a block."""

    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.92
    shader.inputs["Specular IOR Level"].default_value = 0.2
    where = nodes.new("ShaderNodeNewGeometry")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / tile
    links.new(where.outputs["Position"], scale.inputs[0])

    def read(file_name, is_colour):
        node = nodes.new("ShaderNodeTexImage")
        node.image = load_picture(assets / file_name, is_colour)
        if is_boxed:
            node.projection, node.projection_blend = "BOX", 0.25
        links.new(scale.outputs[0], node.inputs["Vector"])
        return node.outputs["Color"]

    mix = nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    links.new(read(f"{stem}_diff_2k.jpg", True), mix.inputs["A"])
    mix.inputs["B"].default_value = (*tint, 1)
    links.new(mix.outputs["Result"], shader.inputs["Base Color"])
    grey = nodes.new("ShaderNodeRGBToBW")
    links.new(read(f"{stem}_diff_2k.jpg", True), grey.inputs[0])
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = bump_strength
    relief.inputs["Distance"].default_value = 0.02
    links.new(grey.outputs[0], relief.inputs["Height"])
    links.new(relief.outputs["Normal"], shader.inputs["Normal"])

    return material


def set_sky(assets, strength):
    """The Milky Way photo all round: dim, a little blue, its band standing over the door."""

    world = bpy.data.worlds.new("sky")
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
    sky.image = load_picture(assets / "eso-milky-way.jpg")
    links.new(turn.outputs["Vector"], sky.inputs["Vector"])
    curve = nodes.new("ShaderNodeGamma")
    curve.inputs["Gamma"].default_value = 1.35                       # the faint glow goes darker, the stars stay
    links.new(sky.outputs["Color"], curve.inputs["Color"])
    links.new(curve.outputs["Color"], background.inputs["Color"])
    background.inputs["Strength"].default_value = strength


def add_man(assets, which):
    """The soldier's shape standing in the sand, facing the eye's plane: black against the door, a trace of his cloth."""

    picture = load_picture(assets / f"soldier-{which}.png")
    wide = MAN_HIGH * picture.size[0] / picture.size[1]
    material = bpy.data.materials.new("man")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    node = nodes.new("ShaderNodeTexImage")
    node.image, node.extension = picture, "CLIP"
    links.new(node.outputs["Color"], shader.inputs["Base Color"])
    links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
    shader.inputs["Roughness"].default_value = 1.0
    shader.inputs["Specular IOR Level"].default_value = 0.0
    foot = float(sand_height(np.array([MAN_ASIDE]), np.array([float(MAN_AWAY)]))[0]) - 0.03
    mesh = bpy.data.meshes.new("man")
    left, right = MAN_ASIDE - wide / 2, MAN_ASIDE + wide / 2
    mesh.from_pydata([(left, MAN_AWAY, foot), (right, MAN_AWAY, foot), (right, MAN_AWAY, foot + MAN_HIGH),
                      (left, MAN_AWAY, foot + MAN_HIGH)], [], [(0, 1, 2, 3)])
    layer = mesh.uv_layers.new()
    for number, place in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        layer.data[number].uv = place
    mesh.materials.append(material)
    bpy.context.collection.objects.link(bpy.data.objects.new("man", mesh))


def build(assets, which):
    scene = parts.clear_scene()
    scene.render.film_transparent = False
    scene.cycles.transparent_max_bounces = 16
    parts.add_camera(parts.EYE_HIGH, parts.HORIZON_Y)

    sand = make_textured("sand", assets, "coast_sand_01", SAND_TILE, (0.62, 0.60, 0.62), 0.55, False)
    near_across = np.arange(-7.0, 7.0 + NEAR_STEP, NEAR_STEP)
    near_away = np.arange(2.6, 16.0 + NEAR_STEP, NEAR_STEP)
    add_grid("near", near_across, near_away, sand, sand_height)
    add_grid("middle", np.arange(-20, 20.05, 0.05), np.arange(16.0, 34.05, 0.05), sand, sand_height)
    add_grid("far", np.arange(-160, 160.5, 0.5), np.arange(34.0, 230.5, 0.5), sand, sand_height)

    before = set(scene.collection.objects)
    parts.build_door()
    stone = make_textured("rock", assets, "rock_face_03", STONE_TILE, (0.72, 0.66, 0.58), 0.9, True)
    for thing in set(scene.collection.objects) - before:
        thing.data.materials[0] = stone

    wide, deep = parts.DOOR_HALF + 0.3, parts.DOOR_AWAY + parts.PORTAL_DEPTH
    parts.add_solid("light", [(-wide, deep, -0.3), (wide, deep, -0.3), (wide, deep, parts.DOOR_HIGH + 0.3),
                              (-wide, deep, parts.DOOR_HIGH + 0.3)], [(0, 1, 2, 3)], parts.make_portal())
    # the door's light: low and strong enough to reach the eye's side, so the man's shadow runs long towards the viewer
    parts.add_area((0, parts.DOOR_AWAY - 0.3, 2.6), (0, 0, 0.4), 5200, (0.80, 0.89, 1.0), parts.DOOR_HALF * 1.8, 4.6)
    set_sky(assets, 0.42)
    parts.add_sun((0.95, 0.15, 0.2), 0.55, (0.50, 0.64, 1.0), 0.02)          # a low moon from the right draws the ripples
    add_man(assets, which)

    return scene


def main():
    value_list = sys.argv[sys.argv.index("--") + 1:]
    assets, still = Path(value_list[0]).resolve(), Path(value_list[1]).resolve()
    scene = build(assets, value_list[2] if len(value_list) > 2 else "a")
    scene.cycles.samples = int(value_list[3]) if len(value_list) > 3 else 160
    scene.render.resolution_percentage = int(value_list[4]) if len(value_list) > 4 else 100
    scene.render.filepath = str(still)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
