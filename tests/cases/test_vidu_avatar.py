"""The talking presenter made by Vidu S3 Avatar on the model server: the host side. Vidu S3 Avatar runs inside Wan2GP, in
Wan2GP's own Python environment; here Wan2GP is a stand-in that writes a clip, so no model is loaded and nothing is
downloaded. What a test checks is the settings Wan2GP is given, where it is told to find the weights, the clip that comes
back, and why Vidu S3 Avatar cannot run on a machine that lacks Wan2GP."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from models.presenter_errors import PresenterNotMade
from services import presenter_service
from services import server_model_service
from services import vidu_avatar_service

VIDU = vidu_avatar_service.VIDU_AVATAR_MODEL.name
SPEECH_SECONDS = 2.0                                          # the stand-in narration's length
SPEECH_RATE = 24000                                           # Kokoro's sample rate, the narration's usual rate
# 2.0 s at Vidu's 24 frames a second is 48 frames; Wan2GP takes the head frame and then chunks of 12, so 13 + 12 * 3
FRAMES_FOR_TWO_SECONDS = 49
# a stand-in for Wan2GP's `wgp.py`, as the real one starts: with no `wgp_config.json` in its `--config` folder it writes
# its whole default config there first; a settings file that does not exist ends it with an error; a config with no
# `attention_mode` stops it with a KeyError. Then it writes what it was given (its arguments, its folder, the download
# switches, the settings file and the config file) to `calls.json` beside it and a clip into `--output-dir`, or fails
# when its folder holds a file named `fail-run`
STAND_IN_WGP_TEXT = """import json, os, sys
from pathlib import Path
folder = Path(__file__).parent
arguments = sys.argv[1:]
config_path = Path(arguments[arguments.index("--config") + 1]) / "wgp_config.json"
if not config_path.is_file():
    config_path.write_text(json.dumps({"attention_mode": "auto", "profile": 3, "checkpoints_paths": ["ckpts", "."]}),
                           encoding="utf-8")
settings_path = Path(arguments[arguments.index("--process") + 1])
if not settings_path.is_file():
    print(f"[ERROR] File not found: {settings_path}")
    sys.exit(1)
wgp_config = json.loads(config_path.read_text(encoding="utf-8"))
wgp_config["attention_mode"]
settings = json.loads(settings_path.read_text(encoding="utf-8"))
(folder / "calls.json").write_text(json.dumps({"script": sys.argv[0], "arguments": arguments, "cwd": os.getcwd(),
                                                "wan2gp_offline": "--offline" in arguments,
                                                "offline": os.environ.get("HF_HUB_OFFLINE"), "settings": settings,
                                                "wgp_config": wgp_config}), encoding="utf-8")
if (folder / "fail-run").exists():
    print("loading the model", file=sys.stderr)
    print("torch.OutOfMemoryError: CUDA out of memory", file=sys.stderr)
    sys.exit(1)
output_dir = Path(arguments[arguments.index("--output-dir") + 1])
output_dir.mkdir(parents=True, exist_ok=True)
(output_dir / "2026-12-14-12h00m00s_seed7_She looks.mp4").write_bytes(b"MP4")
"""


class _Seams:
    """The presenter settings and the folders of the weights a test replaces, put back by `restore`."""

    def __init__(self,
                 wan2gp_dir: Path,
                 wan2gp_python: str = sys.executable) -> None:
        self.saved_presenter = config.settings.presenter
        self.saved_finder = vidu_avatar_service._find_snapshot_dir
        self.weights_root = Path(tempfile.mkdtemp())
        config.settings.presenter = self.saved_presenter.model_copy(update={"wan2gp_dir": str(wan2gp_dir),
                                                                            "wan2gp_python": wan2gp_python})
        vidu_avatar_service._find_snapshot_dir = self.find_weights_dir

    def find_weights_dir(self,
                         repository: str,
                         file_patterns: tuple[str, ...]) -> Path:
        weights_dir = self.weights_root / repository.replace("/", "--")
        weights_dir.mkdir(exist_ok=True)

        return weights_dir

    def restore(self) -> None:
        config.settings.presenter = self.saved_presenter
        vidu_avatar_service._find_snapshot_dir = self.saved_finder


def _build_stand_in_wan2gp(has_own_config: bool = True) -> Path:
    """Give me a folder that looks like Wan2GP to the program: its `wgp.py` (the stand-in) and, unless it was never
    started, its own `wgp_config.json`."""

    wan2gp_dir = Path(tempfile.mkdtemp())
    (wan2gp_dir / "wgp.py").write_text(STAND_IN_WGP_TEXT, encoding="utf-8")
    if has_own_config:
        (wan2gp_dir / "wgp_config.json").write_text(json.dumps({"attention_mode": "sage2", "profile": 4,
                                                                "checkpoints_paths": ["ckpts", "."]}), encoding="utf-8")

    return wan2gp_dir


def _build_face_and_voice() -> tuple[Path, Path, Path]:
    folder = Path(tempfile.mkdtemp())
    face_path, audio_path = folder / "face.png", folder / "voice.wav"
    face_path.write_bytes(b"PNG")
    silence = np.zeros(int(SPEECH_SECONDS * SPEECH_RATE), dtype=np.float32)
    soundfile.write(file=str(audio_path), data=silence, samplerate=SPEECH_RATE, subtype="PCM_16")

    return face_path, audio_path, folder / "clip.mp4"


def test_a_vidu_clip_runs_wan2gp_on_the_face_and_the_voice_with_the_weights_of_the_models_folder_and_no_download():
    wan2gp_dir = _build_stand_in_wan2gp()
    face_path, audio_path, clip_path = _build_face_and_voice()
    seams = _Seams(wan2gp_dir=wan2gp_dir)
    try:
        presenter_service.make_clip_here(model=VIDU, face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                          prompt="")
        weights_dir_list = [str(seams.find_weights_dir(repository=repository, file_patterns=()))
                            for repository in ("DeepBeepMeep/Vidu-S3", "DeepBeepMeep/Wan2.1", "DeepBeepMeep/Wan2.2")]
    finally:
        seams.restore()
    call = json.loads((wan2gp_dir / "calls.json").read_text(encoding="utf-8"))
    settings, arguments = call["settings"], call["arguments"]
    harness.check("the clip is the file Wan2GP wrote", clip_path.read_bytes() == b"MP4", str(clip_path))
    harness.check("Wan2GP runs its own wgp.py, headless, in its own folder", call["script"] == "wgp.py"
                  and "--process" in arguments and Path(call["cwd"]).resolve() == wan2gp_dir.resolve(), str(call))
    harness.check("Wan2GP may download nothing: a missing file fails instead of being fetched",
                  call["offline"] == "1" and call["wan2gp_offline"], str(call))
    harness.check("the settings name Vidu S3 Avatar Mini in 4 bits with the 4-bit text encoder",
                  settings["model_type"] == "vidu_s3_avatar_mini_w4a8" and settings["config"] == "w4a8", str(settings))
    harness.check("the face is the first frame and the narration drives it",
                  settings["image_start"] == str(face_path.resolve()) and settings["audio_guide"] == str(audio_path.resolve())
                  and settings["image_prompt_type"] == "S" and settings["audio_prompt_type"] == "A", str(settings))
    harness.check("the clip is as long as the narration: 2.0 s give 49 frames at 24 a second",
                  settings["video_length"] == FRAMES_FOR_TWO_SECONDS, str(settings["video_length"]))
    harness.check("it is drawn with the measured settings: 544 x 960, 3 steps, guidance 1, seed 7",
                  (settings["resolution"], settings["num_inference_steps"], settings["guidance_scale"], settings["seed"])
                  == ("544x960", 3, 1, 7), str(settings))
    harness.check("Wan2GP finds the weights in the models folder of each of the three repositories, in that order",
                  call["wgp_config"]["checkpoints_paths"] == weights_dir_list, str(call["wgp_config"]))
    harness.check("the rest of Wan2GP's own settings are kept", call["wgp_config"]["profile"] == 4, str(call["wgp_config"]))


def test_a_wan2gp_never_started_gets_its_own_whole_default_config_with_the_weights_folders_defect():
    # Defect: on a freshly installed Wan2GP, which has no wgp_config.json until its first start, the clip stopped after
    # 2 minutes with KeyError 'attention_mode', because the config the entry gave it held only `checkpoints_paths`.
    # Fix: the entry lets Wan2GP write its whole default config first, then adds the weights' folders to it.
    wan2gp_dir = _build_stand_in_wan2gp(has_own_config=False)
    face_path, audio_path, clip_path = _build_face_and_voice()
    seams = _Seams(wan2gp_dir=wan2gp_dir)
    try:
        presenter_service.make_clip_here(model=VIDU, face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                          prompt="")
        weights_dir_list = [str(seams.find_weights_dir(repository=repository, file_patterns=()))
                            for repository in ("DeepBeepMeep/Vidu-S3", "DeepBeepMeep/Wan2.1", "DeepBeepMeep/Wan2.2")]
    finally:
        seams.restore()
    call = json.loads((wan2gp_dir / "calls.json").read_text(encoding="utf-8"))
    harness.check("the clip is made", clip_path.read_bytes() == b"MP4", str(clip_path))
    harness.check("Wan2GP got its own defaults and the models folder's weights",
                  call["wgp_config"]["attention_mode"] == "auto" and call["wgp_config"]["profile"] == 3
                  and call["wgp_config"]["checkpoints_paths"] == weights_dir_list, str(call["wgp_config"]))
    harness.check("Wan2GP's own folder gets no config written by the program",
                  not (wan2gp_dir / "wgp_config.json").exists(), str(list(wan2gp_dir.iterdir())))


def test_a_vidu_clip_wan2gp_fails_is_a_presenter_not_made_with_its_last_words_and_no_clip():
    wan2gp_dir = _build_stand_in_wan2gp()
    (wan2gp_dir / "fail-run").write_text("", encoding="utf-8")
    face_path, audio_path, clip_path = _build_face_and_voice()
    seams = _Seams(wan2gp_dir=wan2gp_dir)
    try:
        try:
            presenter_service.make_clip_here(model=VIDU, face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                          prompt="")
            harness.check("a failed Wan2GP raises", False, "a clip was made")
        except PresenterNotMade as refused:
            harness.check("the refusal names Vidu S3 Avatar and carries Wan2GP's last words",
                          "Vidu S3 Avatar" in str(refused) and "CUDA out of memory" in str(refused), str(refused))
    finally:
        seams.restore()
    harness.check("no clip is written", not clip_path.exists(), str(clip_path))


def test_vidu_says_in_plain_words_which_setting_it_lacks_and_none_when_wan2gp_is_set_up():
    wan2gp_dir = _build_stand_in_wan2gp()
    empty_dir = Path(tempfile.mkdtemp())
    reason_dict = {}
    for case, directory, python in (("no folder", "", sys.executable), ("a folder with no wgp.py", str(empty_dir),
                                                                         sys.executable),
                                    ("no Python", str(wan2gp_dir), ""), ("set up", str(wan2gp_dir), sys.executable)):
        seams = _Seams(wan2gp_dir=Path(directory) if directory else Path(""), wan2gp_python=python)
        config.settings.presenter = config.settings.presenter.model_copy(update={"wan2gp_dir": directory})
        try:
            reason_dict[case] = vidu_avatar_service.find_unavailable_reason()
        finally:
            seams.restore()
    harness.check("with no folder the reason names the setting presenter.wan2gpDir",
                  "presenter.wan2gpDir" in str(reason_dict["no folder"]), str(reason_dict))
    harness.check("a folder that is not Wan2GP is named with the file it lacks",
                  "wgp.py" in str(reason_dict["a folder with no wgp.py"]), str(reason_dict))
    harness.check("with no Python the reason names the setting presenter.wan2gpPython",
                  "presenter.wan2gpPython" in str(reason_dict["no Python"]), str(reason_dict))
    harness.check("set up, it can run", reason_dict["set up"] is None, str(reason_dict))


def test_vidu_is_a_presenter_model_the_setup_installs_with_its_licence_conditions_and_its_credit():
    model = vidu_avatar_service.VIDU_AVATAR_MODEL
    harness.check("the setup lists it", model in server_model_service.list_server_models(platform_name="win32")
                  and model in server_model_service.list_server_models(platform_name="darwin"), model.name)
    harness.check("it is a presenter model from DeepBeepMeep/Vidu-S3",
                  (model.kind, model.repository) == ("presenter", "DeepBeepMeep/Vidu-S3"), str(model))
    harness.check("it installs the 4-bit model, its 4-bit refiner and the 4-bit text encoder, and no other build",
                  {"vidu_s3_avatar_mini_w4a8.safetensors", "vidu_s3_avatar_mini_refiner_w4a8.safetensors",
                   "t5gemma-9b-9b-prefixlm-it/t5gemma-9b-9b-prefixlm-it_w4a8.safetensors"} <= set(model.file_patterns)
                  and not any("bf16.safetensors" in pattern or "int8" in pattern or "nvfp4" in pattern
                              or "editing" in pattern for pattern in model.file_patterns
                              if pattern != "vidu_s3/vidu_s3_lightvae_decoder_bf16.safetensors"),
                  str(model.file_patterns))
    helper_dict = dict(model.helper_repository_list)
    harness.check("it installs Wan 2.1's voice encoder and Wan 2.2's video decoder with it",
                  set(helper_dict) == {"DeepBeepMeep/Wan2.1", "DeepBeepMeep/Wan2.2"}
                  and "wav2vec/model.safetensors" in helper_dict["DeepBeepMeep/Wan2.1"]
                  and helper_dict["DeepBeepMeep/Wan2.2"] == ("Wan2.2_VAE.safetensors",), str(helper_dict))
    harness.check("its record says the licence, the countries where it may not be used and the revenue limit",
                  model.licence == "Vidu S3 Community Model License"
                  and all(place in model.conditions for place in ("European Union", "United Kingdom", "United States",
                                                                  "South Korea"))
                  and "USD 1,000,000" in model.conditions, model.conditions)
    harness.check("a product that uses it shows \"Vidu S3\"", model.credit_line == "Vidu S3", model.credit_line)


def test_every_program_call_of_vidu_reads_its_output_as_utf_8_defect():
    # Defect: on PC-2 (Windows) the entry script read Wan2GP's output with the system's cp1252 code page, and a reader
    # thread crashed with UnicodeDecodeError on Wan2GP's own characters, so a failure's last words would be lost.
    # Fix: every subprocess call of the Vidu code names encoding="utf-8" with errors="replace". This Mac reads UTF-8 by
    # default, so the test reads the calls in the source.
    call_list = []
    for source_path in (vidu_avatar_service.ENTRY_PATH, Path(vidu_avatar_service.__file__)):
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        call_list.extend((source_path.name, node) for node in ast.walk(tree) if isinstance(node, ast.Call)
                         and isinstance(node.func, ast.Attribute) and node.func.attr == "run"
                         and isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess")
    wanted_keyword_set = {("encoding", "utf-8"), ("errors", "replace")}
    bad_call_list = []
    for name, node in call_list:
        keyword_set = {(keyword.arg, getattr(keyword.value, "value", None)) for keyword in node.keywords}
        if not wanted_keyword_set <= keyword_set:
            bad_call_list.append((name, node.lineno))
    harness.check("the Vidu code starts programs", len(call_list) == 3, str(len(call_list)))
    harness.check("each of them reads its output as UTF-8 and never crashes on a character", bad_call_list == [],
                  str(bad_call_list))


def test_a_presenter_model_the_program_does_not_know_is_refused_by_name():
    face_path, audio_path, clip_path = _build_face_and_voice()
    try:
        presenter_service.make_clip_here(model="hallo", face_path=face_path, audio_path=audio_path, clip_path=clip_path,
                                          prompt="")
        harness.check("an unknown model raises", False, "a clip was made")
    except PresenterNotMade as refused:
        harness.check("the refusal names the model and the ones there are", "'hallo'" in str(refused)
                      and "flashhead" in str(refused) and VIDU in str(refused), str(refused))
