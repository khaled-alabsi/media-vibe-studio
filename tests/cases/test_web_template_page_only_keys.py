"""A contract's page-only keys (the ones the studio's page reads and no model ever sees) point at things the contract holds,
and the models' catalogue never shows them."""

import json
import re

import jsonschema

from support import harness

import config
from services import web_template_catalogue_service
from services import web_template_contract_service

ACTION_KEYS_OF_THE_MODELS = ("targets", "does")                  # what the catalogue writes for each action
ACTION_KEYS_OF_THE_PAGE = ("fixed_targets", "target_numbers", "target_kinds", "max_targets", "for_kinds",
                           "target_ids", "target_hint", "target_slots", "target_cells", "event_fields", "needs_data", "needs_box",
                           "ordered_targets", "target_group_titles", "path_through", "min_targets", "hint", "menu_title", "silent_seconds", "speaks", "plays_once", "writes", "comes_last", "takes_last", "picked_as", "on_picked", "pull_hint", "picked_field")   # read by the studio's page only
FIELD_KEYS_OF_THE_PAGE = ("hint", "shown_for", "choose_from", "shown_text", "enum_titles", "fits_in", "less_than", "animation_number", "grid_of",
                          "distinct", "kind_choices", "names_from", "value_prefix", "start_between", "prefix_choices", "frame_range", "tall_frame_maximum",
                          "keys_from", "no_loops", "enum_hints", "only_while_shown", "series", "copies_into", "index_of", "joined_by", "order_unseen", "words_into",
                          "stands_open", "there_from_start", "copies_beside", "comes_with", "first_comes_with", "makes_room", "splits_beside", "starts_like_last", "takes_over", "takes_pictures", "sets_kind",
                          "kept_for_old", "finds_place", "made_from", "said_by", "look_of_place", "picked_choice", "runs_across", "are_speakers", "steps_of", "word_sizes", "add_title",
                          "adds_inside", "adds_between", "rejoins", "order_among", "passes_on", "marks_item", "pull_hint", "picked_name", "takes_free", "named_in", "marks_most", "adds_line",
                          "item_name", "goes_with", "on_face", "linked_like_beside", "colours_in", "schedule", "starts_as", "free_in", "matrix_by", "typed_beside", "on_line", "on_plot", "like_beside", "on_plane", "joins", "kind_names", "starts_with", "sized_by", "data_steps", "words_for", "choices_drawn", "counts", "digits", "shown_as", "follows", "types_first")   # on a data field: the box beside a number that takes words typed in its place, the list of links that joins its items, why the order of its items is not seen on the picture, the sentence each choice shows when chosen, the box that holds a value only while its choice shows it, the line under its box, the choices that show it, the list its ids come from, the text its items show, the words of its choices, what its number fits inside, the number it stays below, whether it names an animation, the rows and columns its numbers fill, the places no two items share, the titles it is chosen by when it is one of several things, the names its box suggests or checks, the words its value starts with that the box hides, the two parts a new item starts half way between, the list a map's keys follow, the two boxes of a flow that may not lead back
CONTENT_KEYS_OF_THE_PAGE = ("kind_field",)                      # on the data schema itself: the field that holds the content's kind
LIST_ID_PATH = re.compile(r"^(\w+)\[\]\.id$")                   # `elements[].id`: the ids of the items of a list
ANY_LIST_ID_PATH = re.compile(r"^(\w+)\[\]\.(\w+)(?:->(\w+))?$")   # `nodes[].id`, or an arrow's `edges[].from->to`
NESTED_LIST_ID_PATH = re.compile(r"^(\w+)\[\]\.(\w+)\[\]\.(\w+)$")  # `columns[].cards[].id`: the ids of the items of each item's own list
PLAIN_LIST_PATH = re.compile(r"^(\w+)\[\]$")                    # `branches[]`: every value of a list of plain texts is an id
SUM_OF_PATH = re.compile(r"^(\w+)\[\]\.(\w+)$")                 # `groups[].count`: a number of every item of a list


def _list_ids_of_example(contract: object, kind: str) -> list[str]:
    """Give me the ids the contract's example data holds for the kind of id `kind` (`edge` gives "start->check"), or an empty
    list when its id path is not a list of items or of plain texts."""

    plain = PLAIN_LIST_PATH.match(contract.id_paths.get(kind, ""))
    if plain:
        return [str(value) for value in contract.example["data"].get(plain.group(1), [])]
    nested = NESTED_LIST_ID_PATH.match(contract.id_paths.get(kind, ""))
    if nested:
        return [str(child[nested.group(3)]) for item in contract.example["data"].get(nested.group(1), []) for child in item.get(nested.group(2), [])]
    found = ANY_LIST_ID_PATH.match(contract.id_paths.get(kind, ""))
    if not found:
        return []
    item_list = contract.example["data"].get(found.group(1), [])
    if found.group(3):
        return [f"{item[found.group(2)]}->{item[found.group(3)]}" for item in item_list]

    return [str(item[found.group(2)]) for item in item_list if found.group(2) in item]     # a geometry part names a foot only when it has one


def _read_number_at(data: dict, path: str) -> int:
    """Give me the whole number the data holds at a path of keys ("resize.buckets"), or 0 when a part of the path is missing."""

    found = data
    for key in path.split("."):
        found = found.get(key) if isinstance(found, dict) else None

    return found if isinstance(found, int) and not isinstance(found, bool) else 0


def _find_actions_with(key: str) -> list[tuple[str, str, dict]]:
    """Give me (template, action name, action) for every action of every contract that holds `key`."""

    found_list = []
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        for action_name, action in contract.actions.items():
            if key in action:
                found_list.append((template, action_name, action))

    return found_list


def _find_fields_with(key: str) -> list[tuple[str, dict, str, dict]]:
    """Give me (template, the schema holding the field, the field's name, the field's schema) for every data field, at any
    depth, whose schema holds `key`."""

    found_list = []

    def walk(template: str, schema: object) -> None:
        if isinstance(schema, list):
            for item in schema:
                walk(template=template, schema=item)
        elif isinstance(schema, dict):
            field_map = schema.get("properties")
            if isinstance(field_map, dict):
                for name, field in field_map.items():
                    if isinstance(field, dict) and key in field:
                        found_list.append((template, schema, name, field))
            for child in schema.values():
                walk(template=template, schema=child)

    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        walk(template=template, schema=contract.data_schema)

    return found_list


def _resolve_ref(schema: dict, contract: object) -> dict:
    """Give me the schema a `$ref` of the contract's own definitions names (the tree's node), or the schema itself."""

    reference = schema.get("$ref")
    if isinstance(reference, str) and reference.startswith("#/$defs/"):
        return contract.data_schema.get("$defs", {}).get(reference[len("#/$defs/"):], {})

    return schema


def _is_shown_for_of_the_content_right(template: str, shown_for: object, contract_dict: dict) -> bool:
    """Is every key of this `shown_for` a field of the template's data with the choices it lists among its own, and does the
    template's example hold one of those choices (so its own example shows the numbers)?"""

    if not isinstance(shown_for, dict):
        return False
    contract = contract_dict[template]
    for key, choice_list in shown_for.items():
        sibling = contract.data_schema["properties"].get(key, {})
        if not (isinstance(choice_list, list) and choice_list and set(choice_list) <= set(sibling.get("enum", []))
                and contract.example["data"].get(key) in choice_list):
            return False

    return True


def test_an_action_holds_only_the_keys_the_models_or_the_page_read():
    known_list = ACTION_KEYS_OF_THE_MODELS + ACTION_KEYS_OF_THE_PAGE
    wrong_list = [(template, action_name, sorted(set(action) - set(known_list)))
                  for template, contract in web_template_contract_service.load_web_template_contracts().items()
                  for action_name, action in contract.actions.items() if set(action) - set(known_list)]
    harness.check("no action holds a key nobody reads (a new page-only key is listed here and kept out of the catalogue)",
                  not wrong_list, str(wrong_list))


def test_target_numbers_count_a_list_or_a_text_of_the_data_and_the_example_stays_inside_them():
    found_list = _find_actions_with(key="target_numbers")
    harness.check("agenda, atom, bits and the data structure name the numbers their actions take",
                  {template for template, _, _ in found_list} >= {"agenda", "atom", "bits", "data_structure"},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        rule = action["target_numbers"]
        if "count_of" in rule:
            # a table's buckets: the number the data holds at each path (`buckets`, `resize.buckets`), the largest of them
            path_list = rule["count_of"] if isinstance(rule["count_of"], list) else [rule["count_of"]]
            count = max(_read_number_at(data=contract_dict[template].example["data"], path=path) for path in path_list)
            if not (len(rule) == 2 and isinstance(rule.get("from"), int) and all(
                    _read_number_at(data=contract_dict[template].example["data"], path=path) > 0 for path in path_list)):
                wrong_list.append((template, action_name, rule))
                continue
            wrong_list += [(template, action_name, event["targets"]) for event in contract_dict[template].example["events"]
                           if event["action"] == action_name
                           and not all(isinstance(number, int) and rule["from"] <= number < rule["from"] + count for number in event.get("targets", []))]
            continue
        source_key = rule.get("list") or rule.get("chars_of")
        is_one_source = ("list" in rule) != ("chars_of" in rule)
        field = contract_dict[template].data_schema["properties"].get(source_key, {})
        expected_type = "array" if "list" in rule else "string"
        if not (is_one_source and isinstance(rule.get("from"), int) and field.get("type") == expected_type):
            wrong_list.append((template, action_name, rule))
            continue
        if not _is_shown_for_of_the_content_right(template=template, shown_for=rule.get("shown_for", {}), contract_dict=contract_dict):
            wrong_list.append((template, action_name, rule))
            continue
        count = len(contract_dict[template].example["data"][source_key])
        for event in contract_dict[template].example["events"]:
            if event["action"] == action_name:
                number_list = event.get("targets", [])
                if not all(isinstance(number, int) and rule["from"] <= number < rule["from"] + count for number in number_list):
                    wrong_list.append((template, action_name, number_list))
    harness.check("each target_numbers names one list or one text of the data and a first number, and the example uses numbers it counts",
                  not wrong_list, str(wrong_list))


def test_target_kinds_are_kinds_of_the_items_whose_ids_the_action_takes_and_the_example_uses_only_them():
    found_list = _find_actions_with(key="target_kinds")
    harness.check("the app screen limits click and type to a kind of element",
                  {(template, action_name) for template, action_name, _ in found_list} >= {("app_screen", "click"), ("app_screen", "type")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        if action["target_kinds"] == []:
            # no id button at all: right for an action whose targets are typed values or counted numbers, never for one that takes ids
            if not (action["targets"].startswith("[") or "target_numbers" in action):
                wrong_list.append((template, action_name, action["targets"]))
            continue
        list_key_list = [match.group(1) for path in contract.id_paths.values() if (match := LIST_ID_PATH.match(path))]
        item_list = [item for list_key in list_key_list for item in contract.example["data"].get(list_key, [])]
        kind_choice_list = [kind for list_key in list_key_list
                            for kind in contract.data_schema["properties"][list_key]["items"]["properties"]["kind"]["enum"]]
        kind_list = action["target_kinds"]
        if not (isinstance(kind_list, list) and kind_list and set(kind_list) <= set(kind_choice_list)):
            wrong_list.append((template, action_name, kind_list))
            continue
        kind_by_id = {item["id"]: item["kind"] for item in item_list}
        for event in contract.example["events"]:
            if event["action"] == action_name:
                wrong_list += [(template, action_name, target) for target in event.get("targets", [])
                               if kind_by_id.get(target) not in kind_list]
    harness.check("each target_kinds lists kinds the items have, and the example's targets are of those kinds",
                  not wrong_list, str(wrong_list))


def test_for_kinds_name_kinds_the_data_offers_and_the_example_uses_only_actions_of_its_own_kind():
    found_list = _find_actions_with(key="for_kinds")
    harness.check("the data structure offers push, pop, enqueue, dequeue, compare, swap, set and point by its kind",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("data_structure", name) for name in ("push", "pop", "enqueue", "dequeue", "compare", "swap", "set", "point")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        kind_key = contract.data_schema.get("kind_field", "kind")      # the field that holds the content's kind: `kind`, or what `kind_field` names
        kind_choice_list = contract.data_schema["properties"][kind_key]["enum"]
        kind_list = action["for_kinds"]
        if not (isinstance(kind_list, list) and kind_list and set(kind_list) <= set(kind_choice_list)):
            wrong_list.append((template, action_name, kind_list))
            continue
        if any(event["action"] == action_name for event in contract.example["events"]) and contract.example["data"][kind_key] not in kind_list:
            wrong_list.append((template, action_name, "the example uses it for a kind it is not offered for"))
    harness.check("each for_kinds lists kinds the data has, and the example uses an action only for its own kind",
                  not wrong_list, str(wrong_list))


def test_max_targets_is_a_whole_number_and_the_example_stays_inside_it():
    found_list = _find_actions_with(key="max_targets")
    harness.check("at least one action limits its targets", len(found_list) > 0, "none found")
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        limit = action["max_targets"]
        if not (isinstance(limit, int) and not isinstance(limit, bool) and limit >= 1):
            wrong_list.append((template, action_name, limit))
            continue
        wrong_list += [(template, action_name, event["targets"]) for event in contract_dict[template].example["events"]
                       if event["action"] == action_name and len(event.get("targets", [])) > limit]
    harness.check("each max_targets is 1 or more and no example event names more targets", not wrong_list, str(wrong_list))


def test_for_kinds_of_the_funnel_name_its_shape_and_pour_is_for_a_funnel_only():
    contract = web_template_contract_service.load_web_template_contracts()["funnel"]
    harness.check("the funnel's kind is its shape", contract.data_schema.get("kind_field") == "shape", str(contract.data_schema.get("kind_field")))
    harness.check("pour is for a funnel only, so a pyramid never offers it", contract.actions["pour"].get("for_kinds") == ["funnel"],
                  str(contract.actions["pour"]))


def test_kind_field_names_a_field_of_the_data_that_has_choices():
    wrong_list = []
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        if "kind_field" in contract.data_schema:
            field = contract.data_schema["properties"].get(contract.data_schema["kind_field"], {})
            if not (isinstance(field.get("enum"), list) and contract.example["data"].get(contract.data_schema["kind_field"]) in field["enum"]):
                wrong_list.append((template, contract.data_schema["kind_field"]))
    harness.check("each kind_field is a field of the data with choices, and the example holds one of them", not wrong_list, str(wrong_list))


def test_target_ids_name_a_kind_of_id_and_the_example_names_only_ids_of_that_kind():
    found_list = _find_actions_with(key="target_ids")
    harness.check("the flowchart's send takes arrows and the dialogue's actions take people or lines",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("flowchart", "send"), ("dialogue", "enter"), ("dialogue", "say"), ("dialogue", "wave"), ("dialogue", "point"), ("dialogue", "nod"),
                      ("graph_walk", "visit"), ("graph_walk", "explore"), ("graph_walk", "frontier"), ("graph_walk", "done"),
                      ("git_history", "show"), ("git_history", "head"), ("git_history", "highlight"), ("git_history", "done"),
                      ("globe", "turn"), ("globe", "mark"), ("globe", "arc"), ("gauge", "show"), ("gauge", "highlight")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        kind_list = action["target_ids"] if isinstance(action["target_ids"], list) else [action["target_ids"]]     # one kind of id, or several
        kind = action["target_ids"]
        if not kind_list or any(one_kind not in contract.id_paths for one_kind in kind_list):
            wrong_list.append((template, action_name, kind))
            continue
        own_list = [own_id for one_kind in kind_list for own_id in _list_ids_of_example(contract=contract, kind=one_kind)]
        wrong_list += [(template, action_name, target) for event in contract.example["events"] if event["action"] == action_name
                       for target in event.get("targets", []) if target not in own_list and target not in action.get("fixed_targets", [])
                       and not ("target_cells" in action and action["target_cells"]["join"] in str(target))]     # a cell is a row and a column joined
    harness.check("each target_ids is a kind of id the contract names, and the example's targets are ids of that kind", not wrong_list, str(wrong_list))
    typed_list = [(template, action_name, action["targets"]) for template, action_name, action in found_list if action["targets"].startswith("[")]
    harness.check("an action that names a kind of id takes ids only, never a typed list (the page shows no typed box beside the id buttons)",
                  not typed_list, str(typed_list))


def test_target_hint_is_a_short_line_for_an_action_whose_targets_are_typed():
    found_list = _find_actions_with(key="target_hint")
    harness.check("the gantt says in words what its typed pairs take",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("gantt", "today"), ("gantt", "progress"), ("gantt", "delay"), ("gauge", "set")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    wrong_list = [(template, action_name, action["target_hint"]) for template, action_name, action in found_list
                  if not (isinstance(action["target_hint"], str) and 0 < len(action["target_hint"]) <= 80 and action["targets"].startswith("["))]
    harness.check("each target_hint is a line of 1 to 80 characters for an action whose targets are a typed list", not wrong_list, str(wrong_list))


def test_target_slots_name_each_place_of_a_pair_of_ids_and_the_example_keeps_their_order():
    found_list = _find_actions_with(key="target_slots")
    harness.check("the git history's branch, fast_forward and conflict name the places of their pair",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("git_history", "branch"), ("git_history", "fast_forward"), ("git_history", "conflict")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    harness.check("the layer stack's packets, the linked list's nodes and the matrix's move name the places of their targets",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("layer_stack", "down"), ("layer_stack", "up"), ("layer_stack", "send"), ("linked_list", "point"), ("linked_list", "insert"),
                      ("linked_list", "remove"), ("matrix", "move")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        slot_list = action["target_slots"]
        is_whole = (isinstance(slot_list, list) and len(slot_list) >= 1
                    and all(_is_slot_whole(slot=slot, is_last=place == len(slot_list) - 1, is_optional_tail=all("optional" in later for later in slot_list[place + 1:]),
                                           contract=contract) for place, slot in enumerate(slot_list))
                    and len({(slot["title"], str(slot.get("shown_for"))) for slot in slot_list}) == len(slot_list))      # one place may be written for each kind (a clock's time, a countdown's)
        if not is_whole:
            wrong_list.append((template, action_name, slot_list))
            continue
        played_list = []
        shown_list = [slot for slot in slot_list      # the places a kind of the content lacks (a dial has no bar) are not the example's
                      if all(str(contract.example["data"].get(key)) in [str(choice) for choice in choice_list] for key, choice_list in slot.get("shown_for", {}).items())]
        for event in contract.example["events"]:
            if event["action"] == action_name and not _is_event_of_slots_right(event=event, slot_list=shown_list, contract=contract, played_list=played_list):
                wrong_list.append((template, action_name, event.get("targets", [])))
            played_list.append(event)
    harness.check("each target_slots gives every place its own title (up to 24 characters) and one kind of value (ids the contract names, fixed names, a "
                  "text, a value, a number in a range or positions of a list of the data), a place that may be left out only at the end, and the example's "
                  "targets stand in the order of the places and fit each kind", not wrong_list, str(wrong_list))


SLOT_KIND_KEYS = ("ids", "names", "text", "value", "number", "positions")    # a place of target_slots holds exactly one of these


def _is_slot_whole(slot: object, is_last: bool, is_optional_tail: bool, contract: object) -> bool:
    """Is this place of an action's `target_slots` whole: a title of 1 to 24 characters, one kind key with what that kind needs, and the
    extra keys only the kinds that take them (`optional` words on a place of ids that only optional places follow, `or_null` words on positions
    or on a last place of ids, a `default`)?"""

    if not (isinstance(slot, dict) and isinstance(slot.get("title"), str) and 0 < len(slot["title"]) <= 24):
        return False
    kind_list = [key for key in SLOT_KIND_KEYS if key in slot]
    if len(kind_list) != 1 or set(slot) - {"title", kind_list[0], "optional", "or_null", "default", "shown_for", "word_sizes", "same_words", "goes_beside", "shown_as", "goes_on"}:
        return False
    kind, value = kind_list[0], slot[kind_list[0]]
    if slot.get("shown_as", "minutes_seconds") != "minutes_seconds" or ("shown_as" in slot and kind != "number"):
        return False                 # seconds the picture writes as minutes and seconds
    if "goes_on" in slot and (slot["goes_on"].get("from") not in contract.data_schema["properties"] or len({"by", "to"} & set(slot["goes_on"])) != 1 or len(slot["goes_on"]) != 2):
        return False                 # a new action goes on from the value shown: by so much more, or to its end
    # new words that the later actions with the old ones take over; a thing whose place the one beside it takes when it goes
    if slot.get("same_words", kind == "text") is not (kind == "text") or slot.get("goes_beside", kind == "ids") is not (kind == "ids"):
        return False
    if "word_sizes" in slot and not (kind == "text" and isinstance(slot["word_sizes"], dict) and slot["word_sizes"] and set(slot["word_sizes"]) <= {"*", "**"}):
        return False                 # the sizes a button gives the words of a typed sentence
    if "shown_for" in slot and not (isinstance(slot["shown_for"], dict) and bool(slot["shown_for"])
                                    and all(isinstance(choice_list, list) and choice_list for choice_list in slot["shown_for"].values())):
        return False                 # the places only one kind of the content has (a gauge's bar, which only a gauge of bars has)
    if "optional" in slot and not (kind in ("ids", "positions", "number", "value", "text") and is_optional_tail
                                   and isinstance(slot["optional"], str) and slot["optional"]):
        return False
    if "or_null" in slot and not (kind in ("positions", "ids") and isinstance(slot["or_null"], str) and slot["or_null"]
                                  and (kind == "positions" or is_last) and "optional" not in slot):
        return False
    if "default" in slot and kind not in ("text", "value", "number"):
        return False
    if kind == "ids":
        return value in contract.id_paths
    if kind == "names":
        return isinstance(value, list) and len(value) >= 2 and all(isinstance(name, str) and name for name in value)
    if kind == "text":
        return isinstance(value, int) and not isinstance(value, bool) and value > 0 and isinstance(slot.get("default", ""), str)
    if kind == "value":
        return value is True
    if kind == "number":
        if not (isinstance(value, dict) and set(value) <= {"minimum", "maximum"}):
            return False
        low, high = value.get("minimum", float("-inf")), value.get("maximum", float("inf"))        # a place with no range takes any number (a scatter's across and up follow the axes)
        return low < high and (("default" not in slot) or low <= slot["default"] <= high)

    return _is_positions_whole(rule=value, contract=contract)


def _is_positions_whole(rule: object, contract: object) -> bool:
    """Is this `positions` rule whole: a list of the data, the first number, the actions that change the list's length and whether a place after
    the last item is allowed?"""

    source_list = [key for key in ("list", "chars_of", "count_of") if isinstance(rule, dict) and key in rule]
    if not (isinstance(rule, dict) and set(rule) <= {"list", "chars_of", "count_of", "from", "changed_by", "past_end", "place_values"} and "from" in rule
            and len(source_list) == 1):
        return False
    if source_list[0] == "count_of":      # the places up to a number the content holds (a table's buckets): one path, or the largest of several
        path_list = rule["count_of"] if isinstance(rule["count_of"], list) else [rule["count_of"]]
        return (bool(path_list) and all(isinstance(path, str) and path.split(".")[0] in contract.data_schema["properties"] for path in path_list)
                and isinstance(rule["from"], int) and set(rule) <= {"count_of", "from"})
    field = contract.data_schema["properties"].get(rule[source_list[0]], {})
    changed_by = rule.get("changed_by", {})
    return (field.get("type") == ("string" if source_list[0] == "chars_of" else "array") and isinstance(rule["from"], int) and isinstance(rule.get("past_end", False), bool)
            and isinstance(changed_by, dict) and all(name in contract.actions and isinstance(change, int) for name, change in changed_by.items()))


def _is_event_of_slots_right(event: dict, slot_list: list, contract: object, played_list: list) -> bool:
    """Do the targets of this example event stand in the order of the places and fit each place's kind? The places of a `positions` place are
    counted at that moment: the list's length in the example's data, changed by the earlier events the rule's `changed_by` names."""

    target_list = event.get("targets", [])
    needed = len([slot for slot in slot_list if "optional" not in slot])
    if not needed <= len(target_list) <= len(slot_list):
        return False
    for target, slot in zip(target_list, slot_list):
        if "ids" in slot:
            is_fit = target in _list_ids_of_example(contract=contract, kind=slot["ids"])
        elif "names" in slot:
            is_fit = target in slot["names"]
        elif "text" in slot:
            is_fit = isinstance(target, str) and 0 < len(target) <= slot["text"]
        elif "value" in slot:
            is_fit = isinstance(target, (str, int, float)) and not isinstance(target, bool) and target != ""
        elif "number" in slot:
            is_fit = (isinstance(target, (int, float)) and not isinstance(target, bool)
                      and slot["number"].get("minimum", float("-inf")) <= target <= slot["number"].get("maximum", float("inf")))
        elif "count_of" in slot["positions"]:       # the largest number the content holds at a path: the buckets before and after a table grows
            rule = slot["positions"]
            count_list = []
            for path in rule["count_of"] if isinstance(rule["count_of"], list) else [rule["count_of"]]:
                held = contract.example["data"]
                for part in path.split("."):
                    held = held.get(part) if isinstance(held, dict) else None
                if isinstance(held, int):
                    count_list.append(held)
            is_fit = isinstance(target, int) and rule["from"] <= target < rule["from"] + max(count_list, default=0)
        else:
            rule = slot["positions"]
            count = len(contract.example["data"].get(rule.get("list", rule.get("chars_of")), [])) + sum(max(0, rule.get("changed_by", {}).get(earlier["action"], 0)) for earlier in played_list)
            count += sum(min(0, rule.get("changed_by", {}).get(earlier["action"], 0)) for earlier in played_list)
            last = rule["from"] + count + (1 if rule.get("past_end") else 0)
            is_fit = (target is None and "or_null" in slot) or (isinstance(target, int) and rule["from"] <= target < last)
        if "ids" in slot and target is None and "or_null" in slot:
            is_fit = True
        if not is_fit:
            return False

    return True


def test_the_gauge_wants_bars_for_bars_and_shows_each_kind_its_own_fields():
    gauge = web_template_contract_service.load_web_template_contracts()["gauge"]
    pair = gauge.data_schema["allOf"][0]
    harness.check("a gauge of bars needs at least one bar, a rule the workers read too",
                  pair["if"] == {"properties": {"kind": {"const": "bars"}}}
                  and pair["then"] == {"required": ["bars"], "properties": {"bars": {"minItems": 1}}}, str(pair))
    properties = gauge.data_schema["properties"]
    harness.check("the zones show for a dial and the bars for bars",
                  properties["zones"]["shown_for"] == {"kind": ["dial"]} and properties["bars"]["shown_for"] == {"kind": ["bars"]},
                  str([properties["zones"].get("shown_for"), properties["bars"].get("shown_for")]))
    harness.check("highlight is offered for bars only, and set takes typed values",
                  gauge.actions["highlight"].get("for_kinds") == ["bars"] and gauge.actions["set"].get("target_kinds") == [], str(gauge.actions))


def test_choose_from_names_a_list_of_ids_of_the_data_and_shown_text_a_text_field_of_its_items():
    choose_list = _find_fields_with(key="choose_from")
    harness.check("an arrow's ends, a line's speaker and a task's waits choose from the data",
                  {(template, name) for template, _, name, _ in choose_list} >= {("flowchart", "from"), ("flowchart", "to"), ("dialogue", "by")},
                  str([(template, name) for template, _, name, _ in choose_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, _, name, field in choose_list:
        path_list = [field["choose_from"]] if isinstance(field["choose_from"], str) else field["choose_from"]     # one list of ids, or several (a move's person or car)
        found_list = [LIST_ID_PATH.match(path) or PLAIN_LIST_PATH.match(path) for path in path_list]     # a list of items, or of plain texts
        is_text = field.get("type") == "string" or (field.get("type") == ["string", "array"] and field.get("items", {}).get("choose_from") == field["choose_from"])   # a name or a list of them (a move's objects)
        if not (is_text and all(found_list)
                and all(contract_dict[template].data_schema["properties"].get(found.group(1), {}).get("type") == "array" for found in found_list)
                and all(path in contract_dict[template].id_paths.values() for path in path_list)):
            wrong_list.append((template, name, field["choose_from"]))
    harness.check("the graph walk's and the globe's lines and arcs and the git history's branches and parents choose from the data",
                  {(template, name) for template, _, name, _ in choose_list}
                  >= {("graph_walk", "from"), ("graph_walk", "to"), ("globe", "from"), ("globe", "to"), ("git_history", "branch")},
                  str([(template, name) for template, _, name, _ in choose_list]))
    parent_schema = contract_dict["git_history"].data_schema["properties"]["commits"]["items"]["properties"]["parents"]["items"]
    harness.check("a commit's parents are a choice of the commits", parent_schema.get("choose_from") == "commits[].id", str(parent_schema))
    gantt_wait = contract_dict["gantt"].data_schema["properties"]["tasks"]["items"]["properties"]["after"]["items"]
    harness.check("each choose_from is the id path of a list of the data and sits on a text", not wrong_list, str(wrong_list))
    harness.check("a task's waits are a choice of the tasks", gantt_wait.get("choose_from") == "tasks[].id", str(gantt_wait))
    shown_list = _find_fields_with(key="shown_text")
    harness.check("the boxes, levels, tasks, people and lines show a text of their own",
                  {(template, name) for template, _, name, _ in shown_list}
                  >= {("flowchart", "nodes"), ("funnel", "levels"), ("gantt", "tasks"), ("dialogue", "characters"), ("dialogue", "lines"),
                      ("graph_walk", "nodes"), ("globe", "places"), ("git_history", "commits"), ("gauge", "bars")},
                  str([(template, name) for template, _, name, _ in shown_list]))
    def _is_text(template: str, field: dict) -> bool:
        """A text field of the items ("name"), or a place in a list of texts ("cells[0]", a table row's first cell)."""

        owner = field["items"] if "items" in field else field      # a list's items, or one thing alone (a closing line)
        properties = _resolve_ref(schema=owner, contract=contract_dict[template]).get("properties", {})
        place = re.fullmatch(r"(\w+)\[(\d+)\]", field["shown_text"])
        if place:
            return properties.get(place.group(1), {}).get("items", {}).get("type") == "string"
        return properties.get(field["shown_text"], {}).get("type") == "string"

    bad_list = [(template, name, field["shown_text"]) for template, _, name, field in shown_list if not _is_text(template, field)]
    harness.check("the tree's nodes show their words, and a node's children are nodes",
                  {(template, name) for template, _, name, _ in shown_list} >= {("tree", "children"), ("unit_chart", "items"), ("venn", "sets"), ("venn", "items")},
                  str([(template, name) for template, _, name, _ in shown_list]))
    harness.check("each shown_text is a text field of the list's items", not bad_list, str(bad_list))


def test_enum_titles_say_each_choice_in_words_and_name_no_other():
    found_list = _find_fields_with(key="enum_titles")
    harness.check("the flowchart's shape reads in words (a colour is a colour field with its own names, checked by its own test)",
                  {(template, name) for template, _, name, _ in found_list}
                  >= {("flowchart", "shape")},
                  str([(template, name) for template, _, name, _ in found_list]))
    choices_of_a_tick = ["false", "true"]     # a tick lists no choices: it is yes or no
    wrong_list = [(template, name) for template, _, name, field in found_list
                  if not (set(field["enum_titles"]) == set(field.get("enum", choices_of_a_tick))
                          and ("enum" in field or field.get("type") == "boolean")
                          and all(isinstance(word, str) and 0 < len(word) <= 40 for word in field["enum_titles"].values())
                          and len(set(field["enum_titles"].values())) == len(field["enum_titles"]))]
    harness.check("each enum_titles gives every choice its own words of 1 to 40 characters and names no other choice", not wrong_list, str(wrong_list))


def test_fits_in_names_a_number_beside_the_field_and_a_number_of_the_data():
    found_list = _find_fields_with(key="fits_in")
    harness.check("the gantt's length, a unit chart's group count and a thing's places must fit inside a total",
                  {(template, name) for template, _, name, _ in found_list} >= {("gantt", "length"), ("unit_chart", "count"), ("unit_chart", "places")},
                  str([(template, name) for template, _, name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, owner, name, field in found_list:
        fit = field["fits_in"]
        data_properties = contract_dict[template].data_schema["properties"]
        inside = data_properties.get(fit.get("inside"), {})
        is_beside_right = "with" not in fit or owner["properties"].get(fit["with"], {}).get("type") in ("number", "integer")     # a number beside the field
        is_sum_right = "sum_of" not in fit or (SUM_OF_PATH.match(fit["sum_of"]) is not None
                                                and data_properties.get(SUM_OF_PATH.match(fit["sum_of"]).group(1), {}).get("type") == "array"
                                                and SUM_OF_PATH.match(fit["sum_of"]).group(2) == name)                   # the same number of every item of a list of the data
        if not (field.get("type") in ("number", "integer") and inside.get("type") in ("number", "integer") and is_beside_right and is_sum_right
                and not ("with" in fit and "sum_of" in fit)):
            wrong_list.append((template, name, fit))
    harness.check("each fits_in names a number of the data, and a number beside the field or the sum of that number over a list of the data, or neither",
                  not wrong_list, str(wrong_list))
    unit = contract_dict["unit_chart"]
    harness.check("the unit chart's group counts together and each thing's places stay inside its total",
                  unit.data_schema["properties"]["groups"]["items"]["properties"]["count"]["fits_in"] == {"sum_of": "groups[].count", "inside": "total"}
                  and unit.data_schema["properties"]["items"]["items"]["properties"]["places"]["fits_in"] == {"inside": "total"},
                  str(unit.data_schema["properties"]["groups"]))
    harness.check("the unit chart's own example fits inside its total",
                  sum(group["count"] for group in unit.example["data"]["groups"]) <= unit.example["data"]["total"]
                  and all(thing.get("places", 1) <= unit.example["data"]["total"] for thing in unit.example["data"]["items"]), str(unit.example["data"]))
    gantt = contract_dict["gantt"]
    runs_past = [task["id"] for task in gantt.example["data"]["tasks"] if task["start"] + task["length"] > gantt.example["data"]["span"]]
    harness.check("the gantt's own example fits inside its timeline", not runs_past, str(runs_past))


def test_shown_for_names_a_sibling_field_and_choices_that_field_offers():
    found_list = _find_fields_with(key="shown_for")
    harness.check("the app screen shows some of its boxes by kind and by device",
                  {(template, name) for template, _, name, _ in found_list}
                  >= {("app_screen", "placeholder"), ("app_screen", "secret"), ("app_screen", "side"), ("app_screen", "tone"),
                      ("app_screen", "url"), ("gauge", "zones"), ("gauge", "bars")}, str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = []
    for template, owner, name, field in found_list:
        for key, choice_list in field["shown_for"].items():
            sibling = owner["properties"].get(key, {})
            offered = [True, False] if sibling.get("type") == "boolean" else sibling.get("enum", [])     # a ticked or unticked box offers true and false
            if not (isinstance(choice_list, list) and choice_list and set(choice_list) <= set(offered)):
                wrong_list.append((template, name, key, choice_list))
    harness.check("each shown_for key is a field beside it, with choices it offers", not wrong_list, str(wrong_list))
    pie = web_template_contract_service.load_web_template_contracts()["pie"]
    harness.check("the pie's figure in the centre shows only for a donut, and its own example is a donut",
                  pie.data_schema["properties"]["centre"]["shown_for"] == {"donut": [True]} and pie.example["data"]["donut"] is True,
                  str(pie.data_schema["properties"]["centre"]))


def _required_names(schema: object) -> set[str]:
    """Give me every key some object of the schema requires (the keys of a `required` list, however deep)."""

    names: set[str] = set()
    if isinstance(schema, dict):
        if isinstance(schema.get("required"), list):
            names.update(name for name in schema["required"] if isinstance(name, str))
        for child in schema.values():
            names |= _required_names(child)
    elif isinstance(schema, list):
        for child in schema:
            names |= _required_names(child)

    return names


def test_a_default_of_true_is_what_the_page_draws_when_the_value_is_missing():
    found_list = _find_fields_with(key="default")
    harness.check("bits draws its place values and its number unless told not to",
                  {(template, name) for template, _, name, _ in found_list} >= {("bits", "show_places"), ("bits", "show_value")},
                  str([(template, name) for template, _, name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, _, name, field in found_list:
        page_text = (config.WEB_TEMPLATES_DIR / f"{template}.html").read_text(encoding="utf-8")
        if "graph_kit.js" in page_text:      # the flowchart and the state machine read their `look` through the graph kit
            page_text += (config.WEB_TEMPLATES_DIR.parent / "kit" / "graph_kit.js").read_text(encoding="utf-8")
        if "place_tag_kit.js" in page_text:      # the place's name tag and its settings (`tag`)
            page_text += (config.WEB_TEMPLATES_DIR.parent / "kit" / "place_tag_kit.js").read_text(encoding="utf-8")
        if isinstance(field["default"], str):         # a choice's word, one of its choices, which the page takes a missing value for (`move.kind || "move"`, `data.fill ?? "pale"`), or which it never asks for, since it asks for the others only
            is_asked_for = re.search(rf'(?<!\.action) === "{field["default"]}"', page_text) is not None      # `event.action === "say"` asks for an action, never for the box
            is_right = field["default"] in field.get("enum", []) and (f'.{name} || "{field["default"]}"' in page_text or f'.{name} ?? "{field["default"]}"' in page_text or not is_asked_for)
        elif isinstance(field["default"], (int, float)) and not isinstance(field["default"], bool):     # a number: what the page draws for a missing one (`data.top || 8`, `data.gap ?? 0.28`), or what a new object of required numbers starts with, inside the box's range
            is_in_range = field.get("minimum", field["default"]) <= field["default"] <= field.get("maximum", field["default"])
            is_right = is_in_range and (f"data.{name} || {field['default']}" in page_text or f".{name} ?? {field['default']}" in page_text
                                        or f"{name.upper()}_PX = {field['default']}" in page_text or name in _required_names(contract_dict[template].data_schema))
        elif isinstance(field["default"], list):      # a pair a new object of required places starts with (a trend line's two ends)
            is_right = name in _required_names(contract_dict[template].data_schema)
        elif field["default"] is False:               # a missing flag is false in every page
            is_right = field.get("type") == "boolean"
        else:      # a true: the page treats a missing flag as true (`data.x !== false`, or `item.x === false` for the ones it hides)
            is_right = field.get("type") == "boolean" and field["default"] is True and (f".{name} !== false" in page_text or f".{name} === false" in page_text)
        if not is_right:
            wrong_list.append((template, name, field["default"]))
    harness.check("each default is a true, or the first choice of a field, that the template's page treats a missing value as", not wrong_list, str(wrong_list))
    harness.check("the motion's kind starts as a move", ("motion", "kind") in {(template, name) for template, _, name, _ in found_list},
                  str([(template, name) for template, _, name, _ in found_list]))
    harness.check("the racing bars' number of bars starts as the 8 its page draws when the box is empty", ("racing_bars", "top") in {(template, name) for template, _, name, _ in found_list},
                  str([(template, name) for template, _, name, _ in found_list]))


def test_a_hint_is_one_short_line_of_text():
    found_list = _find_fields_with(key="hint")
    harness.check("the bits' box says what it takes", ("bits", "bits") in {(template, name) for template, _, name, _ in found_list},
                  str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = [(template, name, field["hint"]) for template, _, name, field in found_list
                  if not (isinstance(field["hint"], str) and 0 < len(field["hint"]) <= 80 and "\n" not in field["hint"])]
    harness.check("each hint is a text of 1 to 80 characters on one line", not wrong_list, str(wrong_list))


def test_what_a_pull_does_is_said_in_one_line_of_a_phone_defect():
    # Defect: "Pull one end to another number, or its middle to move all of it." took two lines under a phone's picture, and the second one was cut.
    # Fix: such a line has at most 56 letters, what a phone of 390 px shows in one.
    long_list = [(template, field["pull_hint"]) for template, _, _, field in _find_fields_with(key="pull_hint") if len(field["pull_hint"]) > 56]
    harness.check("each pull_hint fits one line of a phone", not long_list, str(long_list))


def test_less_than_names_a_number_of_the_data_and_the_example_stays_below_it():
    found_list = [(template, name, field) for template, _, name, field in _find_fields_with(key="less_than")]
    found_list += [(template, "bucket", place) for template, place in _find_places_with(key="less_than")]
    harness.check("the hash table's bucket stays below its table's buckets and below the buckets after a resize",
                  {(template, field["less_than"]) for template, _, field in found_list} >= {("hash_table", "buckets"), ("hash_table", "resize.buckets")},
                  str([(template, field["less_than"]) for template, _, field in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, name, field in found_list:
        data = contract_dict[template].example["data"]
        owner_schema = contract_dict[template].data_schema
        for key in field["less_than"].split("."):
            owner_schema = owner_schema["properties"].get(key, {})
        if not (field.get("type") == "integer" and owner_schema.get("type") == "integer" and _read_number_at(data=data, path=field["less_than"]) > 0):
            wrong_list.append((template, name, field["less_than"]))
    harness.check("each less_than is a whole number box that names a whole number of the data the example holds", not wrong_list, str(wrong_list))
    hash_table = contract_dict["hash_table"]
    data = hash_table.example["data"]
    own_list = [(place, bucket) for place, bucket in data["entries"] if bucket >= data["buckets"]]
    after_list = [(place, bucket) for place, bucket in data["resize"]["entries"] if bucket >= data["resize"]["buckets"]]
    harness.check("the hash table's own example keeps every bucket inside its table, before and after the resize", not own_list + after_list,
                  str(own_list + after_list))


def _find_places_with(key: str) -> list[tuple[str, dict]]:
    """Give me (template, the place's schema) for every place of a pair (`prefixItems`), at any depth, whose schema holds `key`."""

    found_list = []

    def walk(template: str, schema: object) -> None:
        if isinstance(schema, list):
            for item in schema:
                walk(template=template, schema=item)
        elif isinstance(schema, dict):
            for place in schema.get("prefixItems", []):
                if isinstance(place, dict) and key in place:
                    found_list.append((template, place))
            for child in schema.values():
                walk(template=template, schema=child)

    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        walk(template=template, schema=contract.data_schema)

    return found_list


def test_animation_number_marks_a_whole_number_that_names_an_animation_and_the_example_stays_inside_its_scene():
    found_list = _find_fields_with(key="animation_number")
    harness.check("the hosts' steps and shots name an animation", {(template, name) for template, _, name, _ in found_list} >= {("hosts", "animation")},
                  str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = [(template, name, field) for template, _, name, field in found_list
                  if not (field["animation_number"] is True and field.get("type") == "integer" and field.get("minimum") == 1)]
    harness.check("each animation_number is true on a whole number that counts from 1", not wrong_list, str(wrong_list))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    animation_count = max(event["animation"] for event in contract_dict["hosts"].example["events"])
    past_list = [item for list_key in ("steps", "shots") for item in contract_dict["hosts"].example["data"][list_key] if item["animation"] > animation_count]
    harness.check("the hosts' own steps and shots name animations the example's events reach", not past_list, str(past_list))
    harness.check("the motion's sceneries, moves and props name an animation of the scene",
                  {(template, name) for template, _, name, _ in found_list} >= {("motion", "animation")} and
                  len([1 for template, _, _, _ in found_list if template == "motion"]) == 3,
                  str([(template, name) for template, _, name, _ in found_list]))


def _read_animation_numbers(schema: object, value: object) -> list[int]:
    """Give me every animation number the data holds in a field the schema marks `animation_number` (at any depth)."""

    found_list = []
    if isinstance(schema, dict) and schema.get("animation_number") is True and isinstance(value, int):
        found_list.append(value)
    if isinstance(schema, dict) and isinstance(value, dict):
        for name, child in schema.get("properties", {}).items():
            found_list += _read_animation_numbers(schema=child, value=value.get(name))
    if isinstance(schema, dict) and isinstance(value, list):
        for item in value:
            found_list += _read_animation_numbers(schema=schema.get("items", {}), value=item)

    return found_list


def test_every_contracts_example_names_only_animations_its_scene_has_defect():
    # Defect: a new motion scene was made from the contract's example, whose moves and second scenery named animation 3 while its actions reached
    # animation 2, so the scene started with 2 animations and the page refused it ("names animation 3, which the timeline does not have").
    # Fix: the example's events reach animation 3 (a `show` of the guest), and this test keeps every example's animation numbers inside its events' animations.
    wrong_list = []
    for template, contract in web_template_contract_service.load_web_template_contracts().items():
        named_list = _read_animation_numbers(schema=contract.data_schema, value=contract.example["data"])
        event_animation = max((event["animation"] for event in contract.example["events"]), default=1)
        if named_list and max(named_list) > event_animation:
            wrong_list.append((template, max(named_list), event_animation))
    harness.check("no example's data names an animation past the last animation of its events", not wrong_list, str(wrong_list))


def test_grid_of_names_the_two_lists_whose_sizes_the_numbers_follow_and_the_example_fills_them():
    found_list = _find_fields_with(key="grid_of")
    harness.check("the heat map's numbers fill its rows and columns", {(template, name) for template, _, name, _ in found_list} == {("heat_map", "values")},
                  str([(template, name) for template, _, name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, owner, name, field in found_list:
        grid_of = field["grid_of"]
        data = contract_dict[template].example["data"]
        is_whole = (set(grid_of) == {"rows", "columns"}
                    and all(owner["properties"].get(grid_of[axis], {}).get("type") == "array" for axis in ("rows", "columns"))
                    and field.get("type") == "array")
        if not is_whole or len(data[name]) != len(data[grid_of["rows"]]) or any(len(row) != len(data[grid_of["columns"]]) for row in data[name]):
            wrong_list.append((template, name, grid_of))
    harness.check("each grid_of names a list of rows and a list of columns beside it, and the example's numbers fill them exactly", not wrong_list, str(wrong_list))


def test_target_cells_name_two_lists_of_ids_and_the_example_names_held_cells():
    found_list = _find_actions_with(key="target_cells")
    harness.check("the heat map's highlight names a cell by its row and its column", {(template, action_name) for template, action_name, _ in found_list}
                  == {("heat_map", "highlight")}, str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        cells = action["target_cells"]
        is_whole = (set(cells) == {"rows", "columns", "join"} and cells["rows"] in contract.id_paths.values()
                    and cells["columns"] in contract.id_paths.values() and isinstance(cells["join"], str) and len(cells["join"]) == 1)
        if not is_whole:
            wrong_list.append((template, action_name, cells))
            continue
        row_list = [str(row) for row in contract.example["data"][PLAIN_LIST_PATH.match(cells["rows"]).group(1)]]
        column_list = [str(column) for column in contract.example["data"][PLAIN_LIST_PATH.match(cells["columns"]).group(1)]]
        for event in contract.example["events"]:
            if event["action"] == action_name:
                for target in event.get("targets", []):
                    parts = target.split(cells["join"])
                    if not (len(parts) == 2 and parts[0] in row_list and parts[1] in column_list) and target not in row_list + column_list:
                        wrong_list.append((template, action_name, target))
    harness.check("each target_cells names the contract's lists of rows and columns and a one-character join, and the example's targets are rows, "
                  "columns or held cells", not wrong_list, str(wrong_list))


def test_event_fields_describe_the_settings_of_an_action_and_the_example_uses_only_those():
    found_list = _find_actions_with(key="event_fields")
    harness.check("the hosts' hologram, its move and its end have settings of their own",
                  {(template, action_name) for template, action_name, _ in found_list}
                  >= {("hosts", "hologram"), ("hosts", "hologram_move"), ("hosts", "hologram_off")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        for key, field in action["event_fields"].items():
            is_right = isinstance(field, dict) and isinstance(field.get("type"), str)
            if is_right and "choose_from" in field:
                is_right = field["choose_from"] in contract.id_paths.values()
            if is_right and "enum" in field and "default" in field:
                is_right = field["default"] in field["enum"]
            if is_right and "enum_titles" in field:
                is_right = set(field["enum_titles"]) <= set(field["enum"])
            if not is_right:
                wrong_list.append((template, action_name, key))
        for event in contract.example["events"]:
            if event["action"] == action_name:
                extra = set(event) - {"animation", "action", "targets", "at"} - set(action["event_fields"])
                wrong_list += [(template, action_name, sorted(extra))] if extra else []
    harness.check("each event field is a typed box whose choices, default and titles agree, and the example's events name no setting the action lacks",
                  not wrong_list, str(wrong_list))


def test_distinct_names_the_keys_of_a_place_and_the_example_shares_none():
    found_list = _find_fields_with(key="distinct")
    harness.check("the isometric's tiles, the matrix's items, the map's places and the physics' bodies and ramps stand on places of their own",
                  {(template, name) for template, _, name, _ in found_list}
                  >= {("isometric", "tiles"), ("matrix", "items"), ("map", "places"), ("physics", "bodies"), ("physics", "ramps"),
                      ("physics", "pendulums"), ("scene_3d", "people"), ("scene_3d", "objects"), ("face_tour", "faces"), ("screen_recording", "marks")},
                  str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = []
    for template, _, name, field in found_list:
        distinct = field["distinct"]
        item_properties = field["items"]["properties"]
        # a key that is a pair of numbers (a pendulum's pivot, with a title and a range for each of its two places) counts as two places
        key_count = sum(len(item_properties.get(key, {}).get("prefixItems", [None])) for key in distinct["keys"])
        if "within" in distinct:      # large things that come and go: a step apart inside these shares of the frame, and the place of one with no numbers
            is_whole = (set(distinct) == {"keys", "step", "unset", "within"} and len(distinct["step"]) == len(distinct["unset"]) == key_count >= 2
                        and 0 <= distinct["within"][0] < distinct["within"][1] <= 1
                        and all(item_properties.get(key, {}).get("type") == "number" for key in distinct["keys"]))
        elif "unset" in distinct:      # whole-number places with the value that stands for no place (a grid's column and row)
            # `clear_of`: the list whose links run over the grid, so a new item stands on none of them
            is_whole = (set(distinct) - {"clear_of"} == {"keys", "unset"} and len(distinct["unset"]) == key_count >= 2
                        and all(item_properties.get(key, {}).get("type") == "integer" for key in distinct["keys"]))
        elif "in_frame" in distinct:      # the middle of a picture in the frame's pixels: its size says how far a new one stands away
            is_whole = (distinct == {"keys": ["x", "y"], "in_frame": True}
                        and all("frame_range" in item_properties.get(key, {}) for key in distinct["keys"])
                        and all(item_properties.get(key, {}).get("type") == "number" for key in ("width", "height")))
        else:                        # number places a new item starts a step from the last one (a matrix item's x and y)
            # `sizes`: the keys of a box's width and height, so a new box ends inside its photo
            is_whole = (set(distinct) - {"sizes"} == {"keys", "step"} and len(distinct["step"]) == key_count >= 2
                        and all(item_properties.get(key, {}).get("type") == "number" for key in distinct.get("sizes", []))
                        and all(item_properties.get(key, {}).get("type") in ("number", "array") for key in distinct["keys"])
                        and all(isinstance(step, (int, float)) and not isinstance(step, bool) and step > 0 for step in distinct["step"]))
        if not is_whole:
            wrong_list.append((template, name, distinct))
    harness.check("each distinct names two or more keys of the items: whole numbers with the value each stands for when empty, or numbers with the step a "
                  "new item starts at from the last one", not wrong_list, str(wrong_list))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    tile_list = contract_dict["isometric"].example["data"]["tiles"]
    place_list = [(tile.get("column"), tile.get("row")) for tile in tile_list if "column" in tile or "row" in tile]
    harness.check("the isometric's own example puts no two tiles on one place", len(place_list) == len(set(place_list)), str(place_list))
    harness.check("the map's and the matrix's own examples put no two items on one place",
                  len({(place["lon"], place["lat"]) for place in contract_dict["map"].example["data"]["places"]}) == len(contract_dict["map"].example["data"]["places"])
                  and len({(item["x"], item["y"]) for item in contract_dict["matrix"].example["data"]["items"]}) == len(contract_dict["matrix"].example["data"]["items"]),
                  "an example that stacks two items shows the fault the form warns about")
    physics_data = contract_dict["physics"].example["data"]
    harness.check("the physics' own example puts no two bodies and no two ramps on one place, and a ramp stays inside the range a new one is given",
                  len({(body["x"], body["y"]) for body in physics_data["bodies"]}) == len(physics_data["bodies"])
                  and all(100 <= ramp["x"] <= 1820 and 140 <= ramp["y"] <= 950 for ramp in physics_data["ramps"]), str(physics_data))


def test_needs_data_names_a_part_of_the_data_the_action_plays_and_the_example_holds_it():
    found_list = _find_actions_with(key="needs_data")
    harness.check("the hash table's resize needs the table after resizing and the layer stack's send needs two stacks",
                  {(template, action_name, json.dumps(action["needs_data"])) for template, action_name, action in found_list}
                  >= {("hash_table", "resize", '"resize"'), ("layer_stack", "send", '{"pair": true}'),
                      ("number_line", "caption", '"caption"'), ("scatter", "curve", '"curve"'), ("unit_chart", "caption", '"caption"'),
                      ("unit_chart", "put", '{"icon": "square"}'), ("unit_chart", "grow", '{"icon": "square"}'), ("unit_chart", "take_out", '{"icon": "square"}')},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in found_list:
        contract = contract_dict[template]
        needed_dict = action["needs_data"] if isinstance(action["needs_data"], dict) else {action["needs_data"]: None}    # a part, or parts with the value each holds
        is_played = any(event["action"] == action_name for event in contract.example["events"])
        if not all(key in contract.data_schema["properties"] and (not is_played or (key in contract.example["data"] and value in (None, contract.example["data"][key])))
                   for key, value in needed_dict.items()):
            wrong_list.append((template, action_name, action["needs_data"]))
    harness.check("each needs_data is a part of the data (or parts with the value each holds), and the example that plays the action holds it",
                  not wrong_list, str(wrong_list))


def test_ordered_targets_and_group_titles_name_kinds_of_ids_the_contract_has():
    ordered_list = _find_actions_with(key="ordered_targets")
    harness.check("the isometric's show and send and the sankey's flow and trace play their targets in order", {(template, action_name) for template, action_name, _ in ordered_list}
                  >= {("app_screen", "show"), ("chalkboard", "write"), ("chalkboard", "arrow"), ("chalkboard", "point"),
                      ("isometric", "show"), ("isometric", "send"), ("sankey", "flow"), ("sankey", "trace"), ("state_machine", "show"), ("svg_drawing", "build"),
                      ("terminal", "type"), ("tree", "show"), ("tree", "walk")}, str([(template, action_name) for template, action_name, _ in ordered_list]))
    harness.check("each ordered_targets is true", all(action["ordered_targets"] is True for _, _, action in ordered_list), str(ordered_list))
    titled_list = _find_actions_with(key="target_group_titles")
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = [(template, action_name, action["target_group_titles"]) for template, action_name, action in titled_list
                  if not (isinstance(action["target_group_titles"], dict) and action["target_group_titles"]
                          and set(action["target_group_titles"]) <= set(contract_dict[template].id_paths)
                          and all(isinstance(title, str) and 0 < len(title) <= 24 for title in action["target_group_titles"].values()))]
    harness.check("each target_group_titles gives a title of 1 to 24 characters to kinds of id the contract names", not wrong_list, str(wrong_list))
    harness.check("the isometric's show titles its tiles and its links, and the matrix's highlight its quadrants and its items",
                  {(template, action_name) for template, action_name, _ in titled_list}
                  == {("isometric", "show"), ("matrix", "highlight"), ("state_machine", "show"), ("scene_3d", "show"), ("scene_3d", "highlight")},
                  str([(template, action_name) for template, action_name, _ in titled_list]))


def test_changed_by_names_the_actions_that_grow_or_shrink_the_list_a_target_number_counts():
    found_list = [(template, action_name, action["target_numbers"]) for template, action_name, action in _find_actions_with(key="target_numbers")
                  if "changed_by" in action["target_numbers"]]
    harness.check("the linked list's nodes and the cells of a stack or a queue are counted as the earlier steps leave them",
                  {(template, action_name) for template, action_name, _ in found_list}
                  == {("linked_list", "highlight"), ("linked_list", "done")} | {("data_structure", name) for name in ("highlight", "done", "cross_out")},
                  str([(template, action_name) for template, action_name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = [(template, action_name, rule) for template, action_name, rule in found_list
                  if not (isinstance(rule["changed_by"], dict) and rule["changed_by"]
                          and all(name in contract_dict[template].actions and isinstance(change, int) and not isinstance(change, bool) and change != 0
                                  for name, change in rule["changed_by"].items()))]
    harness.check("each changed_by gives a change other than none to actions the contract has", not wrong_list, str(wrong_list))


def test_kind_choices_gives_each_alternative_of_a_one_of_its_title():
    found_list = _find_fields_with(key="kind_choices")
    harness.check("the map's view and a hardware block's drawing are chosen by titles",
                  {(template, name) for template, _, name, _ in found_list} >= {("map", "view"), ("hardware_stack", "icon")},
                  str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = []
    for template, _, name, field in found_list:
        choice = field["kind_choices"]
        kind_list = choice["kinds"]
        is_whole = (set(choice) <= {"unset", "kinds"} and isinstance(field.get("oneOf"), list) and len(kind_list) == len(field["oneOf"])
                    and isinstance(choice.get("unset", ""), str) and all(isinstance(kind, dict) and set(kind) <= {"title", "start"}
                                                                          and isinstance(kind.get("title"), str) and kind["title"] for kind in kind_list)
                    and len({kind["title"] for kind in kind_list}) == len(kind_list))
        if is_whole:
            is_whole = all(jsonschema.Draft202012Validator(field["oneOf"][index]).is_valid(kind["start"])
                           for index, kind in enumerate(kind_list) if "start" in kind)
        if not is_whole:
            wrong_list.append((template, name, choice))
    harness.check("each kind_choices gives one distinct title to each alternative of the one-of it sits in, and a start the alternative takes", not wrong_list, str(wrong_list))


def test_names_from_names_a_list_of_names_and_value_prefix_and_start_between_name_parts_of_the_data():
    names_list = _find_fields_with(key="names_from")
    harness.check("the map's countries, rivers and travelling things, and the gantt's unit of time, name the list they take their names from",
                  {(template, name, field["names_from"]["list"]) for template, _, name, field in names_list}
                  == {("map", "country", "countries"), ("map", "name", "rivers"), ("map", "src", "objects"), ("gantt", "unit", "time_units")},
                  str([(template, name) for template, _, name, _ in names_list]))
    wrong_list = [(template, name, field["names_from"]) for template, _, name, field in names_list
                  if not (field.get("type") == "string" and isinstance(field["names_from"].get("is_checked"), bool)
                          and (isinstance(field["names_from"].get("unknown"), str) and 0 < len(field["names_from"]["unknown"]) <= 40
                               if field["names_from"]["is_checked"] else "unknown" not in field["names_from"]))]
    harness.check("each names_from is on a text box, says whether a name outside the list is wrong, and then says it in 1 to 40 characters", not wrong_list, str(wrong_list))
    prefix_list = _find_fields_with(key="value_prefix")
    harness.check("the map's src hides its `object:` start",
                  sorted((template, name, field["value_prefix"]) for template, _, name, field in prefix_list) == [("map", "src", "object:")],
                  str(prefix_list))
    between_list = _find_fields_with(key="start_between")
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, owner, name, field in between_list:
        rule = field["start_between"]
        list_name_list = rule["list"] if isinstance(rule["list"], list) else [rule["list"]]
        part_properties_list = [contract_dict[template].data_schema["properties"].get(list_name, {}).get("items", {}).get("properties", {})
                                for list_name in list_name_list]
        place_count = field["items"].get("minItems") or field.get("minItems") or 0
        if not (field.get("type") == "array" and all(rule["id"] in part_properties for part_properties in part_properties_list)
                and len(rule["at"]) == place_count and len(rule["keys"]) in (1, 2)
                and all(part_properties.get(key, {}).get("type") == "number" for part_properties in part_properties_list for key in rule["at"])
                and all(key in owner["properties"] for key in rule["keys"])
                and ("step" not in rule or (len(rule["step"]) == len(rule["at"]) and all(isinstance(step, (int, float)) for step in rule["step"])))):
            wrong_list.append((template, name, rule))
    harness.check("each start_between names one or two boxes of the item, one or more lists of the data, their id box and number boxes as many as a new item's places, and a step for each", not wrong_list, str(wrong_list))


def test_removing_page_only_words_takes_the_new_form_words_and_keeps_a_field_named_like_them():
    schema = {"properties": {"src": {"type": "string", "value_prefix": "object:", "names_from": {"list": "objects", "is_checked": False}},
                             "view": {"oneOf": [{"const": "world"}], "kind_choices": {"unset": "Fit", "kinds": [{"title": "World"}]}},
                             "via": {"type": "array", "start_between": {"keys": ["from", "to"], "list": "places", "id": "id", "at": ["lon", "lat"]}},
                             "places": {"type": "array", "distinct": {"keys": ["lon", "lat"], "step": [10, 10]}},
                             "x": {"type": "number", "frame_range": {"axis": "x", "margin": 40}},
                             "picture": {"type": "string", "prefix_choices": [{"value": "object:", "title": "Library"}]},
                             "kind": {"enum": ["move", "hop"], "default": "move"},
                             "pivot": {"type": "array", "prefixItems": [{"type": "number", "default": 960}]},
                             "names_from": {"type": "string"}, "value_prefix": {"type": "string"}, "kind_choices": {"type": "string"}, "start_between": {"type": "string"},
                             "frame_range": {"type": "string"}, "prefix_choices": {"type": "string"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"src": {"type": "string"}, "view": {"oneOf": [{"const": "world"}]}, "via": {"type": "array"}, "places": {"type": "array"},
                               "x": {"type": "number"}, "picture": {"type": "string"}, "kind": {"enum": ["move", "hop"]},
                               "pivot": {"type": "array", "prefixItems": [{"type": "number"}]},
                               "names_from": {"type": "string"}, "value_prefix": {"type": "string"}, "kind_choices": {"type": "string"},
                               "start_between": {"type": "string"}, "frame_range": {"type": "string"}, "prefix_choices": {"type": "string"}}}
    harness.check("the new words go from each field, and a field named like one is kept", stripped == expected, str(stripped))


def test_prefix_choices_name_the_kinds_of_picture_a_box_starts_with_and_frame_range_names_an_axis():
    prefix_list = _find_fields_with(key="prefix_choices")
    harness.check("the motion's objects and its thought clouds, the film reel's frames, the unit chart's things, the screen "
                  "recording and the versus sides choose the kind of their picture",
                  {(template, name) for template, _, name, _ in prefix_list}
                  >= {("arcade_machine", "src"), ("brush_photo", "src"), ("face_tour", "src"), ("film_reel", "src"),
                      ("footage_mix", "src"), ("game_cabinet", "src"), ("lineup", "src"), ("motion", "src"),
                      ("place_dive", "src"), ("screen_recording", "src"),
                      ("spotlight_photo", "src"), ("unit_chart", "src"),
                      ("versus", "src")}, str(prefix_list))
    wrong_list = []
    for template, _, name, field in prefix_list:
        kind_list = field["prefix_choices"]
        is_whole = (field.get("type") == "string" and "value_prefix" not in field
                    and all(set(kind) <= {"value", "title", "names_from"} and kind["value"].endswith(":") and 0 < len(kind.get("title", "")) <= 40 for kind in kind_list)
                    and len({kind["value"] for kind in kind_list}) == len(kind_list)
                    and all(set(kind["names_from"]) <= {"list", "is_checked", "unknown"} and kind["names_from"]["is_checked"] is False
                            for kind in kind_list if "names_from" in kind))
        if not is_whole:
            wrong_list.append((template, name, kind_list))
    harness.check("each prefix_choices gives every kind a value that ends with a colon and its own title of 1 to 40 characters, and a library list that is not checked", not wrong_list, str(wrong_list))
    motion = web_template_contract_service.load_web_template_contracts()["motion"]
    object_src = motion.data_schema["properties"]["objects"]["items"]["properties"]["src"]
    harness.check("every kind of picture an example object uses is one of its choices",
                  all(any(object_item["src"].startswith(kind["value"]) for kind in object_src["prefix_choices"]) for object_item in motion.example["data"]["objects"]),
                  str(motion.example["data"]["objects"]))
    unit = web_template_contract_service.load_web_template_contracts()["unit_chart"]
    thing_src = unit.data_schema["properties"]["items"]["items"]["properties"]["src"]
    harness.check("a unit chart's thing chooses a picture from the library, a photo or one the writer made, and the example's things use one of them",
                  [kind["value"] for kind in thing_src["prefix_choices"]] == ["object:", "photo:", "resource:"]
                  and all(any(thing["src"].startswith(kind["value"]) for kind in thing_src["prefix_choices"]) for thing in unit.example["data"]["items"]),
                  str(thing_src))
    range_list = _find_fields_with(key="frame_range")
    harness.check("the motion's places and its objects' middle stay inside the project's frame",
                  {(template, name) for template, _, name, _ in range_list} >= {("motion", "x"), ("motion", "y")}, str([(template, name) for template, _, name, _ in range_list]))
    moves_item = motion.data_schema["properties"]["moves"]["items"]["properties"]
    object_item = motion.data_schema["properties"]["objects"]["items"]["properties"]
    place_schema_list = [("x", object_item["x"]), ("y", object_item["y"]),
                         *[("to", place) for place in moves_item["to"]["prefixItems"]], *[("via", place) for place in moves_item["via"]["items"]["prefixItems"]]]
    wrong_list = [(name, place) for name, place in place_schema_list
                  if not (place.get("type") == "number" and set(place["frame_range"]) <= {"axis", "margin", "half_of"} and place["frame_range"]["axis"] in ("x", "y")
                          and isinstance(place["frame_range"].get("margin", 0), (int, float)) and place["frame_range"].get("margin", 0) >= 0
                          and place["frame_range"].get("half_of", "width" if place["frame_range"]["axis"] == "x" else "height") in ("width", "height"))]
    harness.check("each frame_range is on a number, names the x or y axis, and gives a margin of 0 or more and the size of the object it halves", not wrong_list, str(wrong_list))
    tall_limit_list = _find_fields_with(key="tall_frame_maximum")
    wrong_list = [(template, name) for template, _, name, field in tall_limit_list
                  if not (field.get("type") == "number" and isinstance(field.get("maximum"), (int, float))
                          and field["tall_frame_maximum"] in ({"axis": "x"}, {"axis": "y"}))]
    harness.check("each tall_frame_maximum is on a number that has its wide-frame maximum and names the x or y axis",
                  not wrong_list and {(template, name) for template, _, name, _ in tall_limit_list} == {("motion", "width"), ("motion", "height")},
                  str(tall_limit_list))
    harness.check("the places a move ends at keep the contract's own wide-frame numbers (40 to 1880), which the page narrows to the project's frame",
                  all(place["minimum"] == 40 and place["maximum"] == 1880 and place["frame_range"]["margin"] == 40 for place in moves_item["to"]["prefixItems"]),
                  str(moves_item["to"]))
    physics_pivot = web_template_contract_service.load_web_template_contracts()["physics"].data_schema["properties"]["pendulums"]["items"]["properties"]["pivot"]
    harness.check("a new pendulum hangs from a place inside the world, each place with a start between its range",
                  [place["default"] for place in physics_pivot["prefixItems"]] == [960, 140]
                  and all(place["minimum"] <= place["default"] <= place["maximum"] for place in physics_pivot["prefixItems"]), str(physics_pivot))


def test_a_motion_move_shows_a_box_only_for_the_kinds_that_use_it():
    moves_item = web_template_contract_service.load_web_template_contracts()["motion"].data_schema["properties"]["moves"]["items"]["properties"]
    page_text = (config.WEB_TEMPLATES_DIR / "motion.html").read_text(encoding="utf-8")
    shown_dict = {name: field["shown_for"]["kind"] for name, field in moves_item.items() if "shown_for" in field}
    harness.check("the words, the picture in the cloud, the line, the places, the size, the turn and the pace each name the kinds that use them",
                  set(shown_dict) == {"text", "src", "trail", "to", "from", "via", "scale", "rotate", "ease"}, str(shown_dict))
    harness.check("a kind named for a box is a kind the motion page plays and reads that box for",
                  all(f'kind === "{kind}"' in page_text or f'"{kind}"' in page_text for kind_list in shown_dict.values() for kind in kind_list), str(shown_dict))
    harness.check("the places, the line and the bends are for a move and a hop, the words for a bubble, a cloud and a label, the picture for a cloud",
                  shown_dict["to"] == ["move", "hop"] and shown_dict["via"] == ["move", "hop"] and shown_dict["from"] == ["move", "hop"] and shown_dict["trail"] == ["move", "hop"]
                  and shown_dict["text"] == ["say", "think", "label"] and shown_dict["src"] == ["think"], str(shown_dict))


def test_every_tool_says_what_it_is_for_in_one_everyday_sentence_and_the_long_actions_do_too():
    contract_list = [(path.name.split(".")[0], json.loads(path.read_text(encoding="utf-8")))
                     for path in sorted(config.WEB_TEMPLATES_DIR.glob("*.contract.json"))]
    tool_wrong_list = [(name, contract.get("hint")) for name, contract in contract_list
                       if not (isinstance(contract.get("hint"), str) and 0 < len(contract["hint"]) <= 100
                               and "\n" not in contract["hint"] and "`" not in contract["hint"] and "_" not in contract["hint"])]
    harness.check("every tool has a hint of 1 to 100 characters, with no code quote and no code name", not tool_wrong_list, str(tool_wrong_list))
    action_wrong_list = [(name, action_name, action["hint"]) for name, contract in contract_list for action_name, action in contract["actions"].items()
                         if "hint" in action and not (isinstance(action["hint"], str) and 0 < len(action["hint"]) <= 160
                                                      and "\n" not in action["hint"] and "`" not in action["hint"] and "_" not in action["hint"])]
    harness.check("an action's hint is one line of 1 to 160 characters, with no code quote and no code name", not action_wrong_list, str(action_wrong_list))
    unhinted_list = [(name, action_name) for name, contract in contract_list for action_name, action in contract["actions"].items()
                     if "hint" not in action and ("`" in action.get("does", "") or re.search(r"[a-z]+_[a-z]+", action.get("does", "")))]
    harness.check("an action whose text names a code word has a hint in everyday words", not unhinted_list, str(unhinted_list))


def test_the_catalogue_the_models_read_holds_no_page_only_key():
    catalogue = web_template_catalogue_service.render_catalogue()
    # `series` is also a field of the bar panels' data (an object or a list there; the page-only key's value is a text)
    shown_list = [key for key in ACTION_KEYS_OF_THE_PAGE + FIELD_KEYS_OF_THE_PAGE + CONTENT_KEYS_OF_THE_PAGE
                  if re.search(rf'"{key}": *"' if key == "series" else f'"{key}"', catalogue)]
    harness.check("no page-only key is written into the models' catalogue", not shown_list, str(shown_list))
    harness.check("no default is written into it either", '"default"' not in catalogue, "a default is for the page's box only")


def test_removing_page_only_words_keeps_a_field_that_is_named_like_one():
    schema = {"properties": {"hint": {"title": "A hint", "type": "string"}, "default": {"type": "integer"},
                             "shown_for": {"type": "string"},
                             "flag": {"type": "boolean", "default": True, "hint": "Why", "shown_for": {"kind": ["a"]}}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"hint": {"type": "string"}, "default": {"type": "integer"}, "shown_for": {"type": "string"},
                               "flag": {"type": "boolean"}}}
    harness.check("the fields keep their names, and the page's words go from each field", stripped == expected, str(stripped))


def test_removing_page_only_words_takes_the_choice_words_and_keeps_a_field_named_like_them():
    schema = {"kind_field": "shape",
              "properties": {"shape": {"enum": ["a", "b"], "enum_titles": {"a": "Big", "b": "Small"}},
                             "to": {"type": "string", "choose_from": "nodes[].id"},
                             "nodes": {"type": "array", "shown_text": "label", "items": {"type": "object"}},
                             "length": {"type": "number", "fits_in": {"with": "start", "inside": "span"}},
                             "choose_from": {"type": "string"}, "shown_text": {"type": "string"}, "enum_titles": {"type": "string"},
                             "fits_in": {"type": "number"}, "kind_field": {"type": "string"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"shape": {"enum": ["a", "b"]}, "to": {"type": "string"}, "nodes": {"type": "array", "items": {"type": "object"}},
                               "length": {"type": "number"}, "choose_from": {"type": "string"}, "shown_text": {"type": "string"},
                               "enum_titles": {"type": "string"}, "fits_in": {"type": "number"}, "kind_field": {"type": "string"}}}
    harness.check("the new words go from each field, and a field named like one is kept", stripped == expected, str(stripped))


def test_removing_page_only_words_takes_the_map_keys_and_the_loop_rule_and_keeps_a_field_named_like_them():
    schema = {"properties": {"values": {"type": "object", "additionalProperties": {"type": "number"}, "keys_from": "items[].id"},
                             "links": {"type": "array", "no_loops": {"from": "from", "to": "to"}},
                             "keys_from": {"type": "string"}, "no_loops": {"type": "boolean"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"values": {"type": "object", "additionalProperties": {"type": "number"}}, "links": {"type": "array"},
                               "keys_from": {"type": "string"}, "no_loops": {"type": "boolean"}}}
    harness.check("the new words go from each field, and a field named like one is kept", stripped == expected, str(stripped))


def test_keys_from_names_a_list_of_the_data_whose_ids_the_keys_of_a_map_follow_and_the_example_holds_a_number_for_each():
    found_list = _find_fields_with(key="keys_from")
    harness.check("the racing bars' values of a period follow the things that race", {(template, name) for template, _, name, _ in found_list} == {("racing_bars", "values")},
                  str([(template, name) for template, _, name, _ in found_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, _, name, field in found_list:
        contract = contract_dict[template]
        id_list = _list_ids_of_example(contract=contract, kind="item") if field["keys_from"] == contract.id_paths.get("item") else []
        is_whole = (field.get("type") == "object" and isinstance(field.get("additionalProperties"), dict) and field["keys_from"] in contract.id_paths.values()
                    and (LIST_ID_PATH.match(field["keys_from"]) or PLAIN_LIST_PATH.match(field["keys_from"])) and id_list)
        if not is_whole or any(set(period["values"]) != set(id_list) for period in contract.example["data"]["periods"]):
            wrong_list.append((template, name, field["keys_from"]))
    harness.check("each keys_from is the id path of a list of the data on a map of numbers, and the example holds one number for each id of the list",
                  not wrong_list, str(wrong_list))


def test_no_loops_names_the_two_boxes_of_a_flow_that_choose_from_the_same_list_and_the_example_has_no_loop():
    found_list = _find_fields_with(key="no_loops")
    harness.check("the sankey's flows may not lead back", {(template, name) for template, _, name, _ in found_list} == {("sankey", "links")},
                  str([(template, name) for template, _, name, _ in found_list]))
    wrong_list = []
    for template, _, name, field in found_list:
        rule = field["no_loops"]
        item_properties = field["items"]["properties"]
        is_whole = (set(rule) == {"from", "to"} and all(rule[end] in item_properties and "choose_from" in item_properties[rule[end]] for end in ("from", "to"))
                    and item_properties[rule["from"]]["choose_from"] == item_properties[rule["to"]]["choose_from"])
        contract = web_template_contract_service.load_web_template_contracts()[template]
        link_list = [(link[rule["from"]], link[rule["to"]]) for link in contract.example["data"][name]] if is_whole else []

        def can_reach(start: str, goal: str, seen: frozenset = frozenset()) -> bool:
            return start == goal or any(can_reach(end, goal, seen | {start}) for begin, end in link_list if begin == start and end not in seen)

        if not is_whole or any(can_reach(end, begin) for begin, end in link_list):
            wrong_list.append((template, name, rule))
    harness.check("each no_loops names the box a flow starts at and the box it ends at, both chosen from one list, and the example has no loop", not wrong_list, str(wrong_list))


def test_path_through_and_min_targets_name_the_flows_a_path_follows_and_the_boxes_it_needs():
    path_list = _find_actions_with(key="path_through")
    harness.check("the sankey's trace follows its flows and the tree's walk follows its branches", {(template, action_name) for template, action_name, _ in path_list} == {("sankey", "trace"), ("tree", "walk")},
                  str([(template, action_name) for template, action_name, _ in path_list]))
    contract_dict = web_template_contract_service.load_web_template_contracts()
    wrong_list = []
    for template, action_name, action in path_list:
        contract = contract_dict[template]
        rule = action["path_through"]
        if "tree" in rule:                                  # a walk down the branches of a node that holds its children: each step goes to a child of the node before
            node_properties = contract.data_schema["properties"].get(rule["tree"], {})
            is_whole = (set(rule) == {"tree", "children", "id"} and isinstance(node_properties, dict) and "$ref" in node_properties
                        and action.get("ordered_targets") is True and action.get("target_ids") is None)
            link_set = set()

            def _collect(node: dict) -> None:
                for child in node.get(rule["children"], []):
                    link_set.add((node[rule["id"]], child[rule["id"]]))
                    _collect(child)

            if is_whole:
                _collect(contract.example["data"][rule["tree"]])
        else:
            item_properties = contract.data_schema["properties"].get(rule.get("list"), {}).get("items", {}).get("properties", {})
            is_whole = (set(rule) == {"list", "from", "to"} and rule["from"] in item_properties and rule["to"] in item_properties
                        and action.get("ordered_targets") is True and action.get("target_ids") in contract.id_paths)
            link_set = {(link[rule["from"]], link[rule["to"]]) for link in contract.example["data"][rule["list"]]} if is_whole else set()
        for event in contract.example["events"]:
            if event["action"] == action_name:
                target_list = event.get("targets", [])
                if not is_whole or any(pair not in link_set for pair in zip(target_list, target_list[1:])):
                    wrong_list.append((template, action_name, target_list))
        if not is_whole:
            wrong_list.append((template, action_name, rule))
    harness.check("each path_through names a list whose items have the two ends, belongs to an ordered action of one kind of id, and the example's paths follow its flows",
                  not wrong_list, str(wrong_list))
    minimum_list = _find_actions_with(key="min_targets")
    harness.check("the sankey's trace and the number line's compare need two targets, and an example event holds at least as many",
                  {(template, action_name) for template, action_name, _ in minimum_list} == {("sankey", "trace"), ("number_line", "compare")},
                  str([(template, action_name) for template, action_name, _ in minimum_list]))
    harness.check("each min_targets is a whole number of 2 or more that no example event falls short of",
                  all(isinstance(action["min_targets"], int) and not isinstance(action["min_targets"], bool) and action["min_targets"] >= 2
                      and all(len(event.get("targets", [])) >= action["min_targets"] for event in contract_dict[template].example["events"] if event["action"] == action_name)
                      for template, action_name, action in minimum_list), str(minimum_list))


def test_the_racing_bars_play_range_is_a_choice_of_the_periods_and_the_periods_are_a_kind_of_id():
    racing = web_template_contract_service.load_web_template_contracts()["racing_bars"]
    harness.check("the periods are ids named by their labels", racing.id_paths.get("period") == "periods[].label", str(racing.id_paths))
    play = racing.actions["play"]
    harness.check("the play range is two optional places, each a period",
                  [(slot["title"], slot["ids"], "optional" in slot) for slot in play["target_slots"]] == [("From period", "period", True), ("To period", "period", True)],
                  str(play["target_slots"]))
    label_list = [period["label"] for period in racing.example["data"]["periods"]]
    harness.check("the example's period labels are each held once", len(set(map(str, label_list))) == len(label_list), str(label_list))


def test_request_response_actions_take_one_kind_of_id_and_its_four_texts_need_words():
    contract = web_template_contract_service.load_web_template_contracts()["request_response"]
    harness.check("send and reply take one exchange or message, a highlight takes cards of either",
                  [(contract.actions[name].get("target_ids"), contract.actions[name].get("max_targets")) for name in ("send", "reply", "highlight")]
                  == [(["exchange", "message"], 1), (["exchange", "message"], 1), (["card", "message_card"], None)], str(contract.actions))
    properties = contract.data_schema["properties"]
    text_list = [properties["client"]["properties"]["label"], properties["server"]["properties"]["label"],
                 properties["exchanges"]["items"]["properties"]["request"]["properties"]["method"],
                 properties["exchanges"]["items"]["properties"]["request"]["properties"]["path"]]
    harness.check("the client's and server's names, the method and the path need at least one character, a rule the workers read too",
                  all(text.get("minLength") == 1 for text in text_list), str(text_list))


def test_enum_hints_and_only_while_shown_name_choices_and_boxes_the_field_has():
    hint_list = _find_fields_with(key="enum_hints")
    harness.check("the 3D scene says its place, its people and what they do in a sentence for each choice",
                  {(template, name) for template, _, name, _ in hint_list} >= {("scene_3d", "place"), ("scene_3d", "model"), ("scene_3d", "do")},
                  str([(template, name) for template, _, name, _ in hint_list]))
    wrong_list = [(template, name) for template, _, name, field in hint_list
                  if not (set(field["enum_hints"]) <= set(field["enum"]) and all(isinstance(text, str) and 0 < len(text) <= 80 and "\n" not in text
                                                                                for text in field["enum_hints"].values()))]
    harness.check("each enum_hints names only choices the field offers, each in one line of 1 to 80 characters", not wrong_list, str(wrong_list))
    kept_list = _find_fields_with(key="only_while_shown")
    harness.check("the 3D move's place is held only while the move walks, runs or drives, and the unit chart's room only while its icon is a square",
                  [(template, name, field["shown_for"]) for template, _, name, field in kept_list if field["only_while_shown"] is True]
                  == [("scene_3d", "to", {"do": ["walk", "run", "drive"]}), ("unit_chart", "items", {"icon": ["square"]})],
                  str([(template, name) for template, _, name, _ in kept_list]))
    harness.check("a clip's boxes go when a photo takes its place, and a photo's when a clip does",
                  {name: field["shown_for"]["kind"] for template, _, name, field in kept_list if template == "footage_mix"}
                  == {**dict.fromkeys(("clip_start", "clip_end", "speed", "crop"), ["clip"]), **dict.fromkeys(("move", "x", "y", "boxes"), ["photo"])}, str(kept_list))
    harness.check("each only_while_shown is true or optional and sits on a box that has a shown_for",
                  all(field["only_while_shown"] in (True, "optional") and "shown_for" in field for _, _, _, field in kept_list),
                  str(kept_list))


def test_removing_page_only_words_takes_the_choice_sentences_the_kept_value_and_the_list_of_paths():
    schema = {"properties": {"who": {"type": "string", "choose_from": ["people[].id", "objects[].id"]},
                             "do": {"enum": ["a", "b"], "enum_hints": {"a": "One", "b": "Two"}},
                             "to": {"type": "array", "shown_for": {"do": ["a"]}, "only_while_shown": True},
                             "enum_hints": {"type": "string"}, "only_while_shown": {"type": "boolean"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"who": {"type": "string"}, "do": {"enum": ["a", "b"]}, "to": {"type": "array"},
                               "enum_hints": {"type": "string"}, "only_while_shown": {"type": "boolean"}}}
    harness.check("the choice sentences, the kept value and a list of paths go from a field; a field named like them stays", stripped == expected, str(stripped))


def test_the_scatter_terminal_state_machine_and_scene_3d_contracts_say_what_their_forms_need():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    scatter, terminal, machine, scene = (contract_dict[name] for name in ("scatter", "terminal", "state_machine", "scene_3d"))
    harness.check("a scatter note has three places: across, up and its words", [slot["title"] for slot in scatter.actions["note"]["target_slots"]] == ["Across", "Up", "Words of the note"],
                  str(scatter.actions["note"]))
    harness.check("the scatter's curve action is offered only once the data holds a curve", scatter.actions["curve"]["needs_data"] == "curve", str(scatter.actions))
    curve = scatter.data_schema["properties"]["curve"]["properties"]
    harness.check("a new bell curve starts as a visible bell, not a flat line", [curve[name]["default"] for name in ("mean", "deviation", "height")] == [50, 15, 60], str(curve))
    harness.check("a terminal's lines play in the order they are named, and a line needs a text",
                  terminal.actions["type"]["ordered_targets"] is True and terminal.data_schema["properties"]["lines"]["items"]["properties"]["text"]["minLength"] == 1,
                  str(terminal.actions["type"]))
    harness.check("a state machine's show lists its states and its moves in groups, in the order named",
                  machine.actions["show"]["ordered_targets"] is True and machine.actions["show"]["target_group_titles"] == {"state": "States", "transition": "Moves"},
                  str(machine.actions["show"]))
    move = scene.data_schema["properties"]["moves"]["items"]["properties"]
    harness.check("a 3D move names its person from the people and the things, and a place goes with a walk, a run or a drive only",
                  move["who"]["choose_from"] == ["people[].id", "objects[].id"] and move["to"]["shown_for"] == {"do": ["walk", "run", "drive"]}
                  and move["toward"]["choose_from"] == ["people[].id", "objects[].id"], str(move))
    harness.check("the 3D scene's people and things start visible and on places of their own, and a person needs a name",
                  scene.data_schema["properties"]["people"]["items"]["properties"]["visible"]["default"] is True
                  and scene.data_schema["properties"]["people"]["distinct"] == {"keys": ["x", "z"], "step": [2, 1]}
                  and scene.data_schema["properties"]["people"]["items"]["properties"]["name"]["minLength"] == 1, str(scene.data_schema["properties"]["people"]))


def test_the_tree_unit_chart_and_venn_contracts_say_what_their_forms_need_defect():
    # Defect: the tree's buttons showed no order and said the nodes' names, a unit chart's picture and grow were typed lines whose wrong names went unseen,
    # its room stayed while the icon was a dot, and a venn thing could name one circle twice.
    # Fix: each contract says what its form needs, in the words the form reads.
    contract_dict = web_template_contract_service.load_web_template_contracts()
    tree, unit, venn = (contract_dict[name] for name in ("tree", "unit_chart", "venn"))
    harness.check("a tree's show and walk are played in the order named, and a walk goes down the branches of the top node",
                  tree.actions["show"]["ordered_targets"] is True and tree.actions["walk"]["ordered_targets"] is True
                  and tree.actions["walk"]["path_through"] == {"tree": "root", "children": "children", "id": "id"}
                  and "ordered_targets" not in tree.actions["highlight"], str(tree.actions))
    children = tree.data_schema["$defs"]["node"]["properties"]["children"]
    harness.check("a node's children are buttons that show the words of the nodes", children.get("shown_text") == "label", str(children))
    harness.check("a venn thing's circles may not repeat", venn.data_schema["properties"]["items"]["items"]["properties"]["in"].get("uniqueItems") is True,
                  str(venn.data_schema["properties"]["items"]["items"]["properties"]["in"]))
    grow = unit.actions["grow"]
    harness.check("a unit chart's grow has a choice of the room's things and a number of places, and no typed line",
                  grow["target_slots"] == [{"title": "Thing", "ids": "item"}, {"title": "Places it takes", "number": {"minimum": 1, "maximum": 12}}]
                  and "target_hint" not in grow, str(grow))
    harness.check("a unit chart's caption needs a caption, and its room's actions a square",
                  unit.actions["caption"]["needs_data"] == "caption"
                  and all(unit.actions[name]["needs_data"] == {"icon": "square"} for name in ("put", "grow", "take_out")), str(unit.actions))
    items = unit.data_schema["properties"]["items"]
    harness.check("a unit chart's room exists only while the icon is a square", items.get("shown_for") == {"icon": ["square"]} and items.get("only_while_shown") is True, str(items))


def test_removing_page_only_words_takes_the_fit_of_a_sum_and_of_a_number_alone_defect():
    # Defect: a `fits_in` of the shapes {"sum_of", "inside"} and {"inside"} was not recognised as a word of the form, so the models would be shown it.
    # Fix: all three shapes of `fits_in` go from the catalogue; a field named `fits_in` is kept.
    schema = {"properties": {"count": {"type": "integer", "fits_in": {"sum_of": "groups[].count", "inside": "total"}},
                             "places": {"type": "integer", "fits_in": {"inside": "total"}},
                             "length": {"type": "number", "fits_in": {"with": "start", "inside": "span"}},
                             "fits_in": {"type": "number"}}}
    stripped = web_template_catalogue_service.strip_form_only_words(schema=schema)
    expected = {"properties": {"count": {"type": "integer"}, "places": {"type": "integer"}, "length": {"type": "number"}, "fits_in": {"type": "number"}}}
    harness.check("all three shapes of fits_in go from a field and a field named like it stays", stripped == expected, str(stripped))
    catalogue = web_template_catalogue_service.strip_form_only_words(schema=web_template_contract_service.load_web_template_contracts()["unit_chart"].data_schema)
    harness.check("the models' catalogue holds none of the unit chart's form words", "fits_in" not in json.dumps(catalogue) and "only_while_shown" not in json.dumps(catalogue)
                  and "prefix_choices" not in json.dumps(catalogue), json.dumps(catalogue)[:300])
