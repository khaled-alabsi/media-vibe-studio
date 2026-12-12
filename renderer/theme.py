"""The one look every scene shares: colours, the font, text sizes and the screen regions, in Manim units."""

from __future__ import annotations

from pathlib import Path

CODE_FONT = "Menlo"                                           # the code template's monospace face (macOS's own)
FONT_FAMILY = "Inter"                                        # OFL font registered from FONT_DIR, never a system font
FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "downloaded" / "fonts"
FONT_FILES = ("Inter-Regular.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf")  # what `fetch-assets` downloads

BACKGROUND = "#0f172a"                                        # slate-900, the dark theme of the plan
TEXT = "#e2e8f0"                                              # slate-200, body text
TEXT_MUTED = "#94a3b8"                                        # slate-400, captions and secondary labels
NODE_FILL = "#1e293b"                                         # slate-800, inside of a box
NODE_STROKE = "#38bdf8"                                       # sky-400, the outline of a box
GROUP_STROKE = "#64748b"                                      # slate-500, the dashed outline of a group
EDGE = "#94a3b8"                                              # slate-400, arrows
CROSS_OUT = "#f87171"                                         # red-400, the line across a removed part
ACCENT = "#facc15"                                           # yellow-400, highlight and travelling tokens
STYLE_STROKES = {                                             # a node's `style` -> its outline colour
    "primary": "#38bdf8",                                     # sky-400
    "secondary": "#a78bfa",                                   # violet-400
    "success": "#4ade80",                                     # green-400
    "warning": "#fb923c",                                     # orange-400
    "muted": "#64748b",                                       # slate-500
}

FRAME_WIDTH = 14.222222                                       # Manim's default frame at 16:9 (frame height 8)
FRAME_HEIGHT = 8.0                                            # Manim's default frame height
HEADER_Y = 3.45                                               # the scene title's centre line
HEADER_SIZE = 30                                              # Manim font size of the scene title
CONTENT_TOP = 2.95                                            # content lives between these two lines
CONTENT_BOTTOM = -3.15                                        # ...leaving the bottom strip for captions
CONTENT_HALF_WIDTH = 6.6                                      # content x runs from -6.6 to 6.6
HEADER_MAX_WIDTH = 2 * CONTENT_HALF_WIDTH                     # the scene title wraps at this width (set_frame)
TITLE_LEFT_MARGIN = 0.6                                       # the title starts this far from the frame's left edge
CAPTION_Y = -3.6                                              # the caption strip's centre line
CAPTION_SIZE = 26                                             # Manim font size of a caption
LABEL_SIZE = 28                                               # Manim font size of a node label
SMALL_SIZE = 22                                               # Manim font size of an edge label or a cell
TITLE_SIZE = 64                                               # Manim font size of a title card's title
BODY_SIZE = 34                                                # Manim font size of a bullet or a card's body

DEFAULT_EVENT_SECONDS = 0.8                                   # one event's motion when the spec gives none
MIN_EVENT_SECONDS = 0.25                                      # an event is never squeezed below this
TAIL_FADE_SECONDS = 0.5                                       # the scene's closing fade-out, inside the audio tail


# The looks a video can have, chosen once for the whole video by the director. `dark` is the values above; each other
# style replaces the colours, so every template draws in it without knowing it exists.
IS_DRAWN_ON = False                                           # parts are drawn on, line by line, as a marker would
GRID_SPACING = 0.0                                           # a graph-paper grid's square side; 0 draws none
STYLES = {
    "dark": {"BACKGROUND": BACKGROUND, "TEXT": TEXT, "TEXT_MUTED": TEXT_MUTED, "NODE_FILL": NODE_FILL,
             "NODE_STROKE": NODE_STROKE, "GROUP_STROKE": GROUP_STROKE, "EDGE": EDGE, "ACCENT": ACCENT,
             "CROSS_OUT": CROSS_OUT, "STYLE_STROKES": dict(STYLE_STROKES), "GRID_SPACING": 0.0},
    # a film's black: pure near-black with no blue in it, white and warm grey lines, an old-gold for what matters, for a
    # video told in photos and film (a person's life), so its cards and screens match the black of its film reel
    "black": {"BACKGROUND": "#0a0a0a", "TEXT": "#f2f2f0", "TEXT_MUTED": "#a8a6a1", "NODE_FILL": "#161616",
              "NODE_STROKE": "#d8d4cc", "GROUP_STROKE": "#5c5a56", "EDGE": "#bdbab3", "ACCENT": "#c9a14a",
              "CROSS_OUT": "#e46a5f", "GRID_SPACING": 0.0,
              "STYLE_STROKES": {"primary": "#d8d4cc", "secondary": "#c9a14a", "success": "#8fbf7a",
                                "warning": "#d99a4e", "muted": "#5c5a56"}},
    # an engineer's drawing: deep blue paper with a faint grid, white lines, a warm yellow for what matters
    "blueprint": {"BACKGROUND": "#0d3b66", "TEXT": "#f8fafc", "TEXT_MUTED": "#bcd4ec", "NODE_FILL": "#0d3b66",
                  "NODE_STROKE": "#f8fafc", "GROUP_STROKE": "#7fa7cf", "EDGE": "#e2ecf7", "ACCENT": "#fcd34d",
                  "CROSS_OUT": "#fca5a5", "GRID_SPACING": 0.5, "IS_DRAWN_ON": True,
                  "STYLE_STROKES": {"primary": "#f8fafc", "secondary": "#93c5fd", "success": "#86efac",
                                    "warning": "#fcd34d", "muted": "#7fa7cf"}},
    # cream paper, black marker, a red pen for what matters
    # boxes are drawn on the paper, not stuck on it as white cards: their fill is the paper's own colour
    "whiteboard": {"BACKGROUND": "#f7f3e8", "TEXT": "#111827", "TEXT_MUTED": "#57534e", "NODE_FILL": "#f7f3e8",
                   "NODE_STROKE": "#111827", "GROUP_STROKE": "#a8a29e", "EDGE": "#111827", "ACCENT": "#dc2626",
                   "CROSS_OUT": "#dc2626", "IS_DRAWN_ON": True,
                   "STYLE_STROKES": {"primary": "#1f2937", "secondary": "#1d4ed8", "success": "#15803d",
                                     "warning": "#c2410c", "muted": "#a8a29e"}},
    # a school board: dark green slate, chalk-white lines, yellow chalk for what matters
    "chalkboard": {"BACKGROUND": "#1f3a2e", "TEXT": "#f1f5f0", "TEXT_MUTED": "#b7c7bc", "NODE_FILL": "#244537",
                   "NODE_STROKE": "#f1f5f0", "GROUP_STROKE": "#8fa898", "EDGE": "#dfe7e1", "ACCENT": "#fde047",
                   "CROSS_OUT": "#fca5a5", "IS_DRAWN_ON": True,
                   "STYLE_STROKES": {"primary": "#f1f5f0", "secondary": "#93c5fd", "success": "#86efac",
                                     "warning": "#fdba74", "muted": "#8fa898"}},
    # a retro arcade at night: near-black blue with a faint cyan grid, cyan lines, magenta for what matters; lines are
    # clean (not drawn on) so the colours read as light
    "neon": {"BACKGROUND": "#0a0a14", "TEXT": "#e6faff", "TEXT_MUTED": "#8aa4b8", "NODE_FILL": "#12121f",
             "NODE_STROKE": "#22e3ff", "GROUP_STROKE": "#3b4a66", "EDGE": "#7dd3fc", "ACCENT": "#ff3fa4",
             "CROSS_OUT": "#ff5c5c", "GRID_SPACING": 0.5,
             "STYLE_STROKES": {"primary": "#22e3ff", "secondary": "#ff3fa4", "success": "#a3ff3f",
                               "warning": "#ffb020", "muted": "#4b5b77"}},
    # a candy arcade by daylight, for a video about games: a pale lavender page with a faint violet grid, white cards with
    # a black edge, arcade violet for what matters, deep green for a good result, red for a bad one; lines are clean
    "arcade": {"BACKGROUND": "#f5f2ff", "TEXT": "#16122b", "TEXT_MUTED": "#4b4566", "NODE_FILL": "#ffffff",
               "NODE_STROKE": "#111111", "GROUP_STROKE": "#8b84a8", "EDGE": "#16122b", "ACCENT": "#5b3df5",
               "CROSS_OUT": "#d6283d", "GRID_SPACING": 0.5,
               "STYLE_STROKES": {"primary": "#5b3df5", "secondary": "#d6267f", "success": "#0d664a",
                                 "warning": "#c25a00", "muted": "#8b84a8"}},
}


CONTENT_SIDE_MARGIN = 0.51                                    # the wide frame's margin: content half width 6.6 of 7.11
TALL_SIDE_MARGIN = 0.7                                        # a tall frame's margin, 122 px: the Shorts player's buttons cover the right edge
TALL_FRAME_WIDTH = 11.0                                      # a frame narrower than this (in units) is a tall one
WIDE_CONTENT_WIDTH = 13.2                                    # the wide frame's content width, 2 x 6.6
WIDE_CONTENT_TOP, WIDE_CONTENT_BOTTOM, WIDE_HEADER_Y, WIDE_FRAME_HEIGHT = CONTENT_TOP, CONTENT_BOTTOM, HEADER_Y, FRAME_HEIGHT
# a tall scene fills the whole 1080 x 1920 screen, with the route strip over its top 150 px and the captions over its
# rows from 1640: its title sits under the strip and its content between them, all set in pixels from the frame's top.
# It keeps 175 px a unit, the scale the templates' text was tuned for: at Manim's usual 8 units a 1920 px frame gave
# 240 px a unit, every text 37% larger in a frame 4.5 units wide, and a list wrapped one word a line
TALL_PX_PER_UNIT = 175.0
TALL_HEADER_CENTRE_PX = 290
TALL_CONTENT_TOP_PX = 340
TALL_CONTENT_BOTTOM_PX = 1500                                # the Shorts player's channel and title cover the bottom 420 px
# the part of the frame the presenter stands over, as (left, right, top, bottom) in units; None in a scene without her
PRESENTER_BOX: tuple[float, float, float, float] | None = None


def set_frame(width_px: int,
              height_px: int,
              presenter_box: dict | None = None,
              presenter_face: dict | None = None,
              character_faces: dict | None = None) -> None:
    """Fit the frame's measures to the video's pixels: the frame is always 8 units high, so a tall scene (1080 x 1920)
    is 4.5 units wide, not 14.22, its content area that much narrower and set between the route strip and the
    captions that lie over it. A wide frame keeps the values above. `presenter_box` is the part of the frame, in
    pixels, the presenter stands over (the timeline's `presenterBox`). `presenter_face` is her small round face at the
    tall frame's top right (the timeline's `presenterFace`): the content area starts under it and the title ends
    before it. `character_faces` are the big faces of the characters who speak in a tall scene (the timeline's
    `characterFaces`): the content area starts under them too, whichever is lower."""

    global FRAME_WIDTH, FRAME_HEIGHT, CONTENT_HALF_WIDTH, CONTENT_TOP, CONTENT_BOTTOM, HEADER_Y, PRESENTER_BOX
    global HEADER_MAX_WIDTH
    is_tall = width_px < height_px
    FRAME_HEIGHT = height_px / TALL_PX_PER_UNIT if is_tall else WIDE_FRAME_HEIGHT
    FRAME_WIDTH = FRAME_HEIGHT * width_px / height_px
    CONTENT_HALF_WIDTH = FRAME_WIDTH / 2 - (TALL_SIDE_MARGIN if is_tall else CONTENT_SIDE_MARGIN)
    HEADER_MAX_WIDTH = 2 * CONTENT_HALF_WIDTH
    if is_tall:
        top_y = FRAME_HEIGHT / 2                              # a row's y is the frame's top less its pixels in units
        HEADER_Y = top_y - TALL_HEADER_CENTRE_PX / TALL_PX_PER_UNIT
        content_top_px = presenter_face["contentTop"] if presenter_face else TALL_CONTENT_TOP_PX
        if character_faces:
            content_top_px = max(content_top_px, character_faces["contentTop"])
        CONTENT_TOP = top_y - content_top_px / TALL_PX_PER_UNIT
        CONTENT_BOTTOM = top_y - TALL_CONTENT_BOTTOM_PX / TALL_PX_PER_UNIT
        if presenter_face:                                    # the title starts 0.6 units in and ends before her face
            HEADER_MAX_WIDTH = presenter_face["titleRight"] / TALL_PX_PER_UNIT - TITLE_LEFT_MARGIN
    else:
        HEADER_Y, CONTENT_TOP, CONTENT_BOTTOM = WIDE_HEADER_Y, WIDE_CONTENT_TOP, WIDE_CONTENT_BOTTOM
    PRESENTER_BOX = None
    if presenter_box:
        units_per_px = FRAME_WIDTH / width_px                 # a pixel's row and column, as x and y from the centre
        PRESENTER_BOX = (presenter_box["left"] * units_per_px - FRAME_WIDTH / 2,
                         presenter_box["right"] * units_per_px - FRAME_WIDTH / 2,
                         FRAME_HEIGHT / 2 - presenter_box["top"] * units_per_px,
                         FRAME_HEIGHT / 2 - presenter_box["bottom"] * units_per_px)


def list_free_areas(area_top: float) -> list[tuple[float, float, float, float]]:
    """Give me the parts of the content area (from `area_top` down) where content may stand, as (left, right, top,
    bottom) in units: the whole area in a scene without a presenter, else the area above, below, left and right of
    her box, each that has room."""

    whole = (-CONTENT_HALF_WIDTH, CONTENT_HALF_WIDTH, area_top, CONTENT_BOTTOM)
    if PRESENTER_BOX is None:
        return [whole]
    box_left, box_right, box_top, box_bottom = PRESENTER_BOX
    is_box_in_area = (box_left < whole[1] and box_right > whole[0] and box_top > whole[3] and box_bottom < whole[2])
    if not is_box_in_area:
        return [whole]
    side_list = [(whole[0], whole[1], whole[2], max(whole[3], box_top)),      # above her
                 (whole[0], whole[1], min(whole[2], box_bottom), whole[3]),   # below her
                 (whole[0], min(whole[1], box_left), whole[2], whole[3]),     # left of her
                 (max(whole[0], box_right), whole[1], whole[2], whole[3])]    # right of her

    return [side for side in side_list if side[1] > side[0] and side[2] > side[3]]


def is_tall_frame() -> bool:
    """Say whether this scene's frame is tall (1080 x 1920), where a layout built side by side has no room."""

    return FRAME_WIDTH < TALL_FRAME_WIDTH


def fit_width(wide_width: float) -> float:
    """Give me a width laid out for the wide frame's content (13.2 units) as it is in this frame: the same share of
    the content's width, so a template's 11.5 unit wrap is 6.3 units in a tall frame."""

    return wide_width * 2 * CONTENT_HALF_WIDTH / WIDE_CONTENT_WIDTH


def apply_style(name: str | None) -> None:
    """Make every colour above the named style's; an unknown or missing name keeps `dark`."""

    for key, value in STYLES.get(name or "dark", STYLES["dark"]).items():
        globals()[key] = dict(value) if isinstance(value, dict) else value


def find_header_colour() -> str:
    """Give me the colour of the scene title, the same in a Manim scene and on a web page: the look's text colour."""

    return TEXT


def find_style_stroke(style: str | None) -> str:
    """Give me the outline colour for a node style, the primary colour when none is named."""

    return STYLE_STROKES.get(style or "primary", NODE_STROKE)
