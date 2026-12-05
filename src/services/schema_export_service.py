"""Write the JSON Schemas of every answer the models give, from the pydantic contracts the program validates with."""

from __future__ import annotations

import json
from pathlib import Path

import config
from schemas import casting_record
from schemas import direction_record
from schemas import outline_record
from schemas import review_record
from schemas import script_record
from schemas import spec_edit_record
from schemas import visual_spec

SCHEMA_DIR = config.PLAYBOOK_ROOT / "schemas"                 # kept in git; the pydantic classes are the source
EXPORTED_SCHEMAS = {                                          # file name -> the contract it is written from
    "outline.schema.json": outline_record.OutlineRecord,
    "script.schema.json": script_record.ScriptRecord,
    "direction.schema.json": direction_record.DirectionRecord,
    "visual-spec.schema.json": visual_spec.VisualSpec,
    "spec-edit.schema.json": spec_edit_record.SpecEditRecord,
    "review.schema.json": review_record.ReviewRecord,
    "casting.schema.json": casting_record.CastingRecord,
}


def render_schema(contract) -> str:
    """Give me one contract's JSON Schema as the file holds it: indented, keys in the contract's order."""

    return json.dumps(contract.model_json_schema(), indent=2, ensure_ascii=False) + "\n"


def export_schemas(target_dir: Path = SCHEMA_DIR) -> list[Path]:
    """Write every schema file and give me their paths."""

    target_dir.mkdir(parents=True, exist_ok=True)
    schema_texts = {name: render_schema(contract) for name, contract in EXPORTED_SCHEMAS.items()}
    written = []
    for name, schema_text in schema_texts.items():
        path = target_dir / name
        path.write_text(schema_text, encoding="utf-8")
        written.append(path)

    return written
