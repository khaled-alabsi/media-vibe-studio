---
name: media-vibe-studio
description: The media-vibe-studio skill (formerly the vibe2video and d2v skill). Makes a narrated educational MP4 with animated diagrams from a topic or a Markdown document using this repository's d2v program, or on request one still PNG picture, a video without a voice, one scene's animation as an MP4 or a looping GIF, or a storyboard (every shot of the
  planned video drawn as one picture in seconds, with no model, before anything costly is made), with the agent running this skill (a harness such as Claude Code) answering every worker call that d2v's built-in model would answer - the planner, scriptwriter, fact critic, creative worker, director, casting, scene designer, enhancer, picture writer, picture critic, reviewer and final critic - while d2v still speaks the narration with its local voices, renders, checks every answer and assembles the video. Use when the user asks to make a Media Vibe Studio or d2v video (diagram to video) through the skill or the harness, to make a storyboard or a design draft of one, to make one step by step together or continue a project draft, to play the d2v workers yourself, or to run d2v without a local or remote model.
---

# media-vibe-studio: d2v through a harness

You make a d2v video by answering, one request at a time, every question d2v would otherwise send to a language
model. d2v writes each request to a file, waits for your answer, checks it exactly as it checks a model's, and asks
again with the findings when it refuses. Everything else (voices, rendering, assembly, every check) stays d2v's.
The same run can make a narrated video, a video without a voice, one scene's animation or one still picture; you answer
the same workers for each.

This is the second way to run d2v. The first, `mvs run` with its built-in model, stays and works without you.

## Constitution

**Parent: `AGENTS.md` at the repository root, when present.** It governs this skill. Where this file is silent,
the parent applies; where this file would contradict it, this file is wrong.

- **The request's instruction is the rule.** Play the worker exactly as its `# Instruction` says, for the message
  under `# Message`. Never use what you know of d2v's code to pass a check the instruction does not teach: the video
  must be as good as the instruction asks, not merely accepted.
- **The constitution is part of every instruction.** Every `# Instruction` carries the constitution (`agent-context/base/constitution.md`):
  its rules hold for every worker, every step and every style, and no style or instruction you read overrides them.
  Two of its groups stand in files of their own and reach only the workers they concern: recordings of a game or an
  app (`constitution-recordings.md`, rules 16, 22, 26) and how a version is made and judged
  (`constitution-production.md`, rules 9, 14, 15, 21: the critic rounds, the draft and final voice, extending a tool).
- **Answer only through `mvs answer`.** Never write into the run folder, the records or the phase files: d2v writes
  every file from your answer, and its checks read only what it wrote.
- **Every word of a video you show the owner outside a run follows the style and the outline instructions too.** An
  agenda, an abstract, a title or a script draft sent in chat or on Telegram is written only after reading the style's
  file, its concept, its taste, its feedback register (`agent-context/audits/<style>-feedback.md`),
  `docs/voice-models.md` and `agent-context/instructions/outline.md`, all before the first action on the video, and each
  line is checked against them before it is sent. Every correction the owner gives becomes an item of the style's
  register and a rule where it is read, in the turn it is given: the title names the model, the machine as "my PC" and each thing tested, never a question; the parts follow the
  style's order. **Why:** an agenda and abstract for a speed-test video were sent with a question as the opening and
  "a home PC" before the style was read, and the owner: "did you read the rule?"
- **Before any video, a draft too, read the constitution whole, then the concept's and the style's files.** Do it
  before the first action on the video, never from memory of an earlier video. The director's answer uses the scene
  tools the style names (the actor style's film reel) and the picture kinds it asks for, whoever writes it: before it
  goes out, read it against the style file and put back every tool the style names that it dropped. **Why:** an actor
  video was planned with no film reel and with wide drawings sliding on backgrounds, and the owner, on its first
  scenes: "Why then its look nothing like the last video".
- **A `mvs build` asks no reviewer, so you run constitution rule 9 (`constitution-production.md`) yourself.** Before any version of a built project
  goes to the owner, a fresh critic subagent judges it (frames every 4 seconds, the script's words, the constitution,
  the concept, the style, the taste and the style's feedback register), you fix every fault it names, and this runs
  three rounds. Before you send any video, a draft too, a fresh helper checks it against the constitution and the
  task's quality gate. **Why:** two drafts built with `mvs build` went to the owner with no critic, and both came back "Bad".
- **A draft never speaks the expensive final voice.** Every draft, a `mvs build` of a project included, speaks
  Kokoro at the final voice's measured pace (`docs/voice-models.md`, "A draft speaks Kokoro at the final voice's
  pace": the owner's copied voice is drafted in `bf_isabella` at 1 / 1.109). The copied or cloned voice is made only for
  the final version, after the owner's changes. **Why:** a draft was built in the copied voice, an hour for 13 lines,
  and the owner: "there is a rule to draft with a cheap voice ... why are you not reading instructions?"
- **One JSON object per answer**, matching the JSON Schema at the end of the request, with nothing before or after it.
- **Only the critics are played by a subagent: the reviewer, the fact critic, the picture critic and the final critic.
  Every other worker and every step is you, never a subagent** (the research steps, the planner, the scriptwriter, the
  creative worker, the director, casting, the scene designer, the enhancer, the picture writer). The owner's words:
  "All are you. All. Never sub-agent. Only the critic is subagent." `mvs workflow --style <style>` lists every step and
  the workers each step asks; of those, the four critics above go to a subagent and the rest are yours. A step loops
  until its checks and its critic pass (the script goes back to you after each refused check or major fact fault);
  only the creative round runs once. A critic that did not write the work judges it
  with fresh eyes. One reviewer subagent may answer the reviewer requests of every scene of the same run and one
  picture critic subagent every picture critic request; the fact critic and the final critic each get a new one. Without
  subagents, judge the stills yourself after opening every image file. A helper script that answers a critic with a
  ready-made accept is you judging, not a fresh critic. Never tell a critic to count a fault as minor: when the tool
  cannot fix it (a wide picture left as a band in a tall frame), the scene changes its picture or its tool, and the
  fault stays as the critic named it. **Why:** a coordinator told the reviewer that wide pictures in bands were minor,
  the style calls them a fault, and a whole run of such scenes passed and went to the owner. **Why:** the owner, after a run whose reviews the maker
  answered itself: "I think the critic step is not being tough enough ... the critic need to be also in a sub agent."
- **The mood worker is answered by you, never by a subagent.** A run made with `--personality <name>` (a file of
  `assets/voice-personalities/`) asks it once before the narration is spoken: for each spoken line, its kind and the mood
  that personality says it in, by the rules the request quotes. A run with no personality, or with no voice, never asks it,
  and a line you leave out, or give a mood the request does not list, gets the mood of its kind by the program's own rule.
- **Give your run its own request folder, so it never waits for another agent's run.** Before you start a run or a
  `--draft` with the `harness` profile, run `pgrep -fl "profile harness"` (Windows PowerShell:
  `Get-CimInstance Win32_Process | Where-Object CommandLine -like "*profile harness*"`). Every skill-mode run reads and writes
  `.harness/request.md` unless `MVS_HARNESS_DIR` names another folder, so when one runs, start yours with
  `MVS_HARNESS_DIR=$PWD/.harness-<your task>` and give every `mvs answer` the same variable. Never wait for the
  other run to end. **Why:** a draft started beside another session's skill-mode run wrote its planner request over
  that run's scene request; the next session waited for that run to end, and the owner: "you have your own worker,
  why are you waiting for someone else?"

## Setup check

Skill mode needs no language model and three models on this machine, because you answer every request and d2v speaks,
draws and makes the presenter itself: one voice model for every language (Chatterbox Multilingual, 3.21 GB), one picture
model (FLUX.2 klein 4B, 5.48 GB; SDXS-512, 1.77 GB, on a card of 6 GB) and one presenter model (AnyTalker 1.3B,
24.67 GB, about 3 hours of work per minute of video on an 8 GB NVIDIA card), 33.35 GB together and 33.56 GB with the
0.21 GB base kit. When they are not on disk, run the wizard from the repository root; it lists six setups (`least`, `voice`,
`voice-pictures`, `standard`, `small-nvidia`, `second-machine`) with each one's download size, graphics memory and the
free disk, asks which one, and fetches it. A user who has not chosen is asked, never given the standard one, because it
is 33.56 GB:

```bash
mvs setup-skill-mode              # asks which setup; --setup standard --yes skips the questions
```

From the repository root, these must exit 0 before a run; stop and report the line they print when one does not:

```bash
mvs fetch-assets                  # the voices, the speech and image models, the font are on disk
mvs models --profile harness      # every role resolves to `harness:agent`
```

On a machine set up with `setup-skill-mode`, skip the `fetch-assets` line: it would download every model the machine
may use, the ones the setup left out included. That machine's run needs the `narration` lines the wizard printed in
`playbook.local.json`, and AnyTalker's weights are not yet used by d2v's presenter step (FlashHead-Lite makes the
clips today).

## Workflow

1. **Start the run in the background** from the repository root, with the `harness` profile, and keep its console
   (before it, even for a draft, read the constitution whole, then the concept's and the style's files):

   ```bash
   mvs run --profile harness --topic "<subject>" --duration 90 --language en \
     --output output/<name>.mp4
   ```

   A document instead of a topic: `--document input/<file>.md`. In Claude Code, run it with `run_in_background`
   and watch its output for the lines below (the Monitor tool, re-armed when it ends).

   **Before you start it, read the free memory for the models the run loads by itself later**: the voice in phase 3
   (Chatterbox, about 3.2 GB), the picture model in phase 5 and the presenter's clips in phase 6, all on this machine
   unless a setting sends them elsewhere. Read `top -l 1 -n 0 | grep PhysMem` on macOS, `free -h` on Linux, `nvidia-smi` for an NVIDIA card's memory
   (and what another program holds, such
   as a language model in LM Studio). When the voice does not fit, the run will stop in phase 3: start it only once
   the memory is free, or with the voice set to another machine or a smaller voice; when no presenter machine is on,
   say so to the user before the final version (`--presenter-final`), which needs one; the draft, which is what a
   new run makes, needs none. **Why:** a skill-mode run was started with 81 MB
   free beside another agent's 17 GB model; the planner and the script were answered, and the voice then failed with
   "MPS ... Insufficient Memory".

   **Phase 3 checks every spoken line**: the speech-to-text server writes down what the voice said, and a line with
   missed or extra words is spoken again at another pace, up to 2 times. `--no-voice-check` turns it off; a server
   that does not answer records the check as not run, and the run goes on. The finished sound is brought to -14 LUFS
   with a -1.5 dB peak limit, and the music repeats on a bar line.

   **The run is tall (1080 x 1920) with a talking presenter the planner picks, `young-woman` when none fits**, the owner's standing
   choices, set by `video.defaultFormat` and `presenter.defaultFace` in `playbook.default.json`; the command above
   needs no flag for them. Add `--format landscape` only when the user asks for a wide video, and `--presenter none`
   only when they ask for none. An image is always wide; a silent video, an animation and an image take no presenter.

   **A video with a presenter is made in two versions: the draft first, the final after the user's changes.** The
   avatar's clips take hours (about 15 s of work a second of narration), and a video is changed several times before it
   is right, so a new run makes the draft (`presenter.defaultStage` is `draft` in `playbook.default.json`, the
   owner's standing choice; the command above needs no flag). In the draft the presenter is her still portrait
   (`assets/presenters/<face>.png`, else the first frame of the face's listening clip) held for each spoken scene's
   length, laid exactly where her talking clip will be; the voice, the scenes, the music and the layout are the final
   video's. No presenter model is called and no GPU or other machine is used, so the draft needs no machine for her and
   is never `NOT WHOLE` for her clips; the run's last lines say `draft: the presenter is a still photo` and the command
   for the final version. The same holds for the faces of script characters. The order of the work:
   1. Make the draft, look at its frames as step 7 says, have a fresh helper check it against the constitution and
      the task's quality gate, and send it to the user as the draft ("her face is a photo
      here; the animated version comes after your changes").
   2. Take the user's changes the usual way (`--item <scene> --reason ...`, `--phase 6` for a new music or presenter,
      `reset-to`), each one assembling a new draft. Every one of them is cheap, since no avatar is made.
   3. When the user has no more changes (or asks for the final version), make it from the same run folder, from
      the repository root:

      ```bash
      mvs run --profile harness --output output/<name>.mp4 --resume --presenter-final
      ```

      It makes only her talking clips (on the machines named below) and assembles again: the scenes are not drawn
      again, no worker is asked a request, and the final critic's review of the draft is kept. Its last line says
      `final: the presenter is animated`. Send the final version, and tell the user it is the animated one.
   A run that the user wants animated from the start (they say "no draft", "the final version at once") takes
   `--presenter-final` on its first line instead. `run_input["presenterStage"]` in `00_input.json` and `presenterStage`
   in `06_report.json` record which version a folder holds.

   **A request folder works the same through the skill.** When the user gives one (or asks for one: `mvs
   new-request input/<name>` writes `request.md` with a section per worker and `resources/` for pictures), start
   the run with `--request input/<name>` in place of `--topic`; its "Idea:" line is the subject, and its length and
   language lines count when `--duration` and `--language` are left out. d2v hands each worker its own section: the
   planner's, scriptwriter's, director's and scene designer's requests (the enhancer's too) carry a block headed "THE
   OWNER'S INSTRUCTIONS FOR THIS VIDEO". Play that block above the instruction's general rules wherever the two
   conflict; the answer's schema and the checks still hold. The director's and the scene designer's block list the
   user's pictures as `resource:<file name>`: use one exactly so as an object's or a scenery's `src` (casting never
   judges it), and never a name the block does not list, which is refused as `RESOURCE_UNKNOWN`. A screen recording
   (an `.mp4`, listed with its size and length) is used only as a `motion` object's `src`, placed and sized like a
   screenshot of the same step; the program plays it inside the box for the scene's time, from `clip_start` seconds
   when the object gives one, and any other place refuses it as `CLIP_PLACE`. Read only the block
   your request carries, never `request.md` itself: each worker gets its own section and no other's. A drafted folder
   (`mvs new-request input/<name> --draft --topic "..."`) runs the planner, scriptwriter, fact critic, director
   and casting requests as phases 1, 2 and 4 of a run in `input/<name>/.draft-run/` (nothing spoken or drawn), and
   you answer them as in any run; it then fills `request.md` with that plan for the user to edit.

   **A request folder from the studio follows the owner's project.** When the folder holds `studio-project.json`
   beside `request.md` (the studio's "Make" menu, "Export for the agent", writes it), the run follows that project and
   asks you no planner, scriptwriter, fact critic or director request: the owner's scenes, tools, content, words,
   moods, actions and each scene's avatar (a circle, with its corner and size, or none: a face never stands in a box) are the run's plan, written by d2v from the
   file, and a scene he gave no avatar has none. d2v takes the video's shape from the project (a Short is tall, a Long
   wide), so `--format` is left out, and the console says `follows : the studio project ...` before the voice. What
   still reaches you: each scene's reviewer request (the scene is drawn from his spec as it is and judged by the code
   checks first), the final critic's request, and a picture writer or picture critic request when a scene needs a
   picture drawn. Play them as in any run, with one rule on top: his scenes, words and data are never rewritten to
   please a reviewer. Judge only what a viewer cannot read or see (a ring through a formula, text over a face, an
   empty card), report it as the reviewer's issue, and fix it only through the edits a refused scene's request asks for
   (the scene designer's request for a scene the checks or the reviewer refused names that scene's findings; edit the
   spec only where they point, and never change a word of the narration or add, remove or move a scene or an animation). An
   introduction and a summary he did not build are not added: the outline check that asks for them and the script check
   that asks an introduction for four animations do not apply to such a run (every other run keeps them). Start it the same
   way: `--profile harness --request <the exported folder> --output output/<name>.mp4`.

   **What the run makes.** A run makes one of four kinds:

   | Kind | What comes out | `--output` ends in |
   |---|---|---|
   | `video` (the default) | the narrated video, 4 to 12 scenes | `.mp4` |
   | `silent` | the same scenes with no voice; each animation's text burned on the picture as a caption, none with `--no-captions`; an `.srt` beside it either way | `.mp4` |
   | `animation` | one scene's motion, no voice, 12 s unless `--duration` says otherwise | `.mp4` or `.gif` (looping) |
   | `image` | one scene, saved as one 1920 x 1080 PNG at the moment its last animation settles | `.png` |

   Pass the kind the user asked for with `--kind video|silent|animation|image`. Without `--kind`, d2v chooses it in
   this order: the ending of `--output` (`.png` is an image, `.gif` an animation), then the topic's words ("animation",
   "animated" or "gif" make an animation; "without voice", "no narration", "silent" or "mute" a silent video; a topic
   that opens with "create a diagram", "draw an image" or "make a picture" an image), then `video`. "create a diagram
   shows kafka used in system" with `--output output/kafka.png` makes an image. A `--kind` whose ending does not fit
   (`--kind image --output x.mp4`) exits 2 naming the ending that fits. The console's opening lines say what was chosen
   and why, before any request: `kind    : image (from the ending .png)`, then `output  :` the file and `folder  :`
   the run folder. A wrong kind seen there is stopped before the first request.

   To plan an image without rendering it, add `--to 4`: the outline, the animations and the director's plan are written,
   and nothing is drawn.
2. **Wait for the first request.** The console prints
   `harness   planner: waiting for the answer to .../.harness/request.md`. Read that file whole. After the first
   answer, step 4's `--wait` tells you of every later request, so you need not watch the console for them.
3. **Know the worker.** The request file's first line names it: `Worker: <name>`, with the scene for a scene's worker
   (`Worker: reviewer s03-clean`). Its `# Instruction` opens with the matching sentence:

   | The instruction opens | The worker | What it returns |
   |---|---|---|
   | "You write the book a short educational video is made from" | author | the whole content a video is made from (only a project made step by step asks it) |
   | "You plan a short narrated educational video" | planner | the outline: scenes with goals and lengths, and the presenter's face (its voice speaks the narration) |
   | "You write the narration of a short educational video" | scriptwriter | every scene's animations and cues |
   | "You check the narration of a short educational video" | fact critic | wrong facts and unclear or missing steps (a major one sends the script back with the minor ones beside it; minor ones alone send nothing back) |
   | "You find richer ideas for a short educational video" | creative | 3 to 12 proposals, each with `area` (content, design, structure or position), `scene`, `animation`, `idea`, `why` and `stage` (`scriptwriter` or `director`); asked once after the fact critic passes the script. Its content and structure ideas go back to the scriptwriter as one revision round; its design and position ideas wait in `02_ideas.json` for the director |
   | "You plan the pictures of a whole narrated educational video" | director | the cast, a template per scene, a shot per animation |
   | "You cast the pictures of a short educational video" | casting | per picture `keep` or `recast`, a one-line critique and, for a recast, a new look, by looking at each picture |
   | "You give the lines of a short video the moods their voice says them in" | mood | per spoken line its `kind` (greeting, number, question, goodResult, badResult, goodbye, fact) and the `mood` the personality says it in |
   | "You design the picture of ONE scene" | scene designer | one scene's visual spec |
   | "You repair the picture of ONE scene" | enhancer | small edits to the refused spec, by animation and line number |
   | "You write what an image model is told to draw" | picture writer | one picture's full description, from the designer's few words and the scene's narration and shots |
   | "You judge the description an image model will draw" | picture critic | `accept`, `revise` with its points, or `refuse` with the reason, judged against the whole video |
   | "You check the pictures of one scene" | reviewer | issues per animation, by looking at the stills; a repaired scene's request lists the faults it was sent back for, and each one still visible is a `major` issue |
   | "You watch the cuts of a finished narrated educational video" | final critic | issues at the cuts between scenes |

   **A video made in a style** (the user names one, or the topic is what a style's "Fits:" line names: `news` for a
   TV news report, `language-lesson` for a lesson that teaches a piece of a foreign language, `software-explainer` for
   how a program, tool or skill works and how to start it, `chalkboard-lesson` for a maths or science idea worked step
   by step in chalk, `app-review` for a narrated review of an app from the reviewer's PC and phone screenshots and notes,
   `large-language-model` for a benchmark that ranks language models which each built the same app,
   `game-build` for a benchmark of games a language model built, each played from its own films,
   `title-fight` for a benchmark of two language models told as a title fight (an announcer opening, each test a round);
   `podcast`, two real people chatting at a table, is paused by
   the owner and never picked) is made from
   `agent-context/styles/<name>.md`: read it whole before the first answer, and play each worker by its part there
   as well as by its instruction. Styles sit in three levels (`agent-context/concepts/README.md`): a **concept**
   is the general kind of video (`teaching`, `news-report`, `review`, `benchmarking`, `game-benchmarking`, `conversation`) and its file lists its styles; a **style** is the flow
   of the video and the guidelines for designing its scenes, and names its concept on its `Concept:` line; a **taste**
   (`agent-context/tastes/<style>/<taste>.md`) is a variant of the style with a new design (colours, theme, voice, music,
   and other tools for some scenes), keeps the style's flow and writes only what it changes. Each level can also change
   the video's steps in a `<name>.workflow.json` beside its `.md` (concepts README, part "Workflows"): before the
   first answer, run `mvs workflow --style <style> [--taste <taste>]` and read its steps in order, each with the parts
   of the levels it is given. Start the run with the same `--style` and `--taste`: each request then ends with its
   step's text, and the console's "the agent's step before the run" lines name the steps you do yourself before it
   (who-is: timeline research, research enhancement, media gap filling, content; each research step a fresh session
   that reads only what the step before it wrote). After a change to any of them, run
   `python scripts/check_concepts.py`: it must print nothing. Read the style's
   concept first, then the style, then the taste the request names; where a taste differs from its style, the taste
   wins. Before you send each answer, go through every bullet of the concept, of your worker's part in the style and
   of the instruction's rules for that worker, one by one, and find the line of your answer that meets it; fix the
   answer for each bullet with none. **Why:** a script was sent with its result animations only reading the drawing, while
   the scriptwriter's rule asked for what each result means; the owner had to give the same feedback twice. A teaching
   video gives each new operation its intuition after its first result: what the thing is in the world (a vector is a
   move), what the operation does (one move, then the other), the result in that picture, why the number rule gives
   it, and an everyday case; the fact critic refuses an operation without it as `major`.

   These first sentences are the same for every kind. For a `silent`, `animation` or `image` run, the instruction
   carries one more block after its first paragraph, headed "WHAT THIS RUN MAKES: NOT A NARRATED VIDEO": how this
   worker's job differs for the kind (one scene and 1 to 3 animations for an image; animation text that is shown as a caption,
   or never shown at all). Where that block differs from the rest of the instruction, play the worker as the block
   says.

   The director picks one `style` for the whole video, `dark`, `whiteboard`, `chalkboard`, `blueprint`, `neon` (a
   retro arcade look, near-black blue with cyan and magenta lines: for retro gaming, cyberpunk, and hardware
   and speed tests; never for a calm lesson or a story for children) or `arcade` (a light candy arcade look: a pale page,
   violet for what matters, a deep green for a good result, a red for a bad one, pixel titles; for a video about games,
   such as a benchmark of games; never for a calm lesson or a story for children), a `screen_filter` (`old_screen` draws every scene as an
   old tube television shows it: faint lines, colour bleed, a fine grille, darker corners, laid over each scene's finished
   video; for a retro, arcade or old-game video, never for a lesson with small words; a scene's own `screen_filter` is
   `old_screen` or `off`, and `""` follows the video), a `sound_set` (`standard`, `arcade` for retro bleeps, or `game`: the
   bleeps with a level-up fanfare for a good result and a falling drop for a bad one, for a video about games, or `fight`: the
   bleeps with a ring bell opening each scene, a cymbal crash for a won round and a slam for a lost one, for a title-fight
   benchmark; `""` keeps the standard set), one `music`
   track from the list in its instruction (d2v lays it quietly under the voice and adds sound effects on what moves), and gives every cast
   member `""` as its `icon`: the owner wants no icons in any video, told to every worker and refused by no check (a
   thing is a 3D object, a photo, a `make:` drawing or a template that draws it; a person is a 3D person picture
   (`object:<who> <tone> skin`, such as `object:woman office worker medium skin`), a `photo:` of a person or a
   talking avatar face, never a drawn `person:` figure (the plan is refused with `PERSON_NOT_OFFERED`) and never an
   icon; a box in a diagram carries its label
   alone; the director's and casting's requests list no icons, a count of people is a `unit_chart` of
   dots, which has no person glyph, and `isometric` has no person tile; a share of a whole that grows or shrinks takes
   `unit_chart`, `pie`, `bars` or `gauge`, never one picture made bigger). Besides diagrams, a scene can be a
   `picture` (a photo d2v fetches from Openverse, optionally `is_cut_out`), a `number`, a `compare`, a `table`, a
   `code`, a `headline`, `bars` (a bar chart) or a `timeline` (dated cards along a line); a plain `title` card is never offered to the planner or the director
   (`render.worker_blocked_templates` in `src/config.py`) unless the owner's request names it in backticks (`title`; the
   Studio still offers it), and then it may name a `picture_query`, a photo behind the title (its words stand on a dark
   panel over the photo; words that find no photo are tried again without their first word, down to two); the intro
   scene is a moving scene, most often `motion`, that opens on the planner's opening picture and fills the frame from
   the first animation (a video about a person shows his or her face from the first animation), so the opening is
   never an empty page or a held picture; a diagram takes
   `set_value`, a value badge on a box that changes animation by animation, and `say`, a speech bubble above a box for one animation;
   every template takes `cross_out` (a crossed-out `sequence` message is a lost one: a red X on its arrow, its label
   readable; a `sequence`'s messages share the lifelines' whole height). The template catalogue says the fields: the
   director's request holds the tool index (`agent-context/base/tool-index.md`: the use cases a video
   starts from, each tool's line with its actions and a link to its entry) and the entries of only the templates
   the planner chose for the scenes, plus `motion`, each without its JSON blocks (the data shape and the example
   scene), since the director writes shots in words; the scene designer's and the enhancer's only the rules every template
   shares and the entry of the template the director chose. A director that switches a scene to a tool whose entry its
   request lacks opens that tool's `entry` link in the index (`agent-context/contracts/web-template-catalogue.md` or
   `agent-context/contracts/template-catalogue.md`) and reads the entry before it writes the scene; the CLI's director keeps to the
   actions its index line names. The index is written from `agent-context/tool_groups.json` and the contracts by
   `mvs export-schemas`, and the studio's tool picker reads the same JSON file.
   What each worker decides about the pictures, as its instruction teaches it (play each as written):
   - an intro animation is written with the cue "the presenter speaks to the viewer" (never "the board waits"), and
     the director gives every shot, the intro's too, `layout: "small"`: the presenter's face stays in its round window;
     the intro scene is a moving scene (most often `motion`) that opens on the planner's opening picture, never a
     plain title card, and something changes in every one of its animations (the camera moves, a name or a year
     appears, a second photo comes in); a shot that reads "the picture holds" is refused;
   - the planner keeps the intro to its five short animations (about 20 s however long the video), meets the person the
     story follows in the intro and its opening picture (a video about a person, a place or a thing shows it in its
     first second, constitution rule 27), shows a myth with everyday examples as a moving scene of them,
     and plans a summary that brings back one thing from each stop; it chooses how to explain by what the topic is
     ("Choosing how to explain" in its instruction): a process gets one scene of the whole process at a high level
     first, then one scene per step in order, then the branches; it gives the agenda about 5 s a stop, and makes every
     word a newcomer may not know a key term; the scriptwriter's fifth intro animation says what the
     viewer takes away and never names the stops the agenda names next, and names a person before any "she" or "he";
     every agenda animation is `excited` and gives its stop a few words of what waits there (never "first, then, then");
     a word a newcomer may not know ("worker") is explained where it is first said, by what it does, with one example;
     an animation's `repeat` (1 to 3) has the voice say it that many times with a 1.5 s pause between, and every native line
     of a language lesson takes `repeat: 2`; a line in another language than the video's is spoken 4 dB louder;
   - the director puts a counted room ("space for five things") in a `unit_chart` of squares (never `memory`, a
     program's stack frames), the things the words name in it as its `items` by their pictures, `put` in, with `grow`
     for the one that takes over and pushes the last one out, and `take_out` for a thing the words say leaves the room
     on purpose, which frees its places; people strong in one quality and weak in another on a `scatter` with a `note` per named
     person, everyday things and actions in `motion` with their pictures (never a `mind_map`, `cycle` or `venn` of
     words), names a place in every `motion` scene's first shot, shows a time span with a clock and a person who
     leaves walking out of the door, brings an earlier picture back when the words point at it, gives an animation over
     about 8 s two changes, writes every thing the cue names into the shot (the designer never sees the cue), and
     keeps speech bubbles for words a person would say;
   - casting keeps the video in one family (3D things beside 3D people, photos for places, no icons, an
     icon of a thing or a person recast to its picture), shows a piece of work as the work (a notepad and a ruler, never the thing the work is about), a
     posted bill or letter as `object:page facing up` or an envelope (never `screen:receipt`), and recasts a thing of
     another kind that shares the name (a fishing hook for a coat hook);
   - the scene designer keeps real sizes against each other (a door taller than a person), stands people on the floor
     and every thing on something, never adds a second door to a room's picture, draws a counted room as that many
     places, keeps one kind of member per diagram, writes the narrator's words on screen, reuses an earlier scene's
     place, draws every thing the shot or the words name in that animation, gives an animation over about 4 s a change, and never
     changes a cast member's `src`; the enhancer changes it only to the one a `CAST_REFUSED` finding names; on a
     picture of a room the designer stands each person's feet on its floor, about four fifths of its door tall, sets
     things on a table, shelf, counter or hook the picture shows (never a bare wall, never a surface under the
     presenter's box), and sizes a thing beside a person to that person, not to the least sizes;
   - in a tall video the `diagram` designer writes one column (`flowchart TB`, one box a row; two boxes pointing into one
     box draw a wide band over a third of the screen), the program lays a box with no arrow under the rest and spreads
     the rows apart until the diagram fills most of the drawing area's height, and the reviewer calls a tall drawing
     under about half the frame's height `other` and `major` (not the opening title); a tall `custom` (Manim) scene
     spans at least half the height from its first animation (a number line alone is a thin band: the sum to come or its
     labels go above and below it), keeps an early text clear of later labels, and writes a long sum as two labels one
     under the other, since a label wider than the frame wraps by itself onto the text below;
   - the reviewer refuses a blank opening, an intro animation in which nothing changes (it excuses an unchanging
     intro only for a title card the owner asked for), things in the air, a person on furniture or with feet above the floor, a
     thing on a bare wall, sizes out of true (a bowl as wide as a chest), an agenda look that does not draw its picture
     (a road trip as a thin line), a room part drawn twice and a practice gap still empty when the voice gives its
     answer, and words still half written when the last animation the drawing is seen in ends (later animations under a face
     do not count); the final critic calls the same faults major, and judges every still on its own as well as the cuts, is shown the middle of the
     longest scenes (one still each) and told whether a presenter was asked for; the picture critic refuses a
     piece of work drawn as its subject; the fact critic marks a person spoken of before being met, a
     word first said with no explanation of what it does, a process step or branch told before the whole process, and
     an agenda animation that is not `excited` or only reads its stop's name (each `major`).
   The looks and timing of a web template are settings its contract lists (every one optional: a setting left out draws what the page always
   drew), and the scene designer sets them for the lesson, so the pictures of one video do not all look alike. Every action that moves
   takes `seconds` (how long it takes) and, where it brings parts in one by one, `step` (the gap between the parts) on its event; every
   colour is a name of the look or `#rrggbb` of the lesson's own; the tools listed below also take `text_size` (`small`, `normal`, `large`;
   large for a phone). By tool: `scatter` (`show_legend` with a `label` per group, `look`: dot size, grid, numbers, line width and
   style, trend and curve colours, fill under the curve); `matrix` (a colour per item and per corner, dot size, borders and axis words on or
   off, how much a lit item grows); `physics` (gravity, 1 is Earth and 0.17 the Moon, air drag, friction per body and ramp, walls and floor on
   or off, `speed` for slow motion, fill, outline, trail, strings, ramp colour and thickness, label size); `graph_walk` (a shape and colour
   per node, a word per line, `directed`, the waiting list's name and hint, the colours of the node now, visited and found, `walk_speed`);
   `venn` (a colour per circle and per thing, the fill's strength, the lit part's colour and strength, set names on or off, `item_look`
   plain words); `unit_chart` (a `label` per group with the legend and its counts, `icon_size`, `gap`, `empty_style`, `fill_order` by
   columns, and for a room the places' colour and corners, their outline, a colour per thing, `things_speed`); `chalkboard`
   (`writing_speed`, `chalk_width`, `camera_glide_seconds`, `chalk_dust`, `board_colour` green, black or blue-grey, `text_size`,
   `pointer_colour`, and an own chalk colour as `#rrggbb`; the first scene of a board sets the board's colour and size); `gauge` (`decimals` so 4.7 reads 4.7, and for a dial a `look` of `show_scale`
   and `show_ticks` so a viewer reads what the needle means, `sweep` half for a speedometer, `arc_width`, `needle_style`, `show_value`
   and `show_caption`; for bars a colour `style` and an own `max` per bar and a `bar_look` of thickness, square or round ends, the
   highlight colour and `show_as` value, percent or both); `funnel` (a colour `style` per level, `show_rates` the share of the first
   level or of the level before, `show_values`, and a `look` of `band_gap`, `outline_width`, `dim_strength`, the pour's `dot_count`,
   `dot_size`, `dot_colour`, `leaving_colour` and `show_leaving`, `shape_width`, `shape_place` and `names_place`); `heat_map` (a `look` of
   `low_colour`, `middle_colour` and `high_colour` with `middle_value`, a fixed range `scale_from` and `scale_to`, `show_legend`,
   `cell_gap`, `cell_corners`, `cell_border`, `decimals`, `frame_colour`, `frame_width`, and the row and column names on or off);
   `sankey` (a colour `style` per box, `flow_colour` from, into or grey, `flow_strength`, `show_flow_values` the amount on each flow,
   and a `look` of `box_width`, `box_gap`, `show_amounts`, `label_backing`, `align` and `sort_boxes`); `pie` (`hole_size`, `unit`, a
   colour `style` per slice (kept when the slices change place), `pulled_out` per slice (it stands out from the first frame), a `look` of `start_angle`, `slice_gap`, `pull_distance` and `order` biggest first, and `labels` of
   `label_shows` percent, number, name or all, `percent_decimals`, `label_place` inside or outside and `show_leader_lines`);
   `racing_bars` (a colour `style` per item and a `look` of `bar_thickness`, `row_gap`, `show_values`, `value_decimals`,
   `show_period`, `period_size`, `highlight_colour` and `highlight_glow`); `bits` (`number_as` decimal, hexadecimal, octal, signed or
   decimal and hexadecimal, `place_values_as` numbers or powers of two, and a `look` of `one_colour` so a 1 is seen without
   its digit, `highlight_colour`, `number_colour`, `cell_size`, `bits_per_row` and `group_size` 4 for two nibbles).
   The data-structure tools take `text_size` and a `look` too: `tree` (a `note` second line under a node, and a `look` of `node_shape`
   plain for a file tree, `branch_style` right_angle for an org chart, `line_width`, `spacing`, `lit_colour`, `dot_colour` and `dot_size`;
   `show` and `walk` take `seconds`); `hash_table` (`hash_name` for a video in another language, and a `look` of `found_colour`,
   `missing_colour`, `lit_colour`, `arrow_width`, `show_bucket_numbers`, `show_chain_links` and `show_rule`); `linked_list` (`kind`
   singly, doubly or circular, `end_marker_text`, and a `look` of `show_next_field`, `node_size`, `link_width`, `link_dashed` and
   `pointer_colours` so head and current differ); `data_structure` (`index_from` 0 or 1, `show_end_words`, `front_word` and `back_word`,
   `counter_place`, `cell_colours` per cell from the first frame, and a `look` of `cell_size`, `cell_gap`, `corners`, `lit_colour`,
   `done_colour`, `cross_colour` and `cross_width`); `memory` (a `style` per frame and object, an `arrow_colour` per variable, `areas` of
   `show_stack`, `show_heap`, `stack_title`, `heap_title`, `stack_width`, `heap_width`, `heap_side` and `stack_grows`, and a `look` of
   `object_shape`, `line_width`, `lit_colour` and `freed_colour`); `state_machine` and `flowchart` (a `kind` start or end and a `shape`
   per state, a `colour` and `dashed` per arrow, and a `look` of `line_width`, `lit_colour`, `glow`, `dot_colour`, `dot_size`,
   `hand_drawn`, `spacing` and `box_size`, and for a flowchart `directed` false for plain lines; `show` and `send` or `transition` take
   `seconds`).
   `function_plot` is the web template for the graph of a formula: curves with a `formula` (`x^2 - 3`, `2*sin(x)`, `abs(x)`, a
   `pieces` list for a function in parts), and one action a sentence: `draw` a curve, `formula` writes it beside the curve, `trace` a
   moving point with its x and y, `tangent` with the slope, `slide` the tangent along, `area` under a curve with its value, `roots`,
   `maxima`, `minima`, `zoom` into a window and `reset_view`, `show_grid`, `hide_grid`, `clear`. Choose it for a formula the lesson
   names (a slope, a root, an area, a zoom to see a curve straighten); `scatter` is for measured points, `chalkboard` for a worked
   derivation, `plot` for the older Manim picture. Its settings: `x_range`, `y_range`, `x_ticks` `pi` for sine and cosine, `grid`,
   `text_size`, a `style` and `dashed` per curve, and a `look` of `curve_width`, `axis_width`, `grid_width`, `grid_opacity`,
   `tangent_width`, `mark_size`, `fill_opacity`, `decimals`, `show_numbers`, `show_curve_names` and the colours `axis_colour`,
   `grid_colour`, `text_colour`, `trace_colour`, `tangent_colour`, `mark_colour` and `area_colour` (a name of the look or `#rrggbb`);
   an event may carry `seconds` and, for several parts, `step`. A phone frame gets larger words and a taller plot by itself.
   `number_line` is the web template for numbers on a line: `points`, `jumps` (an arrow with its size, +3 or −5), `intervals`
   (open or closed ends), `splits` (a unit cut in equal parts for fractions) and `zooms` (a window opened to tenths), and one action a
   sentence: `show`, `mark` points, `jump`, `shade` an interval, `split` a unit, `take` parts of it, `compare` two points, `zoom`,
   `clear`, `caption`. Choose it for counting on, adding and subtracting with negative numbers, inequalities, fractions and decimals
   in order; a graph of a formula is `function_plot`. Its settings: `range`, `step`, `denominator`, `decimals`, `label_every`,
   `direction` (`auto` draws it upright on a phone, or `horizontal` or `upright`), `text_size`, a `style` colour per point, jump and
   interval, and a `look` of `line_width`, `dot_size`, `arc_height`, `shade_strength`, `show_numbers`, `show_arrows`, `line_colour`
   and `number_colour`.
   `geometry` is the web template for a maths figure built like a ruler and compass drawing: `points` (named, placed with
   `at` x and y, `polar` on a circle round a centre, `midpoint` of two points, or `foot` of a perpendicular) and `parts`
   (segment, ray, line, circle, arc, angle, polygon, square on a side, perpendicular, bisector, perp_bisector, equal
   marks, parallel marks), and one action a sentence: `place` the points, `draw`, `label`, `measure` (an angle reads its
   degrees, a segment its length), `shade`, `highlight`, `move` a free point or `orbit` a point on a circle while the
   degrees and lengths change, `equation` (part ids and signs; a last `=` writes the total, so three angles end in 180°),
   `caption`, `clear`, `show_grid`. The view grows with what is drawn (`camera` fixed, or `view` x0 x1 y0 y1, keeps it
   still). Its settings: `unit` cm, m, mm, km or none, `decimals` and `angle_decimals`, `grid` and `grid_step`,
   `text_size`, and a `look` of `line_width`, `point_size`, `shade_strength`, `show_point_names`, `show_labels`,
   `show_measures` and the colours `line_colour`, `arc_colour`, `angle_colour`, `guide_colour`, `point_colour`,
   `highlight_colour`, `grid_colour` and `note_colour` (a name of the look or `#rrggbb`); an event may carry `seconds`
   for how long it takes. Choose it over `custom` for any figure with measures, `function_plot` for a graph of a formula.
   `transform_plane` is the web template for a linear algebra lesson where a matrix moves the plane (or space) and the
   viewer must see it: a grid with the basis arrows î and ĵ on the matrix's columns, `shapes` that move with it (a `fan`
   of arrows, the letter F as preset `f`, a `polygon` square, a `circle`, one `vector`, in space a `cube` and a `sphere`),
   and one action a sentence: `show` a shape or a part, `stretch`, `squeeze`, `shear`, `rotate`, `flip`, `project`
   (targets such as `["x", 2]`), `matrix` (its numbers as ONE flat list, row by row: `[1.75, 1.25, 1.25, 1.75]`, never a
   list inside a list; 9 numbers in space), `undo` (the last step backwards, writing the inverse; `["all"]` returns to the
   plain grid), `determinant` (the unit square shaded, its area written), `eigen` (the lines that keep their direction
   lit; `["next"]` before a step lights them while the grid moves), `eigenvalues`, `equation` (A v = λ v, then
   `["numbers"]` for the numbers), `camera` in space. The eigenvector lesson is six animations of 4 seconds or more: show the
   fan, matrix, eigen, eigenvalues, equation, equation numbers, with `grid_colour` muted and `show_faint_grid` false.
   Its settings: `dimension` `2d` or `3d`, `range`, `speed`, `start_matrix`, `matrix_name`, `text_size`, and a `look` of
   `line_width`, `decimals`, `show_matrix`, `show_basis`, `show_determinant`, `matrix_position` and the colours
   (a name of the look or `#rrggbb`). Choose `chalkboard` to write the matrix and its working, `matrix` only for a
   2 x 2 table of items in four quadrants.
   A scene can also use a web template (`linked_list`, `hash_table`, `graph_walk`, `map`, `globe`, `atom`, `dialogue`,
   `app_screen` and the rest of the catalogue's "Web templates" part): one kind of picture each, chosen when the scene
   is exactly what its "Use for" line names. To see what each one draws before you choose, open the gallery
   `site/pages/templates.md` (stills in `site/sources/assets/templates/`): every web template's purpose, its actions and a still of it tall and wide (the
   demo clips, once made with `docs/templates/build_template_gallery.py`, are in `output/template-demos/`). Its spec fills `web_data` in the shape its entry shows, its events use only
   that entry's actions (no `hide`, `focus`, `caption` or `cross_out` unless the entry lists it, as `data_structure`
   lists `cross_out` for the cells a search drops and `count` for a counter of looks, with up to 20 cells), and
   `targets` may hold numbers or `null` where
   the entry says so. Its shots leave `on_screen` empty. `face_tour` is the web template for one photo of several people
   (a cast on a stage, a team, a family) toured face by face: at the word that names a person the camera zooms in on that
   face, and once the camera rests there a small name card (the name, and an optional `role` under it) fades in beside
   the face and fades out before the camera moves on, so one card shows at a time; an `overview` pulls back to the whole
   group with no card. The program has no
   face detector, so the scene designer (you, playing it) opens the photo file and reads each face's box off it as
   shares of the photo (`x`, `y`, `w`, `h`), one box for each person the narration names; the final look at the
   keyframes checks that each card stands beside the named face and covers no face. The camera never draws the photo over 1.25 screen pixels
   per photo pixel, so a small photo zooms little or not at all and its cards show beside the faces on the whole photo.
   `brush_photo` is the web template for one photo the voice talks over for more than about 6 seconds: the photo fills the
   tall frame as far as the marks let it and pushes in slowly toward them while a brush draws on it at the words, in the look's accent colour, stroke by stroke (a mark takes 0.6 to 1.2 s).
   Its events are `circle` (rings the box of a face or a thing), `underline` (a line under the box of a name or a title
   standing in the photo), `scribble_note` (one hand-written word beside a box, its letters at least 64 px high, the spot's `note`: only what the voice
   does not say at that moment, such as the year, the place or the age, since the subtitles show every spoken word) and
   `paint_in` (the photo is painted in by broad strokes instead of a fade; only as the scene's first event). A mark stays
   until later ones replace it, at most 2 at once. The program has no detector, so the scene designer (you, playing it)
   opens the photo file and reads each box off it as shares of the photo (`x`, `y`, `w`, `h`), one `spots` entry for each
   thing a mark names (a face is boxed from hairline to chin with `person` true, so a ring takes in the whole head and never
   crosses the face; mark things that stand near each other, so the photo stays large; text burned into the photo, such as a film's credit line, is
   listed in `keep` as a box and the camera never crops it at an edge); the final look at the keyframes checks that every circle holds the named thing, that no underline
   lies across the letters, and that no note repeats the spoken words. The photo is never drawn over 1.25 screen pixels
   per photo pixel. When the voice moves on to another photo inside the scene, `photos` takes the place of `src`: a list of
   `{src, from_animation}` (and each photo's own `keep` and `focus`), the first at animation 1 and each next at the animation where
   the voice moves on; the photo on screen changes there, cut in or, with a `paint_in` first in that animation, painted in over the one
   before, and every mark is drawn on the photo that is on screen at its animation and goes with it, so each photo's things get spots of their own.
   A group photo told person by person is a `face_tour`.
   `chalkboard` is the web template for a lesson that
   teaches words: words, sentences and arrows hand-written on a real school-board photo (tall, wide or square),
   stroke by stroke. The board carries over: a scene's `web_data` repeats every earlier word, arrow and sentence of the
   lesson (same id, text, stage, frame, colour), its events (`write`, `arrow`, `mark`) name only what this scene writes
   live, `title_written` is true only in the lesson's first scene (or with `clean_board` true, when a scene starts a
   new topic on a cleaned board: the final critic counts that as right, not as a jump), and the planner, director, scriptwriter, scene
   designer and both reviewers carry this in their own instructions. The scene designer's and the enhancer's requests
   carry the board's design notes under "How to design a scene in this template" (from the template's contract
   `design_notes`, given only when the scene is a chalkboard): play them as part of the instruction. Every animation of a
   board scene writes, draws an arrow or marks something, so a later scene's animation 1 writes its first new word or
   sentence; every worked step of a teaching video is its own animation that names a new step begins, said slowly, with a
   `hold` of about 1.5 s (quiet after its words while the step stays on screen; an animation field, 0 to 3, added to the
   animation's length and to the script's length estimate), and the fact critic calls two steps in one animation or a step with
   no hold `unclear_step`, `minor` (the teaching concept says why: a person needs time to take a step in); a `mark` in a packed row is drawn as a chalk underline. d2v lays every scene out from the lesson's whole board, so a word keeps its place and size at every cut, every word and sentence an earlier scene wrote stays on the board even when a later spec leaves it out, and a word or sentence an earlier scene marked is drawn marked from the first frame (no new `mark`, and one given again draws nothing); a practice sentence with a gap (`___ lernen Deutsch`) gets its answered sentence (`Wir lernen Deutsch.`) as a sentence of its own, written at the animation the voice gives the answer; the board is for the lesson's work, never for the introduction: a `chalkboard` video's opening title card stands on its own calm picture (`image_prompt` and `picture_query` as in any video), never written on the board, and its opening picture is never a board, a classroom or a crowded desk; the planner's video `title` names the topic by the field's own term ("Matrix operations", never "Numbers in brackets"), and the final critic calls a made-up title `other`, `major`. Two formulas in one row of the board stand a wide gap apart (more than a word), a row of formulas only (two worked sums) is written up to a third smaller when it is too wide, so the part's matrices keep their size, and with more worked steps than the 4 stages two share a stage; a `mark` on a formula (a matrix) is drawn as a ring or a chalk line under its lowest row, never through it. The `point` event aims the presenter's laser, which never rests on a point (a dot in the middle of a matrix does not say the whole matrix is meant): it goes all the way round a whole thing (a matrix with its brackets, a formula, a drawing, a row, a column or one entry of a matrix) or sweeps to and fro under one line of text (a word, a sentence), chosen by the board from the target; the designer gives `trace` (`underline` or `circle`) only to choose the other way. Write a multiplication as `\times` in a `math` cell, never the letter x; a maths recap writes each step with one worked result copied from the lesson's earlier boards (never an example's numbers), never the bare step names, and the reviewer marks both as minor faults. Slow arrows show which numbers each worked step takes: an arrow's end may be a place in a cell's matrix (`A:row 1`, `B:column 2`, `C:entry 1 2`, `AB:matrix 2 column 1`), an arrow from a row or column to itself is a soft chalk band behind its numbers with a head past the last one (`A:row 1->A:row 1`), an arrow from or to one entry rings that entry first and goes round the matrix's other numbers, and every arrow is drawn at 0.4 of a line's speed, yellow when it points into a matrix; an earlier scene's arrows stay on the board in every later scene by themselves, drawn from the first frame, except one an `erase` event wiped (the chalk fades it in half a second; the designer erases the band a sum no longer uses before drawing the next, and names a band wanted again another way, `B:matrix 1 column 1`); a number an arrow leaves from has no note under it and stands in the row with what it acts on (a scalar `3` beside `\times` and its matrix, its arrow to the entry worked, then on to the result's entry), and an arrow to a whole formula aims at its matrix's numbers, never at the `×` before them; the reviewer calls bands left lit from earlier sums, or an arrow leaving from under a note, `other`, `major`; the scriptwriter cues them ("draws a slow arrow along the first row of A, then down the second column of B") before the sum is written, the designer draws them for a product's entry (row, column, then sum to entry) and an addition (both entries to the result's entry in the same row; when the result stands under the second matrix, from the first matrix's entry to the second's in the same place, since an arrow to a cell on a lower row ends at its top edge), and the reviewer calls a first worked step of an operation with no such arrow, or one at the wrong row, `mismatch`, `major`. The hand writes about 4 letters a second, a formula slower: a sentence written in the scene's last animation keeps to about 20 characters for a 4 s animation, or it is half written when the scene ends; cells too long for their animation are left out of every `write` (on the board from the first frame) and each is marked when the voice names it. A part with spare room shares it evenly above its first stage, between the stages and under the last. A face that fills the tall screen covers it from edge to edge, the clip grown and its sides cut. Each video gets its own board look from its seed, the same crop of the photo on every part (mirrored on every other one), so all scenes show one board; a scene's first still may catch the camera gliding to the next part, which the final critic does not call cut off
   (a crop of the photo, mirrored or not, real smudge patches), and the chalk sound is laid by d2v from the strokes the
   page reports (one scratch per stroke that follows the hand's speed along it, which the page reports as the stroke's
   `profile`; two chalk sounds, the second the first pitched a little higher, the colours taking
   them in turn); a harness writes none of it. The board may be bigger than the screen: `parts` lists its parts left to
   right (one screen each, at most 4; every scene of the lesson lists the same ones), each cell and sentence says its
   `part`, `part_titles` gives the heading of each part but the one the scene starts on (that part carries the scene's
   title; a part left out is headed with its name), `starts_on` names the part the scene opens on, and the event `go` with a part name glides the camera there
   over about 3 s (a `write` on another part makes the same glide by itself; the hand waits for it, so that animation needs at
   least 4 s of speech); at rest the camera drifts a few pixels and breathes very slightly. The hand writes a word at
   about 4.4 letter sizes a second, lines at 560 px a second, an underline 2.2 times quicker, slower in curves, and
   quicker as a whole (up to 10 times) when an animation is too short for its writing, so a word is never left half written
   at the animation's end. Each part has its own scale: a part with few words grows them (up to 1.35 times). A full
   board shrinks its sentences and gaps first; a taught word stays at least 90 px tall in the 1080 x 1920 frame and the
   largest text on the board. A cell
   may hold a formula, `math` instead of `text`, in a part of LaTeX (`\frac{a + b}{2}`, `x^{2}`, `a_{1}`,
   `\sqrt{x + 4}`, `\sqrt[3]{8}`, `\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}`, `\sum_{i=1}^{n} i`, `\int_{0}^{1} x \, dx`,
   `\lim_{x \to \infty}`, `90^{\circ}`, `|x|`, `\times \div \cdot \pm < > \le \ge \neq \approx \infty`, the Greek letters
   `\pi \theta \alpha \beta \gamma \lambda \mu \sigma \phi \omega \Delta \Sigma` and the rest of the Greek alphabet a
   lesson uses, calculus `\partial \nabla \oint f'(x)`, sets and logic `\in \subset \cup \cap \forall \exists \Rightarrow
   \iff`, tall brackets `\left( ... \right)`, `\binom{n}{k}`, `\|v\|`, `\vec{v} \hat{x} \bar{x}`, `\mathbb{R}`, a
   determinant `vmatrix` and a function in `cases`. A cell may also hold a diagram, drawn while the voice explains
   it, one step a sentence: `chart` names a ready-made kind and its numbers (bar_chart, histogram, pie_chart,
   line_chart, scatter_clusters, regression, classes, number_line, unit_circle, venn, network, triangle, normal_curve,
   vectors, point_3d), and the events write `<id>` (its first step, the axes), then `<id>:2`, `<id>:3` ... each in
   the animation whose sentence talks about it (`{"kind": "bar_chart", "names": ["Jan", "Feb"], "values": [3, 5]}`: the
   axes, then one bar a step); `plot` draws a diagram no kind covers from its pieces (axes, points, lines, curves,
   bars, circles, arcs, angles, shaded areas, words, cluster rings), each piece with its own `step`; the contract
   lists every kind's steps, and `docs/chalkboard/index.md` shows a picture of each thing the board draws; a sign it
   does not know is written as its letters), written stroke by stroke like a word: a fraction's top, its bar, its bottom; a matrix's bracket, its
   entries row by row, its other bracket. A scene that teaches a calculation (an equation, a matrix product, fractions)
   is taught on one worked example with real numbers, at every worker: the planner's `goal` names the example, its
   numbers and its result (small, clean ones when the request gives none, the one case where a goal names a worked
   result), the scriptwriter says each step's numbers aloud, one step per animation, with every step a newcomer would not
   make in their head said too (a half is two quarters, two squared is four, what the letter i counts), and shows a part the method does not use
   where it fits or leaves it out, never "we do not use it", the fact critic marks a calculation whose numbers are never
   said `unclear_step` and `major` and a wrong result `wrong_fact` and `major`, and the scene designer writes each step
   as a `math` cell of its own with the numbers the animations say, each line about 15 characters at most (the board writes
   every cell at the size its widest line fits, so `= 1 + 2 + 3 + 4 = 10` under a sum leaves the sum small: write
   `= 1 + 2 + 3 + 4`, then `= 10`). A `scene_3d` scene stages people from its own 3D cast in a
   street, park or beach: each person's `moves` name a move per animation (walk, run, wave, jump, nod; a car `drive`s), its
   `shots` say whom the camera frames, how close and from which side; its models and moves are only those its entry
   lists (no laugh, cry, dance or talk), and an unknown name is refused. A `hosts` scene is the video's own two hosts,
   Ada (`ada`, female voice) and Milo (`milo`, male voice), or the robots Bit (`bit`, female voice, small and cheeky)
   and Byte (`byte`, male voice, tall and proud) with glowing screen faces and wobbling antennas, in a dark studio: a
   request for hosts, presenters or Ada and Milo makes the scriptwriter name exactly those two characters and give them
   every animation (a request for robot hosts, or one about AI, robots or computers told by hosts, or a funny one, the
   robots instead), the director cast them as `host:ada` and `host:milo` (or `host:bit` and `host:byte`; casting skips
   them) in `hosts` scenes, and the scene designer give feelings, looks, head nods, body moves (`dance` and
   `robot-dance` for a funny moment, a celebration or the ending), shots (`two-shot`, `medium`, `close`) and `hologram` events (one show of the entry's list, `from` a host, a
   short `text`), `hologram_move` and `hologram_off`; the speaker's mouth follows the animation's real voice, and an unknown
   host or show is refused by name. A `motion` scene's objects name their look as
   `photo:<2 to 4 plain words>` (d2v searches the photo, cuts its subject out and keeps its credit for the video's description, never on the screen),
   `make:<1 to 4 plain words>` for a common thing no library holds (d2v has the best image model of
   `image-models.json` the image model server (`providers.image.url`) holds and can run draws it on a green screen,
   keys it out, on magenta for a green thing (a thing the screen shows through, such as a bike's wheels, is kept when
   both screens clear the same share of it), and credits the model; an `object:` the 3D library lacks is made the same
   way, and an `object:` of several words finds a library object only when it holds every word or at least the last
   one (`object:mountain bike` is never the mountain);
   a `make:` that names a landscape or a whole scene, such as `winding river valley`, is refused as `MAKE_SCENE` before
   any drawing, since the cut-out keeps nothing of a scene: use `scenery:` or `photo:`); never an `icon:` (the
   owner wants none) and never a file path. A thing that is words in real life is a `screen:` look d2v draws itself
   with no image model, with the scene's own words: `screen:ad {"brand", "headline", "picture", "offer", "button"}`,
   `screen:shop {"title", "address", "device": "browser"|"phone", "tiles": [{"picture", "label", "price"}], "button"}`,
   `screen:chat {"title", "messages": [{"from": "me"|"them", "text"}]}`, `screen:receipt {"title", "lines": [{"item",
   "amount"}], "total", "note"}`, `screen:signup {"title", "fields": [{"label", "value"}], "button"}` (a sign-up or
   log-in form on a phone, 1 to 4 fields, every word in the video's language; a `photo:`, `scenery:` or title
   `picture_query` asking for a sign-up or log-in screen is refused as `SCREEN_PHOTO` before any search), or plain
   words for a shop page of library objects (`screen:online shoe shop`); the
   `motion` entry of the catalogue gives each kind's full example and limits. A text within its limit is drawn whole
   (made smaller to fit), the words d2v prints itself (a bill's total, a shop's button, a chat with no name) are in
   the video's language, and a `SCREEN_SPEC` refusal names each limit the words broke with its number. A picture walking or moving left is
   mirrored to face its way and turned back moving right (it faces right unless `faces` says `left`; `faces: "none"`
   never mirrors a sign or a word). Several people (a team, colleagues) are each a different person, never one
   picture repeated: 3D technologists and office workers in five skin tones (`object:woman technologist dark
   skin`); never a drawn `person:` figure. The libraries hold a river and the sea (`object:river`, `object:sea`) and a
   mountain. It may stand them on photos of real places
   (`sceneries`, each `scenery:<words>` with the animation it fades in at; one or several, as the scene designer decides;
   its request shows every place an earlier `motion` scene stood on by its words and its picture: reuse the words for
   the same room, and stand people on the floor the picture shows, never on furniture;
   a clear, cloudy, stormy or night sky comes from d2v's own scenery library, and a search drops printed postcards and
   photos of another subject), in a `look` (`paper` with people, `sticker` for things on a photo, `clean`), with `appear`
   (a person usually just appears in place), `move` (a person walking, steady pace, no jump; `hop` only for a thing that
   really jumps, a frog or a ball), `say` (a 2 to 4 word bubble; two people talking each get their own), `think` (a cloud with small circles down to the head, holding 2 to 4 words, a picture `src` such as `object:light bulb`, or both) and `trail` moves (the dotted line grows behind the mover and fades when its animation
   ends). A name sits just under its picture, travels with it, and fades while its thing is inside a bigger thing that
   shows (a drop in the sea); a name standing on another thing's picture where its thing rests (before a move, where a
   move ends, at an animation's end) is refused as `TEXT_OVERLAP`. No comic props and no reaction stickers: the owner wants no jokes in any video (the `motion`
   entry still lists `props`, an unknown one refused as `PROP_UNKNOWN`). No icon is drawn (a plain dot, arrow, check mark or bell is
   its 3D picture: `object:blue circle`, `object:right arrow`, `object:check mark`, `object:bell`), and a thing moves only when the narration says it goes: no bobbing in
   place, no spins. Every animation gets an entry in `animations`; its events are spread across the animation's words in the order
   written, and an event's `at` (0 to below 1, a share of the animation) starts it where its words come. A move ends
   inside the frame (x 40 to 1880, y 40 to 1040; in a tall video's 1080 x 1920 scene, x 40 to 1040, y 300 to 1650).
   Every text with a letter in it stays on the screen at least its letters (spaces left out) / 15 + 1.5 seconds:
   show it early and leave it until the animation ends, or shorten it. A shorter stay is `TEXT_READ_TOO_SHORT`, a
   warning the repair sees; numbers, signs and `kinetic_text` (which flashes the spoken phrases) are
   not judged. In a Manim scene each event should start within 0.1 s of where its words are spoken and stop moving
   before its animation's narration ends (`EVENT_OFF_CUE`, `EVENT_PAST_NARRATION`, also warnings).

   The planner plans the introduction before the scenes: `introduction` holds a `question` to the viewer about
   something from their life (ending in "?"), the everyday `situation` where they meet it, the `topic` (the field and
   the thing by their real names, with the terms the video uses), and a compact `promise` of what the video will
   show; an outline with an intro scene and no such plan is refused as `OUTLINE_INTRO`. The scriptwriter says those
   four as the intro's first four animations, in whole spoken sentences; an intro of fewer animations is refused as
   `SCRIPT_INTRO`. Right after the intro comes the agenda, unless the request or its style asks for no roadmap (a
   language lesson), or asks for the whole video in one kind of picture ("written only on a chalkboard"): then the planner plans no agenda scene and no `agenda`, and nothing refuses it. Otherwise the planner groups the body scenes into 3 to 5 stops,
   one per body scene when there are only one or two (`agenda.stops`, each a `label` of at most 24 characters and the `scenes` it covers, every body scene once, in
   order; the summary may close the last stop) and plans a scene of role `agenda` and `visual_kind` `agenda` second,
   else `OUTLINE_AGENDA`. The scriptwriter gives that scene one short animation per stop ("First ..., then ..., and at the
   end ..."); the director keeps template `agenda` there and nowhere else (`DIRECTION_TEMPLATE`); the scene designer
   chooses a `look` that fits the subject (`game_map`, `metro`, `road_trip`, `puzzle`, `climb`, `board_game`) and
   lights each stop by its number in its animation, while d2v writes the stop names itself. At the start of each later
   stop, d2v's assembly puts a silent 1.8 s return of the same route: the stop just finished gets a check and the
   marker moves on (a tall video gets none: its route strip stays on top). An agenda of only two stops is no route:
   the page draws two big numbered cards, and a tall video gets no route strip. These returns and the 2 s of silence before a spoken video's first word add to its length. A
   length given as `--about-duration` is a wish, never exact: no check refuses an outline or a script for its length,
   so plan the scenes' seconds to add up to about it less those returns and that silence, and write each scene to
   about its word budget. A length given as `--duration` is hard: the outline's scene lengths plus those seconds must
   come within 15% of it (`OUTLINE_DURATION`), the script's estimated narration plus them within 10%
   (`SCRIPT_TOTAL_LENGTH`), and the intro is never planned under 15 s nor the agenda under 2.5 s a stop. One length is
   checked whatever was asked, because it is the platform's own: a tall video is a YouTube Short only under 180 s
   (`video.shortsMaxSeconds`), so a spoken script in `--format shorts` whose estimated narration reaches it is refused in
   phase 2 (`SCRIPT_SHORTS_LENGTH`, naming the script's words and the most words that fit) and phase 3 fails when the
   spoken narration reaches it (`TIMING_SHORTS_LENGTH`): write fewer words, never speed the voice up.
   A narrated video has a talking presenter that the planner picks, in phase 1, because the face also decides the voice
   the narration is spoken in: the planner's request lists the faces of `assets/presenters/` with a line on when
   each fits and, for a face with its own voice (`voice_id` in `credits.json`, a Kokoro voice: Finn `bm_lewis`, Zoe
   `af_nova` and the other new faces), whether it is a man's or a woman's (a face marked `needs_enhancement` there is
   left off every menu until it is drawn again, and you never cast it), and you, playing the planner, return the one
   that fits the video's topic, tone and audience in the outline answer's `presenter` field (a cartoon or anime face for
   children and light topics, a person for serious, medical or business ones; a face the user's request names is that
   face; `""` when the run says `--presenter none`). `young-woman` is the fallback when nothing on the menu fits.
   Phase 3 then speaks the narration in that face's own voice when the narration is English (the Kokoro id is spoken by
   Kokoro or copied by Chatterbox); a face with no `voice_id` and every other language keep the narrator's usual voice,
   and a cast character never takes the narrator's voice. The director no longer chooses or answers a presenter (a
   finished run's plan that holds one is still read). The final critic is told the face and when it fits, and reports a
   face that does not fit the topic as a minor issue. `--presenter
   <face or a photo's path>` is the user's override and the planner is then told that face (a narrated video only; given with `--phase 6` and no `--resume`, which skips a
   finished phase, it is added to, changed in or taken out of a finished run): d2v makes the face speak each scene's
   narration with FlashHead-Lite in the assembly and lays it in a round frame: bottom right in a wide video; in a tall one a small round face (220 px) at the top right of every scene, on the row of its title, and big (648 px) in the middle of the title scene, so she opens the video big (a wide video's title and the hosts get none). A run that has her when its scenes are made
   draws each scene clear of her: in a wide scene the renderers move the content beside her box; in a tall scene the title wraps before her face and the drawing is laid out and centred on the screen under her (rows 400 to 1650), so no band of the tall screen is kept for her. Only a `motion` or `custom`
   designer, who places things by number, is told her box or face in its brief and keeps its things out of it (in a tall scene: every picture starts under row 400). Her clips need
   a model server with a free GPU of about 8.3 GB: the first server of `providers.presenter.urls` that makes a clip
   makes them (the server decides how: FlashHead on an Apple GPU or a CUDA card, or AnyTalker 1.3B, about 4 minutes a
   3.4 s piece with speech; silent pieces are not animated, since the listening clip shows then). When no server can, the
   video is made without her, and the run's last line is `NOT WHOLE: no presenter, because ...`: never send that
   video; `run --output <file> --resume` adds her once a machine is free. (This is the final version; a new run makes
   the draft first, with her still portrait and no machine, see "A video with a presenter is made in two versions" in
   step 1 of the workflow, and `--resume --presenter-final` makes this final version.)
   Every video is made for YouTube Shorts, TikTok or Reels (1080 x 1920) unless the run says `--format landscape`; its length is still a wish
   of about 90 s unless `--about-duration` or `--duration` gives another. Every scene is drawn on the whole 1080 x 1920
   screen, never a wide scene shrunk: the route strip (three stops or more) lies over its top, rows 12 to 146, and the
   captions (40 px, 42 characters a line, each spoken line burned in while it is spoken, as a Short is watched with the sound off: `video.shortsBurnCaptions` is true in the default settings; `--no-captions` leaves them out always) over its rows from 1690, so the title stands at rows 220 to 280 and every word and picture between rows 300
   and 1650; every template lays itself out for it (`picture` puts the photo across the top and its points under it;
   `compare` stacks its panels). The scene request says the frame: a `motion` scene's pixel numbers for its frame and to use its whole height, and
   a `custom` scene's x range in units (not the catalogue's -6.5 to 6.5); things stand down the frame, at most two
   across. Whether a video, a scene clip or a picture is really tall is read from its pixels, never judged by eye:
   `mvs check-tall FILE` says TALL only when the 9:16 screen's picture fills at least 60% of its height.
   The scene that sets up the problem shows it from several sides, one animation each. The planner keeps a video a moving picture: at most three word-only scenes
   (`title`, `bullets`, `number`, `compare`, `table`, `headline`, `kinetic_text`, `text_card`, `chapter`), or the
   outline is refused as `OUTLINE_SLIDES`; a word-only scene is planned only when its words are the point (a quote, a
   definition, code, an equation), and the summary brings back the video's pictures with a word or two each, never
   bullets. The tall check also fails a frame whose full-screen picture stops before the top or bottom edge. The scriptwriter gives every animation a `mood` (`warm` for a greeting or a thanks, `happy`, `excited`
   for a big headline, `curious` for a question, `surprised`, `serious` for hard facts, `unsure` for a result reluctantly accepted, `calm`, `sad`, `angry`), which
   the voice speaks (the Turkish voice takes the nearest of its five emotions for warm, excited, serious, curious and unsure), and writes the mood into the words too: an English video is spoken by Chatterbox copying Kokoro's
   `bf_emma`, each mood with its own setting (`narration.chatterboxMoods`), so a surprised or angry animation is heard as
   such; `playbook.local.json` with `narration.engines.en` `kokoro` and `narration.voices.en` `af_heart` speaks with
   Kokoro instead, one tone for every mood. For the doodle characters, tiny-voca speaks English in two fixed voices
   that sound like a game character (`F2` a young-sounding woman, `M2` a man), one tone for every mood: the CLI takes
   `run --profile tiny-voca`; under this skill's `harness` profile, `playbook.local.json` sets the same keys
   (`narration.engines.en` `tiny-voca`, `voices.en` `F2`, `termVoices` and `characterVoices` as
   `playbook.tiny-voca.json` gives them). Ming-3.0-tts speaks English in a voice it designs from a written
   description (the `kawaii` voice: a bright, excited anime-style explainer), one voice for the narrator, the terms
   and every character, no moods: the CLI takes `run --profile ming`; under the `harness` profile,
   `playbook.local.json` sets the keys `playbook.ming.json` gives, plus `narration.ming.python` and
   `narration.ming.repositoryDir` (Ming's own environment on that machine). The scriptwriter spells every word normally, and d2v hands every English voice
   its own respelling of the names and terms a voice misreads from `assets/pronunciations/en.json` (a
   lower-case word and what the voice should read instead, such as `"eigenvector": "eyegunvector"`; the subtitles and the
   picture text keep the word): when you hear or expect a voice say a word wrong, add it there, check the sounds with
   `Tokenizer().phonemize(...)` from `kokoro_onnx.tokenizer` (no model is loaded), and run `tests/run_tests.py pronunciations`.
   It may name up to three `characters` (`id`, `name`,
   `voice` `female` or `male`) and give an animation to one of them as its `speaker` (`narrator` otherwise): d2v speaks each
   character in a voice of their own; a speaker nobody named is refused as `SCRIPT_SPEAKER`. In a lesson that teaches
   a foreign language, one character is the native: its `language` is the taught language's code (`de`), its animations
   are written only in that language and spoken by that language's voice (a German woman in Kerstin's, a German man
   in the German narrator's), the narrator never says a taught word, and the fact critic, who sees each such animation
   marked with its speaker and language, checks every taught word and sentence; a `language` no voice speaks is
   refused as `SCRIPT_SPEAKER`. A character may also have a `face` (`ScriptCharacter.face`), one of the
   `assets/presenters/` faces: a person who speaks on screen (the native speaker of a lesson, a guest, a student
   who asks) is seen talking. The scriptwriter's request lists the faces with their line and sex (the presenter's own
   face left out), and you, playing the scriptwriter, give each such character a face whose sex, age and look fit and
   the `voice` of that sex; a face that is unknown, the presenter's, another character's or of the other sex than the
   `voice` is refused as `SCRIPT_FACE`. Phase 3 speaks an English character in its face's own Kokoro voice and a
   character of another language in that language's voice of the face's sex (a woman's face: Kerstin; a man's: the
   German narrator's). In phase 6 d2v makes, for every character with a face who speaks in a scene, one clip of that
   face from the scene's audio with only that character's animations audible (silence elsewhere, so the lips move only on
   its words; the clips carry no sound), on the presenter's machines in the same order, and lays it in a round frame
   for the whole scene: in a tall scene big (380 px) and centred under the title row and the presenter's small face
   (rows 410 to 790, several faces side by side and smaller), in a wide scene (`presenter.landscapeCharacterWidthShare`,
   17% of the width) in a row left of the presenter on her bottom row; a title and the hosts show none. The timeline
   carries the places (`characterFaces`, with `contentTop`: the first row a tall drawing may use, 820; a wide scene's
   faces join `presenterBox`), both renderers keep the place free, a `motion` or `custom` designer is told it in its
   brief and every designer is told never to draw that character, the director gives such a character no cast entry
   and casting judges none, and the final critic is told which face shows which character and reports a face that
   does not fit it as a minor issue. A clip no machine can make leaves the video `NOT WHOLE: no talking face for a
   character, because ...`. In a scene where a character speaks, the presenter's own clip is made from the sound with
   only her narrator animations audible too, so her lips are still while the character talks. The presenter's face is
   never shown big. You, playing the director, give every shot `layout: "small"` (the face in its round window at the
   top right) and leave `partner` as `""`; no `full`, `half`, `split` or `swipe-*` is planned, and the program draws any
   other value as `small`. Only the narrator (a `title` scene the owner asked for too) and a character with a face who says an animation of the
   scene have a clip to show. A tall video in which a face is on the screen while another speaks, whatever its style, is
   drawn frame by frame by `live_compositor_service` (about as long as the video), the others are put together as
   before: the silent face plays its listening clip (`assets/presenters/<face>-listening.mp4`, forward and backward in a
   loop, made by the program from the face's picture when the library has none) instead of its talking clip, which
   FlashHead keeps still over silence. A reviewer of the finished video looks at the frames: no window is stuck
   half-way and no face covers the drawing. The scriptwriter leaves every animation's `term`
   empty (a marked term is refused as `SCRIPT_TERM`). The director's request
   lists the characters and marks each line one of them says; the director casts each character once, its
   `stands_for` naming a whole-person look a photo search finds, and every scene that draws pictures draws them with
   those words; a template that draws only boxes (`sequence`, `diagram`, `state_machine`, `log`) shows the same member
   as a box with the same label and no icon (a talk between characters is a `motion` scene with
   `say` bubbles, not `dialogue`). The narration is lively (questions, pauses, reveals) with no joke, and compares
   every number with something the viewer knows.
   The casting worker is asked right after the director's plan is accepted: it sees each character's photo (its
   `stands_for` searched), each cast member's icon, and for a member with no icon the 3D or made library's picture of
   its name when one exists, one picture per entry, and judges each by one test, would a
   viewer with the sound off name what it stands for. A `recast` names a new look (`object:<name>`, first from the library objects the request lists,
   `photo:<2 to 4 plain words>`, `make:<1 to 4 plain words>`,
   `prop:<name>`, or `""` for no picture (never `icon:`, and an icon it is shown is recast), never for the thing the scene is
   about, which the reviewer then misses); d2v makes it into a picture and asks a
   second time, where `keep` takes the new look and `recast` drops it. The chosen look is written into the plan, and the
   scene designer's request then gives that member "its picture", the exact `src` to draw it with (a `motion` scene's
   request also lists every picture casting kept for the video's things, since its shots name nobody). In a `motion`
   scene the casting worker is asked again before the render, about each object's picture with its name and the
   words said while it is on screen, and so is the photo (`picture_query`) of a `title` card the owner asked for; a `recast` there refuses the
   scene as `CAST_REFUSED`, and the repair takes the new `src` (or `picture_query`) the finding names, or takes the
   picture out; a title photo's replacement of another kind than a photo (`object:mobile phone`) is never turned into
   photo words: the title then stands on its own. Each picture is asked about once in a run: the next attempt asks only about the new pictures (the
   replacement included), and a picture kept in one scene is never asked about again in a later one. A refusal holds
   for the thing it was given for: the same picture kept for another thing stays.
   The final critic is asked only in a `video` or `silent` run, once, after every scene is accepted and before the
   scenes are joined: it sees one picture
   for each cut, the last still before the cut on its left and the first still after it (a second into that scene) on
   its right, then after the last cut the video's last still, then one still from the middle of each of the longest
   scenes (a scene over 10 s). Its request never shows more than 24 pictures, however long the video is, so a local
   model's context (131072 tokens, which held 37 pictures read one by one) holds them all and its answer comes within
   the hour the run waits: a video with more than 23 cuts shows its first cut, its last and cuts spread between them
   (each under its own number in the video, and the request says so), and the pictures left after the cuts and the end
   go to the middles of the longest scenes, longest first. In a tall lively video its request first lists, for each scene, the animations a face fills after this review
   (`full`, `split`, `swipe-*`: "s01-who-is-who, animation 1, 0.0 to 5.6 s: the presenter's face (young-woman) fills the
   whole screen") and adds a note to each still that lies in one, and the critic reports no empty or plain drawing
   under those animations. A `major` issue sends the scene it names back once in the run;
   that scene's next request carries the issue as the finding to fix, and the scene keeps its accepted picture when
   the repair is refused.
4. **Answer and wait for the next request.** Write the JSON object to `.harness/answer.json`, then from the repository root:

   ```bash
   mvs answer --file .harness/answer.json --wait
   ```

   It sends the answer, then waits (an hour, or the seconds you give after `--wait`) and prints one line:
   `waiting: <worker> · request: <path>` (read that request and go to step 3), or `run ended; its console says how`
   (go to step 7). Exit 0: sent, and that line printed. Exit 2: the file is not one JSON object, or it lacks a field the waiting worker's schema
   requires (the line names the worker and the fields: an answer meant for another worker); nothing was sent; fix it
   and send again. Exit 1: no run waits. Exit 3: sent, but the run asked nothing and did not end in time; read
   its console.

   **The run waits one hour for each answer, then goes on without it** (a reviewer's request is then judged by code
   alone and the scene accepted as it stands). Never hold an answer back while you fix the program: send it at once
   (a reviewer's refusal sends the scene to the enhancer, whose redo picks up the fix), and redo a scene accepted
   before its fix landed with `run --item <scene>`. **Why:** a reviewer's refusal was held back while a template fix
   was tested; the hour ran out, and the scene was accepted with the faults the refusal named.
   A watch on the run's console that you start or re-arm prints only the lines written after it starts, so read the
   console's last lines once in the same turn: a request written just before is otherwise seen by nobody. **Why:** a
   final critic's request sat unanswered for 26 minutes behind a watch re-armed after its line.
   The console writes a "waiting for the answer" line without its line end until the answer comes, so a watch that
   reads whole lines (`grep --line-buffered`) never sees it. Wait for a request with `mvs answer ... --wait`,
   which returns when the next request is written, or watch the request file's change time, never the console alone.
   **Why:** a run's final critic waited 26 minutes while its console watch, matching that line, stayed silent.
5. **A critic's request** (reviewer, fact critic, picture critic, final critic). A casting request is yours, never a
   subagent's. A reviewer, a final critic and a casting request list their stills as `[image: .../image-01.png]`. Give the subagent the request's path and this task: read the instruction,
   open every image (the final critic's request lists at most 24, a cut being one picture with both of its stills side
   by side, so a local model can open them all within its context and the hour it has), write the answer JSON to `.harness/answer.json` and say when it is written. Then send it with
   step 4 yourself. Copy your own last answer elsewhere before the subagent writes: the critic overwrites
   `answer.json`, and when it refuses the work you repair your draft, not its verdict.
6. **A refusal.** The console prints `attempt N rejected: CODE: detail`, and the next request carries the findings
   under "YOUR PREVIOUS ANSWER WAS REJECTED". For a scene it is an enhancer request: the refused spec with its source
   lines numbered; answer with edits that fix exactly what the findings name; an attempt not answered
   within the role's `requestTimeoutS` (an hour, in `playbook.harness.json`) counts as refused too.
   `PICTURE_SEARCH_FAILED` means a photo source did not answer and no other source had a photo (a source that is down
   falls through to the other one, Openverse to Wikimedia Commons and back): send the same answer again; Openverse
   allows about 20 searches a minute. Every `major` issue a review raises refuses the scene, on every attempt; a scene that runs out
   of attempts is blocked and named. When a repair's edits are refused (a source-line edit on a web template scene),
   the scene is not drawn again: repair a web scene with `set_field` `web_data` or `replace_animation` only.
7. **The end.** Phase 6's last line names the file it wrote: for a video, its path, length and scene count; for a scene
   animation, its length and `mp4` or `gif`; for an image, the moment of the last animation it was saved at. The run's
   report is `06_report.json` in the run folder, and the final critic's answer, when there was one, is
   `06_final_review.json` beside it. Look at full-size frames of every scene before you call it done, and for an
   image open the PNG itself; a scene that passed every check can still be wrong. An image or a scene animation whose one
   scene was blocked ends with phase 6 failed, naming the scene's last findings: there is no text card in its place.
8. **The lessons.** Report every fault the video showed (each refusal and its cause, each blocked scene, each fault in
   the frames) with the place it began: a worker's instruction, a check, a template, or a tool. The repository's
   `_usecases/video-faults-to-fixes.md` (in the maintainers' checkout, not in this public one; "Turn every finished video's faults into fixes before the next video starts") says that these are
   fixed before the next video starts.

## Step by step with the user

**Trigger:** the user wants to make one video together with you, step by step, seeing and approving each part ("step
by step", "let's build it together", "draft the content first"), or asks you to go on with a project ("continue the
coffee video"), in this session or a new one.

The video is made in five steps, each drafted by d2v's workers (which you play), shown to the user, changed as often
as the user wants, and approved before the next one is drafted:

| Step | What is drafted | What the user reads and edits |
|---|---|---|
| 1 content | the book the video is made from: the story, the people, every fact, step and example (the author) | `content.md` |
| 2 plan | the scenes, their lengths and every animation's words (planner, scriptwriter, fact critic) | `request.md`, sections Planner and Scriptwriter |
| 3 direction | the voice, then each scene's template, the cast and the shots (director, casting) | `request.md`, sections Director and Scene designer; the cast's pictures in `resources/` |
| 4 scenes | one scene at a time, drawn as a clip (scene designer, reviewer; a change goes to the enhancer) | the clip `output/<name>/05_scenes/<scene>/video.mp4` |
| 5 finish | the whole video with the presenter (her still portrait: the draft) and the music (final critic) | `output/<name>.mp4` |

**Do:**
1. **Start or find the project.** A new one, from the repository root, with what the user told you as the context and their
   length, language, kind, format and presenter as flags when they named them (`--about-duration`, `--language`,
   `--kind`, `--format`, `--presenter`):

   ```bash
   mvs step new input/<name> --profile harness --topic "<subject>" \
     --context "<the audience, the story, facts that must be in>"
   ```

   To go on with one, run `mvs step status input/<name>` and read its lines: each step's
   state (`todo`, `draft`, `approved`, `redo`), the step marked `<- now`, and the file to read. Never ask the user
   where the project stopped: `project.json` in the folder says it.
2. **Run each step command in the background, as a run** (step 1 of the Workflow), and answer its requests as steps 2
   to 6 there say. The author's request opens "You write the book a short educational video is made from": answer
   with the whole book; on a change it carries the content as it stands and the user's words, and you keep every part
   the change does not touch word for word.
3. **When the command ends, show the user the step and wait for their word.** Quote the text of the content, the plan
   or the direction (the changed parts, after a change); for a scene, look at its clip's full-size frames before you
   show it. End your turn there: this mode waits for the user at every step.
4. **Turn the user's word into one command**, from the repository root, always with `--profile harness`:
   - "approve", "good", "next": `mvs step approve input/<name>`.
   - "change ...": `mvs step change input/<name> "<their words>"`; at the scenes step, `--scene N` names
     another scene than the one shown.
   - The user edited the step's file, or asks you to edit it: edit `content.md` or the step's sections of `request.md`
     with your edit tool, then `mvs step change input/<name>` with no words.
   - "back to the plan" (or any earlier step): `mvs step back input/<name> plan`, show that step, and wait.

**Never:** write `project.json` yourself, approve a step the user has not approved, or draft the next step before the
user's word. A change of an earlier step marks the later ones `redo`; they are drafted again when their turn comes.

## Techniques

Ways of working that gave good results before, of any kind. Each is a hint, never a default or the only way: use one
when the request's concept, style and needs call for it, mix it with others, or leave it out. When you find a new
technique that worked, add it under the part of its kind (planning, characters, design), or start a new part.

### Planning techniques

#### A storyboard: the whole video as one picture, before anything costly is made

**Trigger:** the user asks for a storyboard, a design draft, a quick draft to see the scenes, or "what will the video
look like" before it is made.

**Do:**
1. Play the planner, scriptwriter and director in your head, in the style and taste the request names, and write the
   plan as a storyboard JSON file: the cast (each a face of
   `assets/presenters/`), then one frame per shot with its seconds, its layout (always `small`: the face stays in its
   round window), its move,
   who speaks and the two or three words they say, and for a board its words (bright `live` ones are written in that
   shot) and its pictures still to be made (a dashed box with one word).
2. Serve the repository (`python3 -m http.server 8767 --bind 127.0.0.1` from its root) and draw the plan's frames as
   one picture with a small web page of your own, saved by a browser screenshot to `temp/storyboard/<name>.png`. It
   takes about 2 s and no model.
3. Look at the picture yourself (a cut line, a face missing, a board too empty), fix the plan, draw again, then show
   it. Keep the words on it few: the user wants a picture to look at, not text to read.
4. Change the plan as the user says and draw again; make the real video only after the user approves the storyboard.

**Never:** load an image model, a voice or an avatar for a storyboard, or send a text draft in its place.

### Character techniques

#### Making a signature character

When the user asks for a new talking character or avatar ("a smart donkey", "an anime teacher"), read
`references/signature-characters.md`: tips on the picture prompt that the talking-head model can animate, the image
model, a voice with feelings, a quick speaking test, and how to add the character to the program's presenters.

### Design techniques

#### Draw a design simply as a web page, then let a picture model refine it

When the user wants a designed picture (a logo, a channel banner, a title card, an object a scene needs), you can
first draw it yourself as a small web page with SVG shapes, saved by a browser screenshot. It takes seconds and no
model, every shape, colour and word sits exactly where you put it, and the SVG stays editable later in Inkscape,
Figma or Illustrator.

When the user wants more than flat shapes (realistic, 3D, engraved metal, a painted look), give that screenshot to a
picture model that takes a reference picture (`canTakeReferencePicture` in `image-models.json`, such as FLUX.2 klein)
through the model server's `POST /v1/images/edits`, one picture at a time, with words that name the look wanted and
the layout to keep. The model keeps the composition and redraws the surface. Look at each result before you show it.
A model draws text poorly, so put a name or a tagline on the model's picture afterwards, in the web page, rather than
asking the model to write it.

Use it when a clear layout matters and a plain description would leave the model guessing. Skip it when the user
wants a photo of a real place or person, or a free picture with no layout to keep.

#### Cut out the background, then redraw the picture as SVG

When a picture needs a see-through background (a logo to lay on any colour, a thing to place in a scene), send it to
the model server's background removal (`POST /v1/images/background-removal`, BEN3): a cut-out PNG comes back in
seconds, with clean edges. When the user wants the picture as an editable drawing, send that cut-out on to the SVG
model (`POST /v1/images/svg`, Unlimited SVG), which redraws it in named parts in a few minutes.

These steps chain with the one above into one pipeline: a web page drawn by hand, a picture model that refines it,
the cut-out, then the SVG. Take only the steps the request needs. Look at each result on a checkered background,
where a see-through part shows. The SVG model keeps big shapes (rings, buildings) and loses fine detail (thin lines,
map coastlines), and it can put a white square behind the drawing, which you delete from the SVG when the picture
must stay see-through.

## Edge cases

- **The run stopped part-way**: resume it with the same profile and the same `--output` file, `mvs run --profile
  harness --output output/<name>.mp4 --resume` (or `<name>.png`, `<name>.gif`); finished phases and scenes are read
  from disk, never asked again. The kind is read from the run folder's `00_input.json` (`outputKind`); a different
  `--kind` on a resume prints one warning and is not used.
- **One scene to redo**: `mvs run --profile harness --output output/<name>.mp4 --item <scene-slug>`, then
  `--phase 6` to join the video again. Without `--reason` the scene is designed again. With `--reason "<what to
  change>"` the accepted scene goes to the enhancer, and its request carries that reason as the finding
  `REDO_REQUEST`.
- **One scene to edit by hand**: edit `output/<name>/items/<scene-slug>.json` (the scene's spec), then
  `mvs render-scene --output output/<name>.mp4 --item <scene-slug>`: it compiles, renders and runs the code
  checks in seconds with no model call, prints `CODE: detail` and its fix for each finding (exit 1) or "accepted by
  the code checks" (exit 0), and keeps the scene's last render under `05_scenes/_edits/<scene-slug>-<time>/`. Edit and
  render again until it is accepted; `--review` also asks the reviewer. Then `mvs run --profile harness --output
  output/<name>.mp4 --phase 6` joins the video again with the new clip; that join asks the final critic again.
- **A request you cannot answer well** (a subject you do not know): say so to the user rather than answer with
  invented facts; the narration is spoken as true.
