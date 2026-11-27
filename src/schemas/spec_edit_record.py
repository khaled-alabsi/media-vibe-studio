"""What the enhancer returns: small named edits to a scene's last spec, which the program applies."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from schemas.visual_spec import SpecEvent

EditOperation = Literal["replace_animation", "replace_source_line", "insert_source_line", "delete_source_line", "set_field"]
EditableField = Literal["header", "node_styles", "title_card", "bullets", "log", "equation", "plot", "picture", "big_number",
                        "comparison", "table", "code", "headlines", "bar_chart", "milestones",
                        "custom_code", "web_data"]


class SpecEdit(BaseModel):
    """One change. Only the fields its operation uses are filled."""

    op: EditOperation
    animation: int | None = Field(default=None, description="replace_animation: the animation whose events are replaced")
    events: list[SpecEvent] | None = Field(default=None, description="replace_animation: that animation's new events, all of them")
    line: int | None = Field(default=None, description="a source-line edit: the line's number in the spec as sent, "
                                                       "from 1; insert_source_line inserts after it (0: before line 1)")
    text: str | None = Field(default=None, description="replace_source_line, insert_source_line: the line's new text")
    field: EditableField | None = Field(default=None, description="set_field: the spec field to set")
    field_content: Any = Field(default=None,
                               description="set_field: the field's whole new content, as the catalogue shows it")


class SpecEditRecord(BaseModel):
    """The enhancer's whole answer: the edits that fix every finding, applied in order to the spec as it was sent."""

    edits: list[SpecEdit]
