# Template catalogue

Every template takes the common actions: `show` and `hide` (`targets`), `highlight` (`targets`; replaces the previous
highlight), `cross_out` (`targets`; a red line across each and the part dimmed: something removed, rejected or
wrong), `focus` (`targets`; zooms in), `reset_view`, `caption` (`text`, at most 60 characters; it stays for its own animation only, so repeat it in a later animation that still
needs it).

`show` each object in the animation where the viewer should first see it. An object an event needs that is not on screen
yet (the ends of a `send` or `connect`, the row and reader of a `read`, the row and writer of an `append`, the targets
of a `highlight` or `focus`) is shown the moment that event plays, so plan the `show` earlier when it should appear
before. Showing a group shows its nodes and the arrows between them; showing a log row shows its starting cells. A
pointer needs only its row on screen: `move_pointer` brings a pointer not yet shown into view.

When events start, in every template, web templates too: an animation's events are spread across its spoken words in the
order they are written, event k of n starting k/n into the animation (two events: the first with the animation, the second
halfway). A `caption` comes with its animation and takes no turn. Any event may take `at`, its start as a share of the animation from 0 to below 1
(`{"action": "cross_out", "targets": [0, 1], "at": 0.7}` for words near the animation's end); the events without one are
spread between their neighbours. An `at` outside 0 to below 1, or smaller than the `at` of an event written before it,
is refused.

## `title`

Field `title_card`: `{"title": "...", "subtitle": "..."}`, the subtitle under 90 characters (two lines). Ids: `title`,
`rule` (an accent line), `subtitle`. It may
also name `picture_query` (2-4 plain words): a photo then fills the frame behind the title, under a veil; its credit
goes to the video's description, never on the screen. Leave it out for a plain title.

The video opens on a picture, never on a slide. When the request gives the planner's opening picture for a title
scene, copy it unchanged into the title card's `image_prompt`: a picture of the topic fills the frame from the first
animation, and the title and subtitle come after it, at the animation that names the topic. Give the first animations
no events; the picture is what they show. Give the card a `picture_query` as well, a photo of the same moment in 2 to 4
plain words (`curious boy garden pond`): it is shown when no image model can draw the picture now. A video in the
`chalkboard` style opens on the grid page instead, the opening the owner chose for a lesson: the title card takes
`backdrop: "grid"` (a dark blue-violet page with a faint grid, drawn by the program), `motif: "axes"` for a maths
lesson (three 3D axes turning under the title, coloured points drifting between them; `"none"` for another subject),
no `image_prompt` and no `picture_query`, and `show`s the title and subtitle at animation 1; the presenter speaks from
a large round window at the top right. The board is for the lesson's work, never for the title. The subtitle says in
everyday words what the viewer will be able to do ("Add two tables of numbers, box by box"), never a term the video
has not taught yet and never a teaser ("Entry by entry, from a number line to any size").

```json
{"template": "title", "header": "Introduction", "title_card": {"title": "How a Coffee Order Flows", "subtitle": "From the counter to your cup"},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}, {"action": "show", "targets": ["rule"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["subtitle"]}]}]}
```

## `diagram`

Field `diagram_source`: Mermaid. First line `flowchart LR` (or `TB`), or `stateDiagram-v2`.

- Node: `ID[Label]` box, `ID(Label)` rounded, `ID[(Label)]` database, `ID((Label))` circle, `ID{Label}` decision.
  Ids are letters, digits and `_`. Declare a label once; later mentions use the bare id.
- Edge: `A --> B`, `A -->|label| B`, `A -.-> B` dashed, `A --- B` no arrow. `A --> B & C` fans out.
- Group: `subgraph G["Label"]` ... `end`; list the group's nodes inside it.
- State diagrams: `[*] --> Idle`, `Idle --> Busy : start`, `state "Long name" as S1`.
- At most 14 nodes; a label at most 2 lines of 28 characters.
- At most 5 boxes side by side in the flow's direction: the diagram is scaled to fit the frame, so a chain of 6 or 7
  shrinks every label below the readable size and is refused. Leave out the boxes the narration does not name, or
  branch the chain so parts sit above each other (two arrows out of one box) instead of in one long row.
- In a tall video (the scene brief says so) the diagram is one column drawn down the screen: write `flowchart TB` and
  put one box on each row. Two boxes side by side are narrow already, and two boxes pointing into one box draw a wide
  band over a third of the screen height; write them as a chain (`A --> B --> C`), or as one box that names both
  ("Skill and rules"), and let the rows be the steps the narration says one after another. A box with no arrow is
  drawn under the rest, so give it an arrow unless it stands apart on purpose.

Ids for events: every node id, every group id (showing a group shows its nodes and the edges between them), every edge
as `A->B`. Extra actions: `connect` (`targets`: edge ids; draws the arrows), `send` (`from`, `to`: node ids, optional
`label`; a token travels along their arrow, and an arrow not drawn yet is drawn first). `node_styles` colours nodes: `primary`, `secondary`, `success`,
`warning`, `muted`.

```json
{"template": "diagram", "header": "The order reaches the kitchen",
 "diagram_source": "flowchart LR\n  C[Cashier] --> Q\n  subgraph K[\"Kitchen\"]\n    Q[Ticket rail]\n    B[Barista]\n  end\n  Q --> B",
 "node_styles": {"C": "secondary"},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["C"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["K"]}, {"action": "connect", "targets": ["C->Q"]}]},
           {"animation": 3, "events": [{"action": "send", "from": "C", "to": "Q", "label": "latte"}, {"action": "highlight", "targets": ["Q"]}]}]}
```

A diagram also takes `set_value` (`targets`: one or more boxes, `label`: under 12 characters): a value badge on the
box's top-right corner that appears the first time and changes each time after ("3 orders", then "4 orders"); and
`say` (`targets`: one box, `text`: under 40 characters): a speech bubble above that box with what it says, gone when
the next animation starts.

## `sequence`

Field `diagram_source`: Mermaid `sequenceDiagram` (or PlantUML between `@startuml` and `@enduml`).
`participant R as Reader`, then messages in time order: `R->>D: borrow book` (call), `D-->>R: due in 14 days` (reply).
At most 5 participants and 9 messages, labels under 40 characters.

Ids: participant ids, and messages numbered in order as `m1`, `m2`, ... Extra action: `send` (`message`: a message id;
draws its arrow if not drawn yet and sends a token along it). Show the participants in animation 1. `cross_out` on a
message marks it lost on its way: a red X on its arrow beside its label, the label dimmed and still readable.

```json
{"template": "sequence", "header": "Borrowing a book",
 "diagram_source": "sequenceDiagram\n  participant R as Reader\n  participant D as Desk\n  R->>D: borrow book\n  D-->>R: due in 14 days",
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["R", "D"]}]},
           {"animation": 2, "events": [{"action": "send", "message": "m1"}, {"action": "send", "message": "m2"}]}]}
```

## `log`

Field `log`: `rows` (each `id`, `label`, starting `cells`: short texts such as numbers), `actors` (each `id`, `label`,
`side`: `left` writes, `right` reads), `pointers` (each `id`, `label`, `row`, `index`: a marker under a cell).
At most 4 rows of 20 cells, appended cells included. A cell is as wide as its longest label needs, up to what the
longest row allows: when no row ends with more than 4 cells, a label of about 10 characters stays readable
(`fast data`); with 8 cells, up to 5 (`rec A`); with 12, up to 3 (`m3`). A row reaches into the room of a side that
has no writer or reader, so with actors on one side or none, 20 cells hold labels of 2 characters (`16`); with actors
on both sides, keep to 12 cells. A longer label shrinks below the readable size and is refused as too small. An empty
cell label is refused; leave `label` out of an `append` to number the new cell instead.

Ids: row ids (showing a row shows its starting cells), actor ids, pointer ids, and cells as `<row>:<index>` counting
from 0. Extra actions: `append` (`row`, `label`, optional `from`: an actor; a new cell lands at the row's end),
`read` (`row`, `index`, `to`: an actor; a token travels from the cell to the reader), `move_pointer` (`pointer`,
`index`, optional `label`: the pointer's new text).

```json
{"template": "log", "header": "Orders wait in line",
 "log": {"rows": [{"id": "line", "label": "Order line", "cells": ["1", "2", "3"]}],
         "actors": [{"id": "till", "label": "Till", "side": "left"}, {"id": "cook", "label": "Cook", "side": "right"}],
         "pointers": [{"id": "next", "label": "next up", "row": "line", "index": 0}]},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["line", "till"]}]},
           {"animation": 2, "events": [{"action": "append", "row": "line", "label": "4", "from": "till"}]},
           {"animation": 3, "events": [{"action": "show", "targets": ["cook", "next"]}, {"action": "read", "row": "line", "index": 0, "to": "cook"},
                                  {"action": "move_pointer", "pointer": "next", "index": 1}]}]}
```

## `equation`

Field `equation`: steps, each `id` and `latex` (LaTeX math without `$`). At most 5 steps. All steps share one line.
Extra actions: `write` (`targets`: a step), `transform` (`from`, `to`: steps; turns the shown step into the next,
keeping shared symbols), `box` (`targets`: a step; draws an accent box around it).

```json
{"template": "equation", "header": "Area of a circle",
 "equation": [{"id": "a1", "latex": "A = \\pi r^2"}, {"id": "a2", "latex": "A = \\pi \\cdot 3^2 = 9\\pi"}],
 "animations": [{"animation": 1, "events": [{"action": "write", "targets": ["a1"]}]},
           {"animation": 2, "events": [{"action": "transform", "from": "a1", "to": "a2"}, {"action": "box", "targets": ["a2"]}]}]}
```

## `plot`

Field `plot`: `x_range` and `y_range` as `[min, max]`, `x_label`, `y_label`, `functions` (each `id`, `expression` in
`x` using `+ - * / **`, `sin cos tan exp log sqrt abs tanh`, `pi`, `e`; and a `label`), `points` (each `id`,
`function`, `x`, `label`), `tangents` (each `id`, `function`, `x`). A curve must stay inside `y_range` over most of
`x_range`. Ids: `axes`, function ids, point ids, tangent ids. Extra actions: `plot` (`targets`: functions; draws the
curve), `trace` (`function`, `x_from`, `x_to`; a dot runs along the curve).

```json
{"template": "plot", "header": "A valley shaped curve",
 "plot": {"x_range": [-3, 3], "y_range": [-1, 9], "x_label": "x", "y_label": "height",
          "functions": [{"id": "f", "expression": "x**2", "label": "x squared"}],
          "points": [{"id": "low", "function": "f", "x": 0, "label": "lowest point"}], "tangents": []},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["axes"]}, {"action": "plot", "targets": ["f"]}]},
           {"animation": 2, "events": [{"action": "trace", "function": "f", "x_from": 2.5, "x_to": 0}, {"action": "show", "targets": ["low"]}]}]}
```

## `picture`

A real photo of a thing no diagram can draw (a machine, a place, an animal, a device), found and downloaded by the
program, with up to 3 points beside it. Field `picture`: `query`, 2-4 plain English words naming what the photo shows
(`sewing machine`, `lighthouse`), naming the whole object, never one of its parts, a sentence or a brand slogan, and
never its state or mood (`piggy bank`, not `empty piggy bank`: a photo search matches the words of a photo's title,
and a state word finds photos of something else); `points`, each `id` and `text` (under
90 characters), at most 3; `is_cut_out` (optional, `true` shows only the photo's subject on the background, cut out and
unframed: use it for one object, never for a place or a scene). Ids: `photo`, point ids. The photo's author and licence are shown under it by the program.
When the search finds no photo the scene is refused (`PICTURE_NOT_FOUND`): use plainer words or another template.
When the search itself does not answer (`PICTURE_SEARCH_FAILED`), send the same answer again. The search allows about
20 searches a minute.

```json
{"template": "picture", "header": "The sewing machine",
 "picture": {"query": "sewing machine", "points": [{"id": "p1", "text": "The needle goes up and down 800 times a minute"}]},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["photo"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["p1"]}]}]}
```

## `number`

One number the narration makes a point of, in large type. Field `big_number`: `number` (as said, at most 12
characters: `2,000,000`, `73%`), `label` (what it counts, at most 48 characters), `note` (optional, one line). Ids:
`number`, `label`, `note`.

```json
{"template": "number", "header": "How much is left",
 "big_number": {"number": "73%", "label": "of the month's budget, gone in a week", "note": ""},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["number"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["label"]}]}]}
```

## `compare`

Two things side by side, each in its own panel. Field `comparison`: `left` and `right`, each with `id`, `title` (at
most 28 characters) and `points` (each `id` and `text` under 60 characters, at most 3). Every id is different. Ids:
the two side ids and every point id. Show a side, then its points; `cross_out` marks a point that loses.

```json
{"template": "compare", "header": "Before and after",
 "comparison": {"left": {"id": "old", "title": "By hand", "points": [{"id": "o1", "text": "Two hours a day"}]},
                "right": {"id": "new", "title": "With a script", "points": [{"id": "n1", "text": "Two minutes"}]}},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["old", "new"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["o1", "n1"]}]}]}
```

## `headline`

A few words said big, one phrase at a time: a key phrase, a turning point, a short list said one by one. Field `headlines`:
items, each `id` and `text` (under 40 characters), at most 6. Ids: item ids. Each `show` brings its phrase in and
takes the one before it away; show one per animation.

```json
{"template": "headline", "header": "The week",
 "headlines": [{"id": "h1", "text": "Monday: two million tokens"}, {"id": "h2", "text": "Thursday: zero"}],
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["h1"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["h2"]}]}]}
```

## `bars`

A bar chart that makes one point: which is bigger, by how much. Field `bar_chart`: `bars` (2-6, each `id`, `label`
under 16 characters, `amount` 0 or more, and `amount_label`, the amount as said such as `1.2M`) and `unit` (what the
amounts count). Fill `amount_label` for every amount of more than four digits, short and in the video's language
(`15.9M`, `15,9 Mn`, `4,8 Mio.`): a number written in full is shrunk to its bar's width, and five bars on a tall
screen leave it too small to read. Ids: bar ids. Each `show` grows its bar from the baseline; `highlight` the bar the narration is about.

```json
{"template": "bars", "header": "Cups sold",
 "bar_chart": {"unit": "cups a day", "bars": [{"id": "mon", "label": "Monday", "amount": 120, "amount_label": ""},
                                              {"id": "sat", "label": "Saturday", "amount": 410, "amount_label": ""}]},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["mon"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["sat"]}, {"action": "highlight", "targets": ["sat"]}]}]}
```

## `timeline`

Events in order along a line: history, the steps of a week, versions. Field `milestones`: 2-6 cards, in order, each
`id`, `when` (under 12 characters: `1998`, `Day 3`) and `text` (under 40 characters). Ids: milestone ids. Show one or
two per animation; `highlight` the one the narration is about.

```json
{"template": "timeline", "header": "How coffee travelled",
 "milestones": [{"id": "m1", "when": "850", "text": "Goats find the beans in Ethiopia"},
                {"id": "m2", "when": "1475", "text": "The first coffee house opens"}],
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["m1"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["m2"]}]}]}
```

## `table`

Facts laid out in rows and columns. Field `table`: `columns` (2-4 headings) and `rows` (at most 5, each `id` and
`cells`, one text under 24 characters per column). Ids: `header` and the row ids. Show `header` first, then rows;
`highlight` or `cross_out` a row; extra action `flag` (`targets`: rows) turns a row red with its text still bright,
for a check that came out false or a "no", where `cross_out` would read as deleted. In a tall video give a table two
columns: four columns share the 1080 px width and write a meaning such as `you, one friend` 12 px tall, too small to
read; put a word and its meaning in one cell (`du = you`) and use the columns for groups (`One person`, `More
people`).

```json
{"template": "table", "header": "Three plans",
 "table": {"columns": ["Plan", "Price"], "rows": [{"id": "free", "cells": ["Free", "0"]}, {"id": "pro", "cells": ["Pro", "20 a month"]}]},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["header", "free"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["pro"]}]}]}
```

## `code`

A short piece of code in a monospace face. Field `code`: `language` (its name, shown above the panel) and `lines` (at
most 12, each under 60 characters, indented with spaces). Ids: `code` (the panel) and `line1`, `line2`, ... Show `code`
with the first lines, then more lines; `highlight` the line the narration is about. Extra action: `mark`
(`targets`: one line, `text`: a piece of that line exactly as written, such as `i <= 3`) boxes that piece, so a line
like `for (let i = 1; i <= 3; i++)` stays one line while the narration points at each of its parts.

```json
{"template": "code", "header": "A loop",
 "code": {"language": "python", "lines": ["for order in orders:", "    brew(order)"]},
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["code", "line1"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["line2"]}, {"action": "highlight", "targets": ["line2"]}]}]}
```

## `bullets`

Field `bullets`: items, each `id` and `text` (under 90 characters). At most 6. Ids: item ids only; the scene's
`header` shows by itself and is never a target. Reveal one or two items per animation with `show`.

```json
{"template": "bullets", "header": "What to remember",
 "bullets": [{"id": "fresh", "text": "Grind the beans just before brewing"}, {"id": "hot", "text": "Water just off the boil"}],
 "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["fresh"]}]},
           {"animation": 2, "events": [{"action": "show", "targets": ["hot"]}]}]}
```

## `custom`

Only when no template can show the animations. Field `custom_code`: Python that defines `class Scene(CustomScene):` with a
method `animation_1`, `animation_2`, ... for EVERY animation, each returning a list of Manim animation objects (a flat list plays together;
a list of lists plays its groups one after another). Optional `setup_scene(self)` builds objects first. Rules:

- Import only from `manim`, `numpy` and `math`. No files, no network, no `open`, `exec`, `eval`, `getattr`, `os`,
  `sys`, no `__dunder__` attributes.
- Never call `self.play`, `self.wait` or `self.render`: return the Manim animation objects; the program plays them in the animation's
  time. `self.add(...)` places objects without animation.
- Make text with `self.label("text")` so it uses the video's font; keep everything within x from -6.5 to 6.5 and y from
  -3.1 to 2.9. At most 200 lines. Leave `animations` with one empty entry per animation.
- Create every object once, in `setup_scene`, and only move, recolour, show or hide it in the animations. A value that
  changes (a counter, a pointer's place) is the same object changed (`Transform` into its new text, then never add the
  new text too); never draw a second pointer or counter for a new value: both stay on screen. Never light a cell and
  cross it out in the same animation: the second change hides the first.

```python
from manim import Circle, Create, Square, Transform

class Scene(CustomScene):
    def setup_scene(self):
        self.shape = Square(side_length=2)

    def animation_1(self):
        return [Create(self.shape)]

    def animation_2(self):
        return [Transform(self.shape, Circle(radius=1.2))]
```
