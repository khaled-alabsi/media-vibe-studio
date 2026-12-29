"""Write the web templates' part of the models' instructions from their contract files.

Three files under `agent-context/`, all written by `mvs export-schemas` and checked against the contracts
by the suite, so the instructions never name a template, a field or an action the contracts do not hold:
- `web-template-choices.md`, for the planner: each template's name and when to choose it;
- `web-template-catalogue.md`, for the director, the storyboarder and the repair step: when to choose each one, the
  shape of its data, its ids, its actions and an example scene;
- `web-template-design-notes.md`, for the scene designer and the repair step: how to design a scene in a template,
  for the templates whose contract holds `design_notes`; each worker is given only its scene's template's entry.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import config
from models.web_template_spec import WebTemplateSpec
from services import web_template_contract_service

CHOICES_FILE = config.AGENT_CONTEXT_DIR / "base" / "web-template-choices.md"   # facts for the planner, no check
CATALOGUE_FILE = config.AGENT_CONTEXT_DIR / "contracts" / "web-template-catalogue.md"
DESIGN_NOTES_FILE = config.AGENT_CONTEXT_DIR / "contracts" / "web-template-design-notes.md"  # the designer's, per template
COMPACT_JSON = (",", ":")                       # a schema or an example in the catalogue, with no spaces after , and :
SHARED_PART_MIN_CHARS = 24                      # a part this long or longer that stands 3 times or more is written once
SHARED_PART_MIN_USES = 3

DESIGN_NOTES_HEADER = """# How to design a scene in this template
"""

CHOICES_HEADER = """# Web templates

These draw one kind of picture each, as an animated page, and draw it better than a general template. Choose one when
the scene is exactly that thing; choose a template above when none of them is.
"""

CATALOGUE_HEADER = """# Web templates

Each of these draws one kind of picture well. Choose one when the scene is exactly what its "Use for" line names.

- **Its field is `web_data`**: the scene's data in the shape its entry shows (a JSON Schema). Leave every other field
  out. In a shape, an object with `properties` is an object that takes only the fields it lists, unless it says
  `"additionalProperties":true`.
- **Its events use only the actions its entry lists.** The common actions of the templates above (`hide`, `focus`,
  `caption`, `cross_out`) exist here only where an entry lists one.
- **`targets` holds what the action's entry says**: ids from the data, positions as numbers (0 is the first), a value,
  or `null` where the entry says so.
- **No cast members**: leave `on_screen` empty in the shots, and say in `action` what appears.
- **The data's own words are what the viewer reads**: keep labels short, as the limits in the shape say.
- **A caption or label on a picture, in any tool, tells who, where or when** that the picture does not show: never the
  spoken words again, a summary or a mood, and a name only on a picture of that person. Most pictures need none.
"""


def _render_spec_example(contract: WebTemplateSpec) -> str:
    animation_events: dict[int, list[dict]] = {}
    for event in contract.example["events"]:
        spec_event = {key: field for key, field in event.items() if key != "animation"}
        animation_events.setdefault(event["animation"], []).append(spec_event)
    animation_list = [{"animation": animation, "events": events} for animation, events in sorted(animation_events.items())]
    header = contract.template.replace("_", " ").capitalize()
    example_spec = {"template": contract.template, "header": header, "web_data": contract.example["data"],
                    "animations": animation_list}

    return json.dumps(example_spec, ensure_ascii=False, separators=COMPACT_JSON)


def _dump_compact(part: object) -> str:
    return json.dumps(part, ensure_ascii=False, separators=COMPACT_JSON)


def _count_shared_candidate(use_counts: Counter,
                            owner_counts: dict,
                            key: str,
                            part: object,
                            name: str) -> None:
    """Note one more place where `part` stands under `key`, owned by the property `name`."""

    text = _dump_compact(part)
    if len(text) >= SHARED_PART_MIN_CHARS:
        use_counts[(key, text)] += 1
        owner_counts[(key, text)][name] += 1


def _walk_for_shared_parts(use_counts: Counter,
                           owner_counts: dict,
                           node: object,
                           property_name: str,
                           is_property_map: bool) -> None:
    """Count every list of allowed values, every pattern (a colour field's names and #rrggbb) and every property's schema
    under `node`."""

    if isinstance(node, dict):
        for key, child in node.items():
            if (key == "enum" and isinstance(child, list)) or (key == "pattern" and isinstance(child, str)):
                _count_shared_candidate(use_counts, owner_counts, key, child, property_name)
            elif is_property_map and isinstance(child, dict) and set(child) != {"enum"}:
                _count_shared_candidate(use_counts, owner_counts, key, child, key)
            if isinstance(child, (dict, list)):
                _walk_for_shared_parts(use_counts, owner_counts, child, key if is_property_map else property_name,
                                       key == "properties")
    elif isinstance(node, list):
        for item in node:
            _walk_for_shared_parts(use_counts, owner_counts, item, property_name, False)


def strip_implied_object_words(schema: object) -> object:
    """Give me `schema` without the words every reader of the catalogue's header already knows: an object that has
    `properties` is an object (its `type` is left out) and takes only those fields (its `additionalProperties: false`
    is left out); one that takes other fields says `additionalProperties: true`."""

    if isinstance(schema, list):
        return [strip_implied_object_words(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    stripped = {key: strip_implied_object_words(child) for key, child in schema.items()}
    field_map = schema.get("properties")
    if isinstance(field_map, dict) and all(isinstance(field, dict) for field in field_map.values()):
        if schema.get("type") == "object":
            del stripped["type"]
        if schema.get("additionalProperties") is False:
            del stripped["additionalProperties"]
        elif "additionalProperties" not in schema:
            stripped["additionalProperties"] = True

    return stripped


def _is_word_of_the_studios_form(
    key: str,
    child: object,
) -> bool:
    """Is this key of a field's schema one only the studio's form reads: the label (`title`), the line under the box
    (`hint`), the choices that show the box (`shown_for`), the box's start state (`default`: true or false, a choice's word or a number), the list a box
    chooses its id from (`choose_from`), whether a tick is set when a place is put on a face (`on_face`), the field that holds a list item's shown text (`shown_text`), the box a number
    must fit inside (`fits_in`), the number a box's number stays below (`less_than`), the box whose number names an animation of the
    scene (`animation_number`), the keys that no two items of a list may share (`distinct`), the rows and columns a list of numbers
    is a grid of (`grid_of`), the field that holds the content's kind (`kind_field`), the titles a field that is one of several
    things is chosen by (`kind_choices`), the list of names a text box suggests or checks (`names_from`), the words a box's value
    starts with that the box does not show (`value_prefix`), the kinds of picture a box's words start with, chosen by title
    (`prefix_choices`), the box that holds a value only while its choice shows it (`only_while_shown`), the lists a box chooses
    its ids from when it names several (`choose_from` as a list of paths), the range a position's number keeps inside the project's frame (`frame_range`), the axis whose frame size a size's greatest is in a tall frame (`tall_frame_maximum`), the two parts a new item
    starts half way between (`start_between`), the list whose ids a map's keys follow (`keys_from`), the two boxes of a flow that
    may not lead back (`no_loops`), how a new item's text or number goes on from the items before it (`series`), the list that
    gets a copy of every key a list gets (`copies_into`), the list whose items a number is the place of (`index_of`), the list
    whose places an item's own list follows (`follows_places`), the list that must hold a fixed choice for the box to offer it
    (`held_by`), why the order of a list's items is not seen on the picture (`order_unseen`), the box
    beside a number that takes words typed in the number's place (`words_into`), the actions that bring a new item of a list in, in an
    animation of its own (`comes_with`; empty when none does), the action that shows a list's items together, given to the scene with the first item (`first_comes_with`), the action that gives a list's item its value, copied from the one beside a new item (`valued_by`), the action that says a list's items in the list's order (`said_by`), the boxes of an item the bar over the picture offers (`picked_choice`), the words of the bar's button that hangs a new item under a thing (`add_title`) or puts one inside it (`adds_inside`), the list whose new item stands in the middle of an arrow (`adds_between`), whether the arrows round a removed item are joined up (`rejoins`), the list of links with an amount that gives a new item one like its neighbour's (`linked_like_beside`),the box whose value the items share that change places (`order_among`), the choices a new item takes over from the one before it (`passes_on`), the box of a new item that starts with a choice no other item has (`takes_free`), the box with the place a share is named by (`named_in`), the words of the bar's button that names an item in a box (`marks_item`), the number whose largest value a button gives an item (`marks_most`), the small lines buttons add to an item (`adds_line`), what an item without words of its own is called (`item_name`), the action whose thing the items go along with (`goes_with`), the sentence that says what a pull of an item does (`pull_hint`), what the picked thing of a box is called where the box's title names a number of it (`picked_name`: "The globe"), whether a list's items stand side by side (`runs_across`) or can say an animation (`are_speakers`), whose steps a list holds (`steps_of`), the looks an item takes from its place in the list and keeps when it moves (`look_of_place`), whether a new item starts as a copy of the one beside it (`starts_like_last`), the boxes a new item takes over from the one beside it (`copies_beside`), the number a list's
    items must fit in, raised when they do not (`makes_room`), the end of an item that a new one behind it takes half of (`splits_beside`), the boxes a list stands in place of (`takes_over`), the kind of the
    owner's own files a box lists (`media`: "recording" lists the recordings, else the pictures; `takes_pictures` beside it: both), the choice the chosen file sets (`sets_kind`), whether only a
    scene that has the box already shows it, since its part moved to another tool (`kept_for_old`), whether a name finds its place on earth (`finds_place`), whether an empty box is shown at once and not behind "More settings" (`stands_open`), whether a list's items stand on the picture from the start and only have their turn in an animation (`there_from_start`), the sizes a text's words can be given by a button (`word_sizes`), the photo a picture was made from, which goes when that photo changes (`made_from`), or the look's named
    colours a colour box offers, by the words each is shown with (`colour`)? A field that is named like one
    has a schema (a dict) for its value, so it is told apart by the value's kind. The words each choice is shown by
    (`enum_titles`) and the sentence each choice shows when chosen (`enum_hints`) are told apart by the schema they sit in, in
    `_is_enum_titles_of_a_field`."""

    if key in ("title", "hint", "shown_text", "kind_field", "less_than", "value_prefix", "keys_from", "series", "copies_into", "index_of", "follows_places", "sets_number", "joined_by", "held_by", "order_unseen", "words_into",
               "comes_with", "first_comes_with", "makes_room", "made_from", "valued_by", "said_by", "picked_choice", "add_title", "adds_between", "linked_like_beside", "order_among",
               "marks_item", "pull_hint", "picked_name", "takes_free", "named_in", "colours_in",       # `colours_in`: the list beside a list of plain values that holds each one's colour
               "on_line",                    # `on_line`: what the things of a list are on a line of numbers (a point, a jump, a span), so a new one finds a free place there
               "on_plane",                   # `on_plane`: "point" for a figure's points, so a new one has a letter and a free place of its own
               "on_plot",                    # `on_plot`: "curve" for a plot's curves, so a new one is moved off the one it is made like
               "choices_drawn",             # `choices_drawn`: the key of the drawn scene's data that lists the names the box chooses from (a drawing's own pieces)
               "types_first",               # `types_first`: the box of a new item that is typed first, when it lies in a part of it (a request's path)
               "typed_beside"):             #`typed_beside`: the number of an item that a phone lets a person type beside its name
        return isinstance(child, str)
    if key == "adds_inside":                # the bar's button that puts a new thing inside the picked one: its words, the list it goes to and the box that names its owner
        return isinstance(child, dict) and {"words", "list"} <= set(child) <= {"words", "list", "by", "turns_into"} and all(isinstance(name, str) for name in child.values())     # `turns_into`: the boxes the content is filled in by first (a client and its server become two parties)
    if key == "joins":                      # what the bar draws from the picked thing to one or two others of its list: the words, the list the drawn thing goes to, its id's word and its boxes
        return isinstance(child, list) and bool(child) and all(isinstance(rule, dict) and set(rule) == {"list", "id", "words", "make"} for rule in child)
    if key == "kind_names":                 # what an item is called by its kind and its boxes: {"angle": ["Angle at {at}"]}, the first of a kind's names whose boxes are filled
        return isinstance(child, dict) and bool(child) and all(isinstance(words, list) and bool(words) for words in child.values())
    if key == "marks_most":                 # a button of the bar: its words, and the item's box it fills with its largest number
        return isinstance(child, dict) and set(child) == {"words", "key"} and all(isinstance(name, str) for name in child.values())
    if key == "adds_line":                  # one button of the bar or several: its words, the item's box it fills, and what the box starts as ("New" when left out)
        return all(isinstance(line, dict) and {"words", "box"} <= set(line) <= {"words", "box", "start"} and isinstance(line["words"], str) and isinstance(line["box"], str)
                   for line in (child if isinstance(child, list) and child else [child]))
    if key == "item_name":                  # what an item without words of its own is called: a word with its number, or what stands in its boxes
        has_known_parts = isinstance(child, dict) and isinstance(child.get("word"), str) and set(child) <= {"word", "boxes", "between", "word_by", "counts_alike"}
        return has_known_parts and isinstance(child.get("boxes", []), list) and isinstance(child.get("word_by", {}), dict)     # `word_by`: a box, and the word of each of its choices
    if key == "starts_with":                # the boxes every new thing of the list starts with (null: that box is left empty)
        is_start = isinstance(child, dict) and bool(child) and "type" not in child      # a part with boxes of its own starts whole ({"request": {"path": "/new"}})
        return is_start and all(value is None or isinstance(value, (bool, int, float, str, dict)) for value in child.values())
    if key == "on_face":                    # a tick set when the thing's place is put on a face found on the photo, and the actions exchanged then (a line under it for a ring)
        return isinstance(child, dict) and all(isinstance(name, str) for name in child.values())
    if key == "goes_with":                # the action whose thing these items came in with, and the action that brings them in
        return isinstance(child, dict) and set(child) == {"action", "by"} and all(isinstance(name, str) for name in child.values())
    if key == "passes_on":                  # the choices of a box that belong to the last thing of the list, so a new one after it takes them over
        return isinstance(child, list) and bool(child) and all(isinstance(name, str) for name in child)
    if key == "runs_across":                # true: the items stand side by side; "wide": in a wide frame only; "up": the first at the bottom; "down": rows, the first at the top; or one of these for each kind of the content
        return child is True or child in ("wide", "up", "down") or (isinstance(child, dict) and bool(child) and all(way in (True, "wide", "up", "down") for way in child.values()))
    if key == "matrix_by":                  # how many rows and columns a matrix has in each kind of the content
        return isinstance(child, dict) and bool(child) and all(isinstance(size, int) for size in child.values())
    if key == "starts_as":                # the ready things a list gives one after another to a person who adds one, for each kind of the content
        return isinstance(child, dict) and bool(child) and all(isinstance(ready_list, list) for ready_list in child.values())
    if key == "free_in":                    # where a new dot finds a free place: the boxes that hold the two axes' from and to, and the dots it keeps clear of
        return isinstance(child, dict) and set(child) == {"ranges", "among"}
    if key == "like_beside":                # a list a new thing takes over from its neighbour, with what each part of it starts as instead (null: that box is left out)
        return isinstance(child, dict) and bool(child) and all(value is None or isinstance(value, (int, float, str)) for value in child.values())
    if key == "schedule":                 # a list of tasks that wait for each other: the boxes and the action the studio keeps true together when one is pulled
        return isinstance(child, dict) and {"start", "length", "after", "inside"} <= set(child) and all(isinstance(name, str) for name in child.values())
    if key == "look_of_place":              # what an item left empty takes from its place in the list, box by box: the first item, the second
        return isinstance(child, dict) and bool(child) and all(isinstance(value_list, list) for value_list in child.values())
    if key in ("takes_over", "copies_beside"):
        return isinstance(child, list) and bool(child) and all(isinstance(name, str) for name in child)
    if key in ("starts_like_last", "takes_pictures", "has_no_direction", "kept_for_old", "finds_place", "stands_open", "are_speakers", "rejoins", "there_from_start"):
        return child is True
    if key == "word_sizes":                 # what the stars round words do, by the button that sets them: {"**": "Large", "*": "Small"}
        return isinstance(child, dict) and bool(child) and set(child) <= {"*", "**"} and all(isinstance(title, str) for title in child.values())
    if key == "steps_of":              # the list whose items these steps move, the boxes that name the item and the animation, and the boxes the bar offers
        return isinstance(child, dict) and set(child) == {"list", "by", "at", "boxes"}
    if key == "media":
        return child == "recording"
    if key == "choose_from":
        return isinstance(child, str) or (isinstance(child, list) and bool(child) and all(isinstance(path, str) for path in child))
    if key == "only_while_shown":
        return child is True or child == "optional"
    if key == "sets_kind":                  # the choice a chosen file sets: a clip with an .mp4, a photo with a .jpg
        return isinstance(child, dict) and set(child) == {"field", "recording", "picture"} and all(isinstance(name, str) for name in child.values())
    if key == "colour":                     # a colour box: the look's named colours by the words the box shows them with
        return (isinstance(child, dict) and bool(child) and all(isinstance(title, str) for title in child.values())
                and not {"type", "title", "enum", "description", "pattern"} & set(child))     # a property named `colour` holds a schema, a colour box's names do not
    if key == "no_loops":
        return isinstance(child, dict) and set(child) == {"from", "to"} and all(isinstance(name, str) for name in child.values())
    if key == "animation_number":
        return child is True
    if key == "grid_of":
        return isinstance(child, dict) and set(child) == {"rows", "columns"} and all(isinstance(name, str) for name in child.values())
    if key == "distinct":
        return (isinstance(child, dict) and "keys" in child and set(child) <= {"keys", "unset", "step", "sizes", "clear_of", "in_frame", "within"} and isinstance(child["keys"], list)
                and bool({"unset", "step", "in_frame"} & set(child)))      # `in_frame`: the keys are the middle of a picture in the frame's pixels
    if key == "counts":                     # a list whose items are a count at a place (the electrons of a shell): what the place, the unit and the box are called, and what a new one holds
        return isinstance(child, dict) and set(child) == {"place", "unit", "box", "start"}
    if key == "shown_as":                   # seconds the picture writes as minutes and seconds: the box takes them so
        return child == "minutes_seconds"
    if key == "follows":                    # a list whose items follow one another (the commits of a git history): the box that names them, else the last one before with the same value
        return isinstance(child, dict) and set(child) == {"box", "else_last_of"} and all(isinstance(name, str) for name in child.values())
    if key == "digits":                     # a text that is a row of digits: what one is called, and the digit that is added at its left end
        return isinstance(child, dict) and set(child) == {"unit", "add"}
    if key == "words_for":                # a box's title and hint for each choice of another box: {"effect": {"countdown": ["The number it starts at", "1 to 3"]}}
        return isinstance(child, dict) and bool(child) and all(isinstance(words, dict) for words in child.values())
    if key == "sized_by":                 # the boxes that hold a picture's size, changed by a pull of its corner
        return isinstance(child, dict) and set(child) == {"width", "height"} and all(isinstance(name, str) for name in child.values())
    if key == "data_steps":                 # the steps a list of the content holds: the boxes that name the thing and what it does, and what the bar offers for the things of each list
        return isinstance(child, dict) and {"thing", "kind", "kinds"} <= set(child) <= {"thing", "kind", "kinds", "only_if", "goes", "words", "one_at_a_time"} and isinstance(child["kinds"], dict)
    if key == "splits_beside":              # items that run one after another: a new one takes half of the one before it
        return isinstance(child, dict) and set(child) == {"end", "from"} and all(isinstance(name, str) for name in child.values())
    if key == "kind_choices":
        return isinstance(child, dict) and isinstance(child.get("kinds"), list) and set(child) <= {"unset", "kinds"}
    if key == "names_from":
        return isinstance(child, dict) and isinstance(child.get("list"), str) and set(child) <= {"list", "is_checked", "unknown"}
    if key == "start_between":
        return (isinstance(child, dict) and {"keys", "list", "id", "at"} <= set(child) <= {"keys", "list", "id", "at", "step"}
                and isinstance(child["keys"], list) and isinstance(child["list"], (str, list)))      # the middle of two parts, or a step from one part of one of several lists
    if key == "prefix_choices":
        return isinstance(child, list) and bool(child) and all(isinstance(kind, dict) and isinstance(kind.get("value"), str) for kind in child)
    if key == "frame_range":
        return isinstance(child, dict) and child.get("axis") in ("x", "y") and set(child) <= {"axis", "margin", "half_of"}
    if key == "tall_frame_maximum":
        return isinstance(child, dict) and set(child) == {"axis"} and child["axis"] in ("x", "y")
    if key == "fits_in":
        return (isinstance(child, dict) and isinstance(child.get("inside"), str) and set(child) in ({"inside"}, {"with", "inside"}, {"sum_of", "inside"})
                and all(isinstance(name, str) for name in child.values()))      # a number inside a total: beside another number, with a list's numbers added, or alone
    if key == "shown_for":
        return isinstance(child, dict) and bool(child) and all(isinstance(choice_list, list) for choice_list in child.values())
    if key == "default":
        return not isinstance(child, dict)       # a field named `default` has a schema (a dict); the start value is a flag, a choice's word or a number

    return False


def strip_form_only_words(schema: object) -> object:
    """Give me `schema` without the words only the studio's form reads (a field's label, hint, the choices that show it, its
    start state, where its ids come from, its shown text, the words of its choices and what a number must fit inside); a
    field that is named like one of them is kept."""

    if isinstance(schema, list):
        return [strip_form_only_words(item) for item in schema]
    if not isinstance(schema, dict):
        return schema

    return {key: strip_form_only_words(child) for key, child in schema.items()
            if not _is_word_of_the_studios_form(key=key, child=child) and not _is_enum_titles_of_a_field(key=key, schema=schema)}


def _is_enum_titles_of_a_field(
    key: str,
    schema: dict,
) -> bool:
    """Is this key the words a field's choices are shown by? Only a schema that lists its choices (`enum`) or is a tick (yes or
    no) holds them; a field that is named `enum_titles` sits under `properties`, whose own schema is neither."""

    has_choices = isinstance(schema.get("enum"), list) or schema.get("type") == "boolean"

    return key in ("enum_titles", "enum_hints") and has_choices and isinstance(schema[key], dict)


def _find_shared_parts(schema: object) -> list[tuple[str, str, str]]:
    """Give me the parts a schema holds several times with the same words, as (the key they stand under, the part's
    compact JSON, its name): a list of allowed values (`enum`) or a pattern is named after the property it limits, and a property's
    whole schema after the property, unless that schema is only a list of allowed values."""

    use_counts: Counter = Counter()
    owner_counts: dict = defaultdict(Counter)
    _walk_for_shared_parts(use_counts, owner_counts, schema, "", False)
    part_list = []
    used_names: set[str] = set()
    for (key, text), uses in sorted(use_counts.items(), key=lambda item: -len(item[0][1])):
        if uses < SHARED_PART_MIN_USES:
            continue
        name = owner_counts[(key, text)].most_common(1)[0][0]
        while name in used_names:
            name += "2"
        used_names.add(name)
        part_list.append((key, text, name))

    return part_list


def _render_schema(schema: object) -> tuple[str, list[str]]:
    """Give me a schema as compact JSON where each part it holds several times is replaced by `"<name>"`, and one line
    per such part that says what it stands for."""

    schema = strip_implied_object_words(strip_form_only_words(schema))
    schema_text = _dump_compact(schema)
    legend_list = []
    for key, text, name in _find_shared_parts(schema):
        replaced_text = schema_text.replace(f'"{key}":{text}', f'"{key}":"<{name}>"')
        if replaced_text != schema_text:
            legend_list.append(f"- `<{name}>`: `{text}`")
        schema_text = replaced_text

    return schema_text, legend_list


TIMING_EVENT_FIELDS = ("seconds", "step")         # the two settings every moving action may take on its event


def _describe_timing_fields(action: dict) -> str:
    """Give me the sentence that tells a worker an action's timing settings on its event, with the time it takes without
    them: ' Event settings, optional: `seconds` (how long it takes, 0.45 s without it), `step` (...).'; empty when the action
    takes neither."""

    field_list = [f"`{key}` ({str(field['title'])[0].lower()}{str(field['title'])[1:]}, {field['default']} s without it)"
                  for key, field in (action.get("event_fields") or {}).items()
                  if key in TIMING_EVENT_FIELDS and "default" in field]

    return f" Event settings, optional: {', '.join(field_list)}." if field_list else ""


def _render_template_entry(contract: WebTemplateSpec) -> str:
    action_line_list = [f"- `{name}` (targets: {action['targets']}): {action['does']}{_describe_timing_fields(action)}"
                        for name, action in contract.actions.items()]
    id_line_list = [f"- {kind}: {where}" for kind, where in contract.id_paths.items()]
    schema_text, shared_line_list = _render_schema(contract.data_schema)
    shared_block = (["Where the shape shows `\"<name>\"`, it stands for the part written here:", "", *shared_line_list, ""]
                    if shared_line_list else [])
    part_list = [f"## `{contract.template}`",
                 "",
                 f"Use for: {contract.use_for}.",
                 "",
                 "`web_data` shape:",
                 "",
                 "```json",
                 schema_text,
                 "```",
                 "",
                 *shared_block,
                 "Ids:",
                 *id_line_list,
                 "",
                 "Actions:",
                 *action_line_list,
                 "",
                 "```json",
                 _render_spec_example(contract=contract),
                 "```",
                 ""]

    return "\n".join(part_list)


def render_choices() -> str:
    """Give me the planner's list: every web template's name and when to choose it."""
    contract_dict = web_template_contract_service.load_web_template_contracts()
    line_list = [f"- `{name}`: {contract.use_for}." for name, contract in sorted(contract_dict.items())]

    return CHOICES_HEADER + "\n" + "\n".join(line_list) + "\n"


def render_catalogue() -> str:
    """Give me the director's and storyboarder's catalogue of every web template."""
    contract_dict = web_template_contract_service.load_web_template_contracts()
    entry_list = [_render_template_entry(contract=contract) for _, contract in sorted(contract_dict.items())]

    return CATALOGUE_HEADER + "\n" + "\n".join(entry_list)


def render_design_notes() -> str:
    """Give me the scene designer's notes: how to design a scene in each template that has notes, one entry each."""
    contract_dict = web_template_contract_service.load_web_template_contracts()
    entry_list = []
    for name, contract in sorted(contract_dict.items()):
        if not contract.design_notes:
            continue
        note_line_list = [f"- {note}" for note in contract.design_notes]
        entry_list.append("\n".join([f"## `{name}`", "", *note_line_list, ""]))

    return DESIGN_NOTES_HEADER + "\n" + "\n".join(entry_list)


def write_catalogues() -> list[Path]:
    """Write the three files and give me their paths."""
    CHOICES_FILE.write_text(render_choices(), encoding="utf-8")
    CATALOGUE_FILE.write_text(render_catalogue(), encoding="utf-8")
    DESIGN_NOTES_FILE.write_text(render_design_notes(), encoding="utf-8")

    return [CHOICES_FILE, CATALOGUE_FILE, DESIGN_NOTES_FILE]
