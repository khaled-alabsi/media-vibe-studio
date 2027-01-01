"""At most two picture programs draw on one card of the PC; a third one waits for its turn. A dancer's last picture gets its reference picture by itself."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import try_picture_models_pc

SCRIPT_PATH = Path(try_picture_models_pc.__file__).with_name("try_picture_models.sh")


def _draw_with_a_pc_that_fails(folder: Path) -> str:
    """Give me what try_picture_models.sh printed with a stand-in for the PC that draws nothing."""

    for name, text in {"ssh": '#!/bin/bash\ncase "$*" in *try_picture_models_pc.py*) echo "FAILED lift-end in 3 s" ;; esac\n', "scp": "#!/bin/bash\n"}.items():
        (folder / name).write_text(text, encoding="utf-8")
        (folder / name).chmod(0o755)
    job = {"id": "lift-end", "look": "pose", "ref": "run-wide-high.png", "size": "832x1024", "seed": 7, "prompt": "Both arms are lifted."}
    (folder / "film.json").write_text(json.dumps({"ref_dir": str(folder), "pose_look": "A photo.", "jobs": [job]}), encoding="utf-8")
    environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "MVS_WORKER": "pc-2", "AGAIN_TRIES": "1", "AGAIN_PAUSE_S": "0"}
    finished = subprocess.run(["bash", str(SCRIPT_PATH), str(folder / "film.json"), "h3-image", "0", "832x1024", str(folder / "new"), "lift-end"],
                              env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)

    return finished.stdout + finished.stderr


def test_a_last_picture_is_drawn_from_the_standing_picture_with_room_defect():
    # Defect: a last picture is drawn from the dancer with more wall round her, and the whole line of pictures failed when nobody had made that one by hand.
    # Fix: the script makes it from the standing picture, and makes it anew when the standing picture was replaced.
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        said = _draw_with_a_pc_that_fails(folder=folder)
        harness.check("without the standing picture the missing one is named", "run-wide-high.png is not there" in said, said)
        Image.new(mode="RGB", size=(288, 512), color=(190, 195, 200)).save(folder / "run.png")
        said = _draw_with_a_pc_that_fails(folder=folder)
        harness.check("the picture with room is made", "run-wide-high.png 483x594" in said and "STOPPED: not drawn" in said, said)
        said = _draw_with_a_pc_that_fails(folder=folder)
        harness.check("it is not made twice", "WIDER" not in said and "STOPPED: not drawn" in said, said)
        Image.new(mode="RGB", size=(576, 1024), color=(190, 195, 200)).save(folder / "run.png")
        said = _draw_with_a_pc_that_fails(folder=folder)
        harness.check("a replaced standing picture gives a new one", "WIDER" in said, said)


def _read_asked_sizes(line_size: str,
                      job_size_dict: dict[str, str]) -> dict[str, str]:
    """Give me the size that the PC is asked to draw each picture in, when a line of the list names `line_size`."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        for name, text in {"ssh": "#!/bin/bash\n", "scp": '#!/bin/bash\nfor file in "$@"; do case "$file" in *pictures.json) cp "$file" "$ASKED_FILE" ;; esac; done\n'}.items():
            (folder / name).write_text(text, encoding="utf-8")
            (folder / name).chmod(0o755)
        job_list = [{"id": job_id, "look": "pose", "size": size, "seed": 7, "prompt": "A flower."} for job_id, size in job_size_dict.items()]
        (folder / "film.json").write_text(json.dumps({"ref_dir": str(folder), "pose_look": "A photo.", "jobs": job_list}), encoding="utf-8")
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "MVS_WORKER": "pc-2", "AGAIN_TRIES": "1", "AGAIN_PAUSE_S": "0", "ASKED_FILE": str(folder / "asked.json")}
        subprocess.run(["bash", str(SCRIPT_PATH), str(folder / "film.json"), "h3-image", "0", line_size, str(folder / "new"), *job_size_dict],
                       env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
        asked_list = json.loads((folder / "asked.json").read_text(encoding="utf-8"))

    return {asked["id"]: asked["size"] for asked in asked_list}


def test_a_picture_keeps_the_shape_its_job_asks_for_defect():
    # Defect: a line with a square size drew a wide flower and a tall plant square too, so their films would have lost the sides or the foot.
    # Fix: a job whose own shape is another one than the line's keeps its own; the line's size holds for the jobs of the same shape.
    job_size_dict = {"wide": "1344x768", "tall": "768x1344", "square": "1024x1024"}
    asked_dict = _read_asked_sizes(line_size="1024x1024", job_size_dict=job_size_dict)
    harness.check("a square line leaves every shape as it is", asked_dict == job_size_dict, str(asked_dict))
    asked_dict = _read_asked_sizes(line_size="1344x768", job_size_dict={"large": "2720x1536", "tall": "1440x2560", "square": "1024x1024"})
    harness.check("a wide line is turned for a tall picture", asked_dict == {"large": "1344x768", "tall": "768x1344", "square": "1024x1024"}, str(asked_dict))


def test_a_third_picture_program_waits_until_one_of_two_ends_defect():
    # Three programs drew on the RTX 3060 at once, filled its 12 GB, and none finished a picture in 27 minutes.
    # Each program now takes one of the card's two seats before it loads its model, and a third one waits for a free seat.
    held_name_set = set()
    pause_list = []

    def lock_file(seat_file) -> bool:
        seat_name = Path(seat_file.name).name
        if seat_name in held_name_set:
            return False
        held_name_set.add(seat_name)
        return True

    def pause(seconds: float) -> None:
        pause_list.append(seconds)
        held_name_set.discard("card-1-seat-2.lock")

    with tempfile.TemporaryDirectory() as folder_name:
        seat_file_list = [try_picture_models_pc.take_card_seat(card_number="1",
                                                               seat_folder=Path(folder_name),
                                                               lock_file=lock_file,
                                                               pause=pause) for _ in range(2)]
        harness.check("two programs start at once", pause_list == [])
        seat_file_list.append(try_picture_models_pc.take_card_seat(card_number="1",
                                                                   seat_folder=Path(folder_name),
                                                                   lock_file=lock_file,
                                                                   pause=pause))
        harness.check("the third one waited once", len(pause_list) == 1)
        seat_file_list.append(try_picture_models_pc.take_card_seat(card_number="0",
                                                                   seat_folder=Path(folder_name),
                                                                   lock_file=lock_file,
                                                                   pause=pause))
        harness.check("the other card has seats of its own", len(pause_list) == 1)
        name_list = [Path(seat_file.name).name for seat_file in seat_file_list]
        for seat_file in seat_file_list:
            seat_file.close()

    harness.check("the seats", name_list == ["card-1-seat-1.lock", "card-1-seat-2.lock", "card-1-seat-2.lock", "card-0-seat-1.lock"])
