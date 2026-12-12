"""A line of a studio project can play the real person's own voice, a cut of one of the project's recordings
(`recording`: `resource:<file>@<from>-<to>`): the build's script keeps the cut, so the person is heard and the line's words
show as subtitles in quotation marks."""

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


def test_a_studio_line_with_a_recording_keeps_its_cut_in_the_script_defect():
    # Defect: a Stewart video played his Cambridge Union talk as a silent stretch of the TV scene with the film's own sound,
    # and no subtitle showed while he spoke (constitution rule 33). The build already speaks a line from a cut of a
    # recording with its words in quotation marks, but a studio project's line lost its `recording` on the way to the
    # script. Fix: the cut is carried into the script; a line with none gets none.
    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Cambridge talk", "long", "admin")
    project["scenes"][0]["animations"] = [
        {"words": "In twenty eleven he told how that evening went.", "mood": "neutral", "events": []},
        {"words": "We have found the captain.", "mood": "neutral", "events": [],
         "recording": "resource:talk.mp4@61.2-68.9"}]
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"

    studio_project_service.write_run_folder(project, output_file, "studio-build")

    script = json.loads((output_file.with_suffix("") / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    spoken, recorded = script["scenes"][0]["animations"]
    harness.check("the recorded line keeps its cut", recorded.get("recording") == "resource:talk.mp4@61.2-68.9", str(recorded))
    harness.check("the recorded line keeps its words for the subtitles", recorded["text"] == "We have found the captain.",
                  str(recorded))
    harness.check("a spoken line gets no cut", "recording" not in spoken, str(spoken))
