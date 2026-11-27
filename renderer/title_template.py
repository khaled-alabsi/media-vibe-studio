"""A title card: the video's or a section's title, a subtitle under it, and an accent rule between them."""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, Animation, Circle, Create, FadeIn, ImageMobject, Line, Rectangle,
                   RoundedRectangle, VGroup, Write, interpolate_color)

import text_factory
import theme
from base_scene import TimelineScene

BACKDROP_VEIL_OPACITY = 0.72                                 # how much of the background colour lies over a photo
OPENING_VEIL_OPACITY = 0.12                                  # over the video's opening picture, which is seen on its own first
# a panel of the background colour behind the title's words over a photo: under the veil alone, the grey subtitle on
# a bright wall (round 10's "laptop on desk") was hard to read
SCRIM_OPACITY = 0.85
SCRIM_PADDING = 0.45                                         # the panel's margin around the words
CREDIT_PADDING = 0.08                                        # the credit panel's margin around its words
RULE_HALF_WIDTH = 2.5                                        # the accent rule under the title, 5 units wide
TITLE_MAX_WIDTH = 12.0                                       # a title wraps before it reaches the frame edges
TEXT_TARGETS = ("title", "rule", "subtitle")                 # the targets whose first showing brings the panel in
DRAWN_BACKDROP = "drawn"                                     # `backdrop`: the video's own colours, when no picture came
# the drawn backdrop's soft discs: (x, y) as shares of the frame's half width and half height, radius as a share of
# its height, the colour's place in the style's outline colours; large and faint, so the words stand clear over them
BACKDROP_DISCS = ((-0.78, 0.62, 0.55, 0), (0.82, -0.58, 0.62, 1), (0.55, 0.78, 0.30, 2), (-0.62, -0.74, 0.34, 3))
BACKDROP_DISC_OPACITY = 0.16
# the grid page, the lesson opening the owner accepted (demo 7, `temp/split-opening/bg_axes.py`): a dark blue to dark
# violet page, a faint grid whose lines go from blue to violet, every fifth line a little brighter
GRID_BACKDROP = "grid"
GRID_PAGE_TOP = "#121a30"                                    # the page's colour at the top: dark blue
GRID_PAGE_BOTTOM = "#28163c"                                 # the page's colour at the bottom: dark violet
GRID_LINE_START = "#468cff"                                  # a grid line's colour at the page's top or left edge
GRID_LINE_END = "#be5aff"                                    # its colour at the bottom or right edge
GRID_STEP_SHARE = 60 / 1080                                  # the grid's square, as a share of the frame's width
GRID_LINE_OPACITY = 0.09                                     # an ordinary grid line
GRID_STRONG_LINE_OPACITY = 0.16                              # every fifth grid line
GRID_STRONG_EVERY = 5
GRID_LINE_WIDTH = 1.5
GRID_TITLE_COLOUR = "#ffffff"                                # the title on the grid page
GRID_ACCENT_COLOUR = "#ffd65a"                               # its underline and its subtitle
# the `axes` motif: three 3D axes turning slowly under the title, coloured points drifting between them (the demo's
# numbers): its centre as a share of the frame's height from the top, its size as a share of the frame's width
AXES_MOTIF = "axes"
AXES_CENTRE_DOWN_SHARE = 0.86
AXES_SCALE_SHARE = 230 / 1080
AXES_LENGTH = 1.3                                            # an axis's length, in the motif's own units
AXES_TILT = 0.45                                             # how far the axes lean toward the viewer, in radians
AXES_START_ANGLE = 0.6                                       # the turn at the first frame, in radians
AXES_TURN_SPEED = 0.12                                       # radians a second
AXES_DEPTH = 4.0                                             # the viewer's distance: a point nearer is drawn larger
AXES_COLOURS = ("#ff6e6e", "#6ee696", "#78aaff")            # the three axes
POINT_COLOURS = ("#ffd65a", "#ff78c8", "#78e6ff", "#b4ff8c", "#ffa05a")   # the drifting points
POINT_SPREAD = 0.9                                           # how far a point drifts from the centre, motif units
POINT_SEED = 7                                               # the demo's seed: the same drift in every video
POINT_RADIUS_SHARE = 16 / 1080                               # a point's radius at depth 1, a share of the frame's width
AXIS_WIDTH = 7
HALO_OPACITY = 0.25                                          # the soft glow round each point and axis tip
STEM_OPACITY = 0.3                                           # the thin line from a point down to the floor


class TitleScene(TimelineScene):
    """Objects: `title`, `subtitle` (when given) and `rule`; over a photo or a drawn backdrop, a panel behind them that
    comes in with the first of them. `isShownAtStart` puts the words on screen from the first frame: the animations kept for
    an opening picture that never came are not left empty."""

    has_header = False

    def build_objects(self, data: dict) -> None:
        self.scrim = None
        self.backdrop_parts = []
        is_grid = data.get("backdrop") == GRID_BACKDROP
        title_colour, accent_colour, subtitle_colour = GRID_TITLE_COLOUR, GRID_ACCENT_COLOUR, GRID_ACCENT_COLOUR
        if not is_grid:
            title_colour, accent_colour, subtitle_colour = None, theme.ACCENT, theme.TEXT_MUTED
        if data.get("image"):
            self._add_backdrop(data["image"], data.get("credit", ""), is_opening=bool(data.get("opening")))
        elif data.get("backdrop") == DRAWN_BACKDROP:
            self._add_drawn_backdrop()
        elif is_grid:
            self._add_grid_backdrop()
            if data.get("motif") == AXES_MOTIF:
                self._add_axes_motif()
        # as every template wraps: wrapped at the wide frame's 12 units in a tall frame 8.3 wide, a 40-character
        # subtitle stayed one line and ran off both edges
        max_width = theme.fit_width(TITLE_MAX_WIDTH)
        title = text_factory.build_wrapped_text(data["title"], "title", theme.TITLE_SIZE, max_width,
                                                color=title_colour, weight="BOLD")
        title.move_to([0, 0.7, 0])
        self.objects["title"] = title
        # in a tall frame the rule is no wider than the title: 5 units wide, it was the card's widest part and kept the
        # fit from growing a title of short lines to the screen's height
        rule_half = min(RULE_HALF_WIDTH, title.width / 2) if theme.is_tall_frame() else RULE_HALF_WIDTH
        rule = Line([-rule_half, 0, 0], [rule_half, 0, 0], color=accent_colour, stroke_width=6)
        # a wrapped title's lines start at its left edge, so the rule and the subtitle start there too
        rule.next_to(title, DOWN, buff=0.45).align_to(title, LEFT)
        self.objects["rule"] = rule
        if data.get("subtitle"):
            subtitle = text_factory.build_wrapped_text(data["subtitle"], "subtitle", theme.BODY_SIZE, max_width,
                                                       color=subtitle_colour)
            subtitle.next_to(rule, DOWN, buff=0.45).align_to(title, LEFT)
            self.objects["subtitle"] = subtitle
        # centred as one block: a subtitle wider than a short title started at the title's left edge and ran past the
        # frame's right one ("Binary search" over a 1,457 px subtitle ended at x 2,020)
        block = VGroup(*self.objects.values())
        block.shift([-block.get_center()[0], 0, 0])
        if data.get("image") or data.get("backdrop") == DRAWN_BACKDROP:
            scrim = RoundedRectangle(corner_radius=0.2, width=block.width + 2 * SCRIM_PADDING,
                                     height=block.height + 2 * SCRIM_PADDING, stroke_width=0)
            scrim.set_fill(theme.BACKGROUND, opacity=SCRIM_OPACITY).move_to(block.get_center())
            self.scrim = scrim
        if data.get("isShownAtStart"):
            self.add(*([self.scrim] if self.scrim is not None else []), *self.objects.values())

    def _add_grid_backdrop(self) -> None:
        """The grid page under the title, filling the frame from the first frame on: a dark blue to dark violet page
        and a faint grid whose lines go from blue to violet."""

        half_width, half_height = theme.FRAME_WIDTH / 2, theme.FRAME_HEIGHT / 2
        page = Rectangle(width=theme.FRAME_WIDTH, height=theme.FRAME_HEIGHT, stroke_width=0)
        page.set_fill([GRID_PAGE_TOP, GRID_PAGE_BOTTOM], opacity=1).set_sheen_direction(DOWN)
        step = GRID_STEP_SHARE * theme.FRAME_WIDTH
        line_group = VGroup()
        column_count = round(theme.FRAME_WIDTH / step)
        for number in range(column_count + 1):
            x = -half_width + number * step
            colour = interpolate_color(GRID_LINE_START, GRID_LINE_END, number / column_count)
            opacity = GRID_STRONG_LINE_OPACITY if number % GRID_STRONG_EVERY == 0 else GRID_LINE_OPACITY
            line_group.add(Line([x, -half_height, 0], [x, half_height, 0]).set_stroke(colour, width=GRID_LINE_WIDTH,
                                                                                      opacity=opacity))
        row_count = round(theme.FRAME_HEIGHT / step)
        for number in range(row_count + 1):
            y = half_height - number * step
            colour = interpolate_color(GRID_LINE_START, GRID_LINE_END, number / row_count)
            opacity = GRID_STRONG_LINE_OPACITY if number % GRID_STRONG_EVERY == 0 else GRID_LINE_OPACITY
            line_group.add(Line([-half_width, y, 0], [half_width, y, 0]).set_stroke(colour, width=GRID_LINE_WIDTH,
                                                                                    opacity=opacity))
        self.add(page, line_group)
        # the fit moves and grows them with the view, as it does a photo, and measures only the title's words
        self.backdrop_parts += [page, line_group]

    def _add_axes_motif(self) -> None:
        """Three 3D axes under the title, turning slowly, with coloured points drifting between them: the moving
        drawing of a maths opening. It moves on every frame, held pauses included."""

        rng = np.random.default_rng(POINT_SEED)
        self.point_phase_array = rng.uniform(0, 2 * np.pi, (len(POINT_COLOURS), 3))
        self.point_speed_array = rng.uniform(0.25, 0.6, (len(POINT_COLOURS), 3))
        self.motif_seconds = 0.0
        self.has_motion = True
        self.base_view = ([0.0, 0.0, 0.0], theme.FRAME_WIDTH)  # the scene sets it after the build; the fit may change it
        motif = VGroup()
        for colour in AXES_COLOURS:
            motif.add(Line([0, 0, 0], [1, 0, 0]).set_stroke(colour, width=AXIS_WIDTH, opacity=0.9))
        for colour in (*AXES_COLOURS, *POINT_COLOURS):
            motif.add(Circle(radius=1, stroke_width=0).set_fill(colour, opacity=HALO_OPACITY))
            motif.add(Circle(radius=1, stroke_width=0).set_fill(colour, opacity=1))
        for colour in POINT_COLOURS:
            motif.add(Line([0, 0, 0], [0, -1, 0]).set_stroke(colour, width=2, opacity=STEM_OPACITY))
        self._place_axes_motif(motif)
        motif.add_updater(self._advance_axes_motif)
        self.add(motif)
        self.backdrop_parts.append(motif)

    def _advance_axes_motif(self,
                            motif: VGroup,
                            dt: float) -> None:
        self.motif_seconds += dt
        self._place_axes_motif(motif)

    def _project_motif_points(self,
                              point_array: np.ndarray) -> np.ndarray:
        """Give me the frame's point (x, y in units, and the depth's size factor) of each motif point, turned by the
        motif's clock, leaned toward the viewer, and moved and grown with the view the fit chose."""

        angle = AXES_START_ANGLE + self.motif_seconds * AXES_TURN_SPEED
        turn = np.array([[np.cos(angle), 0, np.sin(angle)], [0, 1, 0], [-np.sin(angle), 0, np.cos(angle)]])
        lean = np.array([[1, 0, 0], [0, np.cos(AXES_TILT), -np.sin(AXES_TILT)], [0, np.sin(AXES_TILT), np.cos(AXES_TILT)]])
        turned_array = point_array @ turn.T @ lean.T
        depth_array = AXES_DEPTH / (AXES_DEPTH + turned_array[:, 2])
        scale = AXES_SCALE_SHARE * theme.FRAME_WIDTH
        centre_y = theme.FRAME_HEIGHT / 2 - AXES_CENTRE_DOWN_SHARE * theme.FRAME_HEIGHT
        view_centre, view_width = self.base_view
        view_zoom = view_width / theme.FRAME_WIDTH                # the fit's view: the backdrop grows and moves with it
        x_array = view_centre[0] + view_zoom * turned_array[:, 0] * scale * depth_array
        y_array = view_centre[1] + view_zoom * (centre_y + turned_array[:, 1] * scale * depth_array)

        return np.stack([x_array, y_array, depth_array * view_zoom], axis=1)

    def _place_axes_motif(self,
                          motif: VGroup) -> None:
        """Put each piece of the motif where its axis or point stands at the motif's clock."""

        axis_count = len(AXES_COLOURS)
        position_array = POINT_SPREAD * np.sin(self.point_phase_array + self.point_speed_array * self.motif_seconds)
        position_array[:, 1] = np.abs(position_array[:, 1])                 # the points stay above the floor
        tip_array = AXES_LENGTH * np.eye(axis_count)
        projected = self._project_motif_points(np.vstack([np.zeros((1, 3)), tip_array, position_array]))
        origin, tip_list, point_list = projected[0], projected[1:1 + axis_count], projected[1 + axis_count:]
        radius_unit = POINT_RADIUS_SHARE * theme.FRAME_WIDTH
        for number, tip in enumerate(tip_list):
            motif[number].put_start_and_end_on([origin[0], origin[1], 0], [tip[0], tip[1], 0])
        dot_list = [*tip_list, *point_list]
        for number, (x, y, size) in enumerate(dot_list):
            radius = radius_unit * size * (0.6 if number < axis_count else 1.0)
            halo, dot = motif[axis_count + 2 * number], motif[axis_count + 2 * number + 1]
            halo.set_width(4 * radius).move_to([x, y, 0])
            dot.set_width(2 * radius).move_to([x, y, 0])
        stem_start = axis_count + 2 * len(dot_list)
        for number, (x, y, _) in enumerate(point_list):
            motif[stem_start + number].put_start_and_end_on([x, y, 0], [x, min(y - 0.01, origin[1]), 0])

    def _add_drawn_backdrop(self) -> None:
        """Large faint discs of the style's own colours over its background, filling the frame from the first frame
        on: the opening when no picture could be drawn or found."""

        colour_list = [*theme.STYLE_STROKES.values(), theme.ACCENT]
        for x_share, y_share, radius_share, colour_index in BACKDROP_DISCS:
            disc = Circle(radius=radius_share * theme.FRAME_HEIGHT, stroke_width=0)
            disc.set_fill(colour_list[colour_index % len(colour_list)], opacity=BACKDROP_DISC_OPACITY)
            disc.move_to([x_share * theme.FRAME_WIDTH / 2, y_share * theme.FRAME_HEIGHT / 2, 0])
            self.add(disc)
            # the fit moves and grows them with the view as it does a photo: counted as the card's content, they made
            # the card fit above the opening presenter as a small box whose subtitle was 16 px tall
            self.backdrop_parts.append(disc)

    def _add_backdrop(self, image_path: str, credit: str, is_opening: bool = False) -> None:
        """A photo filling the whole frame from the first frame on, under a veil of the background colour so the
        title stays readable, with its credit in the corner. The video's opening picture has a light veil: it is
        looked at for several animations before the title comes, and the title's own panel keeps the words readable."""

        photo = ImageMobject(image_path)
        photo.scale(max(theme.FRAME_WIDTH / photo.width, theme.FRAME_HEIGHT / photo.height))
        veil = Rectangle(width=theme.FRAME_WIDTH, height=theme.FRAME_HEIGHT, stroke_width=0)
        veil.set_fill(theme.BACKGROUND, opacity=OPENING_VEIL_OPACITY if is_opening else BACKDROP_VEIL_OPACITY)
        self.add(photo, veil)
        if credit:
            label = text_factory.build_text(credit, "credit:backdrop", theme.SMALL_SIZE, theme.TEXT_MUTED)
            label.to_corner(DOWN + RIGHT, buff=0.3)
            # a panel under the credit: on a light part of a photo the grey words alone could not be read
            panel = RoundedRectangle(corner_radius=0.08, width=label.width + 2 * CREDIT_PADDING,
                                     height=label.height + 2 * CREDIT_PADDING, stroke_width=0)
            panel.set_fill(theme.BACKGROUND, opacity=SCRIM_OPACITY).move_to(label.get_center())
            self.add(panel, label)

    def on_show(self, event: dict) -> list[Animation]:
        animations = []
        # the panel comes in first, so the words written over it lie on top
        if self.scrim is not None and not self.is_on_screen(self.scrim) and set(event["targets"]) & set(TEXT_TARGETS):
            animations.append(FadeIn(self.scrim))
        for target, mobject in zip(event["targets"], self.find_objects(event["targets"])):
            if self.is_on_screen(mobject):
                continue
            animations.append(Create(mobject) if target == "rule" else Write(mobject))

        return animations
