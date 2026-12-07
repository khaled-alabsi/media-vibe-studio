"""Play a compiled timeline: each event starts at the second render_entry placed it inside its animation, frame-exact."""

from __future__ import annotations

from manim import (DOWN, LEFT, ORIGIN, RIGHT, UP, Animation, Create, DrawBorderThenFill, FadeIn, FadeOut, Group, Line,
                   Mobject, MovingCameraScene, VGroup, VMobject)
from manim import Wait
import numpy as np

import layout_probe
import play_times
import text_factory
import theme

FOCUS_PADDING = 1.35                                          # a focused region fills 1/1.35 of the frame
GRID_OPACITY = 0.25                                           # a style's graph-paper grid stays in the background
CROSS_OUT_OPACITY = 0.6                                    # a crossed-out part stays readable, but faint
CROSS_OUT_MIN_HALF_HEIGHT = 0.3                               # an arrow is crossed by a slanted line, not along it
CROSS_OUT_STROKE_WIDTH = 6                                   # the red line drawn across it
CAPTION_CLEAR_SECONDS = 0.4                                  # a stale caption's fade-out in an animation with no events
MIN_FOCUS_WIDTH = 4.0                                        # never zoom closer than 4 units across
MAX_TALL_FIT_ZOOM = 2.0                                      # a tall scene's small content is drawn at most twice its size
MIN_TALL_FIT_ZOOM = 1.05                                     # content that nearly fills its area is left as it is
NO_HEADER_TOP_ABOVE_HEADER_Y = 0.2                           # a headerless scene's area starts this far above the header line
TALL_FIT_PADDING = 1.05                                      # fitted content keeps a margin: the first line met the title
TALL_HANG_MAX_PX = 70                                        # a tall frame's content starts at most this far under its area's top
BESIDE_CIRCLE_MIN_GAIN = 1.04                                # the fit beside the presenter's circle is used when it shows the drawing this much larger
BESIDE_CIRCLE_ZOOM_STEP = 0.02                               # that fit tries smaller zooms in steps of this
MIN_MEASURED_SIZE = 0.01                                    # a flat thing (a line) is measured this thick, never 0


def _choose_area(width: float,
                 height: float,
                 area_list: list[tuple[float, float, float, float]]) -> tuple[float, float, float, float]:
    """Give me the area of `area_list` that shows a thing `width` by `height` largest."""

    width, height = max(width, MIN_MEASURED_SIZE), max(height, MIN_MEASURED_SIZE)

    return max(area_list, key=lambda area: min((area[1] - area[0]) / width, (area[2] - area[3]) / height))


class TimelineScene(MovingCameraScene):
    """The base every template builds on: objects by id, animations, header, caption, highlight, focus."""

    timeline: dict = {}                                       # set by render_entry before the render starts
    has_header: bool = True                                   # a title card turns its header off
    has_motion: bool = False                                  # a template whose backdrop moves on every frame

    # STEP A: the parts a template fills in

    def build_objects(self, data: dict) -> None:
        raise NotImplementedError

    # STEP B: the timeline loop

    def construct(self):
        self.fps = int(self.timeline["fps"])
        self.frames_done = 0
        self.objects: dict[str, Mobject] = {}
        self.outline_colors: dict[str, tuple[str, float]] = {}
        self.highlighted: list[str] = []
        self.caption: Mobject | None = None
        self.layout_snapshots: list[dict] = []
        self.event_snapshots: list[dict] = []                 # the texts inside each animation, as each event ends
        self.play_recorder = play_times.PlayRecorder(fps=self.fps, duration_s=float(self.timeline["duration"]))
        self.animation_times: dict = {}                       # when each event really played, filled once rendered
        self.camera.background_color = theme.BACKGROUND
        if theme.GRID_SPACING:
            self._add_grid(theme.GRID_SPACING)
        if self.has_header and self.timeline.get("title"):
            self._add_header(self.timeline["title"])
        before_build = {id(mobject) for mobject in self.mobjects}
        self.build_objects(self.timeline["data"])
        # what the template put on the scene itself (a chart's baseline, its unit words), beside its named objects
        self.built_extras = [mobject for mobject in self.mobjects if id(mobject) not in before_build]
        self.base_view = ([0.0, 0.0, 0.0], theme.FRAME_WIDTH)
        if theme.is_tall_frame() or theme.PRESENTER_BOX is not None:
            self._fit_view_to_content()
        for animation in self.timeline["animations"]:
            self._play_animation(animation)
            self.layout_snapshots.append(layout_probe.capture_animation(self, animation["index"]))
        self._finish(float(self.timeline["duration"]))
        self.animation_times = self.play_recorder.build_document(scene_end_s=self.time)

    def _count_frames(self, seconds: float) -> int:
        return max(0, round(seconds * self.fps))

    def _advance(self, animations: list[Animation], frame_count: int) -> None:
        if frame_count <= 0:
            return
        # Manim draws an animation as ceil(run_time * fps) frames, and 23 / 30 * 30 can come out a hair over 23: one
        # frame more than counted, so five short events made a scene 5 frames longer than its narration. A still
        # pause is drawn as int(run_time * fps) frames instead. Half a frame less, and half a frame more for the
        # pause (always drawn as a still: nothing moves while it holds), land on exactly frame_count either way.
        if animations:
            self.play(*animations, run_time=(frame_count - 0.5) / self.fps)
        else:
            # a frozen pause draws one still for the whole wait: a moving backdrop (a title's turning axes) would stop
            self.play(Wait(run_time=(frame_count + 0.5) / self.fps, frozen_frame=not self.has_motion))
        self.frames_done += frame_count

    def _wait_until(self, seconds: float) -> None:
        self._advance([], self._count_frames(seconds) - self.frames_done)

    def _add_grid(self, spacing: float) -> None:
        """A faint square grid over the whole frame, under everything, for a style drawn on graph paper."""

        lines = VGroup()
        half_width, half_height = theme.FRAME_WIDTH / 2, theme.FRAME_HEIGHT / 2
        x = -half_width
        while x <= half_width:
            lines.add(Line([x, -half_height, 0], [x, half_height, 0]))
            x += spacing
        y = -half_height
        while y <= half_height:
            lines.add(Line([-half_width, y, 0], [half_width, y, 0]))
            y += spacing
        lines.set_stroke(theme.GROUP_STROKE, width=1, opacity=GRID_OPACITY)
        self.add(lines)

    def _group_by_start_frame(self, events: list[dict]) -> list[tuple[int, list[dict]]]:
        """Give me the events in groups that start on the same frame, each with that frame, in time order."""

        group_list: list[tuple[int, list[dict]]] = []
        for event in events:
            start_frame = self._count_frames(float(event["start"]))
            if group_list and group_list[-1][0] == start_frame:
                group_list[-1][1].append(event)
            else:
                group_list.append((start_frame, [event]))

        return group_list

    def _play_animation(self, animation: dict) -> None:
        # each event starts where render_entry placed it (event_timing.py): an animation's events spread across its words in
        # their order. They once played one after another from the animation's start, 0.8 s each, so an animation naming two steps
        # showed the second long before its words. A caption comes with the animation, so it never trails the picture.
        animation_events = [event for event in self.timeline["events"] if event["animation"] == animation["index"]]
        events = sorted(animation_events, key=lambda event: float(event["start"]))
        self._wait_until(float(animation["start"]))
        self.play_recorder.begin_animation(index=animation["index"], narration_start_s=float(animation["start"]),
                                           narration_end_s=float(animation["end"]))
        end_frame = self._count_frames(float(animation["end"]))
        # a caption belongs to the animation that showed it: a later animation with no caption of its own clears it, or it
        # stays on screen through narration it no longer matches
        # a speech bubble belongs to its animation too: the next animation clears every one, and says anew what it says
        clear_caption = [FadeOut(bubble) for bubble in self.__dict__.get("animation_bubbles", [])]
        self.animation_bubbles = []
        has_caption = any(event["action"] == "caption" for event in events)
        if self.caption is not None and not has_caption:
            clear_caption.append(FadeOut(self.caption))
            self.caption = None
        group_list = self._group_by_start_frame(events=events)
        first_frame = group_list[0][0] if group_list else end_frame
        if clear_caption and first_frame > self.frames_done:
            # nothing starts with the animation: the stale caption leaves on its own, before the first event
            room_frames = first_frame - self.frames_done if group_list else (end_frame - self.frames_done) // 2
            self._advance(clear_caption, min(self._count_frames(CAPTION_CLEAR_SECONDS), room_frames))
            clear_caption = []
        for position, (start_frame, group) in enumerate(group_list):
            self._advance([], start_frame - self.frames_done)
            animations = [manim_animation for event in group
                          for manim_animation in self.animate_event(event)] + clear_caption
            clear_caption = []
            # an event's motion lasts its `seconds` (0.8 s when none), and never past the next event's start
            next_frame = group_list[position + 1][0] if position + 1 < len(group_list) else end_frame
            requested = max(float(event.get("seconds") or theme.DEFAULT_EVENT_SECONDS) for event in group)
            requested_frames = self._count_frames(max(theme.MIN_EVENT_SECONDS, requested))
            play_start_s = self.time                          # the scene's own clock, not the frame count this class keeps
            self._advance(animations, max(1, min(requested_frames, next_frame - self.frames_done)))
            self.play_recorder.record_play(event_list=group, start_s=play_start_s, end_s=self.time)
            # the picture this event left, held until the next one starts: two texts drawn over each other there
            # passed every check, which read only the animation's end (the last event's picture is that animation-end snapshot)
            if position + 1 < len(group_list):
                self.record_event_snapshot(animation_index=animation["index"])

    def record_event_snapshot(self, animation_index: int) -> None:
        """Note where every visible text sits now, inside the animation, for the overlap check."""

        self.event_snapshots.append(layout_probe.capture_animation(self, animation_index))

    def _finish(self, duration: float) -> None:
        """Hold the last picture until the narration's tail, then fade out in the scene's last frames."""

        target_frames = self._count_frames(duration)
        fade_frames = min(self._count_frames(theme.TAIL_FADE_SECONDS), target_frames - self.frames_done)
        self._advance([], target_frames - fade_frames - self.frames_done)
        visible = [mobject for mobject in self.mobjects if mobject is not self.camera.frame]
        if visible and fade_frames > 0:
            self._advance([FadeOut(*visible)], fade_frames)
        self._advance([], target_frames - self.frames_done)

    # STEP C: what every template can do

    def animate_event(self, event: dict) -> list[Animation]:
        handler = getattr(self, f"on_{event['action']}", None)
        if handler is None:
            raise ValueError(f"template {type(self).__name__} has no action {event['action']!r}")

        return handler(event)

    def find_objects(self, targets: list[str]) -> list[Mobject]:
        missing = [target for target in targets if target not in self.objects]
        if missing:
            raise KeyError(f"unknown target(s) {missing}; known: {sorted(self.objects)}")

        return [self.objects[target] for target in targets]

    def is_on_screen(self, mobject: Mobject) -> bool:
        """Say whether this object is drawn already, on its own or as part of a bigger one (a cell of a row)."""

        return any(mobject in top.get_family() for top in self.mobjects)

    def on_show(self, event: dict) -> list[Animation]:
        hidden = [mobject for mobject in self.find_objects(event["targets"]) if not self.is_on_screen(mobject)]

        return [self.appear(mobject, FadeIn(mobject, shift=0.15 * UP)) for mobject in hidden]

    def appear(self, mobject: Mobject, plain: Animation) -> Animation:
        """How a part comes on screen: in a marker style (whiteboard, chalkboard, blueprint) its lines are drawn on,
        then filled, as a hand would draw it; otherwise the template's own entrance, `plain`."""

        if theme.IS_DRAWN_ON and isinstance(mobject, VMobject):
            return DrawBorderThenFill(mobject)

        return plain

    def on_hide(self, event: dict) -> list[Animation]:
        return [FadeOut(mobject) for mobject in self.find_objects(event["targets"])]

    def _restore(self, target: str) -> Animation:
        mobject = self.objects[target]
        color, width = self.outline_colors[target]
        outline = getattr(mobject, "d2v_outline", None)
        if outline is not None:
            return outline.animate.set_stroke(color=color, width=width)

        return mobject.animate.set_color(color)

    def _emphasise(self, target: str) -> Animation:
        mobject = self.find_objects([target])[0]
        outline = getattr(mobject, "d2v_outline", None)
        if outline is not None:
            self.outline_colors.setdefault(target, (outline.get_stroke_color(), outline.get_stroke_width()))
            return outline.animate.set_stroke(color=theme.ACCENT, width=7)
        self.outline_colors.setdefault(target, (mobject.get_color(), 0.0))

        return mobject.animate.set_color(theme.ACCENT)

    def on_cross_out(self, event: dict) -> list[Animation]:
        """Show a part as removed or wrong: a red line drawn across it, corner to corner, and the part dimmed."""

        animations = []
        for mobject in self.find_objects(event["targets"]):
            # across the part's own outline (a participant's box, not its lifeline), and never flatter than a box
            outline = getattr(mobject, "d2v_outline", None) or mobject
            center, half_width = outline.get_center(), outline.width / 2
            half_height = max(outline.height / 2, CROSS_OUT_MIN_HALF_HEIGHT)
            strike = Line(center + [-half_width, -half_height, 0], center + [half_width, half_height, 0],
                          color=theme.CROSS_OUT, stroke_width=CROSS_OUT_STROKE_WIDTH)
            # fade keeps a line icon's empty fill empty; set_opacity would fill it
            animations += [mobject.animate.fade(1 - CROSS_OUT_OPACITY), Create(strike)]

        return animations

    def on_highlight(self, event: dict) -> list[Animation]:
        """Emphasise the targets; whatever the previous highlight emphasised goes back to its own colour."""

        animations = [self._restore(target) for target in self.highlighted if target not in event["targets"]]
        animations += [self._emphasise(target) for target in event["targets"] if target not in self.highlighted]
        self.highlighted = list(event["targets"])

        return animations

    def on_focus(self, event: dict) -> list[Animation]:
        """Zoom so the targets fill the content area under the header, never the strip the header is pinned to."""

        center, width = self.find_focus_view(region=VGroup(*self.find_objects(event["targets"])))

        return [self.camera.frame.animate.move_to(center).set(width=width)]

    def find_focus_view(self, region: Mobject) -> tuple[np.ndarray, float]:
        """Give me the camera's centre and width that make `region` fill the content area under the header."""

        # with a presenter, the targets fill the free part beside her that shows them largest
        area_left, area_right, area_top, area_bottom = _choose_area(width=region.width,
                                                                    height=region.height,
                                                                    area_list=theme.list_free_areas(theme.CONTENT_TOP))
        content_width_share = (area_right - area_left) / theme.FRAME_WIDTH
        content_height_share = (area_top - area_bottom) / theme.FRAME_HEIGHT
        width = max(region.width * FOCUS_PADDING / content_width_share,
                    region.height * FOCUS_PADDING / content_height_share * theme.FRAME_WIDTH / theme.FRAME_HEIGHT,
                    MIN_FOCUS_WIDTH)
        ratio = width / theme.FRAME_WIDTH
        content_center_x = (area_left + area_right) / 2
        content_center_y = (area_top + area_bottom) / 2
        center = region.get_center() - [content_center_x * ratio, content_center_y * ratio, 0]

        return center, width

    def on_reset_view(self, event: dict) -> list[Animation]:
        center, width = self.base_view

        return [self.camera.frame.animate.move_to(center).set(width=width)]

    def _fit_view_to_content(self) -> None:
        """In a tall frame, zoom so the scene's objects fill the content area under the title: a template laid out at
        its own size left small content in the middle of the tall screen, a band a phone showed as not tall. With a
        presenter, in either frame, the objects are moved into the free part beside her that shows them largest."""

        # the named objects and everything else the template added, but a backdrop the size of the frame: measured by
        # its named bars only, a chart's unit words under its baseline were zoomed under the captions (row 1591)
        built_list = getattr(self, "built_extras", [])
        # a template's own backdrop pieces (a title's drawn discs) count as backdrop too, whatever their size
        backdrop_part_list = getattr(self, "backdrop_parts", [])
        backdrop_list = [mobject for mobject in built_list
                         if (mobject.width >= 0.9 * theme.FRAME_WIDTH and mobject.height >= 0.9 * theme.FRAME_HEIGHT)
                         or any(mobject is part for part in backdrop_part_list)]
        extras = [mobject for mobject in built_list if not any(mobject is backdrop for backdrop in backdrop_list)]
        content = Group(*self.objects.values(), *extras)
        if not self.objects or content.width <= 0 or content.height <= 0:
            return
        # a scene with no header (a title card) may use the header's rows as well, under the route strip
        area_top = theme.CONTENT_TOP if self.has_header else theme.HEADER_Y + NO_HEADER_TOP_ABOVE_HEADER_Y
        area_list = theme.list_free_areas(area_top)
        # a wide scene is only made smaller, to clear the presenter: its templates are laid out for its own size
        is_tall = theme.is_tall_frame()
        max_zoom = MAX_TALL_FIT_ZOOM if is_tall else 1.0
        area_left, area_right, area_top, area_bottom = _choose_area(width=content.width,
                                                                    height=content.height,
                                                                    area_list=area_list)
        zoom = min((area_right - area_left) / content.width, (area_top - area_bottom) / content.height,
                   max_zoom) / TALL_FIT_PADDING
        # a tall drawing beside a presenter may reach down past her box's top when its own parts keep clear of her
        # circle (her box less its corners): centred in the whole content area, or pushed to one of its sides
        beside_circle = None
        if is_tall and theme.PRESENTER_BOX is not None and len(area_list) > 0 and area_list[0] != self._whole_area(area_top):
            beside_circle = self._find_view_beside_circle(content=content, area_top=area_top, max_zoom=max_zoom,
                                                          min_zoom=zoom * BESIDE_CIRCLE_MIN_GAIN)
        # content already inside the area at about its size is left as it is; content running over the route strip or
        # the captions is brought into the area, shrunk when it is larger: a four-line title centred on the frame's
        # middle ended at row 1579, under the captions that start at row 1540
        is_inside_area = any(content.get_left()[0] >= left - 0.01 and content.get_right()[0] <= right + 0.01
                             and content.get_top()[1] <= top + 0.01 and content.get_bottom()[1] >= bottom - 0.01
                             for left, right, top, bottom in area_list)
        is_left_as_is = beside_circle is None and is_inside_area and (zoom <= MIN_TALL_FIT_ZOOM or not is_tall)
        # content left at its size still hangs under a tall frame's title: it moves up to start TALL_HANG_MAX_PX under
        # the area's top (with a presenter the template's own place beside her stays)
        hang_move = 0.0
        if is_tall and theme.PRESENTER_BOX is None:
            hang_move = area_top - TALL_HANG_MAX_PX / theme.TALL_PX_PER_UNIT - content.get_top()[1]
        if is_left_as_is and hang_move <= 0:
            return
        if is_left_as_is:
            zoom = 1.0
            area_center_x = content.get_center()[0]
            area_center_y = content.get_center()[1] + hang_move
        elif beside_circle is not None:
            zoom, area_center_x, area_center_y = beside_circle
        else:
            area_center_x = (area_left + area_right) / 2
            # a tall frame hangs the content under its title: the slack over and under it is not split evenly, the
            # content starts at most TALL_HANG_MAX_PX under the area's top, so title and drawing stand as one picture
            slack_above = (area_top - area_bottom - zoom * content.height) / 2
            if is_tall:
                slack_above = min(slack_above, TALL_HANG_MAX_PX / theme.TALL_PX_PER_UNIT)
            area_center_y = area_top - max(slack_above, 0) - zoom * content.height / 2
        width = theme.FRAME_WIDTH / zoom
        center = content.get_center() - [area_center_x / zoom, area_center_y / zoom, 0]
        self.camera.frame.move_to(center).set(width=width)
        self.base_view = (list(center), width)
        # a backdrop drawn to cover the frame moves and grows with the view, so it still covers the whole screen: left
        # where it was drawn, the moved view showed past a title's photo, a cream strip under it to the screen's bottom
        for backdrop in backdrop_list:
            backdrop.scale(1 / zoom, about_point=ORIGIN).shift(center)

    @staticmethod
    def _whole_area(area_top: float) -> tuple[float, float, float, float]:
        """The content area without a presenter, as (left, right, top, bottom) in units."""

        return -theme.CONTENT_HALF_WIDTH, theme.CONTENT_HALF_WIDTH, area_top, theme.CONTENT_BOTTOM

    def _find_view_beside_circle(self,
                                 content: Group,
                                 area_top: float,
                                 max_zoom: float,
                                 min_zoom: float) -> tuple[float, float, float] | None:
        """Give me the largest zoom (not under `min_zoom`) at which the content, centred in the whole content area or
        pushed to its left or right side, keeps every drawn part clear of the presenter's circle, as (zoom, where the
        content's centre lands across, where it lands down) in units; None when no zoom does."""

        area_left, area_right, area_top, area_bottom = self._whole_area(area_top)
        box_left, box_right, box_top, box_bottom = theme.PRESENTER_BOX
        circle_x, circle_y = (box_left + box_right) / 2, (box_top + box_bottom) / 2
        radius = min(box_right - box_left, box_top - box_bottom) / 2
        content_x, content_y = content.get_center()[0], content.get_center()[1]
        part_list = [(part.get_left()[0] - content_x, part.get_right()[0] - content_x,
                      part.get_bottom()[1] - content_y, part.get_top()[1] - content_y)
                     for part in content.get_family() if not part.submobjects and part.get_num_points() > 0]
        zoom = min((area_right - area_left) / content.width, (area_top - area_bottom) / content.height,
                   max_zoom) / TALL_FIT_PADDING
        landing_y = (area_top + area_bottom) / 2
        while zoom >= min_zoom:
            half_width = zoom * content.width / 2
            for landing_x in (0.0, area_right - half_width, area_left + half_width):
                is_clear = True
                for left, right, bottom, top in part_list:
                    near_x = min(max(circle_x, landing_x + zoom * left), landing_x + zoom * right)
                    near_y = min(max(circle_y, landing_y + zoom * bottom), landing_y + zoom * top)
                    if (near_x - circle_x) ** 2 + (near_y - circle_y) ** 2 < radius ** 2:
                        is_clear = False
                        break
                if is_clear:
                    return zoom, landing_x, landing_y
            zoom -= BESIDE_CIRCLE_ZOOM_STEP

        return None

    def on_caption(self, event: dict) -> list[Animation]:
        caption = text_factory.build_text(event["text"], "caption", theme.CAPTION_SIZE, theme.TEXT_MUTED,
                                          max_width=2 * theme.CONTENT_HALF_WIDTH)
        self._pin_to_frame(caption, [0, theme.CAPTION_Y, 0])
        animations = [FadeIn(caption)]
        if self.caption is not None:
            animations.append(FadeOut(self.caption))
        self.caption = caption

        return animations

    # STEP D: header and caption stay put on screen when the camera zooms

    def _pin_to_frame(self, mobject: Mobject, offset: list[float]) -> None:
        base_width = mobject.width
        frame = self.camera.frame

        def follow(pinned: Mobject) -> None:
            ratio = frame.width / theme.FRAME_WIDTH
            pinned.set(width=base_width * ratio)
            pinned.move_to(frame.get_center() + [offset[0] * ratio, offset[1] * ratio, 0])

        mobject.add_updater(follow)
        follow(mobject)

    def _add_header(self, title: str) -> None:
        header = text_factory.build_text(title, "header", theme.HEADER_SIZE, theme.find_header_colour(),
                                         weight="SEMIBOLD", max_width=theme.HEADER_MAX_WIDTH)
        header.to_edge(LEFT, buff=theme.TITLE_LEFT_MARGIN)
        offset_x = header.get_center()[0]
        self._pin_to_frame(header, [offset_x, theme.HEADER_Y, 0])
        self.add(header)
