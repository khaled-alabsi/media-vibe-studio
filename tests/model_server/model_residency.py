"""What the model server can do about one model's place in memory: say whether it is in memory, load it, free it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

SERVER_CONTROL = "server"                                     # the server holds the model in its own memory and can load and free it
OWN_PROCESS_CONTROL = "own-process"                           # the model runs as a program of its own that lives only while it works
OTHER_PROGRAM_CONTROL = "other-program"                       # another program holds the model: the server cannot say or change it


@dataclass(frozen=True)
class ModelResidencySpec:
    model_id: str
    kind: str                                                 # the kind of the model: a swap frees only models of the same kind
    memory_control: str                                       # one of the three words above
    is_loaded: Callable[[], bool | None]                      # None when the server cannot tell
    load: Callable[[], None] | None = None                    # None when the model cannot be loaded ahead of a request
    unload: Callable[[], None] | None = None                  # None when the server cannot free it
    load_note: str = ""                                       # why `load` is None, or what a load does not do
    # keeps the model in memory when a request loads another model of its kind (only a model that frees itself then needs it)
    keep: Callable[[], None] | None = None
