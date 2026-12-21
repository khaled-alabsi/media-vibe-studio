# Example and template of the quotation style

**The example** is the Studio sample "Keanu Reeves: Going too slow" (`studio/samples/keanu-reeves-quotation/`), the
first video of the style. Open its `project.json` before you plan a video of this style: it shows every scene's tool,
its data, its context, its spoken words and its events, and its `media/` shows what each picture is.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card that
names what goes there, every spoken line a sentence that says what it tells, and every source, row, year, place and
quote a placeholder. A new video of this style starts as a copy of `template/` in `output/<name>/`: put the person's
photos and the drawings into `media/` and write the words. The words open the video and come back before its end in
every video; every other scene is guidance and can be redesigned to the person's story.

The video draws in the film-set look of the who-is actor style: light photos, and drawings in three colours.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the person's best known words typed as a transcript over a close photo, the source under them |
| 2 The take | `set_take` | what the person was doing then, written on a clapperboard: the film, then the question asked |
| 3 The first event | `year_ruler` | the place, then a drawing of the moment the words grow from, on a ruler of years |
| 4 A quote | `text_card` (kind `quote`) | the person's own name for that event, right after its story, on a quote card |
| 5 The years between | `year_ruler` | one picture to an event, the ruler moving to each year the voice says |
| 6 Later words | `text_card` (kind `quote`) | what the person said of those years later, over a photo not used before |
| 7 The choices | `tour_photos` | the choices the words speak of, one stop each, each with its year and place |
| 8 Why | `set_take` | when and to whom the person said why, on a clapperboard, then the words |
| 9 The words again | `transcript_quote` | one sentence on what the words mean now, then the words again over a new photo |
| 10 The question | `brush_photo` | a pause of 1.5 s while the brush paints in the last good photo, then the closing question |

**Tools in a row:** two scenes in a row never share a tool, and one tool builds at most two scenes, so a story with
more events puts them as more frames or stops of the same scene.

The template is made by a script of the owner's private repository from the example. When the style changes, or a new
video of it becomes the owner's approved example, make the template again from that example in the same change.
