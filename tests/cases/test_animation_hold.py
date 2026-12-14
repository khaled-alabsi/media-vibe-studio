"""An animation of a studio project that holds is followed by that much quiet in the full video, as in the Studio's preview."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from support import harness

from models import output_contract
from services import studio_project_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer


def test_the_full_build_keeps_an_animations_hold_defect():
    # Defect: the full build wrote every animation with a hold of 0, so a project's hold (a quote card standing longer, the
    # closing question held before the end) was in the Studio's preview and missing from the video. Fix: the build passes the
    # project's hold on, kept between 0 and 3 s.
    project = project_store.create_project(Path(tempfile.mkdtemp()), "Arcade night", "long", "admin")
    project["scenes"][0]["animations"] = [{"words": "Press start.", "mood": "calm", "events": []},
                                          {"words": "Game over.", "mood": "calm", "events": [], "hold": 1.5},
                                          {"words": "Play again?", "mood": "calm", "events": [], "hold": 99}]
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"

    studio_project_service.write_run_folder(project, output_file, "studio-build")

    script = json.loads((output_file.with_suffix("") / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    hold_list = [animation["hold"] for animation in script["scenes"][0]["animations"]]
    harness.check("an animation holds as long as the project says, at most 3 s, and not at all when it says nothing",
                  hold_list == [0.0, 1.5, 3.0], str(hold_list))
