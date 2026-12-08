# Style: who is short

Fits: a short biography of one interesting public figure ("Who is XXX?"), told by a narrator over photos, as a
YouTube Short. Not for a news event (`news`) or a lesson (`teaching` styles).

Concept: `who-is` (`agent-context/concepts/who-is.md`). Tastes: none yet (`agent-context/tastes/who-is-short/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The video is tall (1080 x 1920) and uses the full length YouTube gives a Short: about 170 seconds, never 180
  seconds or more, since YouTube counts a tall video as a Short only up to three minutes. Run it with
  `--format shorts --about-duration 170`. **Why:** the owner: "There is a limit on YouTube video for the short format.
  So you should use the maximum of it."
- One narrator voice tells the whole video, in English. No host and no talking face on screen. **Why:** the owner:
  "let's use narrator voice, no talking host, and English only".
- Facts only, each from the research note (the concept's step 2). Never an invented fact, quote, date or number
  about a real person.
- Every picture of the person or of a real place is a photo, its source and licence kept for the description
  (never credited on the video). Images only, no video clips.
- The seven parts, in this order:
  1. **Hook** (the first 3 seconds): the most surprising true fact, over the best photo of the person, then "Who is
     XXX?".
  2. **Who they are now**: what the person does today, with name, born year and place.
  3. **Where it started**: childhood or origin, with the place and the year.
  4. **The turning point**: how and when the big thing began.
  5. **How they grew**: the character, a failure and what the person did next.
  6. **Facts**: two or three surprising facts, one scene each.
  7. **Ending**: why the person matters today, and one question to the viewer for the comments.

## Planner

- Plan the seven parts above as scenes, in that order; part 6 is two or three scenes, every other part one.
- Give the most time to parts 3, 4 and 5, the life story: about 30 seconds each. The hook stays under 5 seconds, the
  ending about 15 seconds.
- Name the year and the place of every scene from part 3 on, so the life is told in time order.
- No agenda scene: the hook leads straight into part 2.

## Scriptwriter

- The hook's first sentence is the surprising fact itself, said in under 3 seconds ("He was fired from the company he
  started."), then "Who is XXX?". Never a greeting first.
- One fact per sentence, short sentences, years said as they are spoken ("in nineteen seventy-six").
- Say how and when a thing started, with the year, never only that it happened.
- A quote is word for word from the research note and said to be one ("he later said, quote, ...").
- The ending asks the viewer one question they can answer in a comment ("Would you have quit?").

## Fact critic

- Check every date, number, name and quote against the research note; a line the note does not support is refused.
- What a newspaper reported is told as "the Guardian reported", never as plain fact.

## Director and casting

- No presenter: every scene is pictures, maps and words under the narration.
- The person: the `motion` template, a photo of the person (`photo:<name> <one word on the moment>`) on a photo of the
  place of that moment (`scenery:<the real place>`), with a slow push in.
- Where something happened: `map` (places and routes) or `globe` (a move between countries).
- A quote or a surprising fact: `text_card`; the hook's key words: `kinetic_text`.
- A number (money, followers, records): `stat_blocks`.

## Voice

- One narrator voice that acts the moods: curious for the hook and the question, calm for the facts, warm for the
  ending.

## Assembly

- The finished file is under 180 seconds; a longer one is not a Short and is cut back at the planner, never sped up.
