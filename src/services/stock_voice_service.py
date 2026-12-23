"""The stock voices of the speech models that ship their own (ZONOS3-Mini's default voices), read from
`assets/voices/stock-voices.json`: the studio's voice menu lists them."""

from __future__ import annotations

import json

import config

STOCK_VOICES_FILE = config.PLAYBOOK_ROOT / "assets" / "voices" / "stock-voices.json"


def list_stock_voices(engine: str) -> list[dict]:
    """Give me the stock voices of `engine` as `{"id", "label", "language"}`, in the file's order; none for an engine with
    no list."""

    voice_dict = json.loads(STOCK_VOICES_FILE.read_text(encoding="utf-8-sig"))

    return voice_dict.get(engine, [])
