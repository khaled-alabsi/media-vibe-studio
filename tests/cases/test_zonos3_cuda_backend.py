"""ZONOS3-Mini on a computer with an NVIDIA card: the voice server starts the program's own server there (Zyphra's MLX
server runs on Apple silicon only), finds its Python and its files, and the server answers the request the Mac's server
takes. Every model is a stand-in: no card is used."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from support import harness
from support import model_server_fakes

import config
from models.host_device import HostDeviceSpec
from models.server_launch_settings import ServerLaunchSettings
from models.speech_request import SpeechRequest
from services import device_service
from services import model_fetch_service
from services import saved_voice_service
from services import stock_voice_service
from services import zonos3_speech_service

THADDEUS_SOUND = "English/Thaddeus_en-announcervoice_M_1.mp3"
THADDEUS_CODES = np.array([[1, 2, 3], [4, 5, 6]])
STAND_IN_SERVER_SCRIPT = ("import threading; print('ZONOS3 CUDA server ready on http://127.0.0.1:1', flush=True); "
                          "threading.Event().wait()")


def _load_voice_server():
    """Give me the module of the voice server's own program, read from its file as the voice server starts it: the name
    `model_server` is the tests' stand-in for mvs-sp here."""

    spec = importlib.util.spec_from_file_location("zonos3_cuda_server", config.PLAYBOOK_ROOT / "model_server" / "zonos3_cuda_server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


zonos3_cuda_server = _load_voice_server()


@contextlib.contextmanager
def _zonos3_settings_with(**update):
    """The ZONOS3-Mini settings with `update` set (snake_case field names) for the length of the block."""

    saved = config.settings.narration
    config.settings.narration = saved.model_copy(update={"zonos3": saved.zonos3.model_copy(update=update)})
    try:
        yield
    finally:
        config.settings.narration = saved


@contextlib.contextmanager
def _computer_with(backend: str):
    """`device_service.detect_device` answering that this computer runs its models on `backend`, for the block."""

    saved_detector = device_service.detect_device
    device_service.detect_device = lambda: HostDeviceSpec(backend=backend, torch_device=backend)
    try:
        yield
    finally:
        device_service.detect_device = saved_detector


def _build_default_voices_dir() -> Path:
    voices_dir = Path(tempfile.mkdtemp()) / "default_voices"
    sound_path = voices_dir / THADDEUS_SOUND
    sound_path.parent.mkdir(parents=True)
    sound_path.write_bytes(b"not a real mp3")
    np.save(file=sound_path.with_name("Thaddeus_en-announcervoice_M_1.codes.npy"), arr=THADDEUS_CODES)
    (voices_dir / "English" / "Silent_en-no-codes_M_1.mp3").write_bytes(b"a voice with no codes")

    return voices_dir


class _StandInSynthesizer:
    """ZONOS3 on the card, replaced: writes down every request and answers a quiet tone."""

    sample_rate = 44100

    def __init__(self) -> None:
        self.request_list: list[dict] = []

    def synthesize(self,
                   request: dict) -> np.ndarray:
        self.request_list.append(request)

        return 0.3 * np.sin(2 * np.pi * 220.0 * np.arange(self.sample_rate // 2) / self.sample_rate).astype(np.float32)

    def measure_peak_gb(self) -> float:
        return 1.5


def test_this_computer_runs_the_server_its_chip_can_and_no_other_computer_runs_none():
    with _computer_with(backend="mlx"):
        harness.check("a Mac with Apple silicon takes Zyphra's MLX server", zonos3_speech_service.find_backend() == "mlx")
    with _computer_with(backend="cuda"):
        harness.check("a computer with an NVIDIA card takes the program's CUDA server",
                      zonos3_speech_service.find_backend() == "cuda")
    with _computer_with(backend="cpu"):
        try:
            zonos3_speech_service.find_backend()
            harness.check("a computer with neither is refused", False, "it was served")
        except zonos3_speech_service.Zonos3Unavailable as refused:
            harness.check("a computer with neither is refused, saying what it needs",
                          "Apple silicon" in str(refused) and "NVIDIA" in str(refused), str(refused))


def test_a_line_on_an_nvidia_computer_starts_the_cuda_server_not_zyphras_mac_server_defect():
    # defect: on the Dell (an NVIDIA card) every ZONOS3-Mini line failed with "No module named 'uvicorn'", because the voice
    # server only ever started Zyphra's MLX server (`python -m zonos3_mlx`), which runs on Apple silicon only; now a computer
    # with an NVIDIA card starts the program's CUDA server and waits for its own ready line
    call_list: list[str] = []
    saved = (zonos3_speech_service.build_cuda_launch, zonos3_speech_service.build_mlx_launch,
             zonos3_speech_service.fetch_cuda_files_if_missing, zonos3_speech_service.fetch_files_if_missing,
             zonos3_speech_service.SERVER_LOG_PATH)
    stand_in_launch = ServerLaunchSettings(command=[sys.executable, "-u", "-c", STAND_IN_SERVER_SCRIPT], environment={},
                                           working_dir=Path(tempfile.mkdtemp()), ready_line=zonos3_speech_service.CUDA_READY_LINE)
    zonos3_speech_service.build_cuda_launch = lambda port: call_list.append("cuda launch") or stand_in_launch
    zonos3_speech_service.build_mlx_launch = lambda port: call_list.append("mlx launch") or stand_in_launch
    zonos3_speech_service.fetch_cuda_files_if_missing = lambda: call_list.append("cuda files")
    zonos3_speech_service.fetch_files_if_missing = lambda: call_list.append("mlx files")
    zonos3_speech_service.SERVER_LOG_PATH = Path(tempfile.mkdtemp()) / "zonos3-server.log"
    try:
        with _computer_with(backend="cuda"):
            url = zonos3_speech_service.find_server_url()
    finally:
        zonos3_speech_service.stop_server()
        (zonos3_speech_service.build_cuda_launch, zonos3_speech_service.build_mlx_launch,
         zonos3_speech_service.fetch_cuda_files_if_missing, zonos3_speech_service.fetch_files_if_missing,
         zonos3_speech_service.SERVER_LOG_PATH) = saved
    harness.check("the CUDA server's launch and files were used, in that order, and none of the Mac's",
                  call_list == ["cuda launch", "cuda files"], str(call_list))
    harness.check("the server's address is a local one", url.startswith("http://127.0.0.1:"), url)


def test_a_server_that_never_says_it_is_ready_is_refused_naming_its_log_and_the_setup_command():
    saved = (zonos3_speech_service.build_cuda_launch, zonos3_speech_service.fetch_cuda_files_if_missing,
             zonos3_speech_service.SERVER_LOG_PATH, zonos3_speech_service.SERVER_START_LIMIT_S)
    crash_launch = ServerLaunchSettings(command=[sys.executable, "-c", "print('No module named torch')"], environment={},
                                        working_dir=Path(tempfile.mkdtemp()), ready_line=zonos3_speech_service.CUDA_READY_LINE)
    zonos3_speech_service.build_cuda_launch = lambda port: crash_launch
    zonos3_speech_service.fetch_cuda_files_if_missing = lambda: None
    zonos3_speech_service.SERVER_LOG_PATH = Path(tempfile.mkdtemp()) / "zonos3-server.log"
    try:
        with _computer_with(backend="cuda"):
            zonos3_speech_service.find_server_url()
        harness.check("a server that ends without its ready line is refused", False, "it was served")
    except zonos3_speech_service.Zonos3Unavailable as refused:
        harness.check("the refusal names the log and the setup command",
                      "zonos3-server.log" in str(refused) and "setup_zonos3_cuda.py" in str(refused), str(refused))
    finally:
        zonos3_speech_service.stop_server()
        (zonos3_speech_service.build_cuda_launch, zonos3_speech_service.fetch_cuda_files_if_missing,
         zonos3_speech_service.SERVER_LOG_PATH, zonos3_speech_service.SERVER_START_LIMIT_S) = saved


def test_the_cuda_server_starts_in_the_python_that_holds_the_packages_and_finds_its_files_with_no_network():
    root = Path(tempfile.mkdtemp())
    python_path = root / "python.exe"
    python_path.write_bytes(b"")
    with _zonos3_settings_with(cuda_python=str(python_path), cuda_model_dir=str(root / "hf"), source_dir=str(root / "src")):
        launch = zonos3_speech_service.build_cuda_launch(port=8799)
        snapshot_dir = zonos3_speech_service.find_cuda_snapshot_dir()
    command = launch.command
    harness.check("the command runs the program's CUDA server script in that Python on the port",
                  command[:2] == [str(python_path), str(zonos3_speech_service.CUDA_SERVER_PATH)]
                  and command[command.index("--port") + 1] == "8799", str(command))
    harness.check("the model, the steering bundle and the stock voices are named from the cache and the source folders",
                  command[command.index("--lm-dir") + 1] == str(snapshot_dir / "lm" / "zonos3_mini")
                  and command[command.index("--steer-bundle") + 1].endswith("studio_bundle_mect60k_x10.json")
                  and command[command.index("--default-voices-dir") + 1] == str(root / "src" / "assets" / "default_voices"),
                  str(command))
    harness.check("the environment puts Zyphra's source on the path and the hub cache in the folder, offline",
                  launch.environment["PYTHONPATH"] == str(root / "src" / "model" / "src")
                  and launch.environment["HF_HUB_CACHE"] == str(root / "hf" / "hub")
                  and launch.environment["HF_HUB_OFFLINE"] == "1"
                  and launch.ready_line == zonos3_cuda_server.READY_LINE, str(launch.environment))
    harness.check("the snapshot folder is the release's, inside the hub's own folder layout",
                  snapshot_dir == root / "hf" / "hub" / "models--Zyphra--ZONOS3-Mini" / "snapshots"
                  / zonos3_speech_service.CUDA_REVISION, str(snapshot_dir))
    mlx_launch = zonos3_speech_service.build_mlx_launch(port=8798)
    harness.check("the Mac's launch is still Zyphra's MLX server", mlx_launch.command[1:3] == ["-m", "zonos3_mlx"]
                  and mlx_launch.ready_line == zonos3_speech_service.MLX_READY_LINE, str(mlx_launch.command))


def test_a_missing_python_for_the_cuda_server_is_said_before_ten_gigabytes_are_fetched():
    call_list: list[str] = []
    saved_fetch = zonos3_speech_service.fetch_cuda_files_if_missing
    zonos3_speech_service.fetch_cuda_files_if_missing = lambda: call_list.append("fetched")
    try:
        with _zonos3_settings_with(cuda_python="", cuda_model_dir=str(Path(tempfile.mkdtemp()) / "hf")), \
                _computer_with(backend="cuda"):
            try:
                zonos3_speech_service.find_server_url()
                harness.check("no Python is refused", False, "it was served")
            except zonos3_speech_service.Zonos3Unavailable as refused:
                harness.check("the refusal says which script makes the Python, and nothing was fetched",
                              "scripts/setup_zonos3_cuda.py" in str(refused) and call_list == [], f"{refused} {call_list}")
    finally:
        zonos3_speech_service.fetch_cuda_files_if_missing = saved_fetch


def test_the_cuda_files_are_fetched_into_a_hub_cache_once_and_a_second_call_fetches_nothing():
    fetched_list: list[str] = []
    archive_list: list[str] = []
    saved_fetch, saved_archive = model_fetch_service.fetch_file, model_fetch_service.fetch_archive
    root = Path(tempfile.mkdtemp())

    def fake_fetch_file(url: str,
                        target_path: Path,
                        header_argument_list: list[str]) -> None:
        fetched_list.append(url)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(b"x")

    def fake_fetch_archive(url: str,
                           target_dir: Path) -> None:
        archive_list.append(url)
        (target_dir / "model" / "src" / "zonos3").mkdir(parents=True)

    model_fetch_service.fetch_file, model_fetch_service.fetch_archive = fake_fetch_file, fake_fetch_archive
    try:
        with _zonos3_settings_with(cuda_model_dir=str(root / "hf"), source_dir=str(root / "src")):
            zonos3_speech_service.fetch_cuda_files_if_missing()
            first = list(fetched_list)
            fetched_list.clear()
            zonos3_speech_service.fetch_cuda_files_if_missing()
            snapshot_dir = zonos3_speech_service.find_cuda_snapshot_dir()
    finally:
        model_fetch_service.fetch_file, model_fetch_service.fetch_archive = saved_fetch, saved_archive
    revision = zonos3_speech_service.CUDA_REVISION
    harness.check("the 13 files of the pinned release come from the repository, the biggest first",
                  len(first) == 13 and first[0] == f"https://huggingface.co/Zyphra/ZONOS3-Mini/resolve/{revision}/autoencoder/generator.pt"
                  and first[3].endswith("/lm/zonos3_mini/model.pth"), str(first))
    harness.check("they lie at their repository paths in the snapshot folder, which the cache's `main` names",
                  (snapshot_dir / "lm" / "zonos3_mini" / "model.pth").is_file()
                  and (snapshot_dir.parents[1] / "refs" / "main").read_text(encoding="utf-8") == revision, str(snapshot_dir))
    harness.check("a second call fetches no file, and Zyphra's source is fetched once",
                  fetched_list == [] and len(archive_list) == 1, str((fetched_list, archive_list)))


def test_the_setup_script_makes_an_environment_and_installs_the_pinned_packages_into_it():
    script_path = config.PLAYBOOK_ROOT / "scripts" / "setup_zonos3_cuda.py"
    spec = importlib.util.spec_from_file_location("setup_zonos3_cuda", script_path)
    setup_script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(setup_script)
    venv_dir = Path(tempfile.mkdtemp()) / "venv"
    command_list = setup_script.build_install_command_list(venv_dir=venv_dir)
    venv_python = str(setup_script.find_venv_python(venv_dir=venv_dir))
    harness.check("the first command makes the environment and the next ones run in it",
                  command_list[0][1:] == ["-m", "venv", str(venv_dir)] and all(c[0] == venv_python for c in command_list[1:]),
                  str(command_list))
    requirements_file = config.PLAYBOOK_ROOT / "requirements" / "requirements-zonos3-cuda.txt"
    harness.check("the packages come from the program's requirements file for it",
                  command_list[2][-2:] == ["-r", str(requirements_file)], str(command_list[2]))
    requirement_text = requirements_file.read_text(encoding="utf-8")
    harness.check("torch is the build for CUDA from the PyTorch index, at the version ZONOS3's torchaudio pins",
                  "torch==2.9.1+cu128" in requirement_text and "torchaudio==2.9.1+cu128" in requirement_text
                  and "download.pytorch.org/whl/cu128" in requirement_text)


def test_a_stock_voice_gets_the_id_zyphras_mac_server_gives_it_and_the_program_knows():
    voices_dir = _build_default_voices_dir()
    codes_path_dict = zonos3_cuda_server.build_voice_codes_path_dict(default_voices_dir=voices_dir)
    thaddeus_id = stock_voice_service.find_stock_voice_id(engine="zonos3", voice="Thaddeus")
    harness.check("Thaddeus has the id the program's voice list gives him, and a sound with no codes has none",
                  list(codes_path_dict) == [thaddeus_id] == ["default_3c00e421e684f949"], str(codes_path_dict))
    harness.check("the server and the program wait for the same ready line",
                  zonos3_cuda_server.READY_LINE == zonos3_speech_service.CUDA_READY_LINE)


def test_the_cuda_server_speaks_the_request_the_mac_server_takes_with_the_moods_numbers():
    synthesizer = _StandInSynthesizer()
    voice = zonos3_cuda_server.ZonosVoice(synthesizer=synthesizer,
                                          voice_codes_path_dict=zonos3_cuda_server.build_voice_codes_path_dict(
                                              default_voices_dir=_build_default_voices_dir()))
    server = zonos3_cuda_server.Zonos3Server(address=("127.0.0.1", 0), voice=voice)
    saved_finder = zonos3_speech_service.find_server_url
    zonos3_speech_service.find_server_url = lambda: f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with contextlib.redirect_stdout(io.StringIO()), model_server_fakes.serving(server):
            samples, rate = zonos3_speech_service.speak_zonos3(request=SpeechRequest(engine="zonos3", voice="Thaddeus",
                                                                                     text="Hello there.", speed=1.0,
                                                                                     language="en", mood="sad"))
            announcer_samples, _ = zonos3_speech_service.speak_zonos3(request=SpeechRequest(
                engine="zonos3", voice="Thaddeus", text="Qwhen... three point six!", speed=1.0, language="en", mood="",
                controls={"delivery.loud": 4.0}, seed=52, control_spans=[{"start": 0, "end": 5, "controls": {"mood.arousal": 1.0}}]))
    finally:
        zonos3_speech_service.find_server_url = saved_finder
    first, second = synthesizer.request_list
    harness.check("the line comes back as the model's samples at its rate", rate == 44100 and len(samples) == 22050
                  and len(announcer_samples) == 22050, str((rate, len(samples))))
    harness.check("the model got the stock voice as its reference codes, the sad number, the program's seed and English text",
                  first["speaker_reference_codes"] == THADDEUS_CODES.tolist() and first["controls"] == {"emotions.sad": 5}
                  and first["seed"] == zonos3_speech_service.SEED and first["language"] == "en_us"
                  and "speaker_embedding_id" not in first and "format" not in first, str(first)[:300])
    harness.check("the announcer line's own numbers, seed and word spans reach the model beside the voice",
                  second["controls"] == {"delivery.loud": 4.0} and second["seed"] == 52
                  and second["control_spans"] == [{"start": 0, "end": 5, "controls": {"mood.arousal": 1.0}}]
                  and second["speaker_reference_codes"] == THADDEUS_CODES.tolist(), str(second)[:300])


def test_the_cuda_server_passes_a_copied_voice_on_and_refuses_a_voice_it_does_not_hold():
    synthesizer = _StandInSynthesizer()
    voice = zonos3_cuda_server.ZonosVoice(synthesizer=synthesizer, voice_codes_path_dict={})
    server = zonos3_cuda_server.Zonos3Server(address=("127.0.0.1", 0), voice=voice)
    url = f"http://127.0.0.1:{server.server_address[1]}/v2/generate"
    saved_dir = Path(tempfile.mkdtemp())
    saved_voice_service_dir = config.settings.narration
    config.settings.narration = saved_voice_service_dir.model_copy(update={"saved_voices_dir": str(saved_dir)})
    try:
        copy_voice = saved_voice_service.save_voice(name="Mum", file_name="mum.mp3", content=b"sound-bytes")
        copy_body = zonos3_speech_service.build_request_body(request=SpeechRequest(engine="zonos3", voice=copy_voice,
                                                                                   text="Hi.", speed=1.0, language="en",
                                                                                   mood="happy"))
        with contextlib.redirect_stdout(io.StringIO()), model_server_fakes.serving(server):
            reply = urllib.request.urlopen(urllib.request.Request(
                url=url, data=json.dumps(copy_body).encode("utf-8"), headers={"Content-Type": "application/json"}))
            harness.check("the copied voice is answered with a WAV", reply.status == 200 and reply.read()[:4] == b"RIFF")
            try:
                urllib.request.urlopen(urllib.request.Request(
                    url=url, data=json.dumps({"text": "Hi.", "speaker_embedding_id": "default_nobody"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"}))
                harness.check("a voice the server does not hold is refused", False, "it was served")
            except urllib.error.HTTPError as refused:
                harness.check("a voice the server does not hold is refused as a bad request, naming it",
                              refused.code == 400 and b"default_nobody" in refused.read(), str(refused.code))
    finally:
        config.settings.narration = saved_voice_service_dir
    request = synthesizer.request_list[0]
    harness.check("the saved sound and its copy mode went to the model as they were sent",
                  request["speaker_mode"] == "embedding" and "speaker_audio_base64" in request
                  and request["controls"] == {"emotions.happy": 3}, str(request)[:200])
