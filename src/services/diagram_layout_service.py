"""Lay a diagram graph out with Graphviz and give every node, group and edge its place in the renderer's units."""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

from models.visual_errors import DiagramLayoutError
from models.diagram_graph import DiagramGraphSpec

POINTS_PER_INCH = 72.0                                        # Graphviz positions are points; sizes are inches
CHARS_PER_UNIT = 5.36                                         # Inter at the label size: measured 5.36 chars per unit
LINE_HEIGHT = 0.475                                           # Inter at the label size: measured 0.475 units per line
NODE_PADDING_X = 1.0                                          # room left and right of a label; 0.7 let labels touch
NODE_PADDING_Y = 0.5                                          # room above and below a label inside its box
CIRCLE_PADDING = 0.45                                         # added to a circle's text diagonal
MIN_CIRCLE_SIDE = 1.3                                         # a circle is never smaller across than this
DIAMOND_PADDING = 0.5                                        # added to a diamond's doubled text width and height
MIN_NODE_WIDTH = 1.9                                         # a box is never narrower than this
ICON_ROW_HEIGHT = 1.0                                         # a node with an icon is this much taller: the icon sits above
                                                              # its label (renderer: ICON_SIZE 0.85 plus a 0.15 gap)
MAX_SCALE_UP = 1.3                                            # a small diagram grows up to 1.3x to use the frame
MIN_LABEL_ROOM_SCALE_SHARE = 0.75                             # a redo for label room may shrink the diagram this far
LABEL_ROOM_PASSES = 4                                        # layouts tried until the labels' room survives the scale
EDGE_LABEL_POINTS = 21                                       # Helvetica at 21 pt is as wide per char as the edge label
CONTENT_WIDTH = 13.2                                          # theme: content runs from x -6.6 to 6.6
CONTENT_HEIGHT = 5.9                                          # theme: content runs from y 2.95 to -3.15, less a margin
FRAME_HEIGHT_UNITS = 8.0                                      # theme: the frame is 8 units high at any size
FRAME_SIDE_MARGINS = 1.02                                     # theme: both side margins, so a 14.22 wide frame has 13.2
TALL_FRAME_RATIO = 1.3                                        # a frame narrower than 1.3 : 1 is tall: its diagrams run down
CONTENT_CENTER_Y = -0.1                                      # theme: the content area's centre line
DOT_TIMEOUT_S = 30                                            # a laid-out diagram of this size takes well under a second
RANK_GAP = 0.8                                                # inches between two rows (ranks) of boxes
TALL_AREA_HEIGHT_PX = 1250                                    # a tall scene's drawing rows run from 400 to 1650
TALL_SIDE_MARGIN_PX = 70                                      # theme: a tall frame's margin at each side
TALL_FILL_SHARE = 0.9                                         # a tall diagram is spread down to this share of its area
MAX_RANK_GAP = 5.5                                            # the rows of a tall diagram are never spread further apart
RANK_SPREAD_PASSES = 3                                      # layouts tried until the spread diagram is tall enough


def _compute_node_size(lines: list[str],
                       shape: str,
                       has_icon: bool) -> tuple[float, float]:
    width = max(MIN_NODE_WIDTH, max(len(line) for line in lines) / CHARS_PER_UNIT + NODE_PADDING_X)
    height = LINE_HEIGHT * len(lines) + NODE_PADDING_Y + (ICON_ROW_HEIGHT if has_icon else 0.0)
    if shape == "circle":
        # a circle reaches the text's corners when its diameter is the text's diagonal; the padded box's widest
        # side made a one-word circle about three boxes tall
        text_width = max(len(line) for line in lines) / CHARS_PER_UNIT
        text_height = LINE_HEIGHT * len(lines) + (ICON_ROW_HEIGHT if has_icon else 0.0)
        side = max(MIN_CIRCLE_SIDE, math.hypot(text_width, text_height) + CIRCLE_PADDING)
        return side, side
    if shape == "diamond":
        # a text box w x h fits inside a diamond W x H only while w/W + h/H stays under 1: twice the text's width and
        # height reach exactly 1, and the padding keeps the corners inside. 1.4x and 1.6x the padded box let a
        # two-line label or one under an icon cross the outline.
        text_width = max(len(line) for line in lines) / CHARS_PER_UNIT
        text_height = LINE_HEIGHT * len(lines) + (ICON_ROW_HEIGHT if has_icon else 0.0)
        return max(MIN_NODE_WIDTH, 2 * text_width + DIAMOND_PADDING), 2 * text_height + DIAMOND_PADDING

    return width, height


def _escape_dot_text(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _write_members(graph: DiagramGraphSpec,
                   group_id: str | None,
                   indent: str,
                   lines: list[str]) -> None:
    """Write the clusters and nodes that sit directly in `group_id` (the top level when None), clusters first."""

    for child in (group for group in graph.groups.values() if group.parent_id == group_id):
        lines.append(f"{indent}subgraph {_escape_dot_text('cluster_' + child.group_id)} {{ label={_escape_dot_text(child.label)}; margin=18;")
        _write_members(graph, child.group_id, indent + "  ", lines)
        lines.append(f"{indent}}}")
    members = [node for node in graph.nodes.values() if node.group_id == group_id]
    if group_id is not None and graph.direction in ("LR", "RL"):
        # measured on Graphviz 12.2: in a left-to-right layout a cluster stacks its nodes in reverse declaration order
        # (top-level nodes keep it), so Partition 2 sat above Partition 0 until the cluster was written reversed
        members.reverse()
    for node in members:
        width, height = _compute_node_size(node.lines, node.shape, bool(node.icon))
        lines.append(f"{indent}{_escape_dot_text(node.node_id)} [width={width:.2f}, height={height:.2f}];")


def build_dot_source(graph: DiagramGraphSpec,
                     label_points: float = EDGE_LABEL_POINTS,
                     rank_gap: float = RANK_GAP,
                     hidden_edge_list: list[tuple[str, str]] | None = None) -> str:
    """Give me the Graphviz source of a graph, with every node at the size its label needs, every edge label given
    `label_points` of room, `rank_gap` inches between two rows of boxes, and each of `hidden_edge_list` as an arrow
    that is laid out but never drawn."""

    lines = ["digraph G {",
             f"  graph [rankdir={graph.direction}, nodesep=0.45, ranksep={rank_gap:.2f}, splines=spline, "
             f"fontname=Helvetica, fontsize={label_points:.1f}];",
             f"  node [shape=box, fixedsize=true, label=\"\"]; edge [fontname=Helvetica, fontsize={label_points:.1f}];"]
    _write_members(graph, None, "  ", lines)
    for edge in graph.edges:
        label = f" [label={_escape_dot_text(edge.label)}]" if edge.label else ""
        lines.append(f"  {_escape_dot_text(edge.source)} -> {_escape_dot_text(edge.target)}{label};")
    for source, target in hidden_edge_list or []:
        lines.append(f"  {_escape_dot_text(source)} -> {_escape_dot_text(target)} [style=invis, weight=0];")
    lines.append("}")

    return "\n".join(lines)


def _find_hidden_edge_list(graph: DiagramGraphSpec) -> list[tuple[str, str]]:
    """Give me the arrows to lay out unseen so that a box with no arrow stands under the drawn part, not beside it."""

    # Graphviz puts a box with no arrow in the first row, next to the real first box: in a tall frame that made the
    # drawing twice as wide with one half empty. Each such box (one in no group) goes one row under the last boxes: an
    # unseen arrow comes from every box no arrow leaves, or from every box with an arrow when each has one leaving (a
    # loop). Several such boxes stand one under another.
    touched_id_set = {end for edge in graph.edges for end in (edge.source, edge.target)}
    loose_id_list = [node.node_id for node in graph.nodes.values()
                     if node.node_id not in touched_id_set and node.group_id is None]
    connected_id_list = [node_id for node_id in graph.nodes if node_id in touched_id_set]
    if not loose_id_list or not connected_id_list:
        return []
    leaving_id_set = {edge.source for edge in graph.edges}
    last_id_list = [node_id for node_id in connected_id_list if node_id not in leaving_id_set] or connected_id_list
    hidden_edge_list = [(node_id, loose_id_list[0]) for node_id in last_id_list]
    hidden_edge_list += list(zip(loose_id_list, loose_id_list[1:]))

    return hidden_edge_list


def find_dot() -> str | None:
    """Give me the path of Graphviz's `dot`: on the search path, else in Graphviz's own Windows folder, which its
    installer (`winget install Graphviz.Graphviz`) does not add to the search path."""

    on_path = shutil.which("dot")
    if on_path:
        return on_path
    for root_name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        root = os.environ.get(root_name)
        if not root:
            continue
        for folder in (Path(root) / "Graphviz", Path(root) / "Programs" / "Graphviz"):
            candidate = folder / "bin" / "dot.exe"
            if candidate.is_file():
                return str(candidate)

    return None


def _run_dot(source: str) -> dict:
    dot = find_dot()
    if dot is None:
        raise DiagramLayoutError("Graphviz `dot` is not installed (macOS: brew install graphviz; Linux: sudo apt-get "
                                 "install graphviz; Windows: winget install Graphviz.Graphviz)")
    # dot reads and writes UTF-8; Windows' default code page would garble every label outside ASCII
    completed = subprocess.run([dot, "-Tjson"],
                               input=source,
                               capture_output=True,
                               text=True,
                               encoding="utf-8",
                               timeout=DOT_TIMEOUT_S)
    if completed.returncode != 0:
        raise DiagramLayoutError(f"Graphviz failed: {completed.stderr.strip()[:400]}")

    return json.loads(completed.stdout)


def _read_points(text: str) -> tuple[list[tuple[float, float]], tuple[float, float] | None]:
    """Split a Graphviz edge `pos` into its Bezier control points and its arrow tip."""

    points, tip = [], None
    for token in text.split():
        if token.startswith("e,"):
            x, y = token[2:].split(",")
            tip = (float(x), float(y))
        elif token.startswith("s,"):
            continue
        else:
            x, y = token.split(",")
            points.append((float(x), float(y)))

    return points, tip


def _convert_point(px: float,
           py: float,
           transform: tuple[float, float, float]) -> list[float]:
    """Turn a Graphviz point into renderer units: centred on the layout, scaled, on the content area's centre line."""

    center_x, center_y, scale = transform
    x = (px / POINTS_PER_INCH - center_x) * scale             # x = (px / 72 - cx) * s
    y = (py / POINTS_PER_INCH - center_y) * scale + CONTENT_CENTER_Y  # y = (py / 72 - cy) * s + content centre

    return [round(x, 3), round(y, 3)]


def _build_group_entry(item: dict,
                       graph: DiagramGraphSpec,
                       transform: tuple[float, float, float]) -> dict:
    group_id = item["name"][len("cluster_"):]
    x0, y0, x1, y1 = (float(value) for value in item["bb"].split(","))
    center = _convert_point((x0 + x1) / 2, (y0 + y1) / 2, transform)
    group = graph.groups[group_id]
    nested_ids = [child.group_id for child in graph.groups.values() if child.parent_id == group_id]
    scale = transform[2]

    return {"id": group_id, "label": group.label, "x": center[0], "y": center[1],
            "width": round((x1 - x0) / POINTS_PER_INCH * scale, 3),
            "height": round((y1 - y0) / POINTS_PER_INCH * scale, 3), "children": group.child_ids + nested_ids}


def _build_node_entry(item: dict,
                      graph: DiagramGraphSpec,
                      styles: dict[str, str],
                      transform: tuple[float, float, float]) -> dict:
    node = graph.nodes[item["name"]]
    px, py = (float(value) for value in item["pos"].split(","))
    center = _convert_point(px, py, transform)
    scale = transform[2]

    return {"id": node.node_id, "lines": node.lines, "shape": node.shape, "style": styles.get(node.node_id, "primary"),
            "x": center[0], "y": center[1], "width": round(float(item["width"]) * scale, 3),
            "height": round(float(item["height"]) * scale, 3), "icon": node.icon}


def _build_edge_entry(item: dict,
                      graph: DiagramGraphSpec,
                      names_by_gvid: dict[int, str],
                      transform: tuple[float, float, float]) -> dict:
    edge_id = f"{names_by_gvid[item['tail']]}->{names_by_gvid[item['head']]}"
    edge = next(candidate for candidate in graph.edges if candidate.edge_id == edge_id)
    points, tip = _read_points(item["pos"])
    placed_points = [_convert_point(px, py, transform) for px, py in points]
    placed_tip = _convert_point(tip[0], tip[1], transform) if tip else None
    label_pos = None
    if "lp" in item:
        lx, ly = (float(value) for value in item["lp"].split(","))
        label_pos = _convert_point(lx, ly, transform)

    return {"id": edge_id, "from": edge.source, "to": edge.target, "label": edge.label, "points": placed_points,
            "tip": placed_tip, "label_pos": label_pos, "dashed": edge.is_dashed, "arrow": edge.has_arrow}


def _measure_layout(laid_out: dict,
                    content_width: float) -> tuple[float, float, float, float, float]:
    """Give me a layout's left, bottom, right and top in inches and the scale that fits it in the content area."""

    left, bottom, right, top = (float(value) / POINTS_PER_INCH for value in laid_out["bb"].split(","))
    scale = min(MAX_SCALE_UP, content_width / max(right - left, 0.01), CONTENT_HEIGHT / max(top - bottom, 0.01))

    return left, bottom, right, top, scale


def _fill_height_with_rank_gaps(graph: DiagramGraphSpec,
                                laid_out: dict,
                                content_width: float,
                                target_height: float,
                                label_points: float,
                                hidden_edge_list: list[tuple[str, str]]) -> dict:
    """Give me the layout with its rows of boxes spread apart until the diagram, as scaled to the frame, is
    `target_height` tall, or as far as MAX_RANK_GAP allows."""

    # A diagram scaled to a tall frame's width stays as high as its rows make it: two boxes over one box drew a third
    # of the screen. The gap between rows is the only part of the height that can grow without making a box bigger.
    rank_gap = RANK_GAP
    for _ in range(RANK_SPREAD_PASSES):
        left, bottom, right, top, scale = _measure_layout(laid_out=laid_out, content_width=content_width)
        if (top - bottom) * scale >= target_height * 0.97:
            break
        node_row_set = {round(float(item["pos"].split(",")[1])) for item in laid_out.get("objects", [])
                        if item["name"] in graph.nodes}
        if len(node_row_set) < 2:
            break
        missing_gap = (target_height / scale - (top - bottom)) / (len(node_row_set) - 1)   # inches, in each gap
        spread_gap = min(MAX_RANK_GAP, rank_gap + missing_gap)
        if spread_gap <= rank_gap + 0.01:
            break
        rank_gap = spread_gap
        laid_out = _run_dot(build_dot_source(graph=graph, label_points=label_points, rank_gap=rank_gap,
                                             hidden_edge_list=hidden_edge_list))

    return laid_out


def compute_graph_layout(graph: DiagramGraphSpec,
                         node_styles: dict[str, str] | None = None,
                         frame_px: tuple[int, int] | None = None) -> dict:
    """Give me the renderer's diagram data: every node, group and edge placed inside the content area. In a tall frame
    (`frame_px` taller than 4:3) the area is as narrow as the frame and a left-to-right diagram runs top to bottom,
    so it uses the frame's height: a box with no arrow stands under the rest and the rows are spread apart until the
    diagram fills the area's height."""

    content_width = CONTENT_WIDTH
    is_tall = False
    if frame_px is not None:
        content_width = FRAME_HEIGHT_UNITS * frame_px[0] / frame_px[1] - FRAME_SIDE_MARGINS
        is_tall = frame_px[0] / frame_px[1] < TALL_FRAME_RATIO
        if is_tall and graph.direction in ("LR", "RL"):
            graph.direction = "TB"
    runs_down = is_tall and graph.direction in ("TB", "BT")
    hidden_edge_list = _find_hidden_edge_list(graph) if runs_down else []

    # Graphviz lays out in inches, one inch per renderer unit; the layout is scaled as a whole to fit the content area
    # (growing at most MAX_SCALE_UP), and `scale` says by how much, because labels shrink or grow with it.
    # An edge label is drawn full size whatever the scale, but the room Graphviz left for it shrinks with the layout:
    # at 0.64 "build me an app" ran over the next box. So a shrunk layout with labels is laid out again with the
    # labels' room grown by 1 / scale, until the room left after scaling holds the full-size label.
    # Only a left-to-right diagram needs it: there a label sits in the gap between two boxes. In a top-to-bottom one
    # the label sits beside its arrow, and growing its room only made the diagram taller, the scale smaller and the
    # next pass grow it again, until "Group head -> Puck -> Cup" was drawn a fifth of the frame high.
    label_points = float(EDGE_LABEL_POINTS)
    is_label_room_needed = graph.direction in ("LR", "RL") and any(edge.label for edge in graph.edges)
    first = None
    for _ in range(LABEL_ROOM_PASSES if is_label_room_needed else 1):
        laid_out = _run_dot(build_dot_source(graph=graph, label_points=label_points, hidden_edge_list=hidden_edge_list))
        left, bottom, right, top, scale = _measure_layout(laid_out=laid_out, content_width=content_width)
        first = first or (laid_out, left, bottom, right, top, scale)
        if scale < first[5] * MIN_LABEL_ROOM_SCALE_SHARE:
            laid_out, left, bottom, right, top, scale = first   # the room cost too much size: keep the first layout
            break
        if label_points * scale >= EDGE_LABEL_POINTS * 0.95:
            break
        label_points = EDGE_LABEL_POINTS / scale
    if runs_down:
        area_aspect = TALL_AREA_HEIGHT_PX / (frame_px[0] - 2 * TALL_SIDE_MARGIN_PX)     # the drawing area's height / width
        target_height = min(CONTENT_HEIGHT, content_width * area_aspect) * TALL_FILL_SHARE
        laid_out = _fill_height_with_rank_gaps(graph=graph, laid_out=laid_out, content_width=content_width,
                                               target_height=target_height, label_points=label_points,
                                               hidden_edge_list=hidden_edge_list)
        left, bottom, right, top, scale = _measure_layout(laid_out=laid_out, content_width=content_width)
    transform = ((left + right) / 2, (bottom + top) / 2, scale)
    objects = laid_out.get("objects", [])
    names_by_gvid = {item["_gvid"]: item["name"] for item in objects}
    styles = node_styles or {}
    drawn_edge_id_set = {edge.edge_id for edge in graph.edges}
    groups = [_build_group_entry(item, graph, transform) for item in objects
              if item["name"].startswith("cluster_") and item["name"] not in graph.nodes]
    nodes = [_build_node_entry(item, graph, styles, transform) for item in objects if item["name"] in graph.nodes]
    edges = [_build_edge_entry(item, graph, names_by_gvid, transform) for item in laid_out.get("edges", [])
             if f"{names_by_gvid[item['tail']]}->{names_by_gvid[item['head']]}" in drawn_edge_id_set]

    return {"nodes": nodes, "groups": groups, "edges": edges, "scale": round(scale, 3)}
