"""A number a tool draws from one box of the form is marked with that box, so typing on it changes that number, and a number the
page works out itself (a share, a sum, an electron count) is marked with no box. The pages open in a browser: run with `--integration`.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each case fail on them."""

from support import harness
from support.page_probe import make_case, probe

# every text marked with a box: the box's place and the words drawn there, shown or not
SCRIPT = """
  return Object.fromEntries([...document.querySelectorAll("[data-field-text]")].map((element) => [element.getAttribute("data-field-text"), element.textContent]));
"""


def _check_numbers(tool, data, event_list, expected_by_time, absent_list=()):
    """Every box of `expected_by_time` ({second: {box: words}}) marks its words at that second, and none of `absent_list` is marked."""

    found_list = probe([make_case(tool, data, event_list, SCRIPT, time=second) for second in expected_by_time])
    for (second, expected), found in zip(expected_by_time.items(), found_list):
        if not found:
            continue
        held = {path: found.get(path) for path in expected}
        harness.check(f"{tool} at {second} s marks each number with its own box", held == expected, f"held {held}, wanted {expected}")
        marked = [path for path in absent_list if path in found]
        harness.check(f"{tool} at {second} s marks no box for a number it works out", not marked, str(marked))


def test_a_number_is_marked_with_its_own_box_defect():
    # Defect: a level's amount, a block's size and a cell's value were marked with their thing's name or with nothing, so a number typed there was refused.
    # Fix: each is marked with its own box.
    _check_numbers("funnel", {"shape": "funnel", "levels": [{"id": "a", "name": "Seen", "value": 200}, {"id": "b", "name": "Bought", "value": 50}], "show_rates": "first"},
                   [(1, {"action": "show"})], {2: {"levels.0.value": "200", "levels.1.value": "50"}})
    _check_numbers("sankey", {"nodes": [{"id": "a", "name": "Pay"}, {"id": "b", "name": "Rent"}, {"id": "c", "name": "Food"}],
                              "links": [{"from": "a", "to": "b", "value": 30}, {"from": "a", "to": "c", "value": 12}], "show_flow_values": True},
                   [(1, {"action": "show"})], {2: {"links.1.value": "12"}})
    _check_numbers("heat_map", {"rows": ["Mon", "Tue"], "columns": ["8", "9"], "values": [[1, 2], [3, 4.5]], "unit": "°", "look": {"scale_from": 0}},
                   [(1, {"action": "show"})], {2: {"values.1.0": "3°", "values.1.1": "4.5°", "rows.1": "Tue", "columns.0": "8", "look.scale_from": "0°"}},
                   absent_list=["look.scale_to", "high"])


def test_an_atoms_given_counts_are_marked_and_the_worked_out_ones_are_not_defect():
    # Defect: the four lines beside an atom were one text, so its protons could not be typed. Fix: each given count is a part with its box.
    _check_numbers("atom", {"symbol": "Na", "name": "Sodium", "protons": 11, "neutrons": 12, "shells": [2, 8, 1]},
                   [(1, {"action": "show"})], {2: {"protons": "11 protons", "neutrons": "12 neutrons"}})


def test_a_racers_value_is_marked_with_the_period_on_the_screen_defect():
    # Defect: a racer's number was marked with the racer's name. Fix: at each moment it is marked with its box of the period shown then.
    race = {"items": [{"id": "a", "name": "Apples"}, {"id": "b", "name": "Bananas"}],
            "periods": [{"label": 2000, "values": {"a": 5, "b": 3}}, {"label": 2020, "values": {"a": 4, "b": 9}}]}
    _check_numbers("racing_bars", race, [(1, {"action": "show"}), (2, {"action": "play"})],
                   {2: {"periods.0.values.a": "5", "periods.0.values.b": "3"}, 5.95: {"periods.1.values.a": "4", "periods.1.values.b": "9"}})


def test_a_gauges_reading_is_marked_with_the_action_that_set_it_defect():
    # Defect: the number under a dial and beside a bar had no box, as an action sets it. Fix: it is marked with the last action that set it by then.
    _check_numbers("gauge", {"kind": "dial", "min": 0, "max": 100, "unit": "%"},
                   [(1, {"action": "show"}), (1, {"action": "set", "targets": [35]}), (2, {"action": "set", "targets": [92]})],
                   {2.95: {"animations.0.events.1.targets.0": "35%"}, 5.95: {"animations.1.events.0.targets.0": "92%"}})
    _check_numbers("gauge", {"kind": "bars", "bars": [{"id": "x", "label": "Disk"}, {"id": "y", "label": "Memory"}]},
                   [(1, {"action": "show"}), (2, {"action": "set", "targets": ["y", 40]})],
                   {5.95: {"animations.1.events.0.targets.1": "40"}}, absent_list=["animations.1.events.0.targets.0"])


def test_a_jumps_size_is_marked_with_the_box_it_was_given_in_defect():
    # Defect: a jump's "+5" was marked with its empty words. Fix: with its size, or with its words when it has some, or with none when it is worked out.
    line = {"range": [-5, 10], "jumps": [{"id": "a", "from": 0, "by": 5}, {"id": "b", "from": 0, "by": 3, "label": "three"}, {"id": "c", "from": 0, "to": -2}]}
    _check_numbers("number_line", line, [(1, {"action": "show"}), (2, {"action": "jump", "targets": ["a", "b", "c"]})],
                   {5.95: {"jumps.0.by": "+5", "jumps.1.label": "three"}}, absent_list=["jumps.2.by", "jumps.2.to", "jumps.2.label"])


def test_a_stat_is_drawn_with_the_digits_it_was_typed_with_defect():
    # Defect: 3.5 was drawn as 4 unless "Decimals" was set too. Fix: with no "Decimals" a number keeps its own digits, up to three.
    numbers = [{"value": 3.5, "unit": "a"}, {"value": 12, "unit": "b"}, {"value": 0.12345, "unit": "c"}]
    _check_numbers("stat_blocks", {"blocks": [{"id": "x", "numbers": numbers}, {"id": "y", "numbers": [{"value": 3.5, "decimals": 0, "unit": "d"}]}]},
                   [(1, {"action": "show"})], {2: {"blocks.0.numbers.1.unit": "b"}})
    found = probe([make_case("stat_blocks", {"blocks": [{"id": "x", "numbers": numbers}, {"id": "y", "numbers": [{"value": 3.5, "decimals": 0, "unit": "d"}]}]},
                             [(1, {"action": "show"})], 'return [...document.querySelectorAll(".sb-value")].map((element) => element.textContent);', time=2)])[0]
    harness.check("each number keeps the digits it was typed with, and a chosen count of digits wins", found == ["3.5", "12", "0.123", "4"], str(found))
