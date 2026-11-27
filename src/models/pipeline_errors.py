"""The failure vocabulary of a phase-file pipeline. Carriers only: the handler is the command line,
the raisers are services, and neither should import the other to name a failure."""

from __future__ import annotations

__all__ = ["MissingPhaseInput", "MissingModelCapability"]


class MissingPhaseInput(RuntimeError):
    """A phase was asked to start and the file the phase before it writes is not on disk."""


class MissingModelCapability(RuntimeError):
    """A role is configured with a model that cannot do what the role's calls need."""
