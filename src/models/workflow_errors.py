"""Why a video's workflow could not be built from its playbook, style and type."""

from __future__ import annotations


class WorkflowRefused(RuntimeError):
    """A workflow cannot be built as written: a step no packet holds, a step reading what no earlier step wrote, a type
    that changes the flow. The message names the file and what to change."""
