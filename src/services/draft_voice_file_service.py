"""The file of measured draft paces, `assets/voices/draft-paces.json` (kept in git): one entry for each expensive final voice
that was measured, read by the preview and written by the program after the first full video in a new voice."""

from __future__ import annotations

import config
from models.draft_voice import DraftVoiceSpec
from utils import json_store_utils

DRAFT_PACE_FILE = config.PLAYBOOK_ROOT / "assets" / "voices" / "draft-paces.json"
SCHEMA_VERSION = 1


def _read_entry(record: dict) -> DraftVoiceSpec:
    return DraftVoiceSpec(voice=record["voice"], engine=record["engine"], kokoro_voice=record["kokoroVoice"],
                          pace=float(record["pace"]), measured_speed=float(record["measuredSpeed"]),
                          line_count=int(record["lineCount"]), source_run=record["sourceRun"])


def _build_record(entry: DraftVoiceSpec) -> dict:
    return {"voice": entry.voice, "engine": entry.engine, "kokoroVoice": entry.kokoro_voice, "pace": entry.pace,
            "measuredSpeed": entry.measured_speed, "lineCount": entry.line_count, "sourceRun": entry.source_run}


def read_entries() -> list[DraftVoiceSpec]:
    """Give me every measured entry of the file; none when the file does not exist yet."""

    if not DRAFT_PACE_FILE.is_file():
        return []

    return [_read_entry(record=record) for record in json_store_utils.read_json(DRAFT_PACE_FILE)["voices"]]


def find_entry(voice: str,
               engine: str) -> DraftVoiceSpec | None:
    """Give me the measured entry of a final voice (its id without a speed) under an engine, or None when it was never measured."""

    for entry in read_entries():
        if entry.voice == voice and entry.engine == engine:
            return entry

    return None


def save_entry(entry: DraftVoiceSpec) -> None:
    """Write `entry` into the file, in place of the entry of the same voice and engine when there is one."""

    kept_list = [kept for kept in read_entries() if (kept.voice, kept.engine) != (entry.voice, entry.engine)]
    record_list = [_build_record(entry=spec) for spec in [*kept_list, entry]]
    json_store_utils.write_json(path=DRAFT_PACE_FILE, payload={"schemaVersion": SCHEMA_VERSION, "voices": record_list})
