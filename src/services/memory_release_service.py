"""Hand back the memory of a model that was just let go: collect the garbage the model left, then empty the caches of the
graphics libraries that are loaded. A library that is not loaded is left alone, so freeing a small voice never pays for
importing torch."""

from __future__ import annotations

import gc
import sys


def release_unused_memory() -> None:
    """Give the machine back the memory of the models that were just let go, on the Apple chip (torch's `mps` and MLX) and on
    an NVIDIA card."""

    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
    mlx_core = sys.modules.get("mlx.core")
    if mlx_core is not None:
        mlx_core.clear_cache()
