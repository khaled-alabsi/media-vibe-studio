"""The image models a made picture comes from (listed in `image-models.json`), what a picture needs of one, what the
machine holds when one is chosen, and the picture made."""

from __future__ import annotations

from dataclasses import dataclass

# how a model is run: a diffusers pipeline, Apple's MLX through mflux, or Ideogram's own `ideogram4` package
RUNNER_LIST = ("diffusers", "mflux", "ideogram")
DRAWS_LIST = ("one-thing", "scene")              # one thing on its own, or a whole scene with several things


@dataclass(frozen=True)
class ImageModelSpec:
    """One text-to-image model: how it runs, where it comes from, what it can draw and what it takes on the GPU."""

    name: str                           # its short name in a cached file's name and in settings: `klein`, `iris`
    runner: str                         # one of RUNNER_LIST
    repository: str                     # its Hugging Face repository
    file_patterns: tuple[str, ...]      # the files it loads, fetched by `mvs fetch-assets`
    pipeline_class: str                 # diffusers: the pipeline that loads it; mflux: empty
    extra_module: str                   # diffusers: a module imported before it loads (`sdnq` for 4-bit weights)
    gpu_dtype: str                      # diffusers: the torch dtype on the GPU; the CPU always uses float32
    mflux_command: str                  # mflux: the command that draws with it (`mflux-generate-iris`)
    mflux_base_model: str               # mflux: the model family the command is told (`iris-3b`)
    steps: int
    guidance: float
    side_px: int                        # the square size it draws well at; smaller pictures are drawn at it and shrunk
    gpu_memory_gb: float | None         # its peak memory on the GPU, measured; None: not measured on the owner's Mac
    can_run_on_cpu: bool
    seconds_per_picture: float | None   # measured on the owner's Mac at side_px, model load included; None: not measured there
    quality: float                      # higher draws better; the best model a picture can use is tried first
    draws: tuple[str, ...]              # what it draws well, of DRAWS_LIST
    can_take_reference_picture: bool    # keeps a person or thing from a given picture in a new picture
    can_draw_transparent: bool          # gives a picture with a see-through background by itself
    licence: str
    credit: str                         # the line shown on screen under a picture it made
    cuda_repository: str                # the repository of the build a machine with an NVIDIA card loads; empty: `repository`
    conditions: str                     # what the licence asks beyond its name (a revenue limit, a notice); empty: none
    is_gated: bool                      # Hugging Face hands its files only to a token whose owner accepted the licence
    follows_reference_size: bool        # an edit asked with no size comes back at the size of the first reference picture


@dataclass(frozen=True)
class PictureNeedRequest:
    """What one picture asks of the model that draws it."""

    draws: str                          # one of DRAWS_LIST
    needs_reference_picture: bool = False


@dataclass(frozen=True)
class GeneratedPictureResult:
    """A made picture's cut-out file and its credit line."""

    path: str
    credit: str
