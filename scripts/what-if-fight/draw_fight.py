"""Draw the clips of a fight for the Studio's `duel_fight` tool: the two standing ready in a loop, and one clip for each
blow of a fight list, so that one changed blow is drawn again alone.

    BLENDER_USER_RESOURCES=.cache/what-if-fight/blender-user blender --background --python scripts/what-if-fight/draw_fight.py -- \
        <fight.json> <out folder> [--percent 100] [--only stance,<id>,...] [--stills <id>@hit,<id>@1.2,stance@0]

Run `fetch_assets.py` once before. A fight list is `{"blows": [{"id", "by": "sparrow"|"tower", "attack", "answer",
"camera", "impact_camera", "after_camera", "slow": true|false, "hurts": true|false, "replay": true|false}]}`; the attacks and answers are those of
`moves.py`, the cameras `side`, `low`, `leg`, `face` and `orbit`. A blow with `"hurts": true` leaves the one it hits with a
hurt front leg: every clip from then on stands him that way, and the clip `stance_hurt` is the two standing ready after it. Written beside the clips: `clips.json`, each clip's `hit_at`, `done_at`
and length, which the project's `duel_fight` data takes.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import effects  # noqa: E402  the scripts beside this one, found once its folder is on the path
import fighters  # noqa: E402  empties the scene and switches the add-on on, so it comes before the yard
import moves  # noqa: E402
import shapes  # noqa: E402
import yard  # noqa: E402

CACHE = HERE.parents[1] / ".cache" / "what-if-fight"
FPS = 24
TAIL_S = 0.25                  # the tool never shows a clip's last quarter second: a seek there can hang a browser
# slow motion as (seconds of the action before the blow, after it, the pace): short at the blow itself, long in a replay
SLOW_MOMENT, SLOW_REPLAY = (0.1, 0.12, 0.2), (0.3, 0.4, 0.3)
HIT_SOUNDS = {"head": "head", "chin": "head", "belly": "body", "shin": "leg", "thigh": "leg"}   # by the part a blow meets
FALL_AFTER_S = 0.65            # a knee is on the ground this long after the blow that puts the other down
PORTRAITS = {"portrait_sparrow": "sparrow", "portrait_tower": "tower"}     # stills of one fighter's head and shoulders
STILL_SIZES = {"faceoff": (1080, 1389)}     # 7:9, the shape `duel_poster.contract.json` asks of the drawing on its back
TAKEN_AFTER_S = 0.55           # the one hit has visibly taken a blow this long after it arrived
RANDOM_SEED = 11
SAMPLES = 24
CAMERA_GLIDE_FRAMES = 10        # the camera of a blow glides over this many pictures to both sides
FEINT_AT = Vector((0.0, 0.0, 1.55))     # a feint between blows goes to the middle between the two, at the height of a head
# who is who: the side each faces, the height, the bend of the hips in the stance, how far the hand joint stands behind the fist
CAST = {
    "sparrow": {"forward": 1, "home_x": -0.58, "height": 1.71, "hip": -0.085, "fist_m": 0.085, "style": "kungfu",
                "skin": "skins/young_caucasian_male/young_caucasian_male.mhmat", "hair": "hair/short02/short02.mhclo",
                "hair_tint": (0.62, 0.3, 0.13),
                "macro": {"gender": 1.0, "age": 0.57, "muscle": 0.68, "weight": 0.56, "proportions": 0.8, "height": 0.5,
                          "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}},
    "tower": {"forward": -1, "home_x": 0.58, "height": 1.93, "hip": -0.09, "fist_m": 0.15, "style": "boxer",
              "skin": "skins/middleage_african_male/middleage_african_male.mhmat", "hair": "hair/afro01/afro01.mhclo",
              "hair_tint": (0.12, 0.07, 0.045),
              "macro": {"gender": 1.0, "age": 0.57, "muscle": 0.88, "weight": 0.57, "proportions": 0.8, "height": 0.8,
                        "cupsize": 0.5, "firmness": 0.5, "race": {"asian": 0.0, "caucasian": 0.0, "african": 1.0}}},
}
LEAD_HOME, REAR_HOME = (0.14, 0.14), (-0.28, -0.17)        # each foot's place in the stance: forward, to the side
HURT_DRIVE = 0.75              # one with a hurt front leg steps only this much of the way into a blow that misses
HURT_LEAD_STEP = 0.4           # and moves his front foot only this much of a blow's step
STANCE_NAMES = ("stance", "stance_hurt")     # the two standing ready, before and after a leg is hurt


def find_hurt_names(blow_list: list) -> dict:
    """Give me, for each blow's id, who is hurt as its clip starts and as it ends: a blow with `"hurts": true` leaves the
    one it hits hurt from then on. The entry `None` holds who is hurt after the last blow."""

    hurt_dict, hurt = {}, frozenset()
    for blow in blow_list:
        before = hurt
        if blow.get("hurts"):
            hurt = hurt | {name for name in CAST if name != blow["by"]}
        hurt_dict[blow["id"]] = (before, hurt)
    hurt_dict[None] = (hurt, hurt)

    return hurt_dict


def find_slow_window(blow: dict) -> tuple | None:
    """Give me the slow motion of a blow's clip: a replay's long one, a `slow` blow's short one, or none."""

    if blow.get("replay"):
        return SLOW_REPLAY

    return SLOW_MOMENT if blow.get("slow") else None


def find_film_second(action_second: float,
                     contact: float,
                     window: tuple | None) -> float:
    """Give me the second of the clip at which the action reaches `action_second`."""

    if window is None:
        return action_second
    before, after, rate = window
    start, end = contact - before, contact + after
    slowed = max(0.0, min(action_second, end) - start)

    return action_second + slowed * (1 / rate - 1)


def find_action_second(film_second: float,
                       contact: float,
                       window: tuple | None) -> float:
    if window is None:
        return film_second
    before, after, rate = window
    start = contact - before
    slow_film_s = (before + after) / rate
    if film_second <= start:
        return film_second
    if film_second <= start + slow_film_s:
        return start + (film_second - start) * rate

    return contact + after + (film_second - start - slow_film_s)


def has_contact(answer: dict) -> bool:
    """Say whether the blow touches the other: where it was thrown at, or the guard that stops it."""

    return answer["lands"] or "meets" in answer


class Fight:
    def __init__(self,
                 hurt_dict: dict):

        self.hurt_dict = hurt_dict
        self.shot, self.last_shot, self.last_view = None, None, None      # the camera's shot now, and what the last frame held
        self.room_dict = {}                                               # by frame: what the camera glides by (`plan_camera`)
        self.hit_shift_dict = {}                                          # by frame: how far the hit one was pushed
        random.seed(RANDOM_SEED)
        self.motions = fighters.load_motions(HERE / "motions.json")
        self.fighter_dict = {}
        for name, cast in CAST.items():
            base, rig = fighters.make_fighter(assets_dir=CACHE / "assets", height=cast["height"], macro=cast["macro"],
                                              skin=cast["skin"], hair=cast["hair"], hair_tint=cast["hair_tint"])
            fighters.dress(assets_dir=CACHE / "assets", base=base, rig=rig, style=cast["style"])
            rig.location = (cast["home_x"], 0.0, 0.0)
            rig.rotation_mode = "XYZ"
            rig.rotation_euler = (0, 0, math.radians(90 * cast["forward"]))
            ankle = rig.data.bones["foot_l"].head_local.z * rig.scale.x
            self.fighter_dict[name] = {**cast, "name": name, "rig": rig, "curls": fighters.find_finger_curls(rig), "ankle": ankle}
        yard.build_yard(textures_dir=CACHE / "textures")
        self.rain = yard.build_rain()
        self.effects = effects.Effects()
        self.face_light_list = yard.build_fighter_lights()
        self.camera = effects.make_camera()

    def _pose_one(self,
                  name: str,
                  pose: dict,
                  quats: dict,
                  punch_list: list,
                  foot_targets: dict,
                  look: Vector | None) -> None:
        fighter = self.fighter_dict[name]
        forward, home_x = fighter["forward"], fighter["home_x"]
        value = lambda key: pose.get(key, 0.0)
        extra = {"spine_01": shapes.turn(x=7 + value("bend") * 0.55, y=value("side_bend") * 0.55),
                 "spine_02": shapes.turn(x=12 + value("bend") * 0.35, y=value("side_bend") * 0.45, z=value("twist") * 0.2),
                 "spine_03": shapes.turn(x=10 + value("bend") * 0.1),
                 "pelvis": shapes.turn(z=value("twist")),
                 "neck_01": shapes.turn(x=-10 + value("nod"), y=value("tilt"), z=value("head_turn")),
                 "upperarm_l": shapes.turn(x=moves.GUARD_ARM + value("arm_l")),
                 "upperarm_r": shapes.turn(x=moves.GUARD_ARM + value("arm_r"))}
        shift = Vector((forward * value("f"), forward * value("s"), fighter["hip"] + value("h")))
        foot_dict = {}
        for side, part, home, yaw in (("l", "lead", LEAD_HOME, 12), ("r", "rear", REAR_HOME, -28)):
            place = Vector((home_x + forward * (home[0] + value(f"{part}_f")), forward * (home[1] + value(f"{part}_s")),
                            fighter["ankle"] + value(f"{part}_up")))
            air, pole, turn_z = 0.0, Vector((0, -1, 0)), yaw
            if side in foot_targets:                       # a kicking foot: drawn up first, then sent to its target
                chamber_at, target = foot_targets[side]
                drawn = Vector((home_x + forward * 0.04, forward * -0.12 if side == "r" else forward * 0.1, chamber_at))
                place = place.lerp(drawn, value("chamber")).lerp(target, value("kick"))
                air = min(1.0, value("chamber") + value("kick"))
                pole = pole.lerp(Vector((0, -0.55, 0.85)), air).normalized()
            foot_dict[side] = (place, air, pole, shapes.turn(z=turn_z))
        fighters.pose_fighter(fighter=fighter, motions=self.motions, quats=quats, extra=extra, shift=shift, feet=foot_dict,
                              punch_list=punch_list, look=look)

    def _find_quats(self,
                    pose: dict,
                    since: float) -> dict:
        quats = fighters.sample_motion(motions=self.motions, name="Punch_Jab", seconds=0.02)
        share = pose.get("flinch", 0.0)
        if share <= 0:
            return quats
        flinch = fighters.sample_motion(motions=self.motions, name="Hit_Chest", seconds=min(0.3, max(0.0, since) * 0.8))

        return {bone: turn.slerp(flinch[bone], share) if bone.startswith(("spine", "neck", "head", "upperarm", "lowerarm"))
                else turn for bone, turn in quats.items()}

    def pose_both(self,
                  pose_dict: dict,
                  aim_dict: dict,
                  since: float) -> None:
        """Pose both, then again with their eyes on each other's heads. `aim_dict[name]` holds what that one swings at."""

        head_dict = None
        for _ in range(2):
            for name, pose in pose_dict.items():
                other = next(one for one in pose_dict if one != name)
                look = None
                if head_dict:
                    look = head_dict[other] - head_dict[name]
                    if name == "sparrow":
                        look = look - Vector((0, 0, 0.3))           # eyes up, chin still down
                aim = aim_dict.get(name, {})
                punch_list = [(side, target, pose.get(f"punch_{side}", 0.0)) for side, target in aim.get("hands", {}).items()]
                self._pose_one(name=name, pose=pose, quats=self._find_quats(pose=pose, since=since), punch_list=punch_list,
                               foot_targets=aim.get("feet", {}), look=look)
            bpy.context.view_layer.update()
            head_dict = {name: fighters.find_joint(self.fighter_dict[name], "head") for name in pose_dict}

    def _find_target_point(self,
                           name: str,
                           part: str,
                           forward: int) -> Vector:
        """The point on the defender a blow thrown in direction `forward` meets."""

        fighter = self.fighter_dict[name]
        if part in ("head", "chin"):
            rise = 0.09 if part == "head" else 0.0
            return fighters.find_joint(fighter, "head") + Vector((-0.135 * forward, 0, rise))        # the skin of the face
        if part == "guard":
            hands = fighters.find_joint(fighter, "hand_l").lerp(fighters.find_joint(fighter, "hand_r"), 0.5)
            return hands + Vector((-0.07 * forward, 0, 0.02))
        if part == "belly":
            return fighters.find_joint(fighter, "spine_02") + Vector((-0.13 * forward, 0, 0))
        if part == "shin":
            point = fighters.find_joint(fighter, "calf_l").lerp(fighters.find_joint(fighter, "foot_l"), 0.4)
        else:
            point = fighters.find_joint(fighter, "thigh_l").lerp(fighters.find_joint(fighter, "calf_l"), 0.65)
            return point + Vector((-0.14 * forward, -0.03, 0))        # the foot stops at the cloth over the thigh

        return point + Vector((-0.07 * forward, 0, 0))

    def solve_blow(self,
                   blow: dict) -> dict:
        """Find where the blow meets the other and how far the attacker has to step for his limb to get there."""

        attack = moves.ATTACKS[blow["attack"]]
        attacker = self.fighter_dict[blow["by"]]
        other = next(name for name in self.fighter_dict if name != blow["by"])
        forward = attacker["forward"]
        if attack["limb"] is None:                       # no blow: nothing to aim at or to step towards
            return {"point": Vector((0.0, 0.0, 0.0)), "aim": {}, "step": Vector((0.0, 0.0, 0.0)), "other": other}
        kind, side = attack["limb"]
        # 1. where the other stands as the blow arrives: before any dodge, so a blow that misses goes where he was
        answer = moves.ANSWERS[blow["answer"]]
        other_pose = moves.blend_keys(answer["keys"], 0.0) if has_contact(answer) else {}
        self.pose_both(pose_dict={blow["by"]: {}, other: other_pose}, aim_dict={}, since=-1.0)
        point = self._find_target_point(name=other, part=answer.get("meets", attack["target"]), forward=forward)

        # 2. step the attacker, and move the aim, until the fist or the foot stands on that point
        step = Vector((0.0, 0.0, 0.0))
        aim_at = point.copy()
        contact_pose = moves.blend_keys(attack["keys"], attack["contact"])
        for _ in range(6):
            aim = self._build_aim(attack=attack, forward=forward, point=point, aim_at=aim_at)
            pose = {**contact_pose, "f": contact_pose.get("f", 0.0) + step.x, "s": contact_pose.get("s", 0.0) + step.y}
            self.pose_both(pose_dict={blow["by"]: pose, other: other_pose}, aim_dict={blow["by"]: aim}, since=-1.0)
            if kind == "hand":
                reached = fighters.find_joint(attacker, f"hand_{side}")
                shoulder = fighters.find_joint(attacker, f"upperarm_{side}")
                gap = point - (point - shoulder).normalized() * attacker["fist_m"] - reached
                step += Vector((gap.x * forward, gap.y * forward, 0.0))
            else:
                gap = point - fighters.find_joint(attacker, f"ball_{side}")
                aim_at += gap * 0.6
                step += Vector((gap.x * forward, gap.y * forward, 0.0)) * 0.5
        print("BLOW", blow["id"], "left short by", round(gap.length, 3), "m, step", round(step.x, 2), round(step.y, 2))

        return {"point": point, "aim": self._build_aim(attack=attack, forward=forward, point=point, aim_at=aim_at), "step": step,
                "other": other}

    def _build_aim(self,
                   attack: dict,
                   forward: int,
                   point: Vector,
                   aim_at: Vector) -> dict:
        kind, side = attack["limb"]
        if kind == "foot":
            aim = {"feet": {side: (attack["chamber_at"], aim_at)}, "hands": {}}
        else:
            aim = {"feet": {}, "hands": {side: aim_at}}
            if attack["keys"] and any("punch_l" in pose for _, pose in attack["keys"]):
                aim["hands"].setdefault("l", point)
            if any("punch_r" in pose for _, pose in attack["keys"]):
                aim["hands"].setdefault("r", point)
        if kind == "foot" and any("punch_r" in pose for _, pose in attack["keys"]):
            aim["hands"]["r"] = Vector((point.x - 0.1 * forward, point.y, moves.HAND_LOW_M))

        return aim

    def set_clip_moment(self,
                        blow: dict | None,
                        solved: dict | None,
                        film_second: float,
                        is_hurt_stance: bool = False) -> None:
        """Stand everything as it is at `film_second` of a clip: of the ready stance when there is no blow."""

        yard.move_rain(sheet_list=self.rain, t=film_second)
        hurt_before, hurt_after = self.hurt_dict[blow["id"] if blow else None]
        if blow is None:
            hurt = hurt_after if is_hurt_stance else frozenset()
            pose_dict = {name: moves.stance_pose(is_short=name == "sparrow", t=film_second, is_hurt=name in hurt)
                         for name in self.fighter_dict}
            feint_aim = {"hands": {"l": FEINT_AT, "r": FEINT_AT}}
            self.pose_both(pose_dict=pose_dict, aim_dict={name: feint_aim for name in self.fighter_dict}, since=-1.0)
            self._light_faces()
            self.effects.draw(since=-1.0, point=Vector((0, 0, 0)), forward=1)
            self.shot = "stance"
            effects.place_camera(camera=self.camera, shot="stance", share=0.0, point=Vector((0, 0, 0)), forward=1, since=-1.0,
                                 t=film_second, pair_room=self._find_pair_room())
            return
        attack, answer = moves.ATTACKS[blow["attack"]], moves.ANSWERS[blow["answer"]]
        contact, length = attack["contact"], attack["length"]
        window = find_slow_window(blow)
        slow_before, slow_after = window[:2] if window else SLOW_MOMENT[:2]
        at = min(length, find_action_second(film_second=film_second, contact=contact, window=window))
        since = at - contact
        attacker_pose = moves.blend_keys(attack["keys"], at)
        other_pose = moves.blend_keys(answer["keys"], since)
        drive = attacker_pose.get("drive", 0.0)
        if blow["by"] in hurt_before:                    # he steps less, so a blow that misses also comes up short
            attacker_pose["lead_f"] = attacker_pose.get("lead_f", 0.0) * HURT_LEAD_STEP
            if not answer["lands"] and blow["answer"] != "block":
                drive *= HURT_DRIVE
        attacker_pose["f"] = attacker_pose.get("f", 0.0) + solved["step"].x * drive
        attacker_pose["s"] = attacker_pose.get("s", 0.0) + solved["step"].y * drive
        pose_dict = {}
        for name, own in ((blow["by"], attacker_pose), (solved["other"], other_pose)):
            stance = moves.find_stance_part(is_short=name == "sparrow", at=at, length=length,
                                            is_hurt_before=name in hurt_before, is_hurt_after=name in hurt_after)
            pose_dict[name] = moves.add_poses((own, 1.0), (stance, 1.0))
        aim_dict = {blow["by"]: solved["aim"]}
        if blow["attack"] == "last_kick":                  # the hand held out rises with the one it pulls up
            hand = solved["aim"]["hands"]["r"]
            hand_dict = {"r": Vector((hand.x, hand.y, moves.find_held_out_hand_height(at)))}
            aim_dict[blow["by"]] = {**solved["aim"], "hands": {**solved["aim"]["hands"], **hand_dict}}
        if "punch_r" in other_pose:                        # the hand that takes the winner's
            winner_hand = fighters.find_joint(self.fighter_dict[blow["by"]], "hand_r")
            aim_dict[solved["other"]] = {"hands": {"r": winner_hand}}
        self.pose_both(pose_dict=pose_dict, aim_dict=aim_dict, since=since)
        self._light_faces()
        forward = self.fighter_dict[blow["by"]]["forward"]
        shot, share = blow["camera"], at / length
        if since >= -slow_before and blow.get("impact_camera"):
            shot, share = blow["impact_camera"], (since + slow_before) / 0.6
        if since >= slow_after and blow.get("impact_camera"):     # never stay close to the end: the hit one would leave the picture
            shot = blow.get("after_camera", blow["camera"])
            share = (since - slow_after) / max(0.1, length - contact - slow_after)
        seen_since = since if has_contact(answer) else -1.0
        self.shot = shot
        self.effects.draw(since=seen_since, point=solved["point"], forward=forward)
        seen_point = solved["point"]
        if shot == "leg":
            seen_point = seen_point + Vector((self.hit_shift_dict.get(round(film_second * FPS), 0.0), 0.0, 0.0))
        effects.place_camera(camera=self.camera, shot=shot, share=share, point=seen_point, forward=forward,
                             since=seen_since, t=film_second,
                             pair_room=self.room_dict.get(round(film_second * FPS)) or self._find_pair_room())

    def _read_pair(self) -> tuple[list[float], list[float]]:
        """Where the hips and the heads of the two are along the yard, as they stand now."""

        hip_list, head_list = ([fighters.find_joint(fighter, joint).x for fighter in self.fighter_dict.values()]
                               for joint in ("spine_02", "head"))

        return hip_list, head_list

    def _find_pair_room(self) -> tuple[float, float]:
        """The middle between the two as they stand now, and how far off the camera has to be to hold both heads."""

        hip_list, head_list = self._read_pair()

        return effects.find_pair_room(hip_list=hip_list, head_list=head_list)

    def plan_camera(self,
                    blow: dict,
                    solved: dict,
                    frame_count: int) -> None:
        """Play the whole blow once before it is drawn, so that the camera knows where the two will stand and glides there."""

        self.room_dict, self.hit_shift_dict = {}, {}
        contact = moves.ATTACKS[blow["attack"]]["contact"]
        pair_list, contact_index = [], frame_count - 1
        for frame in range(frame_count):
            self.set_clip_moment(blow=blow, solved=solved, film_second=frame / FPS)
            pair_list.append(self._read_pair())
            if find_action_second(film_second=frame / FPS, contact=contact, window=find_slow_window(blow)) >= contact:
                contact_index = min(contact_index, frame)
        self.room_dict = dict(enumerate(effects.glide_pair_rooms(pair_list=pair_list, glide=CAMERA_GLIDE_FRAMES)))
        other_index = list(self.fighter_dict).index(solved["other"])
        hip_list = [hips[other_index] for hips, _ in pair_list]
        head_list = [heads[other_index] for _, heads in pair_list]
        self.hit_shift_dict = dict(enumerate(effects.glide_hit_shifts(hip_list=hip_list,
                                                                      head_list=head_list,
                                                                      contact_index=contact_index,
                                                                      glide=CAMERA_GLIDE_FRAMES)))

    def pose_picture(self,
                     name: str) -> None:
        """Stand the two for a still of the poster: one fighter's portrait, or the two face to face."""

        yard.move_rain(sheet_list=self.rain, t=0.0)
        self.pose_both(pose_dict={one: {} for one in self.fighter_dict}, aim_dict={}, since=-1.0)
        self._light_faces()
        self.effects.draw(since=-1.0, point=Vector((0, 0, 0)), forward=1)
        fighter = self.fighter_dict.get(PORTRAITS.get(name))
        point = fighters.find_joint(fighter, "head") if fighter else Vector((0, 0, 0))
        effects.place_camera(camera=self.camera, shot="portrait" if fighter else "faceoff", share=0.0, point=point,
                             forward=fighter["forward"] if fighter else 1, since=-1.0, t=0.0)

    def _light_faces(self) -> None:
        for light, fighter in zip(self.face_light_list, self.fighter_dict.values()):
            head = fighters.find_joint(fighter, "head")
            light.location = head + Vector((fighter["forward"] * 1.0, -1.5, 0.35))
            shapes.aim_light(light=light, aim_at=head + Vector((0, 0, 0.06)))

    def key_frame(self,
                  blow: dict | None,
                  solved: dict | None,
                  frame: int,
                  is_hurt_stance: bool = False) -> None:
        bpy.context.scene.frame_set(frame)
        self.set_clip_moment(blow=blow, solved=solved, film_second=frame / FPS, is_hurt_stance=is_hurt_stance)
        for sheet, _ in self.rain:
            sheet.keyframe_insert("location", frame=frame)
        for fighter in self.fighter_dict.values():
            rig = fighter["rig"]
            for bone in rig.pose.bones:
                bone.keyframe_insert("rotation_quaternion", frame=frame)
            rig.pose.bones["pelvis"].keyframe_insert("location", frame=frame)
        for light in self.face_light_list:
            light.keyframe_insert("location", frame=frame)
            light.keyframe_insert("rotation_euler", frame=frame)
        is_cut = self.last_shot is not None and self.shot != self.last_shot
        view_before_cut = self.last_view if is_cut else None
        effects.key_camera(camera=self.camera, frame=frame, view_before_cut=view_before_cut)
        self.last_shot, self.last_view = self.shot, effects.read_view(self.camera)
        self.effects.key(frame=frame)

    def clear_keys(self) -> None:
        self.last_shot, self.last_view = None, None
        self.room_dict = {}
        for obj in bpy.data.objects:
            obj.animation_data_clear()
            if obj.data is not None and hasattr(obj.data, "animation_data_clear"):
                obj.data.animation_data_clear()


def set_up_render(percent: int) -> None:
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.render.resolution_percentage = percent
    scene.eevee.taa_render_samples = SAMPLES
    scene.eevee.shadow_ray_count, scene.eevee.shadow_step_count = 3, 12       # fewer leave grain on the skin
    scene.eevee.use_raytracing = True
    scene.eevee.volumetric_end = 25.0
    scene.eevee.use_volumetric_shadows = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92


def find_timing(blow: dict | None) -> dict:
    """Give me a clip's length in seconds and, for a blow, the seconds it lands and has been taken."""

    if blow is None:
        return {"seconds": moves.STANCE_PERIOD_S + TAIL_S}
    attack, answer = moves.ATTACKS[blow["attack"]], moves.ANSWERS[blow["answer"]]
    contact, window = attack["contact"], find_slow_window(blow)
    hit_at = find_film_second(action_second=contact, contact=contact, window=window)
    done_at = find_film_second(action_second=contact + TAKEN_AFTER_S, contact=contact, window=window)
    seconds = find_film_second(action_second=attack["length"], contact=contact, window=window) + TAIL_S
    # what is heard of the clip: the blow where it lands or is stopped, and a knee reaching the ground
    sound_list = []
    if answer["lands"]:
        sound_list.append({"sound": HIT_SOUNDS[attack["target"]], "at": round(hit_at, 2)})
    if blow["answer"] == "block":
        sound_list.append({"sound": "block", "at": round(hit_at, 2)})
    if blow["answer"] in ("down", "knee"):
        fall_at = find_film_second(action_second=contact + FALL_AFTER_S, contact=contact, window=window)
        sound_list.append({"sound": "fall", "at": round(fall_at, 2)})

    return {"seconds": round(seconds, 2), "hit_at": round(hit_at, 2), "done_at": round(done_at, 2), "sounds": sound_list}


def draw_clip(fight: Fight,
              name: str,
              blow: dict | None,
              out_dir: Path,
              ffmpeg: str,
              from_second: float = 0.0) -> None:
    """Draw one clip; with `from_second` only its pictures from there on, when the ones before lie in the folder already."""

    started = time.time()
    timing = find_timing(blow)
    frame_count = math.ceil(timing["seconds"] * FPS)
    first_frame = int(from_second * FPS)
    frames_dir = out_dir / "frames" / name
    missing_list = [frame for frame in range(first_frame) if not (frames_dir / f"f{frame:04d}.jpg").exists()]
    if missing_list or first_frame >= frame_count:
        raise SystemExit(f"{name} cannot be drawn from second {from_second}: {len(missing_list)} pictures before it are missing, "
                         f"and the clip has {frame_count} pictures")
    fight.clear_keys()
    solved = fight.solve_blow(blow) if blow else None
    if blow is not None:
        fight.plan_camera(blow=blow, solved=solved, frame_count=frame_count)
    for frame in range(frame_count):
        fight.key_frame(blow=blow, solved=solved, frame=frame, is_hurt_stance=name == "stance_hurt")
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = first_frame, frame_count - 1
    scene.render.filepath = f"{frames_dir}/f"
    bpy.ops.render.render(animation=True)
    # a key frame every half second, so a seek lands fast
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", "0", "-i", f"{frames_dir}/f%04d.jpg",
                    "-frames:v", str(frame_count), "-c:v", "libx264", "-crf", "18", "-g", str(FPS // 2), "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(out_dir / f"{name}.mp4")], check=True)
    record_path = out_dir / "clips.json"
    record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.exists() else {}
    record[name] = {"file": f"{name}.mp4", **timing}
    record_path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    print("CLIP", name, "frames", frame_count, "seconds", round(time.time() - started, 1))


def draw_still(fight: Fight,
               blow_dict: dict,
               wanted: str,
               out_dir: Path) -> None:
    """Draw one picture: `<id>@hit`, `<id>@<second>`, `stance@<second>` or `stance_hurt@<second>`."""

    started = time.time()
    name, _, when = wanted.partition("@")
    if name in PORTRAITS or name == "faceoff":
        fight.clear_keys()
        fight.pose_picture(name=name)
        bpy.context.scene.render.filepath = str(out_dir / f"{name}.png")
        bpy.context.scene.render.image_settings.file_format = "PNG"
        render = bpy.context.scene.render
        clip_size = (render.resolution_x, render.resolution_y)
        render.resolution_x, render.resolution_y = STILL_SIZES.get(name, clip_size)
        bpy.ops.render.render(write_still=True)
        render.resolution_x, render.resolution_y = clip_size
        bpy.context.scene.render.image_settings.file_format = "JPEG"
        print("STILL", wanted, "seconds", round(time.time() - started, 1))
        return
    blow = blow_dict.get(name)
    fight.clear_keys()
    solved = fight.solve_blow(blow) if blow else None
    second = find_timing(blow)["hit_at"] + 0.15 if when == "hit" else float(when)
    frame = int(second * FPS)
    for near in range(max(0, frame - 1), frame + 2):
        fight.key_frame(blow=blow, solved=solved, frame=near, is_hurt_stance=name == "stance_hurt")
    bpy.context.scene.frame_set(frame)
    bpy.context.scene.render.filepath = str(out_dir / f"still-{name}-{when}.jpg")
    bpy.ops.render.render(write_still=True)
    print("STILL", wanted, "seconds", round(time.time() - started, 1))


def read_fight(path: Path) -> dict:
    """Give me the fight list's blows by id, each refused by name when it asks for something there is not."""

    blow_dict = {}
    for blow in json.loads(path.read_text(encoding="utf-8"))["blows"]:
        for key, known in (("by", CAST), ("attack", moves.ATTACKS), ("answer", moves.ANSWERS)):
            if blow.get(key) not in known:
                raise SystemExit(f"the blow {blow.get('id')!r} has no known {key}: {blow.get(key)!r}; known: {', '.join(known)}")
        if blow["id"] in STANCE_NAMES or blow["id"] in blow_dict:
            raise SystemExit(f"the blow id {blow['id']!r} is taken")
        blow_dict[blow["id"]] = blow

    return blow_dict


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fight", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--percent", type=int, default=100)
    parser.add_argument("--only", default="")
    parser.add_argument("--stills", default="")
    parser.add_argument("--from-second", type=float, default=0.0)
    parser.add_argument("--ffmpeg", default=shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    blow_dict = read_fight(args.fight)
    hurt_dict = find_hurt_names(list(blow_dict.values()))
    stance_list = list(STANCE_NAMES) if hurt_dict[None][0] else ["stance"]
    name_list = [name for name in args.only.split(",") if name] or [*stance_list, *blow_dict]
    unknown_list = [name for name in name_list if name not in stance_list and name not in blow_dict]
    if unknown_list:
        raise SystemExit(f"the fight list has no blow {', '.join(unknown_list)}")
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    fight = Fight(hurt_dict=hurt_dict)
    set_up_render(percent=args.percent)
    if args.stills:
        for wanted in args.stills.split(","):
            draw_still(fight=fight, blow_dict=blow_dict, wanted=wanted, out_dir=out_dir)
        return
    for name in name_list:
        draw_clip(fight=fight, name=name, blow=blow_dict.get(name), out_dir=out_dir, ffmpeg=args.ffmpeg,
                  from_second=args.from_second)


main()
