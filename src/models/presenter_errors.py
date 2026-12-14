"""What goes wrong when the talking presenter's clip is made."""

from __future__ import annotations


class PresenterNotMade(RuntimeError):
    """No presenter clip could be made for a scene; the scene is shown without one."""
