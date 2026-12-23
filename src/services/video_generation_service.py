"""What a video shot may be: the two video models mvs-sp offers, the lengths and sizes they make, and the words every shot is told
to leave out. A shot is asked for by `video_generation_wire_service`, and the request's `model` picks one of two:

- Wan 2.1 VACE 1.3B (`wan2.1-vace-1.3b`): a shot from a text prompt and, when given, a picture of the person who stays the
  same person in the shot.
- Wan 2.1 text-to-video 1.3B (`wan2.1-t2v-1.3b`): a shot from a text prompt alone.

Measured on an RTX 5060 Ti 16 GB: a 5 s VACE shot of 480 x 832 took 13 minutes. The licences were read from the models' cards
(Apache 2.0 for both)."""

from __future__ import annotations

from models.server_model_spec import ServerModelSpec

__all__ = ["DEFAULT_NEGATIVE_PROMPT", "DEFAULT_SEED", "DEFAULT_SIZE", "MAX_SECONDS", "REFERENCE_MODEL_NAME_LIST", "VACE_MODEL",
           "VIDEO_MODEL_LIST", "WAN_TEXT_TO_VIDEO_MODEL", "calculate_frame_count", "parse_size"]

WAN2GP_REPOSITORY = "DeepBeepMeep/Wan2.1"                     # Wan2GP's own copy of Wan 2.1's weights
FRAMES_PER_SECOND = 16                                        # the rate Wan 2.1 makes its shots at
FRAME_STEP = 4                                                # Wan 2.1's frame count is a multiple of 4 plus 1
MAX_FRAMES = 81                                               # what the model was trained on: 5 seconds
MAX_SECONDS = (MAX_FRAMES - 1) / FRAMES_PER_SECOND
MIN_SIDE = 256
MAX_SIDE = 848                                                # the largest side Wan2GP offers for a 1.3B model
SIDE_STEP = 16                                                # a side is a multiple of 16
DEFAULT_NEGATIVE_PROMPT = ("text, letters, logo, subtitles, watermark, blurry, deformed hands, extra limbs, extra fingers, "
                           "distorted face")
# what both models' cards ask beyond their licence's name (the Apache 2.0 text is on each card)
WAN_CONDITIONS = ("the card says the maker claims no rights over what the model makes, and that you answer for your use "
                  "of it: nothing that breaks the law, harms people, spreads personal data or false information, or "
                  "targets vulnerable groups")
WAN_TEXT_FILES = ("wan2.1_text2video_1.3B_mbf16.safetensors", "models_t5_umt5-xxl-enc-quanto_int8.safetensors",
                  "Wan2.1_VAE.safetensors",
                  *(f"umt5-xxl/{name}" for name in ("special_tokens_map.json", "spiece.model", "tokenizer.json",
                                                    "tokenizer_config.json")))

VACE_MODEL = ServerModelSpec(
    kind="video", name="wan2.1-vace-1.3b", repository=WAN2GP_REPOSITORY,
    file_patterns=(*WAN_TEXT_FILES, "wan2.1_Vace_1_3B_module.safetensors"),
    does="Makes a shot of up to 5 seconds from a text prompt and a picture of a person who stays the same person in it; "
         "through Wan2GP (an NVIDIA card); about 13 minutes for 5 s at 480 x 832 on a 16 GB card",
    full_name="Wan 2.1 VACE 1.3B (with the Wan 2.1 text-to-video 1.3B base, 16-bit, and the 8-bit text encoder)",
    maker="Alibaba (Wan-AI)", licence="Apache 2.0", conditions=WAN_CONDITIONS, seconds_per_item=780)
WAN_TEXT_TO_VIDEO_MODEL = ServerModelSpec(
    kind="video", name="wan2.1-t2v-1.3b", repository=WAN2GP_REPOSITORY, file_patterns=WAN_TEXT_FILES,
    does="Makes a shot of up to 5 seconds from a text prompt; through Wan2GP (an NVIDIA card)",
    full_name="Wan 2.1 text-to-video 1.3B (16-bit, with the 8-bit text encoder)", maker="Alibaba (Wan-AI)",
    licence="Apache 2.0", conditions=WAN_CONDITIONS)
VIDEO_MODEL_LIST = [VACE_MODEL, WAN_TEXT_TO_VIDEO_MODEL]
REFERENCE_MODEL_NAME_LIST = [VACE_MODEL.name]                  # the video models that take a reference picture
DEFAULT_SIZE = "480x832"                                      # a tall shot, the size of the POC's shots
DEFAULT_SEED = 7                                              # the same request makes the same shot


def calculate_frame_count(seconds: float) -> int:
    """Give me the frames Wan 2.1 makes for a shot of `seconds`: the nearest count that is a multiple of 4 plus 1; ValueError
    when the shot is longer than the model makes or shorter than one frame."""

    if seconds <= 0 or seconds > MAX_SECONDS:
        raise ValueError(f"`seconds` must be more than 0 and at most {MAX_SECONDS:g}: the model makes {MAX_FRAMES} "
                         f"frames at {FRAMES_PER_SECOND} a second")
    steps = max(1, round(seconds * FRAMES_PER_SECOND / FRAME_STEP))

    return min(MAX_FRAMES, steps * FRAME_STEP + 1)


def parse_size(size: str) -> tuple[int, int]:
    """Give me `(width, height)` of a size written `480x832`; ValueError saying what is wrong when it is not a size the
    model makes."""

    width_text, separator, height_text = size.lower().partition("x")
    if not separator or not width_text.isdigit() or not height_text.isdigit():
        raise ValueError(f"`size` must be the width and the height as `480x832`, not {size!r}")
    width, height = int(width_text), int(height_text)
    for name, side in (("width", width), ("height", height)):
        if not MIN_SIDE <= side <= MAX_SIDE or side % SIDE_STEP:
            raise ValueError(f"the {name} {side} must be a multiple of {SIDE_STEP} from {MIN_SIDE} to {MAX_SIDE}")

    return width, height
