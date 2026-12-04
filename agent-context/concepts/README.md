# Concepts, styles and tastes

A video can be made at three levels of detail, each one inside the one above it:

1. **A concept** names a general kind of video and says in a few lines what every video of that kind does
   (`concepts/teaching.md`: a video that leaves the viewer able to do or explain something). It lists its styles.
2. **A style** is one detailed way to make a video of its concept, with a part for every worker
   (`styles/language-lesson.md`). Its `Concept:` line names its parent. A video made in a style follows the concept
   and the style.
3. **A taste** is the same style a little different: other characters, another voice, other music, another setting
   (`tastes/language-lesson/signature-cast.md`). It writes only what it changes, under the part of the worker it
   concerns; everything it does not name comes from its style. Where a taste and its style differ, the taste wins.

A video names at most one style and one taste. Without a taste, the style is used as it is written. Without a style,
the video is made by the workers' own instructions, and the concept only helps the planner choose a style.

## Files

- `concepts/<concept>.md`: `# Concept: <name>`, a `Fits:` line, the general description, and `Styles:` with one line
  per style.
- `styles/<style>.md`: `# Style: <name>`, a `Fits:` line, a `Concept:` line, then one part per worker.
- `tastes/<style>/<taste>.md`: `# Taste: <name>`, a `Style:` line, a `Changes:` line naming what it changes in a few
  words, then only the worker parts it changes.

## Concepts now

- `teaching`: styles `language-lesson`, `software-explainer`, `chalkboard-lesson`.
- `news-report`: style `news`.
- `review`: someone who checked a thing tells the viewer how good it is, with a verdict, the evidence, the good and the bad,
  and a score card; style `app-review`.
- `benchmarking`: several contenders given the same task and checked the same way, ranked with the evidence for each,
  ending on a ranking table; style `large-language-model`.
- `experiment`: one thing run again and again while one setting at a time changes, reporting how much each setting
  moved the result and why; style `hardware-speed-research`.
- `live`: a very active video carried by talking avatars, the screen changing around who speaks; no style yet.
- `conversation`: real people talking with each other in one real place; style `podcast`, paused by the owner (its
  avatars failed).
