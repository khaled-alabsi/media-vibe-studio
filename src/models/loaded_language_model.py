"""A language model LM Studio holds on this Mac, as `lms ps --json` names it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LoadedLanguageModel:
    """What is needed to load a language model again as it was: its key, its identifier and its context length."""

    model_key: str                      # the model's name in LM Studio's library, what `lms load` takes
    identifier: str                     # the name the model answers to in the API
    context_length: int                 # the context it was loaded with
    parallel: int                       # how many predictions it runs at once
