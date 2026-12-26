"""The two fighters of the drawn fight never only stand between blows: within every 2 seconds of their ready loop each
one steps, circles, feints or bends to breathe."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

from support import harness

SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts" / "what-if-fight"
WINDOW_S = 2.0
STEP_S = 0.1
# a change this large within the window is seen as doing something; the ready bounce and sway stay under each
SEEN_CHANGE = {"f": 0.1, "s": 0.1, "lead_f": 0.1, "bend": 9.0, "arm_l": 20.0}


def _load_moves() -> types.ModuleType:
    """The fight's poses without Blender: the one thing they take from the drawing side is the easing curve."""

    kept = sys.modules.get("shapes")
    sys.modules["shapes"] = types.SimpleNamespace(smooth=lambda value: min(1.0, max(0.0, value)))
    spec = importlib.util.spec_from_file_location("what_if_moves", SCRIPT_DIR / "moves.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if kept is None:
        del sys.modules["shapes"]
    else:
        sys.modules["shapes"] = kept

    return module


def _find_still_second(moves: types.ModuleType,
                       is_short: bool,
                       is_hurt: bool) -> float | None:
    """The first second of the loop from which nothing is seen to happen for a whole window."""

    per_window = round(WINDOW_S / STEP_S)
    for first in range(round(moves.STANCE_PERIOD_S / STEP_S)):
        pose_list = [moves.stance_pose(is_short=is_short, t=(first + step) * STEP_S, is_hurt=is_hurt) for step in range(per_window + 1)]
        spread_dict = {name: max(pose.get(name, 0.0) for pose in pose_list) - min(pose.get(name, 0.0) for pose in pose_list)
                       for name in SEEN_CHANGE}
        if all(spread_dict[name] < limit for name, limit in SEEN_CHANGE.items()):
            return first * STEP_S

    return None


def test_a_blocked_blow_meets_raised_hands_defect() -> None:
    # defect: the words said "hits raised arms", and the glove went past the hands, held at the chin, into the face
    # fix: the blow is aimed at the guard, and both hands are up before the face when it arrives
    moves = _load_moves()
    answer = moves.ANSWERS["block"]
    harness.check("a blocked blow is aimed at the guard", answer.get("meets") == "guard", f"it meets {answer.get('meets')!r}")
    pose = moves.blend_keys(answer["keys"], 0.0)
    for arm in ("arm_l", "arm_r"):
        harness.check(f"{arm} is up as the blow arrives", pose.get(arm, 0.0) <= -34, f"raised by {-pose.get(arm, 0.0):.0f} degrees")


def test_the_held_out_hand_rises_with_the_other_defect() -> None:
    # defect: the winner's hand stayed at knee height while the other stood up, so it hung at the front of his shorts
    # fix: the hand waits low for the one on his knee, and is at the height of his chest once he stands
    moves = _load_moves()
    knee_list, contact = moves.ANSWERS["knee"]["keys"], moves.ATTACKS["last_kick"]["contact"]
    hand_second_list = [second for second, pose in knee_list if pose.get("punch_r") == 1.0]
    for second in hand_second_list:
        is_standing = moves.blend_keys(knee_list, second).get("h", 0.0) > -0.1
        height = moves.find_held_out_hand_height(second + contact)
        name = "standing" if is_standing else "on his knee"
        is_right = height >= 1.15 if is_standing else height <= 0.95
        harness.check(f"the hand meets the one {name} at second {second}", is_right, f"it is held at {height:.2f} m")
    is_seen_list = [moves.blend_keys(knee_list, second).get("h", 0.0) > -0.1 for second in hand_second_list]
    harness.check("both ways of standing were looked at", set(is_seen_list) == {True, False}, f"{is_seen_list}")


def test_the_two_never_only_stand_for_two_seconds() -> None:
    moves = _load_moves()
    for name, is_short, is_hurt in (("the short one", True, False), ("the tall one", False, False), ("the tall one, hurt", False, True)):
        still = _find_still_second(moves, is_short=is_short, is_hurt=is_hurt)
        harness.check(f"{name} does something in every {WINDOW_S:.0f} seconds of the loop", still is None, f"nothing from second {still}")
