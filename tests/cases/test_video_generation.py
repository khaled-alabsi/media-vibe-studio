"""The video models of the model server, the host side: Wan 2.1 VACE 1.3B (a shot from words and a picture of the singer) and Wan
2.1 text-to-video 1.3B (a shot from words). Both run inside Wan2GP; here Wan2GP is the stand-in of test_vidu_avatar, which writes
a clip, so no model is loaded and nothing is downloaded. A test checks the settings Wan2GP is given, where it is told to find the
weights (the file or folder a request names first), the clip that comes back, and each model's record."""

from __future__ import annotations

import importlib
import json
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from cases import test_vidu_avatar
from models.video_generation_errors import VideoNotMadeError
from models.video_shot_request import VideoShotRequest
from services import model_facts_service
from services import server_model_service
from services import video_generation_service

VACE = video_generation_service.VACE_MODEL.name
TEXT_TO_VIDEO = video_generation_service.WAN_TEXT_TO_VIDEO_MODEL.name


class _Seams:
    """The video settings and the folder of the weights a test replaces, put back by `restore`."""

    def __init__(self,
                 wan2gp_dir: Path | None,
                 is_weights_found: bool = True) -> None:
        self.saved_settings = config.settings.video_models
        self.saved_finder = video_generation_service.models_folder_service.find_snapshot_dir
        self.weights_dir = Path(tempfile.mkdtemp())
        config.settings.video_models = self.saved_settings.model_copy(
            update={"wan2gp_dir": str(wan2gp_dir) if wan2gp_dir else "", "wan2gp_python": sys.executable if wan2gp_dir else ""})
        video_generation_service.models_folder_service.find_snapshot_dir = self.find_weights_dir
        self.is_weights_found = is_weights_found

    def find_weights_dir(self,
                         repository: str,
                         file_patterns: tuple[str, ...]) -> Path:
        if not self.is_weights_found:
            # the error the models folder's finder raises for a repository it does not hold
            raise importlib.import_module("huggingface_hub.errors").LocalEntryNotFoundError(
                f"{repository} is not in the models folder")

        return self.weights_dir

    def restore(self) -> None:
        config.settings.video_models = self.saved_settings
        video_generation_service.models_folder_service.find_snapshot_dir = self.saved_finder


def _build_shot(model: str = VACE,
                reference_path: Path | None = None,
                model_path: Path | None = None) -> VideoShotRequest:
    return VideoShotRequest(model=model, prompt="A woman sings at a neon bar.", negative_prompt="", seconds=5.0, width=480,
                            height=832, seed=21, reference_path=reference_path, model_path=model_path)


def test_the_settings_keys_the_docs_and_the_refusals_name_are_the_keys_the_settings_file_takes_defect():
    # Defect: a settings file written with `videoModels.wan2gpDir`, the key the refusal names, was refused as an extra key,
    # because the generated camel case of `wan2gp_dir` is `wan2GpDir`.
    # Fix: the two fields carry the alias `wan2gpDir` and `wan2gpPython` themselves.
    settings = config.Settings(**{"videoModels": {"wan2gpDir": "/wan2gp", "wan2gpPython": "/wan2gp/python"},
                                  "voiceSplit": {"python": "/demucs/python"},
                                  "providers": {"video": {"url": "http://a/v1"}, "voiceSplit": {"url": "http://b/v1"}}})
    harness.check("the video models' folder and Python are read by the names the docs give",
                  (settings.video_models.wan2gp_dir, settings.video_models.wan2gp_python) == ("/wan2gp", "/wan2gp/python"),
                  str(settings.video_models))
    harness.check("the voice split's Python and both servers' URLs are read",
                  settings.voice_split.python == "/demucs/python" and settings.providers.video.url == "http://a/v1"
                  and settings.providers.voice_split.url == "http://b/v1", str(settings.providers))
    unset = _Seams(wan2gp_dir=None)
    try:
        reason = video_generation_service.find_unavailable_reason()
    finally:
        unset.restore()
    harness.check("the refusal names the key a settings file takes", "videoModels.wan2gpDir" in reason, str(reason))


def test_a_shot_has_as_many_frames_as_wan_makes_and_a_size_it_makes():
    harness.check("5 s are the 81 frames the model was trained on", video_generation_service.calculate_frame_count(5.0) == 81,
                  str(video_generation_service.calculate_frame_count(5.0)))
    harness.check("2 s are 33 frames, a multiple of 4 plus 1", video_generation_service.calculate_frame_count(2.0) == 33,
                  str(video_generation_service.calculate_frame_count(2.0)))
    for name, seconds in (("longer than the model makes", 6.0), ("no length", 0)):
        try:
            video_generation_service.calculate_frame_count(seconds)
            harness.check(f"a shot with {name} is refused", False, "frames were counted")
        except ValueError as refused:
            harness.check(f"a shot with {name} is refused in words that give the limit", "at most 5" in str(refused), str(refused))
    harness.check("480x832 is a tall shot", video_generation_service.parse_size("480x832") == (480, 832), "480x832")
    for size in ("480", "480x", "100x832", "485x832", "480x2000", "wide"):
        try:
            video_generation_service.parse_size(size)
            harness.check(f"the size {size!r} is refused", False, "it was taken")
        except ValueError as refused:
            harness.check(f"the size {size!r} is refused in words", "size" in str(refused) or "multiple" in str(refused), str(refused))


def test_a_vace_shot_names_the_picture_and_cuts_it_out_and_a_text_shot_has_no_picture():
    picture = Path("singer.png")
    vace = video_generation_service.build_shot_settings(shot=_build_shot(reference_path=picture))
    harness.check("VACE's settings are the POC's: type, words, size, 81 frames, 30 steps, guidance 5, the seed",
                  vace["model_type"] == "vace_1.3B" and vace["resolution"] == "480x832" and vace["video_length"] == 81
                  and vace["num_inference_steps"] == 30 and vace["guidance_scale"] == 5 and vace["seed"] == 21
                  and vace["prompt"] == "A woman sings at a neon bar.", str(vace))
    harness.check("the picture is the reference, cut out of its background first",
                  vace["video_prompt_type"] == "I" and vace["image_refs"] == ["singer.png"]
                  and vace["remove_background_images_ref"] == 1, str(vace))
    harness.check("with no negative prompt the shot gets the one the owner's shots had",
                  "distorted face" in vace["negative_prompt"], vace["negative_prompt"])
    text = video_generation_service.build_shot_settings(shot=_build_shot(model=TEXT_TO_VIDEO))
    harness.check("the text-to-video shot is type t2v_1.3B with no reference", text["model_type"] == "t2v_1.3B"
                  and "image_refs" not in text and "video_prompt_type" not in text, str(text))


def test_a_shot_runs_wan2gp_with_the_weights_of_the_named_folder_first_and_the_models_folder_after():
    if not harness.has_model_packages("huggingface_hub"):
        return
    wan2gp_dir = test_vidu_avatar._build_stand_in_wan2gp()
    seams = _Seams(wan2gp_dir=wan2gp_dir)
    own_weights = Path(tempfile.mkdtemp())
    weights_file = own_weights / "wan2.1_Vace_1_3B_module.safetensors"
    weights_file.write_bytes(b"W")
    clip_path = Path(tempfile.mkdtemp()) / "shot.mp4"
    try:
        video_generation_service.make_video(shot=_build_shot(model_path=weights_file), clip_path=clip_path)
        weights_dir = seams.weights_dir
    finally:
        seams.restore()
    call = json.loads((wan2gp_dir / "calls.json").read_text(encoding="utf-8"))
    harness.check("the clip is Wan2GP's file, moved where the program asked", clip_path.read_bytes() == b"MP4", str(clip_path))
    harness.check("Wan2GP ran headless in its own folder: --process, --output-dir, --config and no download",
                  "--process" in call["arguments"] and "--output-dir" in call["arguments"] and call["wan2gp_offline"]
                  and call["offline"] == "1" and Path(call["cwd"]).resolve() == wan2gp_dir.resolve(), str(call["arguments"]))
    harness.check("it was given the shot's settings", call["settings"]["model_type"] == "vace_1.3B"
                  and call["settings"]["seed"] == 21, str(call["settings"]))
    harness.check("it looks for weights first in the folder of the file the request named, then in the models folder's copy",
                  [Path(folder).resolve() for folder in call["wgp_config"]["checkpoints_paths"]]
                  == [own_weights.resolve(), weights_dir.resolve()], str(call["wgp_config"]["checkpoints_paths"]))


def test_a_shot_with_no_weights_anywhere_says_which_command_installs_them_and_a_named_path_needs_no_install():
    if not harness.has_model_packages("huggingface_hub"):
        return
    wan2gp_dir = test_vidu_avatar._build_stand_in_wan2gp()
    seams = _Seams(wan2gp_dir=wan2gp_dir, is_weights_found=False)
    clip_path = Path(tempfile.mkdtemp()) / "shot.mp4"
    own_weights = Path(tempfile.mkdtemp())
    try:
        try:
            video_generation_service.make_video(shot=_build_shot(), clip_path=clip_path)
            harness.check("no weights raise", False, "a clip was made")
        except VideoNotMadeError as refused:
            harness.check("the refusal names the repository and the setup command",
                          "DeepBeepMeep/Wan2.1" in str(refused) and "mvs setup-model-server" in str(refused), str(refused))
        video_generation_service.make_video(shot=_build_shot(model_path=own_weights), clip_path=clip_path)
    finally:
        seams.restore()
    harness.check("a request that names a folder of weights makes the shot without the models folder", clip_path.is_file(), str(clip_path))


def test_a_wan2gp_that_fails_is_a_video_not_made_with_its_last_words_and_one_that_is_not_set_up_says_which_setting():
    wan2gp_dir = test_vidu_avatar._build_stand_in_wan2gp()
    (wan2gp_dir / "fail-run").write_text("", encoding="utf-8")
    seams = _Seams(wan2gp_dir=wan2gp_dir)
    clip_path = Path(tempfile.mkdtemp()) / "shot.mp4"
    try:
        try:
            video_generation_service.make_video(shot=_build_shot(), clip_path=clip_path)
            harness.check("a failed Wan2GP raises", False, "a clip was made")
        except VideoNotMadeError as refused:
            harness.check("the refusal names the model and carries Wan2GP's last words",
                          VACE in str(refused) and "CUDA out of memory" in str(refused), str(refused))
    finally:
        seams.restore()
    unset = _Seams(wan2gp_dir=None)
    try:
        reason = video_generation_service.find_unavailable_reason()
        try:
            video_generation_service.make_video(shot=_build_shot(), clip_path=clip_path)
            harness.check("a machine without Wan2GP raises", False, "a clip was made")
        except VideoNotMadeError as refused:
            harness.check("the refusal is the reason the list gives, naming the setting",
                          str(refused) == reason and "videoModels.wan2gpDir" in reason, str(refused))
    finally:
        unset.restore()


def test_each_video_model_is_listed_with_its_licence_its_conditions_and_the_files_the_setup_installs():
    spec_list = [spec for spec in server_model_service.list_server_models() if spec.kind == "video"]
    harness.check("the setup lists the two video models", [spec.name for spec in spec_list] == [VACE, TEXT_TO_VIDEO],
                  str([spec.name for spec in spec_list]))
    for spec in spec_list:
        facts = model_facts_service.describe_model(model_id=spec.name)
        harness.check(f"{spec.name} is Apache 2.0, from its model card, with the conditions the card names",
                      facts["licence"] == "Apache 2.0" and "claims no rights" in facts["details"]["conditions"]
                      and facts["details"]["max_seconds"] == 5.0 and facts["kind"] == "video", str(facts))
    harness.check("only VACE loads the VACE module", any("Vace_1_3B_module" in pattern for pattern in spec_list[0].file_patterns)
                  and not any("Vace" in pattern for pattern in spec_list[1].file_patterns), str(spec_list[0].file_patterns))
    harness.check("both come from Wan2GP's copy of Wan 2.1, with the text encoder and the picture coder",
                  all(spec.repository == "DeepBeepMeep/Wan2.1" and "Wan2.1_VAE.safetensors" in spec.file_patterns
                      for spec in spec_list), str([spec.repository for spec in spec_list]))
    vidu = model_facts_service.describe_model(model_id="vidu-s3-avatar")
    for region in ("European Union", "United Kingdom", "United States", "South Korea"):
        harness.check(f"Vidu's record bans {region}", region in vidu["details"]["conditions"], str(vidu["details"]))
