"""Where this host's models run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HostDeviceSpec:
    backend: str                                              # `mlx` (Apple silicon), `cuda` (an NVIDIA card) or `cpu`
    torch_device: str                                         # the device name torch models are moved to: `mps`, `cuda` or `cpu`
