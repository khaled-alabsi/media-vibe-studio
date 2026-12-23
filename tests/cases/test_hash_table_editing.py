"""Editing a hash table on the live view: each key carries the mark the studio picks it by (a starting key its place in
`entries`, a key a put brings its step's place in the animations), the hash function's box its name and rule, and a key
dropped on another bucket's row moves to that bucket. Each page is read from its own picture in a wide and a tall frame.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import json

import config
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

TABLE = {"buckets": 4, "entries": [["cat", 3], ["dog", 3], ["ant", 1]], "hash_rule": "len(key) % 4", "start_shown": True}
PUT_OWL = [(1, {"action": "put", "targets": ["owl", 2]})]

MARKS_SCRIPT = """
  return {
    marked: [...document.querySelectorAll("[data-field]")].map((element) => ({field: element.getAttribute("data-field"),
      textField: element.getAttribute("data-field-text"), text: element.textContent})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# a drop given as the studio gives it: the drag's end in the page's own pixels, on the row of a bucket
DRAG_SCRIPT = """
  const rowOf = (bucket) => { const box = [...document.querySelectorAll(".bucket")][bucket].getBoundingClientRect();
                              return {dx: 0, dy: 0, x: box.right + 200, y: box.top + box.height / 2}; };
  return {
    canDrag: window.D2V.canDrag(),
    catToZero: window.D2V.readDrag("entries.0", rowOf(0)),
    antToItsOwn: window.D2V.readDrag("entries.2", rowOf(1)),
    owlToOne: window.D2V.readDrag("animations.0.events.0", rowOf(1)),
    offTheTable: window.D2V.readDrag("entries.0", {dx: 0, dy: 0, x: 3, y: 3}),
    hashDragged: window.D2V.readDrag("hash_name", rowOf(0)),
  };
"""


def read_both_frames(event_list, script):
    """Give me what the page reads in a wide frame and in a tall frame."""

    return probe([make_case("hash_table", TABLE, event_list, script, resolution=frame) for frame in (WIDE, TALL)])


def test_each_key_and_the_hash_box_are_marked_defect():
    # Defect: the page marked nothing, so a tap on a key or on the hash function picked nothing.
    for frame_name, found in zip(("wide", "tall"), read_both_frames(PUT_OWL, MARKS_SCRIPT)):
        if not found:
            continue
        pairs = sorted((entry["field"], entry["textField"], entry["text"]) for entry in found["marked"])
        bucket_marks = [("buckets", "buckets", str(bucket)) for bucket in range(4)]      # a click on any bucket opens how many there are
        harness.check(f"each starting key, the put key, the buckets and the hash box's name and rule are marked, {frame_name} frame",
                      pairs == [("animations.0.events.0", "animations.0.events.0.targets.0", "owl"), *bucket_marks,
                                ("entries.0", "entries.0.0", "cat"), ("entries.1", "entries.1.0", "dog"), ("entries.2", "entries.2.0", "ant"),
                                ("hash_name", "hash_name", "hash(key)"), ("hash_rule", "hash_rule", "len(key) % 4")], str(pairs))
        harness.check(f"the page does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_a_key_dropped_on_another_bucket_moves_there_defect():
    # Defect: a key's bucket was typed in a box. Fix: a key dropped on another bucket's row takes that bucket's number; a
    # key a put brings changes its put step's bucket.
    for frame_name, found in zip(("wide", "tall"), read_both_frames(PUT_OWL, DRAG_SCRIPT)):
        if not found:
            continue
        harness.check(f"the page offers a drag, {frame_name} frame", found["canDrag"] is True, str(found))
        harness.check(f"cat dropped on bucket 0's row goes to bucket 0, {frame_name} frame", found["catToZero"] == {"entries.0.1": 0}, str(found["catToZero"]))
        harness.check(f"ant dropped on its own bucket writes nothing, {frame_name} frame", found["antToItsOwn"] is None, str(found["antToItsOwn"]))
        harness.check(f"owl, put by the first step, dropped on bucket 1's row is put in bucket 1, {frame_name} frame",
                      found["owlToOne"] == {"animations.0.events.0.targets.1": 1}, str(found["owlToOne"]))
        harness.check(f"a key dropped off the table writes nothing, {frame_name} frame", found["offTheTable"] is None, str(found["offTheTable"]))
        harness.check(f"the hash box is not dragged, {frame_name} frame", found["hashDragged"] is None, str(found["hashDragged"]))


def test_the_hash_table_actions_have_everyday_titles():
    contract = json.loads((config.WEB_TEMPLATES_DIR / "hash_table.contract.json").read_text(encoding="utf-8"))
    titles = {name: action.get("menu_title", "") for name, action in contract["actions"].items()}
    harness.check("every hash table action has a menu title in everyday words", all(title and "_" not in title for title in titles.values()), str(titles))
    harness.check("the menu titles differ", len(set(titles.values())) == len(titles), str(titles))
