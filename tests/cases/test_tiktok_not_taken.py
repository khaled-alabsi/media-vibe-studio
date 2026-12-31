"""When TikTok does not take a post, the post script names what TikTok showed, however late it showed it. It starts node: run it with --integration."""

import shutil
import subprocess
from pathlib import Path

from support import harness

POST_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "tiktok_post.mjs"

# A stand-in for TikTok's page: at each look it gives the next [address, button free, lines shown so far]
PAGE_SCRIPT = """
import {waitUntilTaken} from "%s";
const lookList = %s;
let look = -1;
const now = () => lookList[Math.min(look, lookList.length - 1)];
const page = {waitForTimeout: async () => { look += 1; }, url: () => now()[0], evaluate: async () => now()[2]};
const button = {isEnabled: async () => now()[1]};
try { await waitUntilTaken(page, button, {waitMs: 20, lookMs: 1}); console.log(`taken at look ${look + 1}`); }
catch (error) { console.log(`${error.constructor.name}: ${error.message}`); }
"""
FORM = '"https://www.tiktok.com/tiktokstudio/upload"'
LIST = '"https://www.tiktok.com/tiktokstudio/content"'


def _find_answer(look_list: str) -> str:
    """Give me what the post script says when TikTok's page behaves like this."""

    node = shutil.which("node") or next(iter(sorted(map(str, Path.home().glob(".nvm/versions/node/*/bin/node")))), "")
    harness.check("node is on this machine", bool(node))
    script = PAGE_SCRIPT % (POST_SCRIPT.as_uri(), look_list)
    answer = subprocess.run([node, "--input-type=module", "--eval", script], capture_output=True, text=True, timeout=30, check=False)

    return answer.stdout + answer.stderr


def test_a_late_refusal_is_named_defect():
    # Defect: TikTok thought for a while, showed why it took no post, and gave the button back; the script waited two minutes and said only "Timeout".
    # Fix: every line that comes into the page is kept, and named once the button is free again.
    line = "Upload fehlgeschlagen"
    answer = _find_answer(f'[[{FORM}, false, []], [{FORM}, false, []], [{FORM}, true, ["{line}"]]]')
    harness.check("the line is named", line in answer and "did not take the post" in answer, answer)


def test_a_full_plan_is_named_however_late_it_comes():
    answer = _find_answer(f'[[{FORM}, false, []], [{FORM}, false, []], [{FORM}, false, []], [{FORM}, true, ["Du kannst höchstens 30 Beiträge planen."]]]')
    harness.check("it says that the plan is full", "30 planned posts" in answer, answer)


def test_a_slow_post_is_taken():
    answer = _find_answer(f'[[{FORM}, true, []], [{FORM}, false, []], [{FORM}, false, ["Wird geplant"]], [{FORM}, true, []], [{LIST}, false, []]]')
    harness.check("it ends when the list opens", "taken at look 5" in answer, answer)


def test_a_page_that_never_answers_ends_the_wait():
    answer = _find_answer(f'[[{FORM}, false, []]]')
    harness.check("it says that the list did not open", "did not open" in answer, answer)
