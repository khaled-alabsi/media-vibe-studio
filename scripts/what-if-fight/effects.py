"""What a landed blow throws off (a flash, sparks, rain water), and the cameras of the fight."""

from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Vector

import moves
from shapes import copy_shape, make_ball, make_light, make_material, make_mesh_object, ramp

LENS_MM = 46
JOLT_S = 0.09                              # the camera shakes this long after a blow lands
STANCE_PERIOD_S = moves.STANCE_PERIOD_S    # the ready stance's camera swings once in this long, as the stance loops
PORTRAIT_DEGREES = 40                      # a portrait is taken this far round from the side, towards the fighter's front
HEAD_ROOM_M = 0.16                         # from a head's joint to the outside of its hair
LEG_SHOT_AIM_M = 1.0                       # aimed lower than this, the camera close on a leg cuts the head of the one it belongs to
KEPT_HALF_WIDTH = 0.165                    # so many metres to a side, at one metre's distance, stay 120 px inside the tall frame


def find_pair_room(hip_list: list[float],
                   head_list: list[float]) -> tuple[float, float]:
    """Give me (the middle between the two fighters, how far off the camera stands at least so that a phone's edges cut no head),
    from where their hips and their heads are along the yard. The hips give the middle: they do not jerk when a head is hit."""

    middle = sum(hip_list) / len(hip_list)
    reach = max(abs(head - middle) for head in head_list) + HEAD_ROOM_M

    return middle, reach / KEPT_HALF_WIDTH


def _find_window(value_list: list[float],
                 index: int,
                 glide: int) -> list[float]:
    return value_list[max(0, index - glide):index + glide + 1]


def glide_pair_rooms(pair_list: list[tuple[list[float], list[float]]],
                     glide: int) -> list[tuple[float, float]]:
    """Give me `find_pair_room` for every picture of a clip, from the hips and heads in each, so that the camera glides over
    `glide` pictures to both sides and never jumps back when a blow throws a head."""

    hip_middle_list = [sum(hip_list) / len(hip_list) for hip_list, _ in pair_list]
    middle_list = [sum(window) / len(window)
                   for window in (_find_window(value_list=hip_middle_list, index=index, glide=glide) for index in range(len(pair_list)))]
    far_list = [find_pair_room(hip_list=[middle], head_list=head_list)[1] for middle, (_, head_list) in zip(middle_list, pair_list)]
    # the farthest of the pictures around, then the mean of those: every one of them is far enough for the picture itself
    held_list = [max(_find_window(value_list=far_list, index=index, glide=glide)) for index in range(len(far_list))]

    return [(middle, sum(window) / len(window))
            for middle, window in ((middle_list[index], _find_window(value_list=held_list, index=index, glide=glide))
                                   for index in range(len(held_list)))]


def glide_hit_shifts(hip_list: list[float],
                     head_list: list[float],
                     contact_index: int,
                     glide: int) -> list[float]:
    """Give me how far a close camera goes along with the one who was hit in every picture of a clip, from where his hips and his
    head are in each: as far as the one of them that the blow at `contact_index` pushed farther, so that his face stays whole."""

    push_list = [0.0] * len(hip_list)
    for index in range(contact_index + 1, len(hip_list)):
        push_list[index] = max(hip_list[index] - hip_list[contact_index], head_list[index] - head_list[contact_index], key=abs)
    # the farthest push of the pictures around, then the mean of those: the camera is there before he is
    held_list = [max(_find_window(value_list=push_list, index=index, glide=glide), key=abs) for index in range(len(push_list))]

    return [sum(window) / len(window)
            for window in (_find_window(value_list=held_list, index=index, glide=glide) for index in range(len(held_list)))]


class Effects:
    def __init__(self):
        water = make_material(name="water", colour=(0.6, 0.74, 1.0), rough=0.05, emit=0.3, alpha=0.22)
        star = make_material(name="star", colour=(1.0, 0.68, 0.32), rough=0.5, emit=10)
        drop = make_ball(0.002, water, (1, 1, 1), 2)
        drop.hide_render = drop.hide_viewport = True
        self.drop_list = []
        for _ in range(300):
            obj = copy_shape(shape=drop, size=random.uniform(0.3, 2.0))
            obj.visible_shadow = False
            way = Vector((random.uniform(-0.7, 1.0), random.uniform(-1.0, 0.6), random.uniform(-0.5, 1.0))).normalized()
            self.drop_list.append((obj, way * random.uniform(1.6, 6.5), obj.scale.x))

        def build_spike(bm):
            bmesh.ops.create_cone(bm, segments=5, radius1=0.0022, radius2=0.0, depth=1.0, cap_ends=True)

        shape = make_mesh_object(name="spike", material=star, build=build_spike)
        shape.hide_render = shape.hide_viewport = True
        self.spark_list = []
        for _ in range(16):
            obj = copy_shape(shape=shape)
            way = Vector((random.uniform(-1, 1), random.uniform(-1, 0.2), random.uniform(-1, 1))).normalized()
            self.spark_list.append((obj, way, random.uniform(0.07, 0.19)))
        self.flash = make_light("POINT", 0, (1.0, 0.72, 0.4), (0, 0, 0), (0, 0, 1))

    def draw(self,
             since: float,
             point: Vector,
             forward: int) -> None:
        """Show them `since` seconds of the action after the blow at `point`, thrown the way the blow goes (`forward`)."""

        is_live = since >= 0
        self.flash.location = point + Vector((-0.05 * forward, -0.22, 0.05))
        self.flash.data.energy = 9 * max(0.0, 1 - since / 0.05) if is_live else 0.0
        for obj, speed, size in self.drop_list:
            obj.hide_render = not is_live or since > 0.6
            if is_live:
                way = Vector((speed.x * forward, speed.y, speed.z))
                obj.location = point + way * since + Vector((0, 0, -4.9 * since * since))
                obj.rotation_euler = (way + Vector((0, 0, -9.8 * since))).to_track_quat("Z", "Y").to_euler()
                obj.scale = (size * 0.8, size * 0.8, size * (5.0 + 8.0 * since))
        for obj, way, length in self.spark_list:
            obj.hide_render = not is_live or since > 0.04
            if is_live:
                long = length * max(0.1, 1 - since / 0.04)
                obj.location = point + way * (0.035 + since * 1.6 + long / 2)
                obj.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
                obj.scale = (1, 1, long)

    def key(self,
            frame: int) -> None:
        self.flash.keyframe_insert("location", frame=frame)
        self.flash.data.keyframe_insert("energy", frame=frame)
        for obj in [one[0] for one in self.drop_list] + [one[0] for one in self.spark_list]:
            for channel in ("location", "rotation_euler", "scale", "hide_render"):
                obj.keyframe_insert(channel, frame=frame)


def _circle(centre: Vector,
            degrees: float,
            far: float,
            height: float) -> Vector:
    angle = math.radians(degrees)

    return Vector((centre.x + math.sin(angle) * far, centre.y - math.cos(angle) * far, height))


def _find_view(shot: str,
               share: float,
               point: Vector,
               forward: int,
               t: float,
               pair_room: tuple[float, float]) -> tuple[Vector, Vector]:
    """Give me (where the camera stands, what it looks at) for one shot, `share` of the way through it. `pair_room` is what
    `find_pair_room` gives for this moment."""

    pair_middle, least_far = pair_room
    middle = Vector((pair_middle, 0.0, 1.02))
    if shot == "portrait":                                 # one fighter's head and shoulders, `point` his head
        target = point + Vector((0.0, 0.0, -0.14))
        return _circle(target, PORTRAIT_DEGREES * forward, 1.7, target.z + 0.02), target
    if shot == "faceoff":                                  # the two eye to eye, both whole
        return _circle(middle, 0.0, 3.8, 1.0), middle
    if shot == "stance":                                   # the two circling each other
        swing = math.sin(t * 2 * math.pi / STANCE_PERIOD_S)
        return _circle(middle, -30 + 9 * swing, max(3.8, least_far), 0.74), middle
    if shot == "side":                                     # a punch from the side, both heads in the frame
        target = Vector((pair_middle, -0.05, 1.22 - 0.04 * share))
        return _circle(target, (-10 + 6 * share) * forward, max(3.55 - 0.45 * share, least_far), 1.14), target
    if shot == "low":                                      # from the floor, looking up at both
        target = middle + Vector((0.0, 0.0, 0.05))
        return _circle(target, (-44 + 22 * share) * forward, max(2.95 - 0.3 * share, least_far), 0.34), target
    if shot == "leg":                                      # close on the leg or the body a low blow meets
        target = point + Vector((-0.04 * forward, 0, 0.18))
        target.z = max(target.z, LEG_SHOT_AIM_M)
        return _circle(target, (-30 + 18 * share) * forward, 2.42 - 0.18 * share, 0.4 + 0.1 * share), target
    if shot == "face":                                     # close on the face a high blow meets
        target = point + Vector((0.0, 0, -0.12))
        return _circle(target, (-24 + 16 * share) * forward, 2.0 - 0.2 * share, target.z - 0.08), target
    if shot == "orbit":                                    # round the two while the blow changes the fight
        target = middle + Vector((0.0, 0, -0.06))
        return _circle(target, (-46 + 78 * share) * forward, max(3.6 - 0.35 * share, least_far), 0.55 + 0.3 * share), target

    raise ValueError(f"no camera shot named {shot!r}")


def make_camera():
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    bpy.context.scene.collection.objects.link(camera)
    camera.data.lens = LENS_MM
    camera.data.dof.use_dof = True
    camera.data.dof.aperture_fstop = 2.2
    camera.data.sensor_fit = "VERTICAL"
    camera.data.sensor_height = 36
    bpy.context.scene.camera = camera

    return camera


def place_camera(camera,
                 shot: str,
                 share: float,
                 point: Vector,
                 forward: int,
                 since: float,
                 t: float,
                 pair_room: tuple[float, float] = (0.0, 0.0)) -> None:
    """Stand the camera for `shot`, shaken just after a blow lands (`since` seconds ago, negative before it)."""

    place, target = _find_view(shot=shot, share=ramp(share, 0.0, 1.0), point=point, forward=forward, t=t, pair_room=pair_room)
    if 0 <= since < JOLT_S:
        shake = Vector((math.sin(since * 420), math.cos(since * 330), math.sin(since * 510)))
        place = place + shake * 0.028 * (1 - since / JOLT_S)
    camera.location = place
    camera.rotation_euler = (target - place).to_track_quat("-Z", "Y").to_euler()
    camera.data.dof.focus_distance = (target - place).length


def read_view(camera) -> tuple:
    """Give me where the camera stands, how it is turned and how far off it is sharp."""

    return tuple(camera.location), tuple(camera.rotation_euler), camera.data.dof.focus_distance


def _insert_view(camera,
                 view: tuple,
                 frame: float) -> None:
    camera.location, camera.rotation_euler, camera.data.dof.focus_distance = view
    camera.keyframe_insert("location", frame=frame)
    camera.keyframe_insert("rotation_euler", frame=frame)
    camera.data.dof.keyframe_insert("focus_distance", frame=frame)


def key_camera(camera,
               frame: int,
               view_before_cut: tuple | None = None) -> None:
    """Keep the camera's view for this frame. At a cut to another shot, `view_before_cut` holds until just before the middle
    of the two frames, so that no picture is smeared by a camera flying from one shot to the next."""

    view = read_view(camera)
    if view_before_cut is not None:
        _insert_view(camera=camera, view=view_before_cut, frame=frame - 0.51)
        _insert_view(camera=camera, view=view, frame=frame - 0.5)
    _insert_view(camera=camera, view=view, frame=frame)
