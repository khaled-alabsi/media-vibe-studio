"""The graph a diagram's source text describes: nodes, edges and groups, by the ids the source gave them."""

from __future__ import annotations

from dataclasses import dataclass, field

NODE_SHAPES = ("box", "round", "circle", "diamond", "cylinder")  # every shape the renderer draws


@dataclass(frozen=True)
class SourceLineSpec:
    number: int                                               # the line's number in the source, from 1
    text: str                                                 # the line as written, for the error message


@dataclass
class GraphNodeSpec:
    node_id: str
    lines: list[str]
    shape: str = "box"
    group_id: str | None = None
    icon: str = ""                                            # the SVG drawn above the label; "" draws none


@dataclass
class GraphEdgeSpec:
    source: str
    target: str
    label: str = ""
    is_dashed: bool = False
    has_arrow: bool = True

    @property
    def edge_id(self) -> str:
        return f"{self.source}->{self.target}"


@dataclass
class GraphGroupSpec:
    group_id: str
    label: str
    parent_id: str | None = None
    child_ids: list[str] = field(default_factory=list)


@dataclass
class DiagramGraphSpec:
    direction: str = "LR"                                     # Graphviz rankdir: LR, RL, TB, BT
    nodes: dict[str, GraphNodeSpec] = field(default_factory=dict)
    edges: list[GraphEdgeSpec] = field(default_factory=list)
    groups: dict[str, GraphGroupSpec] = field(default_factory=dict)
