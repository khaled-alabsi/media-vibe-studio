"""The place of the fight: a yard at night in the rain, its photographed surfaces (Poly Haven, CC0), lanterns, lights and
haze."""

from __future__ import annotations

import random
from pathlib import Path

import bmesh
import bpy

from shapes import copy_shape, link_object, make_ball, make_box, make_light, make_material, make_mesh_object

RAIN_PERIOD_S = 4.0                        # each sheet of rain is this many metres high, so it wraps without a gap
RAIN_SPEEDS = (5.0, 6.0, 7.0)              # metres a second: whole numbers, so the rain repeats with the ready stance


def _make_photo_surface(textures_dir: Path,
                        name: str,
                        stem: str,
                        wet: float = 0.0,
                        tone: float = 1.0):
    """A photographed surface with its bumps; `wet` lays water on it in patches."""

    material = make_material(name=name, colour=(0.2, 0.2, 0.2))
    tree = material.node_tree
    node = tree.nodes["Principled BSDF"]
    coord = tree.nodes.new("ShaderNodeTexCoord")

    def picture(kind, is_colour):
        texture = tree.nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(str(textures_dir / f"{stem}_{kind}.jpg"))
        texture.image.colorspace_settings.name = "sRGB" if is_colour else "Non-Color"
        tree.links.new(coord.outputs["UV"], texture.inputs["Vector"])
        return texture

    darken = tree.nodes.new("ShaderNodeMix")
    darken.data_type = "RGBA"
    darken.blend_type = "MULTIPLY"
    darken.inputs["Factor"].default_value = 1.0
    darken.inputs["B"].default_value = (tone, tone, tone, 1)
    tree.links.new(picture("diff", True).outputs["Color"], darken.inputs["A"])
    tree.links.new(darken.outputs["Result"], node.inputs["Base Color"])
    normal = tree.nodes.new("ShaderNodeNormalMap")
    normal.inputs["Strength"].default_value = 1.3
    tree.links.new(picture("nor_gl", False).outputs["Color"], normal.inputs["Color"])
    tree.links.new(normal.outputs["Normal"], node.inputs["Normal"])
    rough = picture("rough", False)
    if not wet:
        tree.links.new(rough.outputs["Color"], node.inputs["Roughness"])
        return material
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.9
    tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    pool = tree.nodes.new("ShaderNodeMapRange")
    pool.inputs["From Min"].default_value = 0.47
    pool.inputs["From Max"].default_value = 0.56
    pool.inputs["To Min"].default_value = 1.0 - wet
    pool.inputs["To Max"].default_value = 0.03
    tree.links.new(noise.outputs["Fac"], pool.inputs["Value"])
    shine = tree.nodes.new("ShaderNodeMath")
    shine.operation = "MULTIPLY"
    tree.links.new(rough.outputs["Color"], shine.inputs[0])
    tree.links.new(pool.outputs[0], shine.inputs[1])
    tree.links.new(shine.outputs[0], node.inputs["Roughness"])
    flat = tree.nodes.new("ShaderNodeMapRange")
    flat.inputs["From Min"].default_value = 0.47
    flat.inputs["From Max"].default_value = 0.56
    flat.inputs["To Min"].default_value = 1.3
    flat.inputs["To Max"].default_value = 0.05
    tree.links.new(noise.outputs["Fac"], flat.inputs["Value"])
    tree.links.new(flat.outputs[0], normal.inputs["Strength"])

    return material


def build_yard(textures_dir: Path) -> None:
    paving = _make_photo_surface(textures_dir=textures_dir, name="paving", stem="cobblestone_floor_08", wet=0.55, tone=0.5)
    brick = _make_photo_surface(textures_dir=textures_dir, name="brick", stem="brick_wall_006", tone=0.33)
    planks = _make_photo_surface(textures_dir=textures_dir, name="planks", stem="weathered_planks", tone=0.4)
    stone = make_material(name="coping", colour=(0.025, 0.025, 0.03), rough=0.3)

    def build_floor(bm):
        layer = bm.loops.layers.uv.active
        verts = [bm.verts.new((x, y, 0)) for x, y in ((-12, -12), (12, -12), (12, 12), (-12, 12))]
        for loop in bm.faces.new(verts).loops:
            loop[layer].uv = (loop.vert.co.x / 2.2, loop.vert.co.y / 2.2)

    make_mesh_object(name="floor", material=paving, build=build_floor)
    for x in (-3.9, 3.9):                                  # the back wall, open in the middle onto a passage
        make_box((x, 4.6, 1.6), (5.4, 0.45, 3.2), brick)
        make_box((x, 4.6, 3.3), (5.6, 0.6, 0.18), stone)
    make_box((0, 4.6, 3.0), (2.5, 0.5, 0.45), brick)
    make_box((0, 4.6, 3.32), (2.7, 0.62, 0.18), stone)
    make_box((0, 9.5, 2.0), (6, 0.4, 4.0), brick)
    make_box((-0.95, 7.0, 1.3), (0.12, 0.12, 2.6), planks)
    make_box((0.5, 9.25, 1.15), (1.5, 0.14, 2.3), planks)
    for side in (-1, 1):
        make_box((side * 5.6, 0.8, 1.6), (0.45, 8.0, 3.2), brick)
        make_box((side * 2.95, 3.0, 1.35), (0.34, 0.34, 2.7), planks)          # posts of a lean-to
        make_box((side * 4.2, 2.85, 2.82), (3.0, 1.4, 0.12), planks)
        for height in (0.32, 0.9):
            make_box((side * 4.4, 3.7, height), (0.85, 0.7, 0.55), planks, bevel=0.04, uv_size=0.9)
        lamp_at = (side * 2.6, 3.9, 2.25)
        paper = make_ball(0.17, make_material(name="lantern", colour=(1.0, 0.36, 0.08), rough=0.6, emit=3.2), (1, 1, 1.3), 3)
        paper.location = lamp_at
        lid = make_box((lamp_at[0], lamp_at[1], lamp_at[2] + 0.27), (0.2, 0.2, 0.05), stone)
        paper.visible_shadow = lid.visible_shadow = False   # its own light throws a huge black shape on the wall
        make_light("POINT", 45, (1.0, 0.42, 0.12), (lamp_at[0], lamp_at[1] - 0.35, lamp_at[2]), (0, 0, 0))
    make_light("POINT", 70, (0.25, 0.45, 1.0), (0.8, 7.4, 2.4), (0, 0, 0))     # moonlight down the passage

    # the houses behind the yard, so the upper frame is no empty sky: two heights, a few windows lit
    glow = make_material(name="window", colour=(1.0, 0.55, 0.2), rough=0.5, emit=0.9)
    dim = make_material(name="shutter", colour=(0.05, 0.08, 0.14), rough=0.25, emit=0.25)
    for at_x, wide, high, deep in ((-5.2, 5.0, 7.0, 10.4), (0.2, 4.6, 5.4, 11.2), (5.0, 4.6, 8.0, 10.8)):
        make_box((at_x, deep, high / 2), (wide, 0.4, high), brick)
        make_box((at_x, deep - 0.1, high + 0.12), (wide + 0.3, 0.7, 0.24), stone)
        for column in range(3):
            for level in range(int((high - 3.4) / 1.3) + 1):
                place = (at_x + (column - 1) * 1.35, deep - 0.22, 3.9 + level * 1.3)
                if place[2] + 0.5 > high:
                    continue
                make_box(place, (0.55, 0.06, 0.8), glow if random.random() < 0.22 else dim, bevel=0)
                make_box((place[0], place[1] - 0.05, place[2] - 0.46), (0.7, 0.16, 0.07), stone)
    make_light("AREA", 110, (0.3, 0.45, 0.9), (0.0, 6.5, 7.5), (0, 11, 3.5), size=4.0)     # the night sky on their fronts

    world = bpy.data.worlds.new("night")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value = (0.006, 0.012, 0.03, 1)
    back.inputs["Strength"].default_value = 1.0

    def build_cube(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(13, 17, 5), verts=bm.verts)

    haze = bpy.data.materials.new("haze")
    haze.use_nodes = True
    tree = haze.node_tree
    tree.nodes.remove(tree.nodes["Principled BSDF"])
    volume = tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Density"].default_value = 0.028
    volume.inputs["Color"].default_value = (0.55, 0.65, 0.85, 1)
    tree.links.new(volume.outputs["Volume"], tree.nodes["Material Output"].inputs["Volume"])
    make_mesh_object(name="haze", material=haze, build=build_cube).location = (0, 1.5, 2.4)


def build_fighter_lights() -> list:
    """The lights on the two, and give me the two face lights, which follow their heads."""

    make_light("AREA", 85, (1.0, 0.76, 0.52), (-2.4, -2.6, 3.3), (0, 0, 0.9), size=0.9)          # the key
    make_light("SPOT", 420, (0.35, 0.6, 1.0), (-2.3, 2.3, 2.9), (-0.55, 0, 1.2), angle=55)       # a rim behind each
    make_light("SPOT", 420, (1.0, 0.5, 0.2), (2.3, 2.3, 2.9), (0.55, 0, 1.25), angle=55)
    make_light("AREA", 16, (0.45, 0.6, 1.0), (2.5, -3.0, 1.2), (0, 0, 0.8), size=2.5)
    # on the tall one's back and shoulder: seen from behind him, his dark skin is lost against the dark wall without it
    make_light("AREA", 60, (0.55, 0.72, 1.0), (3.1, -1.1, 2.7), (0.6, 0, 1.25), size=0.7)
    # a soft light on each face, aimed again at every picture: the tall one's darker skin takes more
    short_face = make_light("SPOT", 35, (1.0, 0.84, 0.68), (1.5, -1.6, 2.1), (-0.5, 0, 1.55), angle=24)
    tall_face = make_light("SPOT", 130, (1.0, 0.84, 0.68), (-1.5, -1.6, 2.2), (0.5, 0, 1.75), angle=24)

    return [short_face, tall_face]


def build_rain() -> list:
    """Sheets of falling streaks, each two periods tall so it can wrap without a gap; give me (sheet, speed) pairs."""

    material = make_material(name="rain", colour=(0.5, 0.62, 0.85), rough=0.2, emit=0.4, alpha=0.14)

    def build_streak(bm):
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.0016, 0.0016, 0.1), verts=bm.verts)

    shape = make_mesh_object(name="streak", material=material, build=build_streak)
    shape.hide_render = shape.hide_viewport = True
    sheet_list = []
    for speed in RAIN_SPEEDS:
        sheet = link_object(bpy.data.objects.new("rain", None))
        for _ in range(420):
            x, y, z = random.uniform(-4, 4), random.uniform(0.3, 6), random.uniform(0, RAIN_PERIOD_S)   # none near the camera
            for level in (z, z + RAIN_PERIOD_S):
                drop = copy_shape(shape=shape, size=1.0, parent=sheet)
                drop.location = (x, y, level)
        sheet_list.append((sheet, speed))

    return sheet_list


def move_rain(sheet_list: list,
              t: float) -> None:
    for sheet, speed in sheet_list:
        sheet.location.z = -((t * speed) % RAIN_PERIOD_S)
