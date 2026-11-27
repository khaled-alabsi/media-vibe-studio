"""The graph kit (flowchart, graph_walk, state_machine) in a wide frame: a graph that is a long thin strip is drawn as
large as the frame's width lets it: the space between its layers narrows before the graph is shrunk."""

import json
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from validators import scene_validator

WIDE = (1920, 1080)
ANIMATIONS = [{"index": 1, "start": 0.0, "end": 3.0}]

# a five-step cycle told left to right with two arrow labels: ELK lays it out 2151 px wide and 160 px high
WATER_CYCLE = {"direction": "right",
               "nodes": [{"id": "verdunsten", "label": "Verdunstung", "shape": "start", "style": "warning"},
                         {"id": "wolken", "label": "Wolken bilden sich", "shape": "step", "style": "secondary"},
                         {"id": "regen", "label": "Es regnet", "shape": "step", "style": "primary"},
                         {"id": "fluss", "label": "Fluss und Grundwasser", "shape": "step", "style": "success"},
                         {"id": "meer", "label": "Das Meer", "shape": "end", "style": "muted"}],
               "edges": [{"from": "verdunsten", "to": "wolken"},
                         {"from": "wolken", "to": "regen", "label": "kühlt ab"},
                         {"from": "regen", "to": "fluss"},
                         {"from": "fluss", "to": "meer"},
                         {"from": "meer", "to": "verdunsten", "label": "Sonne"}]}
# two boxes: it fits at the kit's own size, the reference for "full size"
TWO_STEPS = {"direction": "right",
             "nodes": [{"id": "a", "label": "Start", "shape": "start"}, {"id": "b", "label": "Ende", "shape": "end"}],
             "edges": [{"from": "a", "to": "b"}]}


def _render(data: dict) -> Path:
    """Compile and render a flowchart scene of `data` in the wide frame through the program's own steps."""

    targets = [node["id"] for node in data["nodes"]] + [f"{edge['from']}->{edge['to']}" for edge in data["edges"]]
    spec = {"template": "flowchart", "header": "Der Weg des Wassers", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": targets}]}]}
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-flow", "duration": 3.6, "animations": ANIMATIONS}, WIDE, 15)
    harness.check("the flowchart scene compiles", report.ok, [finding.as_dict() for finding in report.findings])
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the flowchart scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def _read_node_lines(scene_dir: Path) -> dict[str, float]:
    """Give me each box's label line height as drawn at the end of the scene, by node id."""

    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    texts = {text["id"]: text for text in layout["snapshots"][-1]["texts"]}

    return {text_id.removeprefix("node:"): text["lineHeightPx"] for text_id, text in texts.items()
            if text_id.startswith("node:")}


def test_a_long_thin_flowchart_is_drawn_at_full_size_in_a_wide_frame_defect():
    # Defect: a flowchart of five steps told left to right, with two labelled arrows, was laid out 2151 px wide and
    # then shrunk to the frame's 1722 px width: its words were 80% of the size of a small flowchart's. Fix: when a wide
    # frame would shrink a graph, the kit lays it out again with less space between the layers (90, then 65, then 40
    # px) and draws the first that fits, or the narrowest; the words come out at 91%.
    reference = _read_node_lines(_render(TWO_STEPS))
    full_size = min(reference.values())
    scene_dir = _render(WATER_CYCLE)
    lines = _read_node_lines(scene_dir)
    harness.check("every box of the water cycle is drawn", len(lines) == 5, str(lines))
    harness.check("the water cycle's words are at least 88% of the size of a small flowchart's",
                  min(lines.values()) >= full_size * 0.88, f"{min(lines.values()):.1f} px lines against {full_size:.1f}")
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("no text is too small, cut or on another", report.ok, report.render_summary())
