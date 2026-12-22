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
    "conveyor": ["stations", "done_label"],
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
    "globe": ["places"],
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
}

# tool, the second its example is looked at: what its picture shows then, of a tool that draws on a canvas or works its words out
MARKED_AT = {
    ("spotlight_photo", 5.4): ["src", "spots.0", "spots.0.note"],
    ("brush_photo", 8.7): ["src", "spots.0", "spots.0.note", "spots.1"],
    ("depth_photo", 8.7): ["src", "cutout", "cutout.src"],
    ("pixel_fx", 5.5): ["effects.1.text", "effects.2.text", "effects.2.detail"],
    ("hosts", 5.4): ["cast.0", "animations.1.events.0", "animations.1.events.0.text"],
    ("transform_plane", 8.7): ["shapes.0", "animations.1.events.0.text", "animations.1.events.0.name",
                               *[f"animations.1.events.0.targets.{place}" for place in range(4)]],
}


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
        cases.append(make_case(tool, example["data"], events, WORD_MARKS_SCRIPT, time=8.7, resolution=find_frame(tool)))
    for (tool, paths), found in zip(MARKED_AT_THE_END.items(), probe(cases)):
        if found is None:
            continue
        missing = [path for path in paths if path not in found]
        harness.check(f"{tool} marks what is on screen", not missing, f"no mark for {missing}; marked {sorted(set(found))}")
        first_item = paths[0].rsplit(".", 1)[0] + ".0"
        harness.check(f"{tool} no longer marks its first item", first_item not in found, f"marked {sorted(set(found))}")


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
