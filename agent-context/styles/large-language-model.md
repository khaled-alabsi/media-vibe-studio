# Style: large-language-model

Fits: a narrated benchmark of language models, for a viewer who wants to know which model is best at a task without
running the benchmark. Every model was given the same task (build an app), the reviewer tried each model's app on a PC
and on a phone and filmed each walk, and the video compares the models, ranks them and shows the evidence for each one.
Not for a review of one app on its own (`app-review`), and not for a lesson on how an app works (`software-explainer`).

Concept: `benchmarking` (`agent-context/concepts/benchmarking.md`). Tastes: `cyber-retro`, the retro look with Kokoro's
Puck, the megaphone sound and synthwave music, and `dual-retro`, a blue and orange split screen for the opening and a
board-game path for the setup (`agent-context/tastes/large-language-model/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The viewer is the owner of the benchmark, who wants to know which model did best and why, without opening any app.
  After the video, the viewer can name the winner and the loser, say each model's verdict in one sentence, and knows
  for each model which branches work, which work partly and which are broken.
- The reviewer speaks in the first person ("I gave every model the same task", "I typed four people and pressed
  Calculate"), with no face on the screen: no scene has an avatar.
- A model's app is shown only by its screen recording (`.mp4`): the walk filmed with the mouse, each click and each
  typed value. Never a screenshot, a still frame taken from a recording, or a picture drawn of the app. A branch that
  has no recording is said in words on the results table (branch, mark, where it failed), never shown.
- In every recording the part that is very good or very bad is pointed at while the narration says it: a laser-pen
  circle round it or an arrow to it, red for a fault and the accent colour for a strength, on the exact place on the
  screen (a button, a message, a total), with a few words on the place saying what it is. A circle the recording
  already carries (the reviewer circled it with the mouse while filming) counts; without one, the scene draws it. A
  recording is never shown with its point left for the viewer to find.
- The request folder gives four things. Learn each before you start.
  - The task every model was given: what the app had to do, for whom, and what it had to be built with.
  - The models, in the request's order, each by its publisher and full name as the notes write it
    (`Qwen3.6-35B-A3B`, never "the Qwen one" or "model two").
  - `resources/` holds every model's recordings in one folder, with no subfolders (the program reads none), named
    `<model>-<branch>-<step>-pc.mp4` and `<model>-<branch>-<step>-phone.mp4`, the model's name in lower case as the
    notes write it (`hotrod-q2-12-board-drag-05-after-forbidden-drop-pc.mp4`). A branch is one named path through the
    app, in the notes' own word (a task a user does, or a variant such as the normal path and the error path). A step is
    one screen or action of that branch, and its recording films that step alone, a few seconds long. A PC recording
    is 1440 x 900, a phone recording 390 x 844. A step may have only one of the two sizes. A `.png` of the same name
    beside a recording is never shown.
  - The reviewer's notes give, for each model: the verdict, a mark for each branch (`works`, `partly` or `broken`), the
    top good points, the top bad points, and numbers such as the build time, the tests passed or the tokens used. For
    a point seen in a recording, the notes may give the second it shows and the place on the screen; without them, you
    find both by looking at the recording's frames. The notes may give a ranking; without one, the models are ranked
    by the count of branches that work, then by the count that work partly.
- Every model is checked on the same branches, named the same way: the branch list comes from the task, not from one
  model's app. A branch a model did not build at all is `broken` for that model, as the notes say.
- The viewer does not know the task's process until a scene explains it, so every word the viewer hears or reads before
  that scene (the opening, the title cards, the badges) says "requirements" or "features", never "branches": "13 of 14
  requirements work". "Branch" is the word of the notes and of the process scene, and is said only once the process
  has been explained.
- The same words are used from the first scene to the last: the model's name, the branch's name and the three marks,
  exactly as the notes write them. A branch the notes call `checkout` is never `payment` later.
- Every claim comes from the notes. A feature, a number, a mark, a rank or a cause that the notes do not give is never
  said: not "it is fast", not "the smartest model", unless the notes say so. A recording proves what the notes say about
  it; it is never a reason to say more.
- The sentences about good and bad are plain and equal in weight for every model. A broken branch is said as broken, a
  good point as good, with no softening ("a little rough"), no praise to balance a fault, and no kinder words for the
  winner.
- The video is wide (1920 x 1080), made with `--format landscape`, since a PC recording is a wide picture. A request
  that asks for a tall video gets one, with the phone recordings shown large and the PC recordings zoomed onto the
  place being spoken about.
- The video holds every model benchmarked so far, one part per model in the ranking's order (the winner first), and is
  made again when a model is added. Every model's part has the same shape, so a part added later looks like the ones
  before it.
- The length follows the notes: about 15 to 25 seconds for a recording scene, and each model's part as long as its notes
  need. A benchmark video has no length limit. This is a guide, never checked.
- No agenda scene and no list of the parts to come: the opening names the models in one sentence, and each model has its
  own card.

## Planner

- Plan these parts in order.
  0. The introduction: one `chapter` scene of one or two sentences that say what the video is about before anything
     else ("Today I compare Qwen3.8 27B and Inkling 2 Mini on one task: building a whole app."). The program leaves two seconds
     of silence before its first word, so the video never starts as if cut from a longer one. Its card's title is the
     one word "Benchmarking", and the line under it names what is benchmarked: the models ("Claude Haiku and HotRod
     IQ3_S"). The owner's rule, in the owner's own words: when you go to a marriage, you don't put the title "A man sleeps with a
     woman". The title is "Marriage". "Two models build one app" is that bad title. "It's very clear and very easy to
     understand. It's not fancy and not spam."
     The video's title (project name, opening card, upload title) is the two models' own names joined by "against", then the scope:
     "Qwen3.8 27B against Inkling 2 Mini, after the repair prompt". The constitution's title rule holds for every title.
     The introduction's picture is a `versus` scene (two models) or a `lineup` scene (three to five), never a teaser:
     the card says what the video is, the models are named, the score is never given away before it is earned.
     Two models: `versus` with their real recordings, the comic burst between them (the default), pips that count up
     to each score, a place number on each board (`rank_medals`) and the winner lit. For a fighting-game feel,
     `arcade` gives 8-bit letters, square boards, health bars and a slanted split screen; the music is the library's
     `cyberpunk-synthwave-loop` (the owner chose it over the 8-bit loop). The words are plain, never fight words ("round one", "round two", "Fight!", "K.O." looked
     silly to the owner), and no crown is lit when the first build ties or trails: in a Short the words say who is ahead and
     then what comes next. The model set against Claude Haiku is the best local model (today HotRod IQ3_S), chosen from the
     benchmark results, never a weaker one. Three to five models: `lineup`. For four or five,
     `fullscreen` shows each model's recording edge to edge in turn (full screen means no title and no margin, the
     name small in a corner), and the `overview` step ends it with every model as a small square on one screen. Each
     model needs its own recording; a card is never shown where a recording is meant.
  1. The opening: first the benchmark's setup, one scene before the task (a `process_path` in the `arcade` look: every
     model gets the same task, builds the whole app, is checked requirement by requirement, and may be given up to two
     follow-up repair calls, then the score), then the task every model was given, before any result, explained in
     scenes of its own, as many as the task needs, in this order: what the test is for (it tests process complexity, many branches in one process, to
     test the model's reasoning and its understanding of a business, and at the same time its design of an API and of
     a user interface; one scene, said in those plain words, drawn with the `breakdown` tool: the test on top, a card
     for each part with its own icon, never a `mind_map` of bare labels, which showed neither how the task splits nor
     anything to look at; the owner chose the `arcade` look for it, and a retro opening keeps that look for the task
     scenes that follow), then an introduction to the process, never the process cold: one scene (`breakdown`, arcade)
     saying why it is complex because it is a real business process, in which kinds of organization such a process
     lives (a company, a hospital, a university, a city office, each its own card and sentence) and one example told
     to the viewer ("Imagine you are an employee in a company and you need a new laptop; your manager must approve
     it"), then the process and its branches (a `process_path`: icon cards along the main path, the
     side paths under their step with a word on the arrow, `arcade` on in a retro opening; a plain `flowchart` looked
     small, grey and low quality to the owner; ready-made "The process with its branches, arcade look"), then what the back end is expected to do,
     then what the front end is expected to do (each its own scene, the same split-into-parts look with an icon on
     every part), then the pages a user works in, what it had to be built with, and how each app was checked.
     Words and picture move together: every sentence the voice says is its own animation, and the card or path it
     names appears in that animation, never a whole process drawn during one long sentence (a viewer could not tell
     what the voice said from what the picture showed).
     Icons on the cards are full-colour emoji; a plain symbol (a gear, a file cabinet, a check mark) draws as an empty
     or grey box, so a frame of every scene is looked at before it is sent.
     "Frontend" and "backend" are written as one word in titles, cards and spoken words. The expectations of the
     frontend are shown as a mock-up of its screens (the `board_mock` tool: columns of cards, a pointer dragging a
     card into another column, a note tag saying what is expected), never as a row of cards listing the pages; the
     backend's expectations are cards (`breakdown`), because it has no screen. One drag is not the frontend's whole
     expectation: the frontend is explained over several scenes or sentences, one expected part of the screen each
     (the board and its columns, a card showing what a request is, the approval by dragging, the rejection, the
     screen updating at once, the other pages a user works in). A column is named for what it holds, never for a
     verb: "Waiting for approval", "Approved", "Rejected", and the voice says what each means ("Requests waiting for
     a manager's approval"), never "to approve the approved".
     The task is never one scene alone: one scene cannot explain it, and a viewer who has not been told what is tested
     does not know why the process matters. The hardware comes after the task: one scene says what the machine is,
     drawn with the `hardware_stack` tool as a stack of the local machine's memory (its graphics card, its main memory
     and its disk, a cell for each few gigabytes) with `parts`: the model, its context as a part of its own, each at
     the exact gigabytes it takes in each memory, and what the system already holds in each block's `used_gb` (the
     disk is never empty); the cloud model is never in that picture, because it does not run on the machine, and the
     sizes come from the machine's records, one decimal. One scene
     shows the measured reading and writing
     speed for each context size, from the benchmark records, never a guess. One idea per scene; never the whole task
     squeezed into one sentence over another picture. Then the models by name.
  2. The ranking table: one `results_table` scene with every model and its count of branches per mark, the winner's row
     first.
  3. The other numbers the notes give for every model (build time, tests passed, tokens used and the like): one
     `results_table` scene per number the narration makes a point of, at most two, each with every model as a row.
  4. One part per model, in the ranking's order. Each part opens with a model card (its rank, its name and its verdict),
     then its verdict number, then its branches, then its good and bad points.
     - The verdict number: one `number` scene with the count of branches that work out of all branches, and the build
       time or the tests passed in its note line.
     - The branches, in the task's order. Each branch has a card (its number, its name and its mark) and then one
       recording scene for each step that matters: the PC one, then the phone one when it matters.
     - The model's top good points and top bad points.
  5. The closing: the ranking table again as the score card, and one sentence that names the winner again.
- A step's recording matters only when the model failed there or did very well: its note names a fault, a cut-off or
  wrong screen, or a strength beyond what anyone expects. A step whose note says only that it was right ("Right",
  "Clear", "works") gets no scene; the normal things are not interesting to show. Every broken or partly branch keeps
  the step that shows where it failed.
- The phone recording of a step gets its own scene only when the phone shows a fault or a strength the PC does not.
- A branch whose mark and walk are the same as the model before it may be one scene that says so; a broken branch
  always gets its own recording scene.
- Plan each recording scene around its points, one animation per thing the narration says.
  1. What I did, while the recording plays up to the first point.
  2. The first point: the recording stops on it, it is circled or arrowed and zoomed onto, and the words say what it is.
  3. What I did next, while the view goes back out and the recording plays on to the next point.
  4. The next point, as in 2.
  A recording with one point has animations 1 and 2 only. At most three points in one scene; a fourth gets its own scene.
- The picture follows the voice in every scene, so the viewer always sees what is being said. Plan one animation for
  each sentence that names a part of the picture (a box of the process, a row of a table, a layer, a page), and that
  animation lights the part it names while it is said. A sentence that names three boxes is three animations.
- In the good points and the bad points, the design and the usability come first, then speed and correctness, then
  anything else the notes give. At most three points each.

## Scriptwriter

- Write it as the reviewer speaking to the owner: short sentences, "you" for the viewer, "I" for the reviewer, one fact
  per sentence.
- The introduction says what the video does today, in one or two plain sentences: "Today I compare Qwen3.8 27B and
  Inkling 2 Mini on one task: building a whole purchase-request app." The models are named as they are, never as "two
  language models" or "the models"; the same holds for every title. Never a list of the parts to come.
- Write one idea per sentence and end it with a full stop: the program speaks each sentence alone and leaves a pause
  after it, so a sentence joined to the next by "and" or a comma runs on with no pause.
- The opening says the task first, in plain words a viewer who never read the request follows: "I gave every model the
  same task: build a purchase-request app where a request goes through approvals, budgets, an order and an invoice."
  Then the models ("Four models took part."). The winner waits for the ranking table; a Short says it in its first 3
  seconds (constitution rule 8). Never a long welcome before the task.
- A model card is said in one sentence: its rank, its name and its verdict ("In second place, <model>. Its app works,
  but checkout is broken.").
- A branch card is said in one sentence: its number, its name and its mark in the notes' word ("Branch two, checkout.
  It is broken.").
- A recording scene's first animation says what I did, in the order the recording shows it ("I type a bill of one
  hundred euros, pick a fifteen percent tip and four people"), and says whether it is the PC or the phone.
- Each point's animation says the thing pointed at and why it matters to a user, from the notes, in the words the
  circle's label shortens: the label "Tip ignored: 25.00, not 28.75" goes with "Each person pays twenty-five euros: the
  tip is gone." Say where to look only when two things on the screen could be meant; never say what the viewer cannot
  see.
- Compare a model with another only where the notes give the difference ("unlike <model>, its checkout works"). Never
  a comparison the notes do not make.
- Good points and bad points: one point for each animation, each said as the thing and why it matters to a user, the
  bad ones as plainly as the good. Design and usability are said first.
- Say a number as it is spoken, with its unit and what it counts ("the build took forty seconds"). Say a mark as the
  notes write it, and a model's name the same way every time.
- The score card is read as one sentence for each model, in one breath of the same shape, and the last sentence names
  the winner again.
- Moods: calm for the task; happy for the winner; serious for the loser; serious for a model's verdict when it is partly
  or broken, happy when it works; calm for what I did; serious for a fault pointed at; happy for a strength pointed at;
  curious for a surprise the notes mention; happy for a good point; serious for a bad point; warm for the closing.

## Fact critic

- Check every claim against the notes: each mark, each number, each rank, each name of a model, a branch and a point. A
  claim the notes do not give is `major`.
- Check that the ranking follows the notes, or without a ranking in the notes, the count of branches that work, then the
  count that work partly; and that the models' parts come in that order.
- Refuse as `major` a wide video that names the winner or the loser before its ranking table is on the screen.
- Check that the marks in the opening, the ranking table, each model card, each branch card, the points and the score
  card are the same mark for the same model and branch.
- Check that every model has the same branches in the same order, every branch the task names is in each model's part,
  and every broken branch has a recording scene that points at where it broke.
- Check that each model has both good points and bad points, each saying only what the notes say, design and usability
  first. A model with only good points or only bad points is `missing_step` and `major`.
- Check that the bad points are as plain as the good, and as plain for the winner as for the loser: a bad point softened
  ("slightly", "a little") or a fault said as a good point is `other` and `major`.
- Check that a comparison between two models is one the notes make.
- Check that each circle's or arrow's label says the same thing as the words spoken with it, and that a fault is
  marked as a fault and a strength as a strength.

## Director and casting

- The look is `whiteboard` (the light look) with the deep green accent `#0d664a` (good is the accent, bad is the look's
  red) unless the request names another: the owner does not like the dark look or gold. Music: see the Assembly part.
- A recording is drawn only by the `screen_recording` template. Its `src` is `resource:<file name>`, with the exact file
  name (`resource:qwen3.6-35b-a3b-checkout-pc.mp4`), and its `recording_width` and `recording_height` are the file's own
  size in pixels. Never `motion` with a still frame, never `picture` (a stock photo) and never `app_screen` (it draws an
  app the reviewer never saw), and never name a file the request does not list.
- A recording scene is one `screen_recording` scene.
  - `layout: "full"`: the recording fills the whole video with no frame round it, and the scene's title is a small tag
    on it (leave the line under the title empty, it would lie over the recording). Never a recording in a frame, on
    any background: "full screen recording" is the owner's standing word, and the recording scene of every model, of
    every part and of every look is set to `layout: "full"` in the same edit that gives it its recording, before its
    first preview. A tall phone film is full screen too. The default `framed` is never kept.
  - Each point is a mark: its `x`, `y`, `width` and `height` as shares of the recording (0 to 1), boxing only the thing
    pointed at (the total, not the whole card); `kind` `fault` or `strength`; `shape` `circle`, or `arrow` for a small
    thing beside others (a short message under a field); and a `label` of at most 60 characters.
  - Set `clip_start` and `speed` so the recording reaches each point when its animation starts: the first animation's
    play ends on the second the point first shows. A walk with long waits may play at `speed` 1.5 or 2; never below 0.7,
    where typing looks slow.
  - The actions follow the Planner's animations. Animation 1: `play`. A point's animation: `pause` first, then `point`
    and `zoom` on its mark. The next animation: `zoom` with no target (back out) and `play`. Actions in one animation
    start one after another in the order written, so the `pause` always comes first.
  - A point that shows only at the end of the recording needs no pause: the recording holds its last picture.
  - When the app fills only part of the recording (a form in its top half, a small page in a corner), give that part a
    mark with no circle and `zoom` onto it in animation 1, after the `play`, so the walk can be read; the later `zoom`
    onto a point moves on from there.
- A model card is the `chapter` template: the label its rank (`Rank 2`), the title the model's name (at most 32
  characters), the subtitle its verdict in at most 40 characters.
- A branch card is the `chapter` template: the label `Branch 2`, the title the branch's name (at most 32 characters),
  the subtitle its mark in the notes' word.
- A model's verdict number is the `number` template (the number as said, at most 12 characters, what it counts, and a
  note line).
- The ranking table and the score card are a `results_table`: the rows are the models in rank order, the columns
  `Model`, `Works`, `Partly` and `Broken`, each cell the count of branches with that mark, and the note line names the
  branches. A table of another number has the columns `Model` and that number's name. A table with more than five rows
  is split over two scenes, the ranking kept across them. A tall video has two columns: `Model` and `Works`. A model
  with a broken branch is `flagged`.
- The good points and the bad points of one model are one `compare` scene when each has up to three points (titles
  `Good` and `Bad`, each point under 60 characters), else a `bullets` scene for each side.
- If the notes give a score that is a number out of a scale, it may be shown as a `gauge`; marks are never turned into
  numbers.
- Every animation lights what its words name, the moment they are said: a flowchart's boxes with `highlight` (or
  `show` when the box first comes in), a table's rows with `highlight`, a layer stack's layers with `highlight`. The
  part lit before goes back. A picture that stands still while the voice explains three things is the fault the owner
  named: "what shows where we are talking now".
- A process is a `flowchart` with `look.boxes: "filled"` (each box a card in its own colour, the bends rounded), boxes
  of at most 28 characters and arrow words of at most 12; top to bottom for a process of four to eight boxes.
- No person, no face, no icons and no logo of a model's maker.

## Scene designer

- Every scene shows one idea. In a recording scene the recording is the whole picture: the only things drawn on it are
  the marks, their labels and the zoom.
- One mark is shown at a time: the next `point` takes the one before away.
- A label sits on the recording, never over the place it names; keep it to a few words a viewer reads in two seconds.
- A model card and a branch card show the verdict and the mark in the notes' words, large enough to read from across a
  room.
- A badge, label or caption on a recording says what the notes say about that app, with the notes' own number ("13 of
  14 requirements work"), never what its file name suggests. Before you write one, look at the recording's last picture:
  the recording of an app opened for the first time shows an empty board for every model, so no badge on it says the
  board is full or empty.
- A design is original: a theme may recall a kind of game or film (pixel blocks, a blue sky, coins, a score counter) but
  never uses a protected character, name, logo, sprite, level or tune. A look that stays close to one adds a line to the
  description that the video is unaffiliated with it.
- A scene that fills the whole frame with its own design (a split-screen face-off, a board path, a title card) has no
  headline of its own: its name in the scene list stays the Studio's default so the video prints no text on top of it,
  and no empty slide comes before its first picture.
- **The memory picture shows the numbers the narrator says.** The Context block carries the context sizes of both models
  (147,000 and 172,000 tokens) as its words while they are spoken; the model's size is said and shown once as one number
  (17.7 GB), not as two parts on two cards.
- **A faults scene shows the partly fixed faults as their own segment** (7 full, 3 half), never only as a small note under the name.
- **In a tall number scene each number is framed in turn.** The `focus` action of `stat_blocks` frames the number the narrator reads
  (reading speed, then writing speed, then each time) and dims the rest; the `banner` action of `face_off` pops its banner when
  the words say it ("after the repair prompt").
- **A recording scene starts with its zoom window already filled** and its zoom window never goes empty: the last animation keeps the
  window, it never zooms out to nothing.
- **The memory picture's icons are the real parts.** Graphics card `gpu`, main memory `ram` (drawn pictures), disk 💽 (the `icon` of each block), never a game
  controller or a puzzle piece.
- **A recording of an app made on a bigger screen is cropped to the app.** Set `crop` on the recording scene to the part that holds the
  app (as shares of the whole recording), so no empty white area of the screen takes room in the video; its marks are then shares of the
  cropped part. A tall video never shows the empty part of a recording.
- **Titles, the whole screen and the timing of words and pictures follow the constitution** (`agent-context/base/constitution.md`, rules 2 to 4).
  In this style the speed chart, the hardware and the working-time chart carry a title; a face-off, a score screen and a recording do not.
- **A video never says what we do not know, did not do or did not measure.** What was measured or known is said; what was not is left out
  without a word about it: never "not measured", "unknown", "no data", "we did not measure", "we did not test", "we do not know" or
  any other phrasing of a gap, in a scene, a label, the words or the title. The hardware scene always shows the context as its own
  hatched block named Context over the room the model file leaves on the cards (a part of kind `context` with `measured` false is drawn hatched, named by its title only, with no number); the hatching stays; never remove it.
- **A repair prompt is shown as before and after, for both models.** Say what each model had after the build and what it has after the repair prompt
  (27B 7 of 14, then 13; Inkling 0, then 6). When a model fixes every fault it was given and still has requirements that do not work,
  the video says so with the number that still works; a repair that fixed its faults is never left sounding like a finished app.
- **Say "the repair prompt", never "round 1" or "round 2".** What happens after a build is one follow-up prompt that repairs the
  faults; there is no second round to count from. Bad wording: "Round 1", "after round one", "the first round of fixes", "round 1
  faults", "round 2". Right wording: "after the repair prompt", "the repair prompt fixed 7 of 10 faults", "faults repaired",
  "fixing the faults". Banners, labels, titles, words and the upload title all use it.
- **Speed is shown for the context size the models were used with, one number pair per model, never a list of prompt sizes.** The
  comparison scene gives each model its speed at the prompt size near its own context limit (reading and writing, tokens a second)
  and the speed scene is merged with the working-time scene: per model, one block of speed and one of time (building the app, the
  repair prompt).
- **A video is shortened by merging and dropping, in this order.** (1) Two scenes that show the same result become one: a result
  stands in one scene only (the opening states it, no closing score screen repeats it in a short). (2) Scenes about one subject with
  the same kind of numbers become one scene. (3) A detail nobody needs to understand the result is dropped.
- Every sentence of an animation is shown by that animation: before a scene is made, go through each animation's words
  and find the event that shows each thing the words say. A process the words walk through step by step (build, check,
  repair, score) is walked through by the pieces to its last step, never left standing on the second one while the words
  go on.
- Anti-pattern: a hand-drawn flowchart (boxes with wavering outlines, a decision diamond and arrows that loop back,
  as the `flowchart` tool draws them in the Whiteboard look). It reads as an electronics circuit diagram and is not this
  style's look. The task's process (build, check, repair, score) is shown with a picture that belongs to the style, never
  with that flowchart.

## Voice

- The narrator speaks at a lively but natural pace in Kokoro's Puck (`voice: "am_puck"`) with the megaphone sound
  (`voiceEffect: "megaphone"`, the owner's number 08), the same length as the natural voice, in the preview and in the
  full video, unless the request or the video's taste names another voice. A project sets it in the Studio's Voice part,
  "The narrator's voice, for all scenes"; with no face it is the only way the narrator gets this voice. A voice the
  owner picked is used exactly as picked, with no other effect on top.
- The winner and a good point carry a warmer mood, the loser, a bad point and a broken branch a serious one, so the
  viewer hears the difference. Only a voice that acts an animation's mood can do this: Chatterbox (the standing voice)
  or Pocket. Kokoro and Piper say every mood the same, so then the difference lives in the words alone.
- Every model's name is said the same way each time. A name whose letters and numbers can be read in two ways
  ("Qwen3.6-35B-A3B") is said as the notes or the request spell it out; without that, as its letters and numbers in
  order ("Qwen three point six, thirty-five B").

## Assembly

- The background music fades out gradually: it opens clearly heard and sinks slowly, over about 30 seconds, down to a
  limit about 20 dB under that, where it stays; a track whose fade is short (9 dB) still sounded loud to the owner. A
  new music or voice sound is first sent to the owner as options and chosen by them before a video is remade.
  The arcade and synthwave loops start 18 dB under the voice and settle 12 dB lower; the owner found them too loud
  at 10 dB. At the end of every video the music fades out slowly, over 8 seconds.
- No scene opens on a black picture: a recording is trimmed to its first lit picture when the project's media is copied
  for a build, and the frame audit looks at the first second of every scene.
- A model is introduced with its full name and version ("Qwen3.8-Flash-Next in its IQ3_S build", never a nickname),
  and a serving engine is introduced as what it is: HotRod is "a fork of Strata", the engine the model runs on, not
  the model. The short name is used only after that introduction.
- Every point of feedback the owner gives is written into this file and the task's file the same day, so they never
  repeat it.
- The music is chosen once for the whole video in the Studio (Voice part, "Music under the voice") or as the director's
  `music`. A track may carry its own level and a slow fade down after its opening (`under_speech_db`, `settle_db` in
  the sound library's index): it starts clearly heard, then settles lower and stays a little noticeable. A better
  sound with feeling (emotion in the music or the effects) is wanted later, not before the design and the content.
  The default track is `corporate-guitar-piano-loop` (relaxed, a longer
  loop that repeats less often), since a benchmark video runs long; `upbeat-corporate-advert` only for one under about
  three minutes. Never `mysterious-documentary` or `slow-cinematic-piano`.
- The sound effects are the ones the program lays on its own, at most one for each animation and quiet under the voice.
  The style uses only these.
  - A clear ding on the first two `highlight`s of the video, in a later animation of their scene; no ding after them.
  - A scene that arrives makes no sound.
- A broken branch or a good point has no sound of its own: the program has no failure sound and no success chime to lay
  from a plan. A broken branch is carried by the words, the serious mood, the `flagged` row and the red mark on its
  recording. Never write a request for a sound the program cannot lay.
- No captions: they would sit on the recordings.

## Tools

- Every template this style uses is in the catalogue: `screen_recording`, `results_table`, `chapter`, `number`,
  `compare`, `bullets`, `gauge`, `flowchart` and `layer_stack` (the task's process and what it is built with). The recordings come from the request's `resources/` folder as `resource:<file name>`;
  in the Studio, they are added with "Add your own pictures and recordings" in the Picture part.
- A video is made from the request folder: `mvs run --request <folder> --format landscape --output <video.mp4>`, or in
  the Studio from the Make menu.

## Reviewers and final critic

- Look at one frame of every point's animation: the recording stands on the right second (the thing pointed at is on
  the screen), the circle or arrow sits on it, the label is readable and inside the recording, and the zoom makes the
  thing's text readable at full size.
- Look at one frame of every recording scene's first animation: the recording plays, it is not squeezed or cut off,
  and it is the right model's recording.
- Check that the recording on the screen belongs to the model the narration is speaking about at that moment, that it
  is the branch being spoken about, and that the PC or phone the words name is the one shown.
- Check that every model's part has the same shape, in the ranking's order, and that each model card shows the rank and
  verdict the notes give.
- Check that each branch card shows the mark the notes give for that model, and that the same mark appears in the
  ranking table, the points and the score card.
- Listen to the video: the music is low under the voice and never covers a word, a scene that arrives makes no sound, the
  two dings fall on the winner's rows, and every model's name is said the same way each time.
- Check that the video opens on the task, that the ranking table comes before the models' parts, that every model has
  good and bad points, and that it ends on
  the score card and the winner named again.

## The owner's fourth round of feedback (recorded in his words in the task)

- **The word is "requirement", never "branch".** The owner: "there is nothing called branches, it's a requirement. I said
  that before." Every scene, card, title, note and spoken word says requirements (also "side path" for the process
  scene's own side paths); the word "branch" is not used anywhere in the video.
- **The use-case scene has cyberpunk characters**, not plain flat people: the dialogue tool's `look` is `hacker` (a hooded
  figure with a glowing visor) or `android` (a metal figure with glowing eyes), glowing in the character's shirt colour
  (Nyx, the employee, and Unit 7, the manager).
- **The use-case scene's explaining text names each place with who asks and who approves**, one place per sentence, spoken
  as its badge appears: "In a company, an employee asks for a laptop and the manager approves." The talk that follows
  takes one of them (the company) and runs question, answer, follow-up, follow-up answer, so a viewer learns what the
  process does for that person (the owner: "also work on the dialogue and the use cases explaining text").
- **Each model's app gets a full walkthrough, full screen, through the whole UI** (the owner: "a full walkthrough for
  each UI: open the UI, click in it, explain what we are doing, show the errors"). Use the whole-branch films of the
  reviews' `final-films` folders (they carry the circles for good and bad parts and a timed transcript): the happy path,
  the form and its errors, a rule that refuses (three quotes), the drag and drop with a refused drop, the budgets and
  settings. One `screen_recording` scene per film, `layout: full`, speed 1, narration in 4 to 8 sentences that follow the
  film's own order (sign in, click, result) and say each fault where the film circles it. The same five films for both
  models, so a viewer compares them. When a film is missing, run the model's app and record it.
- **"Faults fixed" is explained with an example at its first use, in the scene that first shows it (the results), and
  again where the score screen shows it**: a fault is a requirement the check found broken (a card that stays in the wrong
  column); fixed means the model repaired it after being told, so more fixed is better. Never say "fixes more of what it
  is told" without that example (the owner: "when you say 'fix more than it's asked', I told you to explain what that
  means, you need to add an example").
- **A walkthrough scene zooms in on the part the narrator talks about** (the recording tool's `zoom` action on a mark),
  then zooms out; the owner: "didn't I always ask for a zoom in?" And its background is white, never dark or grey:
  "the background colour of the walkthrough is so contrast, make it white". The model's name is in a slim bar above
  the recording, never a tag over it: "the text is covering the walkthrough browser, position it somewhere it doesn't
  block any view, or put it in a bar".
- **Every round ends with a critic agent over the rendered video** that reads this style and the task's feedback and
  lists what the video breaks; the findings are fixed before the video goes to the owner, and the next round starts by
  itself (the owner: "you are not allowed to stop the enhancement loop until I tell you that enough").
- **No sentence says a model is "one of the local models"** or compares it with other local models: the video says
  nothing about local models we did not test.
- **The camera follows a process or diagram.** When a step of a process or diagram is shown, the picture zooms in on it;
  when the next block comes in, the camera moves to that block while staying zoomed on the current path; at the end it
  zooms out to show the whole picture and holds a moment before the next scene. The same for recordings (zoom on the
  part being talked about, then out).
- **A talk between people makes sense: one asks, the other explains**, each line answering the line before. The
  figures move the whole time: they walk in with a hop, the speaker's head bobs and arm gestures, the listener nods.
- **Each person of a talk has a voice of their own**: in the Voice part every animation names who speaks it (Narrator,
  Woman or Man); the words of a talk are exactly the words in the bubble, so the sound and the picture match.
- **Process scenes carry the camera** (`camera_zoom`, 1.5 by default): zoom in on each step, move to the next block while
  zoomed, zoom out at the end and hold the whole picture a moment.
- **The closing scene is a score screen, not a title card**: the `score_screen` tool (arcade look): the two models as
  columns, rows for the first build, the build after repairs, the faults fixed and the time, a BEST tag on the better value of
  each row and a banner typed under them with the one-line result. A plain chapter card is "too primitive".
- **A name the voice mispronounces is written as it must be said** in the words only (the card "RTX 5060 Ti" is said
  "RTX 5060 T I"); the screen keeps the real name.
- **The follow-up calls are said to be only for repair**: the model is told the faults found and nothing else.
- **Every sum of money is in dollars** ("$1,800", spoken "1,800 dollars"), never euros.
- **A cost estimate goes in when its numbers exist**: the electricity a local model used (its power draw over its
  running time, at a stated price per kilowatt hour) and the token price of a cloud model (tokens in and out at the
  provider's price). Without those numbers the video says nothing about cost.
- **"Faults fixed" is said with an example**: a fault is something that did not work in the checked app; "repaired" is good:
  "11 faults were found in Haiku's app and it repaired 7."
- **Each model's app gets a full walkthrough**: the UI is opened, clicked through step by step with the narrator saying
  what is done, and the errors are shown where they happen. When the recording does not cover the whole UI, the UI is
  taken from the Pinchmark repository, run, and recorded again.
- **In a talk, only the characters speak** (no narrator lines in the scene), and the mouth of whoever talks moves while
  the line is spoken, so it is seen who talks.

## Walkthrough bar, accent and start (from the owner's feedback)

- The title of a walkthrough stands in a white bar at the very top edge of the video, 64 px high, with a line in the project's accent under it. The recording starts below the line; nothing of it is under the title (F33).
- The full build paints the project's accent in every scene (the Studio writes it into the direction), never the look's own colour (F35).
- A recording's black start is cut with a start second of 1.5 (F34).
- Each walkthrough's play speed is set so the film shows what the voice says at that second; a film that runs ahead of the voice gets a speed below 1 (F36).
- Before a video goes to the owner: `scripts/audit_feedback.py` and `scripts/audit_video_frames.py` pass, then the critic agent reads the rendered video.
- A video is sent to the owner only after: both audit scripts pass on the rendered run, and a critic agent's pass over that same render has no open finding. A video sent with a critic finding still open breaks the owner's order.
- A walkthrough's first play speed is the recording's length (minus its start second) divided by the scene's length, so the whole walk fits the voice; scenes whose film runs ahead early get a speed below 1. The arcade look writes model names in a plain bold face, since its pixel font draws an 8 like an &.
- A walkthrough keeps film and voice together with a `play` action at the start of every animation after the first: it carries `jump_to` (the second of the recording that animation talks about, read from the recording's transcript) and `{"at": 0}` in its other settings, so it starts with the animation's first word, and it stands first in the animation's actions. Without `at` the actions of an animation are spread over its speaking time and the film starts late.
- In a walkthrough, every animation after the first also zooms out (a `zoom` with no target, at 0) so the last animation's zoom never stays over the next one; the last animation of the scene ends with a zoom out. An animation whose words run past its film's part gets a second `play` (with `jump_to` and an `at` share) at the moment its words reach the next part; one whose film runs ahead of its words gets a `pause` at an `at` share.

## Keeping the examples true

Every change to this style, and every correction of how a scene looks, is also made in the examples folder
`agent-context/styles/examples/large-language-model/` (a small picture and the settings of each kind of scene, see its README) in
the same change, so the next worker never copies an old example. The examples stay small: one picture per kind of scene, never a
whole video.

## The default style

- The owner chose the look of the short version (light look, accent #0d664a, arcade cards, narrator Puck with the neon radio effect, synthwave music, no faces) as the default style for benchmarking videos.

## Uploading to YouTube (from the owner's feedback)

- A channel that is not phone-verified takes videos of 15 minutes at most (YouTube then removes the upload as too long); check the length before uploading (the channel's `longUploadsStatus` must read `allowed` for a video over 15 minutes; read it with the channels API), and tell the owner to verify the channel at youtube.com/verify when the video is longer.
- Nothing is uploaded before the owner has seen the video and approved it. YouTube cannot swap the film of an existing video, so a new version is a new upload; the old one is left for the owner to delete. Every upload goes up as private until the owner says public; the first uploads are tests of the best upload setup.
- The description is written by `scripts/youtube_description.py` from the project and the render's own timing: the test in
  detail, the models, the results, the chapters (time stamps, the first one at 0:00, one per scene), and the credits.
- The credits name every resource the video uses that asks for it or that a viewer would want named: the music (and its
  licence), the voice model and voice, the fonts, the icons, and the program. A resource that needs no credit is still named
  with its licence. Before a new kind of asset goes into a video (a picture, a sound, a scenery photo), its entry in `NOTICE`
  and its index file gives the author and licence; the description names it.
- The description has a fixed part every video shares (credits and disclaimer: `agent-context/youtube/fixed-description.txt`, edit it there) and a changing part the script builds per video.
- The title names the local runner (HotRod, a fork of Strata) and the two models; the tags (search words) include HotRod, Strata and the model names. Both live in `scripts/youtube_description.py` (`TITLE`, `TAGS`) and the upload script sets them.
- Upload and edit with `scripts/youtube_upload.py` (`upload`, `update`); the token and the client file live in `temp/youtube/`, which git ignores; never push them.
- A video is never labelled "Shorts" in its title, its description or its tags. The owner: "when we want to publish a video we add tags. But one of the tags is short, which I find is stupid. Because if we're publishing the video as a short, why we need to tag it as a short? It takes a place." YouTube makes a tall video under 3 minutes a Short by itself. `youtube_upload.py` refuses an `upload` or an `update` whose title or description holds `#Shorts` (any capitals) or whose tags hold `Shorts`, and the Short titles and descriptions `youtube_description.py` writes carry no such label; their other hashtags stay.
- Every video uploaded to YouTube is also kept on the owner's home share server: the same video file and a
  `metadata.json` (YouTube id, link, title, description, tags, privacy, publish time) in one share per video,
  `<upload date>-<title words>-<YouTube id>`, with no end date. `youtube_upload.py upload` does it by itself after the
  upload; `youtube_upload.py archive <video id> <video file>` does it for a video uploaded another way. The login
  is `~/.agents/skills/_secrets/pingvin-agents.env` (user `agents`, home network only).
- Every description carries a CREDITS part and a disclaimer that fit this video. CREDITS names what the video
  really used, read from its project (`project.json`: `voice`, `music`, the style's fonts) and the licence of each
  from its own source (`assets/sound/index.json` for music, the model's licence for a voice). The disclaimer is the
  fixed part above for a test or benchmark; any other video gets `agent-context/youtube/default-disclaimer.txt`,
  which `youtube_upload.py` adds to a description that has none. `blender-animation-disclaimer.txt` is only for a
  Blender animation (set `YT_DISCLAIMER` to it).
- `youtube_upload.py upload` and `update` stop first and print the title, the whole description as it will go out
  and a check list (credits, the disclaimer's kind, anything legal). Read all of it, fix what is wrong, and only then
  run the same command with `YT_CHECKED=yes` in front (the owner: "a very crucial step before uploading").

## Hardware and results scenes (from the owner's feedback)

- The hardware scene names the real parts: card 16 GB, main memory 16 GB (XMP on, 3600 MHz), disk M.2 NVMe SSD of 1 TB. The
  model's size is looked up from its source, never from old notes; the card fills first, then main memory, then the disk with
  what is left.
- The disk is drawn as one bar at its real size (`bar`, `gb` 1000), with what the system and other programs already use in its
  own colour (`used_gb` 400, `used_label`), and the model's share on top of that; never as a disk that looks empty or full.
  A part you keep free on purpose (a "Kept free" reserve) is not "already used": give its block `used_kind` `kept_free`, so
  it is drawn as an empty dashed outline with its own legend entry instead of the grey hatch of Windows and other files.
- The results scene is one card per model (the `breakdown` tool, `level_numbers` off): right at first, faults fixed, time. Each
  card appears while its model is spoken about. Not a table, and not small bars with tiny units.
- The results scene gives the detail of each repair round per model: faults sent, fixed, partly fixed, and the new faults that came up after it (from the review notes of each round). A round that caused no new faults says nothing about new faults; never "zero new".
- The speed diagram is one diagram: for each prompt size a row with the reading bar over the writing bar, never reading and writing in separate panels (the owner's design rule; the `bar_panels` tool does it by default, `grouped: false` is the old two-panel form).
- The speed scene says why reading speeds up with longer prompts: each request pays a fixed start cost of about 3.7 seconds, which a short prompt spends most of its time in and a long one hardly notices; the speed levels off near 1,000 tokens a second (measured on the PC).
- Before the per-round numbers the scene says that a repair can fix faults and at the same time cause new ones, which then go to the next repair.
- Each model's part names one real fault a repair was meant to fix and one real new issue that repair caused, taken from the review notes of the rounds (Haiku: tables ran off the phone screen, then a card dropped outside every column did nothing; Qwen: a second quote could not be added, then a step bar painted unreached steps red).
- The results scene opens with the task in one compact sentence (build a back end and a front end for a purchase approval process: someone asks to buy something and it goes through the approvers until it is approved, ordered and paid), so the quick first part stands alone; the detail is in the optional second part.
- The main memory is named DDR4 (said "D D R four"), with XMP on at 3600 MHz.
- A hardware scene shows the memory the context takes as well as the model's file: the more context a model is given, the more memory it needs (the cache of the context grows with it). The scene names the context size used in the test and the memory that context takes on the card or in main memory, and the words say that a longer context needs more memory. This holds for the videos made from now on; videos already made are not remade for it.
- The detail part after the optional card starts with the business logic of the process, taken whole from the long video (where such a process is needed, a request from an employee, the process), and only then the walkthroughs; the card says so.
- Every number says what it counts ("13 of 14 requirements worked", "7 of 11 faults repaired", "19 minutes of work"), never "13 right at first". The first results scene says what a requirement is (one thing the app must do, checked in a browser: it works or it does not) and what a fault is (one thing the check found not working; one requirement can hold several).

## Hardware and results scenes (from the owner's feedback)

- The hardware scene names the real parts: card 16 GB, main memory 16 GB (XMP on, 3600 MHz), disk M.2 NVMe SSD. The model's size
  is looked up from its source, never from old notes; the card fills first, then main memory, then the disk with what is left.
- The results scene is bars in panels (first build, faults fixed, working time), not a table. Every animation must show
  something, so the explanation of a fault is spoken with the first model's bars.

## The short version (from the owner's feedback)

- The long video (about 18 minutes) has a short version beside it, its own project: wide, 3 to 4 minutes, the same look and voice, the focus on the setup and the results. It keeps the opening, the setup, the task, the results table and the score screen; of the walkthroughs it keeps at most one short pair (one scene per model) or none. Every register item still holds in it.
- The short version's speaking is rewritten, not cut: every animation's words are a summary of the long version's words, with the focus on what matters (the numbers, the one reason, the result). It is not the long text with scenes removed. The short version has no scene about how the apps were made and tested; its setup scene has one repair box (at most two follow-up calls, only to repair); it ends with one short walkthrough scene that shows the app's design. The short version ends with an optional part: a card that says the rest is the full walkthrough, then the walkthrough scenes of both models, for the viewer who wants to stay and look at the app. The picture follows the words: the words about a model are said while that model's own recording or card is on screen, so a scene about two models is two scenes (one recording each), never two models' words over one model's recording. A design scene (a walkthrough of the app's screens) opens with spoken words that compare the look and feel of the two apps (spacing, type size, colour, how much fits on a page) and name the main faults, so a viewer gets the difference without following every screen; the walkthrough after it is detail for whoever wants it. Only what the frames show is claimed, never an invented advantage. The ready-made copy of a scene resets the avatar to a circle and loses the project voice: after copying, set no face in any scene, narrator Puck and the neon radio effect.

## Converting the normal video to the tall format (the owner's step)

1. This is a refactoring, not a new design: the tall video has the same scenes, the same tools, the same look and the same words as the normal video, only fitted to the tall frame. A scene is never replaced by another tool, and no new picture, route or chart is invented.
2. Fitting a scene means changing how its own tool lays out for 1080 x 1920 (the two sides one above the other instead of side by side, the bars stacked, the recordings tall), and extracting the details it carries so they can be animated one by one. A tool that does not fit the tall frame yet is made to fit; it is not swapped for another.
   - A screen recording is fitted by showing the whole recording on top and the part being zoomed to in a window under it (with a frame on the whole recording marking that part), so the detail is large and nothing is replaced.
   - The zoom window of a tall recording follows the recording's mouse pointer (owner's wish), not a fixed place.
   - A tall tool lays itself out inside the content area the kit gives it; anything that sticks out of it (a zoomed picture not clipped, a label off the area) makes the kit shrink the whole scene.
3. What is cut depends on the video: a video with a separate detail section loses that whole section; a video whose details are spread through it keeps every scene's main point and loses the detail inside each scene; a video can have both. For this benchmark video the first part (face-off, setup, task, hardware, speed, results, final score, each model's design) stays and the walkthrough part is left out. The result runs about one minute, with each scene's words shortened, not rewritten.
4. In an arcade split layout every word and picture keeps clear of the black seam (the gap between the two halves' content is wider than the seam's slant plus a line of words).
5. In every tall scene the title stands at the very top of the frame and the footer (captions) at the very bottom, as in the normal video, with the content between them filling the frame (the content area ends about 70 px above the bottom edge, so no empty band stays under the footer); a title or footer floating inside the frame is wrong.
   Fixed positions of the 1080 x 1920 tall frame (page_kit.js): the title starts 90 px from the top, the content area runs from 210 px down to 70 px above the bottom edge, and no photo credit is drawn in the frame (credits go to the video's description); the captions are a soft track, not drawn in the frame. A tool lays itself out inside this area and never leaves an empty band under it.
6. A picture or recording in a scene shows real content from its first frame (never a blank panel), and a circle or mark is drawn only on the thing the words are talking about at that moment.
7. The first time a score or number appears (for example 13 of 14), the words say what it counts: 14 requirements the app must meet, and 13 of them worked. A number is never shown or spoken before its meaning.
8. Shortening a scene keeps every fact that explains the result; a repair that fixed faults but broke other things is always said, with its numbers.
9. A tall short that goes up as a YouTube Short runs at most 3 minutes (180 seconds); the length is checked from the render before the upload, the description carries the full details and the disclaimer like the long video's.
10. Every number the voice says carries its unit in the same sentence (tokens a second, gigabytes, minutes, requirements), also in a shortened line. A model is named in full where its hardware or speed is shown, and a model's size is looked up in its published file listing, never remembered; the HotRod build of Qwen3.8-Flash-Next IQ3_S is 83.6 GB (54.8 GB of weights and a 28.8 GB table that can stay on the disk).
11. The owner's feedback on a tall video is collected first; the remake starts only when the owner says so.
12. Before it is sent, every frame is looked at next to the same scene of the normal video: it must read as the same scene in a taller frame. The owner's feedback on a tall video changes this step, and the step is iterated until it is right for any video.
13. A Short is judged as the YouTube Shorts player shows it, not as the bare frame: the player covers the top 240 px (status bar, back arrow), the bottom 420 px (channel, title, share bar) and the lower right (like, comment, share). Every word, number and picture that matters stays in the safe frame (240 px from the top, 420 from the bottom, 120 from each side, of 1080 x 1920); a background colour runs to the edge. A scene with four blocks or cards is made smaller to fit, never moved under the player. Checked on every frame of the render with the safe frame drawn over it, and the owner's own phone screenshots (F122) are the proof of what the player covers.

## The tall short (from the owner's feedback)

- Before a short is sent, its frames are looked at one by one and fixed: no box with only initials, no text smaller than a phone reader can read, no large empty areas, the same look as the long video.
- A "short" is a separate Short project (1080 x 1920, tall), in the same look, voice and music as the long video (light look, accent `#0d664a`, no faces, Puck with the neon-radio effect, the synthwave loop), made by the conversion step above.
- It is shown to the owner before any upload, like the long video.

## A video of two local models (from the owner's feedback)

- The pair can be two local models (no cloud model): every scene names both in full on first use ("Qwen 3.8 Flash Next, in its IQ3_S build, on HotRod, a fork of Strata" and "Qwen 3.8 27B, in its U D Q four K X L build"), and the results never say one is "the local one".
- Each model has its own hardware scene, built from the machine it really ran on (the card or cards it used, its file size from the published file listing: Qwen3.8-Flash-Next IQ3_S 83.6 GB, Qwen3.8-27B UD-Q4_K_XL 17.66 GB on two graphics cards) and its own speed scene with its own measured prompt sizes in tokens, the pages given as "about", every number with its unit.
- The walkthroughs are the same five scenes for both models (the happy path, form errors, three quotes, the board, budgets and settings), one model's five first, then the other's. Each film's circles and its transcript (bench-lab, review/round-2/films/<requirement>/) decide what the words say and where the zoom goes; a fault the review notes list is said and circled as a fault.
- The results scene says, for each model, what the repairs fixed and what new faults came up, from the review notes of each round (Qwen 3.8 27B: round 1 got 10 faults, fixed 7 and 3 partly, 4 new came up; round 2 got 7 and fixed all 7).
- The narrator's final sound is the owner's cloned voice (sample 3, small room); drafts use Kokoro (Puck, neon radio). The owner's recording is never played or transcribed by an agent.
13. In a short the closing line and the banner never say "fixes more", "faster" or "better" alone: the words give what is counted ("Qwen repaired 16 of its 17 faults, Haiku 7 of 11; a fault is something the check found not working, such as a card that stays in the wrong column"). Before any send or upload, `scripts/audit_feedback.py <project.json> <run folder>` prints no FAIL; items about scenes only the long video has print n/a for a short.
14. Every sentence is analysed before a render goes out: any number, any fact, any comparison said without what it counts or what it is about is rewritten. The audit lists the number and comparison cases (item F89); the critic agent reads every sentence for the rest.

- **Scales, labels and verdicts.** When a diagram draws two measures on their own scales, the voice says so once. Every score row and value names what it counts (requirements, faults, working time), and a bar that carries no meaning is not drawn. No winner label or place number appears before the video has shown the end result. A term (fault, requirement) is defined in the same words everywhere. A scene that only repeats earlier scenes is dropped.

- **The video has two parts, always.** Part 1 is quick and stands alone: opening, setup, task, hardware per model, speed per model, results, the score screen as its close, then one design recording per model ("The design: <model>"). Then comes the optional card (the `chapter` tool, label "Optional", saying the detail follows). Part 2 is the detail: the business process (where it is needed, a request, the process, backend and frontend parts) and then every model's walkthroughs. Order the scenes in the Studio with "Move scene up/down" before the first render; check the list against these two parts before sending a draft. A hand-made scene list that puts the detail before the results has the structure wrong, however good each scene is.

- **No picture starts black, in the opening scene as well as in the walkthroughs.** Before a recording goes onto a side of the opening scene, read its first seconds (brightness of a frame per second) and set that side's `clip_start` past any black. The frame audit reads the opening scene at seconds 3 to 8 and fails a dark side (F93); a reviewer looks at the opening scene's frames at the moment both pictures appear.

- **A drafting render uses the fast voice (Kokoro Puck, neon-radio) unless the owner asks for his own voice in it.** The owner's own voice (`owner-nano`, about 18 seconds of work per 10 seconds of speech, no effect) is the final version's voice; when he asks for it in a draft, say the cost in hours in the same message, before the render starts, and start it.
