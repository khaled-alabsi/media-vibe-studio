"""A filmed scene whose light flashes is filmed again, and its steadiest take is kept."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import film_listed_scenes
import find_light_jumps

STEADY = find_light_jumps.LightRecord(largest_jump=0.4, flash_frames=[])


def _make_flash(largest_jump: float) -> find_light_jumps.LightRecord:
    return find_light_jumps.LightRecord(largest_jump=largest_jump, flash_frames=[28])


def _film_with(light_list: list[find_light_jumps.LightRecord],
               scene_extras: dict) -> tuple[list[int], str]:
    """Film one scene whose takes have the given light; give back the seeds that were filmed and the take that was kept."""

    seed_list = []
    kept_functions = (film_listed_scenes._film_take, film_listed_scenes.WORKS_FOLDER,
                      find_light_jumps.measure_light, find_light_jumps.describe_light)
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        scene = {"id": "h3-guard", "picture": "guard", "seed": 991, "prompt": "She boxes.", **scene_extras}
        (folder / "sport-style").mkdir()
        (folder / "sport-style" / "round-twelve.json").write_text(json.dumps({"ref_dir": folder_name, "scenes": [scene]}))

        def film_take(film: str, film_plan: dict, scene: dict, card_number: str) -> bool:
            seed_list.append(scene["seed"])
            (folder / "h3-guard.mp4").write_text(f"take {len(seed_list)}")
            return True

        film_listed_scenes._film_take = film_take
        film_listed_scenes.WORKS_FOLDER = folder
        find_light_jumps.measure_light = lambda clip_path: light_list[len(seed_list) - 1]
        find_light_jumps.describe_light = lambda clip_path: "light"
        try:
            harness.check("the scene is filmed", film_listed_scenes.film_scene(film="round-twelve", scene_id="h3-guard", card_number="0"))
            return seed_list, (folder / "h3-guard.mp4").read_text()
        finally:
            (film_listed_scenes._film_take, film_listed_scenes.WORKS_FOLDER,
             find_light_jumps.measure_light, find_light_jumps.describe_light) = kept_functions


def test_a_steady_scene_is_filmed_once():
    harness.check("one take", _film_with(light_list=[STEADY], scene_extras={}) == ([991], "take 1"))


def test_a_flashing_boxing_clip_is_filmed_again_defect():
    # A boxer flashed white in 40 of 124 frames, and only a person who looked at the clip saw it.
    # The queue now measures each clip's light and films it again with another seed.
    result = _film_with(light_list=[_make_flash(largest_jump=37.8), STEADY], scene_extras={})
    harness.check("a second take with another seed is kept", result == ([991, 10991], "take 2"))


def test_the_steadiest_of_three_flashing_takes_is_kept():
    light_list = [_make_flash(largest_jump=21.7), _make_flash(largest_jump=4.8), _make_flash(largest_jump=37.8)]
    result = _film_with(light_list=light_list, scene_extras={})
    harness.check("three takes, the steadiest is kept", result == ([991, 10991, 20991], "take 2"))


def test_lightning_that_is_meant_to_flash_is_filmed_once():
    result = _film_with(light_list=[_make_flash(largest_jump=6.5)], scene_extras={"light_changes": True})
    harness.check("one take", result == ([991], "take 1"))


def _film_dance(guide_light: find_light_jumps.LightRecord) -> tuple[bool, int]:
    """Film a dance after a guide clip with the given light; give back whether it was filmed, and how many takes were made."""

    take_list = []
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        scene = {"id": "kick", "picture": "dancer", "guide": "clay-kick", "seed": 7335, "prompt": "She kicks."}
        (folder / "sport-style").mkdir()
        (folder / "sport-style" / "dances.json").write_text(json.dumps({"ref_dir": folder_name, "scenes": [scene]}))

        def film_take(film: str, film_plan: dict, scene: dict, card_number: str) -> bool:
            take_list.append(scene["seed"])
            (folder / "kick.mp4").write_text("a take")
            return True

        def measure_light(clip_path: Path) -> find_light_jumps.LightRecord:
            return guide_light if clip_path.name == "clay-kick.mp4" else STEADY

        with mock.patch.multiple(film_listed_scenes, _film_take=film_take, WORKS_FOLDER=folder), \
                mock.patch.multiple(find_light_jumps, measure_light=measure_light, describe_light=lambda clip_path: "light"):
            is_filmed = film_listed_scenes.film_scene(film="dances", scene_id="kick", card_number="0")

    return is_filmed, len(take_list)


def test_a_dance_after_a_flashing_guide_clip_is_not_filmed_defect():
    # Defect: a guide clip held a camera flash, so the dancer's film flashed too, and the queue spent 17 minutes on each of its takes.
    # Fix: the queue measures the guide clip first and leaves the scene out when its light flashes.
    result = _film_dance(guide_light=_make_flash(largest_jump=13.7))
    harness.check("no take is made", result == (False, 0), str(result))


def test_a_dance_after_a_steady_guide_clip_is_filmed():
    result = _film_dance(guide_light=STEADY)
    harness.check("one take is made", result == (True, 1), str(result))


def _make_songs_line(printed: str) -> tuple[bool, list[str]]:
    """Take a songs line whose song maker prints the given text; give back whether it worked, and the command that ran."""

    command_list = []

    def run(command: list[str], **_options) -> subprocess.CompletedProcess:
        command_list.extend(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout=printed)

    with mock.patch.object(subprocess, "run", run):
        is_made = film_listed_scenes._make_line(line="songs ten-slow.txt | Psychedelic Rock | Echo Garden", card_number="0")

    return is_made, command_list


def test_a_songs_line_has_the_songs_of_a_list_made_between_two_scenes():
    is_made, command_list = _make_songs_line(printed="ink-river sent 09:20\nSONGS MADE 09:21, the card holds 0 MiB\n")
    harness.check("the song maker gets the list, the genre and the album", command_list[2:] == ["ten-slow.txt", "Psychedelic Rock", "Echo Garden"], str(command_list))
    harness.check("the line worked", is_made)


def test_a_songs_line_whose_song_maker_stops_or_misses_a_song_failed():
    harness.check("stopped", not _make_songs_line(printed="STOPPED: change what the REPEATS lines name\n")[0])
    harness.check("one song missing", not _make_songs_line(printed="FAILED: ink-river EXIT 9\nSONGS MADE 09:21\n")[0])


def _film_list(line_list: list[str],
               failing_list: list[str],
               option_list: tuple[str, ...] = ()) -> tuple[list[str], list[str]]:
    """Film a list in which the named scenes fail; give back the scenes that were tried and the lines noted as filmed."""

    tried_list = []

    def film_scene(film: str, scene_id: str, card_number: str) -> bool:
        tried_list.append(scene_id)
        if len(tried_list) > 20:
            raise AssertionError("the list never ends")

        return scene_id not in failing_list

    with tempfile.TemporaryDirectory() as folder_name:
        list_path, filmed_path = Path(folder_name) / "list.txt", Path(folder_name) / "filming" / "filmed.txt"
        list_path.write_text("\n".join(line_list), encoding="utf-8")
        with mock.patch.multiple(film_listed_scenes, LIST_PATH=list_path, FILMED_PATH=filmed_path, film_scene=film_scene,
                                 list_missing_files=lambda line: []), \
                mock.patch.object(sys, "argv", ["film_listed_scenes.py", *option_list]):
            film_listed_scenes.main()
        filmed_list = filmed_path.read_text(encoding="utf-8").splitlines() if filmed_path.exists() else []

    return tried_list, filmed_list


def test_a_failed_scene_is_left_out_and_the_next_one_is_filmed_defect():
    # Defect: one scene with a wrong setting ended the whole list, and the card stood idle with dozens of scenes waiting.
    # Fix: a failed scene is left out until the next start, and the list goes on.
    tried_list, filmed_list = _film_list(line_list=["hill one", "hill two", "hill three"], failing_list=["one"])
    harness.check("each scene is tried once", tried_list == ["one", "two", "three"], str(tried_list))
    harness.check("the failed one is not noted as filmed", filmed_list == ["hill two", "hill three"], str(filmed_list))


def test_a_scene_whose_picture_is_not_placed_yet_is_passed_over_defect():
    # Defect: a dance whose last picture nobody had placed yet was asked for again and again, and the card stood still for a quarter of an hour.
    # Fix: such a line is passed over, the next ready one is filmed, and it gets its turn once the picture is there.
    plan = {"jobs": [{"id": "land-end", "ref": "ivory-room-wide-high.png"}],
            "scenes": [{"id": "land", "picture": "ivory-wide-high", "picture_end": "land-end"}, {"id": "wing", "picture": "wing"}, {"id": "drop", "picture": "wing", "guide": "guide-drop"}]}
    tried_list = []
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        (folder / "sport-style").mkdir()
        (folder / "sport-style" / "glass.json").write_text(json.dumps({"ref_dir": folder_name, **plan}))
        (folder / "list.txt").write_text("glass land\ndraw glass 832x1024 land-end\nglass drop\nglass wing\n")
        for name in ("ivory.png", "wing.png"):
            (folder / name).write_text("a picture")

        def film_scene(film: str, scene_id: str, card_number: str) -> bool:
            tried_list.append(scene_id)
            return True

        def place_pictures(_seconds: float) -> None:
            for name in ("land-end.png", "ivory-room.png", "guide-drop.mp4"):
                (folder / name).write_text("placed by hand")

        with mock.patch.multiple(film_listed_scenes, LIST_PATH=folder / "list.txt", FILMED_PATH=folder / "filming" / "filmed.txt", WORKS_FOLDER=folder,
                                 film_scene=film_scene, draw_pictures=lambda **wish: tried_list.append("drawn") is None), \
                mock.patch.object(film_listed_scenes.time, "sleep", place_pictures), mock.patch.object(sys, "argv", ["film_listed_scenes.py"]):
            film_listed_scenes.main()
    harness.check("the ready scene first, the others once their pictures are there", tried_list == ["wing", "land", "drawn", "drop"], str(tried_list))


def test_only_the_named_film_is_filmed():
    tried_list, filmed_list = _film_list(line_list=["hill one", "garden two", "hill three", "garden four"], failing_list=[],
                                         option_list=("--only", "garden"))
    harness.check("the other film waits", tried_list == ["two", "four"], str(tried_list))
    harness.check("and is not noted as filmed", filmed_list == ["garden two", "garden four"], str(filmed_list))


def test_a_draw_line_draws_its_pictures_between_two_scenes():
    drawn_list = []

    def run_command(command: list[str], **options: object) -> subprocess.CompletedProcess:
        drawn_list.append(command[1:])
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="PICTURES DRAWN: bowl stone with h3-image\n", stderr="")

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        (folder / "sport-style").mkdir()
        (folder / "sport-style" / "lake.json").write_text(json.dumps({"ref_dir": f"{folder_name}/lake", "scenes": []}))
        with mock.patch.object(film_listed_scenes, "WORKS_FOLDER", folder), mock.patch.object(film_listed_scenes.subprocess, "run", run_command):
            tried_list, filmed_list = _film_list(line_list=["hill one", "draw lake 1344x768 bowl stone", "hill two"], failing_list=[])
    script = str(film_listed_scenes.PROGRAM_FOLDER / "scripts" / "song-videos" / "try_picture_models.sh")
    expected = [[script, str(folder / "sport-style" / "lake.json"), "h3-image", "0", "1344x768", f"{folder_name}/lake/new", "bowl", "stone"]]
    harness.check("the pictures are drawn on the filming card, into the folder for new ones", drawn_list == expected, str(drawn_list))
    harness.check("no scene is called draw or lake", tried_list == ["one", "two"], str(tried_list))
    harness.check("the drawn line is not taken again", filmed_list == ["hill one", "draw lake 1344x768 bowl stone", "hill two"], str(filmed_list))


def test_only_the_named_film_is_drawn():
    with mock.patch.object(film_listed_scenes, "draw_pictures", lambda **wish: True, create=True):
        _, filmed_list = _film_list(line_list=["draw hill 1344x768 a", "draw garden 1344x768 b"], failing_list=[], option_list=("--only", "garden"))
    harness.check("the other film's pictures wait", filmed_list == ["draw garden 1344x768 b"], str(filmed_list))


def test_two_failures_in_a_row_end_the_list():
    tried_list, _ = _film_list(line_list=["hill one", "hill two", "hill three"], failing_list=["one", "two"])
    harness.check("the third scene is not tried on a PC that films nothing", tried_list == ["one", "two"], str(tried_list))


def test_failures_with_a_filmed_scene_between_them_do_not_end_the_list():
    tried_list, _ = _film_list(line_list=["hill one", "hill two", "hill three", "hill four"], failing_list=["one", "three"])
    harness.check("all four are tried", tried_list == ["one", "two", "three", "four"], str(tried_list))


def test_a_single_bright_frame_is_found_and_a_slow_change_is_not():
    harness.check("a bright frame", find_light_jumps.find_jumps(brightness=[20, 20, 58, 20, 20]).flash_frames == [1, 2, 3])
    harness.check("a slow change", find_light_jumps.find_jumps(brightness=[20, 24, 28, 32, 36]).flash_frames == [])
