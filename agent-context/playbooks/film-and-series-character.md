# Playbook: film and series character

Fits: a video about one character of a film or a series: who the character is, what is great about them, what people
hold against them, and how they stand to the others. Not for the life of the actor (`who-is`), and not for a news
event.

One character in each video; a character with much to tell gets several ("A character in several parts"). Every video
of this playbook is made by its workflow
(`film-and-series-character.workflow.json`). `mvs workflow --playbook film-and-series-character` prints the steps.
Among them is a legal check ("Copyright review"), before the voice, the drawings and the build.

Each style holds one film or series and adds only what is that work's own. A style keeps the list of its characters,
the most important first; a work with several versions has one list for each, and a character of several versions
stands in each of them. An enemy is a character like any other.

Styles:

- `star-trek`: the characters of Star Trek: The Next Generation, as a tall YouTube Short.
- `stargate`: the characters of the Stargate films and series, version by version, as a tall YouTube Short.

A project of this playbook names its style in `videoStyle`.

## Where the who-is playbook's parts hold

Several steps take a part of `agent-context/playbooks/who-is.md`. When your step's part below names one, read it there
to its last line and follow it, with "the person" and "the subject" read as the character, and "the life" as the
character's story in the work. What it says of a real person's birth, family, death and private life does not hold: a
character has a story, and the actor's life is told in no more than one or two sentences on how the part was made.

## For every worker

- Tell about the work, never rebuild it. Read in `agent-context/styles/who-is-actor_long_15.md` the part "Talking about
  a work" to its last line and follow it, with "actor" read as "character": its list of what you never do holds in every
  video of this playbook. Its thread rules for a long life do not hold.
- Judge the character and the writing, never the actor as a person.
- Facts and opinions come from the research note. Never invent an opinion, a quote or an event of the story.
- A public advert, a poster and a cover may be used ("Adverts, posters and covers"), and a still or a short clip of the
  work that the copyright review passed as a quotation (constitution rule 29). A free licence on a photo frees the
  photographer's part only: the copyright review judges what else the photo shows.
- The music is our own, made new for each video, and never the work's. A clip of the work plays without its sound.
- One narrator, in English. No character gets a voice, and no actor's voice is imitated.

## The character carries the video

The owner, of two videos of under 2:30 that each retold one episode or film: "Why too much is cut out / The video is only 2 min / It
focuses more on the story then the characters / There are no propor introduction".

- **Tell who the character is.** At the end a viewer who never saw the work describes the character as somebody they know: what they are
  like, how they act and speak, what they want, what they are afraid of, whom they love and whom they fight.
- **The story serves the character.** Start from a side of the character ("he protects people nobody else would"), then tell the moment
  that shows it, in one to three lines, and go back to the character. Never tell an episode or a film from its beginning to its end.
  The lines that tell what happens in the work are at most a third of all spoken lines. The defining moment alone may take four to six.
  ❌ "Mara finds a stowaway. The captain wants to put him off the ship. She asks for a vote. The crew votes for the boy." ✅ "Mara cannot
  leave anybody behind. When a stowaway is found, she gives him her own bunk. That is what we love about her: she never asks first what it
  will cost her."
- **Use the whole Short.** The narration lasts 160 to 172 seconds, about 345 to 370 words in 26 to 30 lines. Fill it with more of the
  character: another side, another bond, a second moment, a habit, what the actor said about the part. Never fill it with more of the
  plot, and never say one thing in more words. When the note holds too little of the character for that, search on.
- **Leave out nothing a viewer must know to understand the character.** What does not fit goes into the next part ("A character in several
  parts"), and stands in its plan.

## The video discusses the character

The owner, of the same two videos: "Also there are not much of criticism and discussion and analyses".

At least a third of all spoken lines discuss: they say why, weigh and judge, where the other lines say what the character is like or what
happens. A line discusses when it does one of these:

- **Analysis**: it says why the character acts so, what a moment shows about them, what drives them against what they say, how two sides of
  them fight each other, or how the writing makes us feel it. ❌ "Mara never sleeps in her cabin." ✅ "Mara never sleeps in her cabin. We
  think she is afraid to be the one who did not hear the alarm, because once she did not."
- **Criticism**: it says what people hold against the character or the writing, and why.
- **Weighing**: it says what is right about the criticism, what speaks against it, and where we stand.

How to discuss well:

- Rest every reading on a moment the viewer has heard, and say it as a reading ("we think", "many viewers read her as"). A reading may join two
  facts of the note; the facts themselves are the note's.
- Discuss inside every part, right after the moment, never only in a block at the end.
- Take one or two points of criticism and give each its room: what they say, which moment made them say it, what is right about it, and what we
  answer. Together at least four lines. ❌ "Some critics found her cold. But we like her." ✅ "Many viewers call Mara cold. They have a point:
  she lets a friend leave without a word. The series never tells us what that cost her. But we see her lay two plates that night, and that
  is why we believe she cares."
- Never let the praise win without a reason, and leave a weak spot standing where the criticism is right.

## The start intro

The owner: "I want a start intro like two or three second max that presents the topic ... animated like ... big film
industry ... their own ... intro like Marvel or another one for us but very quick."

Every video opens on it, before the opening, in every part of a character too: a flight through the stars to a picture
of the series' own story, the name last and held still, 3 seconds with its own sound. The owner, of a flight whose stars
became the name alone: "Yes, this design looks nice, it's smart, but it needs some more than text." A viewer recognises the thing the
series is known by at a glance ("Design"), and never meets an invented one in its place: a viewer of an own ship in a series' intro called
it "not" that series' ship. The series' symbols and lettering stay out. A new series gets its own picture in
`scripts/series-intros/intros.html`.

Before you build anything of a new intro, do these in order, and write each into the project's `flow/copyright-review.md`:

1. Search for the real thing: a free 3D model, first under CC0, and a free photo of the filming model or prop in a museum. Write where you
   searched and what you found, with its licence.
2. Get the copyright review's level for each way of showing it: the photo as it is, cut out and moving, a model.
3. Take the best way that passes. When a better one is rated above what passes, ask the owner about that one, with its level, before you
   build. A way he takes on his own word stands in the style with its level, and nobody writes that the review passed it.
4. Build our own (a ring of stone over a desert at night) only when no way of showing the real thing is left.

A real photo cut out for the intro looks as if it were there: lit from the side the scene's light comes from, sharp at its edges, with no rest
of the museum, and moved a little and slowly, nearer parts more than farther ones, so it reads as solid.

The parts of the intro come in as `agent-context/instructions/visualize.md` says ("Things come into a scene one after the other, the place
first").

The bar for every series' intro is what the owner accepted for Star Trek: a flight or a journey; one detailed thing of
that world with real surfaces, large in the frame; a real photo or a 3D model behind it; the name in solid metal; 3
seconds. Once a series' intro is accepted it is fixed: its style names the clip, and every video of the style opens on
that very file.

1. Take the style's fixed clip as `series-intro.mp4` in the project's media. When the style has none yet, make it:
   `node scripts/series-intros/render_intros.mjs --name "<SERIES>" --out <the project's media>`; with `--stills` it
   writes three full size pictures only, to look at first. List the photos of the intro
   (`scripts/series-intros/assets/README.md`, or the style's template README) among the video's credits.
2. The first scene is a `screen_recording` with `src` `resource:series-intro.mp4`, `layout` `full`,
   `film_under_captions` and `film_sound` true, one animation with `words` "", `seconds` 3 and a `play`, and the
   `context` "The video starts". The build refuses a video without it.

The intro counts in the video's length. "The first picture" and "the first words" below mean those after it.

## The parts of the video

A style keeps these parts, in this order, and gives each its length.

1. **The introduction** (about 35 seconds, 5 to 8 lines), so that somebody who never heard of the work meets the character properly. It
   says, in this order, each in words of its own:
   - the character's name and what they are known for, in the first words. Never a question that asks who;
   - the work: whether it is a film or a series, from when, and in one sentence what it is about;
   - the actor who plays the character;
   - who the character is in it: their job, their place among the people there, where they come from;
   - what kind of person they are: two or three traits a friend would name ("calm, strict, and shy with children").

   No event of the story stands before all of this is said. A second or later part says it again, shorter and in new words. The first
   picture is a real free photo (constitution rule 27), which for a character is a photo of the actor in their own clothes. So the first
   sentence is about the actor and names the part ("Ada Lund plays Captain Mara Voss, who never leaves anybody behind."), and the picture
   goes over to the character as soon as the words do ("Scene plan").
2. **How they are**: how they act and speak, what they want, what they believe, what they fear or carry with them, and a habit or a small
   thing a viewer remembers them by. Give each a line of its own with what shows it. Where the versions of a work differ about them, tell
   the difference from the sources, never from a guess. When several
   actors played them, say in one sentence that the part passed on, in the order of the versions, and show each actor's
   free photo at the word that names them; the opening shows the actor who played the part longest.
3. **What is great about them**: two or three strong points, each with the short moment that shows it. Say them
   as our own view, in our own words ("what makes him great is ..."): the research holds who else says so, and the video
   names nobody. Each point rests on a view the research found.
4. **Their place among the others**: two other characters or more when the note holds them, and what stands between them: love, hate,
   command, loyalty, a debt. Show both sides of each bond.
5. **The moment that shows who they are**: one turn of the story, told in the narrator's words, after the spoiler
   screen, in four to six lines: what they had to choose, what they did, and what that says about them.
6. **What people hold against them**: the criticism of the character or the writing, summed up in one or two points, each
   discussed in at least three lines ("The video discusses the character"). Say whose criticism it is in general words the sources carry
   ("many viewers", or the critic's name), and state it fairly and in full, with the moment that caused it, before you answer it.
7. **Where we stand**: two or three sentences that say what is right about the criticism, and why the praise outweighs it.
8. **The question**: alone in the last scene, after a pause over a new picture, one choice or view the viewer can answer
   in a comment.

**Spoiler screen.** Before the first sentence that gives away how an episode or a film turns out, show a screen with the
words "SPOILER ALERT" for about 2 seconds, with no voice (an animation with `words` "" and `seconds` 2). The focus of
that screen is its moving picture, the words are its label (constitution rule 20). Every sentence before it gives away
no turn and no ending.

## A character in several parts

The owner: "I prefer for important characters and especially the one they have a lot to discuss ... to have ...
multiple part video since ... we can only do ... three minutes for the short ... at the end [say] to be continue on part
two".

- A character with much to discuss gets two or more videos, each within the style's length. The story step decides how
  many and, before the first script, which events and which points stand in which part. Write the number as `parts`
  into the character's entry of the style's list.
- Divide a character by sides of their nature or by times of their life, never by episodes: each part says a whole thing about who they
  are ("the man who guards others", "the man alone").
- Each part makes sense to somebody who sees only that one: it introduces the character ("The introduction") in new words, and has its own
  spoiler screen. Beyond that introduction it says no fact another part says (constitution rule 35) and uses
  pictures of its own (rule 28).
- Every part has its own closing question in its last scene. In each part but the last, the very last words after that
  question say that the story goes on in part two (or three), and "To be continued in part 2" stands on the picture
  until the fade: write `nextPart` (that part's number) into the project, those words into the closing scene's data
  `continued`, and the action `continued` on the last line. The last part ends on its question alone.
- The script file of each part but the last says `NEXT PART: <that part's number>` on a line under `THREAD:`, so
  `mvs check-script` reads its last scene as the closing one.
- The label "Part 1" on the first picture says which part it is, and the title ends with "(part 1 of 2)". The voice never says it at the
  start: the first words are about the character. ❌ "Part one: Captain Mara Voss." ✅ "Captain Mara Voss never leaves anybody behind." The
  owner: "starts with "part one" is not smooth start". The thumbnail is a frame that shows the label.
- Make part two only after the owner's feedback on part one.

## The videos of one series belong together

Each film or series has a playlist of its own on YouTube, and each video's description links every earlier video of the series, the
first one first, so a viewer who starts at the tenth can catch up. `scripts/youtube_upload.py` does both for the project's style: name
the playlist of a new style under `series_playlists` in `agent-context/youtube/channels.json` when you create the style, and write no
such links into a description by hand.

## Design

Each style brings a design of its own, taken from the story of its work: what the viewer looks at, the atmosphere and
how things move (constitution rule 44; `agent-context/design-brief.md`, "What a good design shows"). Test it on plain
stills before you build a tool or a video for it, the opening on its finished picture with a reader who knows nothing
of the plan.

Show a thing the series is known by so that a viewer who knows the series recognises it at a glance: keep its outline and
what it does, built as our own, and leave its signs, lettering and surface detail out. The owner, of a stone door shown
for a series' round gate: "The gate is different". Show the still alone to a reader, and make it again when they cannot
name the thing. Show it whole in every picture of it (a ring all the way round, a ship from end to end): when the frame
would cut a photo of it, show our own build of it, made in the frame's shape.

A planet, a ship, a door or a desert is shown by real photos or a detailed 3D model with real light, never by flat
drawn shapes: a planet has a dark night side and its shadows, a ship has panels, windows, seams and wear, stars differ
in brightness and colour, and a name is solid and lit like the things around it. Before a still goes to anybody, lay it
at full size beside a real photo of the same kind of thing: when yours is the one that looks drawn, make it again. The
owner, of a planet of drawn stripes and a flat ship: "the quality of the things that you show is not good enough. It's
very cheap. Need more detail, high quality ... make a planet look like a planet."

## Adverts, posters and covers

Show one where it serves the sentence: a public advert in the street, a film poster, a DVD or Blu-ray cover, zoomed in
on its details. The owner, of a ban on them: "No its not. Remove this rule", and "You remove it from everywhere. I mean
every resource is important." The copyright review writes down a risk level for each, and that level never takes the
picture out.

## Timeline research

- Read `agent-context/base/research-protocol.md` to its last line before the first search.
- The research note is about one character. Sort it under these headings, each line with the full address of its page:
  `## Who the character is`, `## Events` (one section per event of the character's story, `## E1: season 1, <episode>:
  <what happens>`, in the order the work tells them), `## Other characters` (each bond, with the episodes that show it),
  `## Making of the part` (casting and writing, from the makers' and actors' own words), `## Readings`, `## Praise` and `## Criticism`.
- **`## Readings` holds at least four**: what critics, essays, the writers or the actor say about why the character is so, what a moment means,
  or which two sides of them fight, each with who says it, the moment it rests on and its source.
- **`## Who the character is` is the heart of the note**, longer than any event. Give it a line with a source and the moment that shows it
  for each of these, two or more where the sources hold them: their job and rank; where they come from; their family; how they act under
  pressure; how they speak and joke; what they want; what they believe; what they fear or regret; habits, tastes and things they carry;
  weaknesses; how they change from the first moment to the last; what the actor and the makers say the character is like. Look for them in
  character studies, interviews with the actor and the writers, and fan encyclopedias that name the episode. Write `none found, searched
  <where>` for one the sources do not hold. A note with fewer than twelve such lines is not finished: the script turns into a retelling.
- **`## Other characters` holds at least three bonds**, each with what each side feels, how it shows and how it changes.
- **Praise and criticism are real ones**: each with who said it, their words, the reason they give, the moment it is about, where and
  when, and its source. A verdict with no reason ("dull") cannot be discussed: read the whole review for the reason. Look for
  criticism as hard as for praise: critics' episode reviews, interviews with writers and actors, long reader
  discussions. When the sources hold no criticism of this character, say so in the note; the video then leaves part 6
  out.
- Write for each character of an event how old they are and how they look at that time of the story, one line for each part: the hair at the
  neck, at the sides and on top; the build; every piece of clothing, with its colour, and the army, country or trade it belongs to; and
  each special part of the body (a scar, a machine part, an opening) with the place where it sits, and the episode that shows it. Look in
  a transcript, the sale of the costume at an auction house, and the costume designer's interviews. The drawings are made from these lines.
- For every moment that may be drawn, copy what a transcript says of it: inside or outside, day or night, who stands where, who holds or
  wears each thing. ❌ "The boy touches the gun." ✅ "At night, in a room, he sits beside the man, reaches over the cigarettes and pulls the gun out."
- Write for each act of the character who decided it: the character, or somebody who gave the order, and what the character knew of it.
- Take what happens in an episode from a source that tells it, never from memory.
- A character of several versions has one research note, with the events under each version's own heading.
- The media are free photos and films of the actor in their own clothes and of the real places and things the story
  rests on (a telescope, a planet's photo from a space agency), the work's public adverts, posters and covers, and the
  stills and trailers its studio published, each listed with the moment it shows. Count
  the actor's free photos from different occasions
  first (`internal/covered-stories/README.md`). A character with no free photo of the actor is still told, over
  drawings and free photos of real places and things; the opening then shows a real photo of the thing they are known
  for.

## Event ranking

Rank by "Event ranking" of the who-is playbook. A turn that shows who the character is ranks above a famous scene in
which the character only stands by.

## Research enhancement

Follow "Research enhancement" of the who-is playbook. Mark every item that shows a thing of the work (a costume, a prop,
a model of a ship in a museum, a fan in costume) with `work's design`, so the copyright review judges it.

## Story

- Read the entertainment protocol, `agent-context/base/entertainment-protocol.md`, to its last line before you choose what the video or
  its parts tell.
- Before the outline, write the portrait: six to ten sentences on who the character is, as you would describe a friend to somebody who
  never met them, from `## Who the character is` alone, with no event in it. The outline is built from its sentences. Beside each stands
  the one short moment that shows it best.
- Under the portrait, write the discussion: three or four questions about the character that two people could argue over ("is he brave, or does
  he not care if he dies?"), and for each what speaks for one side, what for the other, from the note, and what we think. The outline gives
  each a place, beside the moment it is about.
- Write the outline by the parts above, with the seconds of each part, until they add up to 160 to 172. Every sentence of the portrait
  stands in this video or in the plan of the next part.
- Follow "Story events and images" and "Story technique" of the who-is playbook inside each part. The parts stand in
  their own order, so the video is not one time line: give each part its link to the one before ("And yet ...").
- Give the outline no `agenda` of years.
- Decide first whether the character needs several videos, and plan all of them ("A character in several parts").

## Scriptwriter

Follow "Scriptwriter" and "Script technique" of the who-is playbook for the ear, the links and no thrown facts. These
take the place of its rules on the person's life and works:

- The first words name the character and what they are known for. The rest of "The introduction" follows before any event.
- **Every line is about the actor or about the character, never about both, and a listener hears which.** One line may join them: the one
  that says who plays whom. After it, call the actor by their own name in every line about them, and open the first line that goes back to
  the character with the character's name. Never let "he" or "she" cross from one to the other, and never argue about the character with
  something the actor is. A viewer, of a video that mixed them: "I'm confused are you talking about the character or the actor? ... when you
  show the actor photo talk about the actor, and don't mix both". ❌ "Yet even the actor missed warmth in the captain. He never plays
  cards." ✅ "Ada Lund missed warmth in her own part, and told the writers so. Captain Voss never even sits down with her crew."
- Write five lines under `THREAD:`, and name the style in the script's title (``# Script: <character>, part 1 of 2 (style `<style>`), draft
  1``), so `mvs check-script` reads them:
  - `INTRODUCTION: work: "<words>" · actor: "<words>" · who: "<words>" · kind: "<words>"`, each part copied word for word from the script;
  - `STORY LINES: 11, 16-20`, the number of every line that tells what happens in the work. A line that says what the character is like,
    wants or means to somebody is none, also when it names an event in passing;
  - `DISCUSSION LINES: 7, 10-12`, the number of every line that analyses or weighs ("The video discusses the character"), at least a third of
    all lines together with the next ones, and none of them a story line;
  - `CRITICISM LINES: 21-25`, the lines that give the criticism and our answer to it, or `none` when the note holds no criticism;
  - `ACTOR LINES: 1, 20`, the number of every line about the actor, the one that says who plays whom included. Every other line is about the
    character, the others in the story or the work. The scene plan shows photos of the actor at these lines alone.
- Under each scene but the last write where its people are, one line for each place: `WHERE: <the place> · "<words>"`, the words copied from
  this scene that say who goes there and that they arrive. A scene that stays where the one before ended needs the place alone, and one
  that shows nobody in a place says `WHERE: nowhere`. When you cannot copy such words, the trip is missing from the script: write it as a
  story line, and pay for it with another one. Words of the introduction that only say who the character is are no trip.
- Before each story line, say or make clear which side of the character it shows. After it, say what it tells us about them.
- Say whose decision an act was, above all one people could hold against the character. What the character was ordered to do is told as an
  order, with who gave it; then say what the character made of it. ❌ "He takes a bomb along." ✅ "The general orders him to take a bomb
  along. He tells his team nothing of it."
- Say each name of the work in full the first time, with a word on who or what it is: a viewer may never have seen it.
- Say the praise and the readings as your own view, and the criticism as other people's.

## Fact critic

- Refuse as `major` an event, a bond or a quote the research note does not hold; praise or criticism with no line of the
  note behind it; criticism of the actor as a person; a video with praise alone while the note holds criticism; a line
  of the work's dialogue; and a sentence that gives away a turn before the spoiler screen. Judge praise and criticism
  over all planned parts of a character together, and refuse as `major` a fact two parts say, their introductions left out.
- Go through every act of the character in the script and write beside it who decided it, from the note. Refuse as `major` an ordered act a
  listener takes for the character's own idea, and first words that say the part's number.

## Script validation

Follow "Script validation" of the who-is playbook. The thread is one question about the character that the video answers
in "Where we stand".

## Copyright review

You are a reviewer who wrote none of these words and chose none of these pictures. This is an editorial estimate, no
lawyer's advice; say so at the head of your notes.

1. Read "Talking about a work" in `agent-context/styles/who-is-actor_long_15.md` and its "Copyright review" to their
   last lines, and answer that review's eight questions for each part of the video and for the whole.
2. Judge every planned picture, film and sound too, one line each: who made it, its licence, and whether it shows a thing
   of the work. A sound or a picture with no licence that allows reuse, and every piece of the work's music, is `HIGH`,
   whatever licence its page claims. A public advert, a poster or a cover needs no licence of its artwork: write its
   level, and it passes at any level ("Adverts, posters and covers"). A still or a clip of the work is
   `LOW TO MODERATE` when it keeps every condition of constitution rule 29, checked one by one against the words over
   it, and `HIGH` when it breaks one. Write beside it on what ground it may be used; a studio's trailer is no licence.
3. Give each part and each item one level. `VERY LOW`, `LOW`, `MODERATE` and `HIGH` are as that review says them.
   `LOW TO MODERATE` stands between: more of the story than a selective summary, yet far from retelling an episode; or a
   free photo in which a thing of the work (a costume, a prop) is seen while the photo is about something real (a museum,
   an event, a person).
4. `VERY LOW`, `LOW` and `LOW TO MODERATE` pass. A `MODERATE` or `HIGH` part or item is changed and judged again; one
   you cannot bring down is taken out.
5. Write the levels and the changes, and end with `Passed` or `Not passed`. The voice is made only after `Passed`.

A word, a picture, a film or a sound added or changed after `Passed` comes back to you before it is built.

## Script quality gate

Follow "Script quality gate" of the who-is playbook. The listener has never seen the work: every name, place and thing of it is
explained at its first word, and a line that only a fan understands is `hidden context`.

After part 2 of that step, and before you open the research note, do these five from the spoken words alone, and write each into the file.
Each failure is one fault, counted with the others:

- **Say of whom each line speaks**, reading one line at a time with the later ones covered: `actor`, `character`, `other` or `both`. Write the
  row. A line that is `both` and is not the one that says who plays whom, a line you had to guess, and a "he" or "she" that could be either
  is a fault of the kind `actor or character`: name the word that leaves it open.
- **Say what the introduction told you**, before the first line of the story: which work it is and what it is about, who plays the
  character, who the character is in it, and what kind of person. Quote the words for each. One you cannot quote is a fault of the kind
  `no introduction`. A name with a job ("plays Colonel Hale") says nothing of what kind of person that is.
- **Describe the character** to a friend in six sentences, with no event in them, and write beside each the line it comes from. When you
  cannot fill six, or your sentences only say what happened, the fault is `no character`: name what you still want to know about them.
- **Mark every line**: `C` when it says who the character is, how they act, what they want, how they stand to somebody or what we think of
  them; `S` when it tells what happens next in the work; `W` when it tells of the work, the actor or the making. A line that names an event only to say
  what the character is like is `C`. Write the row of letters and count them. More `S` than a third of all lines, or more than six `S`
  in a row, is a fault of the kind `retelling`: name the lines that go, and the side of the character that takes their place.
- **Say what the video thinks.** Write down each question about the character the words argue over, with the lines for one side, the lines for
  the other and where the video stands. Then give every line that says why, weighs or judges a second letter `D`, and count them. "We
  love him for that" with no reason is no `D`. These are faults of the kind `no discussion`: fewer `D` than a third of all lines; fewer than two
  questions argued over; a criticism told in under four lines with its answer, or without the moment that caused it, or answered with a
  liking and no reason; a moment of the story after which nobody says what it shows. The mend names the reading or the criticism of the note
  that goes in, and the line that goes out for it.

## Script entertainment

Follow "Script entertainment" of the who-is playbook. What can be lost is the character's, in the story. A moment is told slower only
as far as the copyright review allows: give it the words you changed about the work, and take back what it does not pass.

## Words rule check

Follow "Words rule check" of the who-is playbook, without its parts on marriages, deaths and `WORK:` lines. Refuse also
what "Fact critic" above refuses. Test the script's `INTRODUCTION:`, `STORY LINES:`, `DISCUSSION LINES:`, `CRITICISM LINES:` and `ACTOR LINES:`
lines against the words, never trust them: list each kind yourself, and refuse as `major` a line that mixes the actor and the character or
leaves open which one it means, a script that tells the story in more than a third of its lines, one that
discusses the character in fewer than a third ("The video discusses the character"), a criticism that is only named, an introduction that leaves out the work, the actor,
who the character is or what kind of person, a side of the character the note calls their main one that no part tells, and a script that
`mvs check-script` calls too short. A fix never makes the video shorter than 160 seconds: what goes out makes room for something else about the
character.

## Voice

Follow "Voice" of the who-is playbook: its narrator, no moods, its voice and take. The background music is made for the
video in the feeling of the story and never copies or quotes the work's music.

## Scene plan

- Follow "Scene plan" of the who-is playbook, with its ways to choose a tool, a move and a caption.
- **Show a photo of the actor only while the voice speaks of the actor**, at the script's `ACTOR LINES:`, and take it off at the first word
  about the character. At every line about the character show the character: a drawing of the moment or of the trait the line names, or a
  real thing of their world. Write `actor`, `character` or `other` beside each line, and the same word beside its picture: the two agree. Never
  fill a line about the character with a photo of the actor because no drawing is there: order the drawing. When good photos of the actor are
  left over, leave them out, or send the script back for a true line about the actor. The closing question's photo is no exception: a
  question about the character stands over the character. ❌ "Why does she keep her distance?" over the actress at a festival.
- The actor's photo is never captioned with the character's name as if it showed the role: the caption names the actor,
  or the voice says who played the part.
- A fan photo of the actor is used only when nobody else in it is cut in half and no stranger's hand or arm lies on the
  actor: take another photo, and never paint the person out. Refuse such a photo as `major`.
- A moment of the story is drawn. Order a drawing for it, by "Draw sketches".

## Words against plan

Follow "Words against plan" of the who-is playbook. Read each line's words before you look at its picture, and write of whom the words speak;
then write whom the picture shows. Send back as `major` every line about the character with a photo of the actor on screen, also one left over
from the line before, and every line about the actor over a drawing of the character. A picture or a film you add here goes back to the copyright
reviewer, and so does the sketch list with each drawing's description: no drawing is made before the reviewer wrote
`Passed` under them.

## Draw sketches

Follow "Draw sketches" of the who-is playbook and `agent-context/base/picture-protocol.md`, with these for a character:

- Every drawing is a page of a 1950s picture book in flat gouache, the look `picture-book`, drawn with the image model Z-Image,
  unless the owner names another look or model. It takes the place of realistic pencil and watercolour, of which a viewer said: "stylize
  them more, less fidelity more style". Simple shapes, few details, flat bright colours: ❌ folds, fabric and hair as in a photo. Keep it
  bright: name daylight, pale walls or a clear sky in the prompt, also for a sad moment. ❌ Black charcoal in deep shadow, which makes a
  video that informs feel cynical.
  A free photo still comes first: draw only a moment no free photo holds, and only an interesting one.
- Set each drawing in the world of the story: say in the prompt's first sentence where it is ("on board a starship"), and name one
  thing of that place that shows. ❌ A captain's card game that a viewer takes for a flat.
- When the words name the ship or another thing the series is known by, look first for a free photo of the real filming model or prop
  in a museum, and send it to the copyright review ("Research enhancement"). Only when none passes, build your own ("Design"). ❌ An
  invented ship under the real ship's name.
- A character with no free picture is drawn, so they are never missing from their own video. Draw them seen from behind
  or so that no face shows, at the moment of the story, with the signs a viewer knows them by drawn in your own design
  (a captain alone at a window of stars), never a uniform the work invented, its ship, emblem, creature or make-up, and never the
  actor's face. The field clothes of a real army are drawn with the pieces the source lists, without the work's patches, and with one sign
  of the country: an American soldier is one at a glance.
- A thing drawn more than once (a bomb, a weapon, a ship) gets one written look, copied into every prompt that draws it,
  and its drawings are laid side by side before the critics see them (constitution rule 40).
- Every person of the story you draw gets a written look too, as the protocol's part 4 says, before the first prompt: write it into the
  project's `drawnCast` from the note's lines, with the source of each part, and `cast` and `told` into every drawing. The build refuses a
  drawing without them.
- A drawing never follows a shot of the work.
- Ask its picture critic the protocol's third question too: does it show a design a viewer would know as the work's
  own? When yes, draw again.

## Scene designer

Follow "Scene designer" of the who-is playbook.

## Scene review

Follow "Scene review" of the who-is playbook, without its checks on a death, a year line and `film_reel`. Refuse as
`major` also: a start intro with an invented thing in the place of the real one, or a new one with no record of the search for the real thing
("The start intro"), a cut-out that looks pasted on (a bright rim, a rest of the museum, light from another side than the scene's), a new intro
whose parts come in at the same time or touch when they stand ("The start intro"), a video that
ends before 2:40, a photo of the actor on screen while the voice speaks of the character, or words that leave open which of the two they mean (go
through the stills one by one, and write beside each whom the picture shows and whom the words speak of), a character who is in no picture, a work's own design on a drawing (a thing the series is known by, built as
"Design" says, is none), a thing the series is known by that a viewer does not recognise, an invented ship or
thing under the name of the real one while a free photo of the real one passed the copyright review, a drawing in another look than
`picture-book` or with a photo's detail in clothes and hair, a drawing that is dark all over or whose place a viewer cannot name, one thing (a bomb, a weapon, a ship) or one person drawn in two looks, a person or a hand of another age than the story's, a
pose nobody would take there (lay all drawings of each person side by side, at full size), a soldier a viewer takes for another country's, a
haircut that differs between two drawings of one time of the story, a thing in another place or hand than the transcript has it, a special part of a body
(an opening, a scar, a machine part) in another place than the work has it, no spoiler screen before the first turn told, and a bond told while only one of the two is shown or named
on screen.
