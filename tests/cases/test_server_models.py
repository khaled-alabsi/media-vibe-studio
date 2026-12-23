"""The models `mvs serve-models` can install: which ones a system can run, which ones this machine lacks, how large each
download is, and the warning the server prints at its start for a missing one. No test here reaches Hugging Face or
loads a model: the disk check, the installed pictures and the repository's file list are stand-ins."""

from __future__ import annotations

import io
import tempfile
import types
from pathlib import Path

import huggingface_hub
from PIL import Image
import httpx2

from support import harness

import config
from cli import serve_models_command
from models.host_device import HostDeviceSpec
from models.server_model_errors import ModelInstallFailedError
from models.server_model_errors import SvgNotMadeError
from models.server_model_spec import ServerModelSpec
from services import asset_fetch_service
from services import background_removal_service
from services import image_generation_service
from services import music_generation_service
from services import photo_upscale_service
from services import pointing_service
from services import server_model_service
from services import stock_voice_service
from services import svg_drawing_service
from services import velvet_speech_service
from services import vidu_avatar_service

MFLUX_NAME_LIST = [spec.name for spec in image_generation_service.MODEL_LIST if spec.runner == "mflux"]
IMAGE_NAME_LIST = [spec.name for spec in image_generation_service.MODEL_LIST]
MUSIC_NAME_LIST = [spec.name for spec in music_generation_service.MUSIC_MODEL_LIST]
PRESENTER_NAME_LIST = [vidu_avatar_service.VIDU_AVATAR_MODEL.name]      # the presenter the setup installs; FlashHead is set up by hand
# what follows the music models in the setup's list: the presenter, the two video models and the voice split
TAIL_NAME_LIST = [*PRESENTER_NAME_LIST, "wan2.1-vace-1.3b", "wan2.1-t2v-1.3b", "htdemucs"]


class _StandInHfApi:
    """Stands in for `huggingface_hub.HfApi`: answers a repository's file list, or fails as an offline machine does."""

    def __init__(self,
                 sibling_list: list | None = None,
                 failure: Exception | None = None) -> None:
        self.sibling_list = sibling_list or []
        self.failure = failure

    def __call__(self):
        return self

    def model_info(self, repository, files_metadata):
        if self.failure is not None:
            raise self.failure

        return types.SimpleNamespace(siblings=self.sibling_list)


def _fail_to_connect(repository: str,
                     file_patterns: tuple[str, ...]) -> str:
    raise httpx2.ConnectError("no route to host")


def _find_size_with(stand_in: _StandInHfApi) -> int | None:
    real_api = huggingface_hub.HfApi
    huggingface_hub.HfApi = stand_in
    try:
        return server_model_service.find_download_size_bytes(model=background_removal_service.BEN3_MODEL)
    finally:
        huggingface_hub.HfApi = real_api


def test_the_server_offers_every_image_model_and_ben3_and_mflux_models_and_molmo3_only_on_macos():
    mac_name_list = [model.name for model in server_model_service.list_server_models(platform_name="darwin")]
    linux_name_list = [model.name for model in server_model_service.list_server_models(platform_name="linux")]
    harness.check("on macOS it offers every image model of the program, BEN3, the photo enlarger, Molmo 3, Unlimited SVG, "
                  "VelvetVoice, the six music models, Vidu S3 Avatar, the two video models and Demucs",
                  mac_name_list == [*IMAGE_NAME_LIST, "ben3", "4x-nomos8k-dat", "molmo3", "unlimited-svg", "velvetvoice", *MUSIC_NAME_LIST, *TAIL_NAME_LIST],
                  str(mac_name_list))
    harness.check("there is an mflux model to leave out", MFLUX_NAME_LIST != [], str(MFLUX_NAME_LIST))
    harness.check("on Linux it leaves out the mflux models, Molmo 3 and Unlimited SVG, which run on Apple's MLX only, and "
                  "keeps the photo enlarger, VelvetVoice and the music models, which are listed on every machine",
                  linux_name_list == [name for name in [*IMAGE_NAME_LIST, "ben3", "4x-nomos8k-dat", "velvetvoice", *MUSIC_NAME_LIST, *TAIL_NAME_LIST]
                                      if name not in MFLUX_NAME_LIST],
                  str(linux_name_list))
    does_list = [model.does for model in server_model_service.list_server_models(platform_name="darwin")]
    harness.check("each model says in one line what it does", all(does_list), str(does_list))


def test_a_model_counts_as_missing_only_when_this_machine_does_not_hold_it():
    model_list = server_model_service.list_server_models(platform_name="darwin")
    all_missing = server_model_service.list_missing_models(model_list=model_list,
                                                           is_model_on_disk=lambda model: False,
                                                           list_installed_image_names=lambda: frozenset())
    harness.check("on an empty machine every model is missing", [model.name for model in all_missing]
                  == [model.name for model in model_list], str([model.name for model in all_missing]))
    some_held = server_model_service.list_missing_models(model_list=model_list,
                                                         is_model_on_disk=lambda model: model.name == "ben3",
                                                         list_installed_image_names=lambda: frozenset({"klein"}))
    harness.check("an image model the picture side holds and BEN3 on disk are not missing",
                  [model.name for model in some_held]
                  == [*[name for name in IMAGE_NAME_LIST if name != "klein"], "4x-nomos8k-dat", "molmo3", "unlimited-svg", "velvetvoice",
                      *MUSIC_NAME_LIST, *TAIL_NAME_LIST],
                  str([model.name for model in some_held]))
    asked_name_list = []
    server_model_service.list_missing_models(model_list=model_list,
                                             is_model_on_disk=lambda model: asked_name_list.append(model.name) or True,
                                             list_installed_image_names=lambda: frozenset())
    harness.check("an image model is never looked for on disk by its files: an mflux one also needs its command",
                  asked_name_list == ["ben3", "4x-nomos8k-dat", "molmo3", "unlimited-svg", "velvetvoice", *MUSIC_NAME_LIST, *TAIL_NAME_LIST],
                  str(asked_name_list))


def test_a_model_whose_package_is_not_installed_counts_as_missing_defect():
    # Defect: `mvs setup-model-server` said "Installed: 4x-nomos8k-dat", and the first photo then failed: "No module named
    # 'spandrel'". The files were on disk and the package that loads them was not installed.
    # Fix: a model names the packages it loads with, and one of them missing makes the model missing.
    model_list = [background_removal_service.BEN3_MODEL, photo_upscale_service.NOMOS_MODEL]
    without_spandrel = server_model_service.list_missing_models(model_list=model_list,
                                                                is_model_on_disk=lambda model: True,
                                                                list_installed_image_names=lambda: frozenset(),
                                                                is_package_installed=lambda name: name != "spandrel")
    harness.check("the photo enlarger is missing while spandrel is not installed, and BEN3 is not",
                  [model.name for model in without_spandrel] == ["4x-nomos8k-dat"],
                  str([model.name for model in without_spandrel]))
    with_spandrel = server_model_service.list_missing_models(model_list=model_list,
                                                             is_model_on_disk=lambda model: True,
                                                             list_installed_image_names=lambda: frozenset(),
                                                             is_package_installed=lambda name: True)
    harness.check("with its files and its package it is not missing", with_spandrel == [], str(with_spandrel))


def test_the_download_size_is_the_sum_of_the_files_the_model_loads_and_unknown_when_offline():
    sibling_list = [types.SimpleNamespace(rfilename="ben3.py", size=12_000),
                    types.SimpleNamespace(rfilename="ben3.pth", size=486_000_000),
                    types.SimpleNamespace(rfilename="README.md", size=9_999),
                    types.SimpleNamespace(rfilename="examples/hair.png", size=5_000_000)]
    size = _find_size_with(stand_in=_StandInHfApi(sibling_list=sibling_list))
    harness.check("only the files the model loads are counted", size == 486_012_000, str(size))
    offline = _find_size_with(stand_in=_StandInHfApi(failure=httpx2.ConnectError("no route to host")))
    harness.check("with no connection the size is unknown, and the setup goes on", offline is None, str(offline))
    refusal_response = httpx2.Response(status_code=401, request=httpx2.Request(method="GET", url="https://huggingface.co"))
    refusal = huggingface_hub.errors.HfHubHTTPError("401 refused", response=refusal_response)
    refused = _find_size_with(stand_in=_StandInHfApi(failure=refusal))
    harness.check("a repository that refuses gives an unknown size too", refused is None, str(refused))


def test_a_download_that_cannot_connect_is_a_failed_install_naming_the_model():
    real_fetch = asset_fetch_service.fetch_model
    asset_fetch_service.fetch_model = _fail_to_connect
    try:
        server_model_service.install_model(model=background_removal_service.BEN3_MODEL)
        failure = None
    except ModelInstallFailedError as raised:
        failure = raised
    finally:
        asset_fetch_service.fetch_model = real_fetch
    harness.check("the failure names the model and the cause",
                  str(failure) == "ben3 was not installed: no route to host", str(failure))


def test_velvetvoice_setup_fetches_the_helper_models_a_described_voice_loads_defect():
    # Defect: a voice made from a description downloaded three helper models at its first request, and failed on WavLM.
    # Fix: `mvs setup-model-server` fetches them with VelvetVoice, and VelvetVoice counts as missing without them.
    real_fetch_model, real_fetch_file = asset_fetch_service.fetch_model, asset_fetch_service.fetch_file
    fetched_repository_list, fetched_file_list = [], []
    asset_fetch_service.fetch_model = lambda repository, file_patterns: fetched_repository_list.append(repository)
    asset_fetch_service.fetch_file = lambda address, path: fetched_file_list.append((address, path))
    real_models_dir = config.MODELS_DIR
    try:
        with tempfile.TemporaryDirectory() as empty_folder:
            config.MODELS_DIR = Path(empty_folder)
            server_model_service.install_model(model=velvet_speech_service.VELVETVOICE_MODEL)
            expected_path = Path(empty_folder) / "torch" / "checkpoints" / "wavlm_base_plus.pth"
    finally:
        asset_fetch_service.fetch_model, asset_fetch_service.fetch_file = real_fetch_model, real_fetch_file
        config.MODELS_DIR = real_models_dir
    harness.check("VelvetVoice, the sentence reader and the sound coder come from Hugging Face",
                  fetched_repository_list == ["YatharthS/VelvetVoice", "ibm-granite/granite-embedding-small-english-r2",
                                              "Aratako/MioCodec-25Hz-24kHz"], str(fetched_repository_list))
    harness.check("WavLM comes from PyTorch's address into the models folder, where the voice maker looks for it",
                  fetched_file_list == [("https://download.pytorch.org/torchaudio/models/wavlm_base_plus.pth",
                                         expected_path)], str(fetched_file_list))

    real_is_on_disk = asset_fetch_service.is_model_on_disk
    asset_fetch_service.is_model_on_disk = lambda repository, file_patterns: True
    try:
        with tempfile.TemporaryDirectory() as empty_folder:
            config.MODELS_DIR = Path(empty_folder)
            is_held_without_wavlm = server_model_service._is_model_on_disk(model=velvet_speech_service.VELVETVOICE_MODEL)
            wavlm_path = Path(empty_folder) / "torch" / "checkpoints" / "wavlm_base_plus.pth"
            wavlm_path.parent.mkdir(parents=True)
            wavlm_path.write_bytes(b"weights")
            is_held_with_wavlm = server_model_service._is_model_on_disk(model=velvet_speech_service.VELVETVOICE_MODEL)
    finally:
        asset_fetch_service.is_model_on_disk, config.MODELS_DIR = real_is_on_disk, real_models_dir
    harness.check("without WavLM in the models folder VelvetVoice is missing", is_held_without_wavlm is False,
                  str(is_held_without_wavlm))
    harness.check("with every file there it is installed", is_held_with_wavlm is True, str(is_held_with_wavlm))


def test_the_download_size_counts_the_helper_models_too():
    sibling_list = [types.SimpleNamespace(rfilename="tts_backbone/velvet_small.pt", size=600),
                    types.SimpleNamespace(rfilename="model.safetensors", size=50),
                    types.SimpleNamespace(rfilename="config.yaml", size=4)]
    real_api, real_find_size = huggingface_hub.HfApi, asset_fetch_service.find_file_size_bytes
    huggingface_hub.HfApi = _StandInHfApi(sibling_list=sibling_list)
    asset_fetch_service.find_file_size_bytes = lambda address: 7000
    try:
        size = server_model_service.find_download_size_bytes(model=velvet_speech_service.VELVETVOICE_MODEL)
        asset_fetch_service.find_file_size_bytes = lambda address: None
        unknown = server_model_service.find_download_size_bytes(model=velvet_speech_service.VELVETVOICE_MODEL)
    finally:
        huggingface_hub.HfApi, asset_fetch_service.find_file_size_bytes = real_api, real_find_size
    # each of the three repositories answers the same stand-in list: VelvetVoice counts its bundle (600), the sentence
    # reader its weights (50), the sound coder its weights and settings (54), and WavLM's file is 7000
    harness.check("the size adds VelvetVoice, its helper repositories and WavLM", size == 600 + 50 + 54 + 7000, str(size))
    harness.check("a helper file whose size cannot be read makes the whole size unknown", unknown is None, str(unknown))


def test_the_server_warns_at_its_start_for_each_missing_model_and_does_not_list_it():
    warning = serve_models_command.build_missing_model_warning(model=background_removal_service.BEN3_MODEL)
    harness.check("the warning names the model, its kind, the HTTP 503 and the setup command",
                  warning == "warning: the background-removal model 'ben3' is not installed on this machine; its "
                             "requests answer HTTP 503 until `mvs setup-model-server` installs it", warning)
    missing_model_list = [background_removal_service.BEN3_MODEL,
                          ServerModelSpec(kind="image", name="klein", repository="r", file_patterns=("*",), does="d")]
    handles = serve_models_command.build_host_handles(device=HostDeviceSpec("cpu", "cpu"),
                                                      missing_model_list=missing_model_list)
    harness.check("the missing models are handed to the server by name",
                  handles.missing_model_name_list == ["ben3", "klein"], str(handles.missing_model_name_list))
    harness.check("a missing image model is not among the pictures it serves", "klein" not in handles.picture_model_name_list,
                  str(handles.picture_model_name_list))
    harness.check("the background removal route is still there, to answer that BEN3 is missing",
                  handles.remove_background is not None, str(handles.remove_background))


def test_bytes_that_are_no_picture_are_refused_before_ben3_is_loaded():
    try:
        background_removal_service.remove_background(picture_bytes=b"plain text, no picture", device="cpu")
        refusal = None
    except ValueError as raised:
        refusal = raised
    harness.check("the refusal says the file is not a picture", refusal is not None and "not a picture" in str(refusal),
                  str(refusal))
    harness.check("no model was loaded for it", background_removal_service._loaded == {},
                  str(background_removal_service._loaded))


def test_bytes_that_are_no_picture_are_refused_before_the_photo_enlarger_is_loaded():
    try:
        photo_upscale_service.upscale(picture_bytes=b"plain text, no picture", device="cpu")
        refusal = None
    except ValueError as raised:
        refusal = raised
    harness.check("the refusal says the file is not a picture", refusal is not None and "not a picture" in str(refusal),
                  str(refusal))
    harness.check("no model was loaded for it", photo_upscale_service._loaded == {}, str(photo_upscale_service._loaded))


def test_bytes_that_are_no_picture_are_refused_before_molmo3_is_loaded():
    try:
        pointing_service.find_points(picture_bytes=b"plain text, no picture", prompt="Point to the dot.")
        refusal = None
    except ValueError as raised:
        refusal = raised
    harness.check("the refusal says the file is not a picture", refusal is not None and "not a picture" in str(refusal),
                  str(refusal))
    harness.check("no model was loaded for it", pointing_service._loaded == {}, str(pointing_service._loaded))


def test_bytes_that_are_no_picture_are_refused_before_unlimited_svg_runs():
    run_list = []
    real_run = svg_drawing_service._run_drawing_script
    svg_drawing_service._run_drawing_script = lambda picture_path, svg_path: run_list.append(picture_path)
    try:
        svg_drawing_service.draw_svg(picture_bytes=b"plain text, no picture")
        refusal = None
    except ValueError as raised:
        refusal = raised
    finally:
        svg_drawing_service._run_drawing_script = real_run
    harness.check("the refusal says the file is not a picture", refusal is not None and "not a picture" in str(refusal),
                  str(refusal))
    harness.check("the model did not run for it", run_list == [], str(run_list))


def test_a_drawing_that_is_no_svg_or_is_missing_is_an_svg_not_made_and_a_good_one_comes_back_whole():
    def write_with(text: str | None):
        def run(picture_path, svg_path) -> None:
            if text is not None:
                svg_path.write_text(text, encoding="utf-8")
        return run

    good_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><g id="tail"/></svg>'
    photo = io.BytesIO()
    Image.new("RGB", (8, 8)).save(photo, format="PNG")
    real_run = svg_drawing_service._run_drawing_script
    outcome_list = []
    try:
        for text in ("<svg><g>", None, good_svg):
            svg_drawing_service._run_drawing_script = write_with(text)
            try:
                outcome_list.append(svg_drawing_service.draw_svg(picture_bytes=photo.getvalue()))
            except SvgNotMadeError as failure:
                outcome_list.append(failure)
    finally:
        svg_drawing_service._run_drawing_script = real_run
    harness.check("a drawing cut off before its end is an SVG not made saying it does not parse",
                  isinstance(outcome_list[0], SvgNotMadeError) and "not a whole SVG" in str(outcome_list[0]),
                  str(outcome_list[0]))
    harness.check("no drawing written is an SVG not made saying so",
                  isinstance(outcome_list[1], SvgNotMadeError) and "wrote no drawing" in str(outcome_list[1]),
                  str(outcome_list[1]))
    harness.check("a drawing not made after every attempt says how many times it was tried",
                  "tried 2 times" in str(outcome_list[0]), str(outcome_list[0]))
    harness.check("a whole drawing comes back as its text", outcome_list[2] == good_svg, str(outcome_list[2]))


def test_an_unfinished_drawing_is_drawn_again_and_the_second_whole_one_comes_back():
    good_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><g id="jaw"/></svg>'
    text_list = ["<svg><g>", good_svg]
    run_list = []

    def run(picture_path, svg_path) -> None:
        run_list.append(svg_path.name)
        svg_path.write_text(text_list[len(run_list) - 1], encoding="utf-8")

    photo = io.BytesIO()
    Image.new("RGB", (8, 8)).save(photo, format="PNG")
    real_run = svg_drawing_service._run_drawing_script
    svg_drawing_service._run_drawing_script = run
    try:
        drawing = svg_drawing_service.draw_svg(picture_bytes=photo.getvalue())
    finally:
        svg_drawing_service._run_drawing_script = real_run
    harness.check("the model ran twice, each time into its own file", run_list == ["drawing-1.svg", "drawing-2.svg"],
                  str(run_list))
    harness.check("the second, whole drawing comes back", drawing == good_svg, drawing)


def test_molmo3_answer_becomes_one_point_per_coordinate_with_its_label():
    decoded = {"text": '<points id="1">engine.</points>', "type": "text", "multi_modal": [
        {"type": "points", "label": "engine.", "coordinates": [{"mm_ix": 0, "x": 376.5, "y": 291.25, "x_norm": 0.27},
                                                               {"mm_ix": 0, "x": 1296.0, "y": 319.5, "x_norm": 0.92}]},
        {"type": "box", "label": "a box, not a point", "coordinates": [{"x": 1.0, "y": 2.0}]}]}
    point_list = pointing_service.read_points(decoded=decoded)
    harness.check("each coordinate of a points entry is one point with its label, its closing full stop left out; other "
                  "entries are left out",
                  point_list == [{"label": "engine", "x": 376.5, "y": 291.25}, {"label": "engine", "x": 1296.0, "y": 319.5}],
                  str(point_list))
    harness.check("an answer with nothing to point at gives no point",
                  pointing_service.read_points(decoded={"text": "There is none.", "type": "text"}) == [], "")


def _find_velvet_refusal(speak) -> str:
    try:
        speak()
    except velvet_speech_service.VelvetUnavailable as refused:
        return str(refused)

    return ""


def test_velvetvoice_speaks_its_27_voices_and_a_saved_sound_and_refuses_another_voice_or_language():
    harness.check("a preset voice is given to VelvetVoice by its name",
                  velvet_speech_service.find_voice_source(voice="alba") == "alba", "")
    unknown = _find_velvet_refusal(lambda: velvet_speech_service.find_voice_source(voice="bf_emma"))
    harness.check("a voice it does not have is refused naming its voices and the saved sounds",
                  "'bf_emma'" in unknown and "stuart_bell" in unknown and "clone:<name>" in unknown, unknown)
    voice_id_list = [voice["id"] for voice in stock_voice_service.list_stock_voices(engine="velvet")]
    harness.check("the stock voice list holds its 27 voices", len(voice_id_list) == 27, str(voice_id_list))
    german = _find_velvet_refusal(lambda: velvet_speech_service.speak_velvet(text="Hallo", voice="alba", language="de"))
    harness.check("a line in another language is refused before the model loads", "only English" in german, german)


def test_velvetvoice_not_installed_names_the_setup_command():
    original = huggingface_hub.hf_hub_download

    def find_nothing(*args, **kwargs):
        raise huggingface_hub.errors.LocalEntryNotFoundError("not in the models folder")

    huggingface_hub.hf_hub_download = find_nothing
    try:
        missing = _find_velvet_refusal(lambda: velvet_speech_service._find_file(velvet_speech_service.BUNDLE_FILE))
    finally:
        huggingface_hub.hf_hub_download = original
    harness.check("a missing file says VelvetVoice is not installed and names `mvs setup-model-server`",
                  "not installed" in missing and "mvs setup-model-server" in missing, missing)
