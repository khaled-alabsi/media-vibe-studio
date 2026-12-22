"""How the pages of joined boxes and circles (`venn`, `breakdown`, `process_path`, `graph_walk`, `state_machine`) are drawn and
marked while a person edits them in the studio: no name covers another, every thing answers a click, and one change moves
only what it changes. Each case opens the tool's page through the page probe (`support/page_probe.py`)."""

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe, rgb

FRAME_LIST = (("wide", WIDE), ("tall", TALL))
FIND_OVERLAPS = """
const listOverlaps = (boxList) => {
  const found = [];
  for (const [place, one] of boxList.entries()) {
    for (const other of boxList.slice(place + 1)) {
      const width = Math.min(one.right, other.right) - Math.max(one.left, other.left);
      const height = Math.min(one.bottom, other.bottom) - Math.max(one.top, other.top);
      if (width > 1 && height > 1) {
        found.push(`${one.name} on ${other.name}`);
      }
    }
  }
  return found;
};
const readBox = (element, name) => { const box = element.getBoundingClientRect(); return {name, left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
"""

# ---- venn

CIRCLES = [{"id": "cats", "name": "Cats"}, {"id": "rabbits", "name": "Rabbits"}, {"id": "dogs", "name": "Dogs"}]
CROWDED_VENN = {"sets": CIRCLES,
                "items": [{"id": "purr", "text": "Purr", "in": ["cats", "rabbits", "dogs"]}, {"id": "bark", "text": "Bark", "in": ["cats", "rabbits", "dogs"]},
                          {"id": "pets", "text": "Kept as pets", "in": ["cats", "rabbits", "dogs"]}, {"id": "vet", "text": "Need a vet", "in": ["cats", "dogs"]},
                          {"id": "hair", "text": "Shed hair", "in": ["cats", "dogs"]}, {"id": "sleep", "text": "Sleep a lot", "in": ["cats", "dogs"]}]}
SHOW_VENN = [(1, {"action": "show"}), (2, {"action": "place"})]
READ_VENN = FIND_OVERLAPS + """
const circleList = [...document.querySelectorAll("circle[data-field^='sets.']")].map((element) => {
  const box = element.getBoundingClientRect();
  return {x: box.left + box.width / 2, y: box.top + box.height / 2, r: box.width / 2};
});
const itemList = [...document.querySelectorAll("[data-field^='items.']")];
return {overlaps: listOverlaps(itemList.map((element) => readBox(element, element.textContent))),
        inside: Object.fromEntries(itemList.map((element) => {
          const box = element.getBoundingClientRect();
          const [x, y] = [box.left + box.width / 2, box.top + box.height / 2];
          return [element.textContent, circleList.map((circle, index) => (Math.hypot(x - circle.x, y - circle.y) < circle.r ? index : -1)).filter((index) => index >= 0)];
        }))};
"""


def test_the_names_in_the_middle_of_three_circles_do_not_cover_each_other_defect():
    # The defect: three things in the middle of three circles and three more in the part beside it lay on each other, so half of
    # them could not be read. The fix: the names of the whole picture are laid out together, each with its middle in its own part.
    for (name, _frame), found in zip(FRAME_LIST, probe([make_case("venn", CROWDED_VENN, SHOW_VENN, READ_VENN, resolution=frame) for _name, frame in FRAME_LIST])):
        if not found:
            continue
        harness.check(f"no name covers another, {name} frame", found["overlaps"] == [], str(found["overlaps"]))
        wanted = {"Purr": [0, 1, 2], "Bark": [0, 1, 2], "Kept as pets": [0, 1, 2], "Need a vet": [0, 2], "Shed hair": [0, 2], "Sleep a lot": [0, 2]}
        harness.check(f"the middle of each name stands in the circles it belongs to, {name} frame", found["inside"] == wanted, str(found["inside"]))


PULL_IN_VENN = """
const [cats, rabbits, dogs] = [...document.querySelectorAll("circle[data-field^='sets.']")].map((element) => element.getBoundingClientRect());
const middle = {dx: 0, dy: 0, x: (cats.left + cats.right + rabbits.left + rabbits.right + dogs.left + dogs.right) / 6,
                y: (cats.top + cats.bottom + rabbits.top + rabbits.bottom + dogs.top + dogs.bottom) / 6};
const readMark = () => { const mark = document.querySelector("[data-part='drop-mark']"); return mark ? mark.querySelectorAll("g[clip-path]").length : 0; };
const values = D2V.readDrag("items.3", middle);
const drawn = D2V.drawDrag("items.3", values);
const over = readMark();
const outside = D2V.readDrag("items.3", {dx: 0, dy: 0, x: 4, y: 4});
D2V.drawDrag("items.3", outside);
return {values, drawn, over, outside, afterwards: readMark()};
"""


def test_the_part_a_pulled_thing_will_belong_to_is_marked_defect():
    # The defect: while a thing was pulled into the middle of three circles the dashed mark stood round one circle only, and a
    # let-go beside the circles said only that it cannot stand there. The fix: the page fills the very part, and says where to let go.
    found, = probe([make_case("venn", CROWDED_VENN, SHOW_VENN, PULL_IN_VENN)])
    harness.check("let go in the middle it belongs to all three", found["values"] == {"items.3.in": ["cats", "rabbits", "dogs"]}, str(found))
    harness.check("the page says it marks the target itself", found["drawn"] == "target", str(found))
    harness.check("the mark is cut by all three circles", found["over"] == 3, str(found))
    harness.check("outside the page says where to let go", found["outside"] == {"note": "Let it go inside a circle"}, str(found))
    harness.check("outside nothing is marked", found["afterwards"] == 0, str(found))


# ---- breakdown

BREAKDOWN = {"whole": {"id": "app", "title": "Build an app"},
             "parts": [{"id": "one", "title": "Plan", "points": ["Goals", "Budget"]}, {"id": "two", "title": "Build", "style": "#ff8800"}], "camera_zoom": 0}
READ_BREAKDOWN = """
return {points: [...document.querySelectorAll(".bd-point")].map((element) => [element.textContent, element.getAttribute("data-field"), element.getAttribute("data-field-text")]),
        borders: [...document.querySelectorAll(".bd-card:not(.whole)")].map((card) => getComputedStyle(card).borderTopColor)};
"""


def test_a_small_point_of_a_card_is_picked_by_itself_defect():
    # The defect: a click on a small point picked its whole card, and a double-click typed nowhere. The fix: each point is marked.
    found, = probe([make_case("breakdown", BREAKDOWN, [(1, {"action": "show", "targets": ["app", "one", "two"]})], READ_BREAKDOWN)])
    harness.check("each point carries its own place and its text box", found["points"] == [["Goals", "parts.0.points.0", "parts.0.points.0"],
                                                                                            ["Budget", "parts.0.points.1", "parts.0.points.1"]], str(found["points"]))
    harness.check("a card takes the colour chosen for it", found["borders"][1] == rgb("#ff8800"), str(found["borders"]))


# ---- process_path

STEP_LIST = [{"id": f"s{index}", "title": title} for index, title in enumerate(("Request", "Approval", "Order", "Paid", "Pack", "Send"))]


def make_path(step_count: int, branch_count: int, **more: object) -> dict:
    """Give me a path of `step_count` steps with `branch_count` side paths that all leave from its second step."""

    branch_list = [{"id": f"b{index}", "from": "s1", "title": f"Side path {index + 1}", "label": "no", "kind": "bad"} for index in range(branch_count)]

    return {"steps": STEP_LIST[:step_count], "branches": branch_list, **more}


def show_path(data: dict) -> list[tuple[int, dict]]:
    """Give me the one event that shows every step and every side path of `data`."""

    return [(1, {"action": "show", "targets": [thing["id"] for thing in [*data["steps"], *data["branches"]]]})]


READ_PATH = FIND_OVERLAPS + """
const area = D2V.contentArea();
const cardList = [...document.querySelectorAll(".pp-card")];
const isCutByView = (box) => {
  for (let node = cardList[0].parentElement; node; node = node.parentElement) {
    const inset = /inset\\(([\\d.]+)px ([\\d.]+)px/.exec(getComputedStyle(node).clipPath || "");
    if (inset) {
      const view = node.getBoundingClientRect();
      return box.left < view.left + Number(inset[2]) - 1 || box.right > view.right - Number(inset[2]) + 1;
    }
  }
  return false;
};
return {overlaps: listOverlaps(cardList.map((card) => readBox(card, card.textContent))),
        cut: cardList.map((card) => readBox(card, card.textContent)).filter(isCutByView).map((box) => box.name),
        tooLow: cardList.filter((card) => card.scrollHeight > card.clientHeight + 1).map((card) => card.textContent),
        leastHeight: Math.min(...cardList.map((card) => card.getBoundingClientRect().height)),
        bottom: Math.max(...cardList.map((card) => card.getBoundingClientRect().bottom)), top: Math.min(...cardList.map((card) => card.getBoundingClientRect().top)),
        area: {top: area.top, bottom: area.bottom}};
"""


def test_the_side_paths_of_one_step_stay_readable_in_a_tall_frame_defect():
    # The defect: in a tall video three side paths of one step were strips thinner than their words, and five lay on each other:
    # they shared the height of the step's card. The fix: a side card is as high as its words need, and its step gets that room.
    shape_list = [(6, 3), (6, 5), (3, 5), (4, 1)]
    found_list = probe([make_case("process_path", data, show_path(data), READ_PATH, resolution=TALL) for data in [make_path(*shape) for shape in shape_list]])
    for (step_count, branch_count), found in zip(shape_list, found_list):
        name = f"{step_count} steps, {branch_count} side paths"
        harness.check(f"no card lies on another, {name}", found["overlaps"] == [], str(found["overlaps"]))
        harness.check(f"every card holds its words, {name}", found["tooLow"] == [], str(found["tooLow"]))
        harness.check(f"every card is at least 60 px high, {name}", found["leastHeight"] >= 60, str(found["leastHeight"]))
        harness.check(f"the drawing stays inside the content area, {name}",
                      found["top"] >= found["area"]["top"] - 1 and found["bottom"] <= found["area"]["bottom"] + 1, str(found))


READ_WORDS_AND_SIDE_ARROWS = """
const area = D2V.contentArea();
const cardList = [...document.querySelectorAll(".pp-card")];
const from = document.querySelector('.pp-card[data-field="steps.1"]').getBoundingClientRect();
const startList = [...document.querySelectorAll("svg path[data-field^='branches.']")].map((path) => path.getPointAtLength(0));
return {outside: cardList.filter((card) => {
          const box = card.getBoundingClientRect();
          return [...card.querySelectorAll(".pp-title, .pp-note")].some((words) => words.getBoundingClientRect().top < box.top + 4
                                                                                   || words.getBoundingClientRect().bottom > box.bottom - 4);
        }).map((card) => card.textContent),
        loose: startList.filter((point) => point.y < from.top || point.y > from.bottom || Math.abs(point.x - from.right) > 8).length, arrows: startList.length,
        bottom: Math.max(...cardList.map((card) => card.getBoundingClientRect().bottom)), top: Math.min(...cardList.map((card) => card.getBoundingClientRect().top)),
        area: {top: area.top, bottom: area.bottom}};
"""


def test_a_step_beside_many_side_paths_holds_its_words_and_their_arrows_start_at_it_defect():
    # The defect: in a tall video with five side paths of one step, a step with a small line under its name ran out of its low card, and
    # the arrows of the outer side paths began in empty space above and below their step. The fix: a step's card is as high as its
    # own words need, and every side arrow starts at the edge of its step.
    data = make_path(4, 5)
    data["steps"] = [{**data["steps"][0], "note": "a person asks to buy"}, {**data["steps"][1], "note": "by amount"}, *data["steps"][2:]]
    found, = probe([make_case("process_path", data, show_path(data), READ_WORDS_AND_SIDE_ARROWS, resolution=TALL)])
    harness.check("every card holds its words", found["outside"] == [], str(found["outside"]))
    harness.check("each of the five side arrows starts at its step", found["arrows"] == 5 and found["loose"] == 0, str(found))
    harness.check("the drawing stays inside the content area", found["top"] >= found["area"]["top"] - 1 and found["bottom"] <= found["area"]["bottom"] + 1, str(found))


def test_the_last_card_of_a_path_with_side_paths_is_whole_at_the_end_defect():
    # The defect: in a wide video five steps with two side paths filled the row, and at the end of a short last animation the last
    # card was cut at the right: the camera was still zooming out. The fix: the camera shows the whole row before that animation ends.
    data = make_path(5, 2)
    event_list = [(1, {"action": "show", "targets": ["s0", "s1", "s2", "s3"]}), (2, {"action": "show", "targets": ["b0", "b1"]}),
                  (3, {"action": "show", "targets": ["s4"], "at": 0.6})]
    for name, found in zip(("three animations", "one animation"), probe([make_case("process_path", data, event_list, READ_PATH, time=9.0),
                                                                          make_case("process_path", data, show_path(data), READ_PATH, time=9.0)])):
        harness.check(f"no card is cut by the view's edge, {name}", found["cut"] == [], str(found))


PULL_SIDE_PATH = """
const middleOf = (field) => { const box = document.querySelector(`.pp-card[data-field="${field}"]`).getBoundingClientRect(); return {dx: 0, dy: 0, x: box.left + box.width / 2, y: box.top + box.height / 2}; };
const pathList = [...document.querySelectorAll("svg path")].map((path) => path.getAttribute("data-field")).filter(Boolean);
return {canPull: D2V.canDragField("branches.0"), canPullStep: D2V.canDragField("steps.0"), onAnother: D2V.readDrag("branches.0", middleOf("steps.2")),
        onItsOwn: D2V.readDrag("branches.0", middleOf("steps.1")), nowhere: D2V.readDrag("branches.0", {dx: 0, dy: 0, x: 3, y: 3}), arrows: pathList,
        colour: getComputedStyle(document.querySelector('.pp-card[data-field="steps.0"]')).borderTopColor};
"""


def test_a_side_path_let_go_on_a_step_leaves_from_it_and_an_arrow_is_picked_defect():
    # The defect: a side path pulled onto another step went back, an arrow between two steps answered no click, and a step had no
    # colour. The fix: the side path leaves from that step, an arrow picks the step it starts at (Add puts a step there), a step takes a colour.
    data = make_path(4, 1, camera_zoom=0)
    data["steps"] = [{**data["steps"][0], "style": "#ff8800"}, *data["steps"][1:]]
    for (name, _frame), found in zip(FRAME_LIST, probe([make_case("process_path", data, show_path(data), PULL_SIDE_PATH, resolution=frame) for _name, frame in FRAME_LIST])):
        harness.check(f"a side path can be pulled, a step only takes another's place, {name}", found["canPull"] and not found["canPullStep"], str(found))
        harness.check(f"let go on the third step it leaves from there, {name}", found["onAnother"] == {"branches.0.from": "s2"}, str(found))
        harness.check(f"on its own step and beside the cards nothing changes, {name}", found["onItsOwn"] is None and found["nowhere"] is None, str(found))
        harness.check(f"each arrow is marked as the step or the side path it belongs to, {name}",
                      found["arrows"] == ["steps.0", "steps.1", "steps.2", "branches.0"], str(found["arrows"]))
        harness.check(f"the step takes its colour, {name}", found["colour"] == rgb("#ff8800"), found["colour"])


# ---- graph_walk and state_machine

WALK = {"nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}, {"id": "c", "label": "C"}],
        "edges": [{"from": "a", "to": "b", "label": "4"}, {"from": "a", "to": "c"}], "start": "a"}
SHOW_WALK = [(1, {"action": "show"}), (1, {"action": "frontier", "targets": ["a"]})]
READ_GRAPH = """
const markList = [...document.querySelectorAll("[data-field]")];
const fieldList = [...new Set(markList.map((element) => element.getAttribute("data-field")))].sort();
const boxList = markList.map((element) => element.getBoundingClientRect());
const middle = {};
for (const element of document.querySelectorAll(".graph-label")) {
  const box = element.getBoundingClientRect();
  middle[element.textContent] = [Math.round(box.left + box.width / 2), Math.round(box.top + box.height / 2)];
}
return {fieldList, middle, left: Math.min(...boxList.map((box) => box.left)), right: Math.max(...boxList.map((box) => box.right)),
        top: Math.min(...boxList.map((box) => box.top)), bottom: Math.max(...boxList.map((box) => box.bottom)),
        panelLeft: document.querySelector(".frontier-title")?.getBoundingClientRect().left ?? null};
"""


def test_a_line_of_the_graph_walk_is_picked_and_the_graph_fills_its_part_defect():
    # The defect: a click on a line between two nodes picked a node, and in a wide frame a graph of three nodes took a quarter of
    # the width, low and left. The fix: each line is marked, and a small graph is enlarged to its part of the frame.
    wide, tall = probe([make_case("graph_walk", WALK, SHOW_WALK, READ_GRAPH, resolution=frame) for _name, frame in FRAME_LIST])
    for name, found in (("wide", wide), ("tall", tall)):
        harness.check(f"nodes and lines are marked, {name} frame", found["fieldList"] == ["edges.0", "edges.1", "nodes.0", "nodes.1", "nodes.2"], str(found["fieldList"]))
    harness.check("wide: the graph is at least half as high as the frame", wide["bottom"] - wide["top"] >= 0.5 * WIDE[1], str(wide))
    harness.check("wide: the graph stands in the middle of the height", abs((wide["bottom"] + wide["top"]) / 2 - WIDE[1] / 2) <= 90, str(wide))
    harness.check("wide: the graph stands beside the queue, not over it", wide["right"] < wide["panelLeft"], str(wide))


CHAIN = ("Idle", "Paid", "Packed", "Sent")
CHAIN_IDS = [label.lower() for label in CHAIN]


def make_machine(back_list: list[tuple[str, str]]) -> dict:
    """Give me a machine of four states in a chain, with an arrow back for each pair of `back_list`."""

    move_list = [*zip(CHAIN_IDS, CHAIN_IDS[1:]), *back_list]

    return {"states": [{"id": state, "label": label, **({"kind": "start"} if state == "idle" else {})} for state, label in zip(CHAIN_IDS, CHAIN)],
            "transitions": [{"from": start, "to": end, "event": "go"} for start, end in move_list]}


def test_an_arrow_back_leaves_the_order_of_the_states_defect():
    # The defect: one added arrow from the last state to the first moved every state to another place, the first one into the
    # middle. The fix: the chart is laid out from its start, so an arrow back is drawn as an arrow back.
    back_list = [[], [("sent", "idle")], [("packed", "idle")], [("sent", "paid"), ("packed", "idle")]]
    machine_list = [make_machine(back) for back in back_list]
    event_list = [(1, {"action": "show", "targets": CHAIN_IDS})]
    for back, found in zip(back_list, probe([make_case("state_machine", machine, event_list, READ_GRAPH) for machine in machine_list])):
        order = sorted(found["middle"], key=lambda label: found["middle"][label][0])
        harness.check(f"left to right the states keep their order, arrows back: {back}", order == list(CHAIN), str(found["middle"]))
