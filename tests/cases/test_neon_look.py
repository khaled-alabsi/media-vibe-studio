"""The `neon` look: a retro arcade look for the whole video. Every place that lists the looks names it, its colours can be
read on its background, and a web page opened in it draws with them (the pages take every colour from the look)."""

import json

from support import harness
from support.page_probe import make_case, probe, theme

import config
from schemas.direction_record import DirectionRecord

MIN_TEXT_CONTRAST = 7.0                                       # body text on the background, the AAA level
MIN_MUTED_CONTRAST = 4.5                                      # the quieter text (captions, group names), the AA level
MIN_LINE_CONTRAST = 3.0                                       # an outline or an arrow against the background
PAGE_SCRIPT = """
  const style = getComputedStyle(document.documentElement);
  return {background: style.getPropertyValue("--background").trim(), accent: style.getPropertyValue("--accent").trim(),
          success: style.getPropertyValue("--stroke-success").trim(), danger: style.getPropertyValue("--cross-out").trim(),
          grid: document.body.dataset.grid, drawnOn: document.body.dataset.drawnOn, name: document.body.dataset.style};
"""
LOOK_LISTS = ("agent-context/instructions/direct.md", "skill/media-vibe-studio/SKILL.md", "internal/.claude/skills/media-vibe-studio/SKILL.md")


def _find_luminance(colour: str) -> float:
    """Give me a #rrggbb colour's relative luminance, the WCAG way."""

    channel_list = []
    for start in (1, 3, 5):
        value = int(colour[start:start + 2], 16) / 255
        channel_list.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)

    return 0.2126 * channel_list[0] + 0.7152 * channel_list[1] + 0.0722 * channel_list[2]


def _find_contrast(first: str,
                   second: str) -> float:
    """Give me the contrast ratio of two #rrggbb colours, from 1 to 21."""

    lighter, darker = sorted((_find_luminance(colour=first), _find_luminance(colour=second)), reverse=True)

    return (lighter + 0.05) / (darker + 0.05)


def test_the_neon_look_has_every_colour_a_look_needs_and_draws_clean_lines_on_a_grid():
    neon = theme.STYLES["neon"]
    dark = theme.STYLES["dark"]

    harness.check("neon names every colour the dark look names", set(dark) <= set(neon), str(set(dark) - set(neon)))
    harness.check("neon's colour words are the same five as every look's", set(neon["STYLE_STROKES"]) == set(dark["STYLE_STROKES"]),
                  str(neon["STYLE_STROKES"]))
    harness.check("neon has a faint grid like blueprint's", neon["GRID_SPACING"] == theme.STYLES["blueprint"]["GRID_SPACING"] > 0,
                  str(neon["GRID_SPACING"]))
    harness.check("neon's lines are not drawn on, so they stay clean", not neon.get("IS_DRAWN_ON", False), str(neon.get("IS_DRAWN_ON")))


def test_every_text_and_line_colour_of_neon_can_be_read_on_its_background():
    neon = theme.STYLES["neon"]
    background = neon["BACKGROUND"]
    node_fill = neon["NODE_FILL"]
    stroke_list = {**{f"style {name}": colour for name, colour in neon["STYLE_STROKES"].items() if name != "muted"},
                   "edge": neon["EDGE"], "accent": neon["ACCENT"], "cross-out": neon["CROSS_OUT"], "node outline": neon["NODE_STROKE"]}

    harness.check("body text on the background is easy to read", _find_contrast(first=neon["TEXT"], second=background) >= MIN_TEXT_CONTRAST,
                  str(_find_contrast(first=neon["TEXT"], second=background)))
    harness.check("body text inside a box is easy to read", _find_contrast(first=neon["TEXT"], second=node_fill) >= MIN_TEXT_CONTRAST,
                  str(_find_contrast(first=neon["TEXT"], second=node_fill)))
    harness.check("the quieter text is readable on the background and inside a box",
                  min(_find_contrast(first=neon["TEXT_MUTED"], second=background),
                      _find_contrast(first=neon["TEXT_MUTED"], second=node_fill)) >= MIN_MUTED_CONTRAST,
                  str([_find_contrast(first=neon["TEXT_MUTED"], second=background), _find_contrast(first=neon["TEXT_MUTED"], second=node_fill)]))
    for name, colour in stroke_list.items():
        harness.check(f"neon's {name} stands out from the background", _find_contrast(first=colour, second=background) >= MIN_LINE_CONTRAST,
                      f"{colour}: {_find_contrast(first=colour, second=background)}")


def test_every_place_that_lists_the_looks_names_neon():
    direction_style = DirectionRecord.model_fields["style"]
    schema = json.loads((config.PLAYBOOK_ROOT / "schemas" / "direction.schema.json").read_text(encoding="utf-8"))

    harness.check("the director's answer accepts the neon look", DirectionRecord(style="neon", cast=[], scenes=[]).style == "neon",
                  str(direction_style.annotation))
    harness.check("the director's answer schema on disk lists neon", "neon" in schema["properties"]["style"]["enum"],
                  str(schema["properties"]["style"]["enum"]))
    for relative_path in LOOK_LISTS:
        text = (config.PLAYBOOK_ROOT / relative_path).read_text(encoding="utf-8")
        harness.check(f"{relative_path} offers neon with a line on when it fits", "`neon`" in text and "retro" in text, relative_path)
    direct_text = (config.PLAYBOOK_ROOT / LOOK_LISTS[0]).read_text(encoding="utf-8")
    harness.check("the director is told when neon does not fit", "never for a calm lesson" in direct_text, "direct.md")
    look_card_text = (config.PLAYBOOK_ROOT / "studio" / "web" / "src" / "LookCards.jsx").read_text(encoding="utf-8")
    harness.check("the studio's look card says Neon arcade", 'neon: "Neon arcade"' in look_card_text, "LookCards.jsx")


def test_a_web_page_in_the_neon_look_draws_with_its_colours_and_its_grid():
    neon = {**theme.STYLES["neon"], "NAME": "neon", "HEADER": theme.STYLES["neon"]["TEXT"]}
    case = make_case(template="chapter", data={"label": "Part 2", "title": "Partitions", "subtitle": "how one topic is split across brokers"},
                     event_list=[(1, {"action": "show", "targets": ["card"]}), (2, {"action": "show", "targets": ["subtitle"]})],
                     script=PAGE_SCRIPT, style=neon)
    answer, = probe(case_list=[case])
    if not answer:
        return
    harness.check("the page's background is neon's", answer["background"].lower() == neon["BACKGROUND"], str(answer))
    harness.check("the page's highlight colour is neon's magenta", answer["accent"].lower() == neon["ACCENT"], str(answer))
    harness.check("the page's colour word success is neon's lime", answer["success"].lower() == neon["STYLE_STROKES"]["success"], str(answer))
    harness.check("the page's cross-out colour is neon's red", answer["danger"].lower() == neon["CROSS_OUT"], str(answer))
    harness.check("the page draws the grid and is not hand-drawn", answer["grid"] == "true" and answer["drawnOn"] == "false" and answer["name"] == "neon",
                  str(answer))
