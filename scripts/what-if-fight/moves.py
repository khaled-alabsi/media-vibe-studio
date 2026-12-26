"""The blows of the fight as poses in time. A blow is an attack (who swings what at which part) and the other's answer to
it, each a few key poses; between two keys every number eases from one to the next. Every clip starts and ends on the
ready stance, so any blow can follow any other."""

from __future__ import annotations

import math

from shapes import smooth

STANCE_PERIOD_S = 12.0         # the ready stance repeats after this long
BOUNCE_PERIOD_S = 4.0          # the bounce and sway under it, a whole number of times in the loop
BLEND_IN_S = 0.3               # a clip leaves the stance's bounce this fast
BLEND_OUT_S = 0.45             # and takes it up again this long before its end
# the winner's hand of `last_kick`: low for the other on his knee, then up to his chest while he stands up (seconds, metres)
HAND_LOW_M, HAND_HIGH_M = 0.9, 1.24
HAND_RISES_FROM_S, HAND_RISES_TO_S = 4.15, 5.15

# every number a pose holds, all 0 in the ready stance:
# f, s, h: the hips forward (to the other), to the side, up (metres); twist: the pelvis turned (degrees); bend, side_bend:
# the back bent forward, to the side; head_turn, nod, tilt: the neck; lead_f, lead_s, lead_up and rear_*: the two feet;
# punch_l, punch_r: how far an arm is straightened at its target; arm_l, arm_r: an upper arm raised (negative) or dropped;
# drive: how much of the distance to the target the attacker steps; chamber: the kicking knee drawn up; kick: the foot
# sent to its target; flinch: how much of the hit reaction of the motion library

GUARD_ARM = -25                # both upper arms raised by this many degrees: it undoes the fighters' forward lean


def _keys(*key_list: tuple) -> list:

    return [(at, dict(pose)) for at, pose in key_list]


# What is done in the loop between blows: (its second, how long to each side, the pose at its height). The tall one's
# answers come just after the short one's: he steps back as the other steps in, and in when the other draws back.
SHORT_DONE = (
    (1.1, 0.8, {"f": 0.26, "lead_f": 0.26, "rear_f": 0.12, "lead_up": 0.09}),              # steps in and out again
    (2.8, 0.6, {"punch_l": 0.55, "twist": 18, "f": 0.12, "lead_f": 0.14}),                 # feints with the front hand
    (4.5, 1.1, {"s": 0.32, "lead_s": 0.24, "rear_s": 0.26, "rear_up": 0.05}),              # circles one way
    (6.3, 0.9, {"f": -0.24, "bend": 16, "arm_l": 28, "arm_r": 24, "rear_f": -0.2}),        # draws back and breathes
    (7.9, 0.8, {"f": 0.26, "lead_f": 0.26, "rear_f": 0.12, "lead_up": 0.09}),
    (9.4, 1.1, {"s": -0.32, "lead_s": -0.24, "rear_s": -0.26, "lead_up": 0.05}),           # circles back
    (10.8, 0.7, {"punch_r": 0.5, "twist": -18, "f": 0.12}),                                # feints with the rear hand
)
TALL_DONE = (
    (1.35, 0.8, {"f": -0.24, "rear_f": -0.24, "lead_f": -0.1, "rear_up": 0.06}),
    (2.95, 0.6, {"bend": -16, "f": -0.16, "rear_f": -0.1, "arm_l": -10}),                  # pulls his head back
    (4.6, 1.1, {"s": 0.32, "lead_s": 0.24, "rear_s": 0.26, "lead_up": 0.05}),
    (6.1, 0.9, {"f": 0.24, "lead_f": 0.26, "rear_f": 0.1, "lead_up": 0.08}),
    (7.8, 0.8, {"f": -0.22, "rear_f": -0.22, "bend": 13, "arm_l": 26, "arm_r": 22}),
    (9.3, 1.1, {"s": -0.32, "lead_s": -0.24, "rear_s": -0.26, "rear_up": 0.05}),
    (10.8, 0.7, {"punch_l": 0.5, "twist": 18, "f": 0.12, "lead_f": 0.14}),
)
HURT_DONE = (
    (1.0, 0.9, {"lead_up": 0.2, "lead_f": -0.16, "bend": 12, "side_bend": 6}),             # holds the leg up
    (3.2, 1.0, {"bend": 24, "nod": 20, "arm_l": 40, "arm_r": 40, "h": -0.1}),              # bends over it and breathes
    (5.2, 1.0, {"f": -0.24, "rear_f": -0.28, "lead_f": -0.2, "rear_up": 0.05, "bend": 8}),           # limps back
    (7.2, 1.0, {"s": -0.26, "rear_s": -0.24, "lead_s": -0.2, "rear_up": 0.07, "lead_up": 0.12}),     # hops aside
    (9.0, 0.9, {"lead_up": 0.14, "lead_f": 0.14, "f": 0.08, "h": -0.05, "bend": 10}),                # tries a step
    (10.8, 0.7, {"arm_l": 30, "arm_r": 24, "bend": 14, "f": -0.06}),
)


# An attack: its length and the second its blow arrives, the limb, the part aimed at and the attacker's key poses.
ATTACKS = {
    # the lead hand, straight
    "jab": {"length": 1.6, "contact": 0.55, "limb": ("hand", "l"), "target": "head", "keys": _keys(
        (0.0, {}), (0.25, {"twist": -6, "h": -0.03, "drive": 0.1}),
        (0.55, {"punch_l": 1.0, "twist": 14, "bend": 8, "drive": 1.0, "lead_f": 0.12, "lead_up": 0.01}),
        (0.72, {"punch_l": 0.95, "twist": 12, "bend": 7, "drive": 1.0, "lead_f": 0.12}),
        (1.1, {"drive": 0.25, "twist": -3}), (1.6, {}))},
    # the rear hand, straight, with the hips behind it
    "cross": {"length": 1.8, "contact": 0.68, "limb": ("hand", "r"), "target": "head", "keys": _keys(
        (0.0, {}), (0.35, {"twist": -22, "h": -0.06, "arm_r": 8, "drive": 0.1}),
        (0.68, {"punch_r": 1.0, "twist": 30, "bend": 12, "drive": 1.0, "lead_f": 0.14, "rear_up": 0.02}),
        (0.86, {"punch_r": 0.95, "twist": 34, "bend": 14, "drive": 1.0, "lead_f": 0.14}),
        (1.3, {"drive": 0.25, "twist": 6}), (1.8, {}))},
    # three quick straight hands, the last one the hardest
    "chain": {"length": 1.9, "contact": 1.05, "limb": ("hand", "l"), "target": "head", "keys": _keys(
        (0.0, {}), (0.2, {"drive": 0.3, "twist": -6}),
        (0.45, {"punch_l": 1.0, "twist": 12, "drive": 0.8, "lead_f": 0.1}),
        (0.75, {"punch_r": 1.0, "twist": -12, "drive": 0.9, "lead_f": 0.12}),
        (1.05, {"punch_l": 1.0, "twist": 16, "bend": 9, "drive": 1.0, "lead_f": 0.14}),
        (1.45, {"drive": 0.2}), (1.9, {}))},
    # the rear hand up under the chin, from a dip
    "uppercut": {"length": 1.9, "contact": 0.75, "limb": ("hand", "r"), "target": "chin", "keys": _keys(
        (0.0, {}), (0.42, {"h": -0.2, "bend": 20, "twist": -20, "arm_r": 40, "drive": 0.6}),
        (0.75, {"punch_r": 0.9, "h": 0.02, "twist": 24, "bend": -4, "drive": 1.0, "lead_f": 0.12}),
        (0.95, {"punch_r": 0.6, "h": 0.04, "twist": 26, "bend": -6, "drive": 0.9, "arm_r": -20}),
        (1.4, {"drive": 0.2}), (1.9, {}))},
    # the rear hand into the ribs, dropped low
    "body": {"length": 1.8, "contact": 0.7, "limb": ("hand", "r"), "target": "belly", "keys": _keys(
        (0.0, {}), (0.38, {"h": -0.2, "bend": 16, "twist": -20, "drive": 0.3}),
        (0.7, {"punch_r": 1.0, "h": -0.2, "twist": 30, "bend": 24, "drive": 1.0, "lead_f": 0.16}),
        (0.9, {"punch_r": 0.9, "h": -0.18, "twist": 30, "bend": 22, "drive": 1.0, "lead_f": 0.16}),
        (1.35, {"drive": 0.2}), (1.8, {}))},
    # the rear foot low into the shin
    "low_kick": {"length": 1.7, "contact": 0.6, "limb": ("foot", "r"), "target": "shin", "chamber_at": 0.34, "keys": _keys(
        (0.0, {}), (0.3, {"chamber": 1.0, "twist": -14, "bend": 2, "drive": 0.4, "h": -0.02}),
        (0.6, {"kick": 1.0, "twist": 32, "bend": -8, "drive": 1.0, "head_turn": -22, "arm_r": 26, "arm_l": -8}),
        (0.72, {"kick": 1.0, "twist": 36, "bend": -9, "drive": 1.0, "head_turn": -22, "arm_r": 26}),
        (1.05, {"chamber": 0.8, "drive": 0.4, "twist": 8}), (1.3, {}), (1.7, {}))},
    # the lead foot sideways into the thigh, to stop the other coming in
    "side_kick": {"length": 1.8, "contact": 0.65, "limb": ("foot", "l"), "target": "thigh", "chamber_at": 0.5, "keys": _keys(
        (0.0, {}), (0.35, {"chamber": 1.0, "twist": 30, "bend": -6, "drive": 0.4}),
        (0.65, {"kick": 1.0, "twist": 62, "bend": -14, "drive": 1.0, "head_turn": -40, "arm_l": 14, "arm_r": -10}),
        (0.82, {"kick": 1.0, "twist": 62, "bend": -14, "drive": 1.0, "head_turn": -40}),
        (1.2, {"chamber": 0.8, "drive": 0.3, "twist": 20}), (1.45, {}), (1.8, {}))},
    # the rear foot round to the head
    "high_kick": {"length": 2.0, "contact": 0.78, "limb": ("foot", "r"), "target": "head", "chamber_at": 0.75, "keys": _keys(
        (0.0, {}), (0.42, {"chamber": 1.0, "twist": -10, "drive": 0.5}),
        (0.78, {"kick": 1.0, "twist": 62, "bend": -26, "side_bend": -16, "drive": 1.0, "head_turn": -38, "arm_r": 40}),
        (0.94, {"kick": 0.96, "twist": 72, "bend": -26, "side_bend": -16, "drive": 1.0, "head_turn": -40, "arm_r": 40}),
        (1.35, {"chamber": 0.8, "drive": 0.3, "twist": 16}), (1.6, {}), (2.0, {}))},
    # the rear hand that puts the other down: the attacker then waits while he gets up
    "big_cross": {"length": 3.6, "contact": 0.72, "limb": ("hand", "r"), "target": "head", "keys": _keys(
        (0.0, {}), (0.4, {"twist": -28, "h": -0.08, "arm_r": 10, "drive": 0.15}),
        (0.72, {"punch_r": 1.0, "twist": 36, "bend": 16, "drive": 1.0, "lead_f": 0.18, "rear_up": 0.03}),
        (0.95, {"punch_r": 0.9, "twist": 42, "bend": 18, "drive": 1.0, "lead_f": 0.18}),
        (1.5, {"f": -0.2, "twist": 4}), (2.2, {"f": -0.14, "s": 0.16, "lead_s": 0.12, "rear_s": 0.12}),
        (3.0, {"f": -0.08, "s": -0.06, "lead_f": 0.1}), (3.6, {}))},
    # the last kick: the lead foot into the front leg above the knee; he goes down, and the hand is held out to pull him up
    "last_kick": {"length": 6.8, "contact": 0.65, "limb": ("foot", "l"), "target": "thigh", "chamber_at": 0.5, "keys": _keys(
        (0.0, {}), (0.35, {"chamber": 1.0, "twist": 30, "bend": -6, "drive": 0.4}),
        (0.65, {"kick": 1.0, "twist": 62, "bend": -14, "drive": 1.0, "head_turn": -40, "arm_l": 14, "arm_r": -10}),
        (0.82, {"kick": 1.0, "twist": 62, "bend": -14, "drive": 1.0, "head_turn": -40}),
        (1.3, {"chamber": 0.7, "drive": 0.3, "twist": 14}), (1.8, {"f": -0.04}), (2.6, {"f": -0.04}),
        (3.4, {"punch_r": 1.0, "arm_l": 55, "f": 0.4, "h": -0.14, "bend": 20, "lead_f": 0.38}),
        (4.15, {"punch_r": 1.0, "arm_l": 55, "f": 0.4, "h": -0.14, "bend": 20, "lead_f": 0.38}),
        (5.15, {"punch_r": 1.0, "arm_l": 55, "f": 0.28, "h": -0.03, "bend": 4, "lead_f": 0.38}),
        (5.5, {"punch_r": 1.0, "arm_l": 55, "f": 0.28, "h": -0.03, "bend": 4, "lead_f": 0.38}),
        (6.2, {"punch_r": 0.3, "f": 0.12, "lead_f": 0.12}), (6.8, {}))},
    # no blow: after the end the two step back, bow to each other, and breathe out
    "bow": {"length": 8.0, "contact": 0.5, "limb": None, "target": None, "keys": _keys(
        (0.0, {}), (1.0, {"f": -0.2, "lead_f": -0.14, "arm_l": 30, "arm_r": 26}),
        (2.4, {"f": -0.2, "lead_f": -0.14, "arm_l": 40, "arm_r": 36, "bend": 34, "nod": 18}),
        (3.4, {"f": -0.2, "lead_f": -0.14, "arm_l": 40, "arm_r": 36, "bend": 34, "nod": 18}),
        (4.6, {"f": -0.2, "lead_f": -0.14, "arm_l": 36, "arm_r": 32}),
        (6.2, {"f": -0.08, "s": 0.14, "arm_l": 30, "arm_r": 26, "bend": 10}), (8.0, {}))},
}

# An answer: the other's key poses, their seconds counted from the blow's arrival; `lands` says whether the blow reaches him.
ANSWERS = {
    "bow": {"lands": False, "keys": _keys(
        (-0.5, {}), (0.5, {"f": -0.2, "lead_f": -0.14, "arm_l": 30, "arm_r": 26}),
        (1.9, {"f": -0.2, "lead_f": -0.14, "arm_l": 40, "arm_r": 36, "bend": 30, "nod": 18}),
        (2.9, {"f": -0.2, "lead_f": -0.14, "arm_l": 40, "arm_r": 36, "bend": 30, "nod": 18}),
        (4.1, {"f": -0.2, "lead_f": -0.14, "arm_l": 36, "arm_r": 32}),
        (5.7, {"f": -0.08, "s": 0.14, "arm_l": 30, "arm_r": 26, "bend": 10}), (7.5, {}))},
    "take_head": {"lands": True, "keys": _keys(
        (-0.3, {}), (0.0, {}),
        (0.14, {"flinch": 0.7, "nod": -26, "bend": -16, "f": -0.14, "h": -0.04, "rear_f": -0.16}),
        (0.45, {"flinch": 0.5, "nod": -10, "bend": -6, "f": -0.18, "rear_f": -0.18, "lead_f": -0.1}),
        (0.85, {"f": -0.08, "rear_f": -0.06}))},
    "take_body": {"lands": True, "keys": _keys(
        (-0.3, {}), (0.0, {}),
        (0.14, {"flinch": 0.6, "bend": 30, "h": -0.16, "f": -0.1, "rear_f": -0.14}),
        (0.5, {"flinch": 0.3, "bend": 24, "h": -0.12, "f": -0.14, "rear_f": -0.14, "arm_r": 14}),
        (0.9, {"bend": 6, "f": -0.05}))},
    "take_leg": {"lands": True, "keys": _keys(
        (-0.3, {}), (0.0, {}),
        (0.14, {"flinch": 0.6, "bend": 24, "side_bend": 8, "h": -0.22, "f": -0.05, "lead_f": -0.14, "lead_up": 0.09}),
        (0.5, {"flinch": 0.3, "bend": 14, "h": -0.14, "f": -0.1, "lead_f": -0.12, "rear_f": -0.1}),
        (0.9, {"h": -0.04, "f": -0.04}))},
    # he steps in to attack and meets the blow on the way
    "stopped": {"lands": True, "keys": _keys(
        (-0.55, {}), (-0.3, {"lead_f": 0.18, "lead_up": 0.08, "f": 0.06}),
        (0.0, {"f": 0.2, "lead_f": 0.2, "rear_f": 0.04, "arm_r": 10}),
        (0.14, {"flinch": 0.6, "bend": 26, "h": -0.2, "f": 0.1, "lead_f": 0.02, "rear_f": -0.04, "lead_up": 0.07}),
        (0.5, {"flinch": 0.3, "bend": 14, "h": -0.14, "f": -0.08, "lead_f": -0.08, "rear_f": -0.1}),
        (0.9, {"h": -0.04, "f": -0.04}))},
    # both hands up before the face: `meets` names what the blow arrives at in place of the part it was thrown at
    "block": {"lands": False, "meets": "guard", "keys": _keys(
        (-0.35, {}), (-0.08, {"arm_l": -38, "arm_r": -42, "nod": 12, "bend": 8, "h": -0.05}),
        (0.0, {"arm_l": -38, "arm_r": -42, "nod": 12, "bend": 8, "h": -0.05}),
        (0.12, {"arm_l": -30, "arm_r": -34, "nod": 14, "bend": 0, "f": -0.12, "rear_f": -0.12}),
        (0.4, {"arm_l": -34, "arm_r": -38, "nod": 12, "bend": 4, "f": -0.08, "rear_f": -0.08}), (0.9, {}))},
    "duck": {"lands": False, "keys": _keys(
        (-0.35, {}), (-0.03, {"h": -0.34, "bend": 30, "nod": 8}), (0.2, {"h": -0.34, "bend": 30, "nod": 8}),
        (0.75, {}))},
    "slip": {"lands": False, "keys": _keys(
        (-0.35, {}), (-0.02, {"h": -0.18, "s": 0.16, "side_bend": -20, "bend": 8, "tilt": 8}),
        (0.22, {"h": -0.18, "s": 0.16, "side_bend": -20, "bend": 8, "tilt": 8}), (0.75, {}))},
    "lean_back": {"lands": False, "keys": _keys(
        (-0.35, {}), (-0.02, {"bend": -26, "f": -0.14, "rear_f": -0.14, "nod": 10, "h": -0.05}),
        (0.22, {"bend": -26, "f": -0.14, "rear_f": -0.14, "nod": 10, "h": -0.05}), (0.7, {}))},
    "step_back": {"lands": False, "keys": _keys(
        (-0.4, {}), (-0.02, {"f": -0.34, "rear_f": -0.36, "lead_f": -0.3, "rear_up": 0.02}),
        (0.35, {"f": -0.34, "rear_f": -0.36, "lead_f": -0.32}), (0.95, {}))},
    # knocked down on one knee, and up again by himself
    "down": {"lands": True, "keys": _keys(
        (-0.3, {}), (0.0, {}),
        (0.16, {"flinch": 0.8, "nod": -28, "bend": -20, "f": -0.18, "rear_f": -0.24}),
        (0.6, {"flinch": 0.4, "bend": 30, "h": -0.44, "f": -0.24, "rear_f": -0.5, "rear_s": 0.04, "arm_l": 34, "arm_r": 40, "nod": 16}),
        (1.6, {"bend": 26, "h": -0.44, "f": -0.24, "rear_f": -0.5, "arm_l": 34, "arm_r": 40, "nod": -6}),
        (2.4, {"bend": 10, "h": -0.1, "f": -0.14, "rear_f": -0.2}),
        (2.85, {}))},
    # down on one knee, and up again by the winner's hand
    "knee": {"lands": True, "keys": _keys(
        (-0.3, {}), (0.0, {}),
        (0.16, {"flinch": 0.8, "nod": -28, "bend": -18, "f": -0.14, "rear_f": -0.2}),
        (0.7, {"flinch": 0.4, "bend": 26, "h": -0.42, "f": -0.2, "rear_f": -0.45, "rear_s": 0.04, "arm_l": 30, "arm_r": 40, "nod": 12}),
        (1.8, {"bend": 18, "h": -0.42, "f": -0.2, "rear_f": -0.45, "arm_l": 30, "arm_r": 40, "nod": 16}),
        (2.8, {"bend": 12, "h": -0.42, "f": -0.2, "rear_f": -0.45, "arm_l": 30, "nod": -8}),
        (3.5, {"bend": 10, "h": -0.4, "f": -0.18, "rear_f": -0.45, "punch_r": 1.0, "arm_l": 55, "nod": -8}),
        (4.5, {"h": -0.06, "f": -0.08, "rear_f": -0.14, "punch_r": 1.0, "arm_l": 45}),
        (5.4, {"h": -0.06, "f": -0.08, "rear_f": -0.14, "punch_r": 1.0, "arm_l": 45}),
        (6.02, {}))},
}


def blend_keys(key_list: list,
               at: float) -> dict:
    """Give me the pose at second `at` of a list of key poses; a number a key leaves out is 0 there."""

    if at <= key_list[0][0]:
        return dict(key_list[0][1])
    for (start, before), (end, after) in zip(key_list, key_list[1:]):
        if at <= end:
            share = smooth((at - start) / (end - start))
            return {name: before.get(name, 0.0) * (1 - share) + after.get(name, 0.0) * share for name in {*before, *after}}

    return dict(key_list[-1][1])


def find_held_out_hand_height(at: float) -> float:
    """Give me how high the winner holds his hand out at second `at` of the last kick, in metres."""

    share = smooth((at - HAND_RISES_FROM_S) / (HAND_RISES_TO_S - HAND_RISES_FROM_S))

    return HAND_LOW_M + (HAND_HIGH_M - HAND_LOW_M) * share


def find_pulse(t: float,
               centre: float,
               half_width: float) -> float:
    """Give me how far one thing done in the loop is along: 0 outside it, 1 at its `centre` second."""

    distance = (t - centre + STANCE_PERIOD_S / 2) % STANCE_PERIOD_S - STANCE_PERIOD_S / 2
    if abs(distance) >= half_width:
        return 0.0

    return (1 + math.cos(math.pi * distance / half_width)) / 2


def stance_pose(is_short: bool,
                t: float,
                is_hurt: bool = False) -> dict:
    """Give me the ready stance at second `t`: what a fighter does between blows (steps, feints, circles, breathes) over
    the short one's bounce, the tall one's sway, or the weight on the rear leg of one whose front leg is hurt."""

    beat = 2 * math.pi * t / BOUNCE_PERIOD_S
    if is_hurt:
        base = {"h": -0.06 + 0.012 * math.sin(beat * 2), "f": -0.14, "s": -0.04, "bend": 13, "side_bend": 5, "lead_f": -0.1,
                "lead_up": 0.05, "arm_l": 12, "arm_r": 10, "twist": -8}
        done_list = HURT_DONE
    elif is_short:
        hop = max(0.0, math.sin(beat * 6))
        base = {"h": 0.022 * math.sin(beat * 6), "f": 0.04 * math.sin(beat * 2), "lead_up": 0.022 * hop, "rear_up": 0.022 * hop,
                "lead_f": 0.03 * math.sin(beat * 2)}
        done_list = SHORT_DONE
    else:
        step_lead, step_rear = max(0.0, math.sin(beat * 3)), max(0.0, -math.sin(beat * 3))
        base = {"h": 0.014 * math.sin(beat * 6 + 2.1), "f": 0.035 * math.sin(beat), "s": 0.035 * math.sin(beat * 2),
                "lead_up": 0.04 * step_lead, "rear_up": 0.04 * step_rear, "lead_s": 0.05 * math.sin(beat * 2),
                "twist": 6 * math.sin(beat * 2)}
        done_list = TALL_DONE
    weighted_list = [(pose, find_pulse(t=t, centre=centre, half_width=half_width)) for centre, half_width, pose in done_list]

    return add_poses((base, 1.0), *weighted_list)


def add_poses(*weighted_list: tuple) -> dict:
    """Give me the sum of (pose, weight) pairs."""

    total = {}
    for pose, weight in weighted_list:
        for name, value in pose.items():
            total[name] = total.get(name, 0.0) + value * weight

    return total


def find_stance_part(is_short: bool,
                     at: float,
                     length: float,
                     is_hurt_before: bool = False,
                     is_hurt_after: bool = False) -> dict:
    """Give me how much of the stance's bounce a clip holds at second `at`: all of it at both ends, none in between."""

    leaving = 1 - smooth(at / BLEND_IN_S)
    returning = smooth((at - (length - BLEND_OUT_S)) / BLEND_OUT_S)
    first = stance_pose(is_short=is_short, t=at, is_hurt=is_hurt_before)
    last = stance_pose(is_short=is_short, t=at - length, is_hurt=is_hurt_after)

    return add_poses((first, leaving), (last, returning))
