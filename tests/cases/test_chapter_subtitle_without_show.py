"""The chapter card shows its written subtitle even when no action names it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from support import harness

import test_round17_all_tools_a as page_probe

CARD_ONLY_EVENTS = [{"animation": 1, "action": "show", "targets": ["card"]}]


def test_a_written_subtitle_shows_with_the_card_when_no_show_names_it_defect():
    # defect: a chapter card with a subtitle written in its data and only "show card" kept the subtitle hidden all scene
    # fix: a written subtitle no "show" names now comes in with the card, after its line
    without_show = page_probe._build_job("chapter", page_probe._chapter(), CARD_ONLY_EVENTS,
                                         page_probe._opacities_of(".chapter-subtitle"), 2.5)
    with_show = page_probe._build_job("chapter", page_probe._chapter(), page_probe.CHAPTER_EVENTS,
                                      page_probe._opacities_of(".chapter-subtitle"), 1.0)
    harness.check("the program accepts both scenes", not isinstance(without_show, str) and not isinstance(with_show, str),
                  f"{without_show if isinstance(without_show, str) else ''} {with_show if isinstance(with_show, str) else ''}")
    without_answer, with_answer = page_probe._probe([without_show, with_show])
    harness.check("the subtitle is drawn when only the card is shown", without_answer.get("value") == [1],
                  str(without_answer))
    harness.check("a subtitle a later show names still waits for that show", with_answer.get("value") == [0],
                  str(with_answer))
