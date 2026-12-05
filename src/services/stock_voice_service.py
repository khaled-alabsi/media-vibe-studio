"""The stock voices of the speech models that ship their own (Qwen3-TTS's speakers, ZONOS3-Mini's default voices), read from
`assets/voices/stock-voices.json`: the voice server finds a voice by name in it, and the studio's voice menu lists them."""

from __future__ import annotations

import json

import config

STOCK_VOICES_FILE = config.PLAYBOOK_ROOT / "assets" / "voices" / "stock-voices.json"


def list_stock_voices(engine: str) -> list[dict]:
    """Give me the stock voices of `engine` as `{"id", "label", "language"}`, in the file's order; none for an engine with
    no list."""

    voice_dict = json.loads(STOCK_VOICES_FILE.read_text(encoding="utf-8-sig"))

    return voice_dict.get(engine, [])


def find_stock_voice_id(engine: str,
                        voice: str) -> str | None:
    """Give me the id of the stock voice `voice` names (its id, or its first name in any case: `ryan`, `Wyatt`); None when
    `engine` has no such voice."""

    for stock_voice in list_stock_voices(engine=engine):
        first_name = stock_voice["label"].split(",")[0].replace(" ", "_")
        if voice.lower() in (stock_voice["id"].lower(), first_name.lower()):
            return stock_voice["id"]

    return None
