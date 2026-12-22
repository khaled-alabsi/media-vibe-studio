# <!-- sync: seed/services.ignore_list_service v2 -->
"""The ignore list, applied in two layers.

Layer A - `models/ignore_list.py`, in Python, and authoritative. A matching item is never dispatched.
Layer B - rendered into the phase-2 task file, so a worker launched on an ignored target by
          mistake recognises it and exits without tracing. That is a guard against an
          orchestrator bug, not the mechanism; layer A is the mechanism.

Ignored items are recorded as `skipped` with the rule that matched, never silently dropped, so
coverage still reads against the true denominator. This module reads the rules from `ignore.json`.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import config
from models.ignore_list import FIELDS, IgnoreList
from utils import display_path_utils

LOG = logging.getLogger(__name__)


def load_ignore_list(path: Path | None = None) -> IgnoreList:
    """Load `ignore.json` into an `IgnoreList`. A missing or malformed file means no rules."""

    # Never raises: an unreadable ignore file must not stop a run, and an empty list is the safe
    # default - it analyses everything rather than silently skipping everything.

    source = path or config.DEFAULT_IGNORE_FILE
    if not source.is_file():
        LOG.warning(f"no ignore rules file found at {display_path_utils.render_path(source)}; "
                    "no items will be ignored")

        return IgnoreList()
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        LOG.warning(f"ignoring {source.name}: it is not valid JSON; no ignore rules applied")

        return IgnoreList()
    if not isinstance(data, dict):
        return IgnoreList()
    known = {*FIELDS, "sources"}

    return IgnoreList(**{k: list(v) for k, v in data.items()
                         if k in known and isinstance(v, list)})
