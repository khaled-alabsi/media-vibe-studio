"""The design of a video: drawn at random once for each new video from the designs its style has."""

import argparse
import contextlib
import io
import json
import random
import tempfile
from pathlib import Path

import config
from support import harness

from cli import video_design_command
from models.video_design_errors import VideoDesignError
from services import video_design_service

STYLE = "who-is-singer"
SINGER_PROJECT = {"concept": "who-is", "videoStyle": STYLE, "name": "Who is Bärbel", "scenes": [{"id": "opening"}]}


def _run_pick_design(project_file: Path | None = None,
                     asked_name: str = "",
                     style_name: str = STYLE) -> tuple[int, str]:
    """Give me the exit code of `mvs pick-design` and what it printed."""

    printed = io.StringIO()
    arguments = argparse.Namespace(style_name=style_name, project_file=project_file, asked_name=asked_name)
    with contextlib.redirect_stdout(printed):
        exit_code = video_design_command.cmd_pick_design(arguments)

    return exit_code, printed.getvalue()


def test_the_singer_style_has_designs_and_each_one_has_its_file():
    name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style=STYLE)
    harness.check("the first look and the concert posters are both in the draw",
                  {"stage-and-records", "concert-poster"} <= set(name_list), str(name_list))
    missing_list = [name for name in name_list if not (config.AGENT_CONTEXT_DIR / "tastes" / STYLE / f"{name}.md").is_file()]
    harness.check("every design has a file a worker reads", missing_list == [], str(missing_list))


def test_every_design_comes_up_and_a_video_keeps_the_one_it_has():
    name_list = ["one", "two", "three"]
    picked_set = {video_design_service.pick_video_design(design_name_list=name_list, chance=random.Random(seed)) for seed in range(60)}
    harness.check("over many videos every design comes up", picked_set == set(name_list), str(picked_set))
    kept_set = {video_design_service.pick_video_design(design_name_list=name_list, kept_name="two") for _ in range(30)}
    harness.check("a video that has a design keeps it", kept_set == {"two"}, str(kept_set))
    asked_name = video_design_service.pick_video_design(design_name_list=name_list, asked_name="three", kept_name="two")
    harness.check("the design the user names wins over the one it had", asked_name == "three", asked_name)
    refused_text = ""
    try:
        video_design_service.pick_video_design(design_name_list=name_list, asked_name="four")
    except VideoDesignError as refused:
        refused_text = str(refused)
    harness.check("a design that does not exist is refused, naming those that do", "one, two, three" in refused_text, refused_text)


def test_the_command_writes_the_design_into_the_project_and_keeps_everything_else():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps(SINGER_PROJECT, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_pick_design(project_file=project_file)
        project = json.loads(project_file.read_text(encoding="utf-8"))
        design_name = project.pop("taste", "")
        harness.check("the design is in the project and in what the command says",
                      exit_code == 0 and design_name != "" and f"is {design_name} " in printed_text, printed_text)
        harness.check("the command names the file to read", f"{design_name}.md" in printed_text, printed_text)
        harness.check("nothing else of the project changed", project == SINGER_PROJECT, str(project))
        _, second_text = _run_pick_design(project_file=project_file)
        harness.check("a second call says the design stays", f"already has the design {design_name}" in second_text, second_text)


def test_the_command_refuses_what_it_cannot_choose_and_changes_no_project():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps(SINGER_PROJECT, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_pick_design(project_file=project_file, asked_name="oil")
        harness.check("an unknown design is refused", exit_code == 2 and "'oil'" in printed_text, printed_text)
        harness.check("the project is as it was", json.loads(project_file.read_text(encoding="utf-8")) == SINGER_PROJECT, "")
        exit_code, printed_text = _run_pick_design(project_file=Path(folder) / "none.json")
        harness.check("a project that is not there is named", exit_code == 2 and "none.json" in printed_text, printed_text)
    exit_code, printed_text = _run_pick_design(style_name="no-such-style")
    harness.check("a style that does not exist is refused", exit_code == 2 and "no-such-style" in printed_text, printed_text)
