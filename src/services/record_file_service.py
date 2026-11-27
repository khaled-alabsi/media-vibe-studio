"""One item's record: where it lives, and the only code that writes or reads it.

The PROGRAM writes a record, from the object a model call parsed. No model is ever handed a path or
a write tool in a chain pipeline, so the layout is stated here once and the writer, the validator
and the merge all reach it through this module.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agent_client import path_sandbox
from models import output_contract
from models.run_paths import RunPaths
from utils import json_store_utils

__all__ = ["build_record_path", "write_record", "read_record", "list_accepted_records"]


def build_record_path(paths: RunPaths,
                      slug: str) -> Path:
    """Where one item's record lives. Refuses a slug that would land outside the output root."""

    # Resolved through the jail, never joined. A slug reaches here from the enumeration and from
    # `--item`, which an operator types: `--item ../../x` joined onto the output root is a write
    # outside it, and resolve-then-compare is the one check `../` does not defeat.

    return path_sandbox.resolve_within(paths.output_root, f"{output_contract.ITEMS_DIR_NAME}/{slug}.json")


def write_record(paths: RunPaths,
                 slug: str,
                 parsed: dict[str, Any]) -> Path:
    """The parsed answer, written whole and atomically."""

    record_path = build_record_path(paths, slug)
    json_store_utils.write_json(record_path, parsed)

    return record_path


def read_record(paths: RunPaths,
                slug: str) -> dict[str, Any]:
    return json_store_utils.read_json(build_record_path(paths, slug))


def list_accepted_records(paths: RunPaths,
                          items: dict[str, dict]) -> dict[str, dict[str, Any]]:
    """The records of the items the STORE calls written, in slug order."""

    # Read through the store's statuses, never by globbing the folder: a blocked item can leave a
    # rejected record on disk, and a merge that globs would fold a record nobody accepted into the
    # result.

    return {slug: read_record(paths, slug) for slug in sorted(items)
            if items[slug].get("status") == "written"}
