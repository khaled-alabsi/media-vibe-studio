"""A scene can be filmed with add-ons of its own, laid on the film model behind the one that makes it fast."""

import contextlib
import io
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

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


def _run_with_a_program(words: str,
                        makes_clip: bool = False,
                        **changed_settings) -> tuple[bool, str, str]:
    """Let run_wangp start a program that says the words and then never ends by itself, unless it makes its clip.
    Give me whether the film is there, what was printed, and the program's log."""

    program = (f"import pathlib, sys, time\nprint({words!r}, flush=True)\n"
               f"if {makes_clip}:\n    folder = pathlib.Path(sys.argv[-1]); folder.mkdir(); (folder / 'clip.mp4').write_bytes(b'film')\n"
               "else:\n    time.sleep(60)\n")
    real_popen, spoken_words = subprocess.Popen, io.StringIO()

    def start_program(command, cwd=None, **settings):
        return real_popen([sys.executable, "-c", program, *command[1:]], **settings)

    with tempfile.TemporaryDirectory() as folder_name, contextlib.redirect_stdout(spoken_words), \
            mock.patch.object(make_moving_scenes_pc.subprocess, "Popen", start_program), \
            mock.patch.multiple(make_moving_scenes_pc, LOOK_SECONDS=0.05, **changed_settings):
        is_made = make_moving_scenes_pc.run_wangp(file_id="h3-run",
                                                  settings={},
                                                  folder=Path(folder_name),
                                                  card_number="0",
                                                  ending=".mp4")
        log_text = (Path(folder_name) / "h3-run-log.txt").read_text(encoding="utf-8")

    return is_made, spoken_words.getvalue(), log_text


def test_a_film_program_that_stands_still_is_stopped_and_shows_its_last_words_defect():
    # Defect: with one add-on the program stood still, the card idle, for as long as nobody looked, and its words were lost.
    # Fix: a film gets a time limit, and the program's words stand in <id>-log.txt while it runs.
    is_made, spoken_words, log_text = _run_with_a_program(words="Loading the add-on", FILM_TIME_LIMIT=1)
    harness.check("the film is not there", is_made is False)
    harness.check("the log holds its words", log_text == "Loading the add-on\n")
    harness.check("its last words are shown", "Loading the add-on" in spoken_words)
    harness.check("the reason is shown", "STOOD STILL" in spoken_words)


def test_a_film_program_that_says_it_failed_and_never_ends_is_stopped_at_once_defect():
    # Defect: the card's memory ran short, the program wrote "Queue completed: 0/1 tasks" after 26 s and then stood there for its 30 minutes.
    # Fix: that line ends the program, and the scene counts as failed.
    started = time.time()
    is_made, spoken_words, _ = _run_with_a_program(words="CUDA error: out of memory\nQueue completed: 0/1 tasks in 26.2s", FILM_TIME_LIMIT=50)
    harness.check("the film is not there", is_made is False)
    harness.check("it did not wait for the time limit", time.time() - started < 20)
    harness.check("the cause is shown", "out of memory" in spoken_words and "STOOD STILL" not in spoken_words, spoken_words)


def test_a_film_program_that_ends_well_gives_its_film():
    is_made, spoken_words, _ = _run_with_a_program(words="Queue completed: 1/1 tasks in 420.0s", makes_clip=True, FILM_TIME_LIMIT=50)
    harness.check("the film is there", is_made is True, spoken_words)
