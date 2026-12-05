"""Turn Mermaid flowchart and state-diagram source, in the supported subset, into a graph with the source's ids."""

from __future__ import annotations

import re

from models.visual_errors import DiagramSyntaxError
from models.diagram_graph import DiagramGraphSpec, GraphEdgeSpec, GraphGroupSpec, GraphNodeSpec, SourceLineSpec

FLOWCHART_HEADER = re.compile(r"^(?:flowchart|graph)\s+(LR|RL|TB|TD|BT)\s*;?$", re.IGNORECASE)  # `flowchart LR`
STATE_HEADER = re.compile(r"^stateDiagram(?:-v2)?\s*$", re.IGNORECASE)                        # `stateDiagram-v2`
IGNORED_PREFIXES = ("classDef ", "class ", "style ", "linkStyle ", "click ", "direction ", "note ")  # styling only
NODE_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")                                                  # `Producer1`
SHAPE_BRACKETS = (("([", "])", "round"), ("[(", ")]", "cylinder"), ("((", "))", "circle"),    # longest opener first
                  ("[[", "]]", "box"), ("{{", "}}", "diamond"), ("[", "]", "box"), ("(", ")", "round"),
                  ("{", "}", "diamond"), (">", "]", "box"))
LINK = re.compile(r"\s*(?:--\s*(?P<text_a>[^->|]+?)\s*-->|-\.\s*(?P<text_b>[^.>|]+?)\s*\.->|"
                  r"(?P<arrow>-\.->|-->|==>|---|-\.-|===)(?:\|(?P<text_c>[^|]*)\|)?)\s*")       # every edge spelling
STARTS_WITH_LINK = re.compile(r"^\S+\s+(?:-->|---|==>|-\.|--\s)")                                    # `note --> B`: a node named like a keyword
LINE_BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)                                            # Mermaid's in-label break
STATE_EDGE = re.compile(r"^(\[\*\]|[A-Za-z_]\w*)\s*-->\s*(\[\*\]|[A-Za-z_]\w*)\s*(?::\s*(.+))?$")  # `A --> B : go`
STATE_ALIAS = re.compile(r'^state\s+"([^"]+)"\s+as\s+([A-Za-z_]\w*)\s*$')                     # `state "Long" as A`
STATE_COMPOSITE = re.compile(r"^state\s+([A-Za-z_]\w*)\s*\{\s*$")                              # `state Group {`


def _keep_quoted_breaks(source: str) -> str:
    """Rewrite a line break inside a quoted label as `<br/>`, so splitting into lines never cuts a label."""

    parts = source.split('"')
    for index in range(1, len(parts), 2):
        parts[index] = parts[index].replace("\n", "<br/>")

    return '"'.join(parts)


def _split_label(raw: str) -> list[str]:
    text = raw.strip()
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1]
    lines = [line.strip() for line in LINE_BREAK.split(text) if line.strip()]

    return lines or [""]


def _read_node(statement: str,
               position: int,
               line_number: int,
               line: str) -> tuple[str, list[str] | None, str, int]:
    """Read one node reference at `position`: its id, its label lines (None when it has none) and its shape."""

    match = NODE_ID.match(statement, position)
    if match is None:
        raise DiagramSyntaxError(line_number, line, f"expected a node id at `{statement[position:position + 20]}`; "
                                                    "ids are letters, digits and `_`, starting with a letter")
    node_id, position = match.group(0), match.end()
    for opener, closer, shape in SHAPE_BRACKETS:
        if statement.startswith(opener, position):
            start = position + len(opener)
            if statement.startswith('"', start):
                quote_end = statement.find('"', start + 1)
                end = statement.find(closer, quote_end + 1) if quote_end >= 0 else -1
            else:
                end = statement.find(closer, start)
            if end < 0:
                raise DiagramSyntaxError(line_number, line, f"the label of `{node_id}` opens with `{opener}` "
                                                            f"but never closes with `{closer}`")

            return node_id, _split_label(statement[start:end]), shape, end + len(closer)

    return node_id, None, "box", position


def _read_node_list(statement: str,
                    position: int,
                    where: SourceLineSpec,
                    graph: DiagramGraphSpec,
                    group_id: str | None) -> tuple[list[str], int]:
    """Read `A`, or `A & B & C`, registering each node; return their ids and where reading stopped."""

    ids = []
    while True:
        node_id, lines, shape, position = _read_node(statement, position, where.number, where.text)
        node = graph.nodes.get(node_id)
        if node is None:
            graph.nodes[node_id] = GraphNodeSpec(node_id=node_id, lines=lines or [node_id], shape=shape, group_id=group_id)
            if group_id is not None:
                graph.groups[group_id].child_ids.append(node_id)
        else:
            if lines is not None:
                node.lines, node.shape = lines, shape
            if group_id is not None and node.group_id is None:
                # a node an edge mentioned first, then listed inside a subgraph, belongs to that subgraph
                node.group_id = group_id
                graph.groups[group_id].child_ids.append(node_id)
        ids.append(node_id)
        ampersand = re.match(r"\s*&\s*", statement[position:])
        if ampersand is None:
            return ids, position
        position += ampersand.end()


def _parse_flowchart_statement(statement: str,
                               where: SourceLineSpec,
                               graph: DiagramGraphSpec,
                               group_id: str | None) -> None:
    sources, position = _read_node_list(statement, 0, where, graph, group_id)
    while position < len(statement):
        link = LINK.match(statement, position)
        if link is None:
            raise DiagramSyntaxError(where.number, where.text, f"cannot read `{statement[position:].strip()}`; links "
                                                               "are written `-->`, `---`, `-.->`, `==>`, `-- text -->` "
                                                               "or `-->|text|`")
        label = (link.group("text_a") or link.group("text_b") or link.group("text_c") or "").strip().strip('"')
        arrow = link.group("arrow") or ("-.->" if link.group("text_b") else "-->")
        targets, position = _read_node_list(statement, link.end(), where, graph, group_id)
        for source in sources:
            for target in targets:
                _add_edge(graph, GraphEdgeSpec(source=source, target=target, label=label, is_dashed=arrow.startswith("-."),
                                           has_arrow=arrow not in ("---", "===", "-.-")))
        sources = targets


def _add_edge(graph: DiagramGraphSpec,
              edge: GraphEdgeSpec) -> None:
    """Keep one edge per ordered pair, so every edge id is unique; a later mention may only add the label."""

    for existing in graph.edges:
        if existing.edge_id == edge.edge_id:
            existing.label = existing.label or edge.label
            return
    graph.edges.append(edge)


def _open_group(statement: str,
                where: SourceLineSpec,
                graph: DiagramGraphSpec,
                parent_id: str | None) -> str:
    """Register `subgraph ID[Label]`, `subgraph ID ["Label"]` or `subgraph Label`, and return the group's id."""

    rest = statement[len("subgraph"):].strip()
    match = re.match(r'^([A-Za-z_]\w*)\s*\[\s*(.+?)\s*\]\s*$', rest)
    if match:
        group_id, label = match.group(1), _split_label(match.group(2))[0]
    elif re.match(r"^[A-Za-z_]\w*$", rest):
        group_id, label = rest, rest
    elif rest:
        label = rest.strip('"')
        group_id = re.sub(r"\W+", "_", label).strip("_") or f"group{len(graph.groups) + 1}"
    else:
        raise DiagramSyntaxError(where.number, where.text, "a subgraph needs an id or a label: `subgraph T[Topic]`")
    if group_id in graph.groups or group_id in graph.nodes:
        raise DiagramSyntaxError(where.number, where.text, f"`{group_id}` is used twice; give the subgraph its own id")
    graph.groups[group_id] = GraphGroupSpec(group_id=group_id, label=label, parent_id=parent_id)

    return group_id


def _parse_state_line(statement: str,
                      where: SourceLineSpec,
                      graph: DiagramGraphSpec,
                      group_id: str | None) -> None:
    alias = STATE_ALIAS.match(statement)
    if alias:
        name, state_id = alias.group(1), alias.group(2)
        graph.nodes.setdefault(state_id, GraphNodeSpec(node_id=state_id, lines=[name], shape="round", group_id=group_id))
        graph.nodes[state_id].lines = _split_label(name)
        return
    edge = STATE_EDGE.match(statement)
    if edge is None:
        if re.match(r"^[A-Za-z_]\w*\s*:", statement):
            return
        raise DiagramSyntaxError(where.number, where.text, "state diagram lines are `A --> B`, `A --> B : label`, "
                                                           "`state \"Name\" as A` or `state Group {`")
    ends = []
    for position, raw in enumerate((edge.group(1), edge.group(2))):
        state_id = raw if raw != "[*]" else ("start" if position == 0 else "end")
        if state_id not in graph.nodes:
            shape = "circle" if raw == "[*]" else "round"
            graph.nodes[state_id] = GraphNodeSpec(node_id=state_id, lines=[state_id], shape=shape, group_id=group_id)
            if group_id is not None:
                graph.groups[group_id].child_ids.append(state_id)
        ends.append(state_id)
    _add_edge(graph, GraphEdgeSpec(source=ends[0], target=ends[1], label=(edge.group(3) or "").strip()))


def _split_statements(line: str) -> list[str]:
    """The line's statements: cut at each `;` outside double quotes, and a `%%` comment line is one statement."""

    if line.strip().startswith("%%"):
        return [line]
    statements, start, is_quoted = [], 0, False
    for index, character in enumerate(line):
        if character == '"':
            is_quoted = not is_quoted
        elif character == ";" and not is_quoted:
            statements.append(line[start:index])
            start = index + 1
    statements.append(line[start:])

    return statements


def parse_mermaid(source: str) -> DiagramGraphSpec:
    """Give me the graph of a Mermaid `flowchart`/`graph` or `stateDiagram-v2` source; anything else raises by line."""

    lines = _keep_quoted_breaks(source.strip()).splitlines()
    if not lines:
        raise DiagramSyntaxError(1, "", "the diagram source is empty")
    header = lines[0].strip()
    flowchart = FLOWCHART_HEADER.match(header)
    is_state = STATE_HEADER.match(header) is not None
    if flowchart is None and not is_state:
        raise DiagramSyntaxError(1, header, "the first line must be `flowchart LR` (or TB, RL, BT) or `stateDiagram-v2`")
    graph = DiagramGraphSpec(direction=("LR" if is_state else flowchart.group(1).upper().replace("TD", "TB")))
    group_stack: list[str] = []
    for line_number, line in enumerate(lines[1:], start=2):
        for statement in (part.strip() for part in _split_statements(line)):
            if not statement or statement.startswith("%%"):
                continue
            if statement.startswith(IGNORED_PREFIXES) and not STARTS_WITH_LINK.match(statement):   # styling only
                continue
            current = group_stack[-1] if group_stack else None
            where = SourceLineSpec(number=line_number, text=line)
            if statement in ("end", "}"):
                if not group_stack:
                    raise DiagramSyntaxError(line_number, line, "`end` closes no open subgraph")
                group_stack.pop()
            elif statement.startswith("subgraph"):
                group_stack.append(_open_group(statement, where, graph, current))
            elif is_state and STATE_COMPOSITE.match(statement):
                state_id = STATE_COMPOSITE.match(statement).group(1)
                graph.groups[state_id] = GraphGroupSpec(group_id=state_id, label=state_id, parent_id=current)
                group_stack.append(state_id)
            elif is_state:
                _parse_state_line(statement, where, graph, current)
            else:
                _parse_flowchart_statement(statement, where, graph, current)
    if group_stack:
        raise DiagramSyntaxError(len(lines), lines[-1], f"subgraph `{group_stack[-1]}` is never closed with `end`")
    if not graph.nodes:
        raise DiagramSyntaxError(1, header, "the diagram has no nodes")

    return graph
