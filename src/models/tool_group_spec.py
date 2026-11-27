"""What `agent-context/tool_groups.json` holds: the use cases a video starts from and the tools each one offers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class UseCaseToolSpec:
    tool: str                                                 # a tool's name: a web template's or a built-in one's
    line: str                                                 # what the tool draws in this use case, and when it fits better than its neighbours


@dataclass(frozen=True)
class UseCaseSpec:
    use_case_id: str                                          # the use case's name in kebab case
    title: str                                                # its short name, the studio picker's chip
    when: str                                                 # when a video needs it
    tool_list: tuple[UseCaseToolSpec, ...]                    # the tools whose home it is, in the order a reader should consider them
    also_list: tuple[UseCaseToolSpec, ...]                    # tools of another home that serve it too, each line saying their role here
