"""Can each role's model do what the role's calls need? Asked of the host, before a run starts.

A model downloads, lists and answers a plain prompt whether or not it can see an image or call a
function, so a role handed the wrong one fails at its first real call, after whatever the run did
before it. Measured: of two vision models pulled on one host, one listed `tools` and one did not,
and only the first could answer a function-calling request at all.

`REQUIRED_CAPABILITIES` is the declaration. It ships EMPTY, and an empty table checks nothing: a
role is only held to what this playbook says it needs.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

import config
from models.pipeline_errors import MissingModelCapability
from services import chat_model_service

__all__ = ["REQUIRED_CAPABILITIES", "list_missing_capabilities", "check_role_capabilities",
           "set_capability_reader"]

# TODO: role -> the capabilities its calls need, in the host's own words. A role that sends an image
# and asks for structured output through function calling needs ("vision", "tools").
REQUIRED_CAPABILITIES: dict[str, tuple[str, ...]] = {}

_TIMEOUT_S = 10


def _read_ollama_capabilities(base_url: str,
                              model: str) -> list[str]:
    """What an Ollama host says this model can do. Raises when the host cannot be asked."""

    request = urllib.request.Request(f"{base_url.rstrip('/')}/api/show",
                                     data=json.dumps({"model": model}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
        return list(json.loads(response.read().decode("utf-8")).get("capabilities") or [])


# provider -> (base_url, model) -> capabilities. Only a provider that can be ASKED has a row; a role
# on any other provider is reported as unchecked, never as capable.
CAPABILITY_READERS: dict[str, Callable[[str, str], list[str]]] = {
    "ollama": _read_ollama_capabilities,
}


def set_capability_reader(provider: str,
                          reader: Callable[[str, str], list[str]]) -> None:
    """The test seam: a suite must never need a model host."""

    CAPABILITY_READERS[provider] = reader


def list_missing_capabilities(required: tuple[str, ...],
                              capabilities: list[str]) -> list[str]:
    return [name for name in required if name not in capabilities]


def check_role_capabilities() -> list[str]:
    """One line per role checked. Raises `MissingModelCapability` naming the role, the model and what
    it lacks. A role whose host cannot be asked is reported as unchecked, in its own words."""

    lines = []
    rows = {row["role"]: row for row in chat_model_service.describe_roles()}
    for role, required in REQUIRED_CAPABILITIES.items():
        row = rows.get(role)
        if row is None:
            raise MissingModelCapability(f"role {role!r} is declared in REQUIRED_CAPABILITIES and not in config.ROLES")
        reader = CAPABILITY_READERS.get(row["provider"])
        if reader is None:
            lines.append(f"{role}: {row['provider']}:{row['model']}: capabilities not checked, "
                         f"this provider cannot be asked")
            continue
        base_url = config.settings.resolve_model_for(role).base_url or config.settings.ollama_base_url
        try:
            capabilities = reader(base_url, row["model"])
        except (OSError, urllib.error.URLError, ValueError) as exc:
            lines.append(f"{role}: {row['provider']}:{row['model']}: capabilities not checked, "
                         f"the host did not answer ({exc})")
            continue
        missing = list_missing_capabilities(required, capabilities)
        if missing:
            raise MissingModelCapability(
                f"role {role!r} is set to {row['provider']}:{row['model']}, which lacks {', '.join(missing)}. "
                f"The host lists: {', '.join(capabilities) or 'nothing'}. Set the role to a model that has "
                f"{', '.join(required)}.")
        lines.append(f"{role}: {row['provider']}:{row['model']} has {', '.join(required)}")

    return lines
