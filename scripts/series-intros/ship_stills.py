"""Two stills of the Star Trek intro's ship, our own design, for the videos' own scenes, on a clear sky.

    Blender -b -P ship_stills.py -- <out folder> <a,b,c>   ship-<view>.png, the ship alone on a clear ground

`a` shows the ship from its side, small in the frame; `b` shows it from behind and a little above, flying away; `c`
shows it close and slanting, its other end towards the viewer. The page or the caller puts the photo of the night sky
behind it.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parts  # noqa: E402

# the ship's turn in degrees (about its x, y and z), the frame's pixel its middle stands on, and its distance
VIEW_DICT = {"a": ((12, -4, 14), (540, 830), 52.0),
             "b": ((2, 13, 82), (540, 870), 23.0),
             "c": ((10, 8, -42), (540, 860), 30.0)}


def render_view(out, view):
    """One view of the ship, lit as in the intro."""
    turn, (screen_x, screen_y), away = VIEW_DICT[view]
    scene = parts.clear_scene()
    parts.add_camera()
    ship, _engines = parts.build_ship()
    ship.rotation_euler = Euler(tuple(math.radians(degrees) for degrees in turn), "XYZ")
    ship.location = parts.place_on_screen(screen_x, screen_y, away)
    parts.set_world((0.05, 0.07, 0.12), 0.5)
    parts.add_sun((0.9, -0.35, 0.45), 6.0, (1.0, 0.95, 0.86), 0.009)
    parts.add_sun((0.3, -0.2, -1.0), 0.7, (1.0, 0.72, 0.45), 0.6)
    parts.add_sun((-0.8, 0.4, 0.5), 1.1, (0.45, 0.6, 1.0), 0.3)
    scene.render.filepath = str(out / f"ship-{view}.png")
    bpy.ops.render.render(write_still=True)


def main():
    out, views = sys.argv[sys.argv.index("--") + 1:]
    for view in views.split(","):
        render_view(Path(out).resolve(), view)


main()
