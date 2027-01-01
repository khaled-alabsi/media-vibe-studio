"""A changed scene reaches the PC before its videos are freed to be drawn again."""

import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "song-videos"
# Stands in for the PC: $FAR is its disk. Each freed video is written down with the scene that lies on the PC at that moment.
FAKE_SSH = """#!/bin/bash
cd "$FAR" || exit 1
case "${!#}" in
  dir*) ls scenes ;;
  *stop_drawing_pc.ps1*) line=${!#}; echo "${line##* } $(cat scenes/wood.js)" >> "$FAR.freed" ;;
  powershell*) while IFS= read -r file; do [ -f "$file" ] && shasum "$file" | tr -s ' '; done; echo END ;;
  tar*) [ -z "$BROKEN" ] || exit 255; tar -xf - ;;
esac
"""
FILE_DICT = {"scenes/wood.js": "// new", "assets/wood-fern-0.webp": "leaf", "held_pictures.mjs": "", "loaded_files.mjs": "", "render_visualizer.mjs": "",
             "visualizer_page.html": 'import "./scenes/wood.js";'}


def _bring_wood(folder: Path,
                arguments: tuple[str, ...] = (),
                is_broken: bool = False) -> tuple[subprocess.CompletedProcess, list[str]]:
    """Bring the effect `wood` to the stand-in for the PC, whose scene is an older one; give the answer and the freed videos."""

    near = folder / "home" / "projects" / "mvs-sp" / "song_visualizer"
    studio = folder / "home" / "projects" / "media-vibe-studio"
    far = folder / "far"
    for path in (near / "scenes", near / "assets", near / "kit", far / "scenes", far / "assets", far / "kit", folder / "bin", studio / "internal" / "works" / "song-visualizer"):
        path.mkdir(parents=True)
    for name, text in FILE_DICT.items():
        (near / name).write_text(text, encoding="utf-8")
    (far / "scenes" / "wood.js").write_text("// old", encoding="utf-8")
    (studio / "internal" / "works" / "song-visualizer" / "videos-to-draw.txt").write_text("a-song:wood:wide:3060:4k\na-song:wood:tall:3060:4k\nother:lake:wide:3060\n", encoding="utf-8")
    (studio / "scripts").mkdir()
    (studio / "scripts" / "song-videos").symlink_to(SCRIPTS)
    for name, text in {"ssh": FAKE_SSH, "scp": "#!/bin/bash\n"}.items():
        (folder / "bin" / name).write_text(text, encoding="utf-8")
        (folder / "bin" / name).chmod(0o755)

    environment = {**os.environ, "HOME": str(folder / "home"), "PATH": f"{folder / 'bin'}:{os.environ['PATH']}", "FAR": str(far), "BROKEN": "yes" if is_broken else "",
                   "SEND_PAUSE_S": "0", "SEND_TRIES": "2"}
    answer = subprocess.run(["/bin/bash", str(SCRIPTS / "bring_effect_to_pc.sh"), "wood", *arguments], env=environment, capture_output=True, text=True, check=False)
    freed = folder / "far.freed"

    return answer, freed.read_text(encoding="utf-8").splitlines() if freed.exists() else []


def test_a_video_is_freed_only_when_its_new_scene_is_there_defect():
    # What was wrong: the videos were freed by hand before the new scene was sent, a drawing row took one at once, and its hour of drawing showed the old scene.
    # What the fix changed: the script that sends the scene frees the videos itself, after every file is equal on both sides.
    with tempfile.TemporaryDirectory() as folder_name:
        answer, freed_list = _bring_wood(folder=Path(folder_name), arguments=("--draw-again",))
    harness.check("it ends well", answer.returncode == 0, answer.stdout + answer.stderr)
    harness.check("both videos of the effect are freed, over the new scene", freed_list == ["a-song-wood // new", "a-song-wood-tall // new"], str(freed_list))


def test_no_video_is_freed_when_the_files_did_not_arrive():
    with tempfile.TemporaryDirectory() as folder_name:
        answer, freed_list = _bring_wood(folder=Path(folder_name), arguments=("--draw-again",), is_broken=True)
    harness.check("it fails", answer.returncode == 1, answer.stdout)
    harness.check("nothing is freed", freed_list == [], str(freed_list))


def test_finished_videos_stay_without_the_wish():
    with tempfile.TemporaryDirectory() as folder_name:
        answer, freed_list = _bring_wood(folder=Path(folder_name))
    harness.check("it ends well", answer.returncode == 0, answer.stdout + answer.stderr)
    harness.check("nothing is freed", freed_list == [], str(freed_list))
