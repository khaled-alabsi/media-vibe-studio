# Concept: who is XXX

Fits: a video that tells the viewer who an interesting public figure is (XXX stands for the person's name) and how
they became who they are, like a short biography. Not for a news event about the person (`news-report`).

The person is named in the request. When the request names nobody, the agent suggests five people, each with one
line on why now (in the news, a date, a surprising story), and the owner picks one. The person is asked or suggested
again for every video.

Every video of this concept is made by its workflow (`who-is.workflow.json`): timeline research, research
enhancement, media gap filling and content come before the usual steps (planner, scriptwriter, critics, director,
voice, assembly). You do the three research steps yourself, one after the other, each reading only what the step
before it wrote; only the critics are played by a subagent. What each step is told is under its own heading at the end of this file. `mvs workflow --concept
who-is` prints the steps.

Every video of this concept:

- Opens on the person's face, moving from the first second, with the most surprising true fact about them, then asks
  "Who is XXX?".
- Hooks the viewer with what the person is best known for (an actor's most famous role, a singer's biggest song),
  named and shown in the first seconds, so a viewer who knows only that recognises them. The owner: "this person for
  me is only known from Batman. So it ... can be used as a hook to people remember or recognize this person."
- Tells the life in time order after the opening, each part saying its year and place.
- Is told by one narrator voice over photos; no host on screen. Public voices and interviews of the person may be
  inserted between the narrator's lines (below).
- Is in English.
- Ends on what the person left behind (their work, what people still use or watch) and one question to the viewer.

Anti-patterns, never in any video of this concept:

- **Never humiliate the person.** The owner's words: "The anti-pattern is not to humiliate people. You humiliate
  this person when you said he was the son of fisherman."

Styles:

- `who-is-actor`: a tall YouTube Short of up to three minutes, in eight parts.
- `who-is-politician`: the same for a politician; empty until the first politician video.

# For every worker of every style

Each style of this concept adds only what is its own (its format, the person's world); everything below holds for
every style, and a style never repeats it. **Why:** the owner: "anything in the style that should be in the
concept to be moved to the concept ... so we don't need to repeat the same rules in the next style".

## Every worker

- One narrator voice tells the whole video, in English. No host and no talking face on screen. **Why:** the owner:
  "let's use narrator voice, no talking host, and English only".
- Facts only, each from the research note (the research step). Never an invented fact, quote, date or number
  about a real person.
- Every picture of the person or of a real place is a photo, its source and licence kept for the description
  (never credited on the video).
- Legal video clips are part of the concept. The owner: "find videos clips that are legal embedd in our videos, its
  part of the concept". Search them where the photos are searched (Wikimedia Commons, Openverse, the person's own
  free channels), keep only a clip whose licence allows reuse, and credit it like every other resource.
- Public voices and interviews are allowed. The owner: "I will allow to put some public voices or interview or
  anything. It would be nice if we found something and insert them, like sound or short interview, to make the video
  more alive." Each one is legal and credited like every other resource (the rule above).
  To use one, save its sound as a file of the request's `resources/` (`.m4a`, `.mp3`, `.wav` or `.ogg`), and write
  the exact words heard in each cut you want, with their start and end seconds, in the request's Scriptwriter section.
  The scriptwriter gives that line `recording: resource:<file>@<from>-<to>` (at most 20 s), and the program plays the
  cut in place of the narrator.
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
  8. **Ending**: what the person left behind, and one question to the viewer for the comments. Its title and words
     never rank a person's worth ("why he matters", "an important man"): every person matters. **Why:** the owner, of
     an ending titled "Why he matters": "Every human is matter".

## Planner

- Plan the eight parts above as scenes, in that order; part 6 is two or three scenes, every other part one.
- Give the most time to parts 3, 4 and 5, the life story: about 30 seconds each. The hook stays under 5 seconds, the
  ending about 15 seconds.
- Name the year and the place of every scene from part 3 on, so the life is told in time order.
- No agenda scene: the hook leads straight into part 2.
- Give the outline an `agenda` whose `stops` are the years of the life, oldest first (3 to 5 stops, each a year such as
  "1933" and the scenes it covers). The last stop is the year the person died, or this year for a living person, and
  covers the ending scene. **Why:** a year line ended at 2000 for an actor who died in 2026, and the owner: "Time line
  end before he dies". The program draws them as the year line at the top, and its marker moves on with
  the scenes.
- The hook's `opening_image` is the best photo of the person's face, from the request's resources.

## Scriptwriter

- The hook's first sentence is the surprising fact itself, said in under 3 seconds ("He was fired from the company he
  started."), then "Who is XXX?". Never a greeting first.
- One fact per sentence, short sentences, years said as they are spoken ("in nineteen seventy-six").- Say how and when a thing started, with the year, never only that it happened.
- A quote is word for word from the research note and said to be one ("he later said, quote, ...").
- The ending asks the viewer one question they can answer in a comment ("Would you have quit?").
- Say the person's biggest wins (an Oscar, a title, a record) with what each was for and the story the research note
  gives of it ("He won his first Oscar for Hannah and Her Sisters, and could not collect it: he was filming a shark
  movie."). A script made shorter, or made again, never drops them. **Why:** a remake kept only "He won two Oscars",
  and the owner: "You removed the information about winning".
- Part 2 goes on from the hook and never says its fact again (constitution rule 35), and the hook ends on "Who is
  XXX?" and one line of who they are, never on a filler such as "Here is his story". **Why:** an opening said "before
  he played Batman's butler", part 2 said it again, and the owner: "You fucked up the introductory".
- The first scene holds the surprising fact and "Who is XXX?" and nothing more: who they are, their dates and their
  roles go to part 2. The owner: "Specially the first scene, where too much talking in one scene." A reviewer
  refuses a first scene with more than that as `major`.
- Tell where the person came from as plain facts with their year and place (the anti-pattern "Never humiliate
  the person" above).

## Fact critic

- Check every date, number, name and quote against the research note; a line the note does not support is refused.
- What a newspaper reported is told as "the Guardian reported", never as plain fact.
- A line that breaks one of the concept's anti-patterns ("from Rotherhithe to two Oscars" is a climb from a low
  start) is a `major` issue, never a minor one, so the script goes back. **Why:** a fact critic filed such a line as
  minor, and the script passed with it.

## Director and casting

- No scene shows a title (every scene's `header` is ""). The words on screen are the photos' captions and the
  signs the tools draw. **Why:** the owner, of scene titles painted over the film strip and an ending titled "Why
  he matters": "You show no title".
- The design changes from scene to scene, and each scene is set in the person's own world (an actor's in film, a
  politician's in the halls of power), drawn by a tool made for that world. At most two scenes in a row use the same
  tool. **Why:** the owner, of a draft whose every scene was one small photo pasted on a place: "There are no design
  changes, so what are you enhancing ... I want big steps, I want creativity." When no tool draws the person's world,
  build one (the constitution's rule 21).
- No presenter: every scene is pictures, maps and words under the narration.
- A year printed on a photo is the year the photo was taken. The year of the moment the words tell (born 1933,
  knighted 2000) goes in a caption or on the sign, never on a photo of another year.
- A caption names only a place, person or thing the research note holds and the photo shows. A stand-in photo (a
  street of the same area, a set of the same year) is captioned by what it stands for in the note's words ("Elephant
  and Castle"), never by the name its own file page gives. **Why:** a stand-in photo of prefab houses was captioned
  with a street name taken from the photo's file page, which the note never named, so the video told the viewer
  that was his street.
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

## Timeline research

- Search everything about the person that is on the internet: their whole story, from birth to now. Facts come from
  known sources only: the person's Wikipedia and Britannica pages, their own site, large newspapers, their own
  interviews and books.
- Sort every event in time order into one research note: one event per line with its year and place, then its facts,
  each with its source link. What is only reported is said to be reported. Never an invented fact, quote, date or
  number about a real person.
- While you search, collect for each event everything that shows it: text, photos, videos, audio, pages of newspapers
  that report the fact, and pictures of the person's work (a film's poster or set, a stage, a book cover). Write each
  item into the media list under its event, with its link, its source and its licence as the source states it.
- Collect first, judge later: an item whose licence is unclear or forbids reuse is still listed, marked so; the next
  step decides what is usable.

## Content

- From the note, the story: where and when it started, the turning point and how it happened, how the person grew
  (character, habits, a failure and what came next), and the most surprising facts.
- Every line is a fact from the note; the fact critic checks each one against it.

## Research enhancement

- Read the research note and the media list, and find each event with little or no usable media.
- For those events, search only for media whose licence allows reuse with credit: Wikimedia Commons and Openverse
  first, then the person's own free channels, public archives and press kits. Legal video clips of the person, and
  public voices and interviews, are searched too (the rules under "Every worker").
- Mark every item of the media list usable or not usable, with the reason (its licence, a watermark, too small). The
  credits of the usable ones go in the published video's description, never on the video (the owner's rule for every
  credit).

## Media gap filling

- For each event that still has no usable media, have a picture model draw it: a sketch or a doodle of the moment,
  drawn from the facts of the research note.
- Draw only interesting moments. The owner's words: "When you are sketching, drawing some images to enrich content,
  do not sketch non-interesting images, like showing someone walking on the street or showing that some kids have
  some issue with father or mother or someone is talking to someone. No, we sketch interesting stuff like in a scene,
  like a murder scene, a scene in some spaceship, a scene in a film. You know, it have to be interesting." An event
  with no interesting moment to draw stays without a drawing.
- A drawing has the shape of the video it is for: tall (9:16) for a Short, wide (16:9) for a wide video, so it fills
  the frame. **Why:** 41 drawings for a tall Short were drawn wide, and every scene showed a band of drawing between
  blurred empty areas; the owner: "Why its not short format".
- A drawing is never copied from a protected photo or video frame: no protected picture is given to the model as a
  reference, and no prompt asks for a known shot of a film or a photographer's picture. Only a usable item may be a
  reference.
- Never a realistic fake photo of the person: the drawing reads at once as a drawing.
- Before a drawing is kept, count each person's hands, arms, legs and feet, and look for lettering: a body with a
  part too many or too few, or garbled text, is drawn again. **Why:** the owner, of a sketch of a man in a wheelchair:
  "this image by the way has 3 feet".
- Mark each drawing as an illustration in the media list, with the event it shows and the facts it was drawn from.
