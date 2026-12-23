"""The video models of the model server as the program knows them: Wan 2.1 VACE 1.3B (a shot from words and a picture of the singer)
and Wan 2.1 text-to-video 1.3B (a shot from words). A test checks the lengths and sizes a shot may have, the settings' names, and
each model's record."""

from __future__ import annotations

from support import harness

import config
from services import video_generation_service


def test_the_settings_keys_the_docs_name_are_the_keys_the_settings_file_takes_defect():
    # Defect: a settings file written with `videoModels.wan2gpDir`, the key the docs name, was refused as an extra key,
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


def test_each_video_model_names_its_licence_its_conditions_and_its_files():
    spec_list = [video_generation_service.VACE_MODEL, video_generation_service.WAN_TEXT_TO_VIDEO_MODEL]
    for spec in spec_list:
        harness.check(f"{spec.name} is Apache 2.0, from its model card, with the conditions the card names",
                      spec.licence == "Apache 2.0" and "claims no rights" in spec.conditions and spec.kind == "video", str(spec))
    harness.check("only VACE loads the VACE module", any("Vace_1_3B_module" in pattern for pattern in spec_list[0].file_patterns)
                  and not any("Vace" in pattern for pattern in spec_list[1].file_patterns), str(spec_list[0].file_patterns))
    harness.check("both come from Wan2GP's copy of Wan 2.1, with the text encoder and the picture coder",
                  all(spec.repository == "DeepBeepMeep/Wan2.1" and "Wan2.1_VAE.safetensors" in spec.file_patterns
                      for spec in spec_list), str([spec.repository for spec in spec_list]))
