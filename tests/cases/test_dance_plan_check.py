"""The check of a dancing video's plan (`scripts/song-videos/check_dance_plan.mjs`), run on a small scene written here with a small kit of its own."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "check_dance_plan.mjs"
KIT_DICT = {
    "song.js": "export const smooth = () => 0;\n",
    "dancing-plan.js": """export const one = (own) => [{x: 0, z: 0, ...own}];
export const findShot = (shotList, beat) => ({shot: shotList[Math.floor(beat / 8) % shotList.length], inShot: beat % 8, share: 0});
"""}
SCENE = """import * as THREE from "three";
import {one} from "../kit/dancing-plan.js";
import {buildStage} from "../kit/stage.js";
const PLACE = new THREE.Vector3(1, 2, 3);
const MOVE_DICT = Object.fromEntries(Array.from({length: DANCES}, (_, number) => [`move${number}`, {clip: `eva-${number}`}]));
const helper = () => one({move: "move0"});
const PART_LIST = PARTS.map((moveList, number) => ({from: number * 16, shots: [{lay: helper}, {lay: ({isTall}) => moveList.flatMap((move) => one({move, isTall}))}]}));
export async function buildTestdance({renderer}) { return buildStage(renderer, PLACE); }
"""


def _check_dance(dances: int,
                 parts: str) -> tuple[int, str]:
    """Give me the check's exit status and words for a scene of so many dances, whose parts dance these moves after a first shot that always dances move0."""

    root = Path(tempfile.mkdtemp())
    for name, text in KIT_DICT.items():
        kit_file = root / "song_visualizer" / "kit" / name
        kit_file.parent.mkdir(parents=True, exist_ok=True)
        kit_file.write_text(text, encoding="utf-8")
    (root / "package.json").write_text('{"type": "module"}', encoding="utf-8")
    scene_file = root / "song_visualizer" / "scenes" / "testdance.js"
    scene_file.parent.mkdir()
    scene_file.write_text(SCENE.replace("DANCES", str(dances)).replace("PARTS", parts), encoding="utf-8")
    node = shutil.which("node") or str(max(Path.home().glob(".nvm/versions/node/*/bin/node")))
    result = subprocess.run(args=[node, str(SCRIPT), str(root), "testdance"], capture_output=True, text=True, check=False)

    return result.returncode, result.stdout + result.stderr


def test_a_plan_with_eight_dances_and_no_move_too_often_is_right():
    exit_status, said = _check_dance(dances=8, parts='[["move1", "move2", "move3"], ["move4", "move5"], ["move6", "move7"]]')
    harness.check("the plan is right", exit_status == 0 and "8 dances, 8 moves, 3 parts, RIGHT" in said, said)


def test_a_move_in_more_than_three_parts_is_named_defect():
    # Defect: the plans of the first dancing videos let one move come in up to fourteen parts of the song, unnamed, and the videos got boring.
    # Now the check runs every shot of the plan and names each such move, also one that a helper of the scene brings in.
    exit_status, said = _check_dance(dances=8, parts='[["move1", "move2", "move3"], ["move4"], ["move5"], ["move6", "move7"]]')
    harness.check("the move of the helper is named with its parts", exit_status == 1 and "move0: comes in 4 parts of the song (beats 0, 16, 32, 48), 3 at most" in said, said)


def test_too_few_dances_and_a_move_without_a_clip_are_named():
    _, said = _check_dance(dances=3, parts='[["move1", "move9"]]')
    harness.check("three dances are too few", "3 dances, 8 at least" in said, said)
    harness.check("the unknown move is named", 'asks for the move "move9"' in said, said)
    harness.check("the move nobody dances is named", "move2: nobody dances it" in said, said)
