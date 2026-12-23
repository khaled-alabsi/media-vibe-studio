"""Vidu S3 Avatar's record, the presenter mvs-sp offers beside FlashHead: its files, its licence, the places where it may not be
used and the credit it asks for."""

from __future__ import annotations

from support import harness

from services import vidu_avatar_service


def test_vidu_is_a_presenter_model_with_its_licence_conditions_and_its_credit():
    model = vidu_avatar_service.VIDU_AVATAR_MODEL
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
