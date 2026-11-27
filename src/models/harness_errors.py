"""The failure vocabulary of the harness host, where an agent outside d2v answers a role's calls. Carriers only."""

from __future__ import annotations

__all__ = ["HarnessAnswerMissing", "HarnessNotWaiting"]


class HarnessAnswerMissing(RuntimeError):
    """A run waited for the agent's answer to a request and none came before the deadline."""


class HarnessNotWaiting(RuntimeError):
    """An answer was sent while no run was waiting for one."""
