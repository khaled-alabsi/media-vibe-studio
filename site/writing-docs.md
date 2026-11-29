# Writing Docs

Instructions for AI agents writing the pages of the Media Vibe Studio documentation website.

The reader wants to make a video with Media Vibe Studio and knows the command line, but not Media Vibe Studio.
Explain what is specific to Media Vibe Studio, not the basics.

## Flow

Write prose that reads like one person explaining something to another.
Never split a thought into short sentences that the reader has to glue back together.

- When a sentence states a fact and then its consequence, keep the part the reader needs,
  usually the consequence, and drop the other.
  Keep both only when the reader needs the cause to decide, like a reason to prefer one option.
- Write the consequence as the main clause,
  as in "An empty section of `request.md` changes nothing",
  never as a tail like ", which means …" or ", which lets you …".
- Leave two separate facts as two sentences.
- Lead with the subject the paragraph is about.
  A short reason can go first, as in "Since X, Y", but a long reason never trails behind the result.
- When an instruction only makes sense with a picture of what the reader sees,
  like the presenter standing in a corner of a scene, give that picture first in one sentence.
- Use "then" only for time, never to mean "as a result".
- Never join a cause and its result with ", so". Keep the result as the main clause and drop the
  cause, or lead with "Since" and a short cause.
- Put an instruction in the same sentence as its reason instead of leaving it alone after a fact.
- When a sentence starts with "This" or "That" only to point back,
  merge it into the sentence before it.
- Use a colon only before a list, a code block, or a quoted example, never to join two clauses.
- Never use an em dash.
- Write full sentences, not fragments like "Only for a tall video."
  A list item that names one thing, like an option, can open with a noun phrase,
  as in "Length of the video, in seconds."
- Read the paragraph aloud, and when it sounds like a list of facts,
  join the sentences that belong together.

### Examples

Split cause and result:

- Bad: "A run without `--resume` starts over. Pass `--resume` to continue a stopped run."
- Good: "Since a run without `--resume` starts over, pass `--resume` to continue a stopped run."

"then" for a result:

- Bad: "`--about-duration` is only a wish. The video can then be longer than asked."
- Good: "With `--about-duration`, the video can be longer than asked."

Consequence as a tail:

- Bad: "No worker reads an empty section of `request.md`, which means it changes nothing."
- Good: "An empty section of `request.md` changes nothing."

Lone instruction:

- Bad: "`run --item` makes the scene again, but not the video.
  Run `--phase 6` afterwards."
- Good: "`run --item` makes the scene again but not the video,
  and you need to run `--phase 6` afterwards to join it."

Pointer sentence:

- Bad: "Name each picture of `resources/` in `request.md` as `resource:<file name>`.
  This tells the workers where to use it."
- Good: "Name each picture of `resources/` in `request.md` as `resource:<file name>`
  to tell the workers where to use it."

Trailing reason:

- Bad: "The video comes out without the presenter and the run ends as not whole
  because no machine could make her clips."
- Good: "Because no machine could make her clips, the video comes out without the presenter
  and the run ends as not whole."

Colon as a joint:

- Bad: "Prefer `--about-duration`: nothing is refused for its length."
- Good: "Prefer `--about-duration`, because nothing is refused for its length."

## Only what the user needs

The docs serve the person who makes videos with Media Vibe Studio, not the agent who built it.
A sentence earns its place only when it changes what the reader does or saves them a surprise.

- A fixed bug is now correct behavior and needs no sentence,
  and neither does any behavior the reader already expects.
- Describe the result the reader can see or use, never how Media Vibe Studio gets there,
  like the worker that decides it, the check that refuses it, or the files of a run folder.
- When an internal detail explains a surprise, keep the surprise and what to do about it,
  and drop the mechanism.
- Every fact says what the reader does with it, or goes.
  Write the use, not the fact behind it: "Pass `--resume` to continue a stopped run",
  not "A stopped run stays on disk, which lets you continue it with `--resume`".
  An option like `--kind silent` comes with the case it serves, like a feed that plays muted.
- A page never repeats the full list of options that `mvs --help` already prints.
- Cut every sentence that a user would not miss if it were gone.

### Examples

Fixed bug told as a feature:

- Bad: "A run that resumes after a crash keeps the scenes it already made."
- Good: cut it, since keeping finished scenes is what the reader expects.

Internal mechanism:

- Bad: "`--about-duration` stores `isDurationHard: false` in `00_input.json`,
  and the length checks are skipped."
- Good: cut it, or, when the result surprises the reader, say what they see:
  "With `--about-duration`, the video can come out longer or shorter than asked."

Cleanup the user never sees:

- Bad: "The draft works in `.draft-run/` and removes the folder once `request.md` is written."
- Good: cut it, and keep only the case the reader meets:
  "A draft that stopped goes on when you give the same command again."

Expected behavior:

- Bad: "The narration is spoken in the language that `--language` names."
- Bad: "The scenes play in the order of the plan."
- Good: cut both.

Mechanism behind a surprise:

- Bad: "FlashHead-Lite needs about 15 s of work for every second of the presenter's clip,
  which makes the last phase slow."
- Good: "The presenter makes the last phase much slower."

## Length and shape

Say each idea in the fewest words that keep it clear, and stop once the reader has what they need.
Cut every clause that repeats another one or tells what the reader already expects,
like "the video plays the scenes one after the other".
A paragraph holds one idea, and cutting comes before reshaping.
Count the ideas, not the sentences, since three long sentences with two facts each
are a wall of text.

When the content truly needs the room, break it up by idea:

| Shape            | When                                                             |
| ---------------- | ---------------------------------------------------------------- |
| Short paragraphs | Each idea follows from the one before.                           |
| Table            | Many small, connected items share the same fields, like options. |
| List             | The items are parallel and stand on their own.                   |

Keep a table to three columns and short cells, since a wide table breaks on small screens.

Start a new paragraph whenever the idea changes, even after a single sentence.
Each list item is one idea, which can take more than one sentence.
Never turn the sentences of a paragraph into items,
since a list that still reads as a paragraph without its bullets was a paragraph all along.

### Examples

Wall of text, with the face, the place, and the kinds of video mixed in one block:

```md
A narrated video has a presenter.
The default face is `young-woman`.
`--presenter man` picks another face.
`--presenter none` leaves her out.
She stands in a corner, above the captions.
A silent video, an animation, or an image has no presenter.
```

Good, one paragraph for each idea:

```md
A narrated video has a presenter, `young-woman` by default, who stands in a corner above the
captions. Pick another face with `--presenter man`, or leave her out with `--presenter none`.

A silent video, an animation, or an image has no presenter.
```

List of sentences (bad):

```md
- `--format` picks the shape.
- `--presenter` picks the face.
- `--about-duration` sets the length.
- `--duration` sets the length too.
```

Good, a list of ideas, or no list at all when the ideas are this few:

```md
- **Shape:** every video is tall, 1080 x 1920, unless you pass `--format landscape`.
- **Presenter:** `young-woman` speaks the narration,
  and `--presenter` picks another face, or `none`.
- **Length:** `--about-duration 60` asks for about a minute,
  and `--duration 60` refuses a plan or a script that is far off it.
```

## Structure

Before writing, list the questions the reader comes with, and give each one a section
whose heading names it.
Each fact lives under the one heading it answers, and a sentence that answers another question
moves there, even when it came to mind while writing the current section.
Facts of one kind, like every way to make one scene again, sit together in one section.
Inside a section, start with what the reader does, and follow with the details and the exceptions.

To check a page, read each heading and ask of every sentence below it whether it answers it.
A sentence that fails moves to the section it answers, or goes.

## Page intro

The first prose paragraph of a page is one sentence that says what the reader can do with it,
like "A request folder lets you write what each worker should do before the video is made."
It has no room for option names, implementation details, or a second sentence.

## Command examples

A command in the docs shows one usage in the fewest options that make it clear,
and runs as written from the folder the page names.

## Line breaks in the source

Line breaks only change how the source looks in an editor, never the text.
Write the sentences first, and never shorten, split, join, or reorder one to fit a line.

A paragraph in the source should look like a paragraph,
not like a column of one-line sentences that reads as a list.
Fill each line up to 100 characters, and break it at the last sentence end or clause boundary
that fits, like after a comma or before "and", "which", or "because".
A new sentence can start in the middle of a line, and a break never falls inside a phrase.
When a break would leave a short tail of a sentence alone on the next line,
move it to an earlier boundary, like before the verb, to keep the two lines close in length.

### Examples

One sentence on each line:

```md
A request folder holds `request.md` and `resources/`.
Fill only the sections you care about.
A section you leave empty changes nothing.
```

Good, filled lines that break at sentence ends:

```md
A request folder holds `request.md` and `resources/`. Fill only the sections you care about.
A section you leave empty changes nothing.
```

Good, a long sentence broken at a clause boundary:

```md
`run --request` uses the PNG, JPG, and SVG pictures of `resources/`,
and names every other file there in one warning.
```

A short line left behind because the next sentence starts on a new line:

```md
`new-request --draft` writes the plan of the video into `request.md`,
and draws nothing.
Change what you want, then run the folder with `run --request`.
```

Good, the next sentence continues the short line:

```md
`new-request --draft` writes the plan of the video into `request.md`,
and draws nothing. Change what you want, then run the folder with `run --request`.
```

A short tail alone on the next line:

```md
A scene that `run --item` makes again keeps the words and the voice it had before,
and its timing.
```

Good, broken before the verb:

```md
A scene that `run --item` makes again
keeps the words, the voice, and the timing it had before.
```
