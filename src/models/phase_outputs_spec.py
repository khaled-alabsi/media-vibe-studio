"""What one numbered phase writes into a run folder, for `mvs reset-to` to remove."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["PhaseOutputsSpec"]


@dataclass(frozen=True)
class PhaseOutputsSpec:
    files: tuple[str, ...] = ()                     # files at the run folder's root
    dirs: tuple[str, ...] = ()                      # folders at the run folder's root
    call_log_names: tuple[str, ...] = ()            # `calls/<name>.json`: a phase-wide call is logged under its phase
    has_item_call_logs: bool = False                # `calls/<slug>.json` for every enumerated slug: the item phase's
