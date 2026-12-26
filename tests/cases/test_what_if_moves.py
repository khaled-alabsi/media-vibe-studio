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


def test_the_two_never_only_stand_for_two_seconds() -> None:
    moves = _load_moves()
    for name, is_short, is_hurt in (("the short one", True, False), ("the tall one", False, False), ("the tall one, hurt", False, True)):
        still = _find_still_second(moves, is_short=is_short, is_hurt=is_hurt)
        harness.check(f"{name} does something in every {WINDOW_S:.0f} seconds of the loop", still is None, f"nothing from second {still}")
