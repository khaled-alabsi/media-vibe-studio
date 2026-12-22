"""The rules that say which items a run leaves out, and whether an item matches one. `services/ignore_list_service.py` reads them
from `ignore.json`."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field

__all__ = ["IgnoreList", "FIELDS"]

FIELDS = ("paths", "slugs", "kinds", "triggers", "actionPoints")   # the kinds of rule, as `ignore.json` names them


@dataclass
class IgnoreList:
    paths: list[str] = field(default_factory=list)
    slugs: list[str] = field(default_factory=list)
    kinds: list[str] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)
    actionPoints: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not any(getattr(self, name) for name in FIELDS)

    def as_dict(self) -> dict[str, list[str]]:
        return {name: list(getattr(self, name)) for name in FIELDS}

    # -- matching -----------------------------------------------------------------------

    @staticmethod
    def _matches_rule(pattern: str,
                      candidate: str) -> bool:
        if not candidate:
            return False

        return fnmatch.fnmatch(candidate, pattern) or fnmatch.fnmatch(candidate.lower(), pattern.lower())

    @staticmethod
    def _matches_path(pattern: str,
                      candidate: str) -> bool:
        """Path match that treats `**/x` the way a developer expects: x at any depth."""

        if not candidate:
            return False
        if fnmatch.fnmatch(candidate, pattern):
            return True
        # fnmatch has no `**`; collapse a leading `**/` and retry against every suffix.
        if pattern.startswith("**/"):
            tail = pattern[3:]
            parts = candidate.split("/")

            return any(fnmatch.fnmatch("/".join(parts[i:]), tail) for i in range(len(parts)))

        return False

    def match(self,
              item: dict) -> str | None:
        """The first rule this item matches, as a human-readable string, or None."""

        checks = (
            ("slugs", item.get("slug", "")),
            ("kinds", item.get("kind", "")),
            ("triggers", item.get("trigger", "")),
            ("actionPoints", item.get("actionPoint", "")),
        )
        for name, value in checks:
            for pattern in getattr(self, name):
                if self._matches_rule(pattern, value):
                    return f"{name}: {pattern}"

        source = (item.get("source") or "").replace("\\", "/")
        for pattern in self.paths:
            if self._matches_path(pattern, source):
                return f"paths: {pattern}"

        return None

    def apply(self,
              items: list[dict]) -> list[dict]:
        """Return items with `ignored` / `ignoreRule` set. Order and count are preserved."""

        out = []
        for item in items:
            rule = self.match(item)
            out.append({**item, "ignored": rule is not None, "ignoreRule": rule})

        return out

    def render(self) -> str:
        """The list as it is shown to a worker, for layer B."""

        if self.is_empty:
            return "(empty - nothing is ignored on this run)"
        lines = []
        for name in FIELDS:
            values = getattr(self, name)
            if values:
                lines.append(f"- {name}:")
                lines += [f"    - `{value}`" for value in values]

        return "\n".join(lines)
