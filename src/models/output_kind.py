"""What a run makes: a narrated video, a video without a voice, one scene's animation, or one still image."""

from __future__ import annotations

VIDEO = "video"                                               # the narrated video, the default
SILENT = "silent"                                             # the same scenes with no voice; captions or none
ANIMATION = "animation"                                       # one scene's motion, no voice, MP4 or GIF
IMAGE = "image"                                               # one scene, exported as one PNG
OUTPUT_KINDS = (VIDEO, SILENT, ANIMATION, IMAGE)
DEFAULT_OUTPUT_KIND = VIDEO

# The endings `--output` may have for each kind; the first is the one a refusal names.
OUTPUT_SUFFIXES = {VIDEO: (".mp4",), SILENT: (".mp4",), ANIMATION: (".mp4", ".gif"), IMAGE: (".png",)}
# An ending that fits one kind only, so it names the kind by itself.
KIND_BY_SUFFIX = {".png": IMAGE, ".gif": ANIMATION}
# The asked length when `--duration` is not given; an image has no length.
DEFAULT_DURATION_S = {VIDEO: 90.0, SILENT: 90.0, ANIMATION: 12.0, IMAGE: 0.0}

GIF_FORMAT = "gif"                                            # phase 6's report `format` of an animation's GIF
MP4_FORMAT = "mp4"                                            # and of an animation's MP4

VOICED_KINDS = (VIDEO,)                                      # the kinds phase 3 speaks
NO_VOICE = "none"                                             # phase 3's file's `voice` when it spoke nothing
SINGLE_SCENE_KINDS = (ANIMATION, IMAGE)                       # planned as exactly one body scene
UNTIMED_SCRIPT_KINDS = (ANIMATION, IMAGE)                     # no script length is checked against a reading pace
