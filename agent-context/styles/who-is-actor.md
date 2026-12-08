# Style: who is actor

Fits: a short biography of one actor ("Who is XXX?"), told by a narrator over photos, as a YouTube Short. A
politician has `who-is-politician`. Not for a news event (`news`) or a lesson (`teaching` styles). **Why:** the
owner: "we make it actor style ... maybe we make a style for actors, another one for politician ... rename the
current one to actors."

Concept: `who-is` (`agent-context/concepts/who-is.md`). Tastes: none yet (`agent-context/tastes/who-is-actor/`).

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
- Never use a resource that is not legal, and collect every resource the video uses (its source, author and licence)
  for the description when the video is published (the constitution's rule 29). A scene of a film under copyright is
  never shown; a free photo of the same people (a premiere, a festival) is used instead. **Why:** the owner: "never
  use non-legal resources and also collect all used resources to be used in the detail of the video when it's
  published."
- No icons and no library pictures (the 3D objects): every picture is a photo of the person, a place or a thing of
  their story. **Why:** the owner, of a draft with library objects: "the icons that are used are very ugly. We will not
  use them in this style."
- A year line runs across the top of the whole video, from the oldest year to the newest. Its marker moves on to the
  year of each scene as the story goes, so the viewer always sees where in the life they are.
- The opening shows the person's face, filling the frame, from its first second, and moves in every animation (the
  constitution's rules 18 and 27). Never a title card. **Why:** the owner, of a draft that opened on a title card with
  no photo of the actor for 20 seconds: "the most boring PowerPoint slide ... We are speaking about someone that we
  didn't show his face in the introduction."
- When the person's life is a body of work (films, songs, books, games, buildings), one scene is their work board: a
  wall that fills up one piece at a time in the order they were made, each with its year, while the year line moves
  on. Each piece is a free picture of it (a film's free photo or a free poster, a cover), kept with its source; never
  a poster or a cover under copyright. **Why:** the owner: "this character have contribution in many films ... we
  show ... the poster of the films in one place in animated way, one after the other."
- The eight parts, in this order:
  1. **Hook** (the first 3 seconds): the most surprising true fact, over the best photo of the person, then "Who is
     XXX?".
  2. **Who they are now**: what the person does today, with name, born year and place.
  3. **Where it started**: childhood or origin, with the place and the year.
  4. **The turning point**: how and when the big thing began.
  5. **How they grew**: the character, a failure and what the person did next.
  6. **Facts**: two or three surprising facts, one scene each.
  7. **Honour**: what the person gave, as the world honoured it: titles, awards, and what their peers said of them,
     each from the research note. **Why:** the owner: "find aspect of his life or work to honor it, to honor
     contribution ... as it's an important person that we picked."
  8. **Ending**: why the person matters today, and one question to the viewer for the comments.

## Planner

- Plan the eight parts above as scenes, in that order; part 6 is two or three scenes, every other part one.
- Give the most time to parts 3, 4 and 5, the life story: about 30 seconds each. The hook stays under 5 seconds, the
  ending about 15 seconds.
- Name the year and the place of every scene from part 3 on, so the life is told in time order.
- No agenda scene: the hook leads straight into part 2.
- Give the outline an `agenda` whose `stops` are the years of the life, oldest first (3 to 5 stops, each a year such as
  "1933" and the scenes it covers). The program draws them as the year line at the top, and its marker moves on with
  the scenes.
- The hook's `opening_image` is the best photo of the person's face, from the request's resources.

## Scriptwriter

- The hook's first sentence is the surprising fact itself, said in under 3 seconds ("He was fired from the company he
  started."), then "Who is XXX?". Never a greeting first.
- One fact per sentence, short sentences, years said as they are spoken ("in nineteen seventy-six").
- Say how and when a thing started, with the year, never only that it happened.
- A quote is word for word from the research note and said to be one ("he later said, quote, ...").
- The ending asks the viewer one question they can answer in a comment ("Would you have quit?").
- Tell where the person came from as plain facts with their year and place (the concept's anti-pattern "Never
  humiliate the person").

## Fact critic

- Check every date, number, name and quote against the research note; a line the note does not support is refused.
- What a newspaper reported is told as "the Guardian reported", never as plain fact.

## Director and casting

- No presenter: every scene is pictures, maps and words under the narration.
- The design changes from scene to scene, and each scene is set in the person's own world. For a person of film,
  the life is a reel of film: the `film_reel` tool, his photos as whole frames of a strip that rolls under a
  projector's light, each with its year, and a theatre sign of bulbs for a title, a new name or an honour. At most
  two scenes in a row use the same tool. **Why:** the owner, of a draft whose every scene was one small photo pasted
  on a place: "There are no design changes, so what are you enhancing ... I want big steps, I want creativity." When
  no tool draws the person's world, build one (the constitution's rule 21).
- A year printed on a photo is the year the photo was taken. The year of the moment the words tell (born 1933,
  knighted 2000) goes in a caption or on the sign, never on a photo of another year.
- The person: the `motion` template, a photo of the person (`photo:<name> <one word on the moment>`, or a
  `resource:` file of the request) on a photo of the place of that moment (`scenery:<the real place>`), with a slow
  push in.
- The hook is a `motion` scene on the person's face: the camera moves in every animation, and the name and the year
  come in as short labels.
- Where something happened: `map` (places and routes) or `globe` (a move between countries).
- A quote or a surprising fact is said over the photo of its moment, with a few key words as a label on the photo;
  never a card of words (`text_card`, `kinetic_text`).
- A number (money, followers, records): `stat_blocks`.
- Never `object:` pictures of the library.
- A photo of the person is shown whole, in its frame, never cut out of its background and pasted over another place.
  **Why:** the owner, of a cut-out photo of the actor standing in a railway tunnel: "When you show a image cut out
  under the bridge, it's very silly." 

## Voice

- One narrator voice in its own plain reading, with no moods. **Why:** the owner, of a draft whose narrator acted
  moods: "very bad sound mood. Don't use sound mode for now."
- Every line's mood is `neutral`, which asks the voice for no mood at all; `calm` is a mood too. No music and no
  sound effects under the voice. **Why:** the owner, of a draft spoken calm over piano music: "Why the sound has some
  emotional effect? ... Didn't I tell you don't add any?"
- Never Qwen3-TTS. **Why:** the owner: "Dont use qwen".
- ZONOS3-Mini's voice Savannah, spoken at 1.1 times its own pace (profile `harness-zonos3`). **Why:** the owner chose
  her from eleven samples, then asked: "make the sound a little bit faster".

## Assembly

- The finished file is under 180 seconds; a longer one is not a Short and is cut back at the planner, never sped up.
