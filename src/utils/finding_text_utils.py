"""One shape for "why this was rejected", for the two readers of a finding: the operator and the model.

Every phase of this playbook judges what a call returned and either asks again or blocks. A console that says only
"asking again" leaves the operator unable to see WHAT was wrong without opening each attempt's `validation.json`, and
an item rejected three times for the same thing looks like a slow model rather than a check to fix.

The two forms differ in their reader, and in nothing else: the console gets the code and the detail, the model gets
the fix as well, because it is the one that has to act on it. A finding reaches here as the report's own object or
as the plain dict the attempt loop carries.
"""

from __future__ import annotations

from typing import Any

__all__ = ["read_field", "render_for_console", "render_for_model"]

# How many findings a line names before it says how many are left. A line an operator reads while a run scrolls past
# carries the first two; the rest are in the attempt's `validation.json`.
_CONSOLE_FINDINGS = 2


def read_field(finding: Any,
               name: str) -> str:
    """One field of a finding, whether it arrived as the report's object or as a dict."""

    value = finding.get(name) if isinstance(finding, dict) else getattr(finding, name, "")

    return str(value or "").strip()


def _render_one(finding: Any,
                is_fix_included: bool) -> str:
    parts = [read_field(finding, "code"), read_field(finding, "detail")]
    if is_fix_included:
        parts.append(read_field(finding, "fix"))

    return ": ".join(part for part in parts[:2] if part) + (
        f" {parts[2]}" if is_fix_included and len(parts) > 2 and parts[2] else "")


def render_for_console(findings: list[Any]) -> str:
    """`CODE: what was wrong; CODE: what was wrong (+2 more)` - what the operator watching the run needs."""

    if not findings:
        return ""
    line = "; ".join(_render_one(finding, is_fix_included=False) for finding in findings[:_CONSOLE_FINDINGS])
    left = len(findings) - _CONSOLE_FINDINGS

    return f"{line} (+{left} more)" if left > 0 else line


def render_for_model(findings: list[Any]) -> str:
    """The same, with each finding's fix: the retry message quotes this, so the model is told what to do."""

    return "; ".join(_render_one(finding, is_fix_included=True) for finding in findings[:_CONSOLE_FINDINGS])
