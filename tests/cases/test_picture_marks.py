"""A page marks each thing it draws with the place of that thing in the scene's data (`data-field`), so a click in the
studio's live view picks it, to be typed over, moved or removed. Each case draws the tool's own example with every
action and reads the marks."""

import json
from pathlib import Path

from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

import config

TEMPLATES = Path(__file__).resolve().parents[2] / "renderer_web" / "templates"
MARKS_SCRIPT = """
  return [...document.querySelectorAll("[data-field]")].map((element) => element.getAttribute("data-field"));
"""
# the marks with the box each word is typed into
WORD_MARKS_SCRIPT = """
  return [...document.querySelectorAll("[data-field]")]
    .flatMap((element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text") || ""]).filter((path) => path !== "");
"""


# every mark, and the marks a click can reach: a sign that has left the picture is hidden
SHOWN_MARKS_SCRIPT = f"""
  const readMarks = () => {{{WORD_MARKS_SCRIPT}}};
  const all = readMarks();
  document.querySelectorAll("[data-field]").forEach((element) => {{
    if (getComputedStyle(element).visibility === "hidden") {{ element.removeAttribute("data-field"); }}
  }});
  return {{all, shown: readMarks()}};
"""


def find_frame(tool: str) -> tuple[int, int]:
    """Give me the frame the tool is drawn in: a tall one for a tool made only for tall videos, else a wide one."""

    return TALL if tool in config.settings.render.tall_only_templates else WIDE


def wanted_marks(data: dict, list_paths: list[str]) -> list[str]:
    """Give me the path of every item of the lists named (`blocks`, `frames.slots`) and every single place named."""

    def walk(value: object, parts: list[str], path: list[str]) -> list[str]:
        if not parts:
            if isinstance(value, list):
                return [".".join([*path, str(index)]) for index in range(len(value))]
            return [".".join(path)]
        if isinstance(value, list):
            return [found for index, item in enumerate(value) for found in walk(item, parts, [*path, str(index)])]
        return walk(value[parts[0]], parts[1:], [*path, parts[0]]) if parts[0] in value else []

    return [found for list_path in list_paths for found in walk(data, list_path.split("."), [])]


# the second a line is read at where it is gone at the scene's end: a photo's pass is pulled up about three seconds after it came, and a
# locket's plate closes when the camera goes on along the necklace, and a paper ribbon goes with its page
LINE_MOMENTS = {"tour_photos": 2.0, "jewel_necklace": 2.0, "popup_life": 2.0}
# tool: the lists and the single words its picture shows
MARKED = {
    "agenda": ["stops"],
    "funnel": ["levels"],
    "layer_stack": ["layers"],
    "stat_blocks": ["blocks", "blocks.numbers"],
    "matrix": ["items", "x_axis.low", "x_axis.high", "y_axis.low", "y_axis.high"],
    "memory": ["frames.slots", "objects"],
    "split_title": ["part", "title", "line"],
    "chapter": ["label", "title", "subtitle"],
    "kinetic_text": ["phrases"],
    "duel_rows": ["rows", "left.name", "right.name"],
    "face_off": ["sides", "banner", "stake"],
    "text_card": ["claim", "fact"],
    "conveyor": ["stations", "item_count", "item_every", "done_label"],
    "cycle": ["stages", "centre"],
    "results_table": ["rows", "note"],    # not its columns, as one removed or added would leave every row's cells behind
    "gauge": ["caption"],
    "versus": ["sides", "stake"],
    "lineup": ["sides"],
    "board_path": ["stops", "pieces"],
    "unit_chart": ["items", "caption"],
    "clock": ["caption"],
    "atom": ["symbol", "name"],
    "git_history": ["commits"],
    "graph_walk": ["nodes"],
    "motion": ["objects"],
    "physics": ["bodies"],
    "bits": ["bits", "label"],
    "globe": ["places", "arcs"],
    "isometric": ["tiles"],
    "scene_3d": ["people"],
    "film_reel": ["frames"],
    "screen_recording": ["marks"],
    "pc_build": ["blocks", "model.title"],
    "laptop_xray": ["blocks", "model.title"],
    "record_crate": ["records"],
    "gold_disc_wall": ["records"],
    "sketch_strip": ["sketches"],
    "set_take": ["rows", "src"],
    "stage_bar": ["kicker", "song", "name", "src"],
    "memorial_fade": ["name", "born", "died", "place", "src"],
    "memorial_photo": ["name", "born", "died", "place", "src"],
    "clipping_photo": ["paper", "year", "quote", "src"],
    "transcript_quote": ["words", "src"],
}

# tool: what the picture shows at the end of its example, of a tool that shows one item at a time
MARKED_AT_THE_END = {
    "stage_bar": ["shots.1"],
    "tour_photos": ["stops.1", "stops.1.year", "stops.1.place"],
    "year_ruler": ["frames.2", "frames.2.year", "frames.2.caption"],
    "role_run": ["frames.2", "frames.2.src"],
    "comic_roles": ["frames.3"],
    "comic_photo": ["photos.1", "photos.1.caption"],
    "comic_page": ["frames.0", "frames.0.year", "frames.3", "frames.3.year"],
    "comic_quote": ["src", "text"],
    "comic_farewell": ["photos.0", "name", "born", "died", "place"],
    "jewel_roles": ["frames.3"],
    "jewel_photo": ["photos.1", "photos.1.caption"],
    "jewel_necklace": ["frames.0", "frames.0.year", "frames.2", "frames.2.year"],
    "jewel_quote": ["src", "text"],
    "jewel_farewell": ["photos.0", "name", "born", "died", "place"],
    "popup_roles": ["frames.2"],
    "popup_photo": ["photos.1", "photos.1.caption"],
    "popup_life": ["frames.0", "frames.0.year", "frames.2", "frames.2.year"],
    "popup_quote": ["src", "text"],
    "popup_farewell": ["photos.0", "name", "born", "died", "place"],
    "train_roles": ["frames.3"],
    "train_photo": ["photos.1", "photos.1.caption"],
    "train_life": ["frames.2", "frames.2.year", "frames.2.caption"],
    "train_quote": ["src", "text"],
    "train_farewell": ["photos.0", "name", "born", "died", "place"],
    "poster_print": ["src", "song", "name"],
    "poster_fold": ["photos.2"],
    "poster_tear": ["photos.2"],
    "poster_column": ["photos.2"],
    "poster_wall": ["posters.0", "posters.0.title", "posters.0.year", "posters.0.foot", "posters.1", "posters.1.title", "posters.2", "posters.3"],
    "poster_quote": ["src", "words", "who"],
    "thread_quote": ["src", "words"],
    "book_quote": ["src", "words"],
    "book_pages": ["pages.2", "pages.2.text"],
    "card_quote": ["src", "words"],
    "card_table": ["cards"],
    "boardgame_quote": ["src", "words"],
    "boardgame_trip": ["figure"],
    "medal_quote": ["src", "words"],
    "medal_case": ["medals"],
    "chalk_drawing": ["drawings.0", "words.0"],
    "stage_3d": ["objects", "parts.0"],
    "hands_quote": ["src", "words"],
    "hands_wall": ["photos"],
    "workshop_quote": ["src", "words"],
    "workshop_motorcycle": ["motorcycle"],
    "verse_quote": ["src", "words"],
    "verse_desk": ["lines"],
    "verse_book": ["lines"],
    "wardrobe_quote": ["src", "words"],
    "wardrobe_rail": ["clothes"],
    "musicbox_quote": ["src", "words"],
    "musicbox_works": [],
    "musicbox_rolls": ["left", "right"],
    "dust_steps": [],
    "letter_desk": ["lines"],
    "letter_flight": ["lines"],
    "pub_counter": ["view"],
    "lamp_room": ["view"],
    "mushroom_stone": ["start"],
    "braille_note": ["start"],
    "hidden_globe": ["start"],
    "gramophone_quote": ["src", "words"],
    "gramophone_table": ["things"],
    "thread_cloth": ["photos.2", "photos.2.src", "photos.2.items.0", "photos.2.items.0.text", "photos.2.items.1"],
    "sound_bars": ["photos.2", "photos.2.name"],
    "sound_rings": ["photos.2"],
    "sound_string": ["photos.2"],
    "sound_wave": ["songs.1", "songs.1.title", "songs.1.year"],
    "sound_quote": ["src", "words", "who"],
    "sea_shore": ["photos.1", "photos.1.name"],
    "sea_steps": ["photos.2"],
    "sea_farewell": ["src"],
    "sea_dawn": ["photos.1", "photos.1.place", "photos.1.year"],
    "sea_prints": ["prints.1", "prints.1.title", "prints.1.foot"],
    "sea_sand": ["src", "words", "who"],
    "march_rise": ["src", "song", "name"],
    "march_walk": ["photos.1", "photos.1.year"],
    "march_quote": ["src", "lines.0", "lines.1", "who"],
    "march_farewell": ["src", "name", "died", "signs.0.text"],
    "sheet_secret": ["src", "title", "name", "secrets.0.text"],
    "sheet_quote": ["src", "lines.0", "lines.1", "who"],
    "sheet_farewell": ["src", "name", "died", "song.text", "song.in"],
    "cell_wall": ["src"],                                                     # its words are left behind once the camera is outside; test_cell_templates reads them
    "cell_quote": ["src", "lines.0", "lines.1", "who"],
    "cell_farewell": ["src", "name", "died"],
    "cell_night": ["days"],
    "hall_doors": ["src"],                                                    # the name is left behind once the camera is at the doors; test_hall_templates reads it
    "hall_quote": ["src", "lines.0", "lines.1"],
    "hall_farewell": ["src", "name", "died"],
    "recital_opening": ["src"],                                               # its words are left behind once the camera is over the room; test_recital_templates reads them
    "recital_quote": ["src", "lines.0", "lines.1"],
    "recital_farewell": ["src"],
    "highway_roles": ["frames.3", "frames.3.thing"],
    "highway_photo": ["photos.1", "photos.1.caption"],
    "highway_life": ["frames.2", "frames.2.year", "frames.2.caption"],
    "highway_quote": ["src", "text"],
    "highway_farewell": ["photos.0"],
    "poker_roles": ["frames.3"],
    "poker_photo": ["photos.1", "photos.1.caption"],
    "poker_place": ["src"],
    "poker_bet": ["src", "rival"],
    "poker_quote": ["src", "text"],
    "poker_farewell": ["photos.0"],
}

# tool, the second its example is looked at: what its picture shows then, of a tool that draws on a canvas or works its words out
MARKED_AT = {
    ("spotlight_photo", 5.4): ["src", "spots.0", "spots.0.note"],
    ("brush_photo", 8.7): ["src", "spots.0", "spots.1"],
    ("depth_photo", 8.7): ["src"],
    ("pixel_fx", 5.5): ["effects.1.text", "effects.2.text", "effects.2.detail"],
    ("hosts", 5.4): ["cast.0", "animations.1.events.0", "animations.1.events.0.text"],
    ("transform_plane", 8.7): ["shapes.0", "animations.1.events.0.text", "animations.1.events.0.name",
                               *[f"animations.1.events.0.targets.{place}" for place in range(4)]],
}


# tool, what is clicked, a script that gives the point in the page's own pixels, the mark that must lie there
DRAWING_CLICKS = [
    ("atom", "the middle of the nucleus", 'const ring = document.querySelector("#atom circle").getBoundingClientRect();'
                                          "return {x: ring.left + ring.width / 2, y: ring.top + ring.height / 2};", None),
    ("atom", "the ring of the second shell", 'const ring = [...document.querySelectorAll("circle[data-field=\\"shells.1\\"]")][0].getBoundingClientRect();'
                                              "return {x: ring.left + ring.width / 2, y: ring.top + 3};", "shells.1"),
    ("isometric", "the device over its name", 'const label = document.querySelector("[data-field=\\"tiles.1\\"].tile-label").getBoundingClientRect();'
                                              "return {x: label.left + label.width / 2, y: label.top - 150};", "tiles.1"),
    ("isometric", "the line between two devices", 'const [a, b] = [...document.querySelectorAll(".tile-label")].map((label) => label.getBoundingClientRect());'
                                                  "return {x: (a.left + a.right + b.left + b.right) / 4, y: (a.top + b.top) / 2 - 123};", "links.0"),
    ("scene_3d", "the person under the name", 'const label = document.querySelector(".name-label[data-field=\\"people.0\\"]").getBoundingClientRect();'
                                              "return {x: label.left + label.width / 2, y: label.bottom + 60};", "people.0"),
    ("duel_rows", "an empty place of the left half", "return {x: 60, y: 980};", "left.name"),
    ("duel_rows", "an empty place of the right half", "return {x: 1860, y: 980};", "right.name"),
    ("face_off", "an empty place of the left half", "return {x: 60, y: 980};", "sides.0"),
    ("face_off", "an empty place of the right half", "return {x: 1860, y: 980};", "sides.1"),
]
# tool, a drawn part, the box its double-click opens, and whether its words are made from that box's words
PART_BOXES = [
    ("versus", ".vs-mark", "sides.0.name", True),
    ("versus", ".vs-panel.is-recording", "sides.1.src", False),
    ("lineup", ".ln-mark", "sides.0.name", True),
    ("face_off", ".fo-number", "sides.0.score", False),
    ("face_off", ".fo-score small", "sides.0.score_of", False),
]


def test_each_part_of_a_side_opens_its_own_box_defect():
    # Defect: the big letters of a side opened no box, a recording opened the name, and the score with its total was one part whose
    # typing box covered half of the picture.
    # Fix: each part carries the mark of its own box, and letters made from a name say so.
    cases = []
    for tool, selector, _, _ in PART_BOXES:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        script = (f"const part = document.querySelector({json.dumps(selector)});"
                  'return part ? [part.getAttribute("data-field-text"), part.hasAttribute("data-field-made")] : ["no such part", false];')
        cases.append(make_case(tool, example["data"], [(1, {"action": "show"})], script, time=8.7, resolution=WIDE))
    for (tool, selector, text_field, is_made), found in zip(PART_BOXES, probe(cases)):
        harness.check(f"{tool}: {selector} opens {text_field}", found == [text_field, is_made], str(found))


def test_a_line_added_in_the_bar_is_drawn_with_a_place_of_its_own():
    # `adds_line`: the bar writes "New" into the thing's box and lets the person type over it, so the page draws it and marks it with that box
    cases, name_list, written_list = [], [], []
    for path in sorted(TEMPLATES.glob("*.contract.json")):
        contract = json.loads(path.read_text(encoding="utf-8"))
        example = contract["example"]
        for list_key, list_schema in contract["data_schema"].get("properties", {}).items():
            if "adds_line" not in list_schema or not example["data"].get(list_key):
                continue
            adds_line = list_schema["adds_line"]
            for line in (adds_line if isinstance(adds_line, list) else [adds_line]):
                box, start = line["box"], line.get("start", "New")
                item_list = [{**item, box: start} for item in example["data"][list_key]]
                events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                          for event in example["events"] if event["animation"] <= 3]
                script = (f"return [...document.querySelectorAll('[data-field-text^=\"{list_key}.\"][data-field-text$=\".{box}\"]')]"
                          ".filter((element) => element.getBoundingClientRect().width > 0).map((element) => element.textContent.trim());")
                tool = contract["template"]
                # words an action writes (`writes`) come with that action, as the page adds it; written with a brush they are marked and hold no text
                writer = next((name for name, action in contract["actions"].items() if action.get("writes") == box), None)
                moment = LINE_MOMENTS.get(tool, 8.7)
                if writer:
                    # written in the part of the scene that is looked at
                    events = [*events, (1 if tool in LINE_MOMENTS else 3, {"action": writer, "targets": [item_list[0]["id"]]})]
                    written_list.append(f"{tool}: {line['words']}")
                cases.append(make_case(tool, {**example["data"], list_key: item_list}, events, script, time=moment, resolution=find_frame(tool)))
                name_list.append((f"{tool}: {line['words']}", str(start)))
    for (name, start), found in zip(name_list, probe(cases)):
        if found is None:
            continue
        is_drawn = any(start.lower() in words.lower() for words in found) or (name in written_list and len(found) > 0)
        harness.check(f"{name}: the line is drawn and marked", is_drawn, str(found))


def test_the_drawing_of_a_thing_is_picked_and_not_only_its_words_defect():
    # Defect: a click on an atom's shell, a device, the line between two devices or a person picked nothing; only the name under it did.
    # Fix: the drawing carries the mark of its thing too, on a canvas through a see-through part laid over what is drawn there.
    cases = []
    for tool, _, point, _ in DRAWING_CLICKS:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                  for event in example["events"] if event["animation"] <= 3]
        script = (f"const point = (() => {{{point}}})(); const found = document.elementsFromPoint(point.x, point.y)"
                  '.map((element) => element.closest("[data-field]")).find(Boolean);'
                  'return {point, field: found ? found.getAttribute("data-field") : ""};')
        cases.append(make_case(tool, example["data"], events, script, time=8.7, resolution=WIDE))
    for (tool, thing, _, wanted), found in zip(DRAWING_CLICKS, probe(cases)):
        if found is None:
            continue
        wanted_list = [wanted] if wanted else ["protons", "neutrons"]
        harness.check(f"{tool}: a click on {thing} picks it", found["field"] in wanted_list, str(found))


def test_no_tool_leaves_its_picture_without_marks_defect():
    # Defect: eighteen tools marked nothing, so a click on their picture picked nothing, and nobody noticed when a tool was added so.
    # Fix: a tool's page marks what it draws, on its elements or through the layer over a canvas; the chalkboard has pieces of its own.
    unmarked_list = []
    for contract_path in sorted(TEMPLATES.glob("*.contract.json")):
        # a tool that takes no data has nothing a click could open in the form
        if not json.loads(contract_path.read_text(encoding="utf-8"))["data_schema"].get("properties"):
            continue
        page = (TEMPLATES / contract_path.name.replace(".contract.json", ".html")).read_text(encoding="utf-8")
        # `definePhotoRun`, `defineBeachRun`, `openHighway`, `openPokerScene` and `openWindowsScene` are the whole page of some tools and mark what they draw; the march's signs mark
        # themselves, and `addPageTexts` marks each text it lays over a canvas; `buildPieces` marks each chalk drawing
        if not any(call in page for call in ("kit.markField(", "kit.makeMarkLayer(", "data-piece", "PosterKit.definePhotoRun(", "SeaKit.defineBeachRun(",
                                             "makePhotoSign(", "openHighway(", "openPokerScene(", "openWindowsScene(", "addPageTexts(", "buildPieces(")):
            unmarked_list.append(contract_path.name.split(".")[0])
    harness.check("every tool marks the things on its picture", not unmarked_list, f"these mark nothing: {unmarked_list}")


def test_each_page_marks_every_thing_it_draws():
    # Defect: these pages marked nothing, so a click on a box or a number picked nothing and it was changed only in the form.
    # Fix: each drawn thing carries its place in the data.
    cases, wanted = [], []
    for tool, list_paths in MARKED.items():
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                  for event in example["events"] if event["animation"] <= 3]
        cases.append(make_case(tool, example["data"], events, MARKS_SCRIPT, time=8.7, resolution=find_frame(tool)))
        wanted.append((tool, wanted_marks(example["data"], list_paths)))
    for (tool, paths), found in zip(wanted, probe(cases)):
        if found is None:
            continue
        missing = [path for path in paths if path not in found]
        harness.check(f"{tool} marks every thing it draws", not missing, f"no mark for {missing}; marked {sorted(set(found))}")


def test_a_page_that_shows_one_item_at_a_time_marks_the_one_on_screen():
    # Defect: a click on the photo or the year of these pages picked nothing, since the same canvas and words serve every item in turn.
    # Fix: the page gives them the mark of the item on screen, with the box each word is typed into.
    cases = []
    for tool in MARKED_AT_THE_END:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]]
        cases.append(make_case(tool, example["data"], events, SHOWN_MARKS_SCRIPT, time=8.7, resolution=find_frame(tool)))
    for (tool, paths), marks in zip(MARKED_AT_THE_END.items(), probe(cases)):
        if marks is None:
            continue
        found, shown = marks["all"], marks["shown"]
        missing = [path for path in paths if path not in found]
        harness.check(f"{tool} marks what is on screen", not missing, f"no mark for {missing}; marked {sorted(set(found))}")
        first_item = paths[0].rsplit(".", 1)[0] + ".0"
        if first_item not in paths:                                # a page that ends on all its items marks the first one too
            harness.check(f"{tool} no longer marks its first item", first_item not in shown, f"marked {sorted(set(shown))}")


# tool: an action that writes words of its own on the picture
WORD_ACTIONS = {
    "hardware_stack": {"action": "callout", "targets": ["gpu"], "text": "This card is full"},
    "pc_build": {"action": "mark", "targets": ["ram"], "text": "Experts here"},
    "film_reel": {"action": "quote", "targets": [], "text": "I never gave up"},
}
WORDS_HIT_SCRIPT = """
  const words = document.querySelector('[data-field-text$=".text"][data-field^="animations."]');
  if (!words) { return "no mark"; }
  const box = words.getBoundingClientRect();
  const hit = document.elementsFromPoint(box.left + box.width / 2, box.bottom - Math.min(20, box.height / 2)).map((element) => element.closest("[data-field]")).find(Boolean);
  return hit ? hit.getAttribute("data-field-text") : "nothing is hit";
"""


def test_the_words_an_action_writes_are_hit_where_they_stand_defect():
    # Defect: a note with a line, a tag and a quote had no box behind them, and a click on a note fell through to the stage, so a double-click
    # on it broke the page. Fix: the words carry the place of their action's text and take the click themselves.
    cases = []
    for tool, action in WORD_ACTIONS.items():
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        shown = {**action, "targets": action["targets"] or [example["data"]["frames"][0]["id"]]}
        first = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                 for event in example["events"] if event["animation"] <= (1 if tool == "film_reel" else 2)]
        cases.append(make_case(tool, example["data"], [*first, (3 if tool != "film_reel" else 1, shown)], WORDS_HIT_SCRIPT,
                               time=8.7 if tool != "film_reel" else 2.8, resolution=WIDE))
    for tool, found in zip(WORD_ACTIONS, probe(cases)):
        if found is None:
            continue
        harness.check(f"{tool}: the action's words are picked where they stand", str(found).startswith("animations.") and str(found).endswith(".text"), str(found))


def test_a_thing_drawn_on_a_canvas_is_marked_while_it_is_shown():
    # Defect: a light, a brush ring, an effect, a host or a number of a matrix picked nothing: a canvas has no element for them.
    # Fix: a see-through box lies over each such thing while it is drawn, and the matrix's numbers name the action they are typed in.
    cases = []
    for tool, second in MARKED_AT:
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"}) for event in example["events"]
                  if event["animation"] <= 3]
        cases.append(make_case(tool, example["data"], events, WORD_MARKS_SCRIPT, time=second, resolution=WIDE))
    for ((tool, second), paths), found in zip(MARKED_AT.items(), probe(cases)):
        if found is None:
            continue
        missing = [path for path in paths if path not in found]
        harness.check(f"{tool} marks what it draws at {second} s", not missing, f"no mark for {missing}; marked {sorted(set(found))}")
