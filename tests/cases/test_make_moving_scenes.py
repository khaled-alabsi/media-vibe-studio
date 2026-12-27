"""A scene can be filmed with add-ons of its own, laid on the film model behind the one that makes it fast."""

import contextlib
import io
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import make_moving_scenes_pc

SCENE = {"id": "h3-run", "picture": "run", "prompt": "She runs.", "seconds": 5, "seed": 7}


def test_a_scene_with_no_add_on_is_filmed_with_the_fast_one_alone():
    settings = make_moving_scenes_pc._build_settings(scene=SCENE, folder=Path("films"))
    harness.check("one add-on", settings["activated_loras"] == [make_moving_scenes_pc.H3_LORA])
    harness.check("its strength", settings["loras_multipliers"] == "1.0")


def test_the_add_ons_of_a_scene_stand_behind_the_fast_one_with_their_strengths():
    add_on_list = [{"file": "skin.safetensors", "strength": 1.0}, {"file": "weight.safetensors", "strength": 0.4}]
    settings = make_moving_scenes_pc._build_settings(scene={**SCENE, "add_ons": add_on_list}, folder=Path("films"))
    harness.check("the files in their order",
                  settings["activated_loras"] == [make_moving_scenes_pc.H3_LORA, "skin.safetensors", "weight.safetensors"])
    harness.check("one strength for each", settings["loras_multipliers"] == "1.0 1.0 0.4")


def _run_a_program_that_stands_still(command, stdout=None, timeout=None, **_settings):
    if timeout is None:
        raise AssertionError("the program was started with no time limit")
    stdout.write("Loading the add-on\n")
    stdout.flush()
    raise subprocess.TimeoutExpired(cmd=command, timeout=timeout)


def test_a_film_program_that_stands_still_is_stopped_and_shows_its_last_words_defect():
    # Defect: with one add-on the program stood still, the card idle, for as long as nobody looked, and its words were lost.
    # Fix: a film gets a time limit, and the program's words stand in <id>-log.txt while it runs.
    real_run, spoken_words = make_moving_scenes_pc.subprocess.run, io.StringIO()
    make_moving_scenes_pc.subprocess.run = _run_a_program_that_stands_still
    try:
        with tempfile.TemporaryDirectory() as folder_name, contextlib.redirect_stdout(spoken_words):
            is_made = make_moving_scenes_pc.run_wangp(file_id="h3-run",
                                                      settings={},
                                                      folder=Path(folder_name),
                                                      card_number="0",
                                                      ending=".mp4")
            log_text = (Path(folder_name) / "h3-run-log.txt").read_text(encoding="utf-8")
    finally:
        make_moving_scenes_pc.subprocess.run = real_run
    harness.check("the film is not there", is_made is False)
    harness.check("the log holds its words", log_text == "Loading the add-on\n")
    harness.check("its last words are shown", "Loading the add-on" in spoken_words.getvalue())
    harness.check("the reason is shown", "STOOD STILL" in spoken_words.getvalue())
