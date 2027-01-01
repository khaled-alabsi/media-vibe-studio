"""The look of a video's drawings: drawn at random once for each video, asked for by the build, and painted with no model."""

import argparse
import contextlib
import io
import json
import random
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from support import harness

from cli import drawing_look_command
from models.drawing_look_errors import DrawingLookError, UnpaintablePictureError
from models.drawing_look_spec import DrawingLookSpec
from services import drawing_look_service
from services import hand_painting_service
from services import studio_project_service

ACTOR_PROJECT = {"playbook": "who-is", "videoStyle": "who-is-actor", "videoType": "film-set", "name": "Who is Ada",
                 "scenes": [{"id": "roles", "template": "role_run"}, {"id": "life", "template": "year_ruler"}]}
LOOK_NAMES = ["screen-print", "pencil", "watercolour"]


def _make_flat_drawing(width: int = 108,
                       height: int = 192) -> np.ndarray:
    """Give me a small flat drawing: a red house on a green field under a blue sky."""

    flat = np.full((height, width, 3), (163, 207, 228), dtype=np.uint8)
    flat[height // 2:] = (127, 166, 127)
    flat[height // 3:2 * height // 3, width // 4:3 * width // 4] = (200, 60, 50)

    return flat


def _run_command(command, **arguments) -> tuple[int, str]:
    """Give me the exit code of a command and what it printed."""

    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exit_code = command(argparse.Namespace(**arguments))

    return exit_code, printed.getvalue()


def test_the_film_set_type_names_the_three_looks_and_each_one_exists():
    name_list = studio_project_service.list_drawing_look_names(ACTOR_PROJECT)
    harness.check("an actor video of the film set type draws from the three looks", name_list == LOOK_NAMES, str(name_list))
    look_dict = drawing_look_service.load_drawing_looks()
    harness.check("every entry of the list is a look", all(isinstance(look, DrawingLookSpec) for look in look_dict.values()), str(look_dict))
    missing_list = [name for name in name_list if name not in look_dict]
    harness.check("the program holds every look the type names", missing_list == [], str(missing_list))
    unpainted_list = [look.name for look in look_dict.values() if look.paint and look.paint not in hand_painting_service.PAINTINGS]
    harness.check("every painting a look names can be painted", unpainted_list == [], str(unpainted_list))
    comic_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "comic"})
    harness.check("the comic type draws in the comic look alone", comic_list == ["comic"] and "comic" in look_dict, str(comic_list))
    jewel_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "jewel-case"})
    harness.check("the jewel case type draws gold signs alone", jewel_list == ["gold-sign"] and "gold-sign" in look_dict, str(jewel_list))
    popup_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "pop-up-book"})
    harness.check("the pop-up book type draws paper things alone", popup_list == ["paper-cut"] and "paper-cut" in look_dict, str(popup_list))
    train_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "night-train"})
    harness.check("the night train type draws solid things alone", train_list == ["solid-thing"] and "solid-thing" in look_dict, str(train_list))
    highway_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "highway"})
    harness.check("the highway type draws road signs alone", highway_list == ["road-sign"] and "road-sign" in look_dict, str(highway_list))
    poker_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "poker-table"})
    harness.check("the poker table type draws pictures for its engraved cards alone",
                  poker_list == ["engraving-source"] and "engraving-source" in look_dict, str(poker_list))
    reel_list = studio_project_service.list_drawing_look_names({**ACTOR_PROJECT, "videoType": "film-reel"})
    harness.check("the film reel type has its own negative look and draws from no list", reel_list == [], str(reel_list))


def test_each_video_gets_a_look_at_random_and_keeps_it():
    picked_set = set()
    for seed in range(40):
        look = drawing_look_service.pick_drawing_look(project=dict(ACTOR_PROJECT), name_list=LOOK_NAMES, chance=random.Random(seed))
        picked_set.add(look.name)
    harness.check("over many videos every look comes up", picked_set == set(LOOK_NAMES), str(picked_set))
    project = {**ACTOR_PROJECT, "drawingLook": "pencil"}
    again_set = {drawing_look_service.pick_drawing_look(project=project, name_list=LOOK_NAMES).name for _ in range(20)}
    harness.check("a video that has its look keeps it on every later call", again_set == {"pencil"}, str(again_set))
    asked = drawing_look_service.pick_drawing_look(project=project, name_list=LOOK_NAMES, asked_name="watercolour")
    harness.check("the look the user names wins over the one it had", asked.name == "watercolour" and project["drawingLook"] == "watercolour",
                  str(project))
    for name_list, asked_name in ((LOOK_NAMES, "oil"), ([], ""), (["oil"], "")):
        refused_text = ""
        try:
            drawing_look_service.pick_drawing_look(project=dict(ACTOR_PROJECT), name_list=name_list, asked_name=asked_name)
        except DrawingLookError as refused:
            refused_text = str(refused)
        harness.check(f"looks {name_list} with {asked_name!r} asked for are refused with a reason", refused_text != "", "")


def test_the_build_refuses_drawn_roles_with_no_look_and_leaves_other_videos_alone():
    refusal_list = studio_project_service.list_drawing_look_refusals(ACTOR_PROJECT)
    harness.check("drawn roles with no look are refused, naming the command",
                  len(refusal_list) == 1 and "pick-drawing-look" in refusal_list[0], str(refusal_list))
    unknown_list = studio_project_service.list_drawing_look_refusals({**ACTOR_PROJECT, "drawingLook": "oil"})
    harness.check("a look the type does not have is refused by its name", len(unknown_list) == 1 and "'oil'" in unknown_list[0], str(unknown_list))
    for name, project in (("a look of the list", {**ACTOR_PROJECT, "drawingLook": "pencil"}),
                          ("a video with no drawn roles", {**ACTOR_PROJECT, "scenes": [{"id": "life", "template": "year_ruler"}]}),
                          ("the film reel type", {**ACTOR_PROJECT, "videoType": "film-reel"}),
                          ("a project of no playbook", {"scenes": ACTOR_PROJECT["scenes"]})):
        passed_list = studio_project_service.list_drawing_look_refusals(project)
        harness.check(f"{name} passes", passed_list == [], str(passed_list))


def test_the_command_writes_the_look_into_the_project_and_keeps_everything_else():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps({**ACTOR_PROJECT, "note": "Bärbel’s video"}, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_command(drawing_look_command.cmd_pick_drawing_look, project_file=project_file, asked_name="")
        project = json.loads(project_file.read_text(encoding="utf-8"))
        look_name = project.pop("drawingLook", "")
        harness.check("the look is in the project and in what the command says",
                      exit_code == 0 and look_name in LOOK_NAMES and f"in the look {look_name}" in printed_text, printed_text)
        harness.check("nothing else of the project changed", project == {**ACTOR_PROJECT, "note": "Bärbel’s video"}, str(project))
        _, second_text = _run_command(drawing_look_command.cmd_pick_drawing_look, project_file=project_file, asked_name="")
        harness.check("a second call says the look stays", f"already has the look {look_name}" in second_text, second_text)


def test_a_flat_drawing_is_painted_in_pencil_without_colour_and_in_watercolour_with_its_colours():
    flat = _make_flat_drawing()
    pencil = hand_painting_service.draw_by_hand(flat=flat, paint_name="pencil", seed=3)
    harness.check("pencil keeps the size and has no colour",
                  pencil.shape == flat.shape and (pencil[..., 0] == pencil[..., 1]).all() and (pencil[..., 1] == pencil[..., 2]).all(), str(pencil.shape))
    watercolour = hand_painting_service.draw_by_hand(flat=flat, paint_name="watercolour", seed=3).astype(float)
    house = watercolour[80:112, 40:68].mean(axis=(0, 1))
    sky = watercolour[8:50, 10:98].mean(axis=(0, 1))
    harness.check("the house stays red and the sky blue", house[0] > house[2] + 40 and sky[2] > sky[0] + 15, f"{house} {sky}")
    harness.check("a wash is not one flat colour", watercolour[8:50, 10:98].std(axis=(0, 1)).min() > 2, "")
    again = hand_painting_service.draw_by_hand(flat=flat, paint_name="watercolour", seed=3)
    harness.check("the same seed paints the same picture", (again == watercolour).all(), "")


def test_a_picture_that_is_no_flat_drawing_is_refused_and_one_plain_colour_is_painted():
    photo = np.random.default_rng(1).integers(low=0, high=255, size=(192, 108, 3), dtype=np.uint8)
    refused_text = ""
    try:
        hand_painting_service.draw_by_hand(flat=photo, paint_name="pencil", seed=1)
    except UnpaintablePictureError as refused:
        refused_text = str(refused)
    harness.check("a picture with soft edges or shading is refused, saying how to draw it", "hard edges" in refused_text, refused_text)
    plain = np.full((192, 108, 3), 200, dtype=np.uint8)
    harness.check("a picture of one colour is painted too",
                  hand_painting_service.draw_by_hand(flat=plain, paint_name="watercolour", seed=1).shape == plain.shape, "")


def test_the_paint_command_writes_each_picture_and_never_paints_over_the_flat_one():
    with tempfile.TemporaryDirectory() as folder:
        flat_file = Path(folder) / "flat" / "role-1.png"
        flat_file.parent.mkdir()
        Image.fromarray(_make_flat_drawing()).save(flat_file)
        out_dir = Path(folder) / "painted"
        exit_code, printed_text = _run_command(drawing_look_command.cmd_paint_drawings, picture_files=[flat_file], look_name="watercolour",
                                               out_dir=out_dir, seed=1)
        harness.check("the painted picture has the flat one's name", exit_code == 0 and (out_dir / "role-1.png").is_file(), printed_text)
        flat_bytes = flat_file.read_bytes()
        exit_code, printed_text = _run_command(drawing_look_command.cmd_paint_drawings, picture_files=[flat_file], look_name="pencil",
                                               out_dir=flat_file.parent, seed=1)
        harness.check("painting into the flat drawing's own folder is refused", exit_code == 2 and flat_file.read_bytes() == flat_bytes, printed_text)
        exit_code, printed_text = _run_command(drawing_look_command.cmd_paint_drawings, picture_files=[flat_file], look_name="screen-print",
                                               out_dir=out_dir, seed=1)
        harness.check("a look with no painting is refused", exit_code == 2, printed_text)
