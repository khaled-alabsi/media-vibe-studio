"""The still pictures of the fight's posters are drawn in the shape their place on the poster has."""

from __future__ import annotations

import __future__ as compiler_future

import ast
import time
import types
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "what-if-fight" / "draw_fight.py"
BACK_SHARE = 7 / 9          # the shape `duel_poster.contract.json` asks of the drawing on its back
CLIP_SIZE = (1080, 1920)


def _draw_stills(wanted_list: list[str]) -> tuple[list[tuple[int, int]], tuple[int, int]]:
    """The sizes the named stills are drawn at, and the size Blender is left at, with Blender stood in for."""

    size_list = []
    render = types.SimpleNamespace(resolution_x=CLIP_SIZE[0], resolution_y=CLIP_SIZE[1], filepath="",
                                   image_settings=types.SimpleNamespace(file_format="JPEG"))
    record = lambda write_still: size_list.append((render.resolution_x, render.resolution_y))
    bpy = types.SimpleNamespace(context=types.SimpleNamespace(scene=types.SimpleNamespace(render=render)),
                                ops=types.SimpleNamespace(render=types.SimpleNamespace(render=record)))
    tree = ast.parse(SCRIPT_PATH.read_text(encoding="utf-8"))
    kept_list = [node for node in tree.body
                 if (isinstance(node, ast.FunctionDef) and node.name == "draw_still")
                 or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("PORTRAITS", "STILL_SIZES"))]
    name_dict = {"bpy": bpy, "time": time, "Path": Path}
    exec(compile(ast.Module(body=kept_list, type_ignores=[]), str(SCRIPT_PATH), "exec",
                 flags=compiler_future.annotations.compiler_flag), name_dict)
    fight = types.SimpleNamespace(clear_keys=lambda: None, pose_picture=lambda name: None)
    for wanted in wanted_list:
        name_dict["draw_still"](fight=fight, blow_dict={}, wanted=wanted, out_dir=Path("."))

    return size_list, (render.resolution_x, render.resolution_y)


def test_the_faceoff_is_drawn_in_the_shape_of_the_posters_back_defect() -> None:
    # defect: the two face to face were drawn as tall as a clip, taller than their place on the back of the poster
    # fix: that still is drawn 7:9, and the size of the clips is put back after it
    size_list, left_size = _draw_stills(["faceoff@0", "portrait_sparrow@0"])
    width, height = size_list[0]
    harness.check("the faceoff still is 7:9", abs(width / height - BACK_SHARE) < 0.002, f"drawn {width} x {height}")
    harness.check("a portrait after it is drawn as tall as a clip", size_list[1] == CLIP_SIZE, f"drawn {size_list[1]}")
    harness.check("the size of the clips is put back", left_size == CLIP_SIZE, f"left at {left_size}")
