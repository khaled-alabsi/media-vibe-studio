"""Vidu S3 Avatar, the talking presenter mvs-sp offers beside FlashHead: it makes a face speak or sing with lip sync,
expressions and small head moves. A singer's clips are asked of it by name (`singer_clip_service`), and its record says where
it may be used.

Its licence allows commercial and free use only outside the European Union, the United Kingdom, the United States and
South Korea; the owner chose to add it with that condition written in its record."""

from __future__ import annotations

from models.server_model_spec import ServerModelSpec

TEXT_ENCODER_FOLDER = "t5gemma-9b-9b-prefixlm-it"              # the text encoder's folder in DeepBeepMeep/Vidu-S3
# the files Wan2GP loads for Vidu S3 Avatar Mini W4A8 (its models/vidu_s3/vidu_s3_handler.py and
# defaults/vidu_s3_avatar_mini_w4a8.json): the 4-bit model and refiner, the voice and video coders of Vidu S3, and the
# 4-bit text encoder with its tokenizer; LICENSE and NOTICE come with them
VIDU_FILE_PATTERNS = ("LICENSE", "NOTICE",
                      "vidu_s3_avatar_mini_w4a8.safetensors", "vidu_s3_avatar_mini_refiner_w4a8.safetensors",
                      "vidu_s3/vidu_s3_dac_encoder_fp32.safetensors", "vidu_s3/vidu_s3_lightvae_decoder_bf16.safetensors",
                      f"{TEXT_ENCODER_FOLDER}/{TEXT_ENCODER_FOLDER}_w4a8.safetensors",
                      *(f"{TEXT_ENCODER_FOLDER}/{name}" for name in ("config.json", "generation_config.json",
                                                                       "special_tokens_map.json", "tokenizer.json",
                                                                       "tokenizer.model", "tokenizer_config.json")))
# the two other repositories Wan2GP reads for it: Wan 2.1's voice encoder and Wan 2.2's video decoder
WAV2VEC_FILES = tuple(f"wav2vec/{name}" for name in ("config.json", "feature_extractor_config.json", "model.safetensors",
                                                     "preprocessor_config.json", "special_tokens_map.json",
                                                     "tokenizer_config.json", "vocab.json"))
HELPER_REPOSITORY_LIST = (("DeepBeepMeep/Wan2.1", WAV2VEC_FILES), ("DeepBeepMeep/Wan2.2", ("Wan2.2_VAE.safetensors",)))
# from the LICENSE of DeepBeepMeep/Vidu-S3 (Vidu S3 Community Model License Agreement): sections II, IV.2, IV.5 and
# Exhibit A item 13
VIDU_AVATAR_CONDITIONS = ("no use at all, free use included, in the European Union, the United Kingdom, the United States "
                          "or South Korea without a written authorization from Beijing Shengshu Technology; elsewhere "
                          "commercial use is free until the yearly revenue from products using it passes USD 1,000,000, "
                          "then a written authorization is needed; a commercial product shows \"Vidu S3\" on its interface")

VIDU_AVATAR_MODEL = ServerModelSpec(
    kind="presenter", name="vidu-s3-avatar", repository="DeepBeepMeep/Vidu-S3", file_patterns=VIDU_FILE_PATTERNS,
    does="a talking presenter: makes a face speak a narration with lip sync and small head moves, through Wan2GP "
         "(an NVIDIA card)",
    helper_repository_list=HELPER_REPOSITORY_LIST,
    full_name="Vidu S3 Avatar Mini (4-bit W4A8, run by Wan2GP)", maker="Beijing Shengshu Technology (Vidu)",
    licence="Vidu S3 Community Model License", conditions=VIDU_AVATAR_CONDITIONS, credit_line="Vidu S3")

__all__ = ["VIDU_AVATAR_CONDITIONS", "VIDU_AVATAR_MODEL"]
