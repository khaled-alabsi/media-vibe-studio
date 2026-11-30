"""The action menu of five scene tools shows a teacher's words, and the function plot's form lists its curves first."""

import json

from support import harness

import config

TOOLS_WITH_MENU_TITLES = ("function_plot", "tree", "state_machine", "gantt", "terminal")   # the tools whose actions all carry a menu_title
DIRECTION_TITLES = {"right": "Left to right", "down": "Top to bottom"}                      # the words of the two ways a tree or chart runs


def _read_contract(template: str) -> dict:
    return json.loads((config.WEB_TEMPLATES_DIR / f"{template}.contract.json").read_text(encoding="utf-8"))


def test_every_action_of_the_five_tools_has_a_menu_title_in_everyday_words():
    for template in TOOLS_WITH_MENU_TITLES:
        for name, action in _read_contract(template)["actions"].items():
            title = action.get("menu_title", "")
            harness.check(f"{template} action {name} has a menu title in plain words",
                          isinstance(title, str) and title.strip() != "" and "_" not in title, repr(title))


def test_the_menu_titles_of_one_tool_differ_from_each_other():
    for template in TOOLS_WITH_MENU_TITLES:
        titles = [action.get("menu_title") for action in _read_contract(template)["actions"].values()]
        harness.check(f"{template} gives every action its own menu title", len(set(titles)) == len(titles), titles)


def test_the_function_plot_form_lists_the_curves_before_the_look():
    keys = list(_read_contract("function_plot")["data_schema"]["properties"])
    harness.check("function_plot lists curves before look", keys.index("curves") < keys.index("look"), keys)


def test_a_tree_and_a_state_machine_name_their_two_directions_in_words():
    for template in ("tree", "state_machine"):
        direction = _read_contract(template)["data_schema"]["properties"]["direction"]
        harness.check(f"{template} direction has its two values named", direction.get("enum_titles") == DIRECTION_TITLES,
                      direction)
