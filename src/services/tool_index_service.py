"""Write the index of every tool by use case from the grouping file and the contracts.

`agent-context/tool_groups.json` says which tools serve which use case: each tool is the home of one use case, where its
line says what it draws, and may serve other use cases as an `also`, with its role there. The index
(`agent-context/contracts/tool-index.md`) is that file with each home tool's actions added from its contract (a web
template's) and a link to its full entry in its catalogue, so a worker that must choose a tool reads one page of lines
instead of every entry. The studio's tool picker reads the same grouping file. `mvs export-schemas` writes the index
and the suite checks it against the grouping file and the contracts, so a tool with no home, a tool that is the home of
two use cases, and a use case naming a tool the program lacks are each named by a failing test.
"""

from __future__ import annotations

import json
from pathlib import Path

import config
from models.tool_group_spec import UseCaseSpec, UseCaseToolSpec
from services import web_template_contract_service

TOOL_GROUPS_FILE = config.AGENT_CONTEXT_DIR / "tool_groups.json"
TOOL_INDEX_FILE = config.AGENT_CONTEXT_DIR / "base" / "tool-index.md"       # facts for the director's choice, no check of its own
CATALOGUE_FOLDER = "contracts"                               # where the catalogues stand, seen from the index's folder
WEB_CATALOGUE_NAME = "web-template-catalogue.md"             # the entries of the web templates
BUILT_IN_CATALOGUE_NAME = "template-catalogue.md"            # the entries of the built-in templates

TOOL_INDEX_HEADER = """# Tools by use case

Every tool a scene can be drawn with, grouped by what a video is about. Find your scene's topic, read that use case's
tools, and choose the one whose line fits the scene best.

- A tool stands in full under one use case, its home: its line, its actions and its link. Under another use case it
  stands with its role there only.
- A web template's actions are written after its line: they are all its events may use. A built-in template's extra
  actions are in its entry, and the common actions of every template are in the catalogue's opening part.
- `entry` links to the tool's full entry: the shape of its data, its ids, what each action does with its targets, and an
  example scene.
"""


def _render_home_line(tool_spec: UseCaseToolSpec,
                      action_dict: dict[str, list[str]]) -> str:
    """The full bullet of a home tool: its line, its actions when it is a web template, and the link to its entry."""
    catalogue_name = BUILT_IN_CATALOGUE_NAME if tool_spec.tool in config.MANIM_TEMPLATE_NAMES else WEB_CATALOGUE_NAME
    action_text = f" Actions: {', '.join(action_dict[tool_spec.tool])}." if tool_spec.tool in action_dict else ""

    return f"- `{tool_spec.tool}`: {tool_spec.line}{action_text} [entry](../{CATALOGUE_FOLDER}/{catalogue_name}#{tool_spec.tool})"


def _read_tool_specs(tool_dict_list: list[dict]) -> tuple[UseCaseToolSpec, ...]:

    return tuple(UseCaseToolSpec(tool=tool_dict["tool"], line=tool_dict["line"]) for tool_dict in tool_dict_list)


def load_use_cases() -> list[UseCaseSpec]:
    """Give me every use case of `tool_groups.json`, in the file's order."""
    raw = json.loads(TOOL_GROUPS_FILE.read_text(encoding="utf-8"))
    use_case_list = []
    for entry in raw["use_cases"]:
        use_case_list.append(UseCaseSpec(use_case_id=entry["id"],
                                         title=entry["title"],
                                         when=entry["when"],
                                         tool_list=_read_tool_specs(tool_dict_list=entry["tools"]),
                                         also_list=_read_tool_specs(tool_dict_list=entry["also"])))

    return use_case_list


def list_program_tools() -> list[str]:
    """Give me the name of every tool the program has: the built-in templates, then the web templates."""

    return list(config.TEMPLATE_NAMES)


def find_tools_without_home(use_case_list: list[UseCaseSpec]) -> list[str]:
    """Give me the tools of the program that are the home of no use case."""
    home_tool_set = {tool_spec.tool for use_case in use_case_list for tool_spec in use_case.tool_list}

    return [tool for tool in list_program_tools() if tool not in home_tool_set]


def find_tools_with_two_homes(use_case_list: list[UseCaseSpec]) -> list[str]:
    """Give me each tool that is the home of more than one use case."""
    home_name_list = [tool_spec.tool for use_case in use_case_list for tool_spec in use_case.tool_list]

    return sorted(name for name in set(home_name_list) if home_name_list.count(name) > 1)


def find_unknown_group_tools(use_case_list: list[UseCaseSpec]) -> list[str]:
    """Give me the names a use case lists, at home or as an `also`, that are no tool of the program."""
    program_tool_set = set(list_program_tools())
    unknown_list = []
    for use_case in use_case_list:
        listed_list = [*use_case.tool_list, *use_case.also_list]
        use_case_unknown_list = [f"{tool_spec.tool} (in {use_case.use_case_id})" for tool_spec in listed_list
                                 if tool_spec.tool not in program_tool_set]
        unknown_list.extend(use_case_unknown_list)

    return unknown_list


def find_tools_listed_twice_in_a_use_case(use_case_list: list[UseCaseSpec]) -> list[str]:
    """Give me each tool a use case lists more than once, as `tool (in use case)`."""
    repeated_list = []
    for use_case in use_case_list:
        name_list = [tool_spec.tool for tool_spec in [*use_case.tool_list, *use_case.also_list]]
        use_case_repeated_list = [f"{name} (in {use_case.use_case_id})" for name in sorted(set(name_list))
                                  if name_list.count(name) > 1]
        repeated_list.extend(use_case_repeated_list)

    return repeated_list


def find_home_use_case(use_case_list: list[UseCaseSpec],
                       tool: str) -> UseCaseSpec | None:
    """Give me the use case that `tool` is the home of, the one its full line and its entry link stand in."""

    return next((use_case for use_case in use_case_list
                 if any(tool_spec.tool == tool for tool_spec in use_case.tool_list)), None)


def render_tool_index() -> str:
    """Give me the index of every tool by use case: the home tools in full, then the tools that serve it as an `also`."""
    contract_dict = web_template_contract_service.load_web_template_contracts()
    action_dict = {name: list(contract.actions) for name, contract in contract_dict.items()}
    block_list = [TOOL_INDEX_HEADER]
    for use_case in load_use_cases():
        home_line_list = [_render_home_line(tool_spec=tool_spec, action_dict=action_dict) for tool_spec in use_case.tool_list]
        also_line_list = [f"- `{tool_spec.tool}`: {tool_spec.line}" for tool_spec in use_case.also_list]
        block_list.append("\n".join([f"## {use_case.title}", "", f"When a video needs it: {use_case.when}", "",
                                     *home_line_list, *also_line_list, ""]))

    return "\n".join(block_list)


def write_tool_index() -> list[Path]:
    """Write the index file and give me its path."""
    TOOL_INDEX_FILE.write_text(render_tool_index(), encoding="utf-8")

    return [TOOL_INDEX_FILE]
