"""`setup-skill-mode` asks which setup you want for skill mode, shows each choice's download size, graphics memory and
the free disk, then fetches what that setup needs and prints the settings it asks you to add."""

from __future__ import annotations

import argparse
import urllib.error
from typing import Callable

import config
from models.skill_mode_setup_spec import SetupFetchHandles
from models.skill_mode_setup_spec import SetupSpec
from models.skill_mode_setup_spec import SkillModeCatalogueSpec
from services import asset_fetch_service
from services import skill_mode_setup_service

__all__ = ["add_skill_mode_setup_arguments", "cmd_setup_skill_mode", "REAL_HANDLES"]

REAL_HANDLES = SetupFetchHandles(download_files=asset_fetch_service.fetch_model,
                                 is_on_disk=asset_fetch_service.is_model_on_disk,
                                 fetch_base_kit=asset_fetch_service.fetch_base_kit,
                                 is_base_kit_on_disk=asset_fetch_service.is_base_kit_on_disk)
YES_ANSWERS = ("y", "yes")


def add_skill_mode_setup_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--setup", default=None, metavar="NAME",
                        help="the setup to fetch, by name or by its number in the list; asked for when left out")
    parser.add_argument("--list", dest="is_listing", action="store_true",
                        help="show the setups with their sizes and fetch nothing")
    parser.add_argument("--yes", dest="is_confirmed", action="store_true",
                        help="fetch without asking whether to download")


def _render_overview(args: argparse.Namespace,
                     catalogue: SkillModeCatalogueSpec,
                     handles: SetupFetchHandles,
                     free_bytes: int) -> None:
    """Print every setup with its number, its download, the graphics memory it needs and the free disk after it."""

    args.logger.info(f"Free disk where the models go: {skill_mode_setup_service.format_size(free_bytes)}")
    for number, setup in enumerate(catalogue.setup_list, start=1):
        whole_bytes = skill_mode_setup_service.calculate_download_size_bytes(catalogue=catalogue, setup=setup)
        missing_bytes = skill_mode_setup_service.calculate_missing_size_bytes(catalogue=catalogue,
                                                                              setup=setup,
                                                                              handles=handles)
        gpu_memory_gb = skill_mode_setup_service.calculate_needed_gpu_memory_gb(catalogue=catalogue, setup=setup)
        gpu_text = f"{gpu_memory_gb:g} GB of graphics memory" if gpu_memory_gb else "no graphics memory"
        args.logger.info(f"{number}. {setup.name}: {setup.title}")
        args.logger.info(f"   {setup.description}")
        args.logger.info(f"   download {skill_mode_setup_service.format_size(whole_bytes)}, "
                         f"{skill_mode_setup_service.format_size(missing_bytes)} still to fetch here; {gpu_text}")


def _choose_setup(args: argparse.Namespace,
                  catalogue: SkillModeCatalogueSpec,
                  ask: Callable[[str], str]) -> SetupSpec:
    """Give me the setup named by `--setup` or, when it is left out, by the answer to the question; ValueError naming
    what is wrong with the answer."""

    answer = args.setup
    if answer is None:
        answer = ask("Which setup do you want (its number or its name)? ")
    answer = answer.strip()
    if answer.isdigit() and 1 <= int(answer) <= len(catalogue.setup_list):
        return catalogue.setup_list[int(answer) - 1]

    return skill_mode_setup_service.find_setup(catalogue=catalogue, name=answer)


def _render_choice(args: argparse.Namespace,
                   catalogue: SkillModeCatalogueSpec,
                   setup: SetupSpec,
                   missing_bytes: int,
                   free_bytes: int) -> None:
    """Print what the chosen setup downloads, what each model costs and asks of the machine, and a warning when the
    free disk is smaller than what is still to fetch."""

    args.logger.info(f"Setup {setup.name}")
    if setup.has_base_kit:
        args.logger.info(f"  base kit, {skill_mode_setup_service.format_size(catalogue.base_kit_size_bytes)}: "
                         f"{catalogue.base_kit_does}")
    for part in skill_mode_setup_service.list_setup_parts(catalogue=catalogue, setup=setup):
        args.logger.info(f"  {part.title}, {skill_mode_setup_service.format_size(part.size_bytes)}, "
                         f"{part.gpu_memory_gb:g} GB of graphics memory: {part.does}")
        for note in (part.speed_note, part.limit_note):
            if note:
                args.logger.info(f"    {note}")
    if setup.notes:
        args.logger.info(f"  {setup.notes}")
    if missing_bytes > free_bytes:
        args.logger.warning(f"  Only {skill_mode_setup_service.format_size(free_bytes)} is free and "
                            f"{skill_mode_setup_service.format_size(missing_bytes)} is still to fetch.")


def cmd_setup_skill_mode(args: argparse.Namespace,
                         handles: SetupFetchHandles = REAL_HANDLES,
                         ask: Callable[[str], str] = input) -> int:
    """Show the setups, take the one asked for, fetch what this machine lacks of it and print the settings it asks
    for. Exit 0 when done or when nothing was asked to be fetched, 1 when a download failed, 2 when no setup was named."""

    catalogue = skill_mode_setup_service.load_catalogue()
    free_bytes = skill_mode_setup_service.find_free_disk_bytes(folder=config.MODELS_DIR)

    # 1. the choices, with what each takes to download
    if args.setup is None or args.is_listing:
        _render_overview(args=args,
                         catalogue=catalogue,
                         handles=handles,
                         free_bytes=free_bytes)
    if args.is_listing:
        return 0

    # 2. the setup, and what it holds
    try:
        setup = _choose_setup(args=args, catalogue=catalogue, ask=ask)
    except (ValueError, EOFError) as unknown:
        args.logger.error(f"setup-skill-mode: {str(unknown) or 'no setup was named; give one with --setup NAME'}")

        return 2
    missing_bytes = skill_mode_setup_service.calculate_missing_size_bytes(catalogue=catalogue,
                                                                          setup=setup,
                                                                          handles=handles)
    _render_choice(args=args,
                   catalogue=catalogue,
                   setup=setup,
                   missing_bytes=missing_bytes,
                   free_bytes=free_bytes)

    # 3. the download, after the answer to the one question
    if missing_bytes and not args.is_confirmed:
        size_text = skill_mode_setup_service.format_size(missing_bytes)
        try:
            answer = ask(f"Download {size_text} now? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in YES_ANSWERS:
            args.logger.info("Nothing was downloaded.")

            return 0
    try:
        skill_mode_setup_service.fetch_setup(catalogue=catalogue,
                                             setup=setup,
                                             handles=handles,
                                             report=args.logger.info)
    except (urllib.error.URLError, OSError, RuntimeError) as failed:
        args.logger.error(f"setup-skill-mode failed: {failed}")

        return 1

    # 4. the settings the setup asks for
    settings_text = skill_mode_setup_service.render_narration_settings(setup=setup)
    if settings_text:
        args.logger.info("Add these lines to playbook.local.json (keys you already have there stay as they are):")
        args.logger.info(settings_text)
    args.logger.info(f"Setup {setup.name} is ready.")

    return 0
