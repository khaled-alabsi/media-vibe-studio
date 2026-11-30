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
- The presenter (`young-woman` unless the request names another face) is the reviewer, who speaks in the first person
  ("I opened the page", "I typed a name and pressed the button").
- The request folder gives three things. Learn each before you start.
  - `resources/` holds screenshots named `<branch>-<step>-pc.png` and `<branch>-<step>-phone.png`. A branch is one
    named path through the app, in the notes' own word (a task a user does, or a variant such as the normal path and
    the error path). A step is one screen or action of that branch. A step may have only one of the two sizes.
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
- No agenda scene and no list of the parts to come: the opening names the branches in one sentence, and each branch
  has its own card.

## Planner

- Plan these parts in order.
  1. The opening: the task the builder was given, at a high level and before any result: what the app had to do, for
     whom, and what it had to be built with, in two or three sentences from the request. Then which model built it (or
     which models are compared), and the verdict in one sentence, before any detail. With several models, the task is
     said once at the start and each model's part opens on that model's verdict.
  2. The verdict card: one `number` scene with the count of branches that work out of all branches (counted from the
     notes' marks, or the headline number the notes give), what it counts, and the build time or the tests passed in its
     note line.
  3. The other numbers the notes give (build time, tests passed and the like): one scene for each number the narration
     makes a point of, at most two more; a table when there are more. When several models are compared: one table scene
     with every model and its overall mark, the best and the worst said by name.
  4. The branches, one after another, in the order the notes give. Each branch has a card (its number, its name and its
     mark) and then one scene for each step that matters.
  5. The top good points and the top bad points.
  6. The score card, and one closing sentence that says the verdict again.
- A step matters when the notes say something about it. Take the first step of the branch, every step where something
  broke or impressed, and the last step. A broken step is never left out. A step the notes say nothing about is left out.
- Within a branch, the steps run in the order the notes give; without an order, in the order of the step names.
- Give each step scene the two screenshots of that step side by side: the PC one and the phone one. A step with one size
  gets that one, shown large and alone.
- In the good points and the bad points, the design and the usability come first, then speed and correctness, then
  anything else the notes give. At most three points each; the planner takes the notes' top ones in the notes' order,
  design and usability moved up front.
- Plan each step scene as three animations when its branch broke or impressed there: what I did and the PC screenshot,
  the same step on the phone, and what worked or broke. A step with nothing broken or impressive has two animations.

## Scriptwriter

- Write it as the reviewer speaking to the owner: short sentences, "you" for the viewer, "I" for the reviewer, one fact
  per sentence.
- The opening says the task first, in plain words a viewer who never read the request follows: "Each model got the
  same task: build a purchase-request app where a request goes through approvals, budgets, an order and an invoice."
  Then the verdict: "The app from <model> works, but two branches are broken." Then the branches by name, then the
  numbers. Never a long welcome before the task.
- A branch card is said in one sentence: its number, its name and its mark in the notes' word ("Branch two, checkout.
  It is broken.").
- A step scene says four things, in this order, each from the notes: what the user did, what happened, what worked and
  what broke. A step where nothing broke says what worked and stops. The sentence that points at a screenshot says where
  to look ("the red message under the form") and never what the viewer cannot see.
- The first animation of a step scene speaks while the PC screenshot is on the screen and says it is the PC. The second
  speaks while the phone screenshot is on the screen and says it is the phone. Never say "the phone" while only the PC
  screenshot is on the screen.
- Say what is different between the PC and the phone only when the notes give it ("on the phone the menu is hidden").
  When they are the same, say so in one sentence and go on.
- Good points and bad points: one point for each animation, each said as the thing and why it matters to a user, the
  bad ones as plainly as the good. Design and usability are said first.
- Say a number as it is spoken, with its unit and what it counts ("the build took forty seconds"). Say a mark as the
  notes write it.
- The score card is read as one sentence for each row, in one breath of the same shape, and the last sentence says the
  verdict again.
- Moods: serious for the verdict when it is partly or broken, happy when it works; calm for each step; serious for a
  broken step; curious for a surprise the notes mention; happy for a good point; serious for a bad point; warm for the
  closing.

## Fact critic

- Check every claim against the notes: each mark, each number, each name of a branch, a step and a model. A claim the
  notes do not give is `major`.
- Check that the marks in the opening, on each branch card, in the points and on the score card are the same mark for the
  same branch.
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
- A step scene is one `motion` scene.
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
  - Make a third animation's `pulse` on the screenshot a sentence is about (the broken one), as a `moves` entry; a
    `highlight` is not used here.
- A branch card is the `chapter` template: the label `Branch 2`, the title the branch's name (at most 32 characters),
  the subtitle its mark in the notes' word.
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
  each point under 60 characters), else a `bullets` scene for each side.
- If the notes give a score that is a number out of a scale, it may be shown as a `gauge`; marks are never turned into
  numbers.
- Use `highlight` twice in the whole video and nowhere else, each in the second animation of its scene: on the verdict
  card's number, and on the score card's last row. The program lays a clear ding on a `highlight` and at most two in a
  video, in the order they come, so these two moments carry it and no other scene may use `highlight` before them.
- A person is never needed: the presenter is the only person in the video. No icons.
- Keep the presenter's corner free in every scene, as the scene brief says.

## Scene designer

- Every scene shows one idea. In a step scene the screenshots are the whole picture: no extra text, no box, no arrow drawn
  over them.
- A screenshot is at least as large as the Director part says; nothing runs under the title, the presenter's corner or
  the photo credits at the bottom.
- The `label` under a screenshot reads `PC` or `Phone`, and the same wording in every scene.
- A branch card shows the mark in the notes' word, large enough to read from across a room.

## Voice

- The presenter speaks in the narrator's voice, calm and clear, at a lively but natural pace.
- The verdict and a good point carry a warmer mood, a bad point and a broken branch a serious one, so the viewer hears the
  difference. Only a voice that acts an animation's mood can do this: Chatterbox (the standing voice) or Pocket. Kokoro and
  Piper say every mood the same, so then the difference lives in the words alone.

## Assembly

- The music is one track under the whole video, low under the voice. The director picks `upbeat-corporate-advert`
  (light and happy, lively but not loud) for a review under about three minutes, and `corporate-guitar-piano-loop`
  (relaxed, a longer loop that repeats less often) for a longer one. Never `mysterious-documentary` or
  `slow-cinematic-piano`: a review is neither a thriller nor a funeral.
- The sound effects are the ones the program lays on its own, at most one for each animation and quiet under the voice.
  The style uses only these.
  - A soft whoosh on the first animation of every scene (a new scene arrives): the opening, the verdict card, each
    branch card, each step scene (the PC screenshot sliding in carries this one), the points and the score card.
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

- Every template this style uses is in the catalogue: `motion`, `chapter`, `number`, `table`, `compare`, `bullets`,
  `gauge`. The screenshots come from the request's `resources/` folder as `resource:<file name>`; the program draws the
  file as it is.
- The presenter's clips are made as for every video (FlashHead, on a model server of `providers.presenter.urls`).
- A video is made from the request folder: `mvs run --request <folder> --format landscape --output <video.mp4>`.

## Reviewers and final critic

- Look at one frame of every step scene: the PC screenshot is on the left, the phone screenshot on the right, neither is
  squeezed, cut off or turned round, and the text on them is readable at full size.
- Check that the screenshot on the screen is the one the narration is speaking about at that moment, and that the
  `PC` and `Phone` labels are right.
- Check that each branch card shows the mark the notes give, and that the same mark appears in the opening, the points
  and the score card.
- Listen to the video: the music is low under the voice and never covers a word, each scene starts with a whoosh, a
  screenshot sliding in has a short whoosh, and the two dings fall on the verdict and the score card.
- Check that the video opens on the verdict, that good and bad points are both there, and that it ends on the score card
  and the verdict said again.
