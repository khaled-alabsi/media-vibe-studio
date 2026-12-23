"""`setup-model-server` lists the models of the model server with what each does, its download size and whether it is
installed, asks which to install and installs only those this machine lacks. No test here downloads anything: the
installer is a stand-in that records what it was asked for."""

from __future__ import annotations

import argparse
import logging
import sys

from support import harness

import cli
from cli import model_server_setup_command
from models.server_model_errors import ModelInstallFailedError
from models.server_model_spec import ServerModelSetupHandles
from services import server_model_service

MODEL_LIST = server_model_service.list_server_models(platform_name=sys.platform)
NAME_LIST = [model.name for model in MODEL_LIST]


class _RecordingHandler(logging.Handler):
    """Keeps every line a command logs."""

    def __init__(self) -> None:
        super().__init__()
        self.line_list: list[str] = []

    def emit(self, record) -> None:
        self.line_list.append(record.getMessage())


class _StandInInstaller:
    """Stands in for the disk check, the size lookup and the download: `held_name_list` are installed, every model is
    1 GB, and an install puts the model on the list unless it is in `failing_name_list` or `unrunnable_name_list`."""

    def __init__(self,
                 held_name_list: list[str],
                 failing_name_list: tuple[str, ...] = (),
                 unrunnable_name_list: tuple[str, ...] = ()) -> None:
        self.held_name_list = list(held_name_list)
        self.failing_name_list = failing_name_list
        self.unrunnable_name_list = unrunnable_name_list
        self.installed_name_list: list[str] = []

    def list_missing_models(self, model_list):
        return [model for model in model_list if model.name not in self.held_name_list]

    def find_download_size_bytes(self, model):
        return 1_000_000_000

    def install_model(self, model):
        if model.name in self.failing_name_list:
            raise ModelInstallFailedError(f"{model.name} was not installed: no route to host")
        self.installed_name_list.append(model.name)
        if model.name not in self.unrunnable_name_list:
            self.held_name_list.append(model.name)

    def build_handles(self) -> ServerModelSetupHandles:
        return ServerModelSetupHandles(list_missing_models=self.list_missing_models,
                                       find_download_size_bytes=self.find_download_size_bytes,
                                       install_model=self.install_model)


def _run_setup(word_list: list[str],
               installer: _StandInInstaller,
               answer_list: list[str] | None = None) -> tuple[int, list[str], list[str]]:
    """Run the command with these words and these typed answers; give me its exit code, its lines and the questions."""

    args = cli.build_parser().parse_args(["setup-model-server", *word_list])
    recorder = _RecordingHandler()
    args.logger = logging.getLogger("test_model_server_setup")
    args.logger.addHandler(recorder)
    args.logger.setLevel(logging.INFO)
    remaining_answer_list = list(answer_list or [])
    question_list: list[str] = []

    def ask(question: str) -> str:
        question_list.append(question)
        if not remaining_answer_list:
            raise EOFError
        return remaining_answer_list.pop(0)

    try:
        exit_code = cli.HANDLERS["setup-model-server"](args=args, handles=installer.build_handles(), ask=ask)
    finally:
        args.logger.removeHandler(recorder)

    return exit_code, recorder.line_list, question_list


def test_the_command_is_registered_with_its_flags():
    args = cli.build_parser().parse_args(["setup-model-server", "--models", "ben3", "--yes"])
    harness.check("the handler is the setup command's",
                  cli.HANDLERS["setup-model-server"] is model_server_setup_command.cmd_setup_model_server,
                  str(cli.HANDLERS.get("setup-model-server")))
    harness.check("--models and --yes are read", (args.models, args.is_confirmed, args.is_listing) == ("ben3", True, False),
                  str(args))


def test_the_list_shows_every_model_with_what_it_does_its_size_and_whether_it_is_installed_and_installs_nothing():
    installer = _StandInInstaller(held_name_list=["ben3"])
    exit_code, line_list, question_list = _run_setup(word_list=["--list"], installer=installer)
    harness.check("it ends with 0 and asks nothing", exit_code == 0 and question_list == [], str((exit_code, question_list)))
    harness.check("the first line is the free disk", line_list[0].startswith("Free disk where the models go: "), line_list[0])
    first_line = line_list[1]
    harness.check("each model has a numbered line with its kind, size and state, then what it does",
                  first_line == f"1. {MODEL_LIST[0].name} ({MODEL_LIST[0].kind}), 1.00 GB, not installed"
                  and line_list[2] == f"   {MODEL_LIST[0].does}", "\n".join(line_list[:3]))
    ben3_line = [line for line in line_list if line.split(" ")[1:2] == ["ben3"]]
    ben3_number = [model.name for model in MODEL_LIST].index("ben3") + 1
    harness.check("BEN3, on disk, reads installed", ben3_line == [f"{ben3_number}. ben3 (background-removal), "
                                                                  f"1.00 GB, installed"], str(ben3_line))
    harness.check("nothing was installed", installer.installed_name_list == [], str(installer.installed_name_list))


def test_the_models_named_by_number_and_name_are_installed_after_one_yes_and_an_installed_one_is_skipped():
    installer = _StandInInstaller(held_name_list=[NAME_LIST[0]])
    exit_code, line_list, question_list = _run_setup(word_list=[], installer=installer,
                                                     answer_list=[f"1, 2 ben3", "y"])
    harness.check("it ends with 0", exit_code == 0, "\n".join(line_list))
    harness.check("the two missing models it named were installed, in the list's order",
                  installer.installed_name_list == [NAME_LIST[1], "ben3"], str(installer.installed_name_list))
    harness.check("it asked which models, then whether to download their 2 GB",
                  len(question_list) == 2 and question_list[1].startswith(f"Download 2.00 GB for {NAME_LIST[1]}, ben3 now?"),
                  str(question_list))
    harness.check("the model already here is named as installed, never downloaded again",
                  f"{NAME_LIST[0]} is already installed." in line_list, "\n".join(line_list))
    harness.check("the last line says the server serves them from its next start",
                  line_list[-1] == f"Installed: {NAME_LIST[1]}, ben3. `mvs serve-models` serves them from its next start.",
                  line_list[-1])


def test_an_empty_answer_a_no_and_no_terminal_install_nothing():
    for answer_list, case in (([""], "an empty answer"), (["ben3", "n"], "a no to the download"),
                              ([], "no terminal to answer from")):
        installer = _StandInInstaller(held_name_list=[])
        exit_code, line_list, _questions = _run_setup(word_list=[], installer=installer, answer_list=answer_list)
        harness.check(f"{case}: nothing is installed and it ends with 0",
                      exit_code == 0 and installer.installed_name_list == [] and line_list[-1] == "Nothing was downloaded.",
                      str((exit_code, installer.installed_name_list, line_list[-1:])))


def test_a_word_that_names_no_model_ends_with_2_and_names_the_word():
    installer = _StandInInstaller(held_name_list=[])
    exit_code, line_list, _questions = _run_setup(word_list=["--models", "ben3,rembg"], installer=installer)
    harness.check("it ends with 2 and installs nothing", exit_code == 2 and installer.installed_name_list == [],
                  str((exit_code, installer.installed_name_list)))
    harness.check("the error names the word and the models it could have named",
                  line_list[-1].startswith("setup-model-server: 'rembg' is no model of the list") and "ben3" in line_list[-1],
                  line_list[-1])


def test_all_with_yes_installs_every_missing_model_without_asking():
    installer = _StandInInstaller(held_name_list=["ben3"])
    exit_code, _lines, question_list = _run_setup(word_list=["--models", "all", "--yes"], installer=installer)
    harness.check("every missing model is installed and nothing is asked",
                  exit_code == 0 and installer.installed_name_list == [name for name in NAME_LIST if name != "ben3"]
                  and question_list == [], str((exit_code, installer.installed_name_list, question_list)))


def test_a_failed_download_ends_with_1_and_says_why():
    installer = _StandInInstaller(held_name_list=[], failing_name_list=("ben3",))
    exit_code, line_list, _questions = _run_setup(word_list=["--models", "ben3", "--yes"], installer=installer)
    harness.check("it ends with 1 and the line says why",
                  exit_code == 1 and line_list[-1] == "setup-model-server: ben3 was not installed: no route to host",
                  str((exit_code, line_list[-1:])))


def test_a_model_that_lacks_its_package_is_named_with_the_package_defect():
    # Defect: the setup called the photo enlarger installed while the package that loads it, spandrel, was missing.
    # Fix: the setup says which package the model still needs, and does not call it installed.
    installer = _StandInInstaller(held_name_list=[], unrunnable_name_list=("4x-nomos8k-dat",))
    exit_code, line_list, _questions = _run_setup(word_list=["--models", "4x-nomos8k-dat", "--yes"], installer=installer)
    harness.check("it ends with 0", exit_code == 0, "\n".join(line_list))
    harness.check("the last line names the package, and nothing is called installed",
                  line_list[-1] == "4x-nomos8k-dat: its files are here, but it still cannot run on this machine: it also "
                                   "needs spandrel and torchvision, installed as requirements-host.txt says.", line_list[-1])


def test_a_model_whose_files_came_but_which_still_cannot_run_is_named_and_not_called_installed():
    installer = _StandInInstaller(held_name_list=[], unrunnable_name_list=(NAME_LIST[0],))
    exit_code, line_list, _questions = _run_setup(word_list=["--models", f"{NAME_LIST[0]},ben3", "--yes"],
                                                  installer=installer)
    harness.check("it ends with 0", exit_code == 0, "\n".join(line_list))
    harness.check("the model that still cannot run is named with what it lacks",
                  f"{NAME_LIST[0]}: its files are here, but it still cannot run on this machine: it also needs mflux "
                  f"itself, installed as requirements-host.txt says." in line_list, "\n".join(line_list))
    harness.check("only BEN3 is called installed",
                  line_list[-1] == "Installed: ben3. `mvs serve-models` serves them from its next start.", line_list[-1])
