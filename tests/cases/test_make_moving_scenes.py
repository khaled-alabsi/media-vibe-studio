"""A scene can be filmed with add-ons of its own, laid on the film model behind the one that makes it fast."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

from PIL import Image
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import make_moving_scenes_pc

SCENE = {"id": "h3-run", "picture": "run", "prompt": "She runs.", "seconds": 5, "seed": 7}
SCRIPT_PATH = Path(make_moving_scenes_pc.__file__).with_name("make_moving_scenes.sh")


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


def test_a_scene_with_a_guide_lets_its_picture_do_what_the_guide_clip_shows():
    scene = {**SCENE, "guide": "punches", "prompt": "motion_transfer:\nShe punches."}
    settings = make_moving_scenes_pc._build_settings(scene=scene, folder=Path("films"))
    harness.check("the model that reads a clip", settings["model_type"] == make_moving_scenes_pc.GUIDED_MODEL)
    harness.check("the clip", settings["video_guide"] == str(Path("films") / "punches.mp4"))
    harness.check("the person", settings["image_refs"] == [str(Path("films") / "run.png")] and "image_start" not in settings)
    harness.check("its own two add-ons", settings["activated_loras"] == [make_moving_scenes_pc.GUIDED_FAST_LORA, make_moving_scenes_pc.MOTION_LORA])
    harness.check("its words are left as they are", settings["prompt"] == scene["prompt"])


def test_a_guided_scene_with_words_on_many_lines_is_one_film_defect():
    # Defect: the film program took each block of the words for a film of its own, wanted six films, and refused the scene after 6 s.
    # Fix: the settings say that the line breaks belong to one text ("FG" in WanGP's own refusal).
    scene = {**SCENE, "guide": "punches", "prompt": "motion_transfer:\n\nShe punches.\n\nHer coat swings."}
    settings = make_moving_scenes_pc._build_settings(scene=scene, folder=Path("films"))
    harness.check("one text, one film", settings.get("multi_prompts_gen_type") == "FG")


def test_a_guided_scene_leaves_out_what_stands_still_in_its_clip_defect():
    # Defect: a guide clip read whole filled the card's 16 GB, and the punches failed after 17 of 28 minutes with "out of memory".
    # Fix: the still and flat parts of the clip are left out, and the mode that keeps growing on the card is off for such a scene.
    guided = make_moving_scenes_pc._build_settings(scene={**SCENE, "guide": "punches"}, folder=Path("films"))
    harness.check("the clip is read without its still parts", guided.get("custom_settings") == {"h3_reference_compression": "on"})
    harness.check("the growing mode is off", guided.get("overrides") == "compilation='disabled'")
    plain = make_moving_scenes_pc._build_settings(scene=SCENE, folder=Path("films"))
    harness.check("a scene without a clip is filmed as before", "custom_settings" not in plain and "overrides" not in plain)


def test_the_model_that_reads_a_clip_is_made_known_with_the_weights_on_the_disk():
    with tempfile.TemporaryDirectory() as folder_name:
        make_moving_scenes_pc.write_guided_model(model_dir=Path(folder_name))
        model = json.loads((Path(folder_name) / f"{make_moving_scenes_pc.GUIDED_MODEL}.json").read_text(encoding="utf-8"))["model"]
    harness.check("its kind", model["architecture"] == "minimax_h3_ref2va_pruned")
    harness.check("its weights", model["URLs"] == [make_moving_scenes_pc.GUIDED_WEIGHTS])


def test_the_model_that_reads_a_clip_has_the_words_its_film_is_saved_with_defect():
    # Defect: the grandmother's film was made in 17 minutes and counted as failed, since the program wanted our model's description when it saved it.
    # Fix: the model is made known with a description.
    with tempfile.TemporaryDirectory() as folder_name:
        make_moving_scenes_pc.write_guided_model(model_dir=Path(folder_name))
        model = json.loads((Path(folder_name) / f"{make_moving_scenes_pc.GUIDED_MODEL}.json").read_text(encoding="utf-8"))["model"]
    harness.check("a name and a description", bool(model["name"]) and bool(model.get("description")))


def _run_with_a_program(words: str,
                        makes_clip: bool = False,
                        step_count: int = 0,
                        frames: int = 0,
                        **changed_settings) -> tuple[bool, str, str]:
    """Let run_wangp start a program that says its steps, a fifth of a second each, then the words, and then never ends by itself, unless it
    makes its clip. Give me whether the film is there, what was printed, and the program's log."""

    program = (f"import pathlib, sys, time\nfor step in range({step_count}):\n    print('step', step, flush=True)\n    time.sleep(0.2)\n"
               f"print({words!r}, flush=True)\n"
               f"if {makes_clip}:\n    folder = pathlib.Path(sys.argv[-1]); folder.mkdir(); (folder / 'clip.mp4').write_bytes(b'film')\n"
               "else:\n    time.sleep(60)\n")
    real_popen, spoken_words = subprocess.Popen, io.StringIO()

    def start_program(command, cwd=None, **settings):
        return real_popen([sys.executable, "-c", program, *command[1:]], **settings)

    with tempfile.TemporaryDirectory() as folder_name, contextlib.redirect_stdout(spoken_words), \
            mock.patch.object(make_moving_scenes_pc.subprocess, "Popen", start_program), \
            mock.patch.multiple(make_moving_scenes_pc, LOOK_SECONDS=0.05, **changed_settings):
        is_made = make_moving_scenes_pc.run_wangp(file_id="h3-run",
                                                  settings={"video_length": frames},
                                                  folder=Path(folder_name),
                                                  card_number="0",
                                                  ending=".mp4")
        log_text = (Path(folder_name) / "h3-run-log.txt").read_text(encoding="utf-8")

    return is_made, spoken_words.getvalue(), log_text


def test_a_film_program_that_stands_still_is_stopped_and_shows_its_last_words_defect():
    # Defect: with one add-on the program stood still, the card idle, for as long as nobody looked, and its words were lost.
    # Fix: a film gets a time limit, and the program's words stand in <id>-log.txt while it runs.
    is_made, spoken_words, log_text = _run_with_a_program(words="Loading the add-on", SILENCE_LIMIT=1)
    harness.check("the film is not there", is_made is False)
    harness.check("the log holds its words", log_text == "Loading the add-on\n")
    harness.check("its last words are shown", "Loading the add-on" in spoken_words)
    harness.check("the reason is shown", "STOOD STILL" in spoken_words)


def test_a_film_program_that_says_it_failed_and_never_ends_is_stopped_at_once_defect():
    # Defect: the card's memory ran short, the program wrote "Queue completed: 0/1 tasks" after 26 s and then stood there for its 30 minutes.
    # Fix: that line ends the program, and the scene counts as failed.
    started = time.time()
    is_made, spoken_words, _ = _run_with_a_program(words="CUDA error: out of memory\nQueue completed: 0/1 tasks in 26.2s", SILENCE_LIMIT=50)
    harness.check("the film is not there", is_made is False)
    harness.check("it did not wait for the time limit", time.time() - started < 20)
    harness.check("the cause is shown", "out of memory" in spoken_words and "STOOD STILL" not in spoken_words, spoken_words)


def test_a_slow_film_program_that_still_says_its_steps_is_left_alone_defect():
    # Defect: a scene that copies a clip's movement takes about 30 minutes, and the program was stopped after 30 though it went on step by step.
    # Fix: only a program that says nothing new for a time is stopped, however long its film takes.
    is_made, spoken_words, _ = _run_with_a_program(words="Queue completed: 1/1 tasks in 1800.0s", makes_clip=True, step_count=8, SILENCE_LIMIT=1)
    harness.check("the film is there", is_made is True, spoken_words)


def test_a_long_film_may_be_silent_for_longer_than_a_short_one():
    # one step of a film of 15 seconds takes several times as long as one of 5 seconds, and nothing is said in between
    _, spoken_words, _ = _run_with_a_program(words="Step 1 of 8", frames=3 * make_moving_scenes_pc.SILENCE_FRAMES, SILENCE_LIMIT=0.5)
    harness.check("three times the frames, three times the silence", "nothing new for 2 s" in spoken_words, spoken_words)


def _film_with_a_pc_that_says(words: str,
                              picture: str = "run",
                              **more: object) -> tuple[str, int]:
    """Give me what make_moving_scenes.sh printed with a stand-in for the PC that says these words, and how often it asked for the clip."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        Image.new(mode="RGB", size=(288, 512), color=(190, 195, 200)).save(folder / "run.png")
        (folder / "film.json").write_text(json.dumps({"ref_dir": folder_name, "scenes": [{**SCENE, "picture": picture, **more}]}), encoding="utf-8")
        (folder / "punches.mp4").write_bytes(b"clip")
        ssh_text = f'#!/bin/bash\ncase "$*" in *make_moving_scenes_pc.py*) said="{words}"; [ -z "$said" ] || echo "$said" ;; esac\n'
        scp_text = f'#!/bin/bash\ncase "$*" in *h3-run.mp4*) echo asked >> "{folder}/asked.txt"; exit 1 ;; esac\n'
        for name, text in {"ssh": ssh_text, "scp": scp_text}.items():
            (folder / name).write_text(text, encoding="utf-8")
            (folder / name).chmod(0o755)
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "MVS_WORKER": "pc-2", "AGAIN_TRIES": "3", "AGAIN_PAUSE_S": "0"}
        finished = subprocess.run(["bash", str(SCRIPT_PATH), str(folder / "film.json"), "--card", "0", "h3-run"],
                                  env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        asked_path = folder / "asked.txt"
        asked_count = len(asked_path.read_text(encoding="utf-8").splitlines()) if asked_path.exists() else 0

    return finished.stdout, asked_count


def test_a_scene_the_pc_did_not_make_is_not_asked_for_defect():
    # Defect: the card failed in the middle of a scene, and the clip that was never made was asked for once a minute for 20 minutes.
    # Fix: when the PC says that a scene failed, the script stops at once.
    said, asked_count = _film_with_a_pc_that_says(words="FAILED h3-run in 1300 s")
    harness.check("no copy was tried", asked_count == 0, str(asked_count))
    harness.check("the scene is named", "STOPPED: the PC did not make h3-run" in said, said)


def test_a_wider_start_picture_is_made_when_it_is_not_there():
    for picture, size in (("run-wide", "416x512"), ("run-wide-high", "483x594")):
        said, _ = _film_with_a_pc_that_says(words="FAILED h3-run in 1300 s", picture=picture)
        harness.check(f"{picture} is made before the filming", f"{picture}.png {size}" in said, said)
    said, _ = _film_with_a_pc_that_says(words="FAILED h3-run in 1300 s")
    harness.check("a picture as it is stays as it is", "WIDER" not in said, said)


def test_a_raised_hand_of_a_dancer_with_no_guide_stays_in_the_clip_defect():
    # Defect: a dancer who reached for a fruit lost her hand at the clip's upper edge, and a turn lost its skirt at both sides.
    # Fix: a dance with no guide is filmed from a picture with more wall over and beside her, whatever narrow size its entry gives.
    narrow = {"size": "576x1024", "cut_out": True}
    said, _ = _film_with_a_pc_that_says(words="FAILED h3-run in 1300 s", **narrow)
    harness.check("the picture with room is made", "run-wide-high.png" in said, said)
    for name, more in (("a guided dance", {**narrow, "guide": "punches"}), ("a scene that is not cut out", {"size": "576x1024"}), ("a near dance", {**narrow, "size": "768x768"})):
        said, _ = _film_with_a_pc_that_says(words="FAILED h3-run in 1300 s", **more)
        harness.check(f"{name} keeps its picture", "WIDER" not in said and "did not make" in said, said)


def test_a_made_clip_that_does_not_come_back_is_asked_for_again():
    said, asked_count = _film_with_a_pc_that_says(words="made h3-run in 420 s")
    harness.check("each try asked", asked_count == 3, str(asked_count))
    harness.check("the reason is shown", "STOPPED: h3-run did not come back" in said, said)


def test_a_refused_login_is_no_filming_defect():
    # Defect: the PC refused the login that starts the filming; nothing was filmed, and the clip that was never made was asked for during 20 minutes.
    # Fix: the PC's program says "starts" first, and a filming that said no word is started again, then given up with the reason.
    said, asked_count = _film_with_a_pc_that_says(words="$(echo . >> $0.logins; [ $(wc -l < $0.logins) -lt 3 ] || echo made h3-run in 420 s)")
    harness.check("the third login begins the filming", "made h3-run in 420 s" in said and asked_count == 3, f"{said} {asked_count}")
    said, asked_count = _film_with_a_pc_that_says(words="")
    harness.check("a PC that never begins is named", "STOPPED: the PC never began to film" in said, said)
    harness.check("no clip is asked for", asked_count == 0, str(asked_count))


def test_a_film_program_that_ends_well_gives_its_film():
    is_made, spoken_words, _ = _run_with_a_program(words="Queue completed: 1/1 tasks in 420.0s", makes_clip=True, SILENCE_LIMIT=50)
    harness.check("the film is there", is_made is True, spoken_words)
