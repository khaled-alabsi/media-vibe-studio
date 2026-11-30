"""A contract names the targets an action always offers (`fixed_targets`) as a list of distinct names its own example uses."""

from support import harness

from services import web_template_catalogue_service
from services import web_template_contract_service

FIXED_TARGETS_KEY = "fixed_targets"                           # an action's own list of the names it takes, for the studio's buttons


def _list_actions_with_fixed_targets() -> list[tuple[str, str, object]]:
    """Give me (template, action, its `fixed_targets`) for every action of every contract that has the key."""

    found_list = []
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        for action_name, action in contract.actions.items():
            if FIXED_TARGETS_KEY in action:
                found_list.append((template, action_name, action[FIXED_TARGETS_KEY]))

    return found_list


def test_a_fixed_targets_list_holds_distinct_names():
    found_list = _list_actions_with_fixed_targets()
    harness.check("at least one action names its fixed targets", len(found_list) > 0, str(found_list))
    wrong_list = [(template, action) for template, action, names in found_list
                  if not (isinstance(names, list) and names and all(isinstance(name, str) and name.strip() for name in names)
                          and len(set(names)) == len(names))]
    harness.check("each fixed_targets is a list of distinct non-empty names", not wrong_list, str(wrong_list))


def _collect_data_ids(value) -> set[str]:
    """Give me every `id` the example's data defines, at any depth: a shape's or a part's own name."""

    if isinstance(value, dict):
        own = {value["id"]} if isinstance(value.get("id"), str) else set()
        return own.union(*(_collect_data_ids(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(_collect_data_ids(item) for item in value))

    return set()


def test_the_example_of_a_contract_names_only_its_fixed_targets():
    # an action may also take the ids its scene's data defines (transform_plane's `show` takes "part names, or the
    # names of shapes", and its example shows the shape `fan`): those are no fixed target, and no fault
    contract_dict = web_template_contract_service.load_web_template_contracts()
    outside_list = []
    for template, action_name, name_list in _list_actions_with_fixed_targets():
        example = contract_dict[template].example
        data_id_set = _collect_data_ids(example.get("data"))
        for event in example["events"]:
            if event["action"] == action_name:
                outside_list += [(template, action_name, target) for target in event.get("targets", [])
                                 if target not in name_list and target not in data_id_set]
    harness.check("every target the examples name is one the action lists", not outside_list, str(outside_list))


def test_the_chapter_lists_its_card_and_its_subtitle_as_the_targets_of_show():
    chapter = web_template_contract_service.load_web_template_contracts()["chapter"]
    harness.check("the chapter's show offers the card and the subtitle",
                  chapter.actions["show"].get(FIXED_TARGETS_KEY) == ["card", "subtitle"], str(chapter.actions["show"]))


def test_the_models_catalogue_does_not_carry_the_fixed_targets_key():
    catalogue = web_template_catalogue_service.render_catalogue()
    harness.check("the catalogue the models read does not mention fixed_targets", FIXED_TARGETS_KEY not in catalogue,
                  "the key is for the studio's page only")
