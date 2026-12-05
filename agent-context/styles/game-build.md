# Style: game-build

Fits: a narrated benchmark of games a language model built from a request, for a viewer who wants to see each game
played and learn what the model did well, what went wrong, what was hard and easy for it, how many fix rounds it needed
and how long each stage took, without opening any game. Not for a benchmark of one app built by several models
(`large-language-model`), and not for a review of one game on its own (`app-review`).

Concept: `benchmarking` (`agent-context/concepts/benchmarking.md`). Tastes: none yet.

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given.

## For every worker

- The viewer is the owner of the benchmark. After the video, the viewer can name each game, say what it is in one
  sentence, say what works and what does not, which game was hardest for the model, how many fix rounds each needed
  and how long each stage took.
- The design is fun: playful shapes, bouncy motion, arcade cards, effects that celebrate. The words are never a joke.
  No pun, no wordplay, no funny remark, no comic exaggeration, in a spoken line, a title, a badge or a label. The fun
  lives only in the picture and the sound. **Why:** the owner: "do not try to make jokes. You are not allowed to make
  jokes. I meant only the design should be fun."
- The tone follows the result, in the words' framing, the picture and the sound alike. A good result is met with
  surprise and joy ("It works on the first try."), drawn bright with a pop and sparkles, a happy sound. A bad result is
  met with an unsure, disappointed, reluctant acceptance ("The crate never arrives. Not even once."), drawn in a muted
  colour with a slow droop, a low sound. **Why:** the owner: "the tone between very surprised, happy with the result,
  when the result is good, and ... not sure, disappointed or hardly accepting the fact when something is not okay ...
  That is a rule in the design."
- A game is shown only by its own films, playing: the phone film (played by touch) and the desktop film (played with a
  mouse). Never a drawing of the game, never a still in place of a film.
- Every claim comes from the benchmark's files: the request, the plan, the decisions, the turn log, the test logs, the
  review notes and the films. A fault, a number or a cause the files do not give is never said.
- The same words from first scene to last: each game's name as its request writes it, "plan", "build" and "fix round"
  for the three prompts, "fault" for a thing the review found not working.
- Every number says what it counts and has its unit: "the build took 13 minutes", "18 of 36 checklist items ticked",
  "42 of 42 browser tests passed".
- Nothing unknown is said: no "not measured", no "we do not know".

## Planner

- Plan these parts in order.
  0. The introduction: a `lineup` of every game's phone film playing side by side, the card title "Benchmarking" and
     the line under it the model's name; one or two sentences say what the video is about.
  1. The setup: one `process_path` scene (arcade look): a request per game, a plan prompt, a build prompt, a review that
     films the game on a phone and a computer, at most one fix prompt with the faults the films showed, then the films
     again.
  2. One part per game, in the order the benchmark ran them, each of the same shape:
     - The game card: its name, the idea in one sentence, its phone film playing (`game_cabinet` or `lineup`).
     - The play: the phone film, then the desktop film, each pointing at the good part and the bad part while the
       words say it.
     - What was easy and what was hard for the model, from the decisions and the logs.
     - The fix round: each fault the review sent, the film second that shows it, and whether the fix round fixed it.
     - The numbers: the time of each stage and the tests passed.
  3. The comparison: one scene of every game's stage times and fix results side by side (`bar_panels` or
     `score_screen`), the hardest game named.
  4. The closing: a `score_screen` with every game as a column and one line that names the result, then a goodbye.
- One animation for each sentence that names a part of the picture.

## Scriptwriter

- First person, the reviewer speaking: "I gave Claude Haiku three games to build."
- Short spoken sentences, one fact and at most one number each, a pause after every sentence. No colons, no lists in a
  sentence.
- A greeting and an introduction first, a goodbye last.
- Every good result is said with surprise and joy, every bad one with unsure, reluctant acceptance; the facts stay the
  facts. No joke, in either tone.
- Moods for the voice: `happy` or `surprised` for a good result, `unsure` (hesitant, reluctantly accepting) or `sad` for a bad one, `calm` for the setup,
  `curious` for what comes next. The draft voice says them all alike; the final voice acts them.

## Fact critic

- Every claim, number and fault against the benchmark's files; a claim the files do not give is `major`.
- A joke, a pun or a funny remark in any word of the video is `major`.
- A good result said flatly, or a bad one said cheerfully, is `minor`: the tone follows the result.

## Director and casting

- Wide video (1920 x 1080): the desktop film is wide.
- The look is `whiteboard` (the light look) with the benchmarking accent `#0d664a`, arcade cards on.
- A game's films are the `game_cabinet` tool (desktop screen and phone in one playful frame, stat chips, mood stamps)
  or a `screen_recording` with `layout: "full"`.
- A good result gets the accent colour and a `pixel_fx` achievement or a happy stamp; a bad result the look's red, a
  droop stamp.
- No face in any scene.

## Voice

- Drafts: the draft voice (Kokoro, at the pace of the final voice). The final voice: the owner's Chatterbox copy
  (`chatterbox-copy`, speed 1.25, no effect), which acts the moods.

## Assembly

- Music: the arcade or synthwave loop, low under the voice. Sound effects: the retro arcade set, a bright one on a good
  stamp and a low one on a bad stamp.
