"""The models skill mode needs, the setups that combine them, and the functions a setup is fetched and shown with."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class DownloadSpec:
    """One Hugging Face repository and the files of it a part loads, with their measured size."""

    repository: str
    file_patterns: tuple[str, ...]
    size_bytes: int


@dataclass(frozen=True)
class SetupPartSpec:
    """One model of skill mode: what it does, what it downloads and the graphics memory it takes."""

    name: str                           # `voice`, `picture`, `picture-small`, `lip-sync`
    title: str
    does: str
    download_list: tuple[DownloadSpec, ...]
    gpu_memory_gb: float
    gpu_memory_source: str
    limit_note: str                     # what the program cannot do with it yet, empty when nothing
    speed_note: str                     # what the part costs in time, empty when it is quick

    @property
    def size_bytes(self) -> int:
        return sum(download.size_bytes for download in self.download_list)


@dataclass(frozen=True)
class SetupSpec:
    """One choice of the wizard: which parts it fetches, and what it asks of the machine's settings."""

    name: str
    title: str
    description: str
    has_base_kit: bool
    part_name_list: tuple[str, ...]
    narration_settings: dict | None     # the lines to add to playbook.local.json, None when it needs none
    notes: str


@dataclass(frozen=True)
class SkillModeCatalogueSpec:
    """The base kit's size, every part by name, and the setups in the order the wizard shows them."""

    base_kit_size_bytes: int
    base_kit_does: str
    part_dict: dict[str, SetupPartSpec]
    setup_list: tuple[SetupSpec, ...]


@dataclass(frozen=True)
class SetupFetchHandles:
    """What the wizard fetches and looks at with; a test hands in fakes that download nothing."""

    download_files: Callable[..., str]      # (repository=, file_patterns=) -> the folder the files went to
    is_on_disk: Callable[..., bool]         # (repository=, file_patterns=) -> is every file here
    fetch_base_kit: Callable[..., int]      # (report=) -> how many files were fetched
    is_base_kit_on_disk: Callable[[], bool]
