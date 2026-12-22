"""Choose where the host's models run: MLX (and torch on `mps`) on Apple silicon, CUDA when torch sees an NVIDIA card,
else the CPU."""

from __future__ import annotations

import importlib
import platform

from models.host_device import HostDeviceSpec


def _is_cuda_available() -> bool:
    """Give me whether torch sees an NVIDIA card; a host without torch has none."""

    try:
        torch = importlib.import_module("torch")
    except ImportError:
        # torch is not installed: no model of torch's can run here, so there is no card for it to see
        return False

    return bool(torch.cuda.is_available())


def find_device(system: str,
                machine: str,
                is_cuda_available: bool) -> HostDeviceSpec:
    """Give me where models run on a host of this operating system and processor, with or without a CUDA card."""

    if system == "Darwin" and machine == "arm64":
        return HostDeviceSpec(backend="mlx", torch_device="mps")
    if is_cuda_available:
        return HostDeviceSpec(backend="cuda", torch_device="cuda")

    return HostDeviceSpec(backend="cpu", torch_device="cpu")


def detect_device() -> HostDeviceSpec:
    """Give me where models run on this machine."""

    return find_device(system=platform.system(), machine=platform.machine(), is_cuda_available=_is_cuda_available())
