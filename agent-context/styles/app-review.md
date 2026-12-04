# Style: app-review

Fits: a narrated review of an app (any app, built by an AI model or by a person, for a benchmark or for itself) for a
viewer who does not want to click through it. The reviewer's screenshots show each branch of the app's use on a PC and
on a phone, and the reviewer says what worked, what broke and what the app is worth. It may compare the apps of several
models. Not for a lesson on how an app works (`software-explainer`), and not for a report on an event (`news`).

Concept: `review` (`agent-context/concepts/review.md`). Tastes: none yet (`agent-context/tastes/app-review/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The viewer is the owner of the benchmark or the app, who wants to know how the app performs without opening it. After
  the video, the viewer can say the verdict in one sentence, name what is good and what is bad, and knows which
  branches work, which work partly and which are broken.
- No presenter face: the video runs with no talking avatar (`presenter: none`), whatever the run's default. The
  narrator's voice is the reviewer, who speaks in the first person ("I opened the page", "I typed a name and pressed
  the button"). **Why:** the owner, on a draft with a talking face in the corner: "no need for the avatar".
- Never explain what a model or its maker is ("Haiku is Anthropic's small model, run as a Claude Code agent"): the
  viewer knows the models. Name the model and go on. **Why:** the owner: "everyone knows what Haiku and Claude are".
- Put detail only where the viewer cannot know it. The viewer runs AI benchmarks: say a term of the field (tool call,
  token, subagent, context length, purchase request) as it is, never with a definition ("tokens, the small pieces of
  text a model reads and writes"). The detail goes to what only the review knows: what the app did at a step, what
  worked, what broke, and the number that shows it. Before you write a sentence, ask whether this viewer would learn
  something from it; if not, cut it. **Why:** the owner, on a draft that defined tool calls and tokens: "no need to
  explain what a tool call is ... you don't know where you need to give more detail and where not".
- The request folder gives three things. Learn each before you start.
  - `resources/` holds screenshots named `<branch>-<step>-pc.png` and `<branch>-<step>-phone.png`. A branch is one
    named path through the app, in the notes' own word (a task a user does, or a variant such as the normal path and
    the error path). A step is one screen or action of that branch. A step may have only one of the two sizes.
    A step can also have a screen recording, `<branch>-<step>-pc.mp4` (and `-phone.mp4`): the reviewer's walk filmed
    with the mouse pointer, each click and each typed value visible. Where a step has a recording, the scene plays the
    recording, never its screenshot: the viewer sees what was clicked, what went in and what came out. Every step scene
    plays a recording; a screenshot never stands in a step scene. A step the request names without a recording is
    filmed before the video is built, and a step that cannot be filmed is left out of the video. **Why:** the owner: "I
    don't want screenshots for the benchmark video, I want video recording ... where you show the mouse and the click
    and the input and output"; a video built with screenshots wherever a recording was missing played 2 recordings in
    75 scenes, and the owner: "i said recording, no Screenshots".
  - The reviewer's notes give the verdict, a mark for each branch (`works`, `partly` or `broken`), the top good points,
    the top bad points, and numbers such as the build time and the tests passed. The notes may also say what the user
    did and what happened at a step.
  - A request that holds several models' apps names each model, and its notes give each model's verdict and marks.
- The same words are used from the first scene to the last: the branch's name, the three marks and the model's name,
  exactly as the notes write them. A branch the notes call `checkout` is never `payment` later.
- Every claim comes from the notes. A feature, a number, a mark or a cause that the notes do not give is never said:
  not "it is fast", not "the button is small", unless the notes say so. A screenshot proves what the notes say about it;
  it is never a reason to say more.
- The sentences about good and bad are plain and equal in weight. A broken branch is said as broken, a good point as
  good, with no softening ("a little rough") and no praise to balance a fault.
- The video is wide (1920 x 1080), made with `--format landscape`, since the owner's standing choice is the tall
  frame and a PC screenshot is a wide picture. In a wide frame a PC screenshot fills about 1100 pixels of width and its
  text can be read; in a tall frame it can be only about 960 pixels wide and 600 tall, a third of the picture, and
  its text is half the size. A request that asks for a tall video gets one, with the PC screenshot above the phone
  screenshot, each as large as it fits.
- The length follows the notes: about 15 to 25 seconds for a step. A review of one app is about 3 to 6 minutes; a video
  that holds several models' apps has no length limit, each model's part as long as its notes need. This is a guide,
  never checked.
- A benchmark's video holds every model reviewed so far, one part per model in the request's order, and is made again
  when a model is added. Every model's part has the same shape, so a part added later looks like the ones before it.
- A local model's part opens with one scene of its speed on the machine it ran on, before its results: prompt
  processing (how fast it reads) and token generation (how fast it writes), both in tokens a second, taken from the
  speed benchmark the request names (the benchmark repository's machine models file), never measured for the video.
  A cloud model has no such scene. **Why:** the owner: "the token speed generation for the local model and the prompt
  pre-processing in one scene before you show the model result ... we already have a benchmark for the model".
- A model whose app got follow-up rounds (up to 2 messages listing the faults a review found, each answered by the
  model in its own session) shows, after its build, one short block per round: each fault sent and whether that
  round handled it well, poorly, partly or not at all, with the recording of the fixed or still-broken step as proof.
  The point the viewer takes away is how many rounds this model needed to reach a working app, or that it never did.
  A model that needed no round says so in one sentence. Only what changed is shown: a step that was right before the
  round and is still right is not shown again. **Why:** the owner: "when you want to show the change between first
  follow-up fix prompt or the second or the third, you only show the result if it has been handled correctly or
  poorly or partly or not ... the idea is to see how much we should iterate on some model to reach what we want ...
  only show the important information".
- The video's title and its first scene's title say what is benchmarked, by the models' names and the task, in at most 48
  characters (a scene header's limit): "Model benchmark: Haiku builds a purchase app". Never a title about the method ("Fourteen branches, two
  screen sizes"). No decorative background (coloured circles, stock photos) that has nothing to do with the models or
  the benchmark: the dark plain frame, the diagram, the results and the screenshots are the whole look. **Why:** the
  owner, on a title card "Fourteen branches, two screen sizes" over coloured circles: "it says nothing about we are
  benchmarking models ... the background has nothing to do with models or AI or the benchmarking".
- Every scene shows a screenshot, a diagram or a benchmark result (a number, a table of results). A scene of words
  alone (a title card, a chapter card, a list of points with no result in it) is never planned: what it would say goes
  into the title and the first sentence of the next scene that shows something. No agenda scene and no list of the parts
  to come. **Why:** the owner: "I don't want any slide with only text if it doesn't have a diagram or some benchmark
  result: that means this scene is not needed".

## Planner

- Plan these parts in order.
  A benchmark of several models has this order instead, and items 1 to 6 below then make each model's results:
  - A. The opening: one scene naming every model benchmarked, by name (a table or list of the models, never a title
    card).
  - B. The task: the project prompt (what the app does, the back end's process and its branches, what the front end
    lets the user do, the stack the prompt fixes) over its flowchart, and the follow-up rounds every model gets.
  - C. The hardware the local models ran on: the machine and its cards, one scene with the machine's facts.
  - D. Each model in the request's order: how it is configured (the model file, the context length, the cards), its
    speed from the speed benchmark (a local model only), then its results by items 2 to 6 and its rounds. A model
    whose build has no result yet gets one placeholder scene saying its build is still to come, and the video goes on
    to the next model.
  - E. The summary: one table of every model with a result (its mark, time and rounds needed), the best and the worst
    named.
  **Why:** the owner: "we start with a quick introduction, we say we benchmark the following models, we list their
  names, then we introduce our project prompt ... stack ... the feedback, then our hardware, then the first model, how
  we configure it and our benchmark for the speed, then a result if it's there, if not a placeholder, and we continue
  with the rest; in the summary we compare all models together".
  1. The opening: one scene, one sentence that names what is benchmarked and on what ("We benchmark Claude Haiku and
     HotRod Q2 on one task: build a purchase-request app."), shown over the task's flow (a `flowchart` of the app's
     process), never over a title card of words. No title card, no welcome, no "by the end you know". With several
     models, the task is said once there, and each model's part opens on its verdict. The hardware and configuration
     are said only for a model that ran on the reviewer's own machines (the machine and its card, the model file, the
     context length), in one sentence; a hosted model gets none, and a machine that only ran the agent's tools is never
     named. **Why:** the owner, on a draft that opened with a title card, a welcome and the hardware of a Mac that only
     ran the tools: "you just start with: we are going to benchmark the model X, Y, Z ... Mac hardware is not part of
     any experience".
  2. The verdict card: one `number` scene with the count of branches that work out of all branches (counted from the
     notes' marks, or the headline number the notes give), what it counts, and the build time or the tests passed in its
     note line.
  3. The other numbers the notes give (build time, tests passed and the like): one scene for each number the narration
     makes a point of, at most two more; a table when there are more. When several models are compared: one table scene
     with every model and its overall mark, the best and the worst said by name.
  4. The branches, one after another, in the order the notes give: one scene for each step that matters, and no branch
     card. The branch's first step scene carries its number, name and mark in its title ("Branch 2: checkout, broken").
  5. The top good points and the top bad points.
  6. The score card, and one closing sentence that says the verdict again.
- Before you keep a scene, name what it shows that is not words: a screenshot, a diagram or a result. A scene with
  nothing is cut, and its sentence joins the next scene. Write each scene's goal at the level of detail this viewer
  needs ("For every worker" says where detail goes): the app's behaviour and the results in full, the field's terms
  and the models never explained.
- Show only the steps where a model failed or did very well. A normal step, one that works as anyone would expect, is
  left out, and a branch with nothing special gets no step scene: its mark is in the results and the score card. A
  broken step is never left out. **Why:** the owner: "only show the point where a model failed or did a very good job;
  the normal things are not interesting to show".
- Within a branch, the steps run in the order the notes give; without an order, in the order of the step names.
- A step is shown as the PC screenshot alone, full screen, then the phone screenshot alone when the phone adds something
  (a fault or a strength only the phone shows): two scenes, or one when the phone adds nothing. Never the two side by
  side: a PC screenshot beside a phone is too small to read. **Why:** the owner: "when you show the PC screenshot, show
  it full screen ... it is important to see all details".
- In the good points and the bad points, the design and the usability come first, then speed and correctness, then
  anything else the notes give. At most three points each; the planner takes the notes' top ones in the notes' order,
  design and usability moved up front.
- Plan a PC step scene as two animations: what I did, and what failed or impressed, the second pulsing the screenshot.

## Scriptwriter

- Write it as the reviewer speaking to the owner: short sentences, "you" for the viewer, "I" for the reviewer, one fact
  per sentence.
- The opening names the models, then defines the task in this order, one sentence each: what is built (an
  application with a front end and a back end); what the back end does (a process with branches, and what the process
  does; when the prompt fixes the technology stack, name it here: "a Python back end with FastAPI and SQLite, a React
  front end in TypeScript"): "a request is approved by the team lead, finance or the director by its amount, then ordered, delivered,
  invoiced and paid"); what the UI lets the user do ("a board of every request, a five-step form, my tasks, budgets
  and settings"). Then the first model's verdict. **Why:** the owner: "you start with defining the task: the task is
  build an application, contains front end, back end; the back end has a process with different branches; the process
  can do X; the UI should enable the user to do Y". Never a welcome,
  a title, "by the end you know" or a sentence about what a model or its maker is.
- A branch is announced in the first words of its first step scene: its number, its name and its mark in the notes'
  word ("Branch two, checkout: broken. On the PC, ...").
- A step scene says four things, in this order, each from the notes: what the user did, what happened, what worked and
  what broke. A step where nothing broke says what worked and stops. The sentence that points at a screenshot says where
  to look ("the red message under the form") and never what the viewer cannot see.
- A PC scene says "on the PC" and a phone scene "on the phone". Never say "the phone" while the PC screenshot is on the
  screen.
- Say what is different between the PC and the phone only when the notes give it ("on the phone the menu is hidden").
  When they are the same, say so in one sentence and go on.
- Good points and bad points: one point for each animation, each said as the thing and why it matters to a user, the
  bad ones as plainly as the good. Design and usability are said first.
- Say a number as it is spoken, with its unit and what it counts ("the build took forty seconds"). Say a mark as the
  notes write it.
- The score card is read as one sentence for each row, in one breath of the same shape, and the last sentence says the
  verdict again.
- Moods follow what is said: happy (confident) for every sentence about something good, a good result, a branch that
  works or a strength; serious (disappointed) for every sentence about something wrong, a fault, a broken or partly
  branch or a weak result; calm only for a neutral fact (the task, the hardware). **Why:** the owner: "when you say
  something good, use a confident voice, the happy voice; when something is wrong, use a disappointed voice".

## Fact critic

- Check every claim against the notes: each mark, each number, each name of a branch, a step and a model. A claim the
  notes do not give is `major`.
- Check that the marks said at each branch's first step, in the points and on the score card are the same mark for the
  same branch.
- Check the level of detail ("For every worker" says where it goes): a sentence that defines a term of the field (tool
  call, token, subagent), explains what a model or its maker is, welcomes the viewer or says what the video will show is
  `other` and `minor`, its fix "cut it". A step that says less than the notes give about what the app did is `minor`.
- Check that every branch the notes list is in the video, in the notes' order, and that every broken branch has a step
  scene that shows where it broke.
- Check that the good points and the bad points both exist, that each says only what the notes say, and that design and
  usability come first. A video with only good points or only bad points is `missing_step` and `major`.
- Check that the bad points are as plain as the good: a bad point softened ("slightly", "a little") or a fault said as a
  good point is `other` and `major`.
- Check that the numbers on the score card (for example how many branches work) are counted from the marks in the notes.
- Check that a sentence about the phone is spoken in an animation that shows the phone, and one about the PC in an
  animation that shows the PC.

## Director and casting

- The look is `dark` unless the request names another: a dark frame makes light app pages stand out. Music: see the
  Assembly part.
- The reviewer's screenshots are drawn only by the `motion` template: an object's `src` is `resource:<file name>`, with
  the exact file name (`resource:checkout-2-pc.png`). Never use `picture` (it finds a stock photo and cannot show a file
  of the request) and never `app_screen` (it draws an app the reviewer never saw), and never name a file the request does
  not list.
- A step with a recording, `resource:<branch>-<step>-pc.mp4` or `-phone.mp4`, is drawn by the same `motion` object as a
  screenshot: the recording is that object's `src`, in the place, the size and the `move` a screenshot of the step would
  have, and the step's screenshot is not named at all. The program plays the recording inside the object's box from its
  start, without sound, for the scene's time; when the recording is shorter than the scene it shows its last picture
  until the scene ends. The request lists each recording's width, height and length in seconds: give the box the
  recording's own shape (width and height in the same proportion), and when the recording is longer than the scene, set
  the object's `clip_start` to the second where the part the narration talks about begins.
- A step scene is one `motion` scene with one screenshot. A PC screenshot fills the frame below the title: about 1700
  pixels wide (or as tall as y 150 to 960 lets it), centred, in its own shape. A phone screenshot stands alone in the
  middle, as tall as the frame lets it. The side-by-side sizes below hold only for a request that asks for them.
  - `look: "clean"`, so the screenshot is drawn as it is, with no outline and no faded colours, and no `sceneries`.
  - Every screenshot object has `faces: "none"`, so it is never turned round, and a `label` of `PC` or `Phone`.
  - Give each object the box of the screenshot's own shape so nothing is squeezed: a PC screenshot wide (about 16 to
    10), a phone screenshot narrow and tall (about 9 to 19). In the wide frame the PC screenshot is about 1100 pixels wide
    on the left (its centre near x 700, y 560) and the phone screenshot about 320 pixels wide and 690 tall on the right
    (its centre near x 1500, y 560). A step with one size puts it in the middle, as large as the frame lets it.
  - The PC screenshot is on the left and the phone screenshot on the right in every step scene of the video.
  - Each screenshot comes in with a `move` from outside the frame (the PC from the left, the phone from the right) to its
    place, in the animation that speaks about it. This is the only way a screenshot gets its own sound (see Assembly), and
    a moving picture never passes over the title or a label, which a slide from the edge does not.
  - A full-screen screenshot or recording gets no `pulse`: a pulse grows the picture by about a sixth, so a box sized
    for it shrinks the PC screenshot to about 1200 pixels, and one sized full screen crosses the title. The sentence
    about the broken part is carried by the narration and the scene's title; a `highlight` is not used here either.
    **Why:** a video whose screenshots were all shrunk to leave room for a pulse showed every PC screenshot at two
    thirds of the screen, against the owner's "PC screenshot full screen".
- There is no `chapter`, `title` or `bullets` scene: each scene shows a screenshot, a diagram or a result.
- The verdict card and any other number are the `number` template (the number as said, at most 12 characters, what it
  counts, and a note line); several numbers are a `table`. The verdict card shows its number in the first animation and
  its label in the second, with the `highlight` of the number.
- Several models, or the score card: a `table` of at most five rows. The score card's last row is `Verdict` with the
  notes' verdict in at most 24 characters, or with several models the best model's row, and the closing animation
  `highlight`s it. A broken row is `flag`ged and nothing else is coloured
  for a mark. With one app the rows are the branches and the columns `Branch` and `Mark`. With several models the rows
  are the models and the columns `Model`, `Works`, `Partly` and `Broken`, each cell the count of branches with that mark. A
  table with more than five rows is split over two scenes. A tall video has two columns.
- The good points and the bad points are one `compare` scene when each has up to three points (titles `Good` and `Bad`,
  each point under 60 characters), else two `compare` scenes.
- If the notes give a score that is a number out of a scale, it may be shown as a `gauge`; marks are never turned into
  numbers.
- Use `highlight` twice in the whole video and nowhere else, each in the second animation of its scene: on the verdict
  card's number, and on the score card's last row. The program lays a clear ding on a `highlight` and at most two in a
  video, in the order they come, so these two moments carry it and no other scene may use `highlight` before them.
- No person and no icons: the screenshots are the only pictures.

## Scene designer

- Every scene shows one idea. In a step scene the screenshots are the whole picture: no extra text, no box, no arrow drawn
  over them.
- A screenshot is at least as large as the Director part says; nothing runs under the title or
  the photo credits at the bottom.
- The `label` under a screenshot reads `PC` or `Phone`, and the same wording in every scene.
- A step's recording goes where its screenshot would have gone, as the same kind of object (`src: "resource:<file>.mp4"`),
  with the same size rules, the same `faces: "none"`, the same `label` (`PC` or `Phone`), the same `move` in, and no
  `pulse`. Its box has the recording's own shape. A recording that is longer than the scene gets a `clip_start`; the
  scene's animations are timed from the narration, so the recording runs from `clip_start` while the voice speaks.
- A branch's first step scene has the title "Branch N: <name>, <mark>", so the mark is read without a card.

## Voice

- The narrator is a man: Chatterbox copying Kokoro's British man `bm_george`, never the program's default woman
  `bf_emma`. Start every run of this style with `--profile harness-own-machines-male` (or a profile that sets
  `narration.voices.en` to `bm_george`), never with a `PB_NARRATION__VOICES__EN` variable: the settings files win
  over that variable, and the run speaks in `bf_emma` without a word. Within a minute of the voice phase's start,
  measure the first recorded sentence's pitch: a man's voice is about 130 Hz, `bf_emma` about 170 Hz. **Why:** the
  owner asked for a male voice by voice message; the speech model wrote "main voice", it was read as the program's
  default, and four videos went out in a woman's voice; the fifth run set the voice by a variable the program ignored.
- The voice is Chatterbox, which acts each animation's mood; never Kokoro or Piper for this style, which say every
  mood the same. When this Mac's memory cannot hold it beside other work, the voice phase waits for memory or runs on
  another machine, never with a flat voice. **Why:** a draft read in the flat Kokoro voice was refused.
- The narrator speaks clear, at a lively but natural pace.
- The verdict and a good point carry a warmer mood, a bad point and a broken branch a serious one, so the viewer hears the
  difference. Only a voice that acts an animation's mood can do this: Chatterbox (the standing voice) or Pocket. Kokoro and
  Piper say every mood the same, so then the difference lives in the words alone.

## Assembly

- The music is one classical track under the whole video, barely heard: the director picks
  `classical-satie-gymnopedie` (solo piano, stored 12 dB below the library's other tracks). Never a corporate, upbeat,
  lo-fi or synth track. **Why:** the owner, on a draft with `corporate-guitar-piano-loop`: "the background music, I
  don't like it, it is annoying; just use something classical and make the sound very low, hard to hear".
- The sound effects are the ones the program lays on its own, at most one for each animation and quiet under the voice.
  The style uses only these.
  - A soft whoosh on the first animation of every scene (a new scene arrives): the opening, the verdict card, each
    step scene (the PC screenshot sliding in carries this one), the points and the score card.
  - A short whoosh when a picture `move`s in a later animation: the phone screenshot sliding in makes this sound, so
    every step scene has two sounds of its own.
  - A clear ding on a `highlight` in a later animation of a scene, at most two in the video: the verdict card and the
    score card. A `highlight` in a scene's first animation gets the arrival whoosh and no ding.
- A broken branch or a good point has no sound of its own. The program has no failure sound and no success chime to lay
  from a plan (the library holds `error-buzz` and `confirm-chime`, but nothing in a plan can ask for them), so a broken
  branch is carried by the words, the serious mood, the `flag`ged row and the pulse of its screenshot. Never write a
  request for a sound the program cannot lay.
- No captions: they would sit on the screenshots.

## Tools

- Every template this style uses is in the catalogue: `motion`, `flowchart`, `number`, `table`, `compare`, `gauge`. The screenshots and screen recordings come from the request's `resources/` folder as `resource:<file name>`; the program draws
  a screenshot as it is and plays a recording inside its box.
- A video is made from the request folder: `mvs run --request <folder> --format landscape --output <video.mp4>`.

## Reviewers and final critic

- Look at one frame of every step scene: the PC screenshot is on the left, the phone screenshot on the right, neither is
  squeezed, cut off or turned round, and the text on them is readable at full size.
- Check that the screenshot on the screen is the one the narration is speaking about at that moment, and that the
  `PC` and `Phone` labels are right.
- Check that each branch's first step scene shows the mark the notes give in its title, and that the same mark appears
  in the points and the score card.
- A scene that shows words alone (no screenshot, no diagram, no result) is `other` and `major`: its fix is to cut it.
  A sentence that explains a term of the field or what a model is, or a welcome, is `other` and `minor`.
- Listen to the video: the music is low under the voice and never covers a word, each scene starts with a whoosh, a
  screenshot sliding in has a short whoosh, and the two dings fall on the verdict and the score card.
- Check that the video opens on the verdict, that good and bad points are both there, and that it ends on the score card
  and the verdict said again.
