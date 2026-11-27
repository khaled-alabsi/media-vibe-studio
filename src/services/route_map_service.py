"""The route of a shorts video: the agenda's stops as a strip in the free space above the scene on the tall canvas, and a
marker on the stop the video is at, which slides to the next stop when the video goes on. The strip and the marker are
transparent pictures that the assembly lays over the video."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import config

FONT_FILE = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "fonts" / "Inter-SemiBold.ttf"
REFERENCE_WIDTH = 1080                                        # the sizes below are for this canvas width, scaled to the real one
# the owner found a 200 px strip in the screen's upper middle in the way ("on the extreme top and smaller a bit, it
# should not be annoying"): two thirds of that size, pinned near the screen's top edge
BAND_HEIGHT = 134
BAND_TOP = 12                                                 # from the screen's top edge
SIDE_MARGIN = 150
LINE_Y = 34                                                   # the route's line, inside the strip
DOT_RADIUS = 8
# a stop's name is 34 px at least on the 1080 px canvas: at 22 px, and at 16 px when a long name had to shrink to fit
# its space, it was about 20 px tall on a phone and could not be read
LABEL_PX = 34
LABEL_MAX_LINES = 2                                           # a stop's name in the strip: at most two lines
MIN_LABEL_PX = 16                                             # only a name too long for two lines of the whole strip shrinks
LABEL_OFFSET_Y = 14                                           # from the route's line to a name's first line
LABEL_LINE_STEP = 40                                          # from a name's first line to its second
LABEL_EDGE_PAD = 14                                           # a name's least space from the strip's ends
MARKER_SIZE = 38
TRANSITION_S = 0.6                                            # the marker's slide to the next stop
MIN_ROUTE_STOPS = 3                                           # fewer stops get no strip
BAND_COLOR = (15, 23, 42, 190)
LINE_COLOR = (148, 163, 184, 255)
DOT_COLOR = (148, 163, 184, 255)
LABEL_COLOR = (241, 245, 249, 255)
MARKER_COLOR = (245, 165, 36, 255)                            # the amber of the program's icons


@dataclass(frozen=True)
class RouteLabelItem:
    """One stop's name as a transparent picture the size of the strip, shown from `start_seconds` to `end_seconds`
    (None: to the end of the video)."""

    path: Path
    start_seconds: float
    end_seconds: float | None


@dataclass(frozen=True)
class RouteOverlayResult:
    """The pictures of the route, where they go on the canvas and the marker's path over time. When every stop's name
    fits at full size beside the others, they are in the strip and `label_picture_list` is empty; otherwise the strip
    has no names and each stop's name is its own picture, shown while the video is at that stop."""

    map_path: Path
    marker_path: Path
    band_top: int
    marker_top: int
    marker_x_expression: str            # ffmpeg: the marker's left edge at time `t`
    start_seconds: float                # the route shows from the first stop's first scene on
    label_picture_list: list[RouteLabelItem] = field(default_factory=list)


def _wrap_by_width(draw: ImageDraw.ImageDraw,
                   label: str,
                   font: ImageFont.FreeTypeFont,
                   max_width: float) -> list[str]:
    lines: list[str] = []
    for word in label.split():
        candidate = f"{lines[-1]} {word}" if lines else word
        if lines and draw.textlength(candidate, font=font) <= max_width:
            lines[-1] = candidate
        else:
            lines.append(word)

    return lines


def _fit_label(draw: ImageDraw.ImageDraw,
               label: str,
               font_px: int,
               max_width: float) -> tuple[list[str], ImageFont.FreeTypeFont]:
    """Give me a stop's name in the lines and the font it fits in: as wide as the space between two stops, at most two
    lines, the font made smaller a step at a time until it fits; no word is ever dropped."""

    # A name wrapped at a fixed 11 characters and cut to two lines lost its last word ("The Critical Path" showed
    # "The Critical").
    size = font_px
    while True:
        font = ImageFont.truetype(str(FONT_FILE), size=size)
        lines = _wrap_by_width(draw=draw, label=label, font=font, max_width=max_width)
        if len(lines) <= LABEL_MAX_LINES or size <= MIN_LABEL_PX:
            return lines, font
        size -= 2


def _draw_stop_label(draw: ImageDraw.ImageDraw,
                     lines: list[str],
                     font: ImageFont.FreeTypeFont,
                     x: float,
                     line_y: float,
                     scale: float,
                     band_edges: tuple[float, float]) -> None:
    """Draw a stop's name under its dot at `x`, one line under the other, kept inside the strip's `band_edges`: the first
    and the last stop's name, centred on their dot, ran into its ends."""

    band_left, band_right = band_edges
    for number, line in enumerate(lines):
        box = draw.textbbox((0, 0), line, font=font)
        text_width = box[2] - box[0]
        text_x = min(max(x - text_width / 2, band_left + LABEL_EDGE_PAD * scale),
                     band_right - LABEL_EDGE_PAD * scale - text_width)
        text_y = line_y + LABEL_OFFSET_Y * scale + number * LABEL_LINE_STEP * scale
        draw.text(xy=(text_x, text_y), text=line, font=font, fill=LABEL_COLOR)


def build_route_overlay(stops: list[dict],
                        placed: list[dict],
                        canvas: tuple[int, int],
                        scene_top: int,
                        work_dir: Path) -> RouteOverlayResult | None:
    """Give me the route's pictures and marker path for the stops of the agenda (each a `label` and the `scenes` it
    covers) over the placed scenes; None when the agenda has fewer than three stops or a stop's scene is not in the
    video."""

    # two stops are two parts, not a route: the agenda shows them as two numbered cards, and a strip of two dots on top
    # of every scene told the viewer nothing (the owner: "if only two parts ... no need for this roadmap design")
    if len(stops) < MIN_ROUTE_STOPS:
        return None
    start_by_slug = {item["slug"]: item["start"] for item in placed if "agendaReturn" not in item}
    if any(not stop.get("scenes") or stop["scenes"][0] not in start_by_slug for stop in stops):
        return None
    scale = canvas[0] / REFERENCE_WIDTH
    width, band_height = canvas[0], round(BAND_HEIGHT * scale)
    band_top = round(BAND_TOP * scale)                        # over the scene, which fills the screen
    left, right = SIDE_MARGIN * scale, width - SIDE_MARGIN * scale
    stop_x_list = [left + index * (right - left) / (len(stops) - 1) for index in range(len(stops))]
    line_y = LINE_Y * scale
    strip = Image.new("RGBA", (width, band_height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(strip)
    band_left, band_right = SIDE_MARGIN * scale / 3, width - SIDE_MARGIN * scale / 3
    draw.rounded_rectangle([band_left, 0, band_right, band_height - 1], radius=round(24 * scale), fill=BAND_COLOR)
    draw.line([left, line_y, right, line_y], fill=LINE_COLOR, width=max(2, round(5 * scale)))
    for x in stop_x_list:
        radius = DOT_RADIUS * scale
        draw.ellipse([x - radius, line_y - radius, x + radius, line_y + radius], fill=DOT_COLOR)
    start_list = [start_by_slug[stop["scenes"][0]] for stop in stops]
    work_dir.mkdir(parents=True, exist_ok=True)
    band_edges = (band_left, band_right)
    # every name at the full size beside the others in two lines at most: all in the strip; else (a name made smaller
    # was about 20 px tall on a phone) the strip holds no name and each stop's name, as wide as the whole strip, is its
    # own picture while the video is at that stop
    full_size = round(LABEL_PX * scale)
    full_font = ImageFont.truetype(str(FONT_FILE), size=full_size)
    side_by_side_width = 0.9 * (stop_x_list[1] - stop_x_list[0])
    is_every_name_fitting = all(len(_wrap_by_width(draw=draw, label=str(stop["label"]), font=full_font,
                                                   max_width=side_by_side_width)) <= LABEL_MAX_LINES
                                for stop in stops)
    label_picture_list: list[RouteLabelItem] = []
    if is_every_name_fitting:
        for x, stop in zip(stop_x_list, stops):
            lines, label_font = _fit_label(draw=draw, label=str(stop["label"]), font_px=full_size,
                                           max_width=side_by_side_width)
            _draw_stop_label(draw=draw, lines=lines, font=label_font, x=x, line_y=line_y, scale=scale,
                             band_edges=band_edges)
    else:
        whole_width = band_right - band_left - 2 * LABEL_EDGE_PAD * scale
        for index, (x, stop) in enumerate(zip(stop_x_list, stops)):
            label_strip = Image.new("RGBA", (width, band_height), (0, 0, 0, 0))
            label_draw = ImageDraw.Draw(label_strip)
            lines, label_font = _fit_label(draw=label_draw, label=str(stop["label"]), font_px=full_size,
                                           max_width=whole_width)
            _draw_stop_label(draw=label_draw, lines=lines, font=label_font, x=x, line_y=line_y, scale=scale,
                             band_edges=band_edges)
            label_path = work_dir / f"route-label-{index + 1}.png"
            label_strip.save(label_path)
            end_seconds = start_list[index + 1] if index + 1 < len(stops) else None
            label_picture_list.append(RouteLabelItem(path=label_path, start_seconds=start_list[index],
                                                     end_seconds=end_seconds))
    map_path = work_dir / "route-map.png"
    strip.save(map_path)
    marker_size = round(MARKER_SIZE * scale)
    marker = Image.new("RGBA", (marker_size, marker_size), (0, 0, 0, 0))
    ImageDraw.Draw(marker).ellipse([0, 0, marker_size - 1, marker_size - 1], outline=MARKER_COLOR,
                                   width=max(3, round(8 * scale)))
    marker_path = work_dir / "route-marker.png"
    marker.save(marker_path)

    return RouteOverlayResult(map_path=map_path, marker_path=marker_path, band_top=band_top,
                              marker_top=round(band_top + line_y - marker_size / 2),
                              marker_x_expression=_build_marker_x_expression(stop_x_list, start_list, marker_size),
                              start_seconds=start_list[0], label_picture_list=label_picture_list)


def _build_marker_x_expression(stop_x_list: list[float],
                               start_list: list[float],
                               marker_size: float) -> str:
    """Give me the marker's left edge as an ffmpeg expression of `t`: on a stop until the next stop's scene starts, then
    sliding to it over `TRANSITION_S`. Written from the first stop on, each stop's branch wrapping the later ones."""

    half = marker_size / 2
    left = [x - half for x in stop_x_list]
    expression = f"{left[-1]:.1f}"
    for index in range(len(left) - 1, 0, -1):
        start = start_list[index]
        slide = f"{left[index - 1]:.1f}+({left[index] - left[index - 1]:.1f})*(t-{start:.3f})/{TRANSITION_S}"
        expression = f"if(lt(t,{start:.3f}),{left[index - 1]:.1f},if(lt(t,{start + TRANSITION_S:.3f}),{slide},{expression}))"

    return expression
