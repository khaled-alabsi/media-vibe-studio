"""A man before the door of light in a night desert, as one real 3D scene rendered with Cycles (1080 x 1920).

    Blender -b -P render_door.py -- <door-assets folder> <still.png> [man: a|b|none] [samples] [size in percent]
                                    [man's distance in metres, 9.6]

The sand is a relief with dunes far off, wind ripples and pressed boot prints, the stones are the intro's door with a
photographed rock surface, the door's light is what lights the sand and throws the man's shadow, dust hangs in it, the
sky is a photo of the Milky Way. The man is a soldier cut from a public domain photo (`cut_soldiers.py`). The door is our
own design: two piers and a lintel, a steady light, no ring, no swirl and no ripple. The assets folder holds the sand and
rock textures, `sky-night.jpg` (NPS / Patrick Myers, public domain) and `soldier-a.png`.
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
PRINT_LONG, PRINT_WIDE, PRINT_DEEP, PRINT_RIM = 0.31, 0.125, 0.045, 0.028
RIM_SHARE, RIM_LIGHT = 0.006, 0.85                     # the man's lit edge: its width as a share of his height, its strength
# the part of the sky photo the frame shows, as shares of the photo: how wide, from where, and how far its crest is pushed down
SKY_WIDE, SKY_LEFT, SKY_LOWER, SKY_SEEN = 1080 * 1.5 / 3840, 1050 * 1.5 / 3840, 0.125, 0.95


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

    far = np.clip((y - 30) / 24, 0, 1)
    height = smooth_noise(x, y, 2.6, 1) * 0.05 + smooth_noise(x, y, 0.8, 2) * 0.018
    crest_line = (1 - np.abs(smooth_noise(x, y * 1.7, 11, 3))) ** 2.2                       # dunes: rounded hills with a sharp ridge
    height += far * (crest_line * 5.8 - 1.7 + smooth_noise(x, y, 5, 4) * 0.8 + smooth_noise(x, y, 31, 9) * 1.5)
    bend = smooth_noise(x, y, 1.7, 5) * 2.8 + smooth_noise(x, y, 0.55, 6) * 0.9 + smooth_noise(x, y, 0.19, 10) * 0.3
    wave = (y * 0.94 + x * 0.34) / 0.2 * 2 * math.pi + bend * 2.1
    crest = (0.5 + 0.5 * np.sin(wave + 0.55 * np.sin(wave))) ** 1.5          # a long back and a short steep front
    other = (y * 0.8 - x * 0.6) / 0.31 * 2 * math.pi + bend * 1.6                  # where the wind turned, ripples cross
    crest_other = (0.5 + 0.5 * np.sin(other + 0.5 * np.sin(other))) ** 1.5
    turned = np.clip(smooth_noise(x, y, 2.3, 11) * 6 - 1.5, 0, 1)
    strength = np.clip(0.45 + smooth_noise(x, y, 1.4, 7) * 1.1, 0, 1) * np.clip(1 - (y - 14) / 22, 0, 1)
    strength = strength * np.clip(0.75 + smooth_noise(x, y, 0.33, 12) * 0.9, 0.1, 1.4)       # no two crests alike
    for print_x, print_y, _turn in list_prints():                                            # a step breaks the ripples
        strength = strength * np.clip((np.hypot(x - print_x, y - print_y) - 0.14) / 0.2, 0, 1)
    height += (crest * (1 - turned) + crest_other * turned * 0.7) * strength * 0.015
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
        tread = 0.0025 * np.sin(along / 0.032 * 2 * math.pi) * (reach < 0.85)
        crumbs = smooth_noise(x[near], y[near], 0.035, 8)
        # the sand the boot pushed out: a broken ridge, higher ahead of the toe, and loose lumps kicked further out
        rim = np.exp(-((reach - 1.35 - 0.25 * smooth_noise(x[near], y[near], 0.07, 13)) / 0.26) ** 2) * PRINT_RIM
        rim *= np.clip(0.7 + crumbs * 0.9 + along / PRINT_LONG, 0.1, 1.8)
        lumps = np.clip(crumbs - 0.45, 0, 1) * np.exp(-((reach - 1.9) / 0.5) ** 2) * 0.022
        floor = -PRINT_DEEP + tread + crumbs * 0.006
        height[near] = height[near] * (1 - inside) + floor * inside + rim + lumps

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


def make_textured(name, assets, stem, tile, tint, bump_strength, is_boxed, is_on_the_thing=False):
    """A surface with a photographed colour and relief, laid by the place in the world; `is_boxed` wraps it round a block,
    and `is_on_the_thing` lays it by the thing's own places, so it turns with a thing that turns."""

    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.92
    shader.inputs["Specular IOR Level"].default_value = 0.2
    where = nodes.new("ShaderNodeTexCoord" if is_on_the_thing else "ShaderNodeNewGeometry")
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / tile
    links.new(where.outputs["Object" if is_on_the_thing else "Position"], scale.inputs[0])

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
    """The eye sees a real photo of the Milky Way over dunes, its sky laid above the scene's own horizon, so the stars are
    the photo's round points; everything else in the scene gets a soft blue light from all round, as on a clear night."""

    world = bpy.data.worlds.new("sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    seen = nodes["Background"]
    where = nodes.new("ShaderNodeTexCoord")
    crop = nodes.new("ShaderNodeMapping")
    crop.inputs["Scale"].default_value = (SKY_WIDE, 1.0, 1.0)
    crop.inputs["Location"].default_value = (SKY_LEFT, -SKY_LOWER, 0.0)
    links.new(where.outputs["Window"], crop.inputs["Vector"])
    photo = nodes.new("ShaderNodeTexImage")
    photo.image, photo.extension = load_picture(assets / "sky-night.jpg"), "EXTEND"
    links.new(crop.outputs["Vector"], photo.inputs["Vector"])
    links.new(photo.outputs["Color"], seen.inputs["Color"])
    seen.inputs["Strength"].default_value = SKY_SEEN
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (0.05, 0.11, 0.27, 1)
    fill.inputs["Strength"].default_value = strength
    ray = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(ray.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(fill.outputs[0], mix.inputs[1])
    links.new(seen.outputs[0], mix.inputs[2])
    out = next(node for node in nodes if node.type == "OUTPUT_WORLD")
    links.new(mix.outputs[0], out.inputs["Surface"])


def deepen_the_light():
    """White far in the middle of the door, falling off to pale blue where it meets the stones, with a still, uneven haze
    in it, so the bright oval has no clean edge. Nothing swirls or ripples, which would make it the gate of one series."""

    tree = bpy.data.materials["portal"].node_tree
    nodes, links = tree.nodes, tree.links
    where = next(node for node in nodes if node.type == "NEW_GEOMETRY")
    reach = next(node for node in nodes if node.type == "MAP_RANGE")
    distance = reach.inputs["Value"].links[0].from_socket
    for scale, amount in ((0.55, 0.75), (1.9, 0.28)):
        haze = nodes.new("ShaderNodeTexNoise")
        haze.inputs["Scale"].default_value, haze.inputs["Detail"].default_value = scale, 3.0
        links.new(where.outputs["Position"], haze.inputs["Vector"])
        shift = nodes.new("ShaderNodeMath")
        shift.operation = "MULTIPLY_ADD"
        shift.inputs[1].default_value, shift.inputs[2].default_value = amount, -amount / 2
        links.new(haze.outputs["Fac"], shift.inputs[0])
        add = nodes.new("ShaderNodeMath")
        links.new(distance, add.inputs[0])
        links.new(shift.outputs[0], add.inputs[1])
        distance = add.outputs[0]
    links.new(distance, reach.inputs["Value"])
    ramp = next(node for node in nodes if node.type == "VALTORGB").color_ramp
    ramp.elements[0].position, ramp.elements[0].color = 0.0, (1.0, 1.0, 1.0, 1)
    ramp.elements[1].position, ramp.elements[1].color = 1.0, (0.05, 0.11, 0.26, 1)
    ramp.elements.new(0.34).color = (0.62, 0.74, 1.0, 1)
    ramp.elements.new(0.66).color = (0.18, 0.31, 0.62, 1)
    next(node for node in nodes if node.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 3.6


def add_air(density=0.0018, mote_count=420):
    """Thin haze before the door, which shows the beam, and `mote_count` specks of dust drifting in it; gives the motes."""

    haze = bpy.data.materials.new("haze")
    haze.use_nodes = True
    nodes, links = haze.node_tree.nodes, haze.node_tree.links
    nodes.remove(next(node for node in nodes if node.type == "BSDF_PRINCIPLED"))
    scatter = nodes.new("ShaderNodeVolumeScatter")
    scatter.inputs["Density"].default_value = density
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
    for _ in range(mote_count):
        mote = bpy.data.objects.new("mote", mesh)
        bpy.context.collection.objects.link(mote)
        away = chance.uniform(12, parts.DOOR_AWAY - 0.8)
        spread = 0.7 + (parts.DOOR_AWAY - away) * 0.13
        mote.location = (chance.gauss(0, spread * 0.6), away, abs(chance.gauss(0.6, 1.9)))
        mote.scale = (chance.choice((0.004, 0.005, 0.006, 0.011)),) * 3
        mote_list.append(mote)

    return mote_list


def box_blur(value, reach):
    """Give me every value's mean over a square `reach` points to each side."""

    for axis in (0, 1):
        width = [(reach + 1, reach) if other == axis else (0, 0) for other in (0, 1)]
        total = np.cumsum(np.pad(value, width, mode="constant"), axis=axis, dtype=np.float64)
        length = value.shape[axis]
        value = (np.take(total, range(2 * reach + 1, 2 * reach + 1 + length), axis=axis)
                 - np.take(total, range(length), axis=axis)) / (2 * reach + 1)

    return value


def make_rim(picture):
    """Give me a picture of the thin edge of the man's shape, where the light behind him wraps round: white at the edge,
    fading inwards, strongest on what faces up (head, shoulders, pack)."""

    wide, high = picture.size
    pixel_array = np.empty(wide * high * 4, np.float32)
    picture.pixels.foreach_get(pixel_array)
    shape = pixel_array.reshape(high, wide, 4)[:, :, 3].astype(np.float64)
    reach = max(2, int(high * RIM_SHARE))
    edge = np.clip((1 - box_blur(shape, reach)) * 2.2 - 0.1, 0, 1) * shape
    above = np.roll(shape, -reach, axis=0)                              # the picture's rows run from the feet up
    edge = np.clip(edge * (0.7 + 0.6 * (1 - above)), 0, 1)
    rim = bpy.data.images.new("rim", wide, high, alpha=True, float_buffer=True)
    rim.colorspace_settings.name = "Non-Color"
    colour = np.ones((high, wide, 4), np.float32)
    colour[:, :, :3] = edge[:, :, None]
    rim.pixels.foreach_set(colour.ravel())

    return rim


def add_man(assets, which):
    """The soldier's shape standing in the sand, facing the eye's plane: dark against the door, a trace of his cloth and a
    thin rim of the door's light round him."""

    picture = load_picture(assets / f"soldier-{which}.png")
    wide = MAN_HIGH * picture.size[0] / picture.size[1]
    material = bpy.data.materials.new("man")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    node = nodes.new("ShaderNodeTexImage")
    node.image, node.extension = picture, "CLIP"
    dim = nodes.new("ShaderNodeHueSaturation")
    dim.inputs["Value"].default_value, dim.inputs["Saturation"].default_value = 0.3, 0.5       # a shape, a trace of his cloth
    links.new(node.outputs["Color"], dim.inputs["Color"])
    rim = nodes.new("ShaderNodeTexImage")
    rim.image, rim.extension = make_rim(picture), "CLIP"
    links.new(rim.outputs["Color"], shader.inputs["Emission Strength"])
    shader.inputs["Emission Color"].default_value = (RIM_LIGHT * 0.62, RIM_LIGHT * 0.76, RIM_LIGHT, 1)
    links.new(dim.outputs["Color"], shader.inputs["Base Color"])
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

    sand = make_textured("sand", assets, "coast_sand_01", SAND_TILE, (0.40, 0.52, 0.80), 0.55, False)
    near_across = np.arange(-7.0, 7.0 + NEAR_STEP, NEAR_STEP)
    near_away = np.arange(2.6, 16.0 + NEAR_STEP, NEAR_STEP)
    add_grid("near", near_across, near_away, sand, sand_height)
    add_grid("middle", np.arange(-20, 20.05, 0.05), np.arange(16.0, 34.05, 0.05), sand, sand_height)
    add_grid("far", np.arange(-160, 160.5, 0.5), np.arange(34.0, 230.5, 0.5), sand, sand_height)

    before = set(scene.collection.objects)
    parts.build_door()
    stone = make_textured("rock", assets, "rock_face_03", STONE_TILE, (0.78, 0.55, 0.36), 0.9, True)
    for thing in set(scene.collection.objects) - before:
        thing.data.materials[0] = stone
        if abs(thing.location.z - parts.DOOR_HIGH - 0.45) < 0.1:          # the lintel's three stones lie level and close
            thing.location.z = parts.DOOR_HIGH + 0.43
            thing.scale = (1.035, 1.0, 1.04)

    wide, deep = parts.DOOR_HALF + 0.3, parts.DOOR_AWAY + parts.PORTAL_DEPTH
    parts.add_solid("light", [(-wide, deep, -0.3), (wide, deep, -0.3), (wide, deep, parts.DOOR_HIGH + 0.3),
                              (-wide, deep, parts.DOOR_HIGH + 0.3)], [(0, 1, 2, 3)], parts.make_portal())
    # the door's light: low and strong enough to reach the eye's side, so the man's shadow runs long towards the viewer
    parts.add_area((0, parts.DOOR_AWAY - 0.3, 2.6), (0, 0, 0.4), 1700, (0.80, 0.89, 1.0), parts.DOOR_HALF * 1.8, 4.6)
    # the small bright heart of the same light: it throws the man's long dark shadow, sharp at his feet, softer further on
    parts.add_area((0, parts.DOOR_AWAY - 0.35, 2.5), (0, 0, 0.3), 5200, (0.82, 0.90, 1.0), 0.35, 0.8)
    set_sky(assets, 0.55)
    parts.add_sun((0.95, -0.1, 0.24), 1.7, (0.36, 0.52, 1.0), 0.02)          # a low moon from the right draws ripples and dunes
    add_man(assets, which)

    return scene


def main():
    value_list = sys.argv[sys.argv.index("--") + 1:]
    assets, still = Path(value_list[0]).resolve(), Path(value_list[1]).resolve()
    which = value_list[2] if len(value_list) > 2 else "a"
    if which == "none":                                     # the door alone: nobody stands there and nobody has walked
        globals().update(list_prints=lambda: [], add_man=lambda *_given: None)
    if len(value_list) > 5:
        globals().update(MAN_AWAY=float(value_list[5]))
    scene = build(assets, which)
    deepen_the_light()
    add_air(0.0009, mote_count=0)                       # in a still, specks of dust read as dirt on the picture
    scene.cycles.volume_bounces = 0
    scene.cycles.samples = int(value_list[3]) if len(value_list) > 3 else 160
    scene.render.resolution_percentage = int(value_list[4]) if len(value_list) > 4 else 100
    scene.render.filepath = str(still)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
