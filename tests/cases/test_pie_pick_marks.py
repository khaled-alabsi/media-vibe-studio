"""The `pie` page marks each slice's shape and its label with the slice's place in the scene's data (`slices.2`, its words
`slices.2.label`, list numbers counted from 0, the data's order whatever order is drawn), so a click on the slice or on its label
opens that slice in the studio's form. A slice written `pulled_out` stands out from the first frame. Each case is read from the
page's own picture in a wide and in a tall frame. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each
test fail on them."""

from services import web_template_contract_service
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

PIE = {"slices": [{"id": "search", "label": "Search", "value": 52}, {"id": "social", "label": "Social", "value": 21},
                  {"id": "direct", "label": "Direct", "value": 27}]}
SHOW = [(1, {"action": "show"})]

MARKS_SCRIPT = """
  const hitsOf = (group) => {
    const box = group.getBoundingClientRect();
    let hits = 0;
    for (let x = box.left + 2; x < box.right; x += 12) {
      for (let y = box.top + 2; y < box.bottom; y += 12) {
        const target = document.elementFromPoint(x, y);
        if (target && target.closest("[data-field]") === group) {
          hits += 1;
        }
      }
    }
    return hits;
  };
  return {
    fields: [...document.querySelectorAll("[data-field]")].map((element) => ({path: element.getAttribute("data-field"),
      text: element.getAttribute("data-field-text"), tag: element.tagName.toLowerCase(), words: element.textContent,
      width: element.getBoundingClientRect().width, height: element.getBoundingClientRect().height,
      hits: element.tagName.toLowerCase() === "g" ? hitsOf(element) : null})),
    pieceCount: document.querySelectorAll("[data-piece]").length,
  };
"""

# where each slice's path stands: the x and y of its translate, in the order the slices are written
PULL_SCRIPT = """
  return [...document.querySelectorAll("svg path")].map((path) => path.getAttribute("transform").match(/-?[\\d.]+/g).map(Number));
"""


def distances_from(spot_list, centre):
    return [round(((spot[0] - centre[0]) ** 2 + (spot[1] - centre[1]) ** 2) ** 0.5) for spot in spot_list]


def read_both_frames(data, events, script):
    return zip(("wide", "tall"), probe([make_case("pie", data, events, script, resolution=frame) for frame in (WIDE, TALL)]))


def test_the_pie_marks_each_slice_and_its_label():
    # Defect: a click on a slice did nothing and a click on its label put the cursor in the slice's hidden id box. Fix: the
    # slice's group and its label carry the slice's place in the data, and the label's words field.
    for frame_name, found in read_both_frames(PIE, SHOW, MARKS_SCRIPT):
        if not found:
            continue
        shapes = sorted(entry["path"] for entry in found["fields"] if entry["tag"] == "g")
        labels = sorted(entry["path"] for entry in found["fields"] if entry["tag"] == "div")
        harness.check(f"each slice's shape is marked by its place in the data, {frame_name} frame",
                      shapes == ["slices.0", "slices.1", "slices.2"], str(found["fields"]))
        harness.check(f"each slice's label is marked by its place in the data, {frame_name} frame",
                      labels == ["slices.0", "slices.1", "slices.2"], str(found["fields"]))
        harness.check(f"each mark names the field of the slice's words, and a percentage the field of its size, {frame_name} frame",
                      all(entry["text"] == f"{entry['path']}.{'value' if entry['tag'] == 'span' else 'label'}" for entry in found["fields"]),
                      str(found["fields"]))
        words = {entry["path"]: entry["words"] for entry in found["fields"] if entry["tag"] == "div"}
        harness.check(f"each label holds its own slice's name, {frame_name} frame",
                      all(name in words.get(f"slices.{index}", "") for index, name in enumerate(("Search", "Social", "Direct"))), str(words))
        harness.check(f"a click inside each slice reaches the marked group, {frame_name} frame",
                      all(entry["hits"] > 0 for entry in found["fields"] if entry["tag"] == "g"), str([entry["hits"] for entry in found["fields"]]))
        harness.check(f"the pie does not use data-piece, {frame_name} frame", found["pieceCount"] == 0, str(found["pieceCount"]))


def test_the_marks_follow_the_data_order_when_the_pie_is_drawn_biggest_first():
    data = {**PIE, "look": {"order": "biggest_first"}}
    for frame_name, found in read_both_frames(data, SHOW, MARKS_SCRIPT):
        if not found:
            continue
        words = {entry["path"]: entry["words"] for entry in found["fields"] if entry["tag"] == "div"}
        harness.check(f"a label's mark is its slice's place as written, not as drawn, {frame_name} frame",
                      "Search" in words.get("slices.0", "") and "Direct" in words.get("slices.2", ""), str(words))


# a drag of `length` page pixels on a slice, away from the pie's middle (a negative length: towards it), as the studio reports it
# at the drag's end; the middle is read from Social's slice, which is never pulled out here
DRAG_SCRIPT = """
  const [cx, cy] = document.querySelector('g[data-field="slices.1"] path').getAttribute("transform").match(/-?[\\d.]+/g).map(Number);
  const drag = (field, length) => {
    const box = document.querySelector(`g[data-field="${field}"]`).getBoundingClientRect();
    const [mx, my] = [box.left + box.width / 2, box.top + box.height / 2];
    const away = Math.hypot(mx - cx, my - cy);
    const [dx, dy] = [(mx - cx) / away * length, (my - cy) / away * length];
    return window.D2V.canDrag() ? window.D2V.readDrag(field, {dx, dy, x: mx + dx, y: my + dy}) : "no drag";
  };
  return {socialOut: drag("slices.1", 40), socialIn: drag("slices.1", -40), socialNudged: drag("slices.1", 4), directIn: drag("slices.2", -40)};
"""


def test_a_slice_dragged_away_from_the_middle_is_pulled_out_and_dragged_back_goes_in():
    # Defect: a slice could be pulled out only by finding a tick box in its card in the form. Fix: in the studio, a slice dragged
    # out from the pie's middle is pulled out, and one dragged back in returns; a nudge of a few pixels changes nothing.
    pulled = {"slices": [*PIE["slices"][:2], {**PIE["slices"][2], "pulled_out": True}]}
    found = probe([make_case("pie", pulled, SHOW, DRAG_SCRIPT, time=5, resolution=WIDE)])[0]
    if not found:
        return
    harness.check("Social dragged out is pulled out", found["socialOut"] == {"slices.1.pulled_out": True}, str(found))
    harness.check("Social, already in, dragged in changes nothing", found["socialIn"] is None, str(found))
    harness.check("a nudge of 4 pixels changes nothing", found["socialNudged"] is None, str(found))
    harness.check("Direct, pulled out, dragged in goes back", found["directIn"] == {"slices.2.pulled_out": False}, str(found))


def test_a_slice_written_pulled_out_stands_out_until_a_highlight_sends_it_back():
    pulled = {"slices": [{**PIE["slices"][0], "pulled_out": True}, *PIE["slices"][1:]]}
    plain_list = probe([make_case("pie", PIE, SHOW, PULL_SCRIPT)])
    standing_list = probe([make_case("pie", pulled, SHOW, PULL_SCRIPT)])
    sent_back_list = probe([make_case("pie", pulled, SHOW + [(2, {"action": "highlight", "targets": ["direct"]})], PULL_SCRIPT, time=5.5)])
    if not (plain_list[0] and standing_list[0] and sent_back_list[0]):
        return
    centre = plain_list[0][0]
    harness.check("a pie with no pulled_out slice keeps every slice in place", plain_list[0] == [centre] * 3, str(plain_list[0]))
    standing = distances_from(standing_list[0], centre)
    harness.check("the slice written pulled_out stands out from the centre and the others do not",
                  standing[0] > 20 and standing[1:] == [0, 0], str(standing))
    sent_back = distances_from(sent_back_list[0], centre)
    harness.check("a highlight of another slice pulls that one out and sends the written one back",
                  sent_back[0] == 0 and sent_back[2] > 20, str(sent_back))


def test_the_pie_contract_names_its_actions_and_the_pull_field_for_the_form():
    contract = web_template_contract_service.load_web_template_contracts()["pie"]
    slice_properties = contract.data_schema["properties"]["slices"]["items"]["properties"]
    harness.check("each action of the pie has a menu title in plain words",
                  {name: action.get("menu_title") for name, action in contract.actions.items()} == {"show": "Sweeps in", "highlight": "Pulls out"},
                  str(contract.actions))
    harness.check("a slice can hold a colour and a pulled-out flag, both optional",
                  {"style", "pulled_out"} <= set(slice_properties) and "pulled_out" not in contract.data_schema["properties"]["slices"]["items"]["required"],
                  str(sorted(slice_properties)))
