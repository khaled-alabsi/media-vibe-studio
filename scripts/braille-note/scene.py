"""A white sheet with raised braille dots beside a printed newspaper on a wooden table, rendered with Cycles.

    .venv/bin/python scripts/braille-note/fetch_assets.py <models folder>
    blender -b -P scripts/braille-note/scene.py -- <models folder> <newspaper picture> <out folder> <samples> <picture> [<picture> ...]

Pictures: note-000 to note-100 (how far the dots have come up, in percent: at 0 the sheet looks empty in flat daylight, at 100 the light lies
low across it and every dot throws its shadow), news (note-000 twice as large, for the near view of the news item), lamp (one pool of lamp light on the note, the table round it in the dark).
One unit is one centimetre. The table: Poly Haven, CC0. The sheet is this file's own.
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

ASSETS, NEWSPAPER, OUT, SAMPLES, *PICTURE_LIST = sys.argv[sys.argv.index("--") + 1:]
ASSETS, NEWSPAPER, OUT = Path(ASSETS).resolve(), Path(NEWSPAPER).resolve(), Path(OUT).resolve()
WIDTH, HEIGHT = 1206, 2144                                   # larger than the frame, since the tool's camera goes nearer
LINE_LIST = ["a little", "island", "of joy"]                 # her own words, from the sentence the video opens on
# The dots of each letter, numbered as in braille: 1 2 3 down the left side of the cell, 4 5 6 down the right side.
LETTER_DICT = {"a": "1", "b": "12", "c": "14", "d": "145", "e": "15", "f": "124", "g": "1245", "h": "125", "i": "24", "j": "245",
               "k": "13", "l": "123", "m": "134", "n": "1345", "o": "135", "p": "1234", "q": "12345", "r": "1235", "s": "234", "t": "2345",
               "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456", "z": "1356", " ": ""}
SHEET_WIDE, SHEET_DEEP, SHEET_LEFT, SHEET_NEAR = 11.2, 16.0, -5.0, -5.3
DOT_STEP, CELL_STEP, LINE_STEP = 0.47, 1.22, 2.15            # larger than real braille, so a phone shows each dot
DOT_WIDE, DOT_HIGH = 0.20, 0.075
PAPER_WIDE = 46.0
PAGE_LIST = [(0.55, 0.30, 0.5), (0.20, 0.45, -0.3), (0.38, 0.12, 0.2), (0, 0, 0)]        # how far each page sticks out to the right, to the near side, and how it is turned
ITEM_SHARE, ITEM_PLACE = (0.896, 0.775), (0.9, 14.2)      # where the news item stands on the paper's picture, and where it lies on the table


def find_shader(material):
    return next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")


def make_picture_material(name, picture_dict, tile):
    """Give me a material from pictures of a surface, one picture every `tile` units; with no `tile` the picture fills the thing once."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    place, scale = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    if tile:
        scale.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
    links.new(place.outputs["Object" if tile else "UV"], scale.inputs["Vector"])

    for kind, path in picture_dict.items():
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        links.new(scale.outputs["Vector"], node.inputs["Vector"])
        if kind == "Diffuse":
            links.new(node.outputs["Color"], shader.inputs["Base Color"])
            continue
        node.image.colorspace_settings.name = "Non-Color"
        if kind == "Rough":
            links.new(node.outputs["Color"], shader.inputs["Roughness"])
        else:
            bump = nodes.new("ShaderNodeNormalMap")
            links.new(node.outputs["Color"], bump.inputs["Color"])
            links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    return material


def make_paper():
    """Give me thick cream paper with fine fibres and the pale stains of age."""
    material = bpy.data.materials.new("paper")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = find_shader(material)
    shader.inputs["Roughness"].default_value = 0.85
    spot, stain, tone = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB")
    stain.inputs["Scale"].default_value, stain.inputs["Detail"].default_value = 0.28, 5.0
    tone.color_ramp.elements[0].position, tone.color_ramp.elements[0].color = 0.32, (0.70, 0.60, 0.44, 1)
    tone.color_ramp.elements[1].position, tone.color_ramp.elements[1].color = 0.62, (0.83, 0.78, 0.67, 1)
    links.new(spot.outputs["Object"], stain.inputs["Vector"])
    links.new(stain.outputs["Fac"], tone.inputs["Fac"])
    links.new(tone.outputs["Color"], shader.inputs["Base Color"])
    place, fibre, bump = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    fibre.inputs["Scale"].default_value, fibre.inputs["Detail"].default_value = 9.0, 9.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.02
    links.new(place.outputs["Object"], fibre.inputs["Vector"])
    links.new(fibre.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    return material


def list_dots():
    """Where each dot stands on the sheet, from its left edge and its near edge, in reading order."""
    dot_list = []
    for row, line in enumerate(LINE_LIST):
        for column, letter in enumerate(line):
            for dot in LETTER_DICT[letter]:
                side, down = divmod(int(dot) - 1, 3)
                dot_list.append((1.35 + column * CELL_STEP + side * DOT_STEP, SHEET_DEEP - 3.4 - row * LINE_STEP - down * DOT_STEP))

    return dot_list


def add_sheet(risen):
    """Lay the sheet on the table, its dots `risen` from 0 (flat) to 1; they come up one after the other, in reading order."""
    across_count, deep_count = 1100, 1400
    across, deep = np.meshgrid(np.linspace(0, SHEET_WIDE, across_count), np.linspace(0, SHEET_DEEP, deep_count))
    fold = 0.10 * np.exp(-((deep - SHEET_DEEP * 0.36) / 0.10) ** 2)                      # it was folded once to be passed on
    climb = np.clip((deep - 3.5) / 6.5, 0, 1)                                             # its far part lies on the newspaper
    handled = 0.022 * (np.sin(across * 1.9 + 1.3 * np.sin(deep * 0.9)) + np.sin(deep * 1.6 - across * 0.7 + 1.1 * np.sin(across * 1.3)))   # it has been in somebody's hands
    high = 0.12 + 0.50 * climb ** 2 * (3 - 2 * climb) + fold + handled + 0.10 *((across / SHEET_WIDE - 0.5) ** 2 * 4) * (deep / SHEET_DEEP) ** 2 + 0.05 * np.sin(across * 0.5 + deep * 0.33)
    dot_list = list_dots()
    for index, (x, y) in enumerate(dot_list):
        share = min(1.0, max(0.0, risen * 1.35 - 0.35 * index / len(dot_list)))
        near = np.hypot(across - x, deep - y) / DOT_WIDE
        high += DOT_HIGH * share * (0.5 + 0.5 * np.cos(np.minimum(near, 1) ** 1.35 * math.pi))        # a round dome with a soft foot

    point_array = np.stack([across + SHEET_LEFT, deep + SHEET_NEAR, high], axis=-1).reshape(-1, 3)
    corner = (np.arange(deep_count - 1)[:, None] * across_count + np.arange(across_count - 1)[None, :]).reshape(-1)
    face_array = np.stack([corner, corner + 1, corner + across_count + 1, corner + across_count], axis=-1)
    mesh = bpy.data.meshes.new("sheet")
    mesh.vertices.add(len(point_array))
    mesh.vertices.foreach_set("co", point_array.ravel())
    mesh.loops.add(face_array.size)
    mesh.loops.foreach_set("vertex_index", face_array.ravel())
    mesh.polygons.add(len(face_array))
    mesh.polygons.foreach_set("loop_start", np.arange(0, face_array.size, 4))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(face_array), dtype=bool))
    mesh.update(calc_edges=True)
    mesh.materials.append(make_paper())
    sheet = bpy.data.objects.new("sheet", mesh)
    bpy.context.collection.objects.link(sheet)
    thick = sheet.modifiers.new("thick", "SOLIDIFY")
    thick.thickness = 0.03
    sheet.rotation_euler = Euler((0, 0, math.radians(-5)))


def add_table():
    folder = ASSETS / "oak_veneer_01"
    picture_dict = {kind: folder / f"{kind}.jpg" for kind in ("Diffuse", "Rough", "nor_gl")}
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 20, 0))
    bpy.context.object.data.materials.append(make_picture_material(name="table", picture_dict=picture_dict, tile=70))


def add_newspaper():
    """Lay the newspaper's pages behind the sheet, one over the other and none quite in line, so that the news item at `ITEM_SHARE` of the
    upper page's picture stands above the sheet."""
    image = bpy.data.images.load(str(NEWSPAPER))
    deep = PAPER_WIDE * image.size[1] / image.size[0]
    across_share, down_share = ITEM_SHARE
    material = make_picture_material(name="newspaper", picture_dict={"Diffuse": NEWSPAPER}, tile=None)
    find_shader(material).inputs["Roughness"].default_value = 0.9
    for index, (right, near, turned) in enumerate(PAGE_LIST):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=240, y_subdivisions=240, size=1)
        page = bpy.context.object
        for corner in page.data.vertices:
            x, y = (corner.co.x + 0.5 - across_share) * PAPER_WIDE, (corner.co.y - 0.5 + down_share) * deep
            to_edge = min((0.5 - corner.co.x) * PAPER_WIDE, (corner.co.y + 0.5) * deep)
            loose = math.exp(-to_edge / 1.1) * (0.03 + 0.012 * index) * (1 + math.sin((x + y) * 0.8 + index * 0.5))   # the edges of old pages do not lie flat
            corner.co = (x, y, 0.06 + 0.07 * index + 0.03 * math.sin(x * 0.45) + 0.03 * math.sin(y * 0.4 + 1) + loose)
        for face in page.data.polygons:
            face.use_smooth = True
        page.location, page.rotation_euler = (ITEM_PLACE[0] + right, ITEM_PLACE[1] - near, 0), Euler((0, 0, math.radians(4 + turned)))
        page.data.materials.append(material)
        page.modifiers.new("thick", "SOLIDIFY").thickness = 0.015


def add_light(kind, place, target, power, size, colour):
    bpy.ops.object.light_add(type=kind, location=place)
    light = bpy.context.object
    light.rotation_euler = (Vector(target) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
    light.data.energy, light.data.color = power, colour
    if kind == "AREA":
        light.data.size = size
    else:
        light.data.shadow_soft_size, light.data.spot_size, light.data.spot_blend = size, math.radians(39), 0.6


def light_table(risen, is_lamp):
    """Flat daylight from above at first; then the window's light sinks until it lies low across the sheet; for the lamp, one spot alone."""
    world = bpy.data.worlds.new("room")
    bpy.context.scene.world = world
    world.use_nodes = True
    back = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    back.inputs["Color"].default_value = (0.80, 0.88, 1.0, 1)
    back.inputs["Strength"].default_value = 0.012 if is_lamp else 0.75 - 0.57 * risen
    if is_lamp:
        add_light(kind="SPOT", place=(-19, 9, 17), target=(0.4, 1.4, 0), power=26000, size=0.5, colour=(1.0, 0.72, 0.42))
        return
    high = 60 - 44 * risen
    add_light(kind="AREA", place=(-46, 14, high), target=(0, 2, 0), power=30000 + 42000 * risen, size=16 - 10 * risen, colour=(1.0, 0.93 - 0.09 * risen, 0.82 - 0.20 * risen))


def set_camera():
    place, target = Vector((0.4, -17.5, 27.0)), Vector((0.6, 5.4, 0))
    camera = bpy.data.cameras.new("camera")
    thing = bpy.data.objects.new("camera", camera)
    bpy.context.collection.objects.link(thing)
    thing.location, thing.rotation_euler = place, (target - place).to_track_quat("-Z", "Y").to_euler()
    camera.lens, camera.sensor_fit, camera.sensor_height = 43, "VERTICAL", 36
    camera.dof.use_dof = True
    camera.dof.focus_distance, camera.dof.aperture_fstop = (Vector((0, 3, 0)) - place).length, 0.35
    bpy.context.scene.camera = thing


def draw_picture(picture):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    is_lamp = picture == "lamp"
    risen = {"lamp": 1.0, "news": 0.0}[picture] if picture in ("lamp", "news") else int(picture.removeprefix("note-")) / 100
    add_table()
    add_newspaper()
    add_sheet(risen=risen)
    light_table(risen=risen, is_lamp=is_lamp)
    set_camera()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = int(SAMPLES), True
    scene.cycles.device = "CPU"
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = (200 if picture == "news" else 100) if int(SAMPLES) >= 100 else 45
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 94
    scene.render.filepath = str(OUT / f"{picture}.jpg")
    bpy.ops.render.render(write_still=True)
    print("drawn", scene.render.filepath, flush=True)


for wanted in PICTURE_LIST:
    draw_picture(picture=wanted)
