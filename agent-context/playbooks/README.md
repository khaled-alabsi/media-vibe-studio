# Playbooks, styles and types

A video can be made at three levels of detail, each one inside the one above it:

1. **A playbook** names a general kind of video and says in a few lines what every video of that kind does
   (`playbooks/teaching.md`: a video that leaves the viewer able to do or explain something). It lists its styles.
2. **A style** is the flow of a video and the guidelines for designing its scenes. The flow is the scenes and their
   order (for example a quick part, then a detailed part). The guidelines say which tool shows what, how a scene looks
   and which designs are anti-patterns. It has a part for every worker (`styles/language-lesson.md`). Its `Playbook:`
   line names its parent. A video made in a style follows the playbook and the style.
3. **A type** is a variant of one style with a new design: other colours and theme, another voice and music, and where
   the owner asks, other tools and components for some scenes (`types/language-lesson/signature-cast.md`). It writes
   only what it changes, under the part of the worker it concerns; everything it does not name comes from its style.
   Where a type and its style differ, the type wins, the steps included.

The levels work like classes that extend each other. The owner's words: "Each step has own instruction and the concept
or the style or any other orchestrator class can add more instruction to this step or override them. So we have on the
left hand steps, on the right hand we have orchestrators. The orchestrators from top to bottom. Top is concept, then
style, and the bottom that overrides all is taste. It's like the concept in Java where a class inherits another class
or extends it and overrides its method."

A video names at most one style and one type. Without a type, the style is used as it is written. Without a style,
the video is made by the workers' own instructions, and the playbook only helps the planner choose a style.

## Workflows

Every video is made by a workflow: steps in order, taken from one packet of steps (`agent-context/steps/`). The base
workflow (`steps/base.workflow.json`) holds the steps every video shares. Each level changes its parent's workflow and
writes only what it changes, never its parent's steps again.

Each level has two files, side by side:

| File | Holds |
|---|---|
| `<name>.md` | The text: before the first heading and under `## For every worker`, what every step is told; under a step's heading (`## Planner`), what that step is told. |
| `<name>.workflow.json` | Only the steps and settings this level changes. A level that changes none has no such file. |

A level's parent is the one its `.md` names (`Playbook:` in a style, the folder of a type), never written again in the
JSON file. An example: the playbook `demo` adds a research step before the planner, and its style adds only a clip
search after it.

```json
{"steps": [{"add": "research", "before": "enumerate"}], "settings": {"research": {"sources": 8}}}
```

```json
{"steps": [{"add": "clip-search", "after": "research"}]}
```

- **Steps:** each change is `{"add": S, "before": T}` (or `"after"`, or neither for the end), `{"remove": S}`,
  `{"replace": S, "with": T}` or `{"move": S, "before": T}`, applied in order to the parent's list.
- **Settings:** keyed by step, each holding only the keys this level changes; a key set to `null` goes back to the
  step's default. The key `design` holds the look every step shares (colours, theme, voice, music), and what the
  build checks on every project of the level: `start_intro` (the first scene plays the project's short animated intro),
  `background_music_required`, `no_sound_effects` (no sound effect is laid on what moves; a scene's own `sounds` still play, each at
  one moment, quietly under the voice, with `shows` naming what on the picture makes it), `closing_question_scene` (the closing
  question has its own last scene), `closing_question_tool` (the tool that shows that scene's photo), `no_scene_titles` (no scene prints its title), `script_validated` (the project holds the script's
  `thread`, each scene's `turn` and each spoken line's `link`), `finding_told` (the English words of a video about a finding say the year of its events, never "years later",
  and do not open on the scientists or their test, unless the project says in `findingToldWhy` why this story is better so; the build also refuses a scene whose voice says a year that no picture of it shows), `character_told` (`mvs check-script` asks a script about a character of a film or a series for its `INTRODUCTION:`, `STORY LINES:`,
  `DISCUSSION LINES:`, `CRITICISM LINES:` and `ACTOR LINES:` lines), `person_introduced` (`mvs check-script` asks a script about a real person for its
  `INTRODUCTION:` line, whose words stand in its first third), `shortest_video_seconds` and `longest_video_seconds` (the build refuses a narration outside them, and `mvs check-script` a
  Short's script that is too short), `video_style_named` (the project names its style in `videoStyle`), `step_files_kept`
  (each step before the build leaves its result in `flow/<step>.md` beside the project, and the words check ends on "Rules broken: 0"; a new
  version of a finished video names that video's file in `flow/version-of.md` instead, or the `sample.json` of its Studio sample once
  the video is uploaded and its file deleted; where the workflow holds `script-quality-gate`, its
  file ends on "Script faults: 0" and `## Last hearing`, one row that says `yes` for each line the project speaks, word for word; where
  it holds `script-entertainment`, its file holds the three improvements and the two critics), `person_recording_played` (a free recording of
  the person is in the video, or `flow/research-enhancement.md` says where it was searched), `named_people_shown` (each person the words
  name stands in the project's `people` with their pictures, one of them on screen while the name is spoken, and every other name of two
  words or more in `otherNames`), `won_awards_shown` (a scene whose words say that somebody won an Oscar, an Emmy or a Grammy shows
  that award in one of its pictures, whose credit names it), `photo_sweeps_kept` (the life scene of the
  style may sweep to every photo, which constitution rule 37 allows once elsewhere), `drawing_looks` (the looks of
  `agent-context/base/drawing-looks.json` a video of the level draws one from at random with `mvs pick-drawing-look`; the project
  names it in `drawingLook`), `drawn_cast_named` (the project's `drawnCast` holds one written look for each person its drawings show, and
  each drawing names in `cast` who is seen, as `base/picture-protocol.md`, part 8, shows), `video_designs` (the types of the style that are a design of the whole video, of which the worker
  of a new video chooses one as constitution rule 44 says; the project names it in `videoType`, the reason in `videoTypeReason` and what a fresh reader said of the opening's picture in `openingMeaning`), `tools_left_out` (the tools no scene is made with),
  `tag_look` (every year, date and name tag has this one look; a version of a video accepted in an earlier look names that video in the project's `lookKeptWhy`,
  which keeps its tags, its tools and its box), `words_without_box` (the spoken words stand on the picture with a shadow and no dark box) and
  `opening_film_strip` (the first scene is a `sketch_strip`).
- **Reads:** `"reads": {"<step>": ["<run file>", ...]}` adds run files to what a step reads, for a level whose earlier
  steps write files the shared step does not know (who-is research reaches the planner and the scriptwriter this
  way). The step must be in the workflow, and each file must be written by an earlier step.
- **Text:** a level's part for a step is added after its parent's part. A heading ending in `(replaces)`
  (`## Scriptwriter (replaces)`) replaces only the parents' parts of the same heading, for a step's part and for a part
  every step reads (`## For every worker (replaces)`). The step's other parts stay: a style's
  `## Scriptwriter (replaces)` keeps its playbook's `Fact critic` part. The worker reads the heading without
  `(replaces)`. The constitution and the workers' own instructions (`context_map.json`) are never replaced.
- **A type** changes steps and settings as a style does: it is the lowest level, so its changes win over every level
  above it.
- **Checks:** every step a change names is in the packet, every file a step reads is written by an earlier step (or is
  the request), every tool is known, every part heading belongs to a step the workflow holds.

The headings each step reads are in its `step.json` (`parts`): `enumerate` reads `Planner`, `script` reads
`Scriptwriter` and `Fact critic`, `narrate` reads `Voice`, `direct` reads `Director and casting`, `work` reads
`Scene designer` and `Tools`, `finalize` reads `Assembly` and `Reviewers and final critic`. The who-is steps read
`Timeline research`, `Event ranking` (`rank-events`), `Research enhancement` (`research-enhancement`), `Story`, `Story
events and images` and `Story technique` (`write-story`, which takes the place of `enumerate`, so a who-is level writes
`Story`, never `Planner`), `Script technique` (`script`), `Script validation` (`validate-script`), `Script quality gate`
(`script-quality-gate`), `Script entertainment` (`script-entertainment`), `Scene plan` (`scene-plan`, which takes the
place of `direct`), `Words rule check` (`words-rule-check`), `Words against plan` (`words-against-plan`), `Draw
sketches` (`draw-sketches`), and `Scene review` (`own-look`, the maker's one look at the built video, with no helper). Any other heading is given to every step. A part for a step the workflow does not hold is refused,
so a playbook that replaces `direct` writes `Scene plan`, never `Director and casting`.

`mvs workflow --style <style> [--type <type>]` prints a video's compiled workflow, and `mvs run --style <style>
[--type <type>]` keeps it in the run folder and gives each worker its step's text, in skill mode and program mode
alike (`docs/ARCHITECTURE.md`, "Workflows"). A new step goes into the packet
as `steps/<step>/step.json`; a step one playbook needs (who-is research) is a step there too, added by that playbook's
workflow file.

## One place for every fact

| What | Where it is written (and only there) |
|---|---|
| What every video of a kind does | `playbooks/<playbook>.md` |
| A step any workflow can use | `steps/<step>/step.json` |
| The steps and settings a level changes | `<level>/<name>.workflow.json`, beside the level's `.md` |
| The flow and the scene-design guidelines, including anti-patterns | `styles/<style>.md` |
| A variant look, voice, music or tool choice for some scenes | `types/<style>/<type>.md` |
| What the owner said about a video | the style's part of the worker it concerns, and a row in `audits/<style>-feedback.md` |
| How a tool works | its `contract.json` in `renderer_web/templates/` |

A fact is written once. The other places point to it: a style names its types on its `Types:` line, a playbook names
its styles on its `Styles:` list, a type names its style on its `Style:` line.

## Keeping the definitions true

- When the owner gives feedback, decide first which level it belongs to: the flow or a design guideline of the style
  (it goes in the style), a look that only one variant should have (it goes in the type), or a rule for every video of
  the kind (it goes in the playbook). Write it at that level in the same turn.
- When a type needs something its style forbids, or a style bullet contradicts a playbook bullet, the conflict is
  resolved in the same turn: the owner's latest word decides, the loser is rewritten or deleted where it stands.
- After any change to a playbook, a style, a type or a step, run `python scripts/check_playbooks.py`. It prints every
  broken link between the levels, every type part with no matching part in its style, and every level whose workflow
  cannot be built; it must print nothing.

When the owner asks for a new design, `agent-context/design-brief.md` says what he means by it and holds all his feedback on
designs so far; it is read first and kept up to date.

## Files

- `playbooks/<playbook>.md`: `# Playbook: <name>`, a `Fits:` line, the general description, and `Styles:` with one line
  per style.
- `styles/<style>.md`: `# Style: <name>`, a `Fits:` line, a `Playbook:` line, then one part per worker. A style with
  types may name the type a new video takes when none is chosen with a `Default type:` line (``Default type:
  `film-set` ``); a project that names no type is made in the style as it is written.
- `types/<style>/<type>.md`: `# Type: <name>`, a `Style:` line, a `Changes:` line naming what it changes in a few
  words, then only the worker parts it changes.

## Playbooks now

- `teaching`: styles `language-lesson`, `software-explainer`, `chalkboard-lesson`.
- `news-report`: style `news`.
- `who-is`: who an interesting public figure is and how they became that, a short biography; its workflow
  (`who-is.workflow.json`) makes sixteen steps: timeline research, event ranking (each event scored from 0 to 10),
  research enhancement, story (in place of the planner, with its images), scriptwriter, script validation (the maker checks
  and mends the script as a whole: it flows and sounds like a story), script quality gate (a fresh subagent hears whether each
  line is led to and explained), script entertainment (one subagent improves, a second criticizes, twice), words rule check, voice, scene plan (in place of the director), words-against-plan check, draw sketches, scene designer, the
  maker's own look and assembly; styles `who-is-actor`, `who-is-politician`, `who-is-singer` and `who-is-place` (an interesting place in place of a
  person, with the types `vacation`, `hidden-gem`, `horror` and `special`, one for each kind of place). The long
  actor style `who-is-actor_long_15` adds a seventeenth step after the script validation, the copyright review
  (`steps/copyright-review/`, part heading `Copyright review`): a separate reviewer judges every part about an
  existing work, and the whole script, before the voice is made.
- `film-and-series-character`: one character of a film or a series in each video, what is great about them, what people
  hold against them and how they stand to the others; who-is's research, story and script steps, with a copyright review
  before the voice, the drawings and the build; styles `star-trek` and `stargate`.
- `discovery`: one discovery told to the average person, entertainment first; its workflow (`discovery.workflow.json`) makes many small
  steps: the questions a curious reporter asks, research in four parts, a full and a simple explanation, a score and its seconds for each part, the opening a fresh listener
  picks, the order of the ideas, a fresh listener who says what it still wants to know, and a gate that hears whether the words are too hard or talk down; one style for each kind of
  discovery, each with a step of its own: `discovery-important` (how near it is to people's lives), `discovery-interesting` (the
  explanations the viewer weighs), `discovery-boring` (the one thing anybody would repeat), `discovery-hard` (the question anybody can
  try) and `discovery-known` (the what if).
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
- `what-if`: an imagined situation that never happened, such as a fight between two fighters of different times,
  argued from sourced facts about two real subjects and shown with invented, drawn characters; its workflow
  (`what-if.workflow.json`) adds the premise, its research, the outcome argument, the turns and the imagined drawings;
  style `what-if-fight`.
- `live`: a very active video carried by talking avatars, the screen changing around who speaks; no style yet.
- `recording`: the owner's own game or app recording, his words made clearer and spoken by his cloned voice and
  his avatar in a small circle over the game film; no style yet.
- `conversation`: real people talking with each other in one real place; style `podcast`, paused by the owner (its
  avatars failed).
- `music-video`: a video for a song a music model made, carried by design the program renders, with only short video model
  scenes cut in. Five styles are drawn by the song visualizer, each with a workflow of its own from the song to the upload:
  `sport-film` (nine steps), `fractal-dive` (eight steps), `dancing-music` (eight steps), `dream-dance` (ten steps) and `3d-world` (nine steps). Their first two and last two steps are the same:
  measure the song, find its idea, draw the draft, finish the video. `sleep-loop` (four steps) makes hours of sleep music over one picture
  that repeats with no seam. Four styles show a singer:
  `avatar-singer`, `video-model-clip` (the short video model scenes), `techno` and `avatar-design-video-mix` (to be done).
