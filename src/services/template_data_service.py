"""Build what the renderer draws for each template from a scene's visual spec, and the ids its events may name."""

from __future__ import annotations

import sys
from pathlib import Path

from models.diagram_graph import DiagramGraphSpec
from models.image_generation_errors import PictureNotMadeError, PictureRefusedError
from models.validation_report import ValidationReport
from models.visual_errors import CustomCodeError, DiagramLayoutError, DiagramSyntaxError, ExpressionError
from schemas.visual_spec import VisualSpec
from services import diagram_layout_service
from services import icon_library_service
from services import image_generation_service
from services import image_cutout_service
from services import image_search_service
from services import mark_pointing_service
from services import screen_look_service
from utils import custom_code_check_utils
from utils import expression_utils
from utils import mermaid_parse_utils
from utils import sequence_parse_utils

MAX_LABEL_CHARS = 28                                          # one diagram label line; wider boxes squeeze the layout
MAX_LABEL_LINES = 2                                           # lines per diagram label
MAX_NODES = 14                                                # more boxes than this cannot be read at 1080p
MAX_PARTICIPANTS = 5                                          # sequence columns that still leave room for labels
MAX_MESSAGES = 9                                              # sequence rows inside the content area
MAX_ROWS = 4                                                  # log rows inside the content area
MAX_CELLS = 20                                                # cells per log row, appended ones included
EMPTY_CELL_FIX = "give every cell a short text, such as `42` or `m3`"  # a blank box tells the viewer nothing
MAX_BULLETS = 6                                               # bullet items inside the content area
MAX_BULLET_CHARS = 90                                         # one bullet, about two lines
MAX_SUBTITLE_CHARS = 90                                       # a title's subtitle, two lines under the title
DRAWN_BACKDROP = "drawn"                                      # a title's `backdrop` in the video's colours (title_template.py)
GRID_BACKDROP = "grid"                                        # a title's moving grid page, the owner's accepted lesson opening
MAX_NUMBER_CHARS = 12                                         # a big number still fits the frame at its size
MAX_NUMBER_LABEL_CHARS = 48                                   # one line under the number
MAX_COMPARE_POINT_CHARS = 60                                  # a point in half the width, about two lines
MIN_MILESTONES = 2                                            # one card is no timeline
MAX_MILESTONES = 6                                            # cards still fit along the line
MAX_MILESTONE_WHEN_CHARS = 12                                 # a date or a step
MAX_MILESTONE_TEXT_CHARS = 40                                 # two short lines on a card
MIN_BARS = 2                                                 # one bar compares nothing
MAX_BARS = 6                                                  # labels still fit under each bar
MAX_BAR_LABEL_CHARS = 16                                      # one line under a bar
MAX_HEADLINES = 6                                            # one per animation, at most a scene's animations
MAX_HEADLINE_CHARS = 40                                       # two lines of large type at most
MIN_TABLE_COLUMNS = 2                                        # one column is a list: use bullets
MAX_TABLE_COLUMNS = 4                                         # more do not fit the width at a readable size
MAX_TABLE_ROWS = 5                                            # below the heading row, inside the content area
MAX_TABLE_CELL_CHARS = 24                                     # one line in a quarter of the width
MAX_CODE_LINES = 12                                           # inside the content area at a readable size
MAX_CODE_LINE_CHARS = 60                                      # one line across the panel
MAX_PICTURE_POINTS = 3                                      # points beside a photo in the right half
MAX_PICTURE_MARKS = 4                                       # rings or arrows on one photo
MAX_MARK_LABEL_CHARS = 24                                   # a mark's label beside its ring, on the photo
MAX_STEPS = 5                                                # equation steps one scene can walk through


def _require(report: ValidationReport,
             field_content: object,
             template: str,
             field: str) -> bool:
    if field_content:
        return True
    report.add("SPEC_SCHEMA", f"template `{template}` needs `{field}`, and it is empty",
               fix=f"fill `{field}` as the template catalogue shows for `{template}`")

    return False


def _apply_cast_to_graph(graph: DiagramGraphSpec,
                         node_styles: dict[str, str],
                         cast_dict: dict[str, dict]) -> None:
    """Give every node whose id is a cast member that member's name, shape and colour, so it looks alike in every scene."""

    for node in graph.nodes.values():
        member = cast_dict.get(node.node_id)
        if member:
            node.lines = [member["label"]]
            node.shape = member["shape"]
            node_styles[node.node_id] = member["style"]
            if member.get("icon") and icon_library_service.is_icon_known(member["icon"]):
                node.icon = str(icon_library_service.build_icon_path(member["icon"]))


def _apply_cast_to_parts(template_data: dict,
                         cast_dict: dict[str, dict]) -> None:
    """Give every sequence participant, log row and log actor whose id is a cast member that member's name, and a
    participant or actor its colour too."""

    for part in template_data.get("rows", []):
        if part["id"] in cast_dict:
            part["label"] = cast_dict[part["id"]]["label"]
    # a message chart's participant and a row's actor are drawn in their member's colour, as a diagram box is
    for part in [*template_data.get("participants", []), *template_data.get("actors", [])]:
        if part["id"] in cast_dict:
            part["label"] = cast_dict[part["id"]]["label"]
            part["style"] = cast_dict[part["id"]]["style"]
    # A participant and an actor draw their member's icon beside the name; a row of cells has no box to hold one.
    for part in [*template_data.get("participants", []), *template_data.get("actors", [])]:
        icon = cast_dict.get(part["id"], {}).get("icon")
        if icon and icon_library_service.is_icon_known(icon):
            part["icon"] = str(icon_library_service.build_icon_path(icon))


def _build_diagram(spec: VisualSpec,
                   report: ValidationReport,
                   cast_dict: dict[str, dict],
                   frame_px: tuple[int, int] | None = None) -> tuple[dict, dict] | None:
    try:
        graph = mermaid_parse_utils.parse_mermaid(spec.diagram_source)
    except DiagramSyntaxError as broken:
        report.add("DIAGRAM_SYNTAX", str(broken), fix="rewrite that line in the supported Mermaid subset")
        return None
    node_styles = dict(spec.node_styles)
    _apply_cast_to_graph(graph=graph, node_styles=node_styles, cast_dict=cast_dict)
    if len(graph.nodes) > MAX_NODES:
        report.add("TOO_MANY_ITEMS", f"the diagram has {len(graph.nodes)} nodes", fix=f"keep it to {MAX_NODES}")
    for node in graph.nodes.values():
        if len(node.lines) > MAX_LABEL_LINES or max(len(line) for line in node.lines) > MAX_LABEL_CHARS:
            report.add("LABEL_TOO_LONG", f"node `{node.node_id}` label {' / '.join(node.lines)!r}",
                       fix=f"at most {MAX_LABEL_LINES} lines of {MAX_LABEL_CHARS} characters; use `<br/>` to break")
    if not report.ok:
        return None
    try:
        data = diagram_layout_service.compute_graph_layout(graph, node_styles, frame_px)
    except DiagramLayoutError as failed:
        report.add("DIAGRAM_SYNTAX", f"the layout failed: {failed}", fix="simplify the diagram")
        return None
    ids = {"node": set(graph.nodes), "group": set(graph.groups), "edge": {edge.edge_id for edge in graph.edges}}

    return data, ids


def _build_sequence(spec: VisualSpec,
                    report: ValidationReport) -> tuple[dict, dict] | None:
    try:
        chart = sequence_parse_utils.parse_sequence(spec.diagram_source)
    except DiagramSyntaxError as broken:
        report.add("DIAGRAM_SYNTAX", str(broken), fix="rewrite that line as `A ->> B: text`")
        return None
    if len(chart.participants) > MAX_PARTICIPANTS or len(chart.messages) > MAX_MESSAGES:
        report.add("TOO_MANY_ITEMS", f"{len(chart.participants)} participants and {len(chart.messages)} messages",
                   fix=f"keep it to {MAX_PARTICIPANTS} participants and {MAX_MESSAGES} messages")
        return None
    ids = {"participant": {p["id"] for p in chart.participants}, "message": {m["id"] for m in chart.messages}}

    return {"participants": chart.participants, "messages": chart.messages}, ids


def _build_log(spec: VisualSpec,
               report: ValidationReport) -> tuple[dict, dict] | None:
    log = spec.log
    if len(log.rows) > MAX_ROWS or any(len(row.cells) > MAX_CELLS for row in log.rows):
        report.add("TOO_MANY_ITEMS", f"{len(log.rows)} rows", fix=f"keep {MAX_ROWS} rows of {MAX_CELLS} cells")
        return None
    row_ids = {row.id for row in log.rows}
    for row in log.rows:
        if any(not cell.strip() for cell in row.cells):
            report.add("LABEL_EMPTY", f"row `{row.id}` has a cell with no text", fix=EMPTY_CELL_FIX)
    for pointer in log.pointers:
        if pointer.row not in row_ids:
            report.add("EVENT_TARGET_UNKNOWN", f"pointer `{pointer.id}` names row `{pointer.row}`",
                       fix=f"use one of {sorted(row_ids)}")
    if not report.ok:
        return None
    data = log.model_dump()
    ids = {"row": row_ids, "actor": {actor.id for actor in log.actors}, "pointer": {p.id for p in log.pointers},
           "cell": {f"{row.id}:{index}" for row in log.rows for index in range(len(row.cells))}}

    return data, ids


def _build_plot(spec: VisualSpec,
                report: ValidationReport) -> tuple[dict, dict] | None:
    plot = spec.plot
    functions, by_id = [], {}
    try:
        for function in plot.functions:
            samples = expression_utils.sample_curve(function.expression, plot.x_range, plot.y_range)
            functions.append({"id": function.id, "label": function.label, "samples": samples})
            by_id[function.id] = function.expression
        points = [{"id": point.id, "label": point.label, "x": point.x,
                   "y": expression_utils.evaluate_at(expression_utils.parse_expression(by_id[point.function]), point.x)}
                  for point in plot.points]
        tangents = [{"id": tangent.id, "x": tangent.x,
                     "y": expression_utils.evaluate_at(expression_utils.parse_expression(by_id[tangent.function]), tangent.x),
                     "slope": expression_utils.calculate_slope(by_id[tangent.function], tangent.x)}
                    for tangent in plot.tangents]
    except ExpressionError as broken:
        report.add("PLOT_RANGE", str(broken), fix="change the expression or the ranges")
        return None
    except KeyError as unknown:
        report.add("EVENT_TARGET_UNKNOWN", f"a point or tangent names function {unknown}",
                   fix=f"use one of {sorted(by_id)}")
        return None
    span = (plot.x_range[1] - plot.x_range[0])
    axes = {"x_range": [plot.x_range[0], plot.x_range[1], _pick_step(span)], "x_label": plot.x_label,
            "y_range": [plot.y_range[0], plot.y_range[1], _pick_step(plot.y_range[1] - plot.y_range[0])],
            "y_label": plot.y_label}
    ids = {"axes": {"axes"}, "function": set(by_id), "point": {p["id"] for p in points},
           "tangent": {t["id"] for t in tangents}}

    return {"axes": axes, "functions": functions, "points": points, "tangents": tangents}, ids


def _pick_step(span: float) -> float:
    """A round tick step that gives four to ten ticks over `span`."""

    for step in (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000):
        if span / step <= 10:
            return step

    return span / 5


def _find_title_photo(words: str):
    """The title's photo for its words, or for fewer of them: a photo search matches every word, and an opening photo
    of `puzzled woman kitchen table` found nothing while `woman kitchen table` finds twenty. The first word goes first
    (the thing named is last in plain English), down to two words; None when even those find nothing."""

    word_list = words.split()
    for start in range(0, max(1, len(word_list) - 1)):
        picture = image_search_service.find_picture(" ".join(word_list[start:]))
        if picture is not None:
            return picture

    return None


def _build_title(spec: VisualSpec,
                 report: ValidationReport) -> tuple[dict, dict] | None:
    card = spec.title_card
    if len(card.subtitle) > MAX_SUBTITLE_CHARS:
        # refused before the render: a subtitle with no limit was refused only after it, as text off the frame
        report.add("LABEL_TOO_LONG", f"the subtitle has {len(card.subtitle)} characters",
                   fix=f"keep the subtitle under {MAX_SUBTITLE_CHARS} characters: two lines under the title")
        return None
    ids = {"text": {"title", "rule"} | ({"subtitle"} if card.subtitle else set())}
    data = {"title": card.title, "subtitle": card.subtitle}
    if card.picture_query and screen_look_service.is_form_screen_words(card.picture_query):
        # round 11's title asked for a "smartphone sign up screen" and was shown an old phone with a menu, then a
        # puzzle game's page: a form is words, which a photo search cannot be asked for
        report.add("SCREEN_PHOTO", f"the title's `picture_query` `{card.picture_query}` asks a photo search for a "
                                   "sign-up or log-in screen, which finds any phone or web page",
                   fix="leave the title card's `picture_query` empty, so the title stands on its own, and show the form "
                       f"in a scene that has objects, drawn with your words: {screen_look_service.SIGNUP_SYNTAX}")
        return None
    if card.backdrop == GRID_BACKDROP:
        # the opening the owner accepted for a lesson: the page and its moving drawing are made by the scene itself,
        # so no picture is drawn or searched
        data.update(backdrop=GRID_BACKDROP, motif=card.motif, opening=True)

        return data, ids
    if card.image_prompt:
        # the video's opening: a picture drawn for the topic fills the frame, and the title comes after it; a picture
        # that cannot be drawn leaves the title on its own (or on its photo), never a refused scene
        try:
            scene = image_generation_service.build_generated_scene(card.image_prompt)
            # no credit line on a drawn picture: its model's licence asks for none, and the owner asked for none
            data.update(image=scene.path, credit="", opening=True)
        except PictureNotMadeError as unmade:
            print(f"note: the opening picture `{card.image_prompt}` was not made ({unmade.detail}); the title stands "
                  f"on its own", file=sys.stderr)
        except PictureRefusedError as refused:
            # the picture critic found the opening picture does not fit the video: the designer writes another
            report.add("PICTURE_REFUSED", refused.detail, fix=refused.fix)
            return None
    if card.picture_query and "image" not in data:
        # a title over no photo is still a right title when the search found none; a search that did not answer
        # refuses the attempt as every other photo does, so the same answer is sent again: swallowed, it left a
        # video's title a plain dark page with no word anywhere
        try:
            picture = _find_title_photo(card.picture_query)
        except image_search_service.PictureSearchError as failed:
            report.add("PICTURE_SEARCH_FAILED", str(failed),
                       fix="send the same answer again; the words are not the problem, the photo search did not answer")
            return None
        if picture is not None:
            # the backup photo of an opening plays the opening picture's part: seen first under a light veil
            data.update(image=picture.path, credit=image_search_service.build_credit(picture),
                        opening=bool(card.image_prompt))
        else:
            print(f"note: no photo was found for the title's `{card.picture_query}`; the title stands on its own",
                  file=sys.stderr)
    if card.image_prompt and "image" not in data:
        _add_opening_fallback(card=card, card_data_dict=data)

    return data, ids


def _add_opening_fallback(card,
                          card_data_dict: dict) -> None:
    """The opening when its picture was neither drawn nor found by its backup words: a backdrop drawn in the video's
    colours, with the title's words from the first frame, since the animations kept for the picture held nothing else. A
    video once opened on 12 s of an empty page. No photo is searched by the title's own words: nobody judges that
    photo, and a title's words rarely name a thing ("A video, written by your agent" found a music poster)."""

    card_data_dict.update(backdrop=DRAWN_BACKDROP)
    print(f"note: the opening of `{card.title}` stands on a backdrop drawn in the video's colours", file=sys.stderr)
    card_data_dict.update(isShownAtStart=True)


def _build_bullets(spec: VisualSpec,
                   report: ValidationReport) -> tuple[dict, dict] | None:
    if len(spec.bullets) > MAX_BULLETS:
        report.add("TOO_MANY_ITEMS", f"{len(spec.bullets)} bullets", fix=f"keep {MAX_BULLETS} or fewer")
    for item in spec.bullets:
        if len(item.text) > MAX_BULLET_CHARS:
            report.add("LABEL_TOO_LONG", f"bullet `{item.id}` has {len(item.text)} characters",
                       fix=f"keep each bullet under {MAX_BULLET_CHARS} characters")
    if not report.ok:
        return None

    return {"items": [item.model_dump() for item in spec.bullets]}, {"item": {item.id for item in spec.bullets}}


def _build_equation(spec: VisualSpec,
                    report: ValidationReport) -> tuple[dict, dict] | None:
    if len(spec.equation) > MAX_STEPS:
        report.add("TOO_MANY_ITEMS", f"{len(spec.equation)} equation steps", fix=f"keep {MAX_STEPS} or fewer")
        return None

    return {"steps": [step.model_dump() for step in spec.equation]}, {"step": {step.id for step in spec.equation}}


def _build_picture(spec: VisualSpec,
                   report: ValidationReport) -> tuple[dict, dict] | None:
    """Search and fetch the photo the spec names; its credit goes into the scene's data for the video's description,
    never on the screen."""

    points = spec.picture.points
    if len(points) > MAX_PICTURE_POINTS:
        report.add("TOO_MANY_ITEMS", f"{len(points)} points beside the picture", fix=f"keep {MAX_PICTURE_POINTS} or fewer")
    for item in points:
        if len(item.text) > MAX_BULLET_CHARS:
            report.add("LABEL_TOO_LONG", f"point `{item.id}` has {len(item.text)} characters",
                       fix=f"keep each point under {MAX_BULLET_CHARS} characters")
    marks = spec.picture.marks
    if len(marks) > MAX_PICTURE_MARKS:
        report.add("TOO_MANY_ITEMS", f"{len(marks)} marks on the picture", fix=f"keep {MAX_PICTURE_MARKS} or fewer")
    for mark in marks:
        if len(mark.label) > MAX_MARK_LABEL_CHARS:
            report.add("LABEL_TOO_LONG", f"mark `{mark.id}` has a label of {len(mark.label)} characters",
                       fix=f"keep each mark's label under {MAX_MARK_LABEL_CHARS} characters, or leave it empty")
    if not report.ok:
        return None
    try:
        picture = image_search_service.find_picture(spec.picture.query)
    except image_search_service.PictureSearchError as failed:
        report.add("PICTURE_SEARCH_FAILED", str(failed),
                   fix="send the same answer again; the words are not the problem, the photo search did not answer")
        return None
    if picture is None:
        report.add("PICTURE_NOT_FOUND", f"no openly licensed photo could be fetched for `{spec.picture.query}`",
                   fix="name the thing with fewer, plainer words (`coffee cup`), or draw the scene with another template")
        return None
    # a cut-out the model cannot make (not installed, no subject found) leaves the framed photo: still a right picture
    cutout = image_cutout_service.build_cutout(picture.path) if spec.picture.is_cut_out else None
    if spec.picture.is_cut_out and cutout is None:
        reason = ("the cut-out model is not installed (`mvs fetch-assets` puts it in assets/downloaded/cutout) and "
                  "`providers.background_removal.url` names no server"
                  if not image_cutout_service.is_available() and not image_cutout_service.is_server_named()
                  else "its subject covers too little of the photo")
        print(f"note: the photo for `{spec.picture.query}` is shown framed, not cut out: {reason}", file=sys.stderr)
    data = {"image": cutout or picture.path, "is_cutout": cutout is not None,
            "credit": image_search_service.build_credit(picture), "points": [item.model_dump() for item in points],
            "marks": []}
    if marks:
        # each mark's words become a point on the photo the scene shows, found by the pointing model; never guessed
        placed_list = mark_pointing_service.find_picture_marks(picture_path=Path(data["image"]),
                                                               mark_list=[mark.model_dump() for mark in marks],
                                                               report=report)
        if placed_list is None:
            return None
        data["marks"] = placed_list

    id_dict = {"picture": {"photo"}, "item": {item.id for item in points}}
    if marks:
        id_dict["mark"] = {mark.id for mark in marks}

    return data, id_dict


def _build_number(spec: VisualSpec,
                  report: ValidationReport) -> tuple[dict, dict] | None:
    card = spec.big_number
    for name, text, limit in (("number", card.number, MAX_NUMBER_CHARS), ("label", card.label, MAX_NUMBER_LABEL_CHARS),
                              ("note", card.note, MAX_BULLET_CHARS)):
        if len(text) > limit:
            report.add("LABEL_TOO_LONG", f"the number's {name} has {len(text)} characters",
                       fix=f"keep the {name} under {limit} characters")
    if not report.ok:
        return None
    ids = {"number", "label"} | ({"note"} if card.note else set())

    return card.model_dump(), {"text": ids}


def _build_comparison(spec: VisualSpec,
                      report: ValidationReport) -> tuple[dict, dict] | None:
    sides = (spec.comparison.left, spec.comparison.right)
    for side in sides:
        if len(side.title) > MAX_LABEL_CHARS:
            report.add("LABEL_TOO_LONG", f"side `{side.id}` title has {len(side.title)} characters",
                       fix=f"keep a side's title under {MAX_LABEL_CHARS} characters")
        if len(side.points) > MAX_PICTURE_POINTS:
            report.add("TOO_MANY_ITEMS", f"side `{side.id}` has {len(side.points)} points",
                       fix=f"keep {MAX_PICTURE_POINTS} or fewer per side")
        for item in side.points:
            if len(item.text) > MAX_COMPARE_POINT_CHARS:
                report.add("LABEL_TOO_LONG", f"point `{item.id}` has {len(item.text)} characters",
                           fix=f"keep each point under {MAX_COMPARE_POINT_CHARS} characters")
    every_id = [side.id for side in sides] + [item.id for side in sides for item in side.points]
    if len(set(every_id)) != len(every_id):
        report.add("SPEC_SCHEMA", "two parts of the comparison share an id", fix="give each side and point its own id")
    if not report.ok:
        return None

    return spec.comparison.model_dump(), {"side": {side.id for side in sides},
                                          "item": {item.id for side in sides for item in side.points}}


def _build_table(spec: VisualSpec,
                 report: ValidationReport) -> tuple[dict, dict] | None:
    table = spec.table
    if not MIN_TABLE_COLUMNS <= len(table.columns) <= MAX_TABLE_COLUMNS:
        report.add("TOO_MANY_ITEMS", f"{len(table.columns)} columns",
                   fix=f"give the table {MIN_TABLE_COLUMNS} to {MAX_TABLE_COLUMNS} columns")
    if len(table.rows) > MAX_TABLE_ROWS:
        report.add("TOO_MANY_ITEMS", f"{len(table.rows)} rows", fix=f"keep {MAX_TABLE_ROWS} rows or fewer")
    for row in table.rows:
        if len(row.cells) != len(table.columns):
            report.add("SPEC_SCHEMA", f"row `{row.id}` has {len(row.cells)} cells for {len(table.columns)} columns",
                       fix="give every row one cell per column")
        for text in row.cells:
            if len(text) > MAX_TABLE_CELL_CHARS:
                report.add("LABEL_TOO_LONG", f"a cell of row `{row.id}` has {len(text)} characters",
                           fix=f"keep each cell under {MAX_TABLE_CELL_CHARS} characters")
    if len({row.id for row in table.rows}) != len(table.rows) or "header" in {row.id for row in table.rows}:
        report.add("SPEC_SCHEMA", "two rows share an id, or a row is called `header`", fix="give each row its own id")
    if not report.ok:
        return None

    return table.model_dump(), {"table": {"header"}, "row": {row.id for row in table.rows}}


def _build_code(spec: VisualSpec,
                report: ValidationReport) -> tuple[dict, dict] | None:
    lines = spec.code.lines
    if len(lines) > MAX_CODE_LINES:
        report.add("TOO_MANY_ITEMS", f"{len(lines)} lines of code", fix=f"keep {MAX_CODE_LINES} lines or fewer")
    for number, line in enumerate(lines, start=1):
        if len(line) > MAX_CODE_LINE_CHARS:
            report.add("LABEL_TOO_LONG", f"code line {number} has {len(line)} characters",
                       fix=f"keep each line under {MAX_CODE_LINE_CHARS} characters; break it in two")
    if not report.ok:
        return None

    return spec.code.model_dump(), {"code": {"code"}, "line": {f"line{number}" for number in range(1, len(lines) + 1)}}


def _build_headlines(spec: VisualSpec,
                     report: ValidationReport) -> tuple[dict, dict] | None:
    if len(spec.headlines) > MAX_HEADLINES:
        report.add("TOO_MANY_ITEMS", f"{len(spec.headlines)} headlines", fix=f"keep {MAX_HEADLINES} or fewer")
    for item in spec.headlines:
        if len(item.text) > MAX_HEADLINE_CHARS:
            report.add("LABEL_TOO_LONG", f"headline `{item.id}` has {len(item.text)} characters",
                       fix=f"keep each headline under {MAX_HEADLINE_CHARS} characters: a few words, said big")
    if not report.ok:
        return None

    return {"items": [item.model_dump() for item in spec.headlines]}, {"item": {item.id for item in spec.headlines}}


def _build_bars(spec: VisualSpec,
                report: ValidationReport) -> tuple[dict, dict] | None:
    bars = spec.bar_chart.bars
    if not MIN_BARS <= len(bars) <= MAX_BARS:
        report.add("TOO_MANY_ITEMS", f"{len(bars)} bars", fix=f"give the chart {MIN_BARS} to {MAX_BARS} bars")
    for bar in bars:
        if len(bar.label) > MAX_BAR_LABEL_CHARS:
            report.add("LABEL_TOO_LONG", f"bar `{bar.id}` label has {len(bar.label)} characters",
                       fix=f"keep a bar's label under {MAX_BAR_LABEL_CHARS} characters")
        if bar.amount < 0:
            report.add("SPEC_SCHEMA", f"bar `{bar.id}` has a negative value", fix="give every bar a value of 0 or more")
    if bars and max(bar.amount for bar in bars) <= 0:
        report.add("SPEC_SCHEMA", "every bar is 0", fix="give at least one bar a value above 0")
    if not report.ok:
        return None

    return spec.bar_chart.model_dump(), {"bar": {bar.id for bar in bars}}


def _build_milestones(spec: VisualSpec,
                      report: ValidationReport) -> tuple[dict, dict] | None:
    milestones = spec.milestones
    if not MIN_MILESTONES <= len(milestones) <= MAX_MILESTONES:
        report.add("TOO_MANY_ITEMS", f"{len(milestones)} milestones",
                   fix=f"give the timeline {MIN_MILESTONES} to {MAX_MILESTONES} cards")
    for item in milestones:
        if len(item.when) > MAX_MILESTONE_WHEN_CHARS or len(item.text) > MAX_MILESTONE_TEXT_CHARS:
            report.add("LABEL_TOO_LONG", f"milestone `{item.id}` is too long",
                       fix=f"keep `when` under {MAX_MILESTONE_WHEN_CHARS} and `text` under {MAX_MILESTONE_TEXT_CHARS} "
                           "characters")
    if not report.ok:
        return None

    return {"milestones": [item.model_dump() for item in milestones]}, {"item": {item.id for item in milestones}}


def _build_custom(spec: VisualSpec,
                  report: ValidationReport,
                  animation_count: int) -> tuple[dict, dict] | None:
    try:
        custom_code_check_utils.check_custom_code(spec.custom_code, animation_count)
    except CustomCodeError as refused:
        report.add("CODE_FORBIDDEN", str(refused), fix="follow the custom-scene rules in the template catalogue")
        return None

    return {}, {}


# template -> the spec field it needs
TEMPLATE_FIELDS = {"title": "title_card", "bullets": "bullets", "diagram": "diagram_source", "sequence": "diagram_source",
                   "log": "log", "equation": "equation", "plot": "plot", "picture": "picture",
                   "number": "big_number", "compare": "comparison", "table": "table", "code": "code",
                   "headline": "headlines", "bars": "bar_chart", "timeline": "milestones"}
# template -> the builder that turns that field into renderer data and known ids; a diagram is built with the cast
TEMPLATE_BUILDERS = {"title": _build_title, "bullets": _build_bullets, "sequence": _build_sequence, "log": _build_log,
                     "equation": _build_equation, "plot": _build_plot, "picture": _build_picture,
                     "number": _build_number, "compare": _build_comparison, "table": _build_table,
                     "code": _build_code, "headline": _build_headlines, "bars": _build_bars,
                     "timeline": _build_milestones}


def build_template_data(spec: VisualSpec,
                        animation_count: int,
                        report: ValidationReport,
                        cast_dict: dict[str, dict],
                        frame_px: tuple[int, int] | None = None) -> tuple[dict, dict] | None:
    """Give me the renderer data and the ids by kind, or None after adding to `report` why it cannot be drawn. A part
    whose id is in `cast_dict` is drawn with that cast member's name and colour; `frame_px` is the scene's size, which
    a diagram's layout fits."""

    if spec.template == "custom":
        if not _require(report, spec.custom_code, "custom", "custom_code"):
            return None
        return _build_custom(spec, report, animation_count)
    if not _require(report, getattr(spec, TEMPLATE_FIELDS[spec.template]), spec.template, TEMPLATE_FIELDS[spec.template]):
        return None
    if spec.template == "diagram":
        # a box is sized by its label, so the cast's names go into the graph before Graphviz lays it out
        return _build_diagram(spec=spec, report=report, cast_dict=cast_dict, frame_px=frame_px)
    built = TEMPLATE_BUILDERS[spec.template](spec, report)
    if built is not None:
        _apply_cast_to_parts(template_data=built[0], cast_dict=cast_dict)

    return built
