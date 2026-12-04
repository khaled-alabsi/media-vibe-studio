"""The studio's own drafts follow the constitution like every worker of the video program.

Defect: the details panel's "Draft for me" (the words of a scene) and the scene plan used their own short system prompts,
so the constitution every worker of a run receives never reached them.
Fix: both system prompts start with the constitution's text."""

from __future__ import annotations

import sys
from pathlib import Path

from support.harness import check

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import maker_service  # noqa: E402  the studio's maker of words and plans


def test_the_words_and_the_plan_drafts_start_with_the_constitution_defect():
    constitution = maker_service.CONSTITUTION_FILE.read_text(encoding="utf-8").strip()
    for name, prompt in (("words", maker_service.WORDS_SYSTEM_PROMPT), ("plan", maker_service.PLAN_SYSTEM_PROMPT)):
        system = maker_service._with_constitution(prompt)
        check(f"the {name} draft's system prompt starts with the constitution", system.startswith(constitution), system[:80])
        check(f"the {name} draft's own prompt follows it", system.endswith(prompt), system[-80:])
