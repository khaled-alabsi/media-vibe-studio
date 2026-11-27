"""This Mac's LM Studio: which language models it holds, and the swap that frees the GPU for an image model: the
models are unloaded, the picture is drawn, and the models are loaded again as they were."""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from models.loaded_language_model import LoadedLanguageModel

__all__ = ["free_gpu", "read_loaded_models", "set_command_runner"]

LMS_PATH = Path.home() / ".lmstudio" / "bin" / "lms"
COMMAND_TIMEOUT_S = 60
LOAD_TIMEOUT_S = 900                             # loading the 19 GB model took minutes when the disk cache was cold
_PAUSE_AFTER_UNLOAD_S = 3.0                      # the GPU's memory is handed back a moment after the unload


def _run_command(arguments: list[str],
                 timeout_s: int) -> subprocess.CompletedProcess:
    return subprocess.run(arguments, capture_output=True, text=True, timeout=timeout_s)


_command_runner: Callable[..., subprocess.CompletedProcess] = _run_command


def set_command_runner(runner: Callable[..., subprocess.CompletedProcess]) -> Callable[..., subprocess.CompletedProcess]:
    """Run `lms` through `runner(arguments, timeout_s)` from now on (a test's fake); give me the one it replaces."""

    global _command_runner
    previous, _command_runner = _command_runner, runner

    return previous


def read_loaded_models() -> list[LoadedLanguageModel] | None:
    """Give me the language models LM Studio holds on this Mac now; None when `lms` is missing or cannot say."""

    if not LMS_PATH.is_file():
        return None
    listing = _command_runner([str(LMS_PATH), "ps", "--json"], COMMAND_TIMEOUT_S)
    try:
        entries = json.loads(listing.stdout or "[]")
    except json.JSONDecodeError:
        return None
    if listing.returncode != 0:
        return None

    return [LoadedLanguageModel(model_key=str(entry["modelKey"]), identifier=str(entry["identifier"]),
                                context_length=int(entry.get("contextLength") or 0),
                                parallel=int(entry.get("parallel") or 1))
            for entry in entries if entry.get("type", "llm") in ("llm", "vlm")]   # a model that sees is one too


def find_models_in_use() -> list[str]:
    """Give me the names of the models this Mac's LM Studio is answering or loading now (any state but idle); empty
    when it holds none, or `lms` is missing or cannot say."""

    if not LMS_PATH.is_file():
        return []
    listing = _command_runner([str(LMS_PATH), "ps", "--json"], COMMAND_TIMEOUT_S)
    try:
        entries = json.loads(listing.stdout or "[]") if listing.returncode == 0 else []
    except json.JSONDecodeError:
        return []

    return [str(entry["identifier"]) for entry in entries if str(entry.get("status", "idle")).lower() != "idle"]


def _unload(model: LoadedLanguageModel) -> None:
    _command_runner([str(LMS_PATH), "unload", model.identifier], COMMAND_TIMEOUT_S)


def _load(model: LoadedLanguageModel) -> None:
    arguments = [str(LMS_PATH), "load", model.model_key, "--identifier", model.identifier, "--yes"]
    if model.context_length:
        arguments += ["--context-length", str(model.context_length)]
    if model.parallel:
        arguments += ["--parallel", str(model.parallel)]      # LM Studio's own default is 4: more memory than it had
    finished = _command_runner(arguments, LOAD_TIMEOUT_S)
    if finished.returncode != 0:
        raise RuntimeError(f"LM Studio did not load `{model.identifier}` again: "
                           f"{(finished.stderr or finished.stdout).strip()[-200:]}")


def ensure_model_loaded(model_key: str,
                        context_length: int | None) -> None:
    """Make `model_key` the one language model this Mac's LM Studio holds before a worker's call, loaded with the
    worker's window and one slot: when another one is held, or this one is held with another window or more slots,
    every held model is unloaded first, so two models never share the memory. Nothing happens when it is held as asked,
    or when `lms` cannot say."""

    # a text-only model (GLM-4.7-Flash) plays the writing workers, and the workers who judge pictures need one that
    # sees: asked for by name, LM Studio would load the second beside the first, which this Mac's memory cannot hold.
    # A model LM Studio loads by itself for a request takes its saved defaults (160,000 tokens and 4 slots, about 26 GB
    # of the Mac's 32), so a model held with other settings than asked is loaded again as asked: the draft decoder
    # failed for want of memory, and a scene designer's call of 20 minutes was lost
    models = read_loaded_models()
    if models is None:
        return
    held = [model for model in models if model_key in (model.model_key, model.identifier)]
    if held and all(model.parallel == 1 and (not context_length or model.context_length == context_length)
                    for model in held):
        return
    started = time.monotonic()
    if models:
        print(f"  model: unloading {', '.join(model.identifier for model in models)} for {model_key}", flush=True)
        for model in models:
            _unload(model)
        time.sleep(_PAUSE_AFTER_UNLOAD_S)
    _load(LoadedLanguageModel(model_key=model_key, identifier=model_key, context_length=context_length or 0,
                              parallel=1))
    print(f"  model: {model_key} loaded ({time.monotonic() - started:.0f} s)", flush=True)


@contextmanager
def free_gpu() -> Iterator[bool]:
    """Unload every language model this Mac's LM Studio holds, give me True while the GPU is free, and load each one
    again as it was when the block ends, also when it fails; False (nothing unloaded) when LM Studio holds none or
    cannot say. The program calls its workers one at a time, so nothing waits on a model while a picture is drawn."""

    models = read_loaded_models()
    if not models:
        yield False
        return
    print(f"  gpu: unloading {', '.join(model.identifier for model in models)} to draw a picture", flush=True)
    started = time.monotonic()
    for model in models:
        _unload(model)
    time.sleep(_PAUSE_AFTER_UNLOAD_S)
    try:
        yield True
    finally:
        for model in models:
            _load(model)
        print(f"  gpu: {', '.join(model.identifier for model in models)} loaded again "
              f"({time.monotonic() - started:.0f} s away)", flush=True)
