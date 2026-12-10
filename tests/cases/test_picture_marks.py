"""A page marks each thing it draws with the place of that thing in the scene's data (`data-field`), so a click in the
studio's live view picks it, to be typed over, moved or removed. Each case draws the tool's own example with every
action and reads the marks."""

import json
from pathlib import Path

from support import harness
from support.page_probe import WIDE, make_case, probe

TEMPLATES = Path(__file__).resolve().parents[2] / "renderer_web" / "templates"
MARKS_SCRIPT = """
  return [...document.querySelectorAll("[data-field]")].map((element) => element.getAttribute("data-field"));
"""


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
}


def test_each_page_marks_every_thing_it_draws():
    # Defect: these pages marked nothing, so a click on a box or a number picked nothing and it was changed only in the form.
    # Fix: each drawn thing carries its place in the data.
    cases, wanted = [], []
    for tool, list_paths in MARKED.items():
        example = json.loads((TEMPLATES / f"{tool}.contract.json").read_text(encoding="utf-8"))["example"]
        events = [(event["animation"], {key: value for key, value in event.items() if key != "animation"})
                  for event in example["events"] if event["animation"] <= 3]
        cases.append(make_case(tool, example["data"], events, MARKS_SCRIPT, time=8.7, resolution=WIDE))
        wanted.append((tool, wanted_marks(example["data"], list_paths)))
    for (tool, paths), found in zip(wanted, probe(cases)):
        if found is None:
            continue
        missing = [path for path in paths if path not in found]
        harness.check(f"{tool} marks every thing it draws", not missing, f"no mark for {missing}; marked {sorted(set(found))}")
