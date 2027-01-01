"""The one list of retired names: old spellings that saved JSON may still hold.

A scene's spoken sentence and what the board animates while it is said used to be called a "beat", a playbook a
"concept" and a style's type a "taste". Saved studio projects, run folders and request drafts written before a rename
still hold the old keys. This is the only file where the old spellings remain.
"""

from __future__ import annotations

from typing import Any

RETIRED_KEYS = {"beats": "animations", "beat": "animation", "beat_number": "animation_number",
                "concept": "playbook", "taste": "videoType", "tasteReason": "videoTypeReason"}


def upgrade_retired_names(saved_json: Any) -> Any:
    """Give me a copy of a saved JSON with every retired key renamed, at every depth; values stay, and the new key wins when both are there."""
    if isinstance(saved_json, dict):
        upgraded: dict[Any, Any] = {}
        for key, item in saved_json.items():
            new_key = RETIRED_KEYS.get(key, key) if isinstance(key, str) else key
            if new_key != key and new_key in saved_json:
                continue
            upgraded[new_key] = upgrade_retired_names(item)
        return upgraded
    if isinstance(saved_json, list):
        return [upgrade_retired_names(item) for item in saved_json]
    return saved_json
