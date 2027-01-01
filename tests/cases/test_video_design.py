"""The design of a video: chosen by the theme of its story from the designs its style has, with the reason kept in the project."""

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import config
from support import harness

from cli import video_design_command
from models.video_design_errors import VideoDesignError
from services import studio_project_service
from services import video_design_service

STYLE = "who-is-singer"
REASON = "the singer finds one friend after another through music, which its bright rings show"
OPENING_MEANING = "the reader saw a singer in front of the rings of her own voice, which grow as she speaks"
SINGER_PROJECT = {"playbook": "who-is", "videoStyle": STYLE, "name": "Who is Bärbel", "scenes": [{"id": "opening"}]}


def _run_pick_design(project_file: Path | None = None,
                     asked_name: str = "",
                     reason: str = "",
                     style_name: str = STYLE) -> tuple[int, str]:
    """Give me the exit code of `mvs pick-design` and what it printed."""

    printed = io.StringIO()
    arguments = argparse.Namespace(style_name=style_name, project_file=project_file, asked_name=asked_name, reason=reason)
    with contextlib.redirect_stdout(printed):
        exit_code = video_design_command.cmd_pick_design(arguments)

    return exit_code, printed.getvalue()


def test_every_design_of_the_singer_style_says_its_atmosphere_and_its_themes():
    name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style=STYLE)
    harness.check("the accepted designs are there to choose from",
                  set(name_list) == {"stage-and-records", "concert-poster", "sound-picture", "street-march", "sheet-music", "cell-wall", "open-hall", "front-row",
                                     "pub-counter"}, str(name_list))
    theme_list = [video_design_service.load_design_themes(context_dir=config.AGENT_CONTEXT_DIR, style=STYLE, design_name=name)
                  for name in name_list]
    thin_list = [name for name, theme_dict in zip(name_list, theme_list) if min(len(text.split()) for text in theme_dict.values()) < 8]
    harness.check("each one says all three in more than a few words", thin_list == [], str(thin_list))
    harness.check("no two designs fit the same stories", len({theme_dict["themes"] for theme_dict in theme_list}) == len(name_list), "")


def test_every_style_file_lists_its_designs_where_the_playbook_check_reads_them_defect():
    # Defect: the singer style's list of designs was reworded, the playbook check found none of the five, and every test still passed.
    # Fix: the playbook check runs with the design tests.
    result = subprocess.run([sys.executable, str(config.AGENT_CONTEXT_DIR.parent / "scripts" / "check_playbooks.py")],
                            capture_output=True,
                            text=True,
                            check=False)
    harness.check("the playbooks, styles and types name each other", (result.returncode, result.stdout) == (0, ""), result.stdout + result.stderr)


def test_a_quotation_video_has_its_designs_with_their_atmosphere_and_the_build_refuses_one_nobody_chose():
    name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style="quotation")
    harness.check("the accepted designs are there to choose from",
                  set(name_list) == {"cinema", "red-thread", "book", "playing-cards", "gramophone", "board-game", "medals", "speaking-hands",
                                     "motorcycle-in-pieces", "words-in-the-air", "clothes-rail", "music-box", "empty-light", "flying-letter",
                                     "lamplight", "mushroom-stone", "braille-note", "hidden-globe"}, str(name_list))
    theme_list = [video_design_service.load_design_themes(context_dir=config.AGENT_CONTEXT_DIR, style="quotation", design_name=name)
                  for name in name_list]
    thin_list = [name for name, theme_dict in zip(name_list, theme_list) if min(len(text.split()) for text in theme_dict.values()) < 8]
    harness.check("each one says its atmosphere, its stories and those it is not for", thin_list == [], str(thin_list))
    harness.check("no two feel or look the same", all(len({theme_dict[line] for theme_dict in theme_list}) == len(name_list) for line in ("atmosphere", "feeling", "look")), "")
    project = {"playbook": "who-is", "videoStyle": "quotation", "name": "Bärbel: a kind word", "scenes": [{"id": "words"}]}
    with tempfile.TemporaryDirectory() as folder:
        bare_list = studio_project_service.list_design_choice_refusals(project=project, project_dir=Path(folder))
        harness.check("a video with no design is refused, and told how to choose",
                      len(bare_list) == 1 and "pick-design quotation" in bare_list[0], str(bare_list))
        chosen_project = {**project, "videoType": "red-thread", "videoTypeReason": "she helped a stranger, and the thread ties the two together",
                          "openingMeaning": OPENING_MEANING}
        chosen_list = studio_project_service.list_design_choice_refusals(project=chosen_project, project_dir=Path(folder))
        harness.check("a chosen design with its reason passes", chosen_list == [], str(chosen_list))


def test_an_actor_video_has_eight_designs_with_their_atmosphere_and_the_build_refuses_one_nobody_chose():
    name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor")
    harness.check("the eight accepted designs are there to choose from",
                  set(name_list) == {"film-set", "film-reel", "comic", "jewel-case", "pop-up-book", "highway", "poker-table", "night-train"},
                  str(name_list))
    theme_list = [video_design_service.load_design_themes(context_dir=config.AGENT_CONTEXT_DIR, style="who-is-actor", design_name=name)
                  for name in name_list]
    thin_list = [name for name, theme_dict in zip(name_list, theme_list) if min(len(text.split()) for text in theme_dict.values()) < 8]
    harness.check("each one says its atmosphere, its themes and those it is not for", thin_list == [], str(thin_list))
    harness.check("no two fit the same actors", len({theme_dict["themes"] for theme_dict in theme_list}) == len(name_list), "")
    project = {"playbook": "who-is", "videoStyle": "who-is-actor", "name": "Who is Bärbel", "videoType": "jewel-case", "scenes": [{"id": "roles"}]}
    with tempfile.TemporaryDirectory() as folder:
        bare_list = studio_project_service.list_design_choice_refusals(project=project, project_dir=Path(folder))
        harness.check("a design with no reason is refused, and told how to choose",
                      len(bare_list) == 1 and "pick-design who-is-actor" in bare_list[0], str(bare_list))
        chosen_project = {**project, "videoTypeReason": "the whole world photographed her, and this design is about glamour and what it was worth",
                          "openingMeaning": OPENING_MEANING}
        chosen_list = studio_project_service.list_design_choice_refusals(project=chosen_project, project_dir=Path(folder))
        harness.check("a chosen design with its reason passes", chosen_list == [], str(chosen_list))


def test_the_command_lists_the_designs_and_chooses_none_by_itself():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps(SINGER_PROJECT, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_pick_design(project_file=project_file)
        name_list = video_design_service.list_design_names(context_dir=config.AGENT_CONTEXT_DIR, style=STYLE)
        harness.check("every design is listed with its whole description",
                      exit_code == 0 and all(name in printed_text for name in name_list)
                      and all(printed_text.count(f"  {line}: ") == len(name_list) for line in ("atmosphere", "feeling", "look", "themes", "not for")),
                      printed_text)
        harness.check("the project got no design", json.loads(project_file.read_text(encoding="utf-8")) == SINGER_PROJECT, "")


def test_the_command_writes_the_chosen_design_and_its_reason_and_keeps_everything_else():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps(SINGER_PROJECT, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_pick_design(project_file=project_file, asked_name="sound-picture", reason=REASON)
        project = json.loads(project_file.read_text(encoding="utf-8"))
        chosen = (project.pop("videoType", ""), project.pop("videoTypeReason", ""))
        harness.check("the design and the reason are in the project", exit_code == 0 and chosen == ("sound-picture", REASON), printed_text)
        harness.check("the command names the file to read", "sound-picture.md" in printed_text, printed_text)
        harness.check("nothing else of the project changed", project == SINGER_PROJECT, str(project))


def test_the_command_refuses_a_choice_it_cannot_take_and_changes_no_project():
    with tempfile.TemporaryDirectory() as folder:
        project_file = Path(folder) / "project.json"
        project_file.write_text(json.dumps(SINGER_PROJECT, ensure_ascii=False), encoding="utf-8")
        exit_code, printed_text = _run_pick_design(project_file=project_file, asked_name="oil", reason=REASON)
        harness.check("an unknown design is refused, naming those that exist",
                      exit_code == 2 and "'oil'" in printed_text and "concert-poster" in printed_text, printed_text)
        exit_code, printed_text = _run_pick_design(project_file=project_file, asked_name="sound-picture", reason="it fits")
        harness.check("a choice with no real reason is refused", exit_code == 2 and "why the design fits" in printed_text, printed_text)
        harness.check("the project is as it was", json.loads(project_file.read_text(encoding="utf-8")) == SINGER_PROJECT, "")
        exit_code, printed_text = _run_pick_design(project_file=Path(folder) / "none.json")
        harness.check("a project that is not there is named", exit_code == 2 and "none.json" in printed_text, printed_text)
    exit_code, printed_text = _run_pick_design(style_name="no-such-style")
    harness.check("a style that does not exist is refused", exit_code == 2 and "no-such-style" in printed_text, printed_text)


def test_a_design_without_its_themes_is_refused_by_name():
    with tempfile.TemporaryDirectory() as folder:
        design_file = Path(folder) / "types" / STYLE / "plain.md"
        design_file.parent.mkdir(parents=True)
        design_file.write_text("# Type: plain\n\nAtmosphere: quiet and still.\n\nFeeling: calm.\n\nLook: white.\n\n## Scene plan\n", encoding="utf-8")
        refused_text = ""
        try:
            video_design_service.load_design_themes(context_dir=Path(folder), style=STYLE, design_name="plain")
        except VideoDesignError as refused:
            refused_text = str(refused)
    harness.check("the missing line and its file are named", "Themes: " in refused_text and "plain.md" in refused_text, refused_text)


def test_the_build_refuses_an_opening_whose_meaning_no_fresh_reader_said_defect():
    # Defect: a quotation video opened on a portrait hanging from a clothes hanger, which meant nothing with its words; only later scenes
    # had been shown to a fresh reader. Fix: the build asks for what a fresh reader said of the opening's own picture.
    project = {**SINGER_PROJECT, "videoType": "sound-picture", "videoTypeReason": REASON}
    with tempfile.TemporaryDirectory() as folder:
        for opening_meaning in ("", "it looks nice"):
            refusal_list = studio_project_service.list_design_choice_refusals(project={**project, "openingMeaning": opening_meaning},
                                                                              project_dir=Path(folder))
            harness.check(f"an opening with {opening_meaning!r} is refused, and told what to ask",
                          len(refusal_list) == 1 and "openingMeaning" in refusal_list[0] and "fresh reader" in refusal_list[0], str(refusal_list))


def test_the_build_refuses_a_new_singer_video_whose_design_nobody_chose():
    with tempfile.TemporaryDirectory() as folder:
        project_dir = Path(folder)
        bare_list = studio_project_service.list_design_choice_refusals(project=SINGER_PROJECT, project_dir=project_dir)
        harness.check("a video with no design is refused, and told how to choose",
                      len(bare_list) == 1 and "pick-design who-is-singer" in bare_list[0], str(bare_list))
        no_reason_list = studio_project_service.list_design_choice_refusals(project={**SINGER_PROJECT, "videoType": "sound-picture"},
                                                                            project_dir=project_dir)
        harness.check("a design with no reason is refused", len(no_reason_list) == 1 and "videoTypeReason" in no_reason_list[0], str(no_reason_list))
        chosen_project = {**SINGER_PROJECT, "videoType": "sound-picture", "videoTypeReason": REASON, "openingMeaning": OPENING_MEANING}
        chosen_list = studio_project_service.list_design_choice_refusals(project=chosen_project, project_dir=project_dir)
        harness.check("a chosen design with its reason and its opening's meaning passes", chosen_list == [], str(chosen_list))
        politician_list = studio_project_service.list_design_choice_refusals(project={**SINGER_PROJECT, "videoStyle": "who-is-politician"},
                                                                             project_dir=project_dir)
        harness.check("a style with no such designs is not asked", politician_list == [], str(politician_list))
        (project_dir / "flow").mkdir()
        (project_dir / "flow" / "version-of.md").write_text("video-1.mp4\n", encoding="utf-8")
        (project_dir / "video-1.mp4").write_bytes(b"finished")
        version_list = studio_project_service.list_design_choice_refusals(project=SINGER_PROJECT, project_dir=project_dir)
        harness.check("a new version of a finished video keeps the design it has", version_list == [], str(version_list))
