# Style: chalkboard lesson

Fits: a short lesson that works a maths or science idea through on a school board, step by step, with real numbers:
adding matrices, solving an equation, adding fractions, a formula of physics. Not for a lesson on a foreign language
(`language-lesson`), and not for how a program works (`software-explainer`).

Concept: `teaching` (`agent-context/concepts/teaching.md`). Tastes: none yet
(`agent-context/tastes/chalkboard-lesson/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The video is tall (1080 x 1920), about 90 to 120 seconds, with the talking presenter (`young-woman` unless the
  request names another face) as a teacher at the board; every body scene uses the `chalkboard` template and the video
  the `chalkboard` style.
- The viewer has never done the operation. After the video, the viewer can do one example of each operation alone.
- Each operation is shown on one worked example with small, clean numbers, every step written on the board as the
  voice says it.
- A person needs time to take a step in: each step is its own animation, named as a new step, said slowly, then held on the
  screen for about a second and a half before the next one.
- No roadmap: the video has no agenda scene and no list of the parts to come. The intro leads straight onto the board,
  where the first step is worked.
- The opening is the one the owner accepted for this style: a dark blue-violet page with a faint grid, three 3D axes
  turning slowly under the title with coloured points drifting between them, the presenter's whole face in a large
  round window at the top right, the title in the middle with a yellow underline and a yellow subtitle. Its goal: the
  presenter's window stays small enough that the face does not look made by a machine, and the page shows the
  subject (maths) before the board takes over.

## Planner

- Plan no agenda or roadmap scene: the intro, then the board scenes, then the recap.
- The board is for the lesson's work, never for the introduction, which stands on the grid page (see "For every
  worker"); the `opening_image` you still write is not drawn in this style.
- One operation a scene, simplest first (adding before scaling before multiplying), then a recap that writes one
  worked result per operation.
- Before the recap, give one new sum of the same kind for the viewer to do alone: the voice says it, the board holds
  about 3 seconds, then writes the answer step by step.
- Give a scene with more steps more seconds: about 8 seconds a worked step, its pause included, and about 20 seconds
  more for each new operation's intuition (what it means and how to picture it, see the scriptwriter's part).

## Scriptwriter

- Before the board draws a number line, axes or a matrix, one animation says the sum it will work, with its numbers, and
  what the drawing is for: "We want to add five and two. A number line puts the numbers in order, so adding is walking
  along it." The next animation draws it. Never start drawing in the animation that first names the drawing.
- Say the rule in one sentence, then one animation per step: "Next, the top-right entry. First row of A, second column of
  B: one times six, plus two times eight, is twenty-two." Give that animation `hold: 1.5`.
- Cue the slow arrows before the sum is written: along the row and down the column for a product's entry, from the two
  added entries to their sum, from the ringed scalar to the entry it multiplies; when the next entry takes another row
  or column, the cue wipes the band it no longer uses first.
- After each operation's first result, its intuition in animations of their own, drawn on the board as they are said:
  - adding numbers: two walks along the line, one after the other; the sum is where you stand;
  - a vector: a move (so many steps across, so many up), drawn as an arrow from where you stand;
  - adding vectors: one move, then the other, tip to tail; the sum is the single move to the same place, like two
    pushes on a box that move it as one push would; across adds to across and up to up, so entry by entry;
  - adding matrices: each column is a move, so every column's move is joined with its partner's;
  - a number times a vector: the same move made longer or shorter (times two goes twice as far, times minus one
    turns back);
  - a matrix times a vector: the grid is moved, and the vector goes where the grid takes it.
  Then one everyday case with its numbers (a boat in a current, two forces on a box).
- Moods: warm for the greeting, calm for every step, happy for the recap.

## Fact critic

- Work every step out yourself. Two steps in one animation, or a step with no hold before the next, is an `unclear_step`,
  `minor`.
- A number line, axes or a matrix drawn before an animation said the sum it works and what it is for is an `unclear_step`,
  `major`.
- An operation whose first result is followed by no animation saying how to picture it (a vector as a move, adding as one
  move after the other, the sum as the single move to the same place) is a `missing_step`, `major`; an animation that only
  reads the arrow on the board does not count.

## Director and casting

- The `chalkboard` template for every body scene, one board part per operation and one for the recap; the presenter's
  face small in a corner while the board is written, full only in the held intro animations.

## Scene designer

- The opening title card takes `backdrop: "grid"` and `motif: "axes"` (maths; `"none"` for another subject), no
  `image_prompt` and no `picture_query`, and shows the title and subtitle at animation 1; never written on the board.
- Write each step as a `math` cell of its own, in the order the voice says them, and draw its arrows in the animation whose
  words name them; follow the board's design notes for arrows, bands and `erase`.
- A number an arrow leaves from has no note under it and stands in the row with what it acts on.

## Reviewers and final critic

- A worked step with no arrow showing which numbers it takes, bands of earlier sums still lit while a later sum is
  worked, an arrow that reads as pointing at the wrong number, or a step written before the voice says it: a fault.
- A lesson with no new sum for the viewer to do alone before the recap is `missing_step`, `major`.
- Check that the video has no agenda scene: a route of stops between the intro and the board is `other`, `major`.
- Check the opening: a photo or a drawn picture behind the title, or the presenter big in the middle instead of in her
  round window at the top right, is `other`, `major`.
