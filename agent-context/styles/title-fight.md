# Style: title-fight

Fits: a narrated benchmark of two language models told as a title fight, for a viewer who wants to see which of the two
did better on each test and why, without running the benchmark. An announcer calls both models into the ring, each test is
a round with a bell, each round ends on a clear result for each model, and the video ends on a winner screen. Not for a
benchmark of three or more models (`large-language-model`), not for a benchmark of games a model built (`game-build`),
and not for a review of one thing on its own (`app-review`).

Playbook: `benchmarking` (`agent-context/playbooks/benchmarking.md`). Types: none yet.

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given.

## For every worker

- The viewer is the owner of the benchmark. After the video, the viewer can name the two models, say what each of the
  tests asked, say which model won each round and why, and name the winner of the fight.
- Exactly two contenders. Each test of the benchmark is one round, in the order the benchmark ran them; "round" is the
  word for a test from the first scene to the last, and "the fight" is the whole benchmark.
- The design and the sound are the fight: the ring bell opens each round, a cymbal crash sounds a round won and a slam a
  round lost, the two models stand in two corners of two colours. The words are never a joke: no pun, no wordplay, no
  funny remark, no comic exaggeration, in a spoken line, a title, a badge or a label. The announcer's opening is loud and
  grand, and still says only true things. **Why:** the owner, on a game benchmark: "do not try to make jokes ... I meant
  only the design should be fun." The same tone rule holds for this style.
- The tone follows the result, in the words' framing, the picture and the sound alike, as in `game-build`: a good result
  is met with surprise and joy, a bad result with an unsure, reluctant acceptance. The facts stay the facts.
- Each contender is shown by its own recording of the test, playing full screen, as the playbook says. Never a drawing of
  its work.
- Every claim, number and unit comes from the benchmark's notes: the marks, the counts, the times, the recordings. A
  result, a number or a cause the notes do not give is never said, and nothing "unknown" is said. A number says what it
  counts: "13 of 14 requirements work".
- The contenders are called by the publisher's full name as the notes write it, from the first scene to the last.

## Planner

- Find the benchmark's goal and its tests before you plan, in the notes and the request: the question the fight answers
  ("Who builds the better app, and how many tokens a second?") and the list of tests. Every round answers a piece of the
  question; the closing answers all of it.
- Plan these parts in order.
  0. The opening: one scene spoken by an announcer, its `announcer` set to the style `arena-model-showdown` (the studio's
     Announcer style menu, or the page tool `set_announcer`). Seven lines in this order, each with its kind of line:
     a hushed start (`hush`), a line that builds (`rising`), the question of the fight (`louder`), the call of the first
     corner (`corner`), the first model's name (`name`), the call of the other corner (`corner`), the second model's name
     (`name`). The scene's tool is `kinetic_text` (the studio's ready-made scene "Opening: arena announcer"): its phrases
     show the question and the two names, one at each line. The names are written in the words; a name the voice says
     wrongly gets a spelling in the line's own box ("Qwhen" for "Qwen"), and the program checks each name against what a
     speech reader hears and speaks it again with another seed when it was not heard.
  1. The ring, one short scene (`face_off`, at most 8 seconds): both models in their corners with their names and where
     they run, the banner "Title fight", and the stake, the task both were given, in one line. Said in one or two
     sentences.
  2. One part per round, in the order the benchmark ran them, each of the same shape:
     - The round card: `face_off` with the banner "Round N of M" and, as its stake, what this round asked. One or two
       sentences say what the test is.
     - The first model's work: its recording of the test, full screen (`screen_recording`), pointing at the good part and
       the bad part while the words say it.
     - The second model's work: the same, in the same order every round.
     - The result of the round: a `versus` scene of two cards, each side with its result badge (`result_kind` `good` or
       `bad`, with the count in its words) and the winner of the round lit (`highlight`). A round both models passed or
       both failed is said as it is and lights no one.
  3. The scorecard, one scene after the last round: `duel_rows`, one row for each round, each model's tile or number.
  4. The winner screen: a `score_screen` with the two models as columns, up to five rows of the numbers the notes give
     and, as its banner, one line that names the winner of the fight and the margin ("Claude Haiku wins 4 rounds to 1"),
     then a short goodbye.
- One animation for each sentence that names a part of the picture.
- A fight of one test has one round card, two recordings and the winner screen with no scorecard.

## Scriptwriter

- First person, the reviewer speaking, except the opening: the opening's seven lines are the announcer's, short, loud and
  true, in this order and in these kinds. They name the question of the fight and both models, and claim no result. The
  studio's ready-made opening scene holds the shape to follow: "Do you hear that? That is the sound of two models ...
  being tested." / "Two prompts. Two games. One round to fix every bug." / "Who codes better ... and how many tokens a
  second?" / "In this corner, with thirty-five billion parameters!" / "Qwen ... three point six!" / "And in the other
  corner!" / "Claude Haiku ... five point five!" Change the facts in it (the task, the size, the names, the versions) to
  the benchmark's own, and keep the shape.
- After the opening: short spoken sentences, one fact and at most one number each, a pause after every sentence. No
  colons, no lists in a sentence.
- A round card says what the test asks, in one sentence. The recordings are described by what the viewer sees in them.
- A round won is said with surprise and joy ("It works on the first try."); a round lost with an unsure, reluctant
  acceptance ("The button never answers. Not even once."). The facts stay the facts.
- The winner screen's line names the winner and the count of rounds each model won, from the notes' own marks.
- Moods for the voice: the voice is the announcer's own for the opening; for every other line `excited` for the ring
  scene, `surprised` or `happy` for a round won, `unsure` or `sad` for a round lost, `happy` for the rest.

## Fact critic

- Every claim, number, mark and name against the benchmark's notes; a claim the notes do not give is `major`.
- A joke, a pun or a funny remark in any word of the video is `major`.
- A name in the opening that is not written as the notes write it, or a result claimed in the opening, is `major`.
- A round shown in another order than the benchmark ran it, or with the two models in another order than the opening
  called them, is `minor`.
- A good result said flatly, or a bad one said cheerfully, is `minor`: the tone follows the result.

## Director and casting

- The opening scene's tool is `kinetic_text`, with `announcer` `arena-model-showdown` and a `kind` on each animation. No
  film plays in it.
- Every recording plays full screen (`screen_recording` with `layout: "full"`), a wide video the desktop recording and a
  Short the phone recording. A fault seen only on the other screen is said and shown zoomed in until it fills the video
  (`crop` round the app).
- The look is `arcade`, the program's light candy arcade look. The two contenders keep the two corners the `face_off`
  scene gives them (the left half blue, the right half orange), the same model on the same side in every scene. The
  opening and the ring scene take `screen_filter` `old_screen`; every scene with a recording stays plain.
- The sound effects are the `fight` set (`sound_set` `fight`): the ring bell opens every scene, a won round's badge sounds
  a cymbal crash, a lost one a slam, and what moves sounds the arcade bleeps. The result of a round is therefore a
  `versus` scene, whose badges sound; a `face_off` result makes no sound of its own.
- No face in any scene.
- A good round is drawn in the deep green `#0d664a` with a happy badge, a lost one in the look's red or grey with a droop
  badge and no sparkles.

## Voice

- The same man's announcer voice for the whole video: ZONOS3-Mini with Thaddeus through the service provider, the
  personality `blitz` for every line after the opening (loud and excited for the ring, surprised and happy for a round
  won, unsure and disappointed for a round lost). The opening is spoken by the announcer style's own voice settings, line by
  line, never by the personality. Never the flat draft voice.

## Assembly

- Music: the opening carries its own music, the style's entrance theme (`announcer-entrance-rock-96bpm`), which the
  announcer style lays under the opening from the first name and fades out at its end. The video's music is
  `arcade-8-bit-loop` under the whole video, opening included, laid 18 dB under the voice as the library does (the
  program cannot start a track after a scene). Never the synthwave loop.
- Sound effects: the `fight` set, as the director's part says.
- The opening's finished sound is made by the Full video; the Fast preview speaks the opening in the draft voice. A video
  is judged by the Full video's opening.
- Every voice and sound of the opening is kept and used again while its words, kinds, names and style are unchanged.
