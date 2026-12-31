"""An effect goes to the PC with every file it draws with, also when that file belongs to another effect."""

import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT_DIR = Path(__file__).resolve().parents[2] / "scripts" / "song-videos"
FILE_DICT = {"scenes/dance.js": 'import * as THREE from "three";\nimport {\n  hash,\n} from "../kit/plants.js";\nimport {buildGarden} from "./garden.js";\n',
             "scenes/garden.js": 'import {hash} from "../kit/plants.js";\nimport {pond} from "../kit/light.js";\n',
             "kit/plants.js": 'import {clamp} from "./song.js";\n',
             "kit/light.js": 'import {hash} from "./plants.js";\n',
             "kit/song.js": "export const clamp = 1;\n",
             "kit/other.js": "export const other = 1;\n"}


def _list_files(folder: Path,
                scene: str) -> subprocess.CompletedProcess:
    """Run the shell function in the folder."""

    command = f'set -u; source "{SCRIPT_DIR}/imported_files.sh"; imported_files "{scene}"'

    return subprocess.run(["/bin/bash", "-c", command], cwd=folder, capture_output=True, text=True, check=False)


def _write_files(folder: Path) -> None:
    """Write the small project of the test."""

    for name, text in FILE_DICT.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_the_garden_another_effect_dances_in_goes_to_the_pc_too_defect():
    # What was wrong: the scene emberdance draws the garden of embergarden, and the PC kept its older garden, since only files named after the effect were sent.
    # What the fix changed: the scripts send every file the scene imports.
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _write_files(folder=folder)
        near = _list_files(folder=folder, scene="scenes/dance.js")
        _write_files(folder=folder / "song_visualizer")
        far = _list_files(folder=folder, scene="song_visualizer/scenes/dance.js")
    expected_list = ["kit/light.js", "kit/plants.js", "kit/song.js", "scenes/dance.js", "scenes/garden.js"]
    harness.check("every imported file once, and no other", sorted(near.stdout.split()) == expected_list, near.stdout + near.stderr)
    far_list = [f"song_visualizer/{name}" for name in expected_list]
    harness.check("the same from the folder above", sorted(far.stdout.split()) == far_list, far.stdout + far.stderr)


def test_a_missing_import_is_named():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _write_files(folder=folder)
        (folder / "kit" / "light.js").unlink()
        answer = _list_files(folder=folder, scene="scenes/dance.js")
    harness.check("it fails", answer.returncode == 1, str(answer.returncode))
    harness.check("it names the file", "kit/light.js is imported and does not exist" in answer.stderr, answer.stderr)


def test_every_script_that_sends_an_effect_asks_for_its_imports():
    for name in ("bring_effect_to_pc.sh", "draw_draft_on_pc.sh", "draw_stills_on_pc.sh"):
        text = (SCRIPT_DIR / name).read_text(encoding="utf-8")
        harness.check(name, "imported_files.sh" in text and 'imported_files "' in text, "it does not call imported_files")
