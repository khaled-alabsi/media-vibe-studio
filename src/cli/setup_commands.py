# <!-- sync: seed/cli.setup_commands v2 -->
"""`models` and `probe` - what someone runs before trusting a run.

Both answer the same question from opposite ends: `models` says what each role RESOLVED to from the
configuration, and `probe` says whether the hosts those resolutions name are actually answering.
Neither starts a run, neither writes anything, and neither needs a repository - so they are the two
commands to reach for when a run behaves in a way the configuration does not explain.

Printing only. The lines come from `services/run_operations_service.py`, the one backend the control plane's web
page and MCP server call too, so every front end shows the same answer; every fact in them comes from
`services/chat_model_service.py`, the single place a model is resolved.
"""

from __future__ import annotations

import argparse

from services import run_operations_service

__all__ = ["cmd_models", "cmd_probe"]


def cmd_models(args: argparse.Namespace) -> int:
    """Each role, what it resolved to, and the settings that will be sent with it."""

    result = run_operations_service.describe_models()
    print(result.output)

    return result.exit_code


def cmd_probe(args: argparse.Namespace) -> int:
    """Whether each configured host answers, and what it has loaded if it does. The exit code is what a script reads:
    non-zero if any configured host is down."""

    result = run_operations_service.probe_model_hosts()
    print(result.output)

    return result.exit_code
