"""The motion recipes (`agent-context/base/motion-recipes.md`) name only template actions that exist, reach the workers that
choose and place motion, and the look-and-pace rules each carry an example and a question.

The defect these guard against: a card that names an action its template lacks sends the scene designer to an event the
program refuses, and a card nobody is given changes nothing. Each assertion reads the file or the rendered prompt itself.
"""

from __future__ import annotations

import re

from support.harness import check
import config
from prompts import system_prompt_builder

_ROOT = config.AGENT_CONTEXT_DIR
RECIPES = (_ROOT / "base" / "motion-recipes.md").read_text(encoding="utf-8")
CARD_PARTS = ("**For:**", "**Use when:**", "**Made by:**", "**Numbers:**", "**Pitfalls:**")
CATALOGUES = ("template-catalogue.md", "web-template-catalogue.md")


def _split_cards() -> dict[str, str]:
    """The cards of the recipes file by heading, each with its text."""

    card_dict = {}
    for part in re.split(r"^## ", RECIPES, flags=re.MULTILINE)[1:]:
        title, _, body = part.partition("\n")
        card_dict[title.strip()] = body

    return card_dict


def _read_catalogues() -> tuple[dict[str, str], str]:
    """Every catalogue entry's text by template name, and the openings (the rules every template shares) joined."""

    entry_dict: dict[str, str] = {}
    opening_list = []
    for name in CATALOGUES:
        opening, entries = system_prompt_builder._split_catalogue((_ROOT / "contracts" / name).read_text(encoding="utf-8"))
        opening_list.append(opening)
        entry_dict.update(entries)

    return entry_dict, "\n".join(opening_list)


def _read_made_by(body: str) -> str:
    """The text of a card's `Made by` bullet, up to its next bullet."""

    match = re.search(r"- \*\*Made by:\*\*(.*?)(?=\n- \*\*)", body, flags=re.DOTALL)

    return match.group(1) if match else ""


def test_every_card_has_its_five_parts():
    card_dict = _split_cards()
    check("the recipes file holds the eight cards", len(card_dict) == 8, str(list(card_dict)))
    for title, body in card_dict.items():
        for part in CARD_PARTS:
            check(f"the card '{title}' has {part}", part in body, "a card without this part teaches half a motion")


def test_every_action_a_card_names_exists_in_its_template():
    entry_dict, opening = _read_catalogues()
    for title, body in _split_cards().items():
        token_list = re.findall(r"`([a-z0-9_]+)`", _read_made_by(body))
        check(f"the card '{title}' names a template and an action", len(token_list) >= 2, str(token_list))
        template = ""
        for token in token_list:
            if token in entry_dict:
                template = token
                continue
            # an action is listed in backticks in its entry; a move kind or a field of `motion` stands in its data shape
            check(f"'{title}': `{token}` belongs to `{template}` or to the actions every template shares",
                  bool(template) and (re.search(rf"\b{token}\b", entry_dict[template]) is not None
                                      or f"`{token}`" in opening),
                  "an action the template's entry never lists")


def test_the_cards_reach_the_scene_designer():
    designer = system_prompt_builder.build_system_prompt("work", {"outputKind": "video", "template": "diagram"})
    check("work: the motion recipes arrive whole", RECIPES.strip() in designer, "the card file was not injected")


def test_the_directors_template_per_motion_names_only_templates_and_actions_the_cards_know():
    entry_dict, _ = _read_catalogues()
    text = (_ROOT / "instructions" / "direct.md").read_text(encoding="utf-8")
    start = text.index("**Choose the template by the motion the cue asks for.**")
    paragraph = text[start:text.index("\n\n", start)]
    token_list = re.findall(r"`([a-z0-9_]+)`", paragraph)
    check("the director's paragraph names templates", len(token_list) > 10, str(token_list))
    for token in token_list:
        check(f"the director's `{token}` is a template of a catalogue or an action a card names",
              token in entry_dict or f"`{token}`" in RECIPES, "a template or action nothing teaches")


def test_every_look_and_pace_rule_has_an_example_and_a_question():
    expected = {"visualize.md": 5, "direct.md": 3, "review.md": 3, "final_review.md": 3}
    for name, count in expected.items():
        text = (_ROOT / "instructions" / name).read_text(encoding="utf-8")
        check(f"{name} gives {count} look-and-pace rules, each with an example and a question to ask",
              text.count("*Example:*") >= count and text.count("*Ask:*") >= count,
              f"{text.count('*Example:*')} examples, {text.count('*Ask:*')} questions")
