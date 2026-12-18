"""What this machine can do for the server: one function per kind of model, set only for a kind the server serves. A kind
left out has no route, and `GET /v1/models` does not list it. A model in `missing_model_name_list` is one the server
serves but this machine has not installed: it is not listed unless the request says `installed=all`, and a request
naming it is answered HTTP 503."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from model_server.idle_unloader import IdlePolicy
from model_server.idle_unloader import ModelUseClock
from model_server.model_residency import ModelResidencySpec
from models.picture_request import PictureRequest
from models.speech_request import SpeechRequest
from models.video_shot_request import VideoShotRequest


@dataclass(frozen=True)
class HostHandles:
    speech_engine_name_list: list[str] = field(default_factory=list)          # the voices that can speak
    speak: Callable[[SpeechRequest], tuple[np.ndarray, int]] | None = None    # samples and their rate for one animation
    transcribe: Callable[[bytes, str], str] | None = None                      # recording and language ("" finds it) to words
    transcribe_words: Callable[[bytes, str], dict] | None = None               # the same with word times: the verbose JSON document
    transcription_model_name: str = ""                                       # what `GET /v1/models` calls the transcriber
    picture_model_name_list: list[str] = field(default_factory=list)          # the image models that can draw
    reference_model_name_list: list[str] = field(default_factory=list)        # of those, the ones that take reference pictures
    draw_picture: Callable[[PictureRequest], Image.Image] | None = None       # one picture for a request
    make_clip: Callable[[str, Path, Path, Path, str], None] | None = None      # model, face, narration, where the clip goes, prompt
    presenter_model_name_list: list[str] = field(default_factory=list)        # the presenter models, the first is the default
    video_model_name_list: list[str] = field(default_factory=list)            # the video models that make a shot from words
    make_video: Callable[[VideoShotRequest, Path], None] | None = None         # a shot's request and where its clip goes
    audio_separation_model_name: str = ""                                      # what `GET /v1/models` calls the voice splitter
    split_voice: Callable[[bytes, str], bytes] | None = None                   # a song's bytes and a part to the part's WAV
    list_voices: Callable[[], list[dict]] | None = None                        # the stock voices and the saved sounds
    save_voice: Callable[[str, str, bytes], str] | None = None                 # name, file name and sound; gives `clone:<name>`
    voice_describing_model_name: str = ""                                      # the model that makes a voice from a description
    describe_voice: Callable[[str], bytes] | None = None                       # a description to a WAV of the voice it describes
    background_removal_model_name: str = ""                                    # what `GET /v1/models` calls the background remover
    remove_background: Callable[[bytes], Image.Image] | None = None           # a picture's bytes to its cut-out, background clear
    upscale_model_name: str = ""                                               # what `GET /v1/models` calls the photo enlarger
    upscale: Callable[[bytes], Image.Image] | None = None                      # a photo's bytes to the photo four times as large
    pointing_model_name: str = ""                                              # what `GET /v1/models` calls the pointer
    find_points: Callable[[bytes, str], list[dict]] | None = None             # a picture and a sentence to `{"label", "x", "y"}` points
    svg_drawing_model_name: str = ""                                           # what `GET /v1/models` calls the SVG drawer
    draw_svg: Callable[[bytes], str] | None = None                             # a picture's bytes to its SVG drawing's text
    music_model_name_list: list[str] = field(default_factory=list)            # the music models, the first is the request's default
    make_music: Callable[[str, str, float], tuple[np.ndarray, int]] | None = None   # model, description, seconds to samples, rate
    # a model's id to why this machine cannot run it, in plain words, or None when it can (a model not installed is not asked)
    find_unavailable_reason: Callable[[str], str | None] | None = None
    missing_model_name_list: list[str] = field(default_factory=list)          # models it serves that this machine lacks
    # a model's id to what is known of it (its name, maker, repository, licence, size, ...), None for an id it does not know
    describe_model: Callable[[str], dict | None] | None = None
    # a model's id to what the server can do about its place in memory; a model with no entry cannot be loaded or freed
    residency_dict: dict[str, ModelResidencySpec] = field(default_factory=dict)
    # how long an unused model stays in memory (the settings file's `modelServer`); None: a model is never freed for it
    idle_policy: IdlePolicy | None = None
    use_clock: ModelUseClock = field(default_factory=ModelUseClock)       # when each model was last used
