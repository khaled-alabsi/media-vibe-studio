# Concepts, styles and tastes

A video can be made at three levels of detail, each one inside the one above it:

1. **A concept** names a general kind of video and says in a few lines what every video of that kind does
   (`concepts/teaching.md`: a video that leaves the viewer able to do or explain something). It lists its styles.
2. **A style** is the flow of a video and the guidelines for designing its scenes. The flow is the scenes and their
   order (for example a quick part, then a detailed part). The guidelines say which tool shows what, how a scene looks
   and which designs are anti-patterns. It has a part for every worker (`styles/language-lesson.md`). Its `Concept:`
   line names its parent. A video made in a style follows the concept and the style.
3. **A taste** is a variant of one style with a new design: other colours and theme, another voice and music, and where
   the owner asks, other tools and components for some scenes (`tastes/language-lesson/signature-cast.md`). It keeps the
   style's flow: the same scenes in the same order. It writes only what it changes, under the part of the worker it
   concerns; everything it does not name comes from its style. Where a taste and its style differ in a part the taste
   names, the taste wins. A taste never changes the flow.

A video names at most one style and one taste. Without a taste, the style is used as it is written. Without a style,
the video is made by the workers' own instructions, and the concept only helps the planner choose a style.

## One place for every fact

| What | Where it is written (and only there) |
|---|---|
| What every video of a kind does | `concepts/<concept>.md` |
| The flow and the scene-design guidelines, including anti-patterns | `styles/<style>.md` |
| A variant look, voice, music or tool choice for some scenes | `tastes/<style>/<taste>.md` |
| What the owner said about a video | the style's part of the worker it concerns, and a row in `audits/<style>-feedback.md` |
| How a tool works | its `contract.json` in `renderer_web/templates/` |

A fact is written once. The other places point to it: a style names its tastes on its `Tastes:` line, a concept names
its styles on its `Styles:` list, a taste names its style on its `Style:` line.

## Keeping the definitions true

- When the owner gives feedback, decide first which level it belongs to: the flow or a design guideline of the style
  (it goes in the style), a look that only one variant should have (it goes in the taste), or a rule for every video of
  the kind (it goes in the concept). Write it at that level in the same turn.
- When a taste needs something its style forbids, or a style bullet contradicts a concept bullet, the conflict is
  resolved in the same turn: the owner's latest word decides, the loser is rewritten or deleted where it stands.
- After any change to a concept, a style or a taste, run `python scripts/check_concepts.py`. It prints every broken
  link between the levels and every taste part with no matching part in its style; it must print nothing.

When the owner asks for a new design, `agent-context/design-brief.md` says what he means by it and holds all his feedback on
designs so far; it is read first and kept up to date.

## Files

- `concepts/<concept>.md`: `# Concept: <name>`, a `Fits:` line, the general description, and `Styles:` with one line
  per style.
- `styles/<style>.md`: `# Style: <name>`, a `Fits:` line, a `Concept:` line, then one part per worker.
- `tastes/<style>/<taste>.md`: `# Taste: <name>`, a `Style:` line, a `Changes:` line naming what it changes in a few
  words, then only the worker parts it changes.

## Concepts now

- `teaching`: styles `language-lesson`, `software-explainer`, `chalkboard-lesson`.
- `news-report`: style `news`.
- `who-is`: who an interesting public figure is and how they became that, a short biography made in five steps
  (who, research, content, images with sources, video); styles `who-is-actor` and `who-is-politician`.
- `review`: someone who checked a thing tells the viewer how good it is, with a verdict, the evidence, the good and the bad,
  and a score card; style `app-review`.
- `benchmarking`: several contenders given the same task and checked the same way, ranked with the evidence for each,
  ending on a ranking table; styles `large-language-model` and `title-fight` (two models, each test a round).
- `game-benchmarking`: games a language model built, each played from its own films, to find where the model's limit
  is; loud and alive from the first second, the tone following each result, a fun design and no jokes in the words;
  style `game-build`.
- `experiment`: one thing run again and again while one setting at a time changes, reporting how much each setting
  moved the result and why; style `hardware-speed-research`.
- `configuration`: one local model set up on one machine setting by setting, getting to the point at once and ending
  on the setup to copy; styles `local-model-configuration` (a desktop PC) and `laptop-card-trials` (one laptop
  graphics card, with trials of real work on the laptop's screen).
- `live`: a very active video carried by talking avatars, the screen changing around who speaks; no style yet.
- `recording`: the owner's own game or app recording, his words made clearer and spoken by his cloned voice and
  his avatar in a small circle over the game film; no style yet.
- `conversation`: real people talking with each other in one real place; style `podcast`, paused by the owner (its
  avatars failed).
