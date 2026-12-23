"""`mvs setup-model-server` asks which models the model server (`mvs serve-models`) should have on this machine: it lists
each one with what it does, its download size and whether it is here, then installs the ones you name. Nothing is
downloaded until you name it; the server runs with whatever is installed and warns about the rest."""

from __future__ import annotations

import argparse
import sys
from typing import Callable

import config
from models.server_model_errors import ModelInstallFailedError
from models.server_model_spec import ServerModelSetupHandles
from models.server_model_spec import ServerModelSpec
from services import server_model_service
from services import skill_mode_setup_service

__all__ = ["add_model_server_setup_arguments", "cmd_setup_model_server"]

YES_ANSWERS = ("y", "yes")
ALL_ANSWER = "all"


def add_model_server_setup_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--models", default=None, metavar="NAMES",
                        help="the models to install, by name or by their numbers in the list, separated by commas, or "
                             "`all`; asked for when left out, and an empty answer installs nothing")
    parser.add_argument("--list", dest="is_listing", action="store_true",
                        help="show the models with their sizes and whether they are installed, and install nothing")
    parser.add_argument("--yes", dest="is_confirmed", action="store_true",
                        help="install without asking whether to download")


def _format_size(size_bytes: int | None) -> str:
    return "size unknown" if size_bytes is None else skill_mode_setup_service.format_size(size_bytes)


def _render_overview(args: argparse.Namespace,
                     model_list: list[ServerModelSpec],
                     missing_model_list: list[ServerModelSpec],
                     size_dict: dict[str, int | None],
                     free_bytes: int) -> None:
    """Print every model with its number, what it does, its download and whether it is installed, and the free disk."""

    args.logger.info(f"Free disk where the models go: {skill_mode_setup_service.format_size(free_bytes)}")
    for number, model in enumerate(model_list, start=1):
        state_text = "not installed" if model in missing_model_list else "installed"
        args.logger.info(f"{number}. {model.name} ({model.kind}), {_format_size(size_dict[model.name])}, {state_text}")
        args.logger.info(f"   {model.does}")


def _choose_models(answer: str,
                   model_list: list[ServerModelSpec]) -> list[ServerModelSpec]:
    """Give me the models an answer names, by number or name, in the list's order; ValueError naming a word that is
    neither."""

    word_list = [word for word in answer.replace(",", " ").split() if word]
    if [word.lower() for word in word_list] == [ALL_ANSWER]:
        return list(model_list)
    name_dict = {model.name: model for model in model_list}
    chosen_name_set: set[str] = set()
    for word in word_list:
        if word.isdigit() and 1 <= int(word) <= len(model_list):
            chosen_name_set.add(model_list[int(word) - 1].name)
        elif word in name_dict:
            chosen_name_set.add(word)
        else:
            raise ValueError(f"{word!r} is no model of the list: give its number or its name ({', '.join(name_dict)})")

    return [model for model in model_list if model.name in chosen_name_set]


def cmd_setup_model_server(args: argparse.Namespace,
                           handles: ServerModelSetupHandles = server_model_service.REAL_HANDLES,
                           ask: Callable[[str], str] = input) -> int:
    """List the models the model server can install, take the ones asked for and install those this machine lacks.
    Exit 0 when done or when nothing was asked for, 1 when an install failed, 2 when an answer named no model."""

    model_list = server_model_service.list_server_models(platform_name=sys.platform)
    missing_model_list = handles.list_missing_models(model_list)
    size_dict = {model.name: handles.find_download_size_bytes(model) for model in model_list}
    free_bytes = skill_mode_setup_service.find_free_disk_bytes(folder=config.MODELS_DIR)

    # 1. the models, with what each does, costs and whether it is here
    _render_overview(args=args, model_list=model_list, missing_model_list=missing_model_list, size_dict=size_dict,
                     free_bytes=free_bytes)
    if args.is_listing:
        return 0

    # 2. the models to install
    answer = args.models
    try:
        if answer is None:
            answer = ask("Which models do you want to install (numbers or names, separated by commas, or `all`; "
                         "nothing installs none)? ")
        chosen_model_list = _choose_models(answer=answer, model_list=model_list)
    except EOFError:                                          # no terminal to answer from: nothing was asked for
        chosen_model_list = []
    except ValueError as unknown:
        args.logger.error(f"setup-model-server: {unknown}")

        return 2
    to_install_list = [model for model in chosen_model_list if model in missing_model_list]
    for model in chosen_model_list:
        if model not in missing_model_list:
            args.logger.info(f"{model.name} is already installed.")
    if not to_install_list:
        args.logger.info("Nothing was downloaded.")

        return 0

    # 3. the download, after the answer to the one question
    known_size_list = [size_dict[model.name] for model in to_install_list if size_dict[model.name] is not None]
    size_text = skill_mode_setup_service.format_size(sum(known_size_list))
    if len(known_size_list) < len(to_install_list):
        size_text = f"at least {size_text}"
    if sum(known_size_list) > free_bytes:
        args.logger.warning(f"Only {skill_mode_setup_service.format_size(free_bytes)} is free and {size_text} is to "
                            f"download.")
    if not args.is_confirmed:
        try:
            confirmation = ask(f"Download {size_text} for {', '.join(model.name for model in to_install_list)} now? "
                               f"[y/N] ")
        except EOFError:
            confirmation = ""
        if confirmation.strip().lower() not in YES_ANSWERS:
            args.logger.info("Nothing was downloaded.")

            return 0
    for model in to_install_list:
        args.logger.info(f"Installing {model.name} ...")
        try:
            handles.install_model(model)
        except ModelInstallFailedError as failed:
            args.logger.error(f"setup-model-server: {failed}")

            return 1

    # 4. what the server will now serve
    still_missing_list = handles.list_missing_models(to_install_list)
    for model in still_missing_list:
        needed_text = " and ".join(model.required_package_list) or "mflux itself"
        args.logger.warning(f"{model.name}: its files are here, but it still cannot run on this machine: it also needs "
                            f"{needed_text}, installed as requirements-host.txt says.")
    installed_name_list = [model.name for model in to_install_list if model not in still_missing_list]
    if installed_name_list:
        args.logger.info(f"Installed: {', '.join(installed_name_list)}. `mvs serve-models` serves them from its next "
                         f"start.")

    return 0
