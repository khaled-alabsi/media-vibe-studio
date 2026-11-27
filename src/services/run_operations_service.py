"""The playbook's short operations, one function each, for every front end: the CLI command prints the result's lines
and exits with its code, and the control plane's web and MCP servers hand the same result back. Nothing here starts
`mvs`; each function checks its request, does the work through the services that own it, and says what it did in
the words the terminal prints. A front end never calls another front end: the page does not run the CLI.
"""

from __future__ import annotations

from pathlib import Path

from models import output_contract
from models.operation_result import OperationResult
from models.run_errors import ModelUnavailable
from models.run_paths import RunPaths
from services import chat_model_service
from services import run_reset_service

__all__ = ["reset_run_to_phase", "describe_models", "probe_model_hosts"]


def reset_run_to_phase(output_root: Path,
                       phase: int,
                       is_confirmed: bool) -> OperationResult:
    """Every phase after `phase` removed from the run folder, its files and its progress; listed only, unless
    `is_confirmed`."""

    last_phase = max(output_contract.PHASE_FILES)
    if not 0 <= phase <= last_phase:
        return OperationResult(2, [f"there is no phase {phase}: give 0 to {last_phase}"])
    if not output_root.is_dir():
        return OperationResult(2, [f"{output_root} is not a run folder"])
    live = run_reset_service.list_live_runs(output_root)
    if live:
        return OperationResult(2, ["a run is writing into this folder; stop it first:",
                                   *[f"  {line}" for line in live]])
    paths = RunPaths(repository=output_root, module=output_root.name, output_root_override=output_root)
    planned = run_reset_service.list_reset_targets(paths, phase)
    if not planned:
        return OperationResult(0, [f"nothing after phase {phase} in {output_root}"])
    if not is_confirmed:
        return OperationResult(0, [f"reset-to {phase} would remove from {output_root}:",
                                   *[f"  {target}" for target in planned],
                                   "nothing was removed; add --yes to remove them"])
    removed = run_reset_service.reset_to_phase(paths, phase)

    return OperationResult(0, [f"reset-to {phase}: removed from {output_root}:",
                               *[f"  {target}" for target in removed]])


def describe_models() -> OperationResult:
    """Each role, what it resolved to, and the settings that will be sent with it."""

    try:
        rows = chat_model_service.describe_roles()
    except ModelUnavailable as exc:
        return OperationResult(2, [f"ERROR: {exc}"])
    width = max(len(row["role"]) for row in rows)
    lines = []
    for row in rows:
        source = "explicit" if row["explicit"] else "default"
        # The sampling beyond the temperature, printed only when set, so a role without it reads as before
        sampling = "  ".join(f"{key}={setting:g}" for key, setting in {"top_p": row["top_p"], **row["sampling"]}.items()
                             if setting is not None)
        # a harness role is answered by an agent and has no model settings to print
        settings = ("   answered by the agent through `mvs answer`" if row["provider"] == "harness" else
                    f"   temp={row['temperature']}  num_ctx={row['num_ctx']}{'  ' + sampling if sampling else ''}")
        lines.append(f"  {row['role']:{width}}  {row['provider']}:{row['model']}{settings}  ({source})")

    return OperationResult(0, lines)


def probe_model_hosts() -> OperationResult:
    """Whether each configured host answers, and what it has loaded if it does; 1 when any host is down. An unreachable
    optional backend is a normal state, so it is reported as a line naming the host, never raised."""

    results = chat_model_service.probe_hosts()
    if not results:
        return OperationResult(0, ["no local model hosts are configured"])
    lines = []
    for row in results:
        if row["reachable"]:
            models = ", ".join(row["models"][:6]) or "(no models loaded)"
            lines.append(f"  OK   {row['host']}  [{row['provider']}]  {models}")
        else:
            lines.append(f"  DOWN {row['detail']}")

    return OperationResult(1 if any(not row["reachable"] for row in results) else 0, lines)
