# <!-- sync: seed/utils.display_path_utils v1 -->
"""How a path is shown on the console and in a log: from the playbook root, never absolute."""

from __future__ import annotations

from pathlib import Path

import config

__all__ = ["render_path"]


def render_path(path: Path | str) -> str:
    """`path` relative to the playbook root; `~/...` outside it; as given when it is neither. The shown part is
    written with `/` on every system: on Windows it once read `~/Downloads\\meeting.mp4`, both separators in one."""

    resolved = Path(path).expanduser().resolve()
    for root, prefix in ((config.PLAYBOOK_ROOT, ""), (Path.home(), "~/")):
        if resolved.is_relative_to(root):
            return f"{prefix}{resolved.relative_to(root).as_posix()}"

    return str(path)
