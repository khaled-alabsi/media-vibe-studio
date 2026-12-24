"""A new scene draws: every tool's example, made into a scene by the Studio's own page code, with no words yet, passes the program's checks
and shows something at the end of each of its animations, in a wide and in a tall frame. The pages open in a browser: run with
`--integration`. `D2V_NEW_SCENE_TOOLS=pie,tree` draws only these tools."""

import json
import os
import subprocess
import sys

from support import harness
from support import page_probe

import config

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "studio" / "server"))
import scene_preview_service  # noqa: E402  the Studio's own maker of a scene's timeline
import template_catalogue_service  # noqa: E402  the tools as the Studio lists them

STYLE_NAME = "dark"
SEEN_STEP_SECONDS = 0.25                                       # a new thing not seen at an animation's end is looked for this often: a wipe is on for about 2 seconds
FRAME_NAMES = {page_probe.WIDE: "wide", page_probe.TALL: "tall"}

# At the second the Studio shows each animation at (its end, or the one the page names): how many things a person sees. A thing is a text, a picture, a line or a filled box that is on the frame
# and not faded out, the page's own backdrop (as large as the frame, first on the stage) left out.
SEEN_SCRIPT = """
  const secondList = SECONDS;
  const isSeen = (element) => {
    let opacity = 1;
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === "none" || style.visibility === "hidden") { return false; }
      opacity *= Number.parseFloat(style.opacity || "1");
    }
    const box = element.getBoundingClientRect();
    return opacity > 0.2 && box.width + box.height > 4 && box.right > 0 && box.bottom > 0 && box.left < innerWidth && box.top < innerHeight;
  };
  const isDrawing = (element) => {
    const style = getComputedStyle(element);
    const isText = [...element.childNodes].some((node) => node.nodeType === 3 && node.textContent.trim() !== "");
    const isShape = ["IMG", "CANVAS", "VIDEO", "path", "line", "circle", "rect", "polygon", "ellipse", "image", "polyline"].includes(element.tagName);
    return isText || isShape || style.backgroundImage !== "none" || style.borderTopWidth !== "0px";
  };
  const countList = [];
  for (const [index, second] of secondList.entries()) {
    await window.D2V.seek(window.D2V.findAnimationMoment(index + 1, second));      // the second the Studio shows, which the page may name before the end
    countList.push([...document.querySelectorAll("#stage *")].filter((element) => isDrawing(element) && isSeen(element)).length);
  }
  return countList;
"""


# The changes of a content that keep what the new kind can show, as the form makes them.
KIND_CHANGES = [
    {"tool": "clock", "set": {"mode": "clock"}},
    {"tool": "clock", "set": {"mode": "stopwatch"}},
    {"tool": "gauge", "set": {"kind": "bars"}},
    {"tool": "transform_plane", "set": {"dimension": "3d"}},
    {"tool": "data_structure", "set": {"kind": "stack"}},
    {"tool": "request_response", "group": ["parties", "messages"]},
    {"tool": "game_cabinet", "remove": ["phone"]},
    {"tool": "hosts", "set": {"cast": ["milo"]}},
]


# Is the thing at the path FIELD (or a part of it) seen at one of the MOMENTS of the scene? 1 yes, 0 no, -1 when the page marks no thing of that
# list. The moments are the ends of the animations first, then steps inside them: a wipe is over, and a sketch has run past, at the end.
SEEN_FIELD_SCRIPT = SEEN_SCRIPT.replace("  return countList;\n", """
  const field = FIELD;
  const listPath = field.slice(0, field.lastIndexOf("."));
  const marksOf = (path) => [...document.querySelectorAll("#stage [data-field]")]
    .filter((element) => element.getAttribute("data-field") === path || element.getAttribute("data-field").startsWith(`${path}.`));
  if (marksOf(listPath).length === 0) { return {countList, seen: -1}; }
  for (const second of MOMENTS) {
    await window.D2V.seek(second);
    if (marksOf(field).some((element) => isSeen(element) || [...element.querySelectorAll("*")].some(isSeen))) { return {countList, seen: 1}; }
  }
  return {countList, seen: 0};
""")


# Looks an example's own photo cannot take, by tool, by the look it came from and by the frame's width; the page says which photo would do. The
# reel's upright photos are too small to fill a wide frame, and marks far apart on a photo do not fit one brushed view.
WIDE_WIDTH, TALL_WIDTH = page_probe.WIDE[0], page_probe.TALL[0]
PHOTO_LIMITS = {
    ("role_run", "from film_reel", WIDE_WIDTH), ("tour_photos", "from film_reel", WIDE_WIDTH), ("year_ruler", "from film_reel", WIDE_WIDTH),
    ("brush_photo", "from face_tour", WIDE_WIDTH), ("brush_photo", "from face_tour", TALL_WIDTH), ("brush_photo", "from spotlight_photo", TALL_WIDTH),
}


def _make_new_scenes(change_list: list[dict] | None = None,
                     is_adding: bool = False,
                     is_removing: bool = False,
                     is_looks: bool = False) -> list[dict]:
    """Give me each tool's new scene in each frame, as the Studio's page makes it, or one scene for each change of `change_list`, or one for
    each Add of each list (`is_adding`), or one for each thing taken away (`is_removing`), or one for each two tools of one family, drawn as the second (`is_looks`)."""

    wanted = [name for name in os.environ.get("D2V_NEW_SCENE_TOOLS", "").split(",") if name]
    entry_list = [entry for entry in template_catalogue_service.load_template_catalogue() if not wanted or entry["name"] in wanted]
    run = subprocess.run(["node", str(config.PLAYBOOK_ROOT / "tests" / "support" / "new_scenes.mjs")],
                         input=json.dumps({"entryList": entry_list, "resolutionList": list(FRAME_NAMES), "changeList": change_list,
                                           "isAdding": is_adding, "isRemoving": is_removing, "isLooks": is_looks}),
                         capture_output=True, text=True, timeout=60, check=False)
    harness.check("the Studio's page code makes the new scenes", run.returncode == 0, run.stderr[-600:])

    return json.loads(run.stdout) if run.returncode == 0 else []


def _check_scenes_draw(item_list: list[dict]) -> None:
    """Check that each scene passes the program's checks, that its page draws it and that each of its animations shows something."""

    case_list, name_list = [], []
    for item in item_list:
        resolution = tuple(item["resolution"])
        kind = next((item["scene"]["data"][key] for key in ("mode", "kind", "dimension") if key in item["scene"]["data"]), "")
        name = f"{item['tool']} {item.get('name', kind)} {FRAME_NAMES[resolution]}"
        preview = scene_preview_service.build_scene_preview(scene=item["scene"], resolution=resolution, style_name=STYLE_NAME,
                                                            project_dir=None)
        harness.check(f"{name}: the checks take the new scene", preview["timeline"] is not None, str(preview["findings"])[:500])
        if preview["timeline"] is None:
            continue
        timing = preview["timing"]
        timeline, _ = scene_preview_service.compile_scene_timeline(scene=item["scene"], timing=timing, resolution=resolution,
                                                                   style_name=STYLE_NAME, fps=15, is_live_view=True)
        second_list = [round(animation["end"] - 0.05, 3) for animation in timing["animations"]]
        step_list = [round(step * SEEN_STEP_SECONDS, 3) for step in range(1, int(second_list[-1] / SEEN_STEP_SECONDS) + 1)]
        script = (SEEN_FIELD_SCRIPT.replace("FIELD", json.dumps(item["field"])).replace("MOMENTS", json.dumps(second_list + step_list))
                  if "field" in item and not item["isUnseen"] else SEEN_SCRIPT).replace("SECONDS", json.dumps(second_list))
        case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"], "seek": 0,
                          "expression": f"async () => {{{script}}}"})
        name_list.append(name)
    for name, result in zip(name_list, page_probe.probe_results(case_list)):
        harness.check(f"{name}: the page draws the new scene", "value" in result, str(result.get("error"))[:500])
        value = result.get("value", [])
        count_list = value["countList"] if isinstance(value, dict) else value
        empty_list = [number for number, count in enumerate(count_list, start=1) if count == 0]
        harness.check(f"{name}: every animation shows something", not empty_list, f"nothing seen where the Studio shows animation {empty_list}")
        if isinstance(value, dict):
            harness.check(f"{name}: the new thing is seen", value["seen"] != 0, "it is on the picture at no moment of the scene")


def test_every_new_scene_draws_in_each_animation_in_both_frames_defect():
    # Defect: eight tools' examples were refused, or dark, in a scene just added: for photos of the other frame's shape, or for steps longer than an
    # animation with no words. Fix: each example is made for both frames and for animations with no words.
    # Defect: the film archive was an empty picture when it was added, and no check saw it. Fix: the picture is read at the second the Studio shows.
    _check_scenes_draw(_make_new_scenes())


SEEN_WITHOUT_ACTION = {("video_shelf", "boxes")}       # a box with no turn stands on the shelf, and the bar says "No turn yet"


def test_no_example_lists_a_thing_that_its_scene_never_shows_defect():
    # Defect: the map's example listed Germany among the countries to colour, and no animation coloured it. Fix: its first animation does.
    unseen_list = []
    for entry in template_catalogue_service.load_template_catalogue():
        named_set = {str(target) for event in entry["example"]["events"] for target in event.get("targets") or []}
        used_set = {event["action"] for event in entry["example"]["events"] if not event.get("targets")}
        for list_key, schema in entry["dataSchema"].get("properties", {}).items():
            id_path = next((path for path in entry["ids"].values() if isinstance(path, str) and path.startswith(f"{list_key}[].")), None)
            if not schema.get("comes_with") or id_path is None or (entry["name"], list_key) in SEEN_WITHOUT_ACTION:
                continue
            action_list = [action.strip() for action in schema["comes_with"].replace(";", ",").split(",")]
            if used_set.intersection(action_list):      # an action that names nothing shows them all
                continue
            unseen_list += [f"{entry['name']}: {item[id_path.split('.')[-1]]}" for item in entry["example"]["data"].get(list_key, [])
                            if isinstance(item, dict) and not item.get("hangs")       # a poster that hangs on the wall from the start
                            and str(item.get(id_path.split(".")[-1])) not in named_set]
    harness.check("each thing an example lists is shown by one of its animations", unseen_list == [], str(unseen_list))


def test_a_scene_whose_kind_changed_or_lost_a_part_still_draws_defect():
    # Defect: a countdown made a clock, a dial made bars, a plane made space, a client and server made several parties, and a cabinet without its
    # phone were refused until boxes were filled in by hand. Fix: the change carries the values and the actions into the new kind.
    _check_scenes_draw(_make_new_scenes(change_list=KIND_CHANGES))


def test_two_phrases_of_one_animation_never_lie_on_each_other_defect():
    # Defect: with two phrases in one animation that has no words yet, the first was told to leave before it had come and lay under every later one.
    # Fix: they share the animation's time, one after the other.
    data = {"phrases": [{"id": "a", "text": "We bake at night"}, {"id": "b", "text": "Bread at six"}, {"id": "c", "text": "Open at seven"}]}
    scene = {"id": "scene-1", "title": "Words", "template": "kinetic_text", "data": data,
             "animations": [{"words": "", "mood": "calm", "events": [{"action": "say", "targets": [name]} for name in names]} for names in (["a"], ["b", "c"])]}
    preview = scene_preview_service.build_scene_preview(scene=scene, resolution=page_probe.WIDE, style_name=STYLE_NAME, project_dir=None)
    timeline, _ = scene_preview_service.compile_scene_timeline(scene=scene, timing=preview["timing"], resolution=page_probe.WIDE,
                                                               style_name=STYLE_NAME, fps=15)
    end_list = [round(animation["end"] - 0.05, 3) for animation in preview["timing"]["animations"]]
    script = ("const shownList = []; for (const second of " + json.dumps(end_list) + ") { await window.D2V.seek(second);"
              " shownList.push(['phrases.0', 'phrases.1', 'phrases.2'].filter((field) =>"
              " Number(getComputedStyle(document.querySelector(`[data-field=\"${field}\"]`)).opacity) > 0.02)); } return shownList;")
    result = page_probe.probe_results([{"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"], "seek": 0,
                                        "expression": f"async () => {{{script}}}"}])[0]
    harness.check("one phrase is on the picture at the end of each animation, the last one said",
                  result.get("value") == [["phrases.0"], ["phrases.2"]], str(result)[:300])


def test_every_add_makes_a_thing_that_draws_and_is_seen_defect():
    # Defect: "+ Add" in the form and "Add" in the bar made two different things, and many of either stopped the scene or never came on the
    # picture. Fix: both make the same thing, which draws as it is and has an action that shows it.
    _check_scenes_draw(_make_new_scenes(is_adding=True))


def test_a_scene_still_draws_after_each_thing_is_taken_away_defect():
    # Defect: the bin on a stop of an agenda, or on a piece or a stop of the board path, left an action that named what was gone, so the scene
    # was not drawn. Fix: that action goes with it, and the actions that count the list's things by number follow.
    _check_scenes_draw(_make_new_scenes(is_removing=True))


def test_each_look_of_a_family_draws_what_another_look_held():
    # Feature: a click in "Drawn as" draws the scene with another tool of its family and keeps its content.
    scene_list = [item for item in _make_new_scenes(is_looks=True) if (item["tool"], item["name"], item["resolution"][0]) not in PHOTO_LIMITS]
    _check_scenes_draw(scene_list)
