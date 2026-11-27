"""A cast member's line icon, drawn in its colour; the diagram, the message chart and the row of cells all draw it."""

from __future__ import annotations

from manim import RIGHT, SVGMobject, VGroup, VMobject

ICON_STROKE_WIDTH = 3.5                                       # as thick as the part's outline
SIDE_ICON_HEIGHT = 0.5                                        # an icon beside a name inside a 0.8-0.85 tall box
SIDE_ICON_GAP = 0.15                                          # between that icon and the name


def build_icon(svg_path: str,
               color: str,
               height: float) -> VMobject:
    """A line icon in the part's colour: strokes only, no fill, `height` tall."""

    icon = SVGMobject(svg_path)
    icon.set_fill(opacity=0).set_stroke(color=color, width=ICON_STROKE_WIDTH)

    return icon.scale_to_fit_height(height)


def build_side_icon(svg_path: str,
                    color: str) -> VMobject:
    """The icon that stands left of a name in a one-line box."""

    return build_icon(svg_path, color, SIDE_ICON_HEIGHT)


def place_beside(icon: VMobject | None,
                 label: VMobject,
                 center: list[float] | object) -> VMobject:
    """Centre the name, with its icon on its left when it has one, on `center`; returns what was placed."""

    if icon is None:
        label.move_to(center)
        return label
    row = VGroup(icon, label).arrange(RIGHT, buff=SIDE_ICON_GAP)
    row.move_to(center)

    return row
