# Style: large-language-model

Fits: a narrated benchmark of language models, for a viewer who wants to know which model is best at a task without
running the benchmark. Every model was given the same task (build an app), the reviewer tried each model's app on a PC
and on a phone, and the video compares the models, ranks them and shows the evidence for each one. Not for a review of
one app on its own (`app-review`), and not for a lesson on how an app works (`software-explainer`).

Concept: `benchmarking` (`agent-context/concepts/benchmarking.md`). Tastes: none yet
(`agent-context/tastes/large-language-model/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The viewer is the owner of the benchmark, who wants to know which model did best and why, without opening any app.
  After the video, the viewer can name the winner and the loser, say each model's verdict in one sentence, and knows
  for each model which branches work, which work partly and which are broken.
- The reviewer speaks in the first person ("I gave every model the same task", "I opened the page and pressed the
  button"), with no face on the screen: no scene has an avatar.
- A model's app is shown only by its screen recording (`.mp4`): the walk filmed with the mouse, each click and each
  typed value. Never a screenshot, a still frame taken from a recording, or a picture drawn of the app. A step that has
  no recording is said in words on a table (`results_table`: branch, mark, where it failed), never shown.
- In every recording the part that is very good or very bad is pointed at while the narration says it: circled like
  with a laser pen, red for a fault and the accent colour for a strength, on the exact place on the screen (a button,
  a message, a total). A circle the recording already carries (the reviewer circled it with the mouse while filming)
  counts; without one, the scene draws it. A recording is never shown with its point left for the viewer to find.
- The request folder gives four things. Learn each before you start.
  - The task every model was given: what the app had to do, for whom, and what it had to be built with.
  - The models, in the request's order, each by its publisher and full name as the notes write it
    (`Qwen3.6-35B-A3B`, never "the Qwen one" or "model two").
  - `resources/` holds every model's screenshots in one folder, with no subfolders (the program reads none), named
    `<model>-<branch>-<step>-pc.png` and `<model>-<branch>-<step>-phone.png`, the model's name in lower case as the
    notes write it. A branch is one named path through the app, in the notes' own word (a task a user does, or a variant
    such as the normal path and the error path). A step is one screen or action of that branch. A step may have only
    one of the two sizes.
  - The reviewer's notes give, for each model: the verdict, a mark for each branch (`works`, `partly` or `broken`), the
    top good points, the top bad points, and numbers such as the build time, the tests passed or the tokens used. The
    notes may give a ranking; without one, the models are ranked by the count of branches that work, then by the count
    that work partly.
- Every model is checked on the same branches, named the same way: the branch list comes from the task, not from one
  model's app. A branch a model did not build at all is `broken` for that model, as the notes say.
- The same words are used from the first scene to the last: the model's name, the branch's name and the three marks,
  exactly as the notes write them. A branch the notes call `checkout` is never `payment` later.
- Every claim comes from the notes. A feature, a number, a mark, a rank or a cause that the notes do not give is never
  said: not "it is fast", not "the smartest model", unless the notes say so. A screenshot proves what the notes say about
  it; it is never a reason to say more.
- The sentences about good and bad are plain and equal in weight for every model. A broken branch is said as broken, a
  good point as good, with no softening ("a little rough"), no praise to balance a fault, and no kinder words for the
  winner.
- The video is wide (1920 x 1080), made with `--format landscape`, since a PC screenshot is a wide picture: in a wide
  frame it fills about 1100 pixels of width and its text can be read. A request that asks for a tall video gets one,
  with the PC screenshot above the phone screenshot, each as large as it fits.
- The video holds every model benchmarked so far, one part per model in the ranking's order (the winner first), and is
  made again when a model is added. Every model's part has the same shape, so a part added later looks like the ones
  before it.
- The length follows the notes: about 15 to 25 seconds for a step, and each model's part as long as its notes need. A
  benchmark video has no length limit. This is a guide, never checked.
- No agenda scene and no list of the parts to come: the opening names the models in one sentence, and each model has its
  own card.

## Planner

- Plan these parts in order.
  1. The opening: the task every model was given, at a high level and before any result, in two or three sentences
     from the request: what the app had to do, for whom, and what it had to be built with. Then the models by name, and
     the winner and the loser in one sentence each.
  2. The ranking table: one `table` scene with every model and its count of branches per mark, the winner's row first.
  3. The other numbers the notes give for every model (build time, tests passed, tokens used and the like): one `table`
     scene per number the narration makes a point of, at most two, each with every model as a row.
  4. One part per model, in the ranking's order. Each part opens with a model card (its rank, its name and its verdict),
     then its verdict number, then its branches, then its good and bad points.
     - The verdict number: one `number` scene with the count of branches that work out of all branches, and the build
       time or the tests passed in its note line.
     - The branches, in the task's order. Each branch has a card (its number, its name and its mark) and then one scene
       for each step that matters.
     - The model's top good points and top bad points.
  5. The closing: the ranking table again as the score card, and one sentence that names the winner again.
- A step matters when the notes say something about it for that model. Take the first step of the branch, every step
  where something broke or impressed, and the last step. A broken step is never left out. A step the notes say nothing
  about is left out.
- A branch whose mark and steps are the same as the model before it may be one scene that says so; a broken branch
  always gets its own step scene.
- Give each step scene the two screenshots of that step side by side: the PC one and the phone one. A step with one size
  gets that one, shown large and alone.
- In the good points and the bad points, the design and the usability come first, then speed and correctness, then
  anything else the notes give. At most three points each.
- Plan each step scene as three animations when its branch broke or impressed there: what I did and the PC screenshot,
  the same step on the phone, and what worked or broke. A step with nothing broken or impressive has two animations.

## Scriptwriter

- Write it as the reviewer speaking to the owner: short sentences, "you" for the viewer, "I" for the reviewer, one fact
  per sentence.
- The opening says the task first, in plain words a viewer who never read the request follows: "I gave every model the
  same task: build a purchase-request app where a request goes through approvals, budgets, an order and an invoice."
  Then the models, then the result: "Four models took part. <model> did best. <model> did worst." Never a long welcome
  before the task.
- A model card is said in one sentence: its rank, its name and its verdict ("In second place, <model>. Its app works,
  but checkout is broken.").
- A branch card is said in one sentence: its number, its name and its mark in the notes' word ("Branch two, checkout.
  It is broken.").
- A step scene says four things, in this order, each from the notes: what the user did, what happened, what worked and
  what broke. A step where nothing broke says what worked and stops. The sentence that points at a screenshot says where
  to look ("the red message under the form") and never what the viewer cannot see.
- The first animation of a step scene speaks while the PC screenshot is on the screen and says it is the PC. The second
  speaks while the phone screenshot is on the screen and says it is the phone. Never say "the phone" while only the PC
  screenshot is on the screen.
- Compare a model with another only where the notes give the difference ("unlike <model>, its checkout works"). Never
  a comparison the notes do not make.
- Good points and bad points: one point for each animation, each said as the thing and why it matters to a user, the
  bad ones as plainly as the good. Design and usability are said first.
- Say a number as it is spoken, with its unit and what it counts ("the build took forty seconds"). Say a mark as the
  notes write it, and a model's name the same way every time.
- The score card is read as one sentence for each model, in one breath of the same shape, and the last sentence names
  the winner again.
- Moods: calm for the task; happy for the winner; serious for the loser; serious for a model's verdict when it is partly
  or broken, happy when it works; calm for each step; serious for a broken step; curious for a surprise the notes
  mention; happy for a good point; serious for a bad point; warm for the closing.

## Fact critic

- Check every claim against the notes: each mark, each number, each rank, each name of a model, a branch and a step. A
  claim the notes do not give is `major`.
- Check that the ranking follows the notes, or without a ranking in the notes, the count of branches that work, then the
  count that work partly; and that the models' parts come in that order.
- Check that the marks in the opening, the ranking table, each model card, each branch card, the points and the score
  card are the same mark for the same model and branch.
- Check that every model has the same branches in the same order, every branch the task names is in each model's part,
  and every broken branch has a step scene that shows where it broke.
- Check that each model has both good points and bad points, each saying only what the notes say, design and usability
  first. A model with only good points or only bad points is `missing_step` and `major`.
- Check that the bad points are as plain as the good, and as plain for the winner as for the loser: a bad point softened
  ("slightly", "a little") or a fault said as a good point is `other` and `major`.
- Check that a comparison between two models is one the notes make.
- Check that a sentence about the phone is spoken in an animation that shows the phone, and one about the PC in an
  animation that shows the PC.

## Director and casting

- The look is `dark` unless the request names another: a dark frame makes light app pages stand out. Music: see the
  Assembly part.
- The reviewer's screenshots are drawn only by the `motion` template: an object's `src` is `resource:<file name>`, with
  the exact file name (`resource:qwen3.6-35b-a3b-checkout-2-pc.png`). Never use `picture` (it finds
  a stock photo and cannot show a file of the request) and never `app_screen` (it draws an app the reviewer never saw),
  and never name a file the request does not list.
- A step scene is one `motion` scene.
  - `look: "clean"`, so the screenshot is drawn as it is, with no outline and no faded colours, and no `sceneries`.
  - Every screenshot object has `faces: "none"`, so it is never turned round, and a `label` of `PC` or `Phone`.
  - Give each object the box of the screenshot's own shape so nothing is squeezed: a PC screenshot wide (about 16 to
    10), a phone screenshot narrow and tall (about 9 to 19). In the wide frame the PC screenshot is about 1100 pixels wide
    on the left (its centre near x 700, y 560) and the phone screenshot about 320 pixels wide and 690 tall on the right
    (its centre near x 1500, y 560). A step with one size puts it in the middle, as large as the frame lets it.
  - The PC screenshot is on the left and the phone screenshot on the right in every step scene of the video.
  - Each screenshot comes in with a `move` from outside the frame (the PC from the left, the phone from the right) to its
    place, in the animation that speaks about it.
  - Make a third animation's `pulse` on the screenshot a sentence is about (the broken one), as a `moves` entry; a
    `highlight` is not used here.
- A model card is the `chapter` template: the label its rank (`Rank 2`), the title the model's name (at most 32
  characters), the subtitle its verdict in at most 40 characters.
- A branch card is the `chapter` template: the label `Branch 2`, the title the branch's name (at most 32 characters),
  the subtitle its mark in the notes' word.
- A model's verdict number is the `number` template (the number as said, at most 12 characters, what it counts, and a
  note line).
- The ranking table and the score card are a `table`: the rows are the models in rank order, the columns `Model`,
  `Works`, `Partly` and `Broken`, each cell the count of branches with that mark. A table of another number has the
  columns `Model` and that number's name. A table with more than five rows is split over two scenes, the ranking kept
  across them. A tall video has two columns: `Model` and `Works`. The winner's row is the only one coloured; a model
  with a broken branch is `flag`ged.
- The good points and the bad points of one model are one `compare` scene when each has up to three points (titles
  `Good` and `Bad`, each point under 60 characters), else a `bullets` scene for each side.
- If the notes give a score that is a number out of a scale, it may be shown as a `gauge`; marks are never turned into
  numbers.
- Use `highlight` twice in the whole video and nowhere else, each in the second animation of its scene: on the winner's
  row of the first ranking table, and on the winner's row of the score card. The program lays a clear ding on a
  `highlight` and at most two in a video, in the order they come.
- A person is never needed: the presenter is the only person in the video. No icons, and no logo of a model's maker.
- Keep the presenter's corner free in every scene, as the scene brief says.

## Scene designer

- Every scene shows one idea. In a step scene the screenshots are the whole picture: no extra text, no box, no arrow drawn
  over them.
- A screenshot is at least as large as the Director part says; nothing runs under the title, the presenter's corner or
  the photo credits at the bottom.
- The `label` under a screenshot reads `PC` or `Phone`, and the same wording in every scene.
- Every step scene's title names the model it belongs to, so a viewer who joins mid-video knows whose app is on the
  screen.
- A model card and a branch card show the verdict and the mark in the notes' words, large enough to read from across a
  room.

## Voice

- The presenter speaks in the narrator's voice, calm and clear, at a lively but natural pace.
- The winner and a good point carry a warmer mood, the loser, a bad point and a broken branch a serious one, so the
  viewer hears the difference. Only a voice that acts an animation's mood can do this: Chatterbox (the standing voice)
  or Pocket. Kokoro and Piper say every mood the same, so then the difference lives in the words alone.
- Every model's name is said the same way each time. A name whose letters and numbers can be read in two ways
  ("Qwen3.6-35B-A3B") is said as the notes or the request spell it out; without that, as its letters and numbers in
  order ("Qwen three point six, thirty-five B").

## Assembly

- The music is one track under the whole video, low under the voice: `corporate-guitar-piano-loop` (relaxed, a longer
  loop that repeats less often), since a benchmark video runs long; `upbeat-corporate-advert` only for one under about
  three minutes. Never `mysterious-documentary` or `slow-cinematic-piano`.
- The sound effects are the ones the program lays on its own, at most one for each animation and quiet under the voice.
  The style uses only these.
  - A soft whoosh on the first animation of every scene (a new scene arrives): the opening, each table, each model
    card, each branch card, each step scene (the PC screenshot sliding in carries this one), the points and the score
    card.
  - A short whoosh when a picture `move`s in a later animation: the phone screenshot sliding in makes this sound, so
    every step scene has two sounds of its own.
  - A clear ding on a `highlight` in a later animation of a scene, at most two in the video: the first ranking table and
    the score card.
- A broken branch or a good point has no sound of its own: the program has no failure sound and no success chime to lay
  from a plan. A broken branch is carried by the words, the serious mood, the `flag`ged row and the pulse of its
  screenshot. Never write a request for a sound the program cannot lay.
- No captions: they would sit on the screenshots.

## Tools

- Every template this style uses is in the catalogue: `motion`, `chapter`, `number`, `table`, `compare`, `bullets`,
  `gauge`. The screenshots come from the request's `resources/` folder as `resource:<file name>`; the program draws the
  file as it is.
- The presenter's clips are made as for every video (FlashHead, on a model server of `providers.presenter.urls`).
- A video is made from the request folder: `mvs run --request <folder> --format landscape --output <video.mp4>`.

## Reviewers and final critic

- Look at one frame of every step scene: the PC screenshot is on the left, the phone screenshot on the right, neither is
  squeezed, cut off or turned round, the text on them is readable at full size, and the title names the right model.
- Check that the screenshot on the screen belongs to the model the narration is speaking about at that moment, that it
  is the step being spoken about, and that the `PC` and `Phone` labels are right.
- Check that every model's part has the same shape, in the ranking's order, and that each model card shows the rank and
  verdict the notes give.
- Check that each branch card shows the mark the notes give for that model, and that the same mark appears in the
  ranking table, the points and the score card.
- Listen to the video: the music is low under the voice and never covers a word, each scene starts with a whoosh, a
  screenshot sliding in has a short whoosh, the two dings fall on the winner's rows, and every model's name is said
  the same way each time.
- Check that the video opens on the task and the ranking, that every model has good and bad points, and that it ends on
  the score card and the winner named again.
