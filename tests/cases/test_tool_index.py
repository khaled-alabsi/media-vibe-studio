"""Every tool has a use case, the index holds every tool with its link, and the director reads the index, not every entry."""

import re

from support import harness
from support import prompt_requests

import config
from models import output_kind
from models.tool_group_spec import UseCaseSpec, UseCaseToolSpec
from prompts import system_prompt_builder
from prompts.system_prompt_builder import PromptBuildError
from services import tool_index_service
from services import web_template_contract_service

ENTRY_LINE = re.compile(r"^- `([a-z0-9_]+)`: .*$", re.MULTILINE)
ENTRY_LINK = re.compile(r"\[entry\]\(\.\./contracts/([a-z\-]+\.md)#([a-z0-9_]+)\)")
INDEX_HEADING = "# Tools by use case"
DIRECTOR_ITEM = {"outputKind": "video", "templates": ["title", "flowchart", "hash_table"]}
DIRECTOR_ENTRIES = ["title", "flowchart", "hash_table", "motion"]     # the built-in catalogue's entry, then the web ones by name


def _list_entry_names(prompt: str) -> list[str]:

    return system_prompt_builder.ENTRY_HEADING.findall(prompt)


def test_every_tool_is_the_home_of_exactly_one_use_case_and_no_use_case_names_a_stranger():
    use_case_list = tool_index_service.load_use_cases()
    harness.check("every tool of the program is the home of a use case: no tool is missing from tool_groups.json",
                  tool_index_service.find_tools_without_home(use_case_list) == [],
                  str(tool_index_service.find_tools_without_home(use_case_list)))
    harness.check("no tool is the home of two use cases", tool_index_service.find_tools_with_two_homes(use_case_list) == [],
                  str(tool_index_service.find_tools_with_two_homes(use_case_list)))
    harness.check("no use case names a tool the program does not have",
                  tool_index_service.find_unknown_group_tools(use_case_list) == [],
                  str(tool_index_service.find_unknown_group_tools(use_case_list)))
    harness.check("no use case lists a tool twice",
                  tool_index_service.find_tools_listed_twice_in_a_use_case(use_case_list) == [],
                  str(tool_index_service.find_tools_listed_twice_in_a_use_case(use_case_list)))
    harness.check("the program has 59 or more tools, so the checks above are not empty ones",
                  len(tool_index_service.list_program_tools()) >= 59, str(len(tool_index_service.list_program_tools())))


def test_every_use_case_says_when_a_video_needs_it_and_every_tool_line_says_what_it_draws():
    for use_case in tool_index_service.load_use_cases():
        harness.check(f"{use_case.use_case_id}: it has a title and a when line",
                      bool(use_case.title.strip()) and bool(use_case.when.strip()))
        harness.check(f"{use_case.use_case_id}: it lists at least one tool", bool(use_case.tool_list or use_case.also_list))
        for tool_spec in [*use_case.tool_list, *use_case.also_list]:
            harness.check(f"{use_case.use_case_id}/{tool_spec.tool}: its line is a sentence, not a name",
                          len(tool_spec.line.split()) >= 5, tool_spec.line)


def test_the_index_file_is_what_the_grouping_file_and_the_contracts_write():
    written = tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8")
    harness.check("base/tool-index.md is the rendered index: run `mvs export-schemas` after a change to "
                  "tool_groups.json or a contract", written == tool_index_service.render_tool_index())


def test_a_use_case_read_from_the_grouping_file_is_one_spec_with_its_home_and_serving_tools():
    first = tool_index_service.load_use_cases()[0]
    harness.check("a use case is a UseCaseSpec", isinstance(first, UseCaseSpec))
    harness.check("each of its tools is a UseCaseToolSpec with a name and a line",
                  all(isinstance(spec, UseCaseToolSpec) and spec.tool and spec.line for spec in first.tool_list + first.also_list))


def test_the_index_holds_every_tool_with_a_link_to_its_entry():
    index_text = tool_index_service.render_tool_index()
    file_by_tool = {anchor: file_name for file_name, anchor in ENTRY_LINK.findall(index_text)}
    for tool in tool_index_service.list_program_tools():
        harness.check(f"{tool}: the index has a link to its entry", tool in file_by_tool)
        expected_file = "template-catalogue.md" if tool in config.MANIM_TEMPLATE_NAMES else "web-template-catalogue.md"
        harness.check(f"{tool}: its link names the catalogue that holds it ({expected_file})",
                      file_by_tool.get(tool) == expected_file, str(file_by_tool.get(tool)))
        catalogue_text = (config.AGENT_CONTEXT_DIR / "contracts" / expected_file).read_text(encoding="utf-8")
        harness.check(f"{tool}: the entry its link names is in {expected_file}", f"\n## `{tool}`\n" in catalogue_text)
    for use_case in tool_index_service.load_use_cases():
        harness.check(f"{use_case.title}: the index has its heading", f"\n## {use_case.title}\n" in index_text)
    listed_name_set = set(ENTRY_LINE.findall(index_text))
    harness.check("every tool of the program stands in the index at least once",
                  set(tool_index_service.list_program_tools()) <= listed_name_set)


def test_a_web_tool_line_of_the_index_lists_every_action_of_its_contract():
    index_text = tool_index_service.render_tool_index()
    for name, contract in web_template_contract_service.load_web_template_contracts().items():
        line = next(line for line in index_text.splitlines() if line.startswith(f"- `{name}`:") and "[entry](" in line)
        harness.check(f"{name}: its index line lists its actions", f"Actions: {', '.join(contract.actions)}." in line)


def test_the_director_is_given_the_index_and_only_the_entries_of_the_templates_its_scenes_use_defect():
    # Defect: the director's request held all 59 templates' full entries, 176 KB, though its scenes use a handful and
    # the scene designer is given the chosen template's own entry later. Fix: the director gets the index of every tool
    # by use case, the common rules, and the entries of the templates the planner chose for its scenes and of `motion`.
    prompt = system_prompt_builder.build_system_prompt("direct", DIRECTOR_ITEM)
    harness.check("the director's request holds the index of every tool", INDEX_HEADING in prompt)
    harness.check("the director's request holds the entries of the templates its scenes use and of motion, and no others",
                  _list_entry_names(prompt) == DIRECTOR_ENTRIES, str(_list_entry_names(prompt)))
    for tool in tool_index_service.list_program_tools():
        harness.check(f"{tool}: the director sees its index line", f"- `{tool}`: " in prompt)
    whole_size = sum((config.AGENT_CONTEXT_DIR / "contracts" / name).stat().st_size
                     for name in ("template-catalogue.md", "web-template-catalogue.md"))
    harness.check("the director's request is under half the size of the two whole catalogues",
                  len(prompt) < whole_size / 2, f"{len(prompt)} against {whole_size}")
    harness.check("the common rules of both catalogues stay in the request",
                  "Every template takes the common actions" in prompt and "Its field is `web_data`" in prompt)


def test_a_director_with_no_listed_templates_is_given_the_index_and_motion_only():
    prompt = system_prompt_builder.build_system_prompt("direct", {"outputKind": "video"})
    harness.check("only motion's entry stands beside the index", _list_entry_names(prompt) == ["motion"],
                  str(_list_entry_names(prompt)))


def test_a_template_no_catalogue_holds_is_never_sent_as_a_missing_entry():
    try:
        system_prompt_builder.build_system_prompt("direct", {"outputKind": "video", "templates": ["no_such_template"]})
        harness.check("an unknown template raises", False, "built a request that promises an entry it lacks")
    except PromptBuildError as raised:
        harness.check("an unknown template raises, naming it", "no_such_template" in str(raised), str(raised))


def test_the_directors_real_request_names_the_templates_the_planner_chose():
    rendered = prompt_requests.render_requests(output_kind.VIDEO)
    system_text, _ = rendered["direct"]
    harness.check("the request holds the index", INDEX_HEADING in system_text)
    harness.check("the request holds far fewer entries than the program has templates",
                  len(_list_entry_names(system_text)) < 12, str(_list_entry_names(system_text)))
