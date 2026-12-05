"""The `arcade` look: a light candy arcade look for a video about games. Every place that lists the looks names it, its
colours can be read on its pale page, a web page opened in it draws with them (the pages take every colour from the look),
and its titles are set in the pixel font while the other looks keep their own."""

import json

from support import harness
from support.page_probe import make_case, probe, theme

import config
from schemas.direction_record import DirectionRecord

MIN_TEXT_CONTRAST = 7.0                                       # body text on the page, the AAA level
MIN_MUTED_CONTRAST = 4.5                                      # the quieter text (captions, group names), the AA level
MIN_LINE_CONTRAST = 3.0                                       # an outline or an arrow against the page
MIN_LIGHT_PAGE_LUMINANCE = 0.8                                # a light page, as a daylight look needs
ARCADE_VIOLET = "#5b3df5"                                     # the owner's arcade accent
GOOD_GREEN = "#0d664a"                                        # the owner's deep green for a good result
PAGE_SCRIPT = """
  const style = getComputedStyle(document.documentElement);
  const header = getComputedStyle(document.querySelector(".d2v-header"));
  return {background: style.getPropertyValue("--background").trim(), accent: style.getPropertyValue("--accent").trim(),
          success: style.getPropertyValue("--stroke-success").trim(), danger: style.getPropertyValue("--cross-out").trim(),
          grid: document.body.dataset.grid, drawnOn: document.body.dataset.drawnOn, name: document.body.dataset.style,
          headerFont: header.fontFamily, headerCase: header.textTransform, headerShadow: header.textShadow,
          headerSize: header.fontSize};
"""
LOOK_LISTS = ("agent-context/instructions/direct.md", "skill/media-vibe-studio/SKILL.md", "site/pages/what-a-video-can-show.md",
              "site/pages/how-it-works.md")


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


def test_the_arcade_look_is_a_light_page_with_the_arcade_violet_and_a_deep_green_and_draws_clean_lines_on_a_grid():
    arcade = theme.STYLES["arcade"]
    dark = theme.STYLES["dark"]

    harness.check("arcade names every colour the dark look names", set(dark) <= set(arcade), str(set(dark) - set(arcade)))
    harness.check("arcade's colour words are the same five as every look's", set(arcade["STYLE_STROKES"]) == set(dark["STYLE_STROKES"]),
                  str(arcade["STYLE_STROKES"]))
    harness.check("arcade's page is light", _find_luminance(colour=arcade["BACKGROUND"]) >= MIN_LIGHT_PAGE_LUMINANCE,
                  str(_find_luminance(colour=arcade["BACKGROUND"])))
    harness.check("arcade's boxes are white cards with a black edge", arcade["NODE_FILL"] == "#ffffff" and arcade["NODE_STROKE"] == "#111111",
                  f"{arcade['NODE_FILL']} {arcade['NODE_STROKE']}")
    harness.check("arcade's accent is the arcade violet", arcade["ACCENT"] == ARCADE_VIOLET, arcade["ACCENT"])
    harness.check("arcade's colour word success is the deep green of a good result", arcade["STYLE_STROKES"]["success"] == GOOD_GREEN,
                  arcade["STYLE_STROKES"]["success"])
    red, green, blue = (int(arcade["CROSS_OUT"][start:start + 2], 16) for start in (1, 3, 5))
    harness.check("arcade's cross-out colour is a red", red > 180 and green < 80 and blue < 100, arcade["CROSS_OUT"])
    harness.check("arcade has a faint grid like blueprint's", arcade["GRID_SPACING"] == theme.STYLES["blueprint"]["GRID_SPACING"] > 0,
                  str(arcade["GRID_SPACING"]))
    harness.check("arcade's lines are not drawn on, so they stay clean", not arcade.get("IS_DRAWN_ON", False), str(arcade.get("IS_DRAWN_ON")))
    harness.check("arcade is not a gold look", all(colour.lower() not in ("#facc15", "#fcd34d", "#fde047", "#ffd700")
                                                    for colour in (arcade["ACCENT"], *arcade["STYLE_STROKES"].values())),
                  str(arcade["STYLE_STROKES"]))


def test_every_text_and_line_colour_of_arcade_can_be_read_on_its_page():
    arcade = theme.STYLES["arcade"]
    background = arcade["BACKGROUND"]
    node_fill = arcade["NODE_FILL"]
    stroke_list = {**{f"style {name}": colour for name, colour in arcade["STYLE_STROKES"].items() if name != "muted"},
                   "edge": arcade["EDGE"], "accent": arcade["ACCENT"], "cross-out": arcade["CROSS_OUT"], "node outline": arcade["NODE_STROKE"]}

    harness.check("body text on the page is easy to read", _find_contrast(first=arcade["TEXT"], second=background) >= MIN_TEXT_CONTRAST,
                  str(_find_contrast(first=arcade["TEXT"], second=background)))
    harness.check("body text inside a box is easy to read", _find_contrast(first=arcade["TEXT"], second=node_fill) >= MIN_TEXT_CONTRAST,
                  str(_find_contrast(first=arcade["TEXT"], second=node_fill)))
    harness.check("the quieter text is readable on the page and inside a box",
                  min(_find_contrast(first=arcade["TEXT_MUTED"], second=background),
                      _find_contrast(first=arcade["TEXT_MUTED"], second=node_fill)) >= MIN_MUTED_CONTRAST,
                  str([_find_contrast(first=arcade["TEXT_MUTED"], second=background), _find_contrast(first=arcade["TEXT_MUTED"], second=node_fill)]))
    for name, colour in stroke_list.items():
        harness.check(f"arcade's {name} stands out from the page", _find_contrast(first=colour, second=background) >= MIN_LINE_CONTRAST,
                      f"{colour}: {_find_contrast(first=colour, second=background)}")


def test_every_place_that_lists_the_looks_names_arcade():
    schema = json.loads((config.PLAYBOOK_ROOT / "schemas" / "direction.schema.json").read_text(encoding="utf-8"))

    harness.check("the director's answer accepts the arcade look", DirectionRecord(style="arcade", cast=[], scenes=[]).style == "arcade",
                  str(DirectionRecord.model_fields["style"].annotation))
    harness.check("the director's answer schema on disk lists arcade", "arcade" in schema["properties"]["style"]["enum"],
                  str(schema["properties"]["style"]["enum"]))
    for relative_path in LOOK_LISTS:
        text = (config.PLAYBOOK_ROOT / relative_path).read_text(encoding="utf-8")
        harness.check(f"{relative_path} names the arcade look", "`arcade`" in text, relative_path)
    direct_text = (config.PLAYBOOK_ROOT / LOOK_LISTS[0]).read_text(encoding="utf-8")
    harness.check("the director is told arcade is for a video about games", "`arcade` (a light" in direct_text and "games" in direct_text,
                  "direct.md")
    harness.check("the director is told the look's colours of a good and a bad result", "deep green" in direct_text, "direct.md")
    harness.check("a request's director section names the arcade look", "arcade" in (config.PLAYBOOK_ROOT / "src" / "models" / "request_sections.py")
                  .read_text(encoding="utf-8"), "request_sections.py")
    export_text = (config.PLAYBOOK_ROOT / "studio" / "server" / "export_service.py").read_text(encoding="utf-8")
    harness.check("the studio's export lists arcade among the looks", 'STYLE_NAMES_NOTE = "dark, whiteboard, chalkboard, blueprint, neon or arcade"' in export_text,
                  "export_service.py")
    look_card_text = (config.PLAYBOOK_ROOT / "studio" / "web" / "src" / "LookCards.jsx").read_text(encoding="utf-8")
    harness.check("the studio's look card says Candy arcade", 'arcade: "Candy arcade"' in look_card_text, "LookCards.jsx")


def test_a_web_page_in_the_arcade_look_draws_with_its_colours_its_grid_and_a_pixel_title():
    arcade = {**theme.STYLES["arcade"], "NAME": "arcade", "HEADER": theme.STYLES["arcade"]["TEXT"]}
    blueprint = {**theme.STYLES["blueprint"], "NAME": "blueprint", "HEADER": theme.STYLES["blueprint"]["TEXT"]}
    page_data = {"label": "Part 2", "title": "Partitions", "subtitle": "how one topic is split across brokers"}
    event_list = [(1, {"action": "show", "targets": ["card"]}), (2, {"action": "show", "targets": ["subtitle"]})]
    case_list = [make_case(template="chapter", data=page_data, event_list=event_list, script=PAGE_SCRIPT, style=look)
                 for look in (arcade, blueprint)]
    answer, other = probe(case_list=case_list)
    if not answer or not other:
        return
    harness.check("the page's background is arcade's", answer["background"].lower() == arcade["BACKGROUND"], str(answer))
    harness.check("the page's highlight colour is the arcade violet", answer["accent"].lower() == ARCADE_VIOLET, str(answer))
    harness.check("the page's colour word success is the deep green", answer["success"].lower() == GOOD_GREEN, str(answer))
    harness.check("the page's cross-out colour is arcade's red", answer["danger"].lower() == arcade["CROSS_OUT"], str(answer))
    harness.check("the page draws the grid and is not hand-drawn", answer["grid"] == "true" and answer["drawnOn"] == "false" and answer["name"] == "arcade",
                  str(answer))
    harness.check("the scene title is set in the pixel font, in capitals", "Press Start 2P" in answer["headerFont"] and answer["headerCase"] == "uppercase",
                  str(answer))
    harness.check("the scene title has a hard black shadow with no blur", answer["headerShadow"] == "rgb(0, 0, 0) 3px 3px 0px",
                  answer["headerShadow"])
    harness.check("another look keeps the plain title", "Press Start 2P" not in other["headerFont"] and other["headerCase"] == "none"
                  and other["headerShadow"] == "none", str(other))


def test_a_tool_with_an_arcade_skin_draws_it_in_the_arcade_look_unless_its_scene_says_no():
    arcade = {**theme.STYLES["arcade"], "NAME": "arcade", "HEADER": theme.STYLES["arcade"]["TEXT"]}
    blueprint = {**theme.STYLES["blueprint"], "NAME": "blueprint", "HEADER": theme.STYLES["blueprint"]["TEXT"]}
    process = {"steps": [{"id": "ask", "title": "One prompt"}, {"id": "build", "title": "Build"}, {"id": "fix", "title": "Fix round"}]}
    event_list = [(1, {"action": "show", "targets": ["ask", "build", "fix"]})]
    script = """
      const card = document.querySelector(".pp-card");
      const box = getComputedStyle(card);
      return {skin: document.getElementById("stage").classList.contains("pp-arcade"), corner: box.borderTopLeftRadius,
              edge: box.borderTopColor, shadow: box.boxShadow};
    """
    case_list = [make_case(template="process_path", data=data, event_list=event_list, script=script, style=look)
                 for look, data in ((arcade, process), (arcade, {**process, "arcade": False}), (blueprint, process))]
    default_arcade, switched_off, other_look = probe(case_list=case_list)
    if not default_arcade or not switched_off or not other_look:
        return
    harness.check("in the arcade look the tool's cards have square corners, a black edge and a hard shadow",
                  default_arcade["skin"] and default_arcade["corner"] == "0px" and default_arcade["edge"] == "rgb(0, 0, 0)"
                  and default_arcade["shadow"].endswith("8px 8px 0px 0px"), str(default_arcade))
    harness.check("a scene that says arcade false keeps the plain cards", not switched_off["skin"] and switched_off["corner"] != "0px", str(switched_off))
    harness.check("another look keeps the plain cards", not other_look["skin"], str(other_look))
