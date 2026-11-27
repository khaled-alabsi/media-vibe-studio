"""Turn a Mermaid `sequenceDiagram` or a PlantUML sequence diagram into participants and numbered messages."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from models.visual_errors import DiagramSyntaxError

PARTICIPANT = re.compile(r'^(?:participant|actor)\s+(?:"([^"]+)"|([A-Za-z_]\w*))(?:\s+as\s+(?:"([^"]+)"|(.+)))?$')
MESSAGE = re.compile(r"^([A-Za-z_]\w*)\s*(<?-{1,2}>{0,2}[x)]?)\s*([A-Za-z_]\w*)\s*:\s*(.+)$")  # `C ->> S : SYN`
SKIPPED_LINE = re.compile(r"^(?:(?:note|activate|deactivate|autonumber|loop|alt|else|opt|par|and|rect|end|critical|"
                          r"break|skinparam|title|hide|box|group)\b|==|\.\.\.)", re.IGNORECASE)  # structure not drawn
MAX_LABEL_LENGTH = 40                                         # a message label longer than this does not fit an arrow


@dataclass
class SequenceChartSpec:
    participants: list[dict] = field(default_factory=list)   # {"id", "label"} in the order they appear
    messages: list[dict] = field(default_factory=list)       # {"id": "m1", "from", "to", "label", "kind"}


def _add_participant(chart: SequenceChartSpec,
                     participant_id: str,
                     label: str) -> None:
    for participant in chart.participants:
        if participant["id"] == participant_id:
            participant["label"] = label
            return
    chart.participants.append({"id": participant_id, "label": label})


def _read_participant(statement: str,
                      is_plantuml: bool) -> tuple[str, str]:
    match = PARTICIPANT.match(statement)
    quoted_first, plain_first, quoted_alias, plain_alias = match.groups()
    first = quoted_first or plain_first
    alias = (quoted_alias or plain_alias or "").strip()
    if not alias:
        return re.sub(r"\W+", "_", first), first
    if quoted_first:                                          # `"Label" as ID`, both dialects
        return alias, first
    if quoted_alias:                                          # `ID as "Label"`, both dialects
        return first, alias
    if is_plantuml:                                           # PlantUML `Bob as B`: B is the id, Bob the label
        return alias, first

    return first, alias                                       # Mermaid `B as Bob`: B is the id, Bob the label


def parse_sequence(source: str) -> SequenceChartSpec:
    """Give me the participants and messages of a sequence diagram; anything outside the subset raises by line."""

    lines = source.strip().splitlines()
    if not lines:
        raise DiagramSyntaxError(1, "", "the sequence source is empty")
    header = lines[0].strip()
    is_plantuml = header.startswith("@startuml")
    if not is_plantuml and header != "sequenceDiagram":
        raise DiagramSyntaxError(1, header, "the first line must be `sequenceDiagram` (Mermaid) or `@startuml` (PlantUML)")
    chart = SequenceChartSpec()
    for line_number, line in enumerate(lines[1:], start=2):
        statement = line.strip()
        if not statement or statement.startswith(("%%", "'", "@enduml")) or SKIPPED_LINE.match(statement):
            continue
        if PARTICIPANT.match(statement):
            participant_id, label = _read_participant(statement, is_plantuml)
            _add_participant(chart, participant_id, label)
            continue
        message = MESSAGE.match(statement)
        if message is None:
            raise DiagramSyntaxError(line_number, line, "a message is written `A ->> B: text` (Mermaid) or "
                                                        "`A -> B : text` (PlantUML)")
        source_id, arrow, target_id, label = message.groups()
        if arrow.startswith("<"):
            source_id, target_id = target_id, source_id
        label = label.strip()
        if len(label) > MAX_LABEL_LENGTH:
            raise DiagramSyntaxError(line_number, line, f"the message label has {len(label)} characters; "
                                                        f"keep it under {MAX_LABEL_LENGTH}")
        for participant_id in (source_id, target_id):
            if all(participant["id"] != participant_id for participant in chart.participants):
                _add_participant(chart, participant_id, participant_id)
        chart.messages.append({"id": f"m{len(chart.messages) + 1}", "from": source_id, "to": target_id,
                               "label": label, "kind": "reply" if "--" in arrow else "call"})
    if len(chart.participants) < 2 or not chart.messages:
        raise DiagramSyntaxError(len(lines), lines[-1], "a sequence diagram needs at least two participants and one message")

    return chart
