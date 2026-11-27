"""What a teacher can set on the hash table: each setting is read from the page's own picture, so a setting the page
ignores fails here. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from support import harness
from support.page_probe import ACCENT, CROSS, EDGE, STROKES, make_case, probe, rgb

TABLE_SCRIPT = """
  const px = (value) => parseFloat(value);
  const read = (selector) => [...document.querySelectorAll(selector)].map((element) => {
    const style = getComputedStyle(element);
    return {text: element.textContent, display: style.display, fontSize: px(style.fontSize), border: style.borderTopColor, colour: style.color};
  });
  const lines = (selector) => [...document.querySelectorAll(selector)].map((line) => ({stroke: line.getAttribute("stroke"), width: line.getAttribute("stroke-width")}));
  return {hash: read(".hash-box")[0], name: read(".hash-name")[0], rule: read(".hash-rule")[0], buckets: read(".bucket"),
          entries: read(".entry"), missing: read(".missing"), picks: lines("#picks line"), links: lines("#links line")};
"""

TABLE = {"buckets": 3, "entries": [["cat", 1], ["dog", 1]], "hash_rule": "len(key) % 3", "start_shown": True, "missing_label": "not found"}
EVENTS = [(1, {"action": "get", "targets": ["dog"]}), (2, {"action": "get", "targets": ["zoe", 2]}), (3, {"action": "remove", "targets": ["cat"]})]


def read(data):
    return make_case("hash_table", data, EVENTS, TABLE_SCRIPT)


def test_a_hash_table_with_no_setting_is_drawn_as_it_always_was_defect():
    # Defect guard: the new settings must not change a table that names none of them.
    (found,) = probe([read(TABLE)])
    if not found:
        return
    harness.check("the function's box says hash(key) with its rule under it", found["name"]["text"] == "hash(key)" and found["rule"]["text"] == "len(key) % 3", str([found["name"], found["rule"]]))
    harness.check("the buckets are numbered", [bucket["text"] for bucket in found["buckets"]] == ["0", "1", "2"], str(found["buckets"]))
    harness.check("the found key is green, the missing mark and the removed key red",
                  found["entries"][1]["border"] == rgb(STROKES["success"]) and found["missing"][0]["colour"] == rgb(CROSS) and found["entries"][0]["border"] == rgb(CROSS),
                  str([found["entries"], found["missing"]]))
    harness.check("the arrows are the highlight colour, 5 px, and the chain links the look's grey, 3 px",
                  all(line == {"stroke": ACCENT, "width": "5"} for line in found["picks"]) and found["links"]
                  and all(line == {"stroke": EDGE, "width": "3"} for line in found["links"]), str([found["picks"], found["links"]]))


def test_the_hash_function_box_takes_the_teachers_name_defect():
    # Defect: the box always said "hash(key)". Fix: `hash_name`; an empty name leaves the box with its rule alone.
    named, empty = probe([read({**TABLE, "hash_name": "MD5"}), read({**TABLE, "hash_name": ""})])
    if not (named and empty):
        return
    harness.check("the box says the name given", named["name"]["text"] == "MD5", str(named["name"]))
    harness.check("an empty name writes nothing there", empty["name"]["text"] == "", str(empty["name"]))


def test_the_hash_table_colours_and_widths_can_be_set_defect():
    # Defect: the found key, the missing key, the lit parts and the arrows had one colour and width each. Fix:
    # `look.found_colour`, `missing_colour`, `lit_colour` and `arrow_width`.
    look = {"found_colour": "#112233", "missing_colour": "#223344", "lit_colour": "warning", "arrow_width": "thick"}
    thin, styled = probe([read({**TABLE, "look": {"arrow_width": "thin"}}), read({**TABLE, "look": look})])
    if not (thin and styled):
        return
    harness.check("a found key takes the colour named", styled["entries"][1]["border"] == "rgb(17, 34, 51)", str(styled["entries"][1]))
    harness.check("a missing key's mark and a removed key take the other colour",
                  styled["missing"][0]["colour"] == "rgb(34, 51, 68)" and styled["entries"][0]["border"] == "rgb(34, 51, 68)", str([styled["missing"], styled["entries"][0]]))
    harness.check("the function's box and the arrows take the lit colour", styled["hash"]["border"] == rgb(STROKES["warning"])
                  and all(line["stroke"] == STROKES["warning"] for line in styled["picks"]), str([styled["hash"], styled["picks"]]))
    harness.check("a thick arrow is 8 px with 5 px links, a thin one 3 px with 2 px links",
                  all(line["width"] == "8" for line in styled["picks"]) and all(line["width"] == "5" for line in styled["links"])
                  and all(line["width"] == "3" for line in thin["picks"]) and all(line["width"] == "2" for line in thin["links"]),
                  str([styled["picks"], styled["links"], thin["picks"], thin["links"]]))


def test_the_hash_table_parts_can_be_turned_off_defect():
    # Defect: the bucket numbers, the chain links and the rule under the function's name always showed. Fix:
    # `look.show_bucket_numbers`, `show_chain_links` and `show_rule`.
    (found,) = probe([read({**TABLE, "look": {"show_bucket_numbers": False, "show_chain_links": False, "show_rule": False}})])
    if not found:
        return
    harness.check("the buckets are empty boxes", [bucket["text"] for bucket in found["buckets"]] == ["", "", ""], str(found["buckets"]))
    harness.check("no arrows join the keys of a chain", found["links"] == [], str(found["links"]))
    harness.check("the rule is not shown", found["rule"]["display"] == "none", str(found["rule"]))


def test_the_hash_table_text_size_changes_its_words_defect():
    # Defect: the table had no size of the words. Fix: `text_size` small, normal or large.
    small, normal, large = probe([read({**TABLE, "text_size": size}) for size in ("small", "normal", "large")])
    if not (small and normal and large):
        return
    for part in ("buckets", "entries"):
        sizes = [found[part][0]["fontSize"] for found in (small, normal, large)]
        harness.check(f"the {part}' words are smaller when small and larger when large", sizes[0] < sizes[1] < sizes[2], str(sizes))
    names = [found["name"]["fontSize"] for found in (small, normal, large)]
    harness.check("the function's name follows", names[0] < names[1] < names[2], str(names))
