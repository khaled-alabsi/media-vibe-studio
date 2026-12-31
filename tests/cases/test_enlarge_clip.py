"""A filmed clip is enlarged on the PC, and a second take of a scene is enlarged instead of the first one."""

import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "enlarge_clip.sh"

# Stand-ins for the programs that reach the PC. A clip here is a text file: "large ..." is an enlarged one, everything else was filmed
STAND_IN_DICT = {
    "ssh": "#!/bin/bash\necho 'CLIP ENLARGED: 124 frames'\n",
    "scp": "#!/bin/bash\nfor last in \"$@\"; do :; done\n"
           "case \"$last\" in pc:*) for one in \"$@\"; do case \"$one\" in *.mp4) cp \"$one\" \"$PC/sent\" ;; esac; done ;; *) echo \"large $(cat \"$PC/sent\")\" > \"$last\" ;; esac\n",
    "ffprobe": "#!/bin/bash\nfor last in \"$@\"; do :; done\ncase \"$(cat \"$last\")\" in large*) echo 1872 ;; *) echo 1248 ;; esac\n",
}


def _enlarge(folder: Path) -> str:
    """Run the script on the scene h3-hands of the folder, and give me what it said."""

    program_folder = folder / "programs"
    program_folder.mkdir(exist_ok=True)
    for name, text in STAND_IN_DICT.items():
        (program_folder / name).write_text(text)
        (program_folder / name).chmod(0o755)
    environment = {**os.environ, "PATH": f"{program_folder}:{os.environ['PATH']}", "PC": str(folder), "TMPDIR": str(folder)}
    run = subprocess.run(args=["bash", str(SCRIPT), str(folder), "h3-hands"], capture_output=True, text=True, env=environment, timeout=60)

    return run.stdout + run.stderr


def test_a_filmed_clip_is_enlarged_and_stays_as_it_was_filmed():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "h3-hands.mp4").write_text("take one")
        said = _enlarge(folder=folder)
        harness.check("it says so", "CLIP ENLARGED" in said, said)
        harness.check("the clip is the large one", (folder / "h3-hands.mp4").read_text().strip() == "large take one")
        harness.check("the filmed one stays", (folder / "h3-hands-as-filmed.mp4").read_text() == "take one")


def test_a_second_take_is_the_one_that_is_enlarged_defect():
    # A scene filmed a second time was enlarged from the first take again, whose copy "as filmed" still lay in the folder.
    # A clip of the filmed size that differs from that copy is a new take now and takes its place.
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "h3-hands-as-filmed.mp4").write_text("take one")
        (folder / "h3-hands.mp4").write_text("take two")
        _enlarge(folder=folder)
        harness.check("the large clip is the second take", (folder / "h3-hands.mp4").read_text().strip() == "large take two")
        harness.check("the copy is the second take too", (folder / "h3-hands-as-filmed.mp4").read_text() == "take two")


def test_a_clip_that_is_large_already_is_enlarged_from_its_filmed_copy():
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "h3-hands-as-filmed.mp4").write_text("take one")
        (folder / "h3-hands.mp4").write_text("large take one")
        _enlarge(folder=folder)
        harness.check("it is enlarged once, not twice", (folder / "h3-hands.mp4").read_text().strip() == "large take one")
