"""Ideogram 4.6 dev on the model server (`ideogram` in `image-models.json`): its catalogue entry with the licence's
conditions and credit line, the build a Mac and an NVIDIA machine each load, the three states of its files (installed,
missing, installed by `mvs setup-model-server`) and the one of a machine that cannot run it, and its drawing and its edit
from reference pictures through the server, which run its package under the server's lock. The `ideogram4` package, torch,
the model files and the card are stand-ins: nothing is loaded or downloaded."""

from __future__ import annotations

import base64
import contextlib
import dataclasses
import functools
import http.client
import importlib.util
import io
import json
import logging
import os
import sys
import types
from pathlib import Path

from PIL import Image

from support import harness
from support import model_server_fakes

import cli
from cli import serve_models_command
from model_server import http_server
from models.host_device import HostDeviceSpec
from models.ideogram_draw_request import IdeogramDrawRequest
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import PictureNeedRequest
from models.server_model_spec import ServerModelSetupHandles
from services import asset_fetch_service
from services import ideogram_image_service
from services import image_generation_service
from services import model_endpoint_client
from services import server_model_service

MAC = HostDeviceSpec("mlx", "mps")
NVIDIA = HostDeviceSpec("cuda", "cuda")
CPU = HostDeviceSpec("cpu", "cpu")
WEIGHTS_DIR = "/stand-in/models/ideogram-weights"
GIB = 1024 ** 3
ABSENT = object()                                         # `sys.modules` holds no entry of this name
CREDIT_LINE = "Picture made by Ideogram 4.6 dev (Ideogram), Ideogram 4.6 Non-Commercial Model Agreement"
HUB_KERNELS = "USE_HUB_KERNELS"


# ---------------------------------------------------------------- stand-ins for the package, torch and the card


class _StandInModule:
    """Stands in for a model's weights: it records the device each move sends it to, in the order of the run."""

    def __init__(self, name: str, event_list: list[str]) -> None:
        self.name = name
        self.event_list = event_list


class _StandInTorch:
    """Stands in for torch on a machine whose card holds `card_bytes`: it moves nothing and writes each move as an event."""

    bfloat16 = "bfloat16"

    def __init__(self, card_bytes: int, event_list: list[str]) -> None:
        self.cuda = types.SimpleNamespace(current_device=lambda: 0,
                                          get_device_properties=lambda index: types.SimpleNamespace(total_memory=card_bytes),
                                          empty_cache=lambda: event_list.append("empty cache"),
                                          is_available=lambda: False)
        self.backends = types.SimpleNamespace(mps=types.SimpleNamespace(is_available=lambda: False))
        self.nn = types.SimpleNamespace(
            Module=types.SimpleNamespace(to=lambda module, device: event_list.append(f"{module.name} -> {device}")))


class _StandInPipeline:
    """Stands in for `Ideogram4_6Pipeline`: it keeps what it is asked, and draws a picture of the size the real one gives
    (the square asked for, or the first reference picture's size)."""

    def __init__(self, package: "_StandInPackage", text_encoder: _StandInModule) -> None:
        self.package = package
        self.conditional_transformer = _StandInModule("transformer", package.event_list)
        self.text_encoder = text_encoder

    def _encode_text(self, *args) -> str:
        self.package.event_list.append("the text model reads the prompt")

        return "features"

    def __call__(self, prompts, reference_images, num_steps, mu, std, alpha, seed, raise_on_caption_issues, height=None,
                 width=None) -> list[Image.Image]:
        if height is not None and min(height, width) < 256:
            raise ValueError("height and width must be at least 256 pixels")
        self.package.call_list.append({"prompts": prompts, "reference_images": reference_images, "num_steps": num_steps,
                                       "mu": mu, "std": std, "alpha": alpha, "seed": seed,
                                       "raise_on_caption_issues": raise_on_caption_issues, "height": height, "width": width,
                                       "hub_kernels": os.environ.get(HUB_KERNELS),
                                       "is_locked": self.package.is_locked()})
        self._encode_text("token ids")
        size = (width, height) if height is not None else reference_images[0][0].size

        return [Image.new("RGB", size, "blue")]


class _StandInTensor:
    """Stands in for a torch tensor of numbers on a device named by text (`mps`, `cpu`): it moves between devices and keeps
    its numbers."""

    def __init__(self, value_list: list[float], device: str) -> None:
        self.value_list = value_list
        self.device = device

    def to(self, device: str) -> "_StandInTensor":
        return _StandInTensor(value_list=self.value_list, device=device)


class _StandInSchedule:
    """Stands in for Ideogram's `LogitNormalSchedule`: it doubles each number, and, as the real one does on Apple's GPU,
    refuses a tensor that is not on the CPU, because it asks for float64 there and MPS has none."""

    def __init__(self) -> None:
        self.call_list: list[_StandInTensor] = []

    def __call__(self, t: _StandInTensor) -> _StandInTensor:
        self.call_list.append(t)
        if t.device != "cpu":
            raise TypeError(f"Cannot convert a {t.device.upper()} Tensor to float64 dtype as the MPS framework doesn't "
                            "support float64. Please use float32 instead.")

        return _StandInTensor(value_list=[2 * value for value in t.value_list], device=t.device)


def _build_stand_in_schedule(image_resolution: tuple[int, int],
                             known_mean: float = 1.0) -> _StandInSchedule:
    """Stands in for the package's `get_schedule_for_resolution`."""

    return _StandInSchedule()


class _StandInPackage:
    """Stands in for the `ideogram4` package and its pipeline module, and keeps every load and every drawing it is given."""

    def __init__(self) -> None:
        self.event_list: list[str] = []
        self.call_list: list[dict] = []
        self.load_list: list[dict] = []
        self.server: http_server.ModelServer | None = None
        self.pipeline_module = types.ModuleType("ideogram4.pipeline_ideogram4_6")
        self.pipeline_module._load_qwen3_vl = self._load_text_model
        self.original_loader = self.pipeline_module._load_qwen3_vl
        self.pipeline_module.get_schedule_for_resolution = _build_stand_in_schedule
        self.original_schedule_builder = self.pipeline_module.get_schedule_for_resolution
        self.module = types.ModuleType("ideogram4")
        self.module.Ideogram4_6PipelineConfig = types.SimpleNamespace
        self.module.Ideogram4_6Pipeline = types.SimpleNamespace(from_pretrained=self._load_pipeline)
        self.module.PRESETS_4_6 = {"V4_6_TURBO_12": types.SimpleNamespace(num_steps=12, mu=1.25, std=2.25, alpha=0.25)}

    def is_locked(self) -> bool | None:
        return None if self.server is None else self.server.model_lock.locked()

    def _load_text_model(self, repo_id, device, dtype, tokenizer_subfolder, text_encoder_subfolder):
        self.event_list.append(f"the text model is loaded onto {device}")

        return "tokenizer", _StandInModule("text model", self.event_list)

    def _load_pipeline(self, config, device, dtype) -> _StandInPipeline:
        self.load_list.append({"weights_repo": config.weights_repo, "device": device, "dtype": dtype})
        _, text_model = self.pipeline_module._load_qwen3_vl(config.weights_repo, device, dtype,
                                                            tokenizer_subfolder="tokenizer",
                                                            text_encoder_subfolder="text_encoder")

        return _StandInPipeline(package=self, text_encoder=text_model)


@contextlib.contextmanager
def _swapped_modules(module_dict: dict):
    """Put the modules of `module_dict` (a name to a module, or None to block it) into `sys.modules` for the block, and the
    modules that were there back at the end."""

    saved_dict = {name: sys.modules.get(name, ABSENT) for name in module_dict}
    sys.modules.update(module_dict)
    try:
        yield
    finally:
        for name, saved in saved_dict.items():
            if saved is ABSENT:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = saved


@contextlib.contextmanager
def _package_installed(package: _StandInPackage):
    """Make `ideogram4` importable as the stand-in for the block."""

    with _swapped_modules({"ideogram4": package.module, "ideogram4.pipeline_ideogram4_6": package.pipeline_module}):
        yield


@contextlib.contextmanager
def _package_ready_to_draw(package: _StandInPackage,
                           card_bytes: int = 24 * GIB):
    """Make `ideogram4` and torch the stand-ins, and the weights folder a name no download is needed for, so a picture can be
    drawn in the block; the pipeline the block loaded is dropped and the environment put back at the end."""

    saved_find_weights_dir = image_generation_service._find_weights_dir
    saved_hub_kernels = os.environ.pop(HUB_KERNELS, None)
    image_generation_service._find_weights_dir = lambda spec: WEIGHTS_DIR
    modules = {"torch": _StandInTorch(card_bytes=card_bytes, event_list=package.event_list)}
    try:
        with _swapped_modules(modules), _package_installed(package):
            yield
    finally:
        image_generation_service._find_weights_dir = saved_find_weights_dir
        for key in [key for key in image_generation_service._loaded if key[0] == "ideogram"]:
            del image_generation_service._loaded[key]
        os.environ.pop(HUB_KERNELS, None)
        if saved_hub_kernels is not None:
            os.environ[HUB_KERNELS] = saved_hub_kernels


# ---------------------------------------------------------------- the server and its requests


def _find_ideogram_server_spec():
    return next(model for model in server_model_service.list_server_models() if model.name == "ideogram")


def _build_server(device: HostDeviceSpec,
                  missing_model_list: list | None = None,
                  draw_picture=None) -> http_server.ModelServer:
    """Give me a model server with the host's real handles for `device` (its models by name, its facts and its reasons a
    model cannot run), and `draw_picture` for its drawing when one is given."""

    handles = serve_models_command.build_host_handles(device=device, missing_model_list=missing_model_list or [])
    if draw_picture is not None:
        handles = dataclasses.replace(handles, draw_picture=draw_picture)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=device)
    server.log = lambda line: None                        # the request lines are not the test's output

    return server


def _send(server: http_server.ModelServer,
          method: str,
          path: str,
          body: dict | bytes | None = None,
          content_type: str = "application/json") -> tuple[int, dict]:
    """Send one request to the server and give me its HTTP status and its JSON answer."""

    connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=20)
    try:
        payload = body if isinstance(body, bytes) or body is None else json.dumps(body).encode("utf-8")
        headers = {"Content-Type": content_type} if payload is not None else {}
        connection.request(method, path, body=payload, headers=headers)
        answer = connection.getresponse()

        return answer.status, json.loads(answer.read())
    finally:
        connection.close()


def _build_form(field_dict: dict[str, str],
                file_list: list[bytes]) -> bytes:
    part_list = [f"--x\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
                 for name, value in field_dict.items()]
    part_list += [f"--x\r\nContent-Disposition: form-data; name=\"image[]\"; filename=\"p{number}.png\"\r\n"
                  f"Content-Type: image/png\r\n\r\n".encode() + content + b"\r\n"
                  for number, content in enumerate(file_list)]

    return b"".join(part_list) + b"--x--\r\n"


def _send_edits(server: http_server.ModelServer,
                field_dict: dict[str, str],
                file_list: list[bytes]) -> tuple[int, dict]:
    return _send(server, "POST", "/v1/images/edits", body=_build_form(field_dict=field_dict, file_list=file_list),
                 content_type="multipart/form-data; boundary=x")


def _build_png(size: tuple[int, int],
               colour: str) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, colour).save(buffer, format="PNG")

    return buffer.getvalue()


def _read_picture_size(answer: dict) -> tuple[int, int]:
    return Image.open(io.BytesIO(base64.b64decode(answer["data"][0]["b64_json"]))).size


def _find_entry(answer: dict,
                model_id: str) -> dict | None:
    return next((entry for entry in answer["data"] if entry["id"] == model_id), None)


# ---------------------------------------------------------------- the catalogue entry and the builds


def test_the_catalogue_lists_ideogram_with_the_licences_conditions_and_the_credit_line():
    spec = image_generation_service.find_model(name="ideogram")
    others = [other for other in image_generation_service.MODEL_LIST if other.name != "ideogram"]
    harness.check("it runs through Ideogram's package, takes reference pictures and keeps the first picture's size",
                  (spec.runner, spec.can_take_reference_picture, spec.follows_reference_size) == ("ideogram", True, True),
                  str(spec))
    harness.check("it draws with the preset's 12 steps and no guidance", (spec.steps, spec.guidance) == (12, 0.0), str(spec))
    harness.check("its weights are gated on Hugging Face", spec.is_gated is True)
    harness.check("the Mac's build is fp8 and the NVIDIA machine's build is nf4",
                  (spec.repository, spec.cuda_repository)
                  == ("ideogram-ai/Ideogram-4.6-dev-fp8", "ideogram-ai/Ideogram-4.6-dev-nf4"), str(spec))
    harness.check("its credit line is the owner's", spec.credit == CREDIT_LINE, spec.credit)
    harness.check("its licence is named and its conditions say the revenue limit, the model service and the notice",
                  spec.licence == "Ideogram 4.6 Non-Commercial Model Agreement"
                  and all(part in spec.conditions for part in ("US$1,000,000", "model service", "separate agreement", "notice")),
                  spec.conditions)
    harness.check("the studio's own pictures never choose it: every other model ranks above it",
                  all(other.quality > spec.quality for other in others), str([(s.name, s.quality) for s in others]))
    harness.check("its memory and time are not recorded, since nothing was measured on the owner's Mac",
                  (spec.gpu_memory_gb, spec.seconds_per_picture) == (None, None))


def test_a_mac_loads_the_fp8_build_and_every_other_machine_the_nf4_build_and_a_model_with_one_build_loads_it_everywhere():
    spec = image_generation_service.find_model(name="ideogram")
    klein = image_generation_service.find_model(name="klein")
    find_build = image_generation_service.find_build_repository
    harness.check("a Mac loads fp8", find_build(spec=spec, platform_name="darwin") == "ideogram-ai/Ideogram-4.6-dev-fp8")
    harness.check("Windows and Linux load nf4", find_build(spec=spec, platform_name="win32")
                  == find_build(spec=spec, platform_name="linux") == "ideogram-ai/Ideogram-4.6-dev-nf4")
    harness.check("klein, with one build, loads it on both",
                  find_build(spec=klein, platform_name="darwin") == find_build(spec=klein, platform_name="win32")
                  == klein.repository)
    mac_model = next(model for model in server_model_service.list_server_models(platform_name="darwin")
                     if model.name == "ideogram")
    windows_model = next(model for model in server_model_service.list_server_models(platform_name="win32")
                         if model.name == "ideogram")
    harness.check("the setup lists the Mac's build on a Mac and the NVIDIA build elsewhere",
                  (mac_model.repository, windows_model.repository)
                  == ("ideogram-ai/Ideogram-4.6-dev-fp8", "ideogram-ai/Ideogram-4.6-dev-nf4"),
                  str((mac_model.repository, windows_model.repository)))
    harness.check("both builds fetch the four folders of the weights and not the magic-prompt adapter",
                  mac_model.file_patterns == windows_model.file_patterns
                  == ("transformer/*", "vae/*", "text_encoder/*", "tokenizer/*"), str(mac_model.file_patterns))
    harness.check("the setup says it is gated, and says what it draws and that it takes reference pictures",
                  mac_model.is_gated is True and "reference pictures" in mac_model.does and "whole scenes" in mac_model.does,
                  mac_model.does)


def test_a_fetch_without_a_name_never_downloads_ideogram_and_a_fetch_with_its_name_downloads_the_machines_build():
    unasked = {repository for repository, _ in asset_fetch_service._list_models_to_fetch(image_model_names=None,
                                                                                         platform_name="darwin")}
    harness.check("no name: neither build is fetched, since it is gated, 14 to 21 GB and non-commercial",
                  not unasked & {"ideogram-ai/Ideogram-4.6-dev-fp8", "ideogram-ai/Ideogram-4.6-dev-nf4"}, str(unasked))
    named_on_mac = asset_fetch_service._list_models_to_fetch(image_model_names=["ideogram"], platform_name="darwin")
    named_on_windows = asset_fetch_service._list_models_to_fetch(image_model_names=["ideogram"], platform_name="win32")
    patterns = ("transformer/*", "vae/*", "text_encoder/*", "tokenizer/*")
    harness.check("named on a Mac: the fp8 build with its four folders",
                  ("ideogram-ai/Ideogram-4.6-dev-fp8", patterns) in named_on_mac, str(named_on_mac))
    harness.check("named on Windows: the nf4 build with its four folders",
                  ("ideogram-ai/Ideogram-4.6-dev-nf4", patterns) in named_on_windows, str(named_on_windows))


def test_the_weights_folder_is_found_in_the_models_folders_only_and_nothing_is_downloaded_to_find_it():
    if not harness.has_model_packages("huggingface_hub"):
        return
    import huggingface_hub

    spec = image_generation_service.find_model(name="ideogram")
    call_list = []
    real_snapshot_download = huggingface_hub.snapshot_download
    huggingface_hub.snapshot_download = lambda *args, **keywords: call_list.append((args, keywords)) or WEIGHTS_DIR
    try:
        folder = image_generation_service._find_weights_dir(spec=spec)
    finally:
        huggingface_hub.snapshot_download = real_snapshot_download
    harness.check("the folder is the one the library found", folder == WEIGHTS_DIR, folder)
    repository = image_generation_service.find_build_repository(spec=spec)
    wanted_patterns = ["transformer/*", "vae/*", "text_encoder/*", "tokenizer/*"]
    harness.check("it asked the library for this machine's build and for nothing else",
                  len(call_list) > 0 and all(args == (repository,) for args, _ in call_list), str(call_list))
    harness.check("it asked for the four folders, and for local files only, so nothing is downloaded",
                  all(keywords["allow_patterns"] == wanted_patterns and keywords["local_files_only"] is True
                      for _, keywords in call_list), str(call_list))


# ---------------------------------------------------------------- the installed, missing and installed-by-setup states


def test_ideogram_installed_is_listed_with_its_facts_and_available_when_the_machine_can_run_it():
    package = _StandInPackage()
    with _package_installed(package):
        server = _build_server(device=MAC)
        with model_server_fakes.serving(server):
            _, listed = _send(server, "GET", "/v1/models")
            _, record = _send(server, "GET", "/v1/models/ideogram")
    entry = _find_entry(listed, "ideogram")
    harness.check("GET /v1/models lists it as an image model, installed and available",
                  entry is not None and (entry["kind"], entry["installed"], entry["available"], entry["unavailable_reason"])
                  == ("image", True, True, None), str(entry))
    harness.check("the server holds its memory, so it can be loaded and freed",
                  entry["memory_control"] == "server" and entry["loaded"] is False, str(entry))
    harness.check("its record names it, its maker, its licence and its repository for this machine",
                  (record["name"], record["maker"], record["licence"]) == ("Ideogram 4.6 dev", "Ideogram",
                                                                           "Ideogram 4.6 Non-Commercial Model Agreement")
                  and record["repository"] == image_generation_service.find_build_repository(
                      spec=image_generation_service.find_model(name="ideogram")), str(record))
    details = record["details"]
    harness.check("its details say the conditions, the credit line, the reference pictures and the preset's steps",
                  "US$1,000,000" in details["conditions"] and details["credit"] == CREDIT_LINE
                  and details["takes_reference_pictures"] is True and details["follows_reference_size"] is True
                  and details["steps"] == 12, str(details))
    harness.check("its memory and time are null, as nothing was measured", (record["memory_gb"], record["seconds_per_item"])
                  == (None, None), str(record))


def test_ideogram_missing_is_warned_at_the_start_left_out_of_the_list_and_answers_503_model_not_installed():
    package = _StandInPackage()
    model = _find_ideogram_server_spec()
    with _package_installed(package):
        server = _build_server(device=MAC, missing_model_list=[model])
        with model_server_fakes.serving(server):
            _, default_list = _send(server, "GET", "/v1/models")
            _, full_list = _send(server, "GET", "/v1/models?installed=all")
            generations = _send(server, "POST", "/v1/images/generations", {"model": "ideogram", "prompt": "a cat"})
            edits = _send_edits(server, field_dict={"model": "ideogram", "prompt": "a red hat"},
                                file_list=[_build_png(size=(64, 64), colour="red")])
    warning = serve_models_command.build_missing_model_warning(model=model)
    harness.check("the start warns in one line naming the model and the setup command",
                  warning == "warning: the image model 'ideogram' is not installed on this machine; its requests answer "
                             "HTTP 503 until `mvs setup-model-server` installs it", warning)
    harness.check("the default list leaves it out", _find_entry(default_list, "ideogram") is None, str(default_list))
    entry = _find_entry(full_list, "ideogram")
    harness.check("`installed=all` lists it as not installed, and says the licence must be accepted on Hugging Face",
                  entry is not None and entry["installed"] is False and entry["available"] is False
                  and "mvs setup-model-server" in entry["unavailable_reason"]
                  and "licence must be accepted on Hugging Face" in entry["unavailable_reason"], str(entry))
    for name, (status, answer) in (("a drawing", generations), ("an edit", edits)):
        harness.check(f"{name} answers HTTP 503 `model_not_installed` naming the model and the setup command",
                      status == 503 and answer["error"]["type"] == "model_not_installed"
                      and "'ideogram'" in answer["error"]["message"] and "mvs setup-model-server" in answer["error"]["message"],
                      str(answer))


def test_ideogram_installed_by_the_setup_command_is_served_from_the_next_start():
    held_name_list: list[str] = []
    installed_model_list = []

    def list_missing_models(model_list):
        return [model for model in model_list if model.name not in held_name_list]

    def install_model(model):
        installed_model_list.append(model)
        held_name_list.append(model.name)

    handles = ServerModelSetupHandles(list_missing_models=list_missing_models,
                                      find_download_size_bytes=lambda model: 21_000_000_000, install_model=install_model)
    args = cli.build_parser().parse_args(["setup-model-server", "--models", "ideogram", "--yes"])
    line_list: list[str] = []
    recorder = logging.Handler()
    recorder.emit = lambda record: line_list.append(record.getMessage())
    args.logger = logging.getLogger("test_ideogram_model")
    args.logger.addHandler(recorder)
    args.logger.setLevel(logging.INFO)
    model_list = server_model_service.list_server_models()
    try:
        before_missing = [model.name for model in list_missing_models(model_list)]
        exit_code = cli.HANDLERS["setup-model-server"](args=args, handles=handles, ask=input)
    finally:
        args.logger.removeHandler(recorder)
    after_missing_list = list_missing_models(model_list)
    harness.check("before the setup the model is missing", "ideogram" in before_missing, str(before_missing))
    harness.check("the setup ends with 0 and installs the model it was told, only that one",
                  exit_code == 0 and [model.name for model in installed_model_list] == ["ideogram"], str(line_list))
    harness.check("the setup says what it downloads: the machine's build, and its size",
                  any("ideogram" in line and "GB" in line for line in line_list), "\n".join(line_list))
    package = _StandInPackage()
    with _package_installed(package):
        server = _build_server(device=MAC, missing_model_list=after_missing_list)
        with model_server_fakes.serving(server):
            _, listed = _send(server, "GET", "/v1/models")
    entry = _find_entry(listed, "ideogram")
    harness.check("the next start lists it as installed and available",
                  entry is not None and entry["installed"] is True and entry["available"] is True, str(entry))


def test_the_real_install_fetches_the_machines_build_and_its_four_folders_into_the_models_folder():
    if not harness.has_model_packages("huggingface_hub", "httpx2"):
        return
    fetched_list = []
    real_fetch_model = asset_fetch_service.fetch_model
    asset_fetch_service.fetch_model = lambda repository, file_patterns: fetched_list.append((repository, file_patterns)) or ""
    try:
        server_model_service.install_model(model=_find_ideogram_server_spec())
    finally:
        asset_fetch_service.fetch_model = real_fetch_model
    harness.check("one fetch, of this machine's build and the four folders",
                  fetched_list == [(image_generation_service.find_build_repository(
                      spec=image_generation_service.find_model(name="ideogram")),
                      ("transformer/*", "vae/*", "text_encoder/*", "tokenizer/*"))], str(fetched_list))


def test_ideogram_on_a_machine_that_cannot_run_it_is_listed_as_unavailable_and_answers_503_model_not_available():
    package = _StandInPackage()
    drawn_list = []
    with _package_installed(package):
        cpu_server = _build_server(device=CPU, draw_picture=lambda request: drawn_list.append(request))
        with model_server_fakes.serving(cpu_server):
            _, cpu_record = _send(cpu_server, "GET", "/v1/models/ideogram")
            cpu_generation = _send(cpu_server, "POST", "/v1/images/generations", {"model": "ideogram", "prompt": "a cat"})
            cpu_edit = _send_edits(cpu_server, field_dict={"model": "ideogram", "prompt": "a hat"},
                                   file_list=[_build_png(size=(64, 64), colour="red")])
            cpu_load = _send(cpu_server, "PATCH", "/v1/models/ideogram", {"loaded": True})
    harness.check("a machine with no NVIDIA card and no Apple chip lists it as installed but not available, saying why",
                  cpu_record["installed"] is True and cpu_record["available"] is False
                  and "NVIDIA graphics card" in cpu_record["unavailable_reason"]
                  and "Apple silicon" in cpu_record["unavailable_reason"], str(cpu_record))
    for name, (status, answer) in (("a drawing", cpu_generation), ("an edit", cpu_edit), ("a load", cpu_load)):
        harness.check(f"{name} answers HTTP 503 `model_not_available` with the reason",
                      status == 503 and answer["error"]["type"] == "model_not_available"
                      and "NVIDIA graphics card" in answer["error"]["message"], str(answer))
    harness.check("no drawing was started", drawn_list == [], str(drawn_list))
    with _swapped_modules({"ideogram4": None}):
        server = _build_server(device=MAC)
        with model_server_fakes.serving(server):
            _, record = _send(server, "GET", "/v1/models/ideogram")
            status, answer = _send(server, "POST", "/v1/images/generations", {"model": "ideogram", "prompt": "a cat"})
    harness.check("a Mac without the `ideogram4` package lists it as not available, naming the package",
                  record["available"] is False and "`ideogram4` package" in record["unavailable_reason"], str(record))
    harness.check("and answers HTTP 503 `model_not_available`", status == 503 and answer["error"]["type"] == "model_not_available",
                  str(answer))


# ---------------------------------------------------------------- the drawing and the edit through the server


def test_a_drawing_and_an_edit_run_ideogram_under_the_servers_lock_with_the_presets_steps_and_no_magic_prompt():
    package = _StandInPackage()
    drawing = functools.partial(image_generation_service.synthesize_picture, device=MAC.torch_device)
    with _package_ready_to_draw(package):
        server = _build_server(device=MAC, draw_picture=drawing)
        package.server = server
        with model_server_fakes.serving(server):
            text_status, text_answer = _send(server, "POST", "/v1/images/generations",
                                             {"model": "ideogram", "prompt": "a lighthouse", "n": 1})
            edit_status, edit_answer = _send_edits(
                server, field_dict={"model": "ideogram", "prompt": "make the first picture's hat blue"},
                file_list=[_build_png(size=(96, 64), colour="red"), _build_png(size=(48, 48), colour="green")])
            sized_status, sized_answer = _send_edits(
                server, field_dict={"model": "ideogram", "prompt": "a hat", "size": "512x512", "steps": "8", "seed": "3"},
                file_list=[_build_png(size=(96, 64), colour="red")])
        hub_kernels = os.environ.get(HUB_KERNELS)
    text_call, edit_call, sized_call = package.call_list
    harness.check("the package was loaded once, from the weights folder, onto the Mac's GPU, in bfloat16",
                  package.load_list == [{"weights_repo": WEIGHTS_DIR, "device": "mps", "dtype": "bfloat16"}],
                  str(package.load_list))
    harness.check("transformers' hub kernels are switched off before the package loads", hub_kernels == "NO", str(hub_kernels))
    harness.check("a drawing from words answers 200 with a 1024 by 1024 picture, the model's own square",
                  text_status == 200 and _read_picture_size(text_answer) == (1024, 1024)
                  and (text_call["height"], text_call["width"]) == (1024, 1024), str(text_call))
    harness.check("a drawing from words has no reference picture, the preset's 12 steps and sampler, and the program's seed",
                  text_call["reference_images"] == [[]] and text_call["num_steps"] == 12
                  and (text_call["mu"], text_call["std"], text_call["alpha"]) == (1.25, 2.25, 0.25)
                  and text_call["seed"] == image_generation_service.SEED, str(text_call))
    harness.check("the prompt goes as written: no magic prompt, no caption check that stops the picture",
                  text_call["prompts"] == "a lighthouse" and text_call["raise_on_caption_issues"] is False, str(text_call))
    harness.check("an edit with two reference pictures and no size answers 200 at the first picture's size, 96 by 64",
                  edit_status == 200 and _read_picture_size(edit_answer) == (96, 64)
                  and (edit_call["height"], edit_call["width"]) == (None, None), str(edit_call))
    harness.check("both reference pictures reach the package, in the order sent",
                  [picture.size for picture in edit_call["reference_images"][0]] == [(96, 64), (48, 48)]
                  and len(edit_call["reference_images"]) == 1, str(edit_call["reference_images"]))
    harness.check("an edit that names a size, steps and a seed gets them, and its picture is that size",
                  sized_status == 200 and _read_picture_size(sized_answer) == (512, 512)
                  and (sized_call["height"], sized_call["width"], sized_call["num_steps"], sized_call["seed"])
                  == (512, 512, 8, 3), str(sized_call))
    harness.check("every drawing ran while the server held its model lock",
                  [call["is_locked"] for call in package.call_list] == [True, True, True], str(package.call_list))
    harness.check("the package knew the hub kernels were off in every drawing",
                  [call["hub_kernels"] for call in package.call_list] == ["NO", "NO", "NO"], str(package.call_list))


def test_a_picture_the_model_refuses_by_its_size_is_a_400_with_its_reason_on_a_drawing_and_on_an_edit():
    package = _StandInPackage()
    drawing = functools.partial(image_generation_service.synthesize_picture, device=MAC.torch_device)
    with _package_ready_to_draw(package):
        server = _build_server(device=MAC, draw_picture=drawing)
        with model_server_fakes.serving(server):
            generation = _send(server, "POST", "/v1/images/generations",
                               {"model": "ideogram", "prompt": "a cat", "size": "128x128"})
            edit = _send_edits(server, field_dict={"model": "ideogram", "prompt": "a hat", "size": "128x128"},
                               file_list=[_build_png(size=(64, 64), colour="red")])
            no_picture = _send_edits(server, field_dict={"model": "ideogram", "prompt": "a hat"}, file_list=[b"not a picture"])
    for name, (status, answer) in (("a drawing", generation), ("an edit", edit)):
        harness.check(f"{name} of 128 pixels answers HTTP 400 with the package's reason",
                      status == 400 and "at least 256" in answer["error"]["message"], str(answer))
    harness.check("a reference file that is no picture answers HTTP 400 and loads nothing",
                  no_picture[0] == 400 and "reference picture 1" in no_picture[1]["error"]["message"], str(no_picture))


def test_a_generations_request_for_a_model_the_server_does_not_serve_is_still_404():
    server = _build_server(device=MAC, draw_picture=lambda request: Image.new("RGB", (8, 8)))
    with model_server_fakes.serving(server):
        status, answer = _send(server, "POST", "/v1/images/generations", {"model": "no-such-model", "prompt": "a cat"})
    harness.check("HTTP 404 `model_not_found`", status == 404 and answer["error"]["type"] == "model_not_found", str(answer))


# ---------------------------------------------------------------- the small card's text-model swap


def _build_draw_request() -> IdeogramDrawRequest:
    return IdeogramDrawRequest(prompt="a cat", seed=1, steps=12, width_px=512, height_px=512)


def test_which_cards_need_the_text_model_to_wait_in_main_memory():
    needs = ideogram_image_service.needs_text_model_swap
    harness.check("an 8 GiB card needs the swap", needs(device="cuda", card_bytes=8 * GIB) is True)
    harness.check("a 12 GiB card that reports a little under 12 needs it", needs(device="cuda", card_bytes=12 * GIB - 1) is True)
    harness.check("a 12 GiB card and a 24 GiB card do not", needs(device="cuda", card_bytes=12 * GIB) is False
                  and needs(device="cuda", card_bytes=24 * GIB) is False)
    harness.check("a Mac has no card to swap on", needs(device="mps", card_bytes=None) is False)


def test_on_an_8_gib_card_the_text_model_waits_in_main_memory_and_comes_onto_the_card_only_to_read_a_prompt():
    package = _StandInPackage()
    with _package_ready_to_draw(package, card_bytes=8 * GIB):
        pipeline = ideogram_image_service.load_pipeline(weights_dir=WEIGHTS_DIR, device="cuda")
        loaded_events = list(package.event_list)
        package.event_list.clear()
        ideogram_image_service.draw_picture(pipeline=pipeline, request=_build_draw_request())
        drawn_events = list(package.event_list)
        loader_after = package.pipeline_module._load_qwen3_vl
    harness.check("the text model was loaded onto the card and moved to main memory at once",
                  loaded_events == ["the text model is loaded onto cuda", "text model -> cpu", "empty cache"],
                  str(loaded_events))
    harness.check("a prompt moves the transformer out, the text model onto the card, reads, and puts both back",
                  drawn_events == ["transformer -> cpu", "empty cache", "text model -> cuda", "the text model reads the prompt",
                                   "text model -> cpu", "empty cache", "transformer -> cuda"], str(drawn_events))
    harness.check("the package's own loader is put back after the load", loader_after == package.original_loader)


def test_on_a_24_gib_card_and_on_a_mac_nothing_is_swapped():
    for device, card_bytes in (("cuda", 24 * GIB), ("mps", 8 * GIB)):
        package = _StandInPackage()
        with _package_ready_to_draw(package, card_bytes=card_bytes):
            pipeline = ideogram_image_service.load_pipeline(weights_dir=WEIGHTS_DIR, device=device)
            ideogram_image_service.draw_picture(pipeline=pipeline, request=_build_draw_request())
            event_list = list(package.event_list)
        harness.check(f"on {device} the text model stays where it was loaded and no module moves",
                      event_list == [f"the text model is loaded onto {device}", "the text model reads the prompt"],
                      str(event_list))


def test_on_a_mac_the_schedule_is_worked_out_on_the_cpu_and_given_back_on_the_tensors_own_device_defect():
    # Defect: on a Mac Ideogram loaded and then failed at its first step with "Cannot convert a MPS Tensor to float64
    # dtype", because the package's schedule asks for float64, which Apple's GPU has none of. Fix: when the package loads
    # onto "mps", its schedule is called with the tensor moved to the CPU and its answer moved back to the tensor's device.
    package = _StandInPackage()
    on_mac_tensor = _StandInTensor(value_list=[0.25, 0.5], device="mps")
    with _package_ready_to_draw(package):
        ideogram_image_service.load_pipeline(weights_dir=WEIGHTS_DIR, device="mps")
        mac_schedule = package.pipeline_module.get_schedule_for_resolution((1280, 720), known_mean=1.25)
        answer = mac_schedule(on_mac_tensor)
        ideogram_image_service.load_pipeline(weights_dir=WEIGHTS_DIR, device="mps")
        wrapper_after_two_loads = package.pipeline_module.get_schedule_for_resolution
    stand_in_schedule = mac_schedule.keywords["schedule"]
    seen_device_list = [seen.device for seen in stand_in_schedule.call_list]
    harness.check("the package's schedule saw the numbers on the CPU only, never on the Mac's GPU",
                  seen_device_list == ["cpu"], str(seen_device_list))
    harness.check("the answer is on the tensor's own device and holds the schedule's numbers",
                  (answer.device, answer.value_list) == ("mps", [0.5, 1.0]), str((answer.device, answer.value_list)))
    harness.check("the schedule the package gets is the package's own, wrapped once however often the pipeline loads",
                  wrapper_after_two_loads.func is ideogram_image_service._build_schedule_on_cpu
                  and wrapper_after_two_loads.keywords["original"] is package.original_schedule_builder,
                  str(wrapper_after_two_loads))


def test_on_a_card_and_on_the_cpu_the_schedule_stays_the_packages_own():
    for device in ("cuda", "cpu"):
        package = _StandInPackage()
        with _package_ready_to_draw(package):
            ideogram_image_service.load_pipeline(weights_dir=WEIGHTS_DIR, device=device)
            builder = package.pipeline_module.get_schedule_for_resolution
        harness.check(f"on {device} the package's schedule builder is not wrapped", builder is package.original_schedule_builder,
                      str(builder))


def test_the_schedule_on_the_cpu_gives_the_same_numbers_as_the_packages_own():
    if not harness.has_model_packages("torch", "ideogram4"):
        return
    # the package's scheduler.py alone: it needs only torch, and `ideogram4` itself imports the whole pipeline
    scheduler_path = Path(importlib.util.find_spec("ideogram4").submodule_search_locations[0]) / "scheduler.py"
    spec = importlib.util.spec_from_file_location("ideogram_scheduler_alone", scheduler_path)
    scheduler = importlib.util.module_from_spec(spec)
    with _swapped_modules({"ideogram_scheduler_alone": scheduler}):       # its dataclass looks its own module up by name
        spec.loader.exec_module(scheduler)
    schedule = scheduler.get_schedule_for_resolution((1280, 720), known_mean=1.25, std=2.25, alpha=0.25)
    step_interval_array = scheduler.make_step_intervals(12)
    wrapped = ideogram_image_service._build_schedule_on_cpu((1280, 720), known_mean=1.25, std=2.25, alpha=0.25,
                                                            original=scheduler.get_schedule_for_resolution)
    for step_interval in step_interval_array[1:-1]:
        own = schedule(step_interval.unsqueeze(0))
        given = wrapped(step_interval.unsqueeze(0))
        harness.check(f"at {step_interval.item():.4f} the wrapped schedule answers the package's own float32 number",
                      given.dtype == own.dtype and given.device == own.device and given.item() == own.item(),
                      f"{given.item()} {own.item()}")


def test_the_environment_variable_is_set_when_it_is_unset_and_a_value_the_owner_set_stays():
    saved = os.environ.pop(HUB_KERNELS, None)
    try:
        ideogram_image_service.prepare_environment()
        harness.check("an unset variable becomes NO", os.environ.get(HUB_KERNELS) == "NO", str(os.environ.get(HUB_KERNELS)))
        os.environ[HUB_KERNELS] = "YES"
        ideogram_image_service.prepare_environment()
        harness.check("a value already set stays", os.environ.get(HUB_KERNELS) == "YES", str(os.environ.get(HUB_KERNELS)))
    finally:
        os.environ.pop(HUB_KERNELS, None)
        if saved is not None:
            os.environ[HUB_KERNELS] = saved


# ---------------------------------------------------------------- the studio's own pictures


def _choose_listed(model_names: list[str],
                   need: PictureNeedRequest) -> str | None:
    with model_server_fakes.serving_picture_models(model_names=model_names):
        endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
        try:
            return image_generation_service._choose_server_model(endpoint=endpoint, need=need).name
        except PictureNotMadeError:
            return None


def test_the_studio_draws_its_scenes_with_ideogram_only_when_no_other_scene_model_is_served_and_never_a_thing_on_its_own():
    scene = PictureNeedRequest(draws="scene")
    harness.check("a server with Z-Image and Ideogram draws the scene with Z-Image",
                  _choose_listed(model_names=["zimage", "ideogram"], need=scene) == "zimage")
    harness.check("a server with only Ideogram draws the scene with it",
                  _choose_listed(model_names=["ideogram"], need=scene) == "ideogram")
    harness.check("a server with only Ideogram draws no thing on its own: it draws scenes",
                  _choose_listed(model_names=["ideogram"], need=image_generation_service.MAKE_NEED) is None)
