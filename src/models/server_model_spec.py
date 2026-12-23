"""One model `mvs serve-models` can install on this machine: the kind it serves, where it comes from and what it does;
and the functions `mvs setup-model-server` checks, sizes and installs models with."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ServerModelSpec:
    kind: str                                                 # the kind `GET /v1/models` lists it as: `image`, `background-removal`
    name: str                                                 # its name in a request's `model` field
    repository: str                                           # its Hugging Face repository
    file_patterns: tuple[str, ...]                            # the files it loads, fetched by `mvs setup-model-server`
    does: str                                                 # one line on what it does, shown when the setup asks what to install
    # other models it loads, fetched with it: (Hugging Face repository, its files), and (address of a file outside Hugging
    # Face, where it goes under the models folder)
    helper_repository_list: tuple[tuple[str, tuple[str, ...]], ...] = ()
    helper_file_list: tuple[tuple[str, str], ...] = ()
    required_package_list: tuple[str, ...] = ()               # the Python packages it is loaded with that a machine can lack
    # what the server's model record shows, read from the model's card: its full name, who made it and its licence
    full_name: str = ""
    maker: str = ""
    licence: str = ""
    is_gated: bool = False                                    # Hugging Face hands its files only to a token that accepted its licence
    conditions: str = ""                                    # what a licence asks beyond its name, such as a revenue limit
    credit_line: str = ""                                     # the line a published video's description carries for it
    memory_gb: float | None = None                            # its measured memory, when one is written down
    seconds_per_item: float | None = None                     # its measured time for one item, when one is written down


@dataclass(frozen=True)
class ServerModelSetupHandles:
    list_missing_models: Callable[[list[ServerModelSpec]], list[ServerModelSpec]]  # the ones this machine lacks
    find_download_size_bytes: Callable[[ServerModelSpec], int | None]              # None: the size is unknown
    install_model: Callable[[ServerModelSpec], None]                               # ModelInstallFailedError when it fails
