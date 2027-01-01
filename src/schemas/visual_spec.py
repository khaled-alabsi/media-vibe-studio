"""What the storyboarder returns for one scene: the template, what it draws, and the events of every animation."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

import config
from schemas.outline_record import VisualKind

MANIM_ACTIONS = ("show", "hide", "highlight", "cross_out", "focus", "reset_view", "caption", "connect", "send", "append",
                 "move_pointer", "read", "write", "transform", "box", "plot", "trace", "set_value", "say", "mark",
                 "flag")
# a web template's actions are read from its contract file
Action = Literal[tuple(dict.fromkeys(MANIM_ACTIONS + config.WEB_TEMPLATE_ACTIONS))]
NodeStyle = Literal["primary", "secondary", "success", "warning", "muted"]


class SpecEvent(BaseModel):
    """One thing that happens on screen. Only the fields its action uses are filled."""

    model_config = ConfigDict(populate_by_name=True)

    action: Action
    targets: list[str | int | float | None] = Field(default_factory=list,
                                                    description="ids the action applies to; a web template's action "
                                                                "may take numbers or null, as its catalogue entry says")
    from_id: str | None = Field(default=None, alias="from", description="send/append: where a token starts")
    to: str | None = Field(default=None, description="send/read: where a token ends")
    label: str | None = Field(default=None, description="send/append/move_pointer: text on the token or cell; "
                                                        "set_value: the value shown on the box's corner")
    text: str | None = Field(default=None, description="caption: the words, at most 60 characters; say: the words "
                                                       "in the speech bubble, at most 40 characters")
    row: str | None = Field(default=None, description="append/read: the row id")
    index: int | None = Field(default=None, description="move_pointer/read: the cell index, from 0")
    pointer: str | None = Field(default=None, description="move_pointer: the pointer id")
    message: str | None = Field(default=None, description="send in a sequence diagram: the message id m1, m2...")
    function: str | None = Field(default=None, description="trace: the function id")
    x_from: float | None = Field(default=None, description="trace: start x")
    x_to: float | None = Field(default=None, description="trace: end x")
    seconds: float | None = Field(default=None, description="how long the motion takes; the animation's time decides")
    step: float | None = Field(default=None, description="a web tool's action that brings parts in one by one (dots, "
                                                         "items, circles): the gap in seconds between one part and "
                                                         "the next; left out, the tool's own gap")
    at: float | None = Field(default=None, description="optional: when the event starts, as a share of its animation's "
                                                       "speaking time, from 0 (the start) to below 1, e.g. 0.6 when "
                                                       "its words come at three fifths; without it the animation's events "
                                                       "are spread evenly in their order")
    jump_to: float | None = Field(default=None, ge=0,
                                  description="screen_recording `play`: the second of the recording it jumps to before it "
                                              "plays on; left out, it plays on from where the recording stands. footage_mix "
                                              "`cut`: the second of the clip on screen it jumps on to")
    how: Literal["fade", "slide", "zoom_through"] | None = Field(
        default=None, description="footage_mix `show` and `insert`: how the item comes in over the one before: a quarter "
                                  "second crossfade, a slide, or the old one flying past as it fades; left out, fade")
    place: Literal["beside", "top_left"] | None = Field(
        default=None, description="spotlight_photo `label`: where the caption stands: `top_left` a tag in the top left "
                                  "corner, the same tag the other place tools draw; left out, beside the part in the low "
                                  "or high band")
    number: int | None = Field(default=None, ge=1, le=3,
                               description="stat_blocks `focus`: the number (1 to 3) the frame marks; left out, all")
    part: Literal["title", "size"] | None = Field(default=None,
                                                  description="pc_build and laptop_xray `label`: the block's name or its size; left out, both")
    until: int | None = Field(default=None, ge=1,
                              description="chalkboard `mark`: the number of the animation at whose end the chalk wipes the "
                                          "ring or the second line off; left out, it stays until the scene ends "
                                          "(and on, in the scenes after it)")
    trace: Literal["underline", "circle"] | None = Field(default=None,
                                                         description="chalkboard `point`: how the laser's dot marks "
                                                                     "its target: `underline` sweeps it to and fro "
                                                                     "along a line under the target, `circle` takes it "
                                                                     "all the way round the target; left out, the "
                                                                     "board underlines a line of text and circles "
                                                                     "anything else, and the dot never rests on the "
                                                                     "target")
    style: Literal["draw", "pop"] | None = Field(default=None,
                                                 description="svg_drawing `build`: `draw` draws each part's outline on, "
                                                             "then fills it; `pop` pops each part in; left out, draw")
    motion: Literal["wiggle", "bounce", "pulse", "open"] | None = Field(
        default=None, description="svg_drawing `move`: wiggle rocks the part, bounce lifts it, pulse grows it, open "
                                  "turns it on its top left corner (a mouth that bites); left out, wiggle")
    times: int | None = Field(default=None, ge=1, le=8, description="svg_drawing `move`: how often the part moves; "
                                                                    "left out, twice")
    numbers: list[int] | None = Field(default=None, min_length=1, max_length=40,
                                      description="chalk_drawing: which copies of a drawing the action names, counted from 1, row by row; "
                                                  "left out, all of them")
    x: float | None = Field(default=None, ge=0, le=100, description="chalk_drawing `move`: the place it goes to from left to right, 0 to 100")
    y: float | None = Field(default=None, ge=0, le=100, description="chalk_drawing `move`: the place it goes to from top to bottom, 0 to 100")
    colour: Literal["white", "yellow", "pink", "blue", "green", "orange"] | None = Field(
        default=None, description="chalk_drawing `ring`: the colour of the ring's chalk; left out, yellow")
    degrees: float | None = Field(default=None, ge=-1080, le=1080, description="stage_3d `turn`: how far the thing turns; left out, 180")
    near: float | None = Field(default=None, ge=0.5, le=20, description="stage_3d `look`: how close the viewer goes, 1 for the whole thing, 3 for a third of it")
    side: float | None = Field(default=None, ge=-360, le=360, description="stage_3d `look`: from which side, in degrees: 0 the front, 90 the right")
    up: float | None = Field(default=None, ge=-80, le=85, description="stage_3d `look`: from how high, in degrees over the thing")
    should_keep: bool | None = Field(default=None, alias="keep",
                                     description="screen_recording `point`: true leaves the places pointed at before on "
                                                 "screen beside the new one; left out, they go")


class AnimationEvents(BaseModel):
    animation: int = Field(description="the animation number, from 1, as numbered in the request")
    events: list[SpecEvent] = Field(default_factory=list)


class TitleCard(BaseModel):
    title: str
    subtitle: str = ""
    picture_query: str = Field(default="", description="optional: 2-4 plain words naming a photo that fills the "
                                                       "frame behind the title, e.g. `espresso cup`")
    image_prompt: str = Field(default="", description="optional: one sentence for a generated picture that fills the "
                                                      "frame from the first animation, with the title coming after it "
                                                      "(the video's opening)")
    backdrop: Literal["picture", "grid"] = Field(default="picture", description="what stands behind the title: "
                                                 "`picture` (the `image_prompt` or `picture_query` photo), or `grid`, "
                                                 "a dark blue-violet page with a faint grid, drawn by the program, "
                                                 "where `image_prompt` and `picture_query` are left empty")
    motif: Literal["none", "axes"] = Field(default="none", description="with `grid`: a slow moving drawing under the "
                                           "title that names the topic's field, `axes` (three 3D axes turning, "
                                           "coloured points drifting between them) for maths, or `none`")


class BulletItem(BaseModel):
    id: str
    text: str


class LogRow(BaseModel):
    id: str
    label: str
    cells: list[str] = Field(default_factory=list, description="the cells shown when the row first appears")


class LogActor(BaseModel):
    id: str
    label: str
    side: Literal["left", "right"] = "left"


class LogPointer(BaseModel):
    id: str
    label: str
    row: str
    index: int


class LogSpec(BaseModel):
    rows: list[LogRow]
    actors: list[LogActor] = Field(default_factory=list)
    pointers: list[LogPointer] = Field(default_factory=list)


class EquationStep(BaseModel):
    id: str
    latex: str = Field(description="LaTeX math, without $ signs")


class PlotFunction(BaseModel):
    id: str
    expression: str = Field(description="in x, e.g. `x**2 - 2*x`; allowed: + - * / ** sin cos tan exp log sqrt abs")
    label: str = ""


class PlotPoint(BaseModel):
    id: str
    function: str
    x: float
    label: str = ""


class PlotTangent(BaseModel):
    id: str
    function: str
    x: float


class PlotSpec(BaseModel):
    x_range: list[float] = Field(description="[min, max]")
    y_range: list[float] = Field(description="[min, max]")
    x_label: str = ""
    y_label: str = ""
    functions: list[PlotFunction]
    points: list[PlotPoint] = Field(default_factory=list)
    tangents: list[PlotTangent] = Field(default_factory=list)


class PictureMark(BaseModel):
    id: str
    find: str = Field(description="a few plain words naming one thing the photo shows, e.g. `the left engine`; the "
                                  "pointing model finds it when the scene is built, and a thing it cannot find refuses "
                                  "the scene")
    shape: Literal["circle", "arrow"] = Field(default="circle", description="a ring round the thing, or an arrow to it")
    label: str = Field(default="", description="optional: a few words beside the mark, at most 24 characters")


class PictureSpec(BaseModel):
    query: str = Field(description="2-4 plain English words naming what the photo shows, e.g. `espresso machine`")
    points: list[BulletItem] = Field(default_factory=list, description="at most 3 short points shown beside it")
    is_cut_out: bool = Field(default=False, description="true to show only the photo's subject, cut out of its "
                                                     "background, with no frame: one object, not a scene")
    marks: list[PictureMark] = Field(default_factory=list, description="at most 4 places on the photo named in words: "
                                                                       "`show` with a mark's id draws it, `focus` zooms "
                                                                       "to it")


class BigNumberSpec(BaseModel):
    number: str = Field(description="the number as said, at most 12 characters, e.g. `1,000,000` or `73%`")
    label: str = Field(description="what it counts, at most 48 characters")
    note: str = Field(default="", description="one optional line under it, at most 90 characters")


class ComparisonSideSpec(BaseModel):
    id: str
    title: str = Field(description="the side's name, at most 28 characters")
    points: list[BulletItem] = Field(default_factory=list, description="at most 3 short points")


class ComparisonSpec(BaseModel):
    left: ComparisonSideSpec
    right: ComparisonSideSpec


class TableRowSpec(BaseModel):
    id: str
    cells: list[str] = Field(description="one short text per column, in the columns' order")


class TableSpec(BaseModel):
    columns: list[str] = Field(description="2-4 column headings")
    rows: list[TableRowSpec] = Field(description="at most 5 rows")


class CodeSpec(BaseModel):
    language: str = Field(default="", description="the language's name, shown above the code, e.g. `python`")
    lines: list[str] = Field(description="at most 12 lines of code, each at most 60 characters; indent with spaces")


class BarSpec(BaseModel):
    id: str
    label: str = Field(description="what the bar stands for, at most 16 characters")
    amount: float = Field(description="its size; 0 or more")
    amount_label: str = Field(default="", description="the amount as said, e.g. `1.2M`; empty shows the number")


class BarChartSpec(BaseModel):
    bars: list[BarSpec] = Field(description="2-6 bars, left to right")
    unit: str = Field(default="", description="what the values count, shown under the chart, e.g. `tokens`")


class MilestoneSpec(BaseModel):
    id: str
    when: str = Field(description="the date or step, at most 12 characters, e.g. `1998` or `Day 3`")
    text: str = Field(description="what happened, at most 40 characters")


class VisualSpec(BaseModel):
    """The storyboarder's whole answer for one scene."""

    template: VisualKind
    header: str = Field(description="the scene heading shown top left, at most 48 characters")
    header_line: str = Field(default="", description="optional: a short line under the heading, at most 60 characters, "
                                                     "drawn by the web tools: what the heading is about, e.g. under "
                                                     "`Benchmarking` the models compared")
    diagram_source: str | None = Field(default=None, description="diagram: Mermaid flowchart or stateDiagram-v2; "
                                                                 "sequence: Mermaid sequenceDiagram or PlantUML")
    node_styles: dict[str, NodeStyle] = Field(default_factory=dict, description="diagram: node id -> colour role")
    title_card: TitleCard | None = None
    bullets: list[BulletItem] | None = None
    log: LogSpec | None = None
    equation: list[EquationStep] | None = None
    plot: PlotSpec | None = None
    picture: PictureSpec | None = None
    big_number: BigNumberSpec | None = None
    comparison: ComparisonSpec | None = None
    headlines: list[BulletItem] | None = Field(default=None, description="headline: up to 6 short phrases, one "
                                                                         "on screen at a time, in large type")
    table: TableSpec | None = None
    code: CodeSpec | None = None
    bar_chart: BarChartSpec | None = None
    milestones: list[MilestoneSpec] | None = Field(default=None, description="timeline: 2-6 dated cards, in order")
    custom_code: str | None = Field(default=None, description="custom: Python defining `class Scene(CustomScene)`")
    web_data: dict[str, Any] | None = Field(default=None, description="a web template (linked_list, globe, ...): the "
                                                                      "scene's data, in the shape its catalogue entry "
                                                                      "gives")
    animations: list[AnimationEvents]
