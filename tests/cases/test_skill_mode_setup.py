"""`setup-skill-mode` lists the setups of skill mode with their measured download size, graphics memory and the free disk,
and fetches the one chosen. No test here downloads anything: the fetching functions are fakes that record what they were
asked for."""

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
    "least": 209_535_483,
    "voice": 3_418_487_231,
    "voice-pictures": 8_894_413_493,
    "standard": 33_560_114_557,
    "small-nvidia": 29_850_855_800,
    "second-machine": 30_141_627_326,
}
EXPECTED_GPU_GB = {"least": 0.0, "voice": 3.5, "voice-pictures": 8.4, "standard": 8.4, "small-nvidia": 7.96,
                   "second-machine": 8.4}


class RecordingHandler(logging.Handler):
    """Keeps every line a command logs."""

    def __init__(self):
        super().__init__()
        self.line_list = []

    def emit(self, record):
        self.line_list.append(record.getMessage())


class FakeFetcher:
    """Stands in for the downloads: records what was asked and writes nothing."""

    def __init__(self, held_repository_list=(), is_base_kit_held=False):
        self.held_repository_list = list(held_repository_list)
        self.is_base_kit_held = is_base_kit_held
        self.downloaded_repository_list = []
        self.base_kit_fetch_count = 0

    def download_files(self, repository, file_patterns):
        self.downloaded_repository_list.append(repository)

        return f"fake-folder/{repository}"

    def is_on_disk(self, repository, file_patterns):
        return repository in self.held_repository_list

    def fetch_base_kit(self, report):
        self.base_kit_fetch_count += 1

        return 1

    def is_base_kit_on_disk(self):
        return self.is_base_kit_held

    def build_handles(self):
        return SetupFetchHandles(download_files=self.download_files,
                                 is_on_disk=self.is_on_disk,
                                 fetch_base_kit=self.fetch_base_kit,
                                 is_base_kit_on_disk=self.is_base_kit_on_disk)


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


def _list_repositories(setup_name):
    setup = skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name=setup_name)
    part_list = skill_mode_setup_service.list_setup_parts(catalogue=CATALOGUE, setup=setup)

    return [download.repository for part in part_list for download in part.download_list]


def test_every_setup_has_its_measured_download_size_and_graphics_memory():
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
    harness.check("the three standard models add up to 33.35 GB with the base kit's 0.21 GB making 33.56 GB",
                  skill_mode_setup_service.format_size(33_350_579_074) == "33.35 GB"
                  and skill_mode_setup_service.format_size(EXPECTED_SETUP_BYTES["standard"]) == "33.56 GB")
    lip_sync = CATALOGUE.part_dict["lip-sync"]
    harness.check("AnyTalker's three repositories add up to 24.67 GB",
                  lip_sync.size_bytes == 24_665_701_064
                  and [download.repository for download in lip_sync.download_list]
                  == ["zzz66/AnyTalker-1.3B", "facebook/wav2vec2-base-960h", "alibaba-pai/Wan2.1-Fun-V1.1-1.3B-InP"])
    harness.check("AnyTalker's part tells the time it costs", "3 hours" in lip_sync.speed_note
                  and "4 days" in lip_sync.speed_note)


def test_a_picture_part_downloads_what_its_image_model_lists():
    image_spec_dict = {spec.name: spec for spec in image_model_catalogue_service.load_catalogue()}
    for part_name, image_name in (("picture", "klein"), ("picture-small", "sdxs")):
        download = CATALOGUE.part_dict[part_name].download_list[0]
        harness.check(f"{part_name} fetches {image_name}'s repository and files from image-models.json",
                      download.repository == image_spec_dict[image_name].repository
                      and download.file_patterns == image_spec_dict[image_name].file_patterns)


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
    harness.check("the least setup speaks English with Kokoro, which its base kit holds",
                  settings.narration.engines["en"] == "kokoro" and settings.narration.voices["en"] == "af_heart")
    second = skill_mode_setup_service.find_setup(catalogue=CATALOGUE, name="second-machine")
    harness.check("the second machine asks for no narration settings",
                  skill_mode_setup_service.render_narration_settings(setup=second) == "")


def test_the_base_kit_is_every_downloaded_file_but_the_german_and_turkish_voices():
    kept = [asset.target for asset in asset_fetch_service.ASSET_FILES
            if asset.target.startswith(asset_fetch_service.BASE_KIT_TARGET_PREFIXES)]
    left = [asset.target for asset in asset_fetch_service.ASSET_FILES if asset.target not in kept]
    harness.check("only Piper's German and Turkish voices stay out of the base kit",
                  left and all(target.startswith("piper/") for target in left), str(left))
    harness.check("Kokoro, the fonts, the rivers and the cut-out model are in it",
                  {target.split("/")[0] for target in kept} == {"kokoro", "fonts", "geo", "cutout"}, str(kept))


def test_the_wizard_lists_the_setups_and_fetches_nothing():
    fetcher, answers = FakeFetcher(), FakeAnswers([])
    code, line_list = _run_wizard(setup=None, is_listing=True, is_confirmed=False, fetcher=fetcher, answers=answers)
    text = "\n".join(line_list)
    harness.check("--list exits 0", code == 0)
    harness.check("it names every setup with its size", all(name in text for name in EXPECTED_SETUP_BYTES)
                  and "33.56 GB" in text and "0.21 GB" in text, text[:400])
    harness.check("it shows the free disk", "Free disk where the models go" in text)
    harness.check("it asked nothing and downloaded nothing",
                  answers.question_list == [] and fetcher.downloaded_repository_list == []
                  and fetcher.base_kit_fetch_count == 0)


def test_the_wizard_asks_which_setup_then_whether_to_download_and_fetches_the_three_models():
    fetcher, answers = FakeFetcher(), FakeAnswers(["4", "y"])
    code, line_list = _run_wizard(setup=None, is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
    text = "\n".join(line_list)
    harness.check("choosing 4 (standard) and answering y exits 0", code == 0, text[-300:])
    harness.check("the wizard asked which setup, then whether to download 33.56 GB",
                  len(answers.question_list) == 2 and "Which setup" in answers.question_list[0]
                  and "33.56 GB" in answers.question_list[1], str(answers.question_list))
    harness.check("the base kit and the voice, picture and AnyTalker repositories were fetched, each once",
                  fetcher.base_kit_fetch_count == 1
                  and fetcher.downloaded_repository_list == _list_repositories("standard"),
                  str(fetcher.downloaded_repository_list))
    harness.check("it prints the lines to add to playbook.local.json and the time AnyTalker takes",
                  '"de": "chatterbox"' in text and "3 hours" in text and "Setup standard is ready." in text)


def test_the_wizard_downloads_nothing_unless_the_answer_is_yes():
    fetcher, answers = FakeFetcher(), FakeAnswers(["n"])
    code, line_list = _run_wizard(setup="standard", is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
    harness.check("an answer of n downloads nothing and exits 0",
                  code == 0 and fetcher.downloaded_repository_list == [] and fetcher.base_kit_fetch_count == 0
                  and "Nothing was downloaded." in line_list, str(line_list[-2:]))
    fetcher, answers = FakeFetcher(), FakeAnswers([])
    code, _ = _run_wizard(setup="standard", is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
    harness.check("no answer at all (no terminal) downloads nothing either",
                  code == 0 and fetcher.downloaded_repository_list == [])


def test_the_wizard_skips_what_the_machine_already_holds():
    held = _list_repositories("standard")
    fetcher, answers = FakeFetcher(held_repository_list=held, is_base_kit_held=True), FakeAnswers([])
    code, line_list = _run_wizard(setup="standard", is_listing=False, is_confirmed=False, fetcher=fetcher, answers=answers)
    harness.check("with everything on disk it fetches nothing, asks nothing and exits 0",
                  code == 0 and fetcher.downloaded_repository_list == [] and fetcher.base_kit_fetch_count == 0
                  and answers.question_list == [], str(answers.question_list))
    only_voice_missing = [repository for repository in held if repository != "ResembleAI/chatterbox"]
    fetcher = FakeFetcher(held_repository_list=only_voice_missing, is_base_kit_held=True)
    _run_wizard(setup="standard", is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
    harness.check("with the voice missing only the voice is fetched", fetcher.downloaded_repository_list == ["ResembleAI/chatterbox"],
                  str(fetcher.downloaded_repository_list))


def test_the_wizard_names_the_setup_by_number_or_name_and_refuses_an_unknown_one():
    for choice in ("2", "voice"):
        fetcher = FakeFetcher()
        code, _ = _run_wizard(setup=choice, is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
        harness.check(f"`{choice}` is the voice setup: its repository and the base kit are fetched",
                      code == 0 and fetcher.downloaded_repository_list == ["ResembleAI/chatterbox"]
                      and fetcher.base_kit_fetch_count == 1, str(fetcher.downloaded_repository_list))
    fetcher = FakeFetcher()
    code, line_list = _run_wizard(setup="huge", is_listing=False, is_confirmed=True, fetcher=fetcher, answers=FakeAnswers([]))
    harness.check("an unknown name exits 2, names the setups and fetches nothing",
                  code == 2 and fetcher.downloaded_repository_list == [] and "standard" in line_list[-1], str(line_list[-1:]))
    code, line_list = _run_wizard(setup=None, is_listing=False, is_confirmed=False, fetcher=FakeFetcher(), answers=FakeAnswers([]))
    harness.check("no setup named and nobody to ask exits 2 and says to give --setup", code == 2 and "--setup" in line_list[-1],
                  str(line_list[-1:]))


def test_the_wizard_warns_when_the_free_disk_is_smaller_than_the_download_and_still_asks():
    real_find_free_disk_bytes = skill_mode_setup_service.find_free_disk_bytes
    skill_mode_setup_service.find_free_disk_bytes = lambda folder: 1_000_000_000
    try:
        answers = FakeAnswers(["n"])
        code, line_list = _run_wizard(setup="standard", is_listing=False, is_confirmed=False, fetcher=FakeFetcher(),
                                      answers=answers)
    finally:
        skill_mode_setup_service.find_free_disk_bytes = real_find_free_disk_bytes
    text = "\n".join(line_list)
    harness.check("one line says 1.00 GB is free and 33.56 GB is to fetch, and the question is still asked",
                  "Only 1.00 GB is free and 33.56 GB is still to fetch." in text and len(answers.question_list) == 1, text[-300:])


def test_the_command_is_on_the_command_line():
    parsed = cli.build_parser().parse_args(["setup-skill-mode", "--setup", "standard", "--yes"])
    harness.check("setup-skill-mode is dispatched to the wizard",
                  cli.HANDLERS["setup-skill-mode"] is skill_mode_setup_command.cmd_setup_skill_mode
                  and parsed.setup == "standard" and parsed.is_confirmed and not parsed.is_listing)
