"""Films the listed moving scenes one after the other on one card of the PC, and films a scene again when its light flashes.

Usage, from the program folder, in the background: .venv/bin/python -u scripts/song-videos/film_listed_scenes.py [--card 0] [--only <film>]
It reads internal/works/song-visualizer/scenes-to-film.txt before every scene, so lines can be added, moved or taken out while it runs. A line is
"<film> <scene>", with a word behind it for a new take ("round-twelve h3-guard again"). A line
"draw <film> <WIDTHxHEIGHT> <picture> <picture> ..." draws pictures of that film's list on the same card between two scenes, into the film's folder
new/: look at them and put the good ones beside it. A scene whose pictures are not there yet is passed over, and filmed once they are. A line
"songs <list file> | <genre> | <album>" has the songs of that list made on the same card, saved and sent to the owner. What is filmed stands in
temp/filming/filmed-scenes.txt, so a new start goes on where the last one ended. A scene whose picture is meant to flash (lightning) holds
"light_changes": true in its film's list. A scene with a "guide" clip whose light flashes fails at once, before a take. Prints FILMED or FAILED for each line, and LIST ENDED at the end. A failed scene is left out until the
next start and the list goes on; two failures in a row end it.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import find_light_jumps

PROGRAM_FOLDER = next(folder for folder in Path(__file__).resolve().parents if (folder / "scripts" / "tiktok_post.mjs").is_file())
WORKS_FOLDER = PROGRAM_FOLDER / "internal" / "works" / "song-visualizer"
LIST_PATH = WORKS_FOLDER / "scenes-to-film.txt"                          # the scenes to film, in their order
FILMED_PATH = PROGRAM_FOLDER / "temp" / "filming" / "filmed-scenes.txt"  # the lines of the list that are filmed
MAX_TAKES = 3                                                            # a take is about 7 minutes; the steadiest of three is kept
SEED_STEP = 10000                                                        # moves a new take away from the seeds of all other scenes
DRAW_WORD = "draw "                                                      # opens a line that asks for pictures instead of a scene
SONGS_WORD = "songs "                                                     # opens a line that asks for the songs of a list
SONG_FAULT_LIST = ["FAILED:", "NOT TECHNO:", "NOT SAVED:"]                # what the song maker prints of a song that is missing at the end
WAIT_S = 20                                                              # our choice: how soon a picture placed by hand is seen
MAX_FAILURES_IN_A_ROW = 2                                            # one failure is the scene's; two in a row mean the PC films nothing


def _list_open_lines(failed_list: list[str],
                     only_film: str) -> list[str]:
    """Give me the lines of the list, or of one film, that are not filmed yet and did not fail since this program started."""

    filmed_list = FILMED_PATH.read_text(encoding="utf-8").splitlines() if FILMED_PATH.exists() else []
    line_list = [line.strip() for line in LIST_PATH.read_text(encoding="utf-8").splitlines()]
    if only_film:
        line_list = [line for line in line_list if line.removeprefix(DRAW_WORD).split()[:1] == [only_film]]

    return [line for line in line_list if line and line not in filmed_list and line not in failed_list]


def list_missing_files(line: str) -> list[str]:
    """Give me the pictures and guide clips that this line starts from and that nobody placed in the film's folder yet."""

    if line.startswith(SONGS_WORD):
        return []
    film, *word_list = line.removeprefix(DRAW_WORD).split()
    film_plan = json.loads((WORKS_FOLDER / "sport-style" / f"{film}.json").read_text(encoding="utf-8"))
    if line.startswith(DRAW_WORD):
        picture_list = [job["ref"].removesuffix(".png") for job in film_plan["jobs"] if job["id"] in word_list[1:] and "ref" in job]
        guide_list = []
    else:
        scene = next((entry for entry in film_plan["scenes"] if entry["id"] == word_list[0]), {})
        picture_list = [scene[key] for key in ("picture", "picture_end") if key in scene]
        guide_list = [f"{scene['guide']}.mp4"] if "guide" in scene else []
    needed_list = [re.sub(r"-wide(-high)?$", "", picture) + ".png" for picture in picture_list] + guide_list  # a wide one is made from it
    film_folder = Path(film_plan["ref_dir"])

    return [name for name in dict.fromkeys(needed_list) if not (film_folder / name).exists()]


def _find_next_line(failed_list: list[str],
                    only_film: str,
                    told_set: set[str]) -> str | None:
    """Give me the first open line whose pictures are there, and wait while every open line lacks one. A line without its pictures once
    held the card for a quarter of an hour; `told_set` keeps what was printed about such lines."""

    while open_line_list := _list_open_lines(failed_list=failed_list, only_film=only_film):
        for line in open_line_list:
            missing_list = list_missing_files(line=line)
            if not missing_list:
                return line
            if line not in told_set:
                print(f"{time.strftime('%H:%M')} PASSED OVER until it is placed: {line} needs {', '.join(missing_list)}", flush=True)
                told_set.add(line)
        time.sleep(WAIT_S)

    return None


def _film_take(film: str,
               film_plan: dict,
               scene: dict,
               card_number: str) -> bool:
    """Film one take of a scene on the PC and say whether it came back."""

    with tempfile.TemporaryDirectory() as work_folder:
        take_path = Path(work_folder) / f"{film}.json"
        take_path.write_text(json.dumps({"ref_dir": film_plan["ref_dir"], "scenes": [scene]}), encoding="utf-8")
        command = ["bash", str(PROGRAM_FOLDER / "scripts" / "song-videos" / "make_moving_scenes.sh"), str(take_path),
                   "--card", card_number, scene["id"]]
        finished = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    last_words = " | ".join(finished.stdout.strip().splitlines()[-2:])
    print(f"  {last_words}", flush=True)

    return f"made {scene['id']} " in finished.stdout and "SCENES MADE" in finished.stdout


def film_scene(film: str,
               scene_id: str,
               card_number: str) -> bool:
    """Film one scene, again with another seed while its light flashes, and keep its steadiest take."""

    film_plan = json.loads((WORKS_FOLDER / "sport-style" / f"{film}.json").read_text(encoding="utf-8"))
    scene = next(entry for entry in film_plan["scenes"] if entry["id"] == scene_id)
    clip_path = Path(film_plan["ref_dir"]) / f"{scene_id}.mp4"
    best_path = clip_path.with_name(f"{scene_id}-steadiest.mp4")
    guide_path = Path(film_plan["ref_dir"]) / f"{scene['guide']}.mp4" if "guide" in scene else None
    if guide_path and find_light_jumps.measure_light(clip_path=guide_path).flash_frames:
        # every take copies the guide's flash, so no other seed helps
        print(f"  the guide clip flashes, make its light even first: {find_light_jumps.describe_light(clip_path=guide_path)}", flush=True)
        return False
    best_jump = None
    for take in range(MAX_TAKES):
        take_scene = {**scene, "seed": scene["seed"] + take * SEED_STEP}
        if not _film_take(film=film, film_plan=film_plan, scene=take_scene, card_number=card_number):
            break
        light = find_light_jumps.measure_light(clip_path=clip_path)
        print(f"  take {take + 1}, seed {take_scene['seed']}: {find_light_jumps.describe_light(clip_path=clip_path)}", flush=True)
        if best_jump is None or light.largest_jump < best_jump:
            best_jump = light.largest_jump
            shutil.copyfile(clip_path, best_path)
        if not light.flash_frames or scene.get("light_changes", False):
            break
    if best_jump is None:
        return False
    best_path.replace(clip_path)

    return True


def draw_pictures(film: str,
                  size: str,
                  picture_id_list: list[str],
                  card_number: str) -> bool:
    """Draw pictures of a film's list on the filming card, into the film's folder `new`, and say whether all of them came back."""

    list_path = WORKS_FOLDER / "sport-style" / f"{film}.json"
    new_folder = Path(json.loads(list_path.read_text(encoding="utf-8"))["ref_dir"]) / "new"
    command = ["bash", str(PROGRAM_FOLDER / "scripts" / "song-videos" / "try_picture_models.sh"), str(list_path),
               "h3-image", card_number, size, str(new_folder), *picture_id_list]
    finished = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    last_words = " | ".join(finished.stdout.strip().splitlines()[-2:])
    print(f"  {last_words}", flush=True)

    return "PICTURES DRAWN" in finished.stdout


def make_songs(list_name: str,
               genre: str,
               album: str) -> bool:
    """Have the songs of a list made on the RTX 5060 Ti, saved and sent, and say whether every one of them was made."""

    command = ["bash", str(WORKS_FOLDER.parent / "song-drafts-pop" / "make_and_send_songs.sh"), list_name, genre, album]
    finished = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    for printed_line in finished.stdout.strip().splitlines():
        print(f"  {printed_line}", flush=True)

    return "SONGS MADE" in finished.stdout and not any(word in finished.stdout for word in SONG_FAULT_LIST)


def _make_line(line: str,
               card_number: str) -> bool:
    """Film the scene, draw the pictures or make the songs that one line of the list asks for, and say whether it worked."""

    if line.startswith(DRAW_WORD):
        film, size, *picture_id_list = line.removeprefix(DRAW_WORD).split()
        return draw_pictures(film=film, size=size, picture_id_list=picture_id_list, card_number=card_number)
    if line.startswith(SONGS_WORD):
        list_name, genre, album = [part.strip() for part in line.removeprefix(SONGS_WORD).split("|")]
        return make_songs(list_name=list_name, genre=genre, album=album)
    film, scene_id = line.split()[:2]

    return film_scene(film=film, scene_id=scene_id, card_number=card_number)


def main() -> None:
    """Film the list until every line of it was tried, or until the PC films nothing any more."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--card", default="0", help="the PC's card: 0 = RTX 5060 Ti, 1 = RTX 3060")
    parser.add_argument("--only", default="", help="the one film whose scenes are filmed now; without it the whole list")
    options = parser.parse_args()
    card_number = options.card
    FILMED_PATH.parent.mkdir(parents=True, exist_ok=True)
    failed_list = []
    failures_in_a_row = 0
    told_set = set()
    while failures_in_a_row < MAX_FAILURES_IN_A_ROW:
        line = _find_next_line(failed_list=failed_list, only_film=options.only, told_set=told_set)
        if line is None:
            break
        print(f"{time.strftime('%H:%M')} starts {line}", flush=True)
        is_made = _make_line(line=line, card_number=card_number)
        print(f"{time.strftime('%H:%M')} {'FILMED' if is_made else 'FAILED'} {line}", flush=True)
        if not is_made:
            failed_list.append(line)
            failures_in_a_row += 1
            continue
        failures_in_a_row = 0
        with FILMED_PATH.open("a", encoding="utf-8") as filmed_file:
            filmed_file.write(f"{line}\n")
    if failed_list:
        print(f"FAILED AND LEFT OUT: {', '.join(failed_list)}", flush=True)
    print("LIST ENDED", flush=True)


if __name__ == "__main__":
    main()
