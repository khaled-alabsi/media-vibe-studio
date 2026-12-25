"""`setup-skill-mode` lists the setups of skill mode with their measured download size and graphics memory, fetches the program's
own files, and prints the command that installs the chosen setup's models on the model server. No test here downloads anything:
the fetching functions are fakes that record what they were asked for."""

import argparse
import json
import logging
import tempfile
from pathlib import Path

from support import harness

import cli
import config
from cli import skill_mode_setup_command
from models.skill_mode_setup_spec import SetupFetchHandles
from services import asset_fetch_service
from services import image_model_catalogue_service
from services import skill_mode_setup_service

CATALOGUE = skill_mode_setup_service.load_catalogue()
EXPECTED_SETUP_BYTES = {                       # the sizes the documentation and the wizard print, read from Hugging Face
    "least": 424_519_599,
    "voice": 3_633_471_347,
    "voice-pictures": 9_109_397_609,
    "standard": 33_775_098_673,
    "small-nvidia": 30_065_839_916,
    "second-machine": 30_141_627_326,
}
EXPECTED_GPU_GB = {"least": 0.0, "voice": 3.5, "voice-pictures": 8.4, "standard": 8.4, "small-nvidia": 7.96,
                   "second-machine": 8.4}
EXPECTED_MODEL_NAMES = {                       # what each setup's command installs on the model server
    "least": "kokoro",
    "voice": "kokoro,chatterbox",
    "voice-pictures": "kokoro,chatterbox,klein",
    "standard": "kokoro,chatterbox,klein",
    "small-nvidia": "kokoro,chatterbox,sdxs",
    "second-machine": "klein",
}


class RecordingHandler(logging.Handler):
    """Keeps every line a command logs."""

    def __init__(self):
        super().__init__()
        self.line_list = []

    def emit(self, record):
        self.line_list.append(record.getMessage())


class FakeFetcher:
    """Stands in for the base kit's download: counts how often it was asked and writes nothing."""

    def __init__(self, is_base_kit_held=False, failure=None):
        self.is_base_kit_held = is_base_kit_held
        self.failure = failure
        self.base_kit_fetch_count = 0

    def fetch_base_kit(self, report):
        self.base_kit_fetch_count += 1
        if self.failure is not None:
            raise self.failure

        return 1

    def is_base_kit_on_disk(self):
        return self.is_base_kit_held

    def build_handles(self):
        return SetupFetchHandles(fetch_base_kit=self.fetch_base_kit, is_base_kit_on_disk=self.is_base_kit_on_disk)


class FakeAnswers:
    """Answers the wizard's questions in order and remembers each question."""

    def __init__(self, answer_list):
        self.answer_list = list(answer_list)
        self.question_list = []

    def ask(self, question):
        self.question_list.append(question)
        if not self.answer_list:
            raise EOFError

        return self.answer_list.pop(0)


def _run_wizard(setup, is_listing, is_confirmed, fetcher, answers):
    handler = RecordingHandler()
    logger = logging.getLogger(f"skill-mode-setup-test-{id(handler)}")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    args = argparse.Namespace(logger=logger, setup=setup, is_listing=is_listing, is_confirmed=is_confirmed)
    code = skill_mode_setup_command.cmd_setup_skill_mode(args, handles=fetcher.build_handles(), ask=answers.ask)
    logger.removeHandler(handler)

    return code, handler.line_list


def test_every_setup_has_its_measured_download_size_its_graphics_memory_and_its_install_command():
    harness.check("the wizard offers the six setups in order",
                  [setup.name for setup in CATALOGUE.setup_list] == list(EXPECTED_SETUP_BYTES),
                  str([setup.name for setup in CATALOGUE.setup_list]))
    for setup in CATALOGUE.setup_list:
        size = skill_mode_setup_service.calculate_download_size_bytes(catalogue=CATALOGUE, setup=setup)
        harness.check(f"{setup.name} downloads {EXPECTED_SETUP_BYTES[setup.name]} bytes", size == EXPECTED_SETUP_BYTES[setup.name],
                      str(size))
        gpu = skill_mode_setup_service.calculate_needed_gpu_memory_gb(catalogue=CATALOGUE, setup=setup)
        harness.check(f"{setup.name} needs {EXPECTED_GPU_GB[setup.name]} GB of graphics memory",
                      gpu == EXPECTED_GPU_GB[setup.name], str(gpu))
        command = skill_mode_setup_service.render_install_command(catalogue=CATALOGUE, setup=setup)
        harness.check(f"{setup.name} installs {EXPECTED_MODEL_NAMES[setup.name]} on the model server",
                      command == f"mvs-sp setup-model-server --models {EXPECTED_MODEL_NAMES[setup.name]}", command)
    harness.check("the standard setup is written 33.78 GB",
                  skill_mode_setup_service.format_size(EXPECTED_SETUP_BYTES["standard"]) == "33.78 GB")
    lip_sync = CATALOGUE.part_dict["lip-sync"]
    harness.check("AnyTalker's three repositories add up to 24.67 GB",
                  lip_sync.size_bytes == 24_665_701_064
                  and [download.repository for download in lip_sync.download_list]
                  == ["zzz66/AnyTalker-1.3B", "facebook/wav2vec2-base-960h", "alibaba-pai/Wan2.1-Fun-V1.1-1.3B-InP"])
    harness.check("AnyTalker's part tells the time it costs", "3 hours" in lip_sync.speed_note
                  and "4 days" in lip_sync.speed_note)


def test_a_picture_part_downloads_from_the_repository_its_image_model_lists():
    image_spec_dict = {spec.name: spec for spec in image_model_catalogue_service.load_catalogue()}
    for part_name, image_name in (("picture", "klein"), ("picture-small", "sdxs")):
        download = CATALOGUE.part_dict[part_name].download_list[0]
        harness.check(f"{part_name} names {image_name}'s repository from image-models.json",
                      download.repository == image_spec_dict[image_name].repository, download.repository)


def test_a_setup_naming_something_the_file_lacks_is_refused_by_name():
    entry = json.loads(skill_mode_setup_service.CATALOGUE_FILE.read_text(encoding="utf-8"))
    entry["setups"][0]["parts"] = ["a-model-nobody-lists"]
    path = Path(tempfile.mkdtemp()) / "skill-mode-setups.json"
    path.write_text(json.dumps(entry), encoding="utf-8")
    try:
        skill_mode_setup_service.load_catalogue(path=path)
        harness.check("a setup with an unknown part is refused", False)
    except ValueError as refused:
        harness.check("a setup with an unknown part is refused naming the setup and the part",
                      "least" in str(refused) and "a-model-nobody-lists" in str(refused), str(refused))
    try:
        skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name="huge")
        harness.check("an unknown setup is refused", False)
    except ValueError as refused:
        harness.check("an unknown setup is refused with the setups there are", "standard" in str(refused), str(refused))


def test_the_settings_a_voice_setup_asks_for_make_chatterbox_speak_every_language():
    folder = Path(tempfile.mkdtemp())
    for setup_name in ("voice", "voice-pictures", "standard", "small-nvidia"):
        setup = skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name=setup_name)
        local = folder / f"{setup_name}.json"
        local.write_text(skill_mode_setup_service.render_narration_settings(setup=setup), encoding="utf-8")
        settings = config.Settings(**config.read_settings_files(config.DEFAULT_CONFIG_FILE, local))
        for language in ("en", "de", "tr"):
            harness.check(f"{setup_name}: {language} is spoken by chatterbox",
                          settings.narration.engines[language] == "chatterbox", str(settings.narration.engines))
            harness.check(f"{setup_name}: {language} has a narrator voice, a term voice and a female and a male character "
                          f"voice",
                          bool(settings.narration.voices[language]) and bool(settings.narration.term_voices[language])
                          and bool(settings.narration.character_voices[language]["female"])
                          and bool(settings.narration.character_voices[language]["male"]))
    least = skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name="least")
    local = folder / "least.json"
    local.write_text(skill_mode_setup_service.render_narration_settings(setup=least), encoding="utf-8")
    settings = config.Settings(**config.read_settings_files(config.DEFAULT_CONFIG_FILE, local))
    harness.check("the least setup speaks English with Kokoro, which its command installs",
                  settings.narration.engines["en"] == "kokoro" and settings.narration.voices["en"] == "af_heart")
    second = skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name="second-machine")
    harness.check("the second machine asks for no narration settings",
                  skill_mode_setup_service.render_narration_settings(setup=second) == "")


def test_the_base_kit_holds_the_programs_own_files_and_no_voice():
    folder_set = {asset.target.split("/")[0] for asset in asset_fetch_service.ASSET_FILES}
    harness.check("the fonts, the rivers, the cut-out model and three looks' surfaces are in it, and no voice", folder_set == {"fonts", "geo", "cutout", "highway", "poker", "windows"},
                  str(folder_set))


def test_the_wizard_lists_the_setups_and_fetches_nothing():
    fetcher, answers = FakeFetcher(), FakeAnswers([])
    code, line_list = _run_wizard(setup=None, is_listing=True, is_confirmed=False, fetcher=fetcher, answers=answers)
    text = "\n".join(line_list)
    harness.check("--list exits 0", code == 0)
    harness.check("it names every setup with its size", all(name in text for name in EXPECTED_SETUP_BYTES)
                  and "33.78 GB" in text and "0.42 GB" in text, text[:400])
    harness.check("it asked nothing and downloaded nothing", answers.question_list == [] and fetcher.base_kit_fetch_count == 0)


def test_the_wizard_asks_which_setup_fetches_the_base_kit_and_prints_how_the_models_are_installed():
    fetcher, answers = FakeFetcher(), FakeAnswers(["4", "y"])
    code, line_list = _run_wizard(setup=None, is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
    text = "\n".join(line_list)
    harness.check("choosing 4 (standard) and answering y exits 0", code == 0, text[-300:])
    harness.check("the wizard asked which setup, then whether to download the base kit's 0.30 GB",
                  len(answers.question_list) == 2 and "Which setup" in answers.question_list[0]
                  and "0.30 GB" in answers.question_list[1], str(answers.question_list))
    harness.check("the base kit was fetched once", fetcher.base_kit_fetch_count == 1, str(fetcher.base_kit_fetch_count))
    harness.check("it prints the command for the model server and where that program is",
                  "  mvs-sp setup-model-server --models kokoro,chatterbox,klein" in line_list
                  and "https://github.com/khaled-alabsi/mvs-sp" in text, text[-900:])
    harness.check("it says AnyTalker is downloaded by hand, from its three repositories",
                  any("by hand" in line and "zzz66/AnyTalker-1.3B" in line and "Wan2.1-Fun" in line for line in line_list), text[-900:])
    harness.check("it prints the lines to add to playbook.local.json and the time AnyTalker takes",
                  '"de": "chatterbox"' in text and "3 hours" in text)


def test_the_wizard_downloads_nothing_unless_the_answer_is_yes():
    for answer_list in (["n"], []):                         # no, and nobody at the terminal
        fetcher, answers = FakeFetcher(), FakeAnswers(answer_list)
        code, line_list = _run_wizard(setup="standard", is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
        harness.check(f"the answers {answer_list} download nothing and exit 0",
                      code == 0 and fetcher.base_kit_fetch_count == 0 and "Nothing was downloaded." in line_list, str(line_list[-2:]))


def test_with_the_base_kit_on_disk_or_none_in_the_setup_the_wizard_asks_nothing_and_prints_the_command():
    for setup_name, is_held in (("standard", True), ("second-machine", False)):
        fetcher, answers = FakeFetcher(is_base_kit_held=is_held), FakeAnswers([])
        code, line_list = _run_wizard(setup=setup_name, is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
        harness.check(f"{setup_name}: nothing is fetched or asked, and the install command is printed",
                      code == 0 and fetcher.base_kit_fetch_count == 0 and answers.question_list == []
                      and f"  mvs-sp setup-model-server --models {EXPECTED_MODEL_NAMES[setup_name]}" in line_list, str(line_list[-4:]))


def test_a_download_that_fails_exits_1_with_its_reason():
    fetcher = FakeFetcher(failure=RuntimeError("fonts/Inter-Bold.ttf does not match its SHA-256"))
    code, line_list = _run_wizard(setup="voice", is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
    harness.check("it exits 1 and says why", code == 1 and "does not match its SHA-256" in line_list[-1], str(line_list[-1:]))


def test_the_wizard_names_the_setup_by_number_or_name_and_refuses_an_unknown_one():
    for choice in ("2", "voice"):
        fetcher = FakeFetcher()
        code, line_list = _run_wizard(setup=choice, is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
        harness.check(f"`{choice}` is the voice setup: the base kit is fetched and its command printed",
                      code == 0 and fetcher.base_kit_fetch_count == 1
                      and "  mvs-sp setup-model-server --models kokoro,chatterbox" in line_list, str(line_list[-3:]))
    fetcher = FakeFetcher()
    code, line_list = _run_wizard(setup="huge", is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
    harness.check("an unknown name exits 2, names the setups and fetches nothing",
                  code == 2 and fetcher.base_kit_fetch_count == 0 and "standard" in line_list[-1], str(line_list[-1:]))
    code, line_list = _run_wizard(setup=None, is_listing=False, is_confirmed=False, fetcher=FakeFetcher(), answers=FakeAnswers([]))
    harness.check("no setup named and nobody to ask exits 2 and says to give --setup", code == 2 and "--setup" in line_list[-1],
                  str(line_list[-1:]))


def test_the_command_is_on_the_command_line():
    parsed = cli.build_parser().parse_args(["setup-skill-mode", "--setup", "standard", "--yes"])
    harness.check("setup-skill-mode is dispatched to the wizard",
                  cli.HANDLERS["setup-skill-mode"] is skill_mode_setup_command.cmd_setup_skill_mode
                  and parsed.setup == "standard" and parsed.is_confirmed and not parsed.is_listing)
