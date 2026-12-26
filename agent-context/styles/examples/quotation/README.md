# Example and template of the quotation style

**The example** is the Studio sample "Keanu Reeves: Going too slow" (`studio/samples/keanu-reeves-quotation/`), the
first video of the style. Open its `project.json` before you plan a video of this style: it shows every scene's tool,
its data, its context, its spoken words and its events, and its `media/` shows what each picture is.

**The template** is `template/`: 9 scenes with their tools, events and moves, every picture a grey card that names what
goes there, every spoken line a sentence that says what it tells, and every source, year, place and quote a
placeholder. Where it differs from the example (no clapperboard, no tour of photos, the words said once), the template is right; where
it differs from the style file (the words come back once at the end as a silent `still` card on the opening's photo,
no quotation card between the opening and the end, no building photo for an institution), the style file is right,
and the template is made again from the next video the owner approves. A new
video of this style starts as a copy of `template/` in `output/<name>/`: put the person's photos and the drawings into
`media/` and write the words. The words open the video in every video; every other scene is guidance and can be
redesigned to the person's story.

Example and template are in the design `cinema`. The designs `red-thread`, `book`, `playing-cards`, `gramophone`,
`board-game`, `medals`, `speaking-hands` and `motorcycle-in-pieces` (`agent-context/tastes/quotation/`) have their own example and
template in `tastes/red-thread/`, `tastes/book/`, `tastes/playing-cards/`, `tastes/gramophone/`, `tastes/board-game/`, `tastes/medals/`,
`tastes/speaking-hands/` and `tastes/motorcycle-in-pieces/`.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the person's best known words typed as a transcript over a close photo, the source under them |
| 2 Who said it | `footage_mix` | a photo of the person from that time, the name and where the words were said in a plain label |
| 3 The first event | `year_ruler` | the place, then a drawing of the moment the words grow from, on a ruler of years |
| 4 A quote | `text_card` (kind `quote`) | the person's own name for that event, right after its story, on a quote card |
| 5 The years between | `year_ruler` | one picture to an event, the ruler moving to each year the voice says |
| 6 Later words | `text_card` (kind `quote`) | what the person said of those years later, over a photo not used before |
| 7 The choices | `spotlight_photo` | the choices the words speak of, one photo each, each with its year and place |
| 8 Why | `footage_mix` | one or two sentences: this is why the person said the words, over a new photo, the quotation not repeated |
| 9 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward out of the last good photo, then the closing question |

**Tools in a row:** two scenes in a row never share a tool, and one tool builds at most two scenes, so a story with
more events puts them as more frames or stops of the same scene.

When the style changes, change the template in the same change. When a new video of the style becomes the approved
example, make the template again from that example.
