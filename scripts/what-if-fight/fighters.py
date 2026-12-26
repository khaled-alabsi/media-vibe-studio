"""The two invented fighters: trained bodies of MakeHuman (CC0), their fight clothes cut from those bodies, closed fists,
and how a body is posed from a few numbers. Importing this module empties Blender's scene and switches the add-on on."""

from __future__ import annotations

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

from shapes import make_ball, make_material, make_mesh_object, ramp, smooth

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402  only after the add-on is on

SOURCE_FPS = 24                            # the motions' seconds are counted at this rate
FINGERS = ("index", "middle", "ring", "pinky")
# the source's root, collar and spine turns crease this body's chest into points
BONES_NOT_TAKEN = ("root", "ball_l", "ball_r", "clavicle_l", "clavicle_r", "spine_01", "spine_02", "spine_03")


def load_motions(path: Path) -> dict:
    """Give me the arm moves of `motions.json` as turns."""

    raw = json.loads(path.read_text(encoding="utf-8"))
    rest = {name: Quaternion(value) for name, value in raw["rest"].items()}
    direction = {name: Vector(value) for name, value in raw["direction"].items()}
    moves = {name: [{bone: Quaternion(value) for bone, value in frame.items()} for frame in frame_list]
             for name, frame_list in raw["moves"].items()}

    return {"rest": rest, "direction": direction, "moves": moves}


def sample_motion(motions: dict,
                  name: str,
                  seconds: float) -> dict:
    frame_list = motions["moves"][name]
    place = max(0.0, min(len(frame_list) - 1.001, seconds * SOURCE_FPS * 2))
    low = int(place)

    return {bone: frame_list[low][bone].slerp(frame_list[low + 1][bone], place - low) for bone in frame_list[low]}


def _make_cloth(name: str,
                colour: tuple,
                rough: float = 0.95):
    """A matte woven cloth: soft creases across it, a very fine weave, no shine."""

    material = make_material(name=name, colour=colour, rough=rough)
    tree = material.node_tree
    node = tree.nodes["Principled BSDF"]
    node.inputs["Specular IOR Level"].default_value = 0.12
    coord = tree.nodes.new("ShaderNodeTexCoord")
    weave = tree.nodes.new("ShaderNodeTexNoise")
    weave.inputs["Scale"].default_value = 800
    stretch = tree.nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (1.0, 1.0, 3.5)
    creases = tree.nodes.new("ShaderNodeTexNoise")
    creases.inputs["Scale"].default_value = 4
    creases.inputs["Distortion"].default_value = 0.6
    crease_bump = tree.nodes.new("ShaderNodeBump")
    crease_bump.inputs["Strength"].default_value = 0.35     # stronger creases read as crumpled paper
    crease_bump.inputs["Distance"].default_value = 0.02
    tree.links.new(coord.outputs["Object"], stretch.inputs["Vector"])
    tree.links.new(stretch.outputs["Vector"], creases.inputs["Vector"])
    tree.links.new(creases.outputs["Fac"], crease_bump.inputs["Height"])
    folds = tree.nodes.new("ShaderNodeTexNoise")
    folds.inputs["Scale"].default_value = 5
    shade = tree.nodes.new("ShaderNodeMapRange")
    shade.inputs["From Min"].default_value = 0.3
    shade.inputs["From Max"].default_value = 0.7
    shade.inputs["To Min"].default_value = 0.8
    shade.inputs["To Max"].default_value = 1.1
    mix = tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["A"].default_value = (*colour, 1)
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.2
    bump.inputs["Distance"].default_value = 0.0015
    tree.links.new(crease_bump.outputs["Normal"], bump.inputs["Normal"])
    tree.links.new(coord.outputs["Object"], weave.inputs["Vector"])
    tree.links.new(coord.outputs["Object"], folds.inputs["Vector"])
    tree.links.new(folds.outputs["Fac"], shade.inputs["Value"])
    tree.links.new(shade.outputs[0], mix.inputs["B"])
    tree.links.new(mix.outputs["Result"], node.inputs["Base Color"])
    tree.links.new(weave.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], node.inputs["Normal"])

    return material


def _cut_garment(base,
                 rig,
                 name: str,
                 bones: set,
                 material,
                 low: float,
                 high: float,
                 offset: float,
                 flare: float = 0.0,
                 smooth_steps: int = 2,
                 wrinkle: float = 0.0,
                 keep=None,
                 even_edge: int = 0):
    """A piece of clothing cut from the body's own mesh between two heights and pushed out, so it moves with the body."""

    obj = base.copy()
    bpy.context.scene.collection.objects.link(obj)
    obj.data = base.data.copy()
    obj.name = name
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    group_dict = {group.index: group.name for group in obj.vertex_groups}
    bone_name_set = {bone.name for bone in rig.data.bones}
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    deform = bm.verts.layers.deform.active
    body = obj.vertex_groups.get("body")
    drop_list = []
    for vert in bm.verts:
        weights = vert[deform]
        best = max(((w, group_dict[i]) for i, w in weights.items() if group_dict[i] in bone_name_set), default=(0, ""))[1]
        outside = body is not None and weights.get(body.index, 0) < 0.5
        if outside or best not in bones or (keep and not keep(vert.co)):
            drop_list.append(vert)
    bmesh.ops.delete(bm, geom=drop_list, context="VERTS")
    for level, clear in ((low, "clear_inner"), (high, "clear_outer")):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, level), plane_no=(0, 0, 1), **{clear: True})

    # an edge that follows the body's own faces is ragged: each of its points moves towards the middle of its two neighbours
    for _ in range(even_edge):
        move_dict = {}
        for vert in bm.verts:
            near_list = [edge.other_vert(vert).co for edge in vert.link_edges if edge.is_boundary]
            if len(near_list) == 2:
                move_dict[vert] = vert.co.lerp((near_list[0] + near_list[1]) / 2, 0.5)
        for vert, place in move_dict.items():
            vert.co = place

    # smoothed first and pushed out after, since smoothing draws a mesh inwards and lets the skin through
    inner_list = [vert for vert in bm.verts if not vert.is_boundary]
    bm.normal_update()
    skin_dict = {vert: (vert.co.copy(), vert.normal.copy()) for vert in bm.verts}
    for _ in range(smooth_steps):
        bmesh.ops.smooth_vert(bm, verts=inner_list, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    push_dict = {vert: vert.normal * (offset + flare * smooth((high - vert.co.z) / max(0.01, high - low))) for vert in bm.verts}
    for vert, way in push_dict.items():
        vert.co += way
        place, out = skin_dict[vert]                      # smoothing sinks a round seat under the skin: lift it out
        clear = (vert.co - place).dot(out)
        if clear < offset:
            vert.co += out * (offset - clear)
    for face in bm.faces:
        face.smooth = True
        face.material_index = 0
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for modifier in list(obj.modifiers):
        if modifier.type != "ARMATURE":
            obj.modifiers.remove(modifier)
    finer = obj.modifiers.new("finer", "SUBSURF")
    finer.levels = finer.render_levels = 1
    if not smooth_steps:
        finer.subdivision_type = "SIMPLE"                 # rounding would draw thin fingertips out through the wrap
    if wrinkle:
        fade = obj.vertex_groups.new(name="folds")        # no folds under a belt, so they never poke through it
        for vert in obj.data.vertices:
            fade.add([vert.index], ramp(high - vert.co.z, 0.03, 0.12), "REPLACE")
        noise = bpy.data.textures.new(name, "CLOUDS")
        noise.noise_scale = 0.24                          # wide hanging folds; small ones read as crumpled
        fold = obj.modifiers.new("folds", "DISPLACE")
        fold.texture = noise
        fold.texture_coords = "GLOBAL"
        fold.strength = wrinkle
        fold.mid_level = 0.35                             # folds stand out from the cloth more than into the body
        fold.vertex_group = "folds"

    return obj


def _darken(obj,
            colour: tuple) -> None:
    for slot in obj.material_slots:
        tree = slot.material.node_tree
        for node in tree.nodes:
            if node.type != "BSDF_PRINCIPLED":
                continue
            socket = node.inputs["Base Color"]
            if socket.is_linked:
                mix = tree.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.inputs["B"].default_value = (*colour, 1)
                tree.links.new(socket.links[0].from_socket, mix.inputs["A"])
                tree.links.new(mix.outputs["Result"], socket)
            else:
                socket.default_value = (*colour, 1)


def make_fighter(assets_dir: Path,
                 height: float,
                 macro: dict,
                 skin: str,
                 hair: str,
                 hair_tint: tuple):
    """Give me a body and its rig, grown to `height` metres, with eyes, brows and hair."""

    base = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
    rig = HumanService.add_builtin_rig(base, "game_engine")
    HumanService.set_character_skin(str(assets_dir / skin), base, skin_type="MAKESKIN")

    def add(path, kind):
        return HumanService.add_mhclo_asset(str(assets_dir / path), base, asset_type=kind, subdiv_levels=0,
                                            material_type="GAMEENGINE")

    add("eyes/low-poly/low-poly.mhclo", "Eyes")
    brows = add("eyebrows/eyebrow001/eyebrow001.mhclo", "Eyebrows")
    hair_object = add(hair, "Hair")
    _darken(obj=brows, colour=(0.04, 0.025, 0.015))
    _darken(obj=hair_object, colour=hair_tint)
    for slot in base.material_slots:                      # sweat and rain on the skin
        for node in slot.material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Roughness"].default_value = 0.46
    bpy.context.view_layer.update()
    top = max(vert.co.z for vert in base.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
    rig.scale = (height / top,) * 3
    for polygon in base.data.polygons:
        polygon.use_smooth = True

    return base, rig


def dress(assets_dir: Path,
          base,
          rig,
          style: str) -> None:
    """Put the fight clothes on: `kungfu` (teal trousers, sash, wraps) or `boxer` (ember shorts, boots, gloves)."""

    bones = rig.data.bones
    hip = bones["pelvis"].head_local.z
    knee = bones["calf_l"].head_local.z
    ankle = bones["foot_l"].head_local.z
    legs = {"pelvis", "spine_01", "spine_02", "thigh_l", "thigh_r", "calf_l", "calf_r"}   # the height cut makes the edge
    middle = {"pelvis", "spine_01", "spine_02"}
    feet = {"foot_l", "foot_r", "ball_l", "ball_r", "calf_l", "calf_r"}
    hands = {bone.name for bone in bones if bone.name.startswith(("hand", "index", "middle", "ring", "pinky", "thumb", "lowerarm"))}
    wrist_list = [bones["hand_l"].head_local, bones["hand_r"].head_local]
    finger_list = [bones[f"middle_01_{side}"].head_local - bones[f"hand_{side}"].head_local for side in "lr"]

    def near_wrist(co):                                   # the forearm's end, and the whole hand to the fingertips
        return any((co - wrist).length < (0.25 if (co - wrist).dot(way) > 0.03 * way.length else 0.14)
                   for wrist, way in zip(wrist_list, finger_list))

    waist = hip + 0.10
    shoes = HumanService.add_mhclo_asset(str(assets_dir / "clothes/shoes01/shoes01.mhclo"), base, asset_type="Clothes",
                                         subdiv_levels=1, material_type="GAMEENGINE")
    _darken(obj=shoes, colour=(0.05, 0.045, 0.05))
    black = make_material(name="leather", colour=(0.012, 0.01, 0.012), rough=0.32)    # made after the asset, which clears unused ones
    if style == "kungfu":
        teal = _make_cloth(name="teal", colour=(0.012, 0.17, 0.19))
        _cut_garment(base, rig, "trousers", legs, teal, ankle + 0.03, waist, 0.013, flare=0.075, smooth_steps=10, wrinkle=0.008)
        # a sleeveless top: the bare chest of this body bends into two points and takes hard shadows from the raised fists
        torso = {"pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"}
        _cut_garment(base, rig, "vest", torso, _make_cloth(name="dark_teal", colour=(0.006, 0.065, 0.078)), waist - 0.05,
                     bones["neck_01"].head_local.z - 0.02, 0.012, smooth_steps=8, even_edge=12)
        _cut_garment(base, rig, "sash", middle, _make_cloth(name="sash", colour=(0.02, 0.02, 0.025)), waist - 0.07,
                     waist + 0.004, 0.022, smooth_steps=8)
        _cut_garment(base, rig, "wraps", hands, _make_cloth(name="wrap", colour=(0.55, 0.5, 0.4)), -1.0, 3.0, 0.006,
                     smooth_steps=0, keep=near_wrist)
        return
    ember = _make_cloth(name="ember", colour=(0.6, 0.11, 0.012))
    _cut_garment(base, rig, "shorts", legs, ember, knee + 0.04, waist, 0.014, flare=0.04, smooth_steps=10, wrinkle=0.007)
    _cut_garment(base, rig, "band", middle, _make_cloth(name="band", colour=(0.55, 0.52, 0.47)), waist - 0.05,
                 waist + 0.003, 0.022, smooth_steps=6)
    _cut_garment(base, rig, "bootshafts", feet, black, ankle - 0.01, ankle + 0.19, 0.012, smooth_steps=4)
    glove = make_material(name="glove", colour=(0.55, 0.075, 0.008), rough=0.28)
    for side in ("l", "r"):
        bone = bones[f"hand_{side}"]

        def build_cuff(bm):
            bmesh.ops.create_cone(bm, segments=24, radius1=0.05, radius2=0.058, depth=0.11, cap_ends=True,
                                  matrix=Matrix.Rotation(math.radians(-90), 4, "X"))

        part_list = ((make_ball(0.086, glove, (0.95, 1.3, 1.0), 4), 0.0, 0.078),        # the glove
                     (make_ball(0.036, glove, (1.0, 1.9, 1.0), 3), 0.058, 0.056),       # its thumb, along it
                     (make_mesh_object("cuff", glove, build_cuff), 0.0, -0.02),
                     (make_ball(0.056, black, (1.02, 0.35, 1.02), 3), 0.0, -0.05))      # the cuff's strap
        for part, aside, along in part_list:
            part.parent, part.parent_type, part.parent_bone = rig, "BONE", bone.name
            part.location = (aside, -bone.length + along, 0.0)
            for polygon in part.data.polygons:
                polygon.use_smooth = True


def find_finger_curls(rig) -> dict:
    """The turn of each finger joint that closes the hand, found once from the rest hand: fingertips go to the thumb."""

    bones = rig.data.bones
    curl_dict = {}
    for side in ("l", "r"):
        axis = (bones[f"pinky_01_{side}"].head_local - bones[f"index_01_{side}"].head_local).normalized()
        first = bones[f"middle_01_{side}"]
        thumb = bones[f"thumb_02_{side}"].head_local
        way = first.tail_local - first.head_local

        def reach(sign):
            return (first.head_local + Quaternion(axis, sign * math.radians(85)) @ way - thumb).length

        sign = 1 if reach(1) < reach(-1) else -1
        for finger in FINGERS:
            for joint, degrees in (("01", 72), ("02", 88), ("03", 60)):
                curl_dict[f"{finger}_{joint}_{side}"] = Quaternion(axis, sign * math.radians(degrees))

        # the thumb lies across the outside of the curled index and middle fingers
        first_turn = Quaternion(axis, sign * math.radians(72))
        palm = (first_turn @ way - way).normalized()

        def middle_bone(finger):
            one, two, three = (bones[f"{finger}_{n}_{side}"].head_local for n in ("01", "02", "03"))
            knuckle = one + first_turn @ (two - one)
            return knuckle + Quaternion(axis, sign * math.radians(160)) @ (three - two) * 0.5

        stop_list = [bones[f"index_01_{side}"].head_local + palm * 0.028, middle_bone("index") + palm * 0.022,
                     middle_bone("middle") + palm * 0.02]
        thumb_list = [bones[f"thumb_{n}_{side}"] for n in ("01", "02", "03")]
        before = Quaternion()
        place = thumb_list[0].head_local.copy()
        for bone, stop in zip(thumb_list, stop_list):
            rest_way = bone.tail_local - bone.head_local
            delta = rest_way.normalized().rotation_difference((stop - place).normalized())
            curl_dict[bone.name] = before.inverted() @ delta
            before = delta
            place = place + delta @ rest_way

    return curl_dict


def _make_frame_of(way: Vector,
                   pole: Vector) -> Matrix:
    x = way.normalized()
    y = (pole - x * pole.dot(x)).normalized()

    return Matrix((x, y, x.cross(y))).transposed()


def pose_fighter(fighter: dict,
                 motions: dict,
                 quats: dict,
                 extra: dict,
                 shift: Vector,
                 feet: dict,
                 punch_list: list,
                 look: Vector | None) -> None:
    """Upper body from the source moves with `extra` turns, hips moved by `shift` (world metres), legs solved so each
    ankle stands where `feet[side]` says: (world place, airborne share, knee direction, foot turn). Each punch of
    `punch_list`, (side, world target, share), straightens that arm towards the target."""

    rig, curls = fighter["rig"], fighter["curls"]
    bones = rig.data.bones
    scale = rig.scale.x
    to_local = Matrix.Rotation(-rig.rotation_euler.z, 3, "Z")
    offset = to_local @ shift / scale
    world, turned = {}, {}
    pelvis = bones["pelvis"]
    pelvis_head = pelvis.head_local + offset
    solved = {}

    def solve_leg(side):
        thigh, calf, foot = bones[f"thigh_{side}"], bones[f"calf_{side}"], bones[f"foot_{side}"]
        place, air, pole, foot_turn = feet[side]
        target = to_local @ (place - rig.location) / scale
        swing = world["pelvis"] @ pelvis.matrix_local.to_quaternion().inverted()
        hip = pelvis_head + swing @ (thigh.head_local - pelvis.head_local)
        upper = (calf.head_local - thigh.head_local).length
        lower = (foot.head_local - calf.head_local).length
        reach = target - hip
        far = max(0.05, min(reach.length, upper + lower - 0.002))
        way = reach.normalized()
        bend = math.acos(max(-1, min(1, (upper * upper + far * far - lower * lower) / (2 * upper * far))))
        out = (pole - way * pole.dot(way)).normalized()
        knee = hip + (way * math.cos(bend) + out * math.sin(bend)) * upper
        ankle = knee + (hip + way * far - knee).normalized() * lower
        forward = Vector((0, -1, 0))
        for bone, head, tail in ((thigh, hip, knee), (calf, knee, ankle)):
            rest_way = (calf.head_local - thigh.head_local) if bone == thigh else (foot.head_local - calf.head_local)
            matrix = _make_frame_of(way=tail - head, pole=out) @ _make_frame_of(way=rest_way, pole=forward).transposed()
            solved[bone.name] = matrix.to_quaternion() @ bone.matrix_local.to_quaternion()
        flat = foot_turn @ foot.matrix_local.to_quaternion()
        follow = solved[calf.name] @ calf.matrix_local.to_quaternion().inverted() @ foot.matrix_local.to_quaternion()
        solved[foot.name] = flat.slerp(follow, air)

    for bone in sorted(bones, key=lambda one: len(one.parent_recursive)):
        name = bone.name
        key = name.lower()
        rest = bone.matrix_local.to_quaternion()
        parent = bone.parent
        before = turned.get(parent.name, Quaternion()) if parent else Quaternion()
        turned[name] = before @ extra.get(key, Quaternion())
        carried = world[parent.name] @ parent.matrix_local.to_quaternion().inverted() @ rest if parent else rest
        if name in ("thigh_l", "thigh_r") and name not in solved:
            solve_leg(name[-1])
        if name in solved:
            wanted = solved[name]
        elif name in curls:
            wanted = world[parent.name] @ parent.matrix_local.to_quaternion().inverted() @ curls[name] @ rest
        elif key in quats and key in motions["rest"] and key not in BONES_NOT_TAKEN:
            mine = (bone.tail_local - bone.head_local).normalized()
            align = Quaternion()
            if key.startswith(("upperarm", "lowerarm")):
                align = mine.rotation_difference(motions["direction"][key])
            wanted = turned[name] @ quats[key] @ motions["rest"][key].inverted() @ align @ rest
        else:
            wanted = turned[name] @ before.inverted() @ carried if parent else rest
        for side, target, share in punch_list:            # the whole arm straightens towards a place in the world
            if share <= 0 or key not in (f"upperarm_{side}", f"lowerarm_{side}", f"hand_{side}"):
                continue
            if key.startswith("hand"):
                wanted = wanted.slerp(carried, share)
            else:
                shoulder = rig.location + to_local.inverted() @ (bones[f"upperarm_{side}"].head_local * scale + offset * scale)
                way = (to_local @ (target - shoulder)).normalized()
                mine = (bone.tail_local - bone.head_local).normalized()
                wanted = wanted.slerp(mine.rotation_difference(way) @ rest, share)
        if look is not None and key in ("neck_01", "head"):       # the eyes stay on the opponent
            gaze = Vector((0, -1, 0)).rotation_difference((to_local @ look).normalized()) @ rest
            wanted = gaze if key == "head" else wanted.slerp(gaze, 0.45)
        world[name] = wanted
        basis = rest.inverted() @ wanted if not parent else \
            (parent.matrix_local.to_quaternion().inverted() @ rest).inverted() @ world[parent.name].inverted() @ wanted
        rig.pose.bones[name].rotation_mode = "QUATERNION"
        rig.pose.bones[name].rotation_quaternion = basis
    rig.pose.bones["pelvis"].location = pelvis.matrix_local.to_3x3().inverted() @ offset


def find_joint(fighter: dict,
               bone: str) -> Vector:

    return fighter["rig"].matrix_world @ fighter["rig"].pose.bones[bone].head
