"""Warn at commit time when a change sets a value back to one it had before (subtitles at row 1690, then 1364, then 1690).

Usage, from a git pre-commit hook: python scripts/check_value_set_back.py

A value that goes back and forth is the sign of a choice workers keep moving against the owner's words, so the warning
asks the committer to write it into `agent-context/base/warning.md` (the feedback protocol's warning trigger 2). It reads
the staged change, and for each `name = value` or `"name": value` line whose number changed, asks the history whether the
new line was ever there before. It only warns: it always exits 0, so it never stops a commit.
"""

from __future__ import annotations

import re
import subprocess
import sys

ASSIGNED_NUMBER = re.compile(r"""^(?P<name>["']?[A-Za-z_][A-Za-z0-9_.-]*["']?)\s*(?::\s*[A-Za-z_][A-Za-z0-9_\[\], ]*)?\s*[:=]\s*(?P<value>-?\d+(?:\.\d+)?)\b""")
WARNING_FILE = "agent-context/base/warning.md"


def _run_git(argument_list: list[str]) -> str:
    """Give me the output of one read-only git command, or "" when it fails."""

    done = subprocess.run(["git", *argument_list], capture_output=True, text=True, check=False)

    return done.stdout if done.returncode == 0 else ""


def _list_changed_numbers(diff_text: str) -> list[tuple[str, str, str, str]]:
    """Give me (file, name, old value, new line) for each staged line that gives a name a new number."""

    found_list = []
    file_name, removed_by_name = "", {}
    for line in diff_text.splitlines():
        if line.startswith("+++ "):
            file_name, removed_by_name = line[6:] if line.startswith("+++ b/") else "", {}
        elif line.startswith("-") and not line.startswith("---"):
            match = ASSIGNED_NUMBER.match(line[1:].strip())
            if match:
                removed_by_name[match["name"]] = match["value"]
        elif line.startswith("+") and file_name:
            text = line[1:].strip()
            match = ASSIGNED_NUMBER.match(text)
            # compared as numbers, so 0 written again as 0.0 is no change
            if match and match["name"] in removed_by_name and float(removed_by_name[match["name"]]) != float(match["value"]):
                found_list.append((file_name, match["name"], removed_by_name[match["name"]], text))

    return found_list


def main() -> int:
    diff_text = _run_git(["diff", "--cached", "-U0", "--no-color"])
    for file_name, name, old_value, new_line in _list_changed_numbers(diff_text):
        new_value = ASSIGNED_NUMBER.match(new_line)["value"]
        # an earlier commit whose change had a line giving the same name the new value
        pattern = rf"{re.escape(name)}[^=:]*[:=][[:space:]]*{re.escape(new_value)}([^0-9.]|$)"
        earlier = _run_git(["log", "--oneline", "-G", pattern, "--", file_name])
        if earlier.strip():
            print(f"warning: {file_name}: {name} goes from {old_value} back to {new_value}, a value it had before. "
                  f"A value that goes back and forth is a warning: write it in {WARNING_FILE}.", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
