# <!-- sync: seed/agent_client.agent_errors v1 -->
"""What can go wrong inside a worker, as types. The toolkit's own vocabulary.

Separate from the playbook's `models/run_errors.py` on purpose: `agent_client/` is the portable half -
it has to drop into the next playbook unchanged, so it cannot reach into a host program's `models/`.

Two of these are not failures at all. `ControlStop` is an operator's decision and `DeadlineExceeded` is
a budget being spent; both end an attempt without meaning the artifact is wrong. They live here because
the code that raises them is here, and because a caller has to name them to catch them.
"""

from __future__ import annotations

__all__ = ["SandboxError", "DeadlineExceeded", "ControlStop"]


class SandboxError(Exception):
    """A path escaped its permitted root. Raised before anything is opened or written."""


class DeadlineExceeded(Exception):
    """The attempt ran past its wall-clock budget. Not a decision on what it wrote."""


class RepeatLimitExceeded(Exception):
    """The worker made the same tool call, with the same arguments, more times within its recent
    calls than the attempt allows. It is looping, and the attempt ends as a limit."""


class ControlStop(Exception):
    """An operator asked the run to stop. Not an attempt - nothing is validated or recorded."""
