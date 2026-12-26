"""The camera of the drawn fight jumps from one shot to the next between two pictures: it never flies there while a picture
is taken, which would smear it."""

from __future__ import annotations

import __future__ as compiler_future

import ast
import types
from pathlib import Path

from support import harness

SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts" / "what-if-fight"
OPEN_SHARE = 0.225          # Blender's shutter of 0.45 of a picture is open this long before and after the picture's moment
SHOT_LIST = ["side", "side", "leg", "leg"]      # the shot of each of four pictures: a cut between the second and the third
PLACE_DICT = {"side": 1.0, "leg": 9.0}


class _Keys:
    """Stands in for a Blender object: it keeps the values it is given a key for, by the frame of the key."""

    def __init__(self, **value_dict: object):
        self.kept = {}
        for name, value in value_dict.items():
            setattr(self, name, value)

    def keyframe_insert(self,
                        channel: str,
                        frame: float) -> None:

        self.kept.setdefault(channel, {})[frame] = getattr(self, channel)


def _load_definitions(file_name: str,
                      wanted: set,
                      name_dict: dict) -> dict:
    """The named functions of one drawing script, also those inside a class, without Blender."""

    tree = ast.parse((SCRIPT_DIR / file_name).read_text(encoding="utf-8"))
    kept_list = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name in wanted]
    exec(compile(ast.Module(body=kept_list, type_ignores=[]), file_name, "exec",
                 flags=compiler_future.annotations.compiler_flag), name_dict)

    return name_dict


def _find_place_at(key_dict: dict,
                   frame: float) -> float:
    """Where the camera stands at a moment between its keys, on a straight way from one key to the next."""

    before = max(at for at in key_dict if at <= frame)
    after = min(at for at in key_dict if at >= frame)
    if after == before:
        return key_dict[before][0]
    share = (frame - before) / (after - before)

    return key_dict[before][0] * (1 - share) + key_dict[after][0] * share


def _draw_shots() -> dict:
    """The keys of the camera's place after the four pictures of `SHOT_LIST` were set up as a clip sets them up."""

    lens = _Keys(focus_distance=3.0)
    camera = _Keys(location=(0.0, 0.0, 0.0), rotation_euler=(0.0, 0.0, 0.0))
    camera.data = types.SimpleNamespace(dof=lens)
    effect_dict = _load_definitions(file_name="effects.py", wanted={"read_view", "_insert_view", "key_camera"}, name_dict={})
    scene = types.SimpleNamespace(frame_set=lambda frame: None)
    bpy = types.SimpleNamespace(context=types.SimpleNamespace(scene=scene))
    fight_dict = _load_definitions(file_name="draw_fight.py", wanted={"key_frame"},
                                   name_dict={"bpy": bpy, "FPS": 24, "effects": types.SimpleNamespace(**effect_dict)})
    fight = types.SimpleNamespace(camera=camera, shot=None, last_shot=None, last_view=None, rain=[], fighter_dict={},
                                  face_light_list=[], effects=types.SimpleNamespace(key=lambda frame: None))

    def set_clip_moment(film_second: float, **_: object) -> None:
        fight.shot = SHOT_LIST[round(film_second * 24)]
        camera.location = (PLACE_DICT[fight.shot], 0.0, 0.0)

    fight.set_clip_moment = set_clip_moment
    for frame in range(len(SHOT_LIST)):
        fight_dict["key_frame"](fight, blow=None, solved=None, frame=frame)

    return camera.kept["location"]


def test_a_shot_of_the_two_keeps_both_heads_off_the_frames_edges_defect() -> None:
    # defect: after a blow the two stood at the left and the right edge, where a phone's player cuts 100 px off each side
    # fix: every shot of the two looks at the middle between them, from far enough that both heads stay 120 px inside
    name_dict = _load_definitions(file_name="effects.py", wanted={"find_pair_room"},
                                  name_dict={"HEAD_ROOM_M": 0.16, "KEPT_HALF_WIDTH": 0.165})
    middle, least_far = name_dict["find_pair_room"](hip_list=[-0.5, 0.9], head_list=[-0.7, 0.8])
    harness.check("the camera looks at the middle between the hips", abs(middle - 0.2) < 1e-9, str(middle))
    focal_px = 46 / 36 * 1920                        # the drawn camera: a 46 mm lens, 36 mm to the frame's height
    far_edge_px = (0.9 + 0.16) / least_far * focal_px
    harness.check("the head that is farther off stands 120 px inside the frame", far_edge_px <= 1080 / 2 - 120, f"{far_edge_px:.0f} px")


def test_the_camera_glides_back_when_a_blow_throws_a_head_defect() -> None:
    # defect: the camera jumped back by a metre within two pictures, at the moment a blow threw the other's head
    # fix: it knows the whole blow before, and glides there over the pictures around, always far enough for each picture
    name_dict = _load_definitions(file_name="effects.py", wanted={"find_pair_room", "_find_window", "glide_pair_rooms"},
                                  name_dict={"HEAD_ROOM_M": 0.16, "KEPT_HALF_WIDTH": 0.165})
    pair_list = [([-0.5, 0.5], [-0.4, 0.4]) if index < 24 else ([-0.6, 0.5], [-0.8, 0.4]) for index in range(48)]
    room_list = name_dict["glide_pair_rooms"](pair_list=pair_list, glide=10)
    step_list = [abs(after[1] - before[1]) for before, after in zip(room_list, room_list[1:])]
    harness.check("no step of the camera is longer than 15 cm", max(step_list) < 0.15, f"{max(step_list):.2f} m")
    is_kept = all(far >= name_dict["find_pair_room"](hip_list=[middle], head_list=head_list)[1] - 1e-9
                  for (middle, far), (_, head_list) in zip(room_list, pair_list))
    harness.check("every picture is taken from far enough", is_kept)


def test_a_cut_between_two_shots_smears_no_picture_defect() -> None:
    # defect: the pictures on both sides of a cut were smeared, since the camera flew from one shot to the next in between
    # fix: the camera keeps its place until the middle between the two pictures and stands in the next shot right after it
    key_dict = _draw_shots()
    for frame, shot in enumerate(SHOT_LIST):
        moment_list = [frame - OPEN_SHARE if frame else frame, frame, frame + OPEN_SHARE if frame < len(SHOT_LIST) - 1 else frame]
        place_list = [_find_place_at(key_dict=key_dict, frame=moment) for moment in moment_list]
        is_still = all(abs(place - PLACE_DICT[shot]) < 1e-6 for place in place_list)
        harness.check(f"picture {frame} is taken from one place", is_still, f"the camera stands at {place_list} while it is taken")
