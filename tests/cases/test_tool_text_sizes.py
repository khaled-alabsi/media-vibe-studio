"""Every tool's example is large enough to read: its smallest words are at least 28 px high in a wide frame and 34 px in a tall one, at the
end of each of its animations, and in a tall frame no words stand where a phone's player cuts the sides. The pages open in a browser: run with
`--integration`. `D2V_NEW_SCENE_TOOLS=pie,tree` measures only these tools."""

import json

from cases import test_new_scenes_draw as new_scenes
from support import harness
from support import page_probe

import scene_preview_service
import template_catalogue_service

SMALLEST_TEXT_PX = {"wide": 28, "tall": 34}                    # the usability plan's batch 5; 34 px is the constitution's rule 8 for a Short
SIDE_BAND_PX = 60                                              # words nearer than this to a tall frame's side are cut by a phone's player
PX_TOLERANCE = 0.5                                             # a scaled size is a rounded one: 27.9 is 28

# At the end of each animation: every text a person sees with its height on the frame (its font's size with every scale laid over it), and the
# words that stand in a side band at every one of those moments.
SIZE_SCRIPT = """
  const seenOpacity = (element) => {
    let opacity = 1;
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === "none" || style.visibility === "hidden") { return 0; }
      opacity *= Number.parseFloat(style.opacity || "1");
    }
    return opacity;
  };
  const scaleOf = (element, box) => {
    if (element.getScreenCTM) { const matrix = element.getScreenCTM(); return Math.hypot(matrix.a, matrix.b); }
    return element.offsetWidth ? box.width / element.offsetWidth : 1;
  };
  const sizeByText = {};
  const clearByText = {};
  for (const second of SECONDS) {
    await window.D2V.seek(second);
    for (const element of document.querySelectorAll("#stage *")) {
      const isText = [...element.childNodes].some((node) => node.nodeType === 3 && node.textContent.trim() !== "");
      const box = element.getBoundingClientRect();
      const isOnFrame = box.width + box.height > 4 && box.right > 0 && box.bottom > 0 && box.left < innerWidth && box.top < innerHeight;
      if (!isText || !isOnFrame || seenOpacity(element) < 0.2) { continue; }
      const text = element.textContent.trim().slice(0, 24);
      const size = Number.parseFloat(getComputedStyle(element).fontSize) * scaleOf(element, box);
      sizeByText[text] = Math.min(sizeByText[text] ?? Infinity, Math.round(size * 10) / 10);
      const letters = document.createRange();                  // the words alone: a heading's own box can run to the frame's sides
      letters.selectNodeContents(element);
      const words = letters.getBoundingClientRect();
      const isClear = words.left >= SIDE_BAND && words.right <= innerWidth - SIDE_BAND;
      clearByText[text] = clearByText[text] || isClear;        // a camera close on one thing may cut its neighbour, whose own moment shows it whole
    }
  }
  return {sizeList: Object.entries(sizeByText).sort((one, other) => one[1] - other[1]),
          sideList: Object.keys(clearByText).filter((text) => !clearByText[text])};
"""


# At the end of each animation, once the camera stands still: every card on the picture that is seen in part, by its words.
CUT_CARD_SCRIPT = """
  const cutList = [];
  for (const second of SECONDS) {
    await window.D2V.seek(second);
    for (const card of document.querySelectorAll("CARDS")) {
      const box = card.getBoundingClientRect();
      const isTouching = box.right > 2 && box.left < innerWidth - 2 && box.bottom > 2 && box.top < innerHeight - 2;
      const isInside = box.left >= -2 && box.right <= innerWidth + 2 && box.top >= -2 && box.bottom <= innerHeight + 2;
      if (Number.parseFloat(getComputedStyle(card).opacity) > 0.5 && isTouching && !isInside) { cutList.push(`${second} s: ${card.textContent.trim().slice(0, 20)}`); }
    }
  }
  return cutList;
"""
CARDS_BY_TOOL = {"board_mock": ".bm-column, .bm-card", "breakdown": ".bd-card", "process_path": ".pp-card"}   # the tools whose camera comes closer to a card


# The share of the content area's width and height that the drawing takes at the end of the scene: the box round everything a person sees but the title.
FILL_SCRIPT = """
  await window.D2V.seek(SECOND);
  const area = window.D2V.contentArea();
  const seen = {left: Infinity, right: -Infinity, top: Infinity, bottom: -Infinity};
  for (const element of document.querySelectorAll("#stage *")) {
    const box = element.getBoundingClientRect();
    const isLeaf = element.children.length === 0 && box.width + box.height > 4;
    if (!isLeaf || element.closest(".d2v-header, defs") || box.width > 0.95 * innerWidth) { continue; }
    let opacity = 1;
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) { opacity *= Number.parseFloat(getComputedStyle(node).opacity || "1"); }
    if (opacity < 0.2 || getComputedStyle(element).visibility === "hidden") { continue; }
    seen.left = Math.min(seen.left, box.left); seen.right = Math.max(seen.right, box.right);
    seen.top = Math.min(seen.top, box.top); seen.bottom = Math.max(seen.bottom, box.bottom);
  }
  return {across: (seen.right - seen.left) / area.width, down: (seen.bottom - seen.top) / area.height,
          isInside: seen.left >= 40 && seen.right <= innerWidth - 40 && seen.top >= area.top - 40 && seen.bottom <= area.bottom + 40};
"""
GROWING_TOOLS = ["bits", "data_structure", "flowchart", "graph_walk", "linked_list", "mind_map", "state_machine", "tree"]   # they ask the kit to fill a wide frame
WANTED_FILL_SHARE = 0.85                                       # of the content area's width or of its height, whichever stops the drawing first


def test_a_small_drawing_fills_a_wide_frame_defect():
    # Defect: in a wide video a small graph, tree, list or row of bits stood at its own size in the middle of the frame, two thirds of it empty.
    # Fix: these tools ask the kit to enlarge the drawing until it reaches the content area's sides or its top and bottom.
    case_list, tool_list = [], []
    for item in new_scenes._make_new_scenes():
        resolution = tuple(item["resolution"])
        if item["tool"] not in GROWING_TOOLS or new_scenes.FRAME_NAMES[resolution] != "wide":
            continue
        preview = scene_preview_service.build_scene_preview(scene=item["scene"], resolution=resolution, style_name=new_scenes.STYLE_NAME,
                                                            project_dir=None)
        timeline, _ = scene_preview_service.compile_scene_timeline(scene=item["scene"], timing=preview["timing"], resolution=resolution,
                                                                   style_name=new_scenes.STYLE_NAME, fps=15)
        for animation in preview["timing"]["animations"]:
            script = FILL_SCRIPT.replace("SECOND", str(animation["end"] - 0.05))
            case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"], "seek": 0,
                              "expression": f"async () => {{{script}}}"})
            tool_list.append(item["tool"])
    value_list = page_probe.probe(case_list)
    for tool in dict.fromkeys(tool_list):
        # a list that grows and shrinks keeps one size through the scene, so it fills the frame where it is longest
        found_list = [value for name, value in zip(tool_list, value_list) if name == tool]
        harness.check(f"{tool}: the drawing reaches the sides or the top and bottom of a wide frame where it is largest, and never leaves it",
                      all(found_list) and max(max(value["across"], value["down"]) for value in found_list) >= WANTED_FILL_SHARE
                      and all(value["isInside"] for value in found_list), str(found_list))


def test_a_camera_never_leaves_a_card_cut_by_the_frame_defect():
    # Defect: the camera of board_mock and breakdown came so close to one card that its neighbours stood cut by the frame's edge, words and all.
    # Fix: the view goes out as far as it needs to show each card on the picture whole, or not at all.
    for tool, card_selector in CARDS_BY_TOOL.items():
        entry = next(entry for entry in template_catalogue_service.load_template_catalogue() if entry["name"] == tool)
        event_list = []
        for event in entry["example"]["events"]:
            event_fields = {key: value for key, value in event.items() if key != "animation"}
            event_list.append((min(event["animation"], len(page_probe.ANIMATION_LIST)), event_fields))
        second_list = [animation["end"] - 0.1 for animation in page_probe.ANIMATION_LIST]
        script = CUT_CARD_SCRIPT.replace("SECONDS", json.dumps(second_list)).replace("CARDS", card_selector)
        cut_list = page_probe.probe([page_probe.make_case(tool, entry["example"]["data"], event_list, script)])[0]
        harness.check(f"{tool}: no card is cut by the frame's edge", cut_list == [], str(cut_list))


def test_the_words_of_every_tool_are_large_enough_to_read_in_both_frames_defect():
    # Defect: in 33 of the tools the smallest words of a wide frame were 18 to 27 px high, and in 11 those of a tall frame 19 to 33 px, too small on
    # a phone. Fix: each tool's small words are drawn larger.
    case_list, name_list = [], []
    for item in new_scenes._make_new_scenes():
        resolution = tuple(item["resolution"])
        preview = scene_preview_service.build_scene_preview(scene=item["scene"], resolution=resolution, style_name=new_scenes.STYLE_NAME,
                                                            project_dir=None)
        if preview["timeline"] is None:                        # a refused example is the drawing test's finding
            continue
        timing = preview["timing"]
        timeline, _ = scene_preview_service.compile_scene_timeline(scene=item["scene"], timing=timing, resolution=resolution,
                                                                   style_name=new_scenes.STYLE_NAME, fps=15)
        second_list = [round(animation["end"] - 0.05, 3) for animation in timing["animations"]]
        script = SIZE_SCRIPT.replace("SECONDS", json.dumps(second_list)).replace("SIDE_BAND", str(SIDE_BAND_PX))
        case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"], "seek": 0,
                          "expression": f"async () => {{{script}}}"})
        name_list.append((item["tool"], new_scenes.FRAME_NAMES[resolution]))
    for (tool, frame_name), result in zip(name_list, page_probe.probe_results(case_list)):
        value = result.get("value", {"sizeList": [], "sideList": []})
        small_list = [entry for entry in value["sizeList"] if entry[1] < SMALLEST_TEXT_PX[frame_name] - PX_TOLERANCE]
        harness.check(f"{tool} {frame_name}: every word is at least {SMALLEST_TEXT_PX[frame_name]} px high", "value" in result and not small_list,
                      str(small_list[:12]) if "value" in result else str(result.get("error"))[:300])
        if frame_name == "tall":
            harness.check(f"{tool} tall: no word stands where a phone cuts the sides", not value["sideList"], str(value["sideList"][:6]))
