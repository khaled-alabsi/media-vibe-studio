"""Write `motions.json`: the two arm moves the fight takes from Quaternius' Universal Animation Library (CC0, a free download
from quaternius.com that has no fixed address), as turns of each bone, so the 7 MB file is needed only here.

    blender --background --python export_motions.py -- <UAL1_Standard.glb>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

MOVE_NAMES = ("Punch_Jab", "Hit_Chest")
# the bones whose turns the fight takes: the arms, neck and head; the legs and the spine are posed by the fight itself
BONE_PREFIXES = ("upperarm", "lowerarm", "hand", "neck", "head", "spine", "thigh", "calf", "foot", "pelvis")
STEPS_PER_FRAME = 2                        # half frames, so that slow motion stays smooth
DIGITS = 4                                 # a ten thousandth of a turn's part is far under what a picture shows


def _round_list(values) -> list[float]:

    return [round(value, DIGITS) for value in values]


def read_moves(path: Path) -> dict:
    """Give the rest turn and direction of each bone, and the bones' turns at each half frame of each move."""

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    scene = bpy.context.scene
    rig = next(obj for obj in bpy.data.objects if obj.type == "ARMATURE")
    world = rig.matrix_world.to_quaternion()
    bone_list = [bone for bone in rig.data.bones if bone.name.lower().startswith(BONE_PREFIXES)]
    rest_dict = {bone.name.lower(): _round_list(world @ bone.matrix_local.to_quaternion()) for bone in bone_list}
    direction_dict = {bone.name.lower(): _round_list(world @ (bone.tail_local - bone.head_local).normalized())
                      for bone in bone_list}
    move_dict = {}
    for name in MOVE_NAMES:
        action = next(one for one in bpy.data.actions if one.name.split(".")[0].startswith(name))
        rig.animation_data_create()
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        first, last = action.frame_range
        frame_list = []
        for step in range(int((last - first) * STEPS_PER_FRAME) + 1):
            at = first + step / STEPS_PER_FRAME
            scene.frame_set(int(at), subframe=at - int(at))
            pose_dict = {bone.name.lower(): _round_list(world @ rig.pose.bones[bone.name].matrix.to_quaternion())
                         for bone in bone_list}
            frame_list.append(pose_dict)
        move_dict[name] = frame_list

    return {"rest": rest_dict, "direction": direction_dict, "moves": move_dict}


def main() -> None:
    source_path = Path(sys.argv[sys.argv.index("--") + 1])
    out_path = Path(__file__).resolve().parent / "motions.json"
    out_path.write_text(json.dumps(read_moves(path=source_path), separators=(",", ":")), encoding="utf-8")
    print("wrote", out_path, out_path.stat().st_size, "bytes")


main()
