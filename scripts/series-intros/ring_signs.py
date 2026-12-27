"""The signs of our own on the ring's stones: each one figure of curved, joined lines, as carved in old rock.

A line is a list of points in the units of its sign, from -1 to 1 with y towards the ring's middle. No sign is a letter,
a digit, a star, a cross, a crescent, an eye or a thing a viewer can name. `build_mask` gives a sign as the picture that
the stone's material reads: how deep in the cut each place is, and how near the cut it is.
"""

import math

import numpy as np

import render_door

LINE_HALF = 0.085                                  # half a cut's width, in the sign's units
HALO_REACH = 0.3                                   # how far round a cut its glow falls on the stone
MASK_SIDE, MASK_REACH = 384, 1.5                   # pixels a side, and how far from the sign's middle they reach


def draw_arc(middle_x, middle_y, radius, from_degrees, to_degrees):
    """The points of a curved line."""
    steps = max(8, int(abs(to_degrees - from_degrees) / 8))
    angle_list = [math.radians(from_degrees + (to_degrees - from_degrees) * step / steps) for step in range(steps + 1)]

    return [(middle_x + radius * math.cos(angle), middle_y + radius * math.sin(angle)) for angle in angle_list]


def draw_spiral(middle_x, middle_y, from_radius, to_radius, from_degrees, turn_degrees):
    """The points of a spiral that grows from `from_radius` to `to_radius`."""
    steps = max(12, int(abs(turn_degrees) / 10))
    point_list = []
    for step in range(steps + 1):
        share = step / steps
        angle = math.radians(from_degrees + turn_degrees * share)
        radius = from_radius + (to_radius - from_radius) * share
        point_list.append((middle_x + radius * math.cos(angle), middle_y + radius * math.sin(angle)))

    return point_list


def draw_curve(start, pull_one, pull_two, end):
    """The points of a bent line from `start` to `end`, drawn towards the two pull points."""
    point_list = []
    for step in range(17):
        share = step / 16
        weight_list = ((1 - share) ** 3, 3 * (1 - share) ** 2 * share, 3 * (1 - share) * share ** 2, share ** 3)
        point = tuple(sum(weight * corner[axis] for weight, corner in zip(weight_list, (start, pull_one, pull_two, end)))
                      for axis in (0, 1))
        point_list.append(point)

    return point_list


def draw_pit(middle_x, middle_y):
    """A round pit: small turns close enough to fill it."""

    return draw_spiral(middle_x, middle_y, 0.0, 0.1, 0, 720)


def turn_lines(line_list, degrees):
    """The lines of a sign turned about its middle."""
    cosine, sine = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))

    return [[(x * cosine - y * sine, x * sine + y * cosine) for x, y in line] for line in line_list]


def build_spiral_with_tail():
    spiral = draw_spiral(0.0, 0.05, 0.08, 0.72, 100, 610)
    end_x, end_y = spiral[-1]

    return [spiral, draw_curve((end_x, end_y), (end_x + 0.03, end_y + 0.4), (0.8, 0.65), (0.98, 0.45))]


def build_drop_in_open_ring():

    return [draw_curve((-0.05, 0.6), (0.0, 0.2), (0.4, -0.05), (0.28, -0.3)), draw_arc(0.0, -0.22, 0.29, -16, -196),
            draw_curve((-0.28, -0.3), (-0.4, -0.02), (-0.1, 0.2), (-0.05, 0.6)), draw_arc(0.0, 0.0, 0.88, 228, 530)]


def build_two_hooks():
    line_list = [draw_curve((-0.6, -0.8), (-0.95, -0.25), (-0.9, 0.55), (-0.5, 0.78)),
                 draw_spiral(-0.5, 0.45, 0.33, 0.1, 90, -340),
                 draw_curve((-0.6, -0.8), (-0.2, -0.68), (0.3, -0.72), (0.8, -0.62)),
                 draw_curve((0.8, -0.62), (0.98, -0.35), (0.88, -0.02), (0.55, 0.0)),
                 draw_spiral(0.55, -0.22, 0.22, 0.07, 90, 320)]

    return turn_lines(line_list=line_list, degrees=-28)


def build_loop_with_forked_end():

    return [draw_curve((-0.15, -0.1), (-0.2, -0.95), (-0.95, -0.95), (-0.85, -0.45)),
            draw_curve((-0.85, -0.45), (-0.75, -0.05), (-0.4, 0.0), (-0.15, -0.1)),
            draw_curve((-0.15, -0.1), (0.15, -0.2), (0.25, 0.05), (0.2, 0.2)),
            draw_curve((0.2, 0.2), (0.1, 0.65), (-0.45, 0.8), (-0.5, 0.45)),
            draw_curve((0.2, 0.2), (0.45, 0.6), (0.95, 0.5), (0.85, 0.1)),
            draw_curve((0.85, 0.1), (0.78, -0.1), (0.55, -0.05), (0.58, 0.15))]


def build_wave_over_pit():

    return [draw_curve((-0.95, 0.15), (-0.7, 0.75), (-0.5, 0.65), (-0.35, 0.35)),
            draw_curve((-0.35, 0.35), (-0.2, 0.0), (0.0, 0.05), (0.15, 0.4)),
            draw_curve((0.15, 0.4), (0.35, 0.82), (0.55, 0.75), (0.65, 0.45)),
            draw_curve((0.65, 0.45), (0.72, 0.22), (0.85, 0.2), (0.95, 0.35)),
            draw_pit(-0.3, -0.4)]


def build_nested_arcs_with_pit():
    """The inner arc is open on one side and the pit stands outside the arcs, so the sign never reads as a wireless one."""

    return [draw_arc(-0.08, -0.25, 0.9, -4, 178), draw_arc(-0.05, -0.27, 0.6, 2, 188), draw_arc(-0.14, -0.24, 0.3, 70, 205),
            draw_pit(0.6, -0.68)]


# by the marked block's place on the ring: the spiral and the loop stand on the two blocks that light first
SIGN_LIST = [build_drop_in_open_ring(), build_two_hooks(), build_loop_with_forked_end(), build_spiral_with_tail(),
             build_wave_over_pit(), build_nested_arcs_with_pit()]


def build_mask(line_list, seed):
    """The sign's picture, MASK_SIDE pixels a side with its bottom row first: red is how deep in the cut a place is (1 on a
    line's middle, 0 outside it), green is how near the cut it is."""
    axis = np.linspace(-MASK_REACH, MASK_REACH, MASK_SIDE)
    x, y = np.meshgrid(axis, axis)
    # 1. how far each place is from the nearest line, and how wide the chisel cut there: its width swells and thins
    off_array = np.full(x.shape, np.inf)
    for line in line_list:
        for (start_x, start_y), (end_x, end_y) in zip(line, line[1:]):
            way_x, way_y = end_x - start_x, end_y - start_y
            share = np.clip(((x - start_x) * way_x + (y - start_y) * way_y) / max(way_x ** 2 + way_y ** 2, 1e-9), 0, 1)
            off_array = np.minimum(off_array, np.hypot(x - start_x - share * way_x, y - start_y - share * way_y))
    half_array = LINE_HALF * (1 + 0.35 * render_door.smooth_noise(x, y, 0.22, seed))
    # 2. the edges break unevenly
    broken_array = (off_array + 0.028 * render_door.smooth_noise(x, y, 0.07, seed + 1)
                    + 0.012 * render_door.smooth_noise(x, y, 0.025, seed + 2))
    cut_array = np.clip(1 - broken_array / half_array, 0, 1)
    halo_array = np.exp(-(off_array / HALO_REACH) ** 2)

    return np.stack((cut_array, halo_array, np.zeros(x.shape), np.ones(x.shape)), axis=-1).astype(np.float32)
