# Playbook: who is XXX

Fits: a video that tells the viewer who an interesting public figure is (XXX stands for the person's name) and how
they became who they are, like a short biography. Not for a news event about the person (`news-report`). The style
`who-is-place` tells the same of an interesting place: what it is and how it became that. That style replaces the
parts of this file that speak of a person with parts of its own.

The person is named in the request. When the request names nobody, the agent suggests five people, each with one
line on why now (in the news, a date, a surprising story), and the owner picks one. The person is asked or suggested
again for every video.

Every video of this playbook is made by its workflow (`who-is.workflow.json`), in sixteen steps: timeline research,
the event ranking, research enhancement, the story, the scriptwriter, the script validation (you check and mend the script as
a whole: it flows and sounds like a story), the script quality gate (a subagent hears whether every line is led to and explained),
the script entertainment (one subagent makes the script a pleasure to hear, a second one criticizes it twice), the words rule check,
the voice, the scene plan,
the words-against-plan check, drawing the sketches, the scene designer, your own look and assembly. Every fault is caught
at the earliest step that can see it: a fault of the words before the voice is made, a picture held too long by the
build's own scene check, and only what needs the built frames by your own look at the end. A fault found only on
the built video costs a whole build. The owner, after a Short went through twenty builds: "Why you are so slow ...
make long term fixes ... So we next time we will be faster for next video." You do every step yourself, one after the other, each
reading what the steps before it wrote (the step's `reads` in the printed workflow); only the critics are played by a
subagent. The voice comes before the scene plan, so the plan is made from the real seconds of every sentence, and no
sketch is drawn before the plan that orders it is checked against the words. The order is not a waterfall for media:
every step after the research enhancement that finds a picture or a clip missing searches and fetches it itself
("Fetch a missing picture the moment a step finds it missing", below). What each step is told is under its own
heading in this file. `mvs workflow --playbook who-is` prints the steps.

Styles:

- `who-is-actor`: a tall YouTube Short of up to three minutes, in eight parts.
- `who-is-politician`: the same for a politician; empty until the first politician video.
- `who-is-singer`: the same for a singer or a band: the stage bar opening, the life on sliding photos, the songs on a
  wall of records, each hung as the record award it earned.
- `who-is-place`: a tall YouTube Short about one interesting place, in eight parts, with a type for each kind of
  place.
- `who-is-place_long_15`: a wide video of 13 to 15 minutes about one interesting place, told in chapters from a looped
  research of its events.
- `quotation`: a tall YouTube Short that opens on one thing a person really said, which quotation sites do not list,
  then tells the story behind the words and the person they open, after a quote hunt before the timeline research.
- `who-is-actor_long_15`: a wide video of 13 to 15 minutes about one actor, the life told in chapters and the works
  that made the actor discussed one by one, with a copyright review of every part about a work.

A project of this playbook names its style in `videoStyle` (`"videoStyle": "who-is-actor"`), beside `playbook`. The build
refuses one without it, since it checks there which parts every video of that style keeps.

## Every video

Every video of this playbook:

- Opens on the person's face, moving from the first second, with what they are best known for and the most surprising
  true fact about them. It never asks who: the owner's words, "Never ask who, fuck who, don't ask who", and "the video is the
  answer of who, so we don't ask who."
- Hooks the viewer with what the person is best known for (an actor's most famous role, a singer's biggest song),
  named and shown in the first seconds, so a viewer who knows only that recognises them. The owner: "this person for
  me is only known from Batman. So it ... can be used as a hook to people remember or recognize this person."
- Tells the life in time order after the opening, each part saying its year and place.
- Is told by one narrator voice over photos; no host on screen. Public voices and interviews of the person may be
  inserted between the narrator's lines (below).
- Is in English.
- Ends on what the person left behind (their work, what people still use or watch) and one question to the viewer.

Anti-patterns, never in any video of this playbook:

- **Never humiliate the person.** The owner's words: "The anti-pattern is not to humiliate people. You humiliate
  this person when you said he was the son of fisherman."

# For every worker of every style

Each style of this playbook adds only what is its own (its format, the person's world); everything below holds for
every style, and a style never repeats it. **Why:** the owner: "anything in the style that should be in the
concept to be moved to the concept ... so we don't need to repeat the same rules in the next style".

## Every worker

- One narrator voice tells the whole video, in English. No host and no talking face on screen. **Why:** the owner:
  "let's use narrator voice, no talking host, and English only".
- Facts only, each from the research note (the research step). Never an invented fact, quote, date or number
  about a real person.
- Every picture of the person or of a real place is a photo, its source and licence kept for the description
  (never credited on the video).
- **Fetch a missing picture the moment a step finds it missing.** When you plan, check, draw or review and a sentence
  or a scene needs a picture or a clip that the usable media does not hold (a person it names, a place, a work, the
  moment of a year), search the internet for it at once, by the research protocol and the way "Research enhancement"
  says: the same sources, a
  licence that allows reuse, one line on what it really shows. Download it into the request's `resources/` (in a Studio
  project, its `media/`), add it to the usable media with its credit, and go on with it. A real photo or clip always
  beats a drawing: draw only after this search found nothing, and write the searches (the words and the sites) beside
  the sketch you order. **Why:** the owner: "when planning the script and the scenes, maybe missing resource is
  needing, like image or video ... it should automatically search and fetch them. Because I prefer them much more from
  drawing them in local model. Real images are much more preferable." And: "So it's not a waterfall."
- **Every video about a person shows a film of that person when one exists that may legally be used.** The owner: "Try to
  embed videos from the main character", and "find videos clips that are legal embedd in our videos, its part of the
  concept". Search it before the photos ("Research enhancement"), give it a sentence of its own ("Story events and
  images"), and credit it like every other resource. The build refuses a video that leaves a found one out.
- Public voices and interviews are allowed. The owner: "I will allow to put some public voices or interview or
  anything. It would be nice if we found something and insert them, like sound or short interview, to make the video
  more alive." Each one is legal and credited like every other resource (the rule above).
  Choose the passage for what it gives the viewer. Read or listen to the whole recording first, write down three
  passages with what each one tells, and take the one that says a belief, a lesson or a turning point of the life and
  follows from what the video just told. A friendly remark or an anecdote with no point is never taken. **Why:** a
  clip about being invited to dinner was introduced well, and the owner: "the video itself ... it's basically saying
  nothing. It's not enough content ... find a section where it can be useful".
  A life also keeps one quotation of the person in their own words, on screen as a quote with its story: the owner
  asked of a video without one, "Was there any quotation from him?" When the video is too long, cut elsewhere. It
  is a quotation worth quoting (constitution rule 43). Search the person's interviews, books and speeches for it
  until you find words with a belief, a wish, a lesson or a turning point, and write no quotation when none is found.
  To use one, save its sound as a file of the request's `resources/` (`.m4a`, `.mp3`, `.wav` or `.ogg`), and write
  the exact words heard in each cut you want, with their start and end seconds, in the request's Scriptwriter section.
  The scriptwriter gives that line `recording: resource:<file>@<from>-<to>` (at most 20 s), and the program plays the
  cut in place of the narrator.
- Never use a resource that is not legal, and collect every resource the video uses (its source, author and licence)
  for the description when the video is published (the constitution's rule 29). A still or a clip of a film under
  copyright is shown only as a quotation, as that rule says; else a free photo of the same people (a premiere, a
  festival) is used. **Why:** the owner: "never
  use non-legal resources and also collect all used resources to be used in the detail of the video when it's
  published."
- No icons and no library pictures (the 3D objects): every picture is a photo of the person, a place or a thing of
  their story. **Why:** the owner, of a draft with library objects: "the icons that are used are very ugly. We will not
  use them in this style."

## The parts of the video

- A year line runs across the top of the whole video, from the oldest year to the newest. Its marker moves on to the
  year of each scene as the story goes, so the viewer always sees where in the life they are.
- The opening shows the person's face, filling the frame, from its first second, and moves in every animation (the
  constitution's rules 18 and 27). Never a title card. **Why:** the owner, of a draft that opened on a title card with
  no photo of the actor for 20 seconds: "the most boring PowerPoint slide ... We are speaking about someone that we
  didn't show his face in the introduction."
- The video starts with the photo of the person. The owner's words: "We start the scene with the photo. I mean we pick
  the photo for the start of the scene that is the most recent known photo for the character." The photo to look for
  is a close-up portrait, head and shoulders: a tall photo, the face large and sharp in its upper half, looking at or
  near the camera, calm, on a plain dark or blurred background with nothing else that draws the eye, big enough to fill
  the tall frame. Of several such photos, the newest wins. The newest photos after it may follow in the same opening,
  one after another, each moving (`spotlight_photo` with `photos`, one photo to a sentence): the owner, of a person's
  four newest photos: "You can use all of them in animated way". A photo used there is not used again later (rule 28).
- The eight parts, in this order:
  1. **Hook** (the first 3 seconds): what the person is best known for and the most surprising true fact, over the
     best photo of the person. Never a question that asks who.
  2. **Who they are now**: what the person does today, with name, born year and place.
  3. **Where it started**: childhood or origin, with the place and the year.
  4. **The turning point**: how and when the big thing began.
  5. **How they grew**: the character, a failure and what the person did next.
  6. **Surprising facts** have no scene of their own: tell each where it happened in the story, as the reason, the
     obstacle or the result of an event. A fact that fits nowhere stays out.
  7. **Honour**: what the world gave the person, told as the answer to what they wanted, in two or three sentences,
     with one person's praise and the moment it speaks of, each from the research note. **Why:** the owner: "find aspect of his life or work to honor it, to honor
     contribution ... as it's an important person that we picked."
  8. **Ending**: what the person left behind, and one question to the viewer for the comments. Its title and words
     never rank a person's worth ("why he matters", "an important man"): every person matters. **Why:** the owner, of
     an ending titled "Why he matters": "Every human is matter".
     The question has its own last scene: a pause of about 1.5 seconds with no words over a new photo of the person (the
     last good photo of them, not used before in the video), then the question alone. Never ask it in the scene that
     tells the death or the legacy, right after it. The build refuses a who-is video whose last scene holds other words
     or asks at once. The owner: "The last question should have some time before it ... you say the main character is
     dead and then you ask directly ... that doesn't look right at least show a new photo from him last known good
     photo from him ... just make a new scene and ask what you your favorite for him".
     That photo is a `depth_photo` scene in every style and type: the background blurs, darkens and drifts back while the
     person, cut out of the same photo, comes forward (`pop` in the pause). Take a photo whose clothes stand out from the
     background. The build refuses another tool there (`closing_question_tool`); a new version of a finished video keeps the
     ending it has. The owner: "I like this effect on the last image. Somehow the background is blurred", "I want the depth
     photo to be always used at the last scene", and, of an actor's video that ended on a plain photo, "make it the default".

## A video of one angle

A video of one angle tells one narrow story of its subject: how one song was made, one friendship, one night. It is any row of the
subject's `video-plan.md` (the entertainment protocol) except the one that tells the whole life. In such a video these parts take the place of the eight parts above, the year line, the time order, the three
best-known works with their `WORK:` lines, the honour, the biggest wins and the `must` events:

1. the opening: the subject's face, what they are best known for in a few words, and the strongest true fact of this story. Where the story
   is about that very work, the fact alone does both. The first sentence names the subject, which here takes the place of the order in
   "Scriptwriter". Word the best-known part anew in each video of the subject. ❌ "You know her from Harbour Lights." in every video.
   ✅ "Ada Lund, who sang Harbour Lights, sang her last concert with a broken rib.";
2. who the subject is, for a viewer who has never heard of them: two to four sentences, worded as in no other video of them, that say what
   they did, name a best-known work with what it is about, and say why people knew them;
3. the story of the angle, in the order that tells it best, its strongest moment told slowly;
4. what it says about the subject, or the answer to its question;
5. the closing question, in its own scene.

The research and the event ranking are done for the angle: an event is scored by what it gives this story, and one that gives it nothing
is left out, however famous it is. A death, a child, an award or a work the story does not touch is not told, and no critic asks for it. One
the story does touch is told by every rule of this file.

The style keeps its look, its opening design, its voice and music, and its closing question. A part a style asks of every video to tell the
life, the works, the honours or the death (a time rail, a strip of roles, a wall of records, a memorial) is used only where this story
touches it, and no review refuses the video for leaving it out. A style made for one story, such as `quotation`, keeps the parts of its own,
and introduces its subject as point 2 says.
Everything else of this playbook holds.

## Event ranking

- Give every event of the research note a score from 0 to 10 for how interesting it is to a viewer who knows the
  subject by name only. The owner: "This step should rank the event ... How interesting is an event between 0 and 10."
- Score the story the event can be told as, never how important it was for the career or how famous it is:
  - 9 or 10: the viewer tells it to somebody else the same day.
  - 7 or 8: somebody decides, loses, risks or turns something round, and the note says what came of it.
  - 4 to 6: worth a sentence on the way to a better event.
  - 1 to 3: a date, a title or an honour with nothing that happens in it.
  - 0: marked "not to be told" in the note.
- A personal story scores above a career fact that is as well documented. The owner: "This is what is interesting for
  the people more than uninteresting fact."
- Compare each event with the ones beside it in the finished list, and correct the scores until you would tell a higher
  one before a lower one. When most events have the same score, the list ranks nothing: score them again.
- Write `must` beside an event the video tells whatever its score: what the subject is best known for, the biggest wins,
  the children, and a death in the close family with its cause. Mark nothing else `must`: a list where most events are `must` leaves
  the story nothing to choose.
- Write one line for every event of the note, the dull ones too, the highest score first: its id, its score, `must` where it holds, and one sentence of
  at most 20 words that says why a viewer would listen. In a note without ids, the first event is E1, the second E2, and you
  write each event's heading beside its id. Add no fact the note does not hold.
- Tell one thing in that sentence, the one a viewer would listen for, from one place of the note. Never join two places of the
  note with a word of your own such as "because", "so", "exactly" or "days before": that word is a new fact. ❌ "The wedding was
  not legal, so they married again at a restaurant", for a note that puts the restaurant two weeks before the wedding.
- When the note tells of somebody else's life, work or office, say whose it is. ❌ "She played in a film written from her own
  life", for a film its writer took from the writer's own life.
- When the list is written, read the note's events again and check every sentence of the list, one after the other, not only
  those you doubt: who, what, when and why are as the note says them. Correct each one that says more.

## Story events and images

These hold for the story step in every style of this playbook.

- Choose events by the ranking, and tell each one from its lines in the research note, never from the ranking's sentence.
- Take the `must` events first, then the events with the highest scores, until a Short has at most 12 and each has about two
  spoken lines. Never fill the length with events: the words that lead from one event to the next need room too. The events with
  the lowest scores are left out. Then put the chosen events in the order the style tells them.
- Before you write a scene, write the chain of all chosen events into the story file, one line for each step: `E2 -> E4 · <who did
  the second thing, and what of the first made them do it> · "<the note's own words that say so>"`. Where you cannot fill the
  middle part, open the source again and search for the step between, since a short note often left it out. When there is none,
  take one of the two events out, or put it where something leads to it. ❌ "The guard gave him his keys back. The guard's wife had
  cried." ✅ The source, opened again, holds the guard's reason ("I locked you in to save your life"), and the scene stands on it.
- For each scene write the story in a few plain sentences: what happens, what it changes, and what it leaves open for the
  next scene. The scriptwriter turns these sentences into the spoken words, so a scene that only names its events is not
  finished.
- Before you tell a scene, copy the facts it tells from the events' lines in the research note, in the note's words. The story
  says only what the copied facts say: what somebody felt, wanted or told somebody else stands in the note, or it stays out.
  Wrong: "Her father was proud", when the note says only that her father came to the play.
- Write out everything the scriptwriter needs, the choosing and the thread too, since that step sees only what stands in the
  file. Then read the written story again beside each rule of the step, and change each place that breaks one.
- Look at each image before you select it. Select the images of each scene from the usable media, in the order the scene needs them: the file, its line on what it
  really shows, and the event it is for. Give each scene the best image of every event it tells, and one in reserve. An
  image is selected for one scene only, within the budget of its shoot.
- A photo of the subject was taken within ten years of the year its scene tells, as long as such a photo was found: never a
  photo of 1990 for an event of 2006 when there is one of 2009.
- Between two events of the same score, take the one with the better image.
- Give every film and sound of the person that the research found its place: the event it shows or speaks of, with the seconds
  you take. When no chosen event fits a film, add one true sentence of the note that it shows and that belongs to the story, or
  send the search back for another film. Never leave the film out because no sentence speaks of it yet, and never play it at
  words it does not show. ✅ A film of an actor's band stands at the sentence on the band. ❌ The same film stands at a sentence
  on one of his roles.

## Story technique

These hold for the story step in every style of this playbook. A list of true facts is no story. The owner: "it's not
entertaining to hear fact without this fact embedded in big story." Work through these in order, and write the result of
each into the outline:

1. **Join the events with "but" or "so".** Write the chosen events one under the other, and between each two the word that
   joins them: `but` when the second gets in the way of the first, `so` when the first brings the second about. Where only
   "and then" fits, look in the research note for what really led there. When the note has nothing, tell the event inside
   one it does belong to, or take it out. Never make up a cause.
2. **Give every event a turn.** Write beside it what it changes for the subject, from what to what ("unknown, to known in
   every home"). An event that ends where it began only informs: take it out, and put the one fact the story needs from it
   into an event that turns.
3. **Give every fact a job**, and write the job beside it: the thing in the way, the reason somebody acts, what can be
   lost, or what came of it. A fact with no job stays out, however true it is.
4. **Show the choice before the outcome.** First the trouble or the question, then the fact that answers it. At the
   turning point, say first what the person could have done and what could be lost, then what they did, then what came of
   it. Take both sides from the research note; when the note holds no choice, show the thing in the way. ❌ "She turned
   the job down and later took it." ✅ "The job had no pay yet. So she said no." In every story, look for a turn that
   nearly went the other way, and tell it with "if" when the sources hold one (constitution rule 1).
5. **Let something come back.** Take one person, wish, thing or sentence from early in the story, and find where the note
   brings it back, changed, near the end.
6. **Plan each change of scene as a pair**: the thing the last sentence leaves open, and the same thing in the first
   sentence of the next scene.
7. **Tell your best moment slowly.** Take the event with the highest score and tell it step by step, in at least four
   short sentences: where the person is, what they did, what happened then, how it ended. Pay for it with the events that
   score lowest. ❌ "A fall ended her act." ✅ The four steps, one sentence each.

❌ "In nineteen sixty she joined a circus. In nineteen sixty-two she married Paul. In nineteen sixty-five she fell." ✅ She
joined a circus to fly, but only men flew there. So she trained at night with Paul, who caught her, and she married him.
Then, one evening, he did not catch her. The facts are the same, and each one now has a job.

## Story

- Read the entertainment protocol, `agent-context/base/entertainment-protocol.md`, to its last line before you choose what the video
  tells. When the subject has other videos, made or planned, read its `video-plan.md` too, and tell this video's angle alone, by the parts
  of "A video of one angle". What this part says below of the eight parts, the works, the years and the `agenda` then does not hold.
- There is no separate content step: you read the ranked events, the research note, the usable media and the gap list
  yourself and write the story from them. Give the story: where and when it started, the turning point and how it happened, how the person grew
  (character, habits, a failure and what came next), and the most surprising facts. Every fact is from the note.
- The owner's rule, in the owner's words: "I prefer more detail, and only the major facts if the length of the video
  is limiting the time of the detail. Especially for personal things like marriage or divorce or any other personal
  thing." And: "Personal aspect, personal scandal, personal motivation, personal stuff. This is what is interesting for
  the people more than uninteresting fact. So if you have to decide to use the time between a fact or a story, try to
  choose the story. We would like to have a nice balance with the focus on the interesting aspect of the main
  character." Wrong: "That year he married." and "Years later they parted."
- Beside each scene's year and place, list the events of the note it tells, by their ids, so the scriptwriter and the
  fact critic can check each sentence against them.
- A scene you plan whose events have no usable picture gets one now: search and fetch it ("Fetch a missing picture the
  moment a step finds it missing"), and only when nothing is found keep the event on the gap list.
- A scene's `kind` is a first guess at its tool. The scene plan chooses the tool after the voice exists.
- Plan the eight parts above as scenes, in that order; part 6 has no scene, part 8 two (what the person left behind,
  then the question's own scene), every other part one.
- Plan the three best-known works into these parts, each with two or three sentences of its own (the "Scriptwriter" part says what
  they tell), and write beside each which event of the life it belongs to.
- Give the most time to parts 3, 4 and 5, the life story: about 30 seconds each. The hook stays under 5 seconds, the
  ending about 15 seconds.
- Name the year and the place of every scene from part 3 on, so the life is told in time order.
- No agenda scene: the hook leads straight into part 2.
- Give the outline an `agenda` whose `stops` are the years of the life, oldest first (3 to 5 stops, each a year such as
  "1933" and the scenes it covers). The last stop is the year the person died, or this year for a living person, and
  covers the ending scene. **Why:** a year line ended at 2000 for an actor who died in 2026, and the owner: "Time line
  end before he dies". The program draws them as the year line at the top, and its marker moves on with
  the scenes.
- The hook's `opening_image` is the best photo of the person's face, from the request's resources. Put every portrait
  you have side by side and take the one where the face is large, the eyes look at the viewer, the mouth is closed and
  calm, and nothing behind draws the eye. A wider photo of that kind is cropped tall around head and shoulders.

## Script technique

These hold for the script step in every style of this playbook: how you lead from one sentence and one scene to the next, and
how you build a fact into the story.

- Under `THREAD:` the script file holds three lines. `PEAK: <event id>` names the event told step by step ("Story
  technique", step 7), and each of its lines names that id as its source. `CHOICE: "<what could be lost, as spoken>"`
  quotes the words said before the outcome, or reads `CHOICE: none in the note` (step 4). `IF: "<the sentence as
  spoken>"` quotes the "what if" (constitution rule 1), or reads `IF: no source holds such a turn`: look for one in
  every script, and use it when the sources hold it.
- Open a sentence on what the one before ended on, and end it on what is new. The next sentence takes that up. ❌ "She
  bought a boat. A storm sank the harbour's fleet that winter." ✅ "She bought a boat. The boat was three months old when a
  storm sank it."
- Choose the link by what the two sentences are to each other. A cause: "That is why", "Because of that". Something in the
  way: "But", "Still". A question the sentence before raised: answer it. The same person going on: say why he or she goes on.
- Put a fact inside what somebody does, never in a sentence of its own. ❌ "The bridge was forty metres high. He worked there
  as a painter." ✅ "He painted the bridge from a rope, forty metres above the water."
- After two or three sentences of what happened, say in one what it meant to the subject, in the research note's words or
  facts.
- Stay with a death before you go on. Say who the person was to the subject, what happened, and what it did to the subject, in
  the subject's own words when the note holds them. Only then does the next event come. ❌ "But Ava was stillborn on Christmas
  Eve that year. The grief was too much for the couple, and they broke up." while the note holds his own answer on being a
  father ("I miss it."). The owner: "What with then doughter eva? Its broken script".
- Say a death in words every listener understands the first time, and say why the person died, as far as the note holds it.
  Say "died", never a medical or a softer word that leaves the listener asking what happened (`script.md`, "Say what every
  unfamiliar word does"). When no source gives the reason, say what is known of how it happened, and never a circumstance that
  sounds like a reason and is none. ❌ "But Ava was stillborn at eight months, on Christmas Eve." (eight months is no reason to
  die, and "stillborn" is not understood) ✅ "But Ava died in her mother's womb, about a month before she was due."
  The owner: "I don't understand that his daughter died. Why? ... born in eight months, it's not a reason that it must die.
  So just say it died ... just say the reason, that people understand."
- Tell a death by suicide plainly and once: "He died by suicide." That word is the whole cause, and this goes before the rule
  above on how it happened. Never "committed suicide" or a softer word, never how it was done or who found the person, never one
  thing (money, work, a parting) as the reason or told right before it so that it sounds like the reason, never a way out or a
  surprise twist, and never in the opening or the closing question. Lead to it with the last good thing the person did or with
  what the family said, and say after it what the person left behind for others. Leave out what the family or friends think they
  should have done or seen, and which help was offered or refused. A critic asks for no more cause than this and refuses as
  `major` a script that says more.
- Lead over a change of scene with two sentences: the last one ends on a thing that is still open, and the first one of the
  next scene names that thing. ❌ "He never sent the letter. In nineteen eighty he moved to Rome." ✅ "He never sent the
  letter. It was still in his coat when he moved to Rome in nineteen eighty."
- Over a jump of years, say what lasted or what had changed meanwhile.
- Never begin two sentences in a row with a year or a time.
- When the person already has a finished video, or several are ordered together, read the spoken words of each one first (its
  sample in `studio/samples/`), and write down how each says who the person is, leads into the story and closes. Then say these
  three with other words, and describe the person by another fact of the research note, one that fits this story (constitution
  rule 35). ❌ "the star of The Lighthouse" in every video of one actress. ✅ In the video on her poor years "who had cleaned hotel
  rooms until then", in the one on her voice "who sang before she acted".

## Script validation

You do this step yourself on the finished script, before the words rule check and before any voice is made. The usual fault, in
nearly every script so far: true facts thrown one after the other, with nothing between them. The owner: "I want them
before building the video because this mistake happen all the time ... It seems like all workers ignore it." The checks
before looked at single sentences. You look at the whole.

**1. Read it as a viewer.** Read all the spoken words once, aloud and without stopping. Mark each place where you ask "why
do you tell me this now?" or could stop watching. Then read them again one sentence at a time, the later ones covered, and write
beside each what somebody who never heard of this person now believes happened. Where you need a later sentence or the research
note for that, the words are missing it: say what happened first, and what it meant after.

**2. Go through the checklist**, and write each answer down:

- The thread, in one sentence: what the subject wanted, what stood in the way, what it cost. When the words do not tell one,
  find it in the research note.
- The thread in the words: which spoken words tell the viewer what the subject wanted, and which words near the end come back
  to it? A thread that stands only in the `thread` field is not told. Go through the events of the note's last years one by
  one, those after a death too, and write beside each the person, wish or thing of the first scenes it answers. The strongest
  pair is how the thread comes back. A family or a work that is only named again answers nothing.
- For every spoken sentence but the first: which words of the sentence before does it take up, and how? One of these:
  - `cause`: the sentence before brings this one about. Write after it, in the script file, who wanted, feared, got or lost what,
    and quote the spoken words that say it: `· because: she feared "a week to sell it"`. The words stand in this line or the one
    before. When you can quote none, the viewer hears two events and not why the first made the second: say the step between
    them, from the note. ❌ "Her landlord heard the piano. So she moved to Vienna." (what has the landlord to do with Vienna?) ✅
    "Her landlord heard the piano, and gave her a week to sell it. So she moved to her aunt in Vienna, who had room for it."
    The owner, of such a jump: "No relationship between the broken teeth and going to usa";
  - `question`: the sentence before makes the viewer ask, and this one answers;
  - `contrast`: this one goes against the sentence before, as the facts do, and the listener hears it by a word of the sentence
    itself ("but", "still", "only", "never");
  - `goes_on`: the same person or thing goes on, for a reason the viewer knows. Never at the first sentence of a scene, where it is
    a jump: the person's name alone leads nowhere. ❌ "The fire haunted Ann all her life." New scene: "Ann joined the navy." ✅
    "The fire haunted Ann all her life. She could not stay in the town where it had burned, so at eighteen she joined the navy."
  `goes_on` is the weakest link: after two in a row, the next line has a cause, a question or a contrast, or one of the
  three goes.
  A year, "then", "later" or "also" is none of them. Nor is a word that both sentences hold with another meaning ("her own
  belief", then "his own car"): the thing itself must go on. A sentence you could swap with its neighbour is a thrown fact.
- For every change of scene: what does the last sentence leave open, and does the first sentence of the next scene take up
  that very thing?
- For every scene: what does it turn for the subject, from what to what? A scene that ends where it began only informs.
- For every fact: what is its job? It is in the way, it is a reason, it can be lost, or it came of something.
- For every sentence, with its line of the research note open beside it: does it say more than that line says? Look at each word
  that says how much, how often, how sure or who ("always", "everyone", "refused", "the first", "because", "nobody"), and take the
  weaker word the source holds.
- For every sentence that gives somebody's words or thoughts: does it, or the sentence before it, say when they were said and to
  whom? For every "he", "she", "they", "it", "this" and "that": which person or thing does a listener take it for, and is it the
  right one?
- For every death: do the words say plainly that the person died, and why ("Script technique")?

Then run `mvs check-script <the script file>`. It counts what a program can count: the thread, peak, choice, turn and open
lines, a source for every line, link words that do not stand in the line before, a `cause` with no `because:`, sentences over 15 words, two lines in a row
that open on a time, three `goes_on` links in a row, a scene that opens with one, a contrast no word says, more than 12 events in a
Short, the length, and each line that another finished video of the same person
says too. Mend until it names nothing. **Why:** 13 rounds of the words rule check on two scripts found 67 broken rules, and 41 were
of four kinds: a claim stronger than its source (17), what a program can count (11), reported words with no word on when they
were said (7) and a pointing word with nothing to point at (6). Each round cost a fresh checker's whole reading.

**3. Mend every fault**, with the smallest change that works, in this order: turn the sentence round, so it opens on what the
one before ended on; write the real link in the words, from the research note; put the fact inside what somebody does in the
sentence beside it; take the fact out, and give its words to the events that stay. When the thread does not come back near the
end, tell the event of the note that brings it back in one short sentence, in one of the last two scenes before the closing
question, and pay for its words with the event that has the lowest score and is not marked `must`. Never write a link the note
does not hold: "so" and "because" are facts too. Keep every rule of the style, its length and its parts included.

**4. Read the whole again**, from the first word, and go back to 2 until no sentence is without its link.

**The quality gate.** Write into the project, and into the script file where there is no project yet:

- `thread`, beside the project's name: the thread in one sentence.
- `turn`, on every scene with spoken words but the closing question's: what it turns, from what to what.
- `link`, on every spoken animation but the first of the video and the closing question:
  `{"kind": "cause", "picksUp": "a storm sank it"}`. `picksUp` is copied word for word from the spoken line right before,
  across a change of scene too: the words this line takes up.

The build refuses a video of this playbook without them. When words change later (a critic's fix, the reworded second version
of an upload), do this step again on the changed lines and the line after each. Write `script-validation.md`: the thread, the
spoken words that begin it and the spoken words that come back to it, both copied word for word, then one line for each fault
you found: the scene, the old words, what was wrong, the new words.

## Scriptwriter

- The video's first words name what the person is best known for: an actor by his most famous role ("Captain
  Jean-Luc Picard of Star Trek"), a singer by her biggest song. The owner: "You start the video for the character with
  what the character is known for. I mean the spoken text ... Like Captain Picard, Captain I don't know, what is the
  most contribution for this character." Never ask who: the owner's words, "Never ask who, fuck who, don't ask who."
  The opening names the role, gives the surprising fact, then the name; a question, when there is one, asks what the
  video tells (how or why), never who. Good: "You know him as Captain Jean-Luc Picard of Star Trek. In nineteen
  eighty-seven, a newspaper called the man who got the part an unknown British Shakespearean actor. His name was
  Patrick Stewart." Bad: "Who was Patrick Stewart?" and "But who was the man behind the captain?": each asks who.
  Bad: a first sentence that leaves the best-known role for later ("In 1987 a newspaper called him an unknown
  actor."). Never a greeting first. **Why:** a draft named Picard, then asked who he was; its next draft asked "who was
  the man behind the captain?", and the owner: "Why the fuck you define a person then you ask who is this?", then
  "Never ask who, fuck who, don't ask who."
- A video about a person says what the person's work is, early and in plain words: at least three of their best-known
  works (films, shows, songs, books, buildings, whatever the person made or played), each named with what the person
  did in it, said while the screen shows that work or the person at that time. A video that tells a life and names
  no work after the hook is refused. ❌ A life told through births, marriages and illnesses, and the viewer still does
  not know what the person did for a living. ✅ "He also played a football player in a film, an FBI agent in a series and
  a disc jockey in a series of his own." A style that opens on a film strip of roles keeps the strip silent: the works
  are said after it. The owner, of a video that told the life and said nothing of the work: "Nothing
  mentioned his work", then "Long term fixes".
  A name is not enough. For each of the three, tell in two or three sentences what the work is about, who the person is
  in it or what they did for it, and one detail of it: how they got it, how it was made, or what came of it. Choose the
  works the thread runs through, so they carry the story, and make room by leaving out the event with the lowest score that is
  no `must`. The owner: "there is less talking about the role that the character played and the film or the series or
  whatever contribution like some detail about it. That would be nice."
  So the script file holds one line for each, right under `THREAD:`: `WORK: <title> · about: "<spoken words>" · did:
  "<spoken words>" · detail: "<spoken words>"`, each part copied word for word from the script. A part you cannot fill is a
  sentence you still have to write. ❌ `about: ""`: "That scene got her the pilot in Letters over Snow. It made her a star." ✅
  "Letters over Snow is about a crew that flies letters over the Andes. She is the pilot who lands without lights. She learned
  to fly for it, and did the landing herself."
- Write only the words. Never a tool, an action word or a picture file in a cue: where the program asks for a cue,
  write what the viewer sees in plain words ("the paratrooper photo"). The scene plan decides every picture and move
  after the voice exists.
- Read the research note and the usable media before you write. One fact per sentence, each about one event of the
  note, and short sentences: a sentence the voice needs more than about 6 seconds for is split in two, so each part
  has its own picture. Years are said as they are spoken ("in nineteen seventy-six"). When you write the words
  straight into a Studio project, count every sentence's words with a command before you hand the script to the
  words rule check, and split each one over 15 words (about 6 seconds). **Why:** two scripts written straight into
  Studio projects each went to the words rule check with eight or nine sentences over 6 seconds, and each cost a
  whole critic round.
- Say how and when a thing started, with the year, never only that it happened.
- Name the husband or wife in the very sentence that speaks of a marriage, a wedding, a husband or a wife, and at the first time
  with a word on who that is. "Married to others" names nobody: say to whom, or leave the marriage out. ❌ "He married at twenty. But
  the bride, Clara Holm, left him." ✅ "At twenty he married Clara Holm, a dancer. But Clara left him." ❌ "Both were married to
  others." ✅ "She was still married to the painter Karl Brandt." The owner, of such lines: "She married to what?"
  The same holds for the parents: name them and call them the parents, in a sentence of their own. ❌ "She was born in Riga, to Danes
  who moved to Oslo." The owner heard such a line as a marriage. ✅ "She was born in Riga. Her parents, Nils and Karen, were Danes who
  moved the family to Oslo."
- A quote is word for word from the research note and said to be one, in a whole sentence before it ("These are his
  words about that day."), then the words in their own sentence inside quotation marks.
- A quote comes right after the story it belongs to, in the same scene or the next, and the sentence before it says
  what it is about, when and where he said it ("Years later, campaigning for women who flee violence at home, as his
  mother had, he said: ..."). A quote whose story the video does not tell is left out. **Why:** a video told of the
  father's violence in its time rail, then two scenes later showed a card "Violence is a choice" with nothing before
  it, and the owner: "why you suddenly say that the main character said something about violence without any
  context about it".
- Tell the life as one story with a thread, never as the life's stages in the order they happened. Before the first
 sentence, write the thread in one sentence: what the person wanted, what stood in the way, and what it cost them.
 Every part moves that thread: it says what the part before left open, and it leaves something open for the next. A
 part that only adds the next year, the next role or the next honour is the calendar read aloud, and is a fault of the
 whole video however well its sentences link. ❌ "He joined the company in nineteen sixty-six. He stayed for sixteen
 years. One of those parts won him the Laurence Olivier Award." ✅ He wanted the stage and had to wait for it: the
 sixteen years are told as the wait, the award as the moment the wait broke, and the next part opens on what it still
 left him wanting. The owner, of a video that was all calendar: "It was not natural, bad transition in scene, and just
 fact throwing without relationship. It was not entertaining at all." Then, of a Short whose rule was already
 written: "The script doesn't sound like a story, it's just like throwing fact. The rule is already there, but you
 ignore it." So the thread goes into the script file as lines, never only in your head: the file opens with a `THREAD:`
 line, and every scene ends with a `LEFT OPEN:` line that says what the viewer wonders when the scene ends; the next
 scene's first sentence answers exactly that. A scene whose first sentence answers nothing the scene before left open is
 a jump, whatever year or name links it. ❌ Five true sentences, each with its own year (a student needed money; a
 teacher asked her friends; one paid; years later he thanked him; he gave to hospitals): each is led to by a date, and
 nothing changes between them. ✅ The same facts as a thread (he would not let a kindness become a debt), where the
 scene of the payment ends on why he said nothing for years, and the next scene opens on the day he finally spoke.
- A story in which one person saves, shelters, defends or helps others tells, in this order: who was in danger or in
  need and how many they were, who or what threatened them and how the viewer knows it, what the person did and where
  and on which day, and what came of it for the people they helped. After the scene, a viewer who knows nothing of the
  place or the time says who was saved from what. The owner, of such a story: "I don't understand how he saved this
  certain person. I don't understand what is the problem and how they saved. There is no context at all."
  ❌ "Seventy-seven of the country's actors had been threatened with death. He flew there and led a march for them."
  ✅ "In that
  year a letter told seventy-seven actors to leave the country or be killed. They suspected the government's
  intelligence agency, but could not prove it. A writer phoned him for help. On the day of the deadline, he stood with
  the actors at their rally. By eleven that night, nobody had come to kill them."
- Write every sentence for the ear: the person first, then what they did, one clause to a sentence. No sentence waits
 three clauses for its person ("A year before the knighthood, in two thousand nine, the two friends had shared a
 stage"), no chain of -ing clauses before the subject, and no noun that stands for what a person did ("his publicist
 announced that he had been in the care of his wife through"). A year is never a link: say what the sentence before
 left open that this one answers. Read the whole script aloud in one go before any voice is made: sentence-by-sentence
 checks pass a video no listener would stay with.
- The person's own recordings and quotations come where the story turns, never to close a part. A recording that agrees
 with what the narrator just said adds nothing and is left out.
- The ending asks the viewer one question they can answer in a comment ("Would you have quit?").
- Say the person's biggest wins (an Oscar, a title, a record) with what each was for and the story the research note
  gives of it ("He won his first Oscar for Hannah and Her Sisters, and could not collect it: he was filming a shark
  movie."). A script made shorter, or made again, never drops them. **Why:** a remake kept only "He won two Oscars",
  and the owner: "You removed the information about winning".
- Part 2 goes on from the hook and never says its fact again (constitution rule 35), and the hook ends on the
  person's name and one line of who they are, never on a question that asks who and never on a filler such as "Here
  is his story". **Why:** an opening said "before
  he played Batman's butler", part 2 said it again, and the owner: "You fucked up the introductory".
- Tell the surprising fact of the opening as the thing that happened, never as a line that sums it up (`script.md`, "Never sum up a
  story in a line before you have told it"): first what the person was until then, then what they did or said, and where. Two or
  three sentences hold it. ❌ "Captain Hale never gives up. The actress behind her had to learn to shout." ✅ "Captain Hale shouts her
  crew through every storm. But the actress who played her, Nora Lind, had only ever sung in a church choir, and on her first day
  nobody on the set could hear her." When the fact needs more than that to be understood, it is too long for the opening: take
  another fact, and tell this one in its own scene.
- The first scene holds the best-known role, the surprising fact and the person's name, and nothing more: their dates and their other
  roles go to part 2. A long style says in its own file what its introduction adds to these three. The owner: "Specially the first scene, where too much talking in one scene." A reviewer
  refuses a first scene with more than that as `major`.
- Tell where the person came from as plain facts with their year and place (the anti-pattern "Never humiliate
  the person" above).

## Fact critic

- Check every date, number, name and quote against the research note; a line the note does not support is refused.
- Refuse as `major` a quote whose words the note does not hold with the page's sentences round them, or whose sentences
  show that somebody else said it (the interviewer, a letter the person reads out).
- Refuse as `major` a script whose first sentence does not name what the person is best known for (the scriptwriter's
  first rule), a question in it that the words before it already answered (constitution rule 5), and any question
  that asks who ("Who was ...?", "who was the man behind ...?"): read every question of the script for the word who.
- Refuse as `major` a quote that does not come right after its story, or whose sentence before it does not say what
  it is about and when it was said: read the sentence before each quote and ask whether a viewer knows why he says it.
- Refuse as `major` a quote shown or spoken as a card of its own words whose words hold an open word: list every
  "he", "she", "they", "it", "this", "that" and every name in the quote, write beside each what it points to inside
  the quote, and refuse it when one points to nothing there, since a viewer who has not heard the story cannot say
  who or what it means. Cutting the words down to the sentence after the setup is not a fix when it leaves such a word
  open: take another passage.
- What a newspaper reported is told as "the Guardian reported", never as plain fact.
- Refuse as `major` a script that leaves out how many children the person had, or names one of them and not the
  others: read the research note's family line and count.
- Refuse as `major` a script that tells a death in the person's close family without the cause the research note
  holds, a suicide included, or that leaves such a death out: read every death line of the note against the script. List
  every death of the script with its cause and the note's source for it, and refuse as `major` a cause that rests on an
  encyclopedia alone or is told as "one report says": the research opens the closest source first.
- Refuse as `major` a script that names a marriage, a divorce, a scandal, a motivation or another personal thing in one
  bare sentence, without how it began, what happened in it and what came of it, when the research note holds them. The `fix`
  writes it in detail from the note; only when the video's length is then passed does it name minor events to take out.
- Refuse as `major` a script that spends time on an uninteresting fact while the research note holds a personal story
  (a personal aspect, scandal or motivation) that the script leaves out. **Why:** the owner: "if you have to decide to
  use the time between fact or a story, uh try to choose story."
- A line that breaks one of the playbook's anti-patterns ("from Rotherhithe to two Oscars" is a climb from a low
  start) is a `major` issue, never a minor one, so the script goes back. **Why:** a fact critic filed such a line as
  minor, and the script passed with it.

## Scene plan

- Start from the images the story selected for the scene (the outline). Take another only when a sentence names something
  none of them shows, and write why beside it.
- You plan one scene at a time, after the voice is made. For every sentence of the scene write one line: the second
  it starts (from the narration's timing), the picture on screen while it is spoken, what moves or changes in that
  picture, and the tool that shows it. A scene has one tool unless its words need a second.
- In a long video, plan the closing question's scene at least 5 seconds long and keep a free place beside the face and the words:
  YouTube lays an end screen, which leads to the next video, over the last 5 to 20 seconds.
- Name a picture only from the usable media, by its file and its line on what it really shows, or as "new sketch:"
  with the moment to draw. A picture that is not on the usable list, or that shows another person, place or year than
  the sentence names, is never planned as if it were the right one. **Why:** a line about 1966 was planned over a
  newspaper photo of 1976, and a line about a father over a stock photo of paratroopers, because the plan named no
  picture and nobody compared the words with it.
- List each thing and place the story is about (a coat, a house, a school, a car), and choose for each the one real object or
  building whose picture is closest to the true one. Write its look beside it (colours, shape), and use only pictures with that
  look at every sentence that speaks of it. When the free pictures show several copies, take the one the person or the family made
  or owned, and leave out every other copy, however bright its photo is (constitution rule 40). ❌ One patchwork coat shown as a
  purple one, then a grey and yellow one, then a film costume. ✅ The one her mother sewed again for the museum, each time.
- When the words say a place is the person's own ("wore it to school", "at home"), show that very place, or something else the
  sentence names: the thing she carried, the road there. Never show another school, house or church of the region as if it were
  the person's, with a caption or without one. The owner, of another school's children under such words: "School of her image look
  wrong".
- Look at every object in a photo for one that did not exist in the year the words tell (a plastic bottle on a table of the
  nineteen fifties, a new car, a road sign), and ask whether the thing shown is of the kind the words name (a burned car park is no
  family's home). Cut the object out, or take another photo.
- A photo of the person also says what the person does and wears in it. Write that beside each one ("plays guitar", "wears a
  stage headphone", "in a racing suit"), and plan the photo only at words that speak of it. At every other sentence take a
  photo in which nothing asks for a reason: a plain portrait, a calm look, a talk. ❌ "The studio wanted him for the sequel"
  over the actor playing guitar with his band. ✅ The same words over a portrait of him from those years, and the guitar at
  "he plays in a band". The owner: "You show him playing guitar when the speaker says nothing about guitar. And with the
  headphone of the guitar, and there is nothing to do with the guitar." The face says something too: write its look beside each
  photo ("laughs", "smiles", "sad", "tense"), and plan a smile only at words that are glad or neutral, never at a death, a loss or
  an anger. ❌ "The star spoke of people he had lost to death" over him laughing at a premiere.
- A real photo of the thing comes before an old drawing or painting of it. Use a found drawing only when a viewer who
  has not heard the sentence names what the sentence names: its pose and clothes as much as its subject.
- A sentence that names or counts several people shows each of them: one photo with all of them, or one photo each in
  the order they are named. When one of them has no usable photo after the search, the words still say how many there
  are and every name, and the picture shows none of them alone: show what they share, such as their home. Never drop
  a child or a partner from the words for lack of a photo, and never show one of two while the words name both. The
  owner: "he has two daughters you didn't mention that you mentioned only one".
- A sentence about another person of the story (a mother, a father, a husband, a brother) never lights, marks or zooms
  the face of the video's person, and never brings in a new portrait of them at that sentence: a viewer takes the face
  on screen at that moment for the person the words name. Show a photo of that person; when none is found, keep the
  picture already on screen with no mark on its face, or show the place they share. ❌ "She lost her mother too, at
  eighty" as a new close portrait of the singer comes in and the light closes on her face. ✅ The same words over the
  stage photo already shown, with no face marked. The owner: "Here dead mother look exactly like her, or you used wrong
  image". The same holds for anyone else's face left over from the sentence before: take it off the screen at the first
  word of a sentence that brings in a new person ("a man asked him"), so nobody takes the one for the other.
- At a death, choose a photo the family could put on the funeral card: a calm face and plain clothes. ❌ A laughing party photo, a
  low-cut evening dress. ✅ A quiet portrait with the eyes lowered. When no such photo is left, swap it in from the scene that uses it.
- A photo with a stranger in it, beside the subject or alone (a visitor in front of a wall, a passer-by), is not shown at words
  that speak of somebody, by name or not ("a friend said"): a viewer takes the stranger for that person. Cut the stranger out of
  the photo, or take another. The same holds for a co-star the words do not name (a kiss in a film, an arm round the shoulder) at
  words of the person's own marriage or children: a viewer takes the co-star for the husband or the wife.
- Read every word that can be read in the photo (a name card on a table, a badge, a poster behind him). When it names another
  person, or another film than the sentence speaks of, cut it out of the photo or take another photo: a viewer takes a name card
  before a person for that person's name. ❌ An actor at a table behind the card "Carl Rinsch, director". A sign or a name that is
  the subject of the photo stands in the tall cut whole; when it is too wide for that, take another photo. ❌ The Hollywood sign
  cut to "OLLYWO".
- A caption, a name or a year never stands over a face, or over lettering in the photo (a poster, a sponsor's wall, a shop
  sign): put it in another place, or cut the lettering out of the photo. On a film, look at the first, the middle and the
  last second it is shown before you choose the place, since the person moves; on a photo that fills the frame with a
  face, look where the mouth stands.
- Look at every picture you plan, whole, at the size the video shows it, and write beside it what a viewer sees in it
  and why it belongs to this person's story. Look at the closest view of each camera move too, cut out of the photo: a
  guitarist's hand on the strings can read as a raised middle finger there. A picture that could stand for any such thing, of anyone (an empty bed in
  any hospital, empty seats in any theatre, a street with nobody in it), is not a picture of this story: plan a drawing
  of the thing the story names (the set of the show he was in, the stage he stood on), or plan no picture for that
  sentence and let the person's own photo carry it. The person stands in most frames of the video.
  **Why:** the owner, on an actor's Short: "you show some bed in some hospital more than once. That is useless. Why any
  viewer would be interested in seeing empty bed in some hospital?", then "the other images, they look so random and
  useless. Didn't you look at them yourself?"
- A named product, advert, show or work is shown by a picture of that thing (the brand's own jar, the person who was
  in the advert with them), never by a thing of its kind with no name on it. The owner, of a plain coffee cup for a
  coffee brand's advert: "maybe you show a better image".
- When the voice says an award, the screen shows that very award, filling the frame, at the word that names it: the
  statuette for an Oscar or an Emmy, never the work that won it (a record, a poster). Before you give any sentence a tool,
  list every award the words name and write its picture beside it. When no free photo shows the person with it, take a
  photo of the same kind of award, cut so that no stranger's face shows (Wikimedia Commons keeps them in `Category:People holding
  Oscar statuettes`), and name the award in its credit: the build refuses a won Oscar, Emmy or Grammy that no picture of the scene
  shows. ❌ "Their song won an Oscar" over a record of the
  song. ✅ The same words, and the golden statuette comes in at "Oscar". The owner: "The speaker says oscar for song But
  the scene shows a disck?"
- An award on screen is one the research note holds for that work, of its own kind: a gold or platinum record only for a
  record certified so. A work the note holds no award for is shown as the work itself (a plain record, the person at work
  on it), never as an award it did not win. ❌ Two songs on a wall of gold record awards while the note holds no
  certification for either. The owner: "if it's got no reward, you should just show it as a normal, let's say, CD player or
  a tape."
- When a sentence has no usable picture, search and fetch one first ("Fetch a missing picture the moment a step finds
  it missing"). Only when that finds nothing, order a sketch for an interesting moment of the gap list (the rule under
  "Draw sketches"), with the searches you made beside it. Otherwise hold the nearest true photo with a move, or show the
  person's photo.
- Every picture or word on screen comes in at the word that names it, never before (constitution rule 3). A sentence
  the voice needs more than about 6 seconds for gets a second change on screen: another picture, or a new move on the
  same one.
- A move counts as a change only when it shows a plainly different part of the picture. On a wide photo in a tall
  frame, a box that covers most of the width shows almost the view the scene already shows: give each sentence a box
  on another thing of the photo. Before you give a box, work out the view the tall frame already shows: the photo's
  whole height and 0.56 of that height across. A box not plainly smaller than that view, or a box on a photo under
  about 2,700 px tall, moves the camera only a few percent: give that sentence another picture instead. The build
  reads every rendered scene each second and refuses one whose picture hardly changes for more than 10 seconds, so a
  view held 8 or 9 seconds passes it and is found only by your own look. **Why:** a fountain photo had a move at every
  sentence and still looked the same for 23 seconds, found only on the built video; later a volcano photo 1,290 px tall
  and a close portrait each looked the same for 8 to 9 seconds under their moves.
- Before you give a photo a move, write beside it the words of the sentence that name the part the camera goes to, and copy
  them into the part's `named_by` (the build refuses a move without them). The words name the very thing a viewer sees
  there: a rock is not named by the year or by a person's name. When you can write none, the sentence gets a second picture,
  or the photo stays with no move but the tool's own very small push: a move is never there to fill the
  seconds of a long sentence (constitution rule 32). ❌ "Her mother had been a soap opera actress": the camera goes to a
  fence of the house on screen. ✅ The same words over a photo of the mother, or over the house at rest.
- Show a newspaper or book page that proves a sentence as bright paper on a dark desk, with only the proving lines in full light:
  run `scripts/light_newspaper_page.py <scan> <picture.jpg> --lines <first row> <last row>`. Start on the whole page, and move the
  camera to the box it prints at the words these lines prove. In the tall frame, look at the end of the move: the print stays 120 px
  from both sides, and the subtitle covers none of the lit lines (`--height` moves them up; `year_ruler` shows a photo lower than it was
  drawn). For a page that stays still give `--view still`, for one in a film reel `--view reel`.
- Before you give a photo its moves, list its boxes in the order the camera visits them, with each box's left-right
  place. The camera visits each box once and travels one way across the photo (constitution rule 32): when the voice
  names the parts in another order, plan fewer boxes or another photo, never a move back. ❌ water (left), hills
  (middle), water (left), torn bank (right), hills (middle). ✅ water (left), hills (middle), torn bank (right).
- The video's first picture is a real photo or clip of the subject, never a drawing (constitution rule 27).
- Read the whole plan once before you hand it on: no photo in two neighbouring scenes, at most two scenes in a row
  with the same tool, and no scene whose words name something the plan never shows. Photos of one shoot or one visit
  (one photographer, one day) count as one photo: at most two of them in the video (constitution rule 28). The
  picture that opens a scene looks plainly different from the one the scene before ends on (another subject, another
  light, another view), or the cut shows the same screen twice.
- Write the plan into the video's direction file, scene by scene, in plain words a person can read: the next step
  checks it against the words.
- No scene shows a title (every scene's `header` is ""; in a Studio project every scene has `titleIsDefault` true, and
  the build refuses one that prints its title). The words on screen are the photos' captions and the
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
- A caption names only a place, person or thing the research note holds and the photo shows. It tells who, where or
  when, which a viewer cannot read off the picture: a person's name the first time they are on screen, a place, a year.
  Never a phrase of the sentence being spoken, never a summary or a mood, and never put on a photo so that something
  new happens there (give that sentence another picture). A name stands only on a picture of that very person. A picture
  with no caption is normal. ❌ "No money for coffee" over two people on a bench, "A quarrel", "Borrowed shoes", and a
  woman's name over a photo of an alley. ✅ "Marie Goetze" on her own photo, "Berlin". The owner: "Why you over using
  this tag?" A stand-in photo (a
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
- Every line's mood is `neutral`, which asks the voice for no mood at all; `calm` is a mood too. **Why:** the owner,
  of a draft spoken calm over piano music: "Why the sound has some emotional effect? ... Didn't I tell you don't add
  any?" That was about the voice's mood, not the music.
- The narrator reads a quoted outburst as plainly as every other line, the person's own "Damn it!" included. The voice acts an
  exclamation mark even with no mood set, so the program sends a neutral line to the voice with full stops in its place; the
  subtitles keep the mark. The owner: "The voice should be without mood, without feeling. The speaker wouldn't say damn it,
  there was a sudden feeling in the voice."
- After the voice is made, read the build's notes and settle each one before anything is drawn:
  - "sounds acted": the line stands far above the narrator's usual pitch. Listen to it. Very short lines ("She was.") and
    outbursts are the usual ones: join a short line to its neighbour, or word it anew, and have it spoken again.
  - A line heard as other words: listen, then word it anew. Never put "too", "to" or "for" right after a name: "Keanu too
    ethnic" is heard as "Keanu the second".
  - Every question and its answer, also when the build says nothing of them: its check compares words only, never how they sound. Join
    the two lines into one sound file and listen to the end of the question and the whole answer. An answer that rises like a question,
    is shouted, or runs into the question is worded anew as a whole sentence and spoken again. When you cannot hear, measure both
    lines (`librosa.pyin`, first and last half second): an answer whose pitch ends higher than it began is one.
  - "nothing new on screen": the scene plan gets a picture or a move in that stretch.
- Every video of this playbook has background music that fits the person, made new for it: in the spirit of the
  person's best-known work (for an actor, the feel of his best-known films or stage work), never a copy of that work's
  music, so it carries no copyright problem. The owner: "We need also some background's music. Something fit to his
  best known works ( clone to avoid copy write problems)". You set it in
  the project (`music`, a track of `assets/sound/index.json`), never the track made for another person, and the build
  refuses a video of this playbook without music. New music is made with Stable Audio 3 small-music
  (`stable-audio-3-small-music`), the music model the model server uses when a request names none, and the video's
  description carries its credit, "Powered by Stability AI". Never ACE-Step 1.5, which holds up to 30.9 GB while it
  works and restarted a 32 GB Mac mid-video; the owner: "set it to default instead the one that crashing my mac".
  Never MusicGen, whose licence is for non-commercial use only; the owner: "never use the music gen, use the other one
  in the next videos".
  The music follows the feeling of the story first and the person's work second: a story of loss gets slow, sad music, never
  the feel of the person's action films. Write the feeling in one word before you ask for the music, and ask for at least 120
  seconds, so no short loop repeats under the whole video. Make it with `main.py make-music --id <person>-<feeling>
  --title ... --feeling <one word> --mood ... --description "<instruments, pace, colour>"`: it asks the model server for the
  music, makes it equally loud from start to end, refuses a track with a silent part, and puts it into the sound library.
  The owner, of a story of deaths over a warm, mysterious track made
  for an actor of fantasy series: "Background music dont fit to the sad video".
- **When the person sang or played and a free recording of it was found, their own music is the background music.** Write the
  files into the project as `musicRecordings` (`["resource:<file>", ...]`):
  - One recording: a line plays its best part at full sound (`recording: resource:<file>@<from>-<to>`), and from there on the same
    recording goes on quietly under the narrator to the video's end. The `music` track made for the video plays before it.
  - Two or more: they are the background music of the whole video, one after the other, and `music` stays "".
  - A speech, an interview or a play's text is never background music, since two voices speak at once.
  The owner, of a tenor's video that played his song once: "I noticed you find a free audio. A song for the character. And that is
  very very nice ... the first time you play it in the video, just leave it and make it converted to background music", and "where
  there is more than one ... you can make the whole video background music from this audio".
  No sound effects. The owner: "never use the hoosh sound effect". Leave `soundSet` out of the project: the build lays no
  effect on what moves in any video of this playbook, and refuses a project that asks for a set. The owner, of a video
  built with no music:
  "No background's music", then "Its a muss in this concept", and that it belongs here, not in the constitution.
- Never Qwen3-TTS. **Why:** the owner: "Dont use qwen".
- The default of every style of this playbook is ZONOS3-Mini's voice Savannah (profile `harness-zonos3`; in a Studio
  project `voice` `zonos3:default_de4d191ca7574982`), take 43 (`voiceTake` 43), at her own pace (`voiceSpeed` 1.0),
  every line `neutral`. Write these into every new project. A style that states its own speed keeps it.
  **Why:** the owner chose her from eleven samples and, told the voice and these settings, asked: "make it default in
  the concept for all sub styles".

## Timeline research

- Read the research protocol, `agent-context/base/research-protocol.md`, to its last line before the first search. It
  says how you research and how you write search queries; this part says only what the playbook's research collects.
- Search everything about the person that is on the internet: their whole story, from birth to now. Facts come from
  known sources only: the person's Wikipedia and Britannica pages, their own site, large newspapers, their own
  interviews and books.
- Sort every event in time order into one research note, `research-note.md`, one section for each event. Its heading holds its
  id, its year and its place (`## E1: 1951, Leeds: a birth above a shop`), and the later steps name the event by this id.
  Under it stand its facts, one per line, and each line ends with the full address of the page the fact stands on, from
  `https://` on. Never "same page", a site's name alone or a number: a reader who opens one section finds its sources
  there. What is only reported is said to be reported. Never an invented fact, quote, date or number about a real person.
  In a line that names two people, write the name again in place of "he", "she", "his" or "her", since the later steps know
  only your words. ❌ "He starred in a film written by Tom Hill from his own life." ✅ "... from Hill's own life."
- Close each event's section with a line `**Media**` and under it every photo, film and sound that shows the event, each as a
  link to its file in `media/` (a photo as a picture, `![name](media/name.jpg)`), with one sentence on what it shows, a link to
  its description and the address it was found at. An item that is not free stands there as a link, marked so. When nothing
  shows the event, the section says so.
- **Link the events.** For each event, write which event led to it and which it led to, each with the source that says
  so, or `no link found`. Search again for the links of the events that will score highest. Never write a link that no
  source says.
- Search for the person's stories as much as for the facts of their career: personal aspects, personal scandals,
  personal motivation, personal stuff. Each goes into the research note as an event, with its source. **Why:** the
  owner: "I want to focus on more stories ... This is what is interesting for the people more than uninteresting
  fact."
- Collect the quotations worth quoting, the person's own words first and then words about them: each with what it
  says (a belief, a wish, a lesson, a turning point, a picture a viewer remembers), when and where it was said, and
  its source. A verdict such as "he is a great man" is not listed.
- For each event that may be told, write down what the video needs to tell it whole: the names of whoever changed the
  story (who discovered, hired, taught or saved the person), how it happened, and for each work or role a few words on
  what it is about and what the person does in it. **Why:** the owner: "give more detail ... when you say someone take a
  role, you need to describe ... a role a bit". For the person's five best-known works, write a section `## Works` in the note:
  what the work is about in one or two sentences, who the person is in it and what that person is like, and two details of how
  they got it, how it was made or what came of it, each with its source.
- For each best-known work, write the awards it really won, each by its kind and with its source: a gold or platinum
  record (by whom and when it was certified), an Emmy, an Oscar, a Grammy, or "no award found". The scene plan shows a
  work as an award only from this line.
- Look up for each event what it is part of, what happened in it and what came of it, and write all three beside it. An
  event that still misses one after the search is marked "not to be told". **Why:** a video told that its person had
  dinner with soldiers and nothing more, and the owner: "A fact should mean something ... it might be valuable if you
  give it a context".
- Never mark a death in the person's close family "not to be told", and never drop its cause, a suicide included: it
  is part of the person's story even when no source says what came of it. Search the person's own interviews and
  books for how it happened and what they said of it, write the plain fact and its cause with its source, and let the
  script tell it in one plain sentence, never dramatised. **Why:** an actor Short said only that his father "died when
  Eric was seven", and the owner: "I think you deleted the fact where his father killed himself. I don't know why you
  removed that." The actor had said in his last interview that he believed it was suicide.
- Take who died, when and of what from the closest source there is: the person's own book or interview, the family's
  statement, then a large newspaper. An encyclopedia's line alone is not enough: open the book or the page it cites. When
  the Internet Archive holds the book, its full-text search shows the sentences round a word: search the relative with
  "died", the hospital and the illness. Write the illness the person lived with and the cause of death as two facts, each
  with its source. **Why:** a video said that a mother died of ovarian cancer, from an encyclopedia alone, while her son's own
  book says: "She died of heart failure." The owner had to ask for it: "double check the fact about who's dying because
  of what".
- While you search, collect for each event everything that shows it: text, photos, videos, audio, pages of newspapers
  that report the fact, and pictures of the person's work (a film's poster or set, a stage, a book cover). Write each
  item into the media list under its event, with its link, its source and its licence as the source states it.
- Collect first, judge later: an item whose licence is unclear or forbids reuse is still listed, marked so; the next
  step decides what is usable.
- Download every item whose page states a licence that allows reuse into `media/`, beside the research note, named by its year, in
  small letters, digits, hyphens and dots.
- Write `media/index.md` while you download: one row for each file with its name, what it shows, its events, the address of the
  page it was found on, its author, its licence with the licence's address, the day you downloaded it, and a link to its
  description.
- Describe every file in a text beside it, named as the file with `.md` added (`1987-premiere.jpg.md`), for a model that
  cannot see or hear: it must know the file from your words as if it had seen it.
  - A photo: open it and look. Say who and what is in it and where each stands, each person's age as they look, hair, clothes
    with their colours, hands, eyes and expression, the place, the light, the main colours, every word that can be read, from how
    near it is taken, what its edges cut off, its size in pixels and how sharp it is. Name a person only when the page or the
    research says who it is.
  - A film: the same from frames cut every few seconds, what happens from its beginning to its end, and what is said.
  - A sound, and the words of a film: a transcript by a speech model such as Whisper, one line per sentence with the time it
    starts and ends (`- [01:01 to 01:15] I left.`), and above it a description, taken from the page the file was found on or
    from a summary of the transcript.
  - The owner: "some model cannot see, they don't have vision ... the text should be as if the model can see very good
    described", and "audio and video should be described depending on the description on the internet where this resource
    is found or the transcript should be summarized and also it should be referenced like any other media or images in the
    research note."
- Before the step ends, run `mvs check-research <the folder of the research note>`. It names each event with no full source address
  or no media part, each link to a file that is not there, and each file with no row, no description or no transcript. Mend
  them until it finds none.

## Research enhancement

- Read the research protocol, `agent-context/base/research-protocol.md`, to its last line before the first search.
- **In a video about a person, search a film and a sound of them first, before any photo.** Search each of these places:
  Wikimedia Commons (`"<name>" filetype:video` and `filetype:audio`), the Internet Archive, DVIDS and other public archives,
  YouTube and Vimeo with the Creative Commons filter, and the channels of the festivals, stations and charities that filmed
  them. Type the name alone, then the name with each work, place and event of the ranking.
  1. Check who made it. A free licence on a page counts only when the uploader filmed it: a channel that uploads other
     stations' interviews, or a fan's cut of films, cannot give a licence away. Read the description and the channel's other
     videos, look for another station's logo in the picture, and write what you found.
  2. Watch and hear the whole recording. Prefer the person speaking, on something the story tells. A clip with no words of
     theirs is shown as moving picture at a sentence it fits.
  3. When the found film shows something no event speaks of, search on for one that fits, then keep the best one and write the
     true fact of the note it shows, for the story step. It still counts as found.
  4. Write one line into this step's file: `Recording of the person: media/<file>`, or `Recording of the person: none,
     searched <each place with the words you typed>`. The build reads it.
     When the person sang or played, search every free recording of their music too, and write one line for each you keep:
     `Music of the person: media/<file> · YouTube test: not blocked <link>`. It becomes the video's background music
     ("Voice"), and the build refuses a video that leaves one out.
     **Before you keep a song, ask YouTube whether somebody claims it.** That its authors died long ago makes it free by law, and a
     company can still claim the recording on YouTube and have every video with it blocked in every country. Put the song alone on
     YouTube as a private test (`scripts/youtube_upload.py test-sound <file>`), and ask 20 minutes later
     (`scripts/youtube_upload.py blocked <id>`). A blocked song is used nowhere in the video, not for a second: write `Music of the
     person: none, <file> is blocked on YouTube`, and tell in the words what the song was. ❌ "Her record is from the twenties, so it is
     free." ✅ "Her record is from the twenties, and its private test was not blocked." The same test comes before any other recorded song or
     film sound the video did not make itself. The build refuses a song with no test behind it.
  5. When the person has another finished video, take another film, or other seconds of the same one.
- Read the research note, the ranked events and the media list, and find each event with little or no usable media.
- Go through those events in the order of the ranking, the `must` events and the highest scores first. Search nothing more
  for an event that scored 3 or less and is no `must` event: the story leaves it out.
- For the others, search only for media whose licence allows reuse with credit: Wikimedia Commons and Openverse
  first, then the person's own free channels, public archives and press kits.
- Mark every item of the media list usable or not usable, with the reason (its licence, a watermark, too small). The
  credits of the usable ones go in the published video's description, never on the video (the owner's rule for every
  credit).
- Group the usable photos by their shoot: one photographer, one day, the same clothes and background are one photo
  (constitution rule 28), and the video may use it twice at most. Write the budget under the list: how many frames each
  shoot can give, and how many frames the video needs. Take out of the budget first the photos the style's fixed
  designs need, such as the large photo of the speaker on a quote card, and plan the other frames with what is left:
  a quote shown as bare words because the budget was spent on the reel breaks the style, and the build refuses it in a
  style that asks for the photo. When the free photos of a person come from two or three shoots
  only, the frames that the budget cannot cover are the person's real places (the base his show was filmed at, the hall
  he stood in) or one of his role drawings, never a second photo of the same shoot and never a stand-in of a type of
  place. **Why:** an actor Short had three free shoots and ten frames to fill: the build refused the same shoot at its
  third use, then at its fifth, and each refusal cost a whole rebuild.
- When the person has another finished video, or several are ordered together, give each video pictures of its own
  (constitution rule 28). Before you plan the first one, write one list of all usable pictures with the video each belongs to,
  and give every video its own opening portrait, its own closing photo and its own shoots. When the list is too short, search
  on: every year of the person's Commons category, every photographer of the same evening, then the people, places and things
  of each story. Never fill a gap with a picture of another video. Write a portrait's second use, where rule 28 allows it, into
  that list and into the picture's `planned_second_use` before the build.
- Every file this step adds gets its row in `media/index.md`, its description and its place under its event in the research note,
  as "Timeline research" says, and `mvs check-research` runs again at the end.
- For every usable item write one line on what it really shows: who is in it, the year it was taken, what happens in
  it, and what it stands in for when it is a stand-in (a street of the same area). The scene plan names pictures
  only by this line. **Why:** words and pictures cannot be compared when only a file name is known.
- End with the gap list: each event that still has no usable media, with the one moment of it worth a sketch (from
  the facts of the note), or "no interesting moment". Draw nothing in this step: the sketches are drawn after the
  scene plan is checked, so only the ones the words need are drawn.

## Words against plan

- You do this step for one scene at a time, in the scene plan's order, and the same worker does both parts for a
  scene. Read the scene's sentences with their start seconds, the scene plan, the usable media lines and the gap list.
- **Part 1, find the issue.** Go through the sentences in order. For each one write what it names (a person, place,
  year, thing, number or action), what is on screen while it is spoken, and what changes. Before that, lay all pictures of each
  thing of the story side by side, over every scene, and ask whether a stranger would call them the same thing. Mark every one of these:
  one thing of the story with two looks; another school, house or church shown where the words mean the person's own; an object that
  did not exist in the year the words tell;
  a thing the words name that is not shown, an award above all (an Oscar said over a record or a portrait); a person named
  over a landscape, a building or a thing; a camera move to a thing no word of the sentence names (write the move and the
  word side by side); people or
  things the words count of which only some are shown (two daughters, one photo); a picture that shows another person, place or year than the words (a
  stand-in presented as the real thing); a picture that could stand for any such place or thing of anyone (a hospital, a
  centre's building, a street with nobody in it); a photo in which the person does or wears something the words do not speak of
  (an instrument, a stage headphone, a sports suit); a photo in which another person's name can be read (a name card, a badge); a picture another finished video of the person shows, unless it is an opening portrait with a `planned_second_use`; a picture or a word that comes in before the word that names it; a picture
  that stays more than about 6 seconds with no change; a group photo shown whole with no zoom on a face; the same
  photo, tool or technique as the scene before it; a sketch ordered for a dull moment; a word on screen that the voice
  says at the same time; a title; a caption that names something the picture does not show or the sentence does not
  say: read every caption beside its picture and its sentence.
- **Part 2, enhance it.** For each marked sentence take the smallest fix that works, in this order: another usable
  picture; a real picture searched and fetched now ("Fetch a missing picture the moment a step finds it missing"); for a
  camera move no spoken word names, the move taken out; a
  sketch ordered for the moment (add it to the sketch list, with the searches that found nothing); another motion from the scene designer's
  recipe "One photo that stays while the voice keeps talking"; a long sentence split into two changes; another tool;
  and only last another word. A changed word goes back to the voice for that animation alone. Write the new plan for
  the sentence and one line on what was wrong and what you did.
- **The sketch list.** When the whole video is checked, write the list of sketches the plan still orders: for each
  one the sentence it is for, the moment to draw, and the searches made for a real picture of it (the words and the
  sites). A sketch ordered with no searches beside it is a fault of Part 1: search now, before it goes on the list.
- Never draw, render or build in this step.

## Draw sketches

- **Read the picture protocol, `agent-context/base/picture-protocol.md`, to its last line before the first prompt.**
  It says how every drawing is asked for, drawn, checked by you and judged by fresh critics, and what its review in
  the project holds; this part adds only what is the playbook's own. Give it to every critic you send a drawing to.
- **The time rail, the scene that shows the life's events in time order, holds at most 2 drawings.** Every other
  event on it is a real photo from the internet. The owner: "Too much sketch used in time events", "max 2", "You need
  to find resources in the internet."
- A drawing is a picture like a photo and is judged by the same rules: of the thing the sentence names, and of that
  thing's own story. A drawing of a type of place or thing (a hospital, a corridor, a bed, a figure in a gown) is a
  stand-in, and the owner refused one: "Where this shitty image about plastic surgery came from". A drawing the video
  shows twice is a repeat. When the words name a type of thing and no picture of the real thing exists, the sentence
  goes, not the drawing.
- Before you draw a sketch on the list, search the internet for a real photo of its moment, legal to use and taken in
  that time (constitution rule 40). When you find one, use it in place of the sketch, with its credit, and draw
  nothing. The owner's words: "I prefer generic real photo from the internet from self-sketched photo from the model in
  the time rail." Search all three before you draw:
  1. the person at that event;
  2. the work itself: a trailer picture or a publicity photo that is in the public domain;
  3. the place, the thing and the year without the person: a 1940s weaving mill for "his mother was a weaver", a 1950s
     newsroom for "he became a reporter", army recruits of that year for a service in the army.
- Wrong: an army year drawn because no photo shows the person as a soldier, while a free photo of recruits of that year
  exists.
- An event of the time rail that has no photo after the three searches, once its 2 drawings are used, gets no frame of
  its own: its words are spoken over the photo before it.
- A sketch-list line with no searches beside it is sent back: make the searches yourself, and draw it only when they
  find nothing. The opening strip's role drawings are the one exception: they are always drawn (the style says why).
- Draw only the sketches on the sketch list, one for each sentence that has no usable picture and an interesting
  moment, each by the picture protocol, the drawings of the opening strip as much as those of the time rail. Mark each
  drawing as an illustration, with the sentence it is for and the facts it was drawn from. Draw the video's person
  through the model server's `POST /v1/images/edits` (FLUX.2 klein), the person's free photo as the reference: write
  the drawings as one list file (`ref_dir`, a `<look>_look` sentence per look, and `jobs` with `id`, `look`, `ref`,
  `seed` and the third pass as `prompt`) and draw it with `mvs draw <list.json>` (`--only <id>` and `--suffix=-b` for a
  redraw), run in the background. It starts the model server when nobody answers and prints each picture's seconds the
  moment it is drawn, so each picture goes to its critics while the next one draws.
- For a drawing of a role or of a work, ask the blind critic of the protocol's part 7 a third question: does it show a
  design a viewer would know as that work's own? A role is kept only when the critic named it without being told
  ("a starship captain on his bridge" for Picard, "Scrooge with a candle and a ghost").
- A drawing that stands for one of the person's roles shows the sign a viewer knows that role by: the starship's
  bridge, the wheelchair and the school of gifted pupils, the skull, the dagger. A picture of the stage or of an actor
  bowing stands for no role and is never drawn, and neither is a show the person was in as himself or herself (a fashion show, a
  survival show). In a video that tells the person's death, no role drawing reminds of one (a morgue, a coffin, a sickbed). **Why:** of fourteen role drawings in one opening strip, the owner
  recognised one; three stood for no role at all.
- Draw that sign as the kind of thing it is, in your own design, never as the work's own design of it: its ship, its
  uniform, its costume, its helmet, its creature, its emblem, its stage picture or a known shot of it. No logo and no
  lettering. ❌ "A bald captain in a red and black uniform on the bridge of a saucer-shaped starship." ✅ "Seen from
  behind, a man in a plain dark jacket alone at a wide window full of stars." When the critic's answer to its third
  question is yes, write a new description and draw again. **Why:** three role drawings of one opening strip showed
  a series' own ship and uniform, a film's helmet and a creature of a work the video never named, and a copyright
  review of a later video sent all three back.
- Draw only interesting moments. The owner's words: "When you are sketching, drawing some images to enrich content,
  do not sketch non-interesting images, like showing someone walking on the street or showing that some kids have
  some issue with father or mother or someone is talking to someone. No, we sketch interesting stuff like in a scene,
  like a murder scene, a scene in some spaceship, a scene in a film. You know, it have to be interesting." An event
  with no interesting moment to draw stays without a drawing.
- A real accident, injury or death of the person is drawn only as the sources say it happened: write beside the
  drawing the facts of the note it shows (who, where, what the horse, car or body did, in which order), and compare the
  finished picture with each of them. A picture that shows another course of events than the note, or any course the
  note does not hold, is not used: the sentence stays over the person's own photo. The owner, of a drawn horse accident:
  "remove the image with the horse accident because it's not correct. We can do the video without this image."

## Scene designer

- Build each scene from its checked scene plan: the tool the plan names, the pictures the plan names (usable media
  files and the drawn sketches), and one event for each change the plan lists, placed at the word that names it.
  Where the narration has word times, start each event at its word; where it has only each animation's start and end,
  place `at` from the word's place in the sentence.
- Never choose a picture, a tool or a move the plan does not hold: when the build needs one, the plan is changed
  first, in "Words against plan". Never `object:` or `make:` pictures of the library, and no icons.
- A sentence of the plan that lists two changes has two events, never one.
- Every scene's first animation holds an event, also when the tool shows its photo from the first moment (a time
  rail's first frame, a spotlight photo, a memorial, the question's pause): the build refuses a first animation with
  none before it draws anything. Give it the move, caption or focus at the word that
  names its thing, and put a lead-in sentence into the same animation as the words that bring the tool's first event
  (a memorial's death, a caption's place). Before the build, list each scene's first animation with its events.
- A film reel's `caption` shows only at a `caption` event that names its frame: give every caption one, at the word that
  says it, or the caption never appears.
- When a quote is another person's words about the subject, the face on the quote card is that person's: their words
  over a photo of the subject are heard as the subject's own.

## Script quality gate

A fresh subagent plays this step: it wrote none of the script, and it judges one thing, whether the script tells a story that a
listener follows. The owner: "I want a special step as a quality [gate] for the script before making the video. That makes sure
it is not ... just throwing fact ... make sure that smooth transition between sentences, make [sure] there is cause and effect,
[that] there is explanation for everything and not some information from hidden context. And it should be a subagent."

**You who send it:** give it this part as its instruction, the bare spoken words in their scenes with the numbers of
`script.md`, and nothing else: no thread, no links, no notes, no word about what an earlier round found. Give it the path of the
research note for part 3 alone. No voice is made before it has passed the final words.

**1. Listen.** Read one sentence at a time, everything after it covered. Write one row for each, `| <line> | <what a listener
who never heard of this person now believes happened> | <where the people are now, and the words that took them there> | <what they ask
now> |`. Never fill in what you know of the person, and never correct a row from a later sentence. In the third cell quote words that say
who went, where to and that they arrived. A sentence that only said who somebody is ("she led the first crew to the island"), or "she
goes" without a place, takes nobody anywhere: write `still <the place before>`. When a later line speaks of a place where nobody has
arrived, that is a `jump`, and the fault stands at the line where they should have left.

**2. Ask six questions of every line**, from the spoken words before it alone. Each `no` is one fault:

- `thrown fact`: does the story need this line? Take it out, or swap it with its neighbour: when nothing breaks, it is thrown in.
  Three lines in a row that each only add what happened next are thrown in too, however true. A detail that lets you see a moment, or
  like or fear for somebody, has its job when the next line goes on from it. ❌ "She had a gift, he wrote." The next line speaks of a
  contract. ✅ "She made each pupil feel loved the most, he wrote. And it was him she asked to come along."
- `jump`: does it answer what you asked after the line before, or turn away from it for a reason you heard? A year, a name or
  "then" leads nowhere. Listen hardest at each change of scene.
- `no cause`: do the words say why this happened, and later what came of it? For each "so" and "because", say who did the second
  thing and what the first one threatened, gave or took from them. When you had to think of a step yourself, it is missing.
  ❌ "Her landlord heard the piano. So she moved to Vienna."
- `not explained`: could you tell a friend who each person is, what each place, thing and hard word is, and why it is in the
  story? A name with no job, an effect with no picture of it and a feeling with no reason are not explained. Nor is a thing
  the person is or wants (a voice, a skill, a title, a record) when the words say what it is and not why it is rare, hard or
  worth wanting: say from the spoken words what stands in the way; when you cannot, it is this fault.
- `hidden context`: did you understand it from the words heard so far alone? It fails when you needed a later sentence, the
  title, a fact you happen to know, or a guess at what "it", "this" or "they" means, and when it says what a story meant before
  that story was told ("had to learn to laugh").
- `broken piece`: is every sentence whole when you say it aloud alone, with who and what in it? Take each question and its answer first: an
  answer such as "Now, yes." or "Never." fails, also when you understood it, since the voice speaks it like a question or a shout.

**Then ask who this video is about.** Read the words again up to the line where the story of the video begins, and fill in this row from them
alone, quoting the spoken words: `| what the person did for a living | a best-known work or deed by its name, and what it is about | why people
knew them |`. An empty cell is one `not explained` fault at the line that names the person, also when you know the name yourself: millions of
viewers do not. A job in front of a name ("the writer Nora Lind") fills the first cell alone. ❌ "The painter Karl Brandt wrote these words. But
he did not mean his pictures." ✅ "Karl Brandt painted harbours at night. His Black Ferry, a ship with one lit window, hangs in Oslo, and
people queued for it."

A thing you would only like to know more about is no fault, the person of the video excepted. Leave the detail out and read on: when the next lines still make sense and
you believe the right thing, the story may leave it open. ❌ "He caught a cold on the ship" · fault: how did he catch it? ✅ "The judge
sided with the owner" · fault: nobody said that the quarrel went to a court. A question that the very next line answers is none either:
it is what pulls the listener on.

Never clear a fault because it is small, because the length leaves no room, or because the maker must have had a reason: the
listener has none of these.

**3. Write each fault with its mend.** Only now open the research note. One line each:
`fault · line <number> · <its kind> · "<the words>" · <what the listener misses> · "<the new words>"`. The new words say the missing
step from the note. When the note holds no such step, the mend takes the line out. When the new words make the script longer, name
the line that goes for them. Never write a link the note does not hold.

**4. Close the file** `script-quality-gate.md` with `Script faults: <count>`. At 0, add `## Last hearing`: every final spoken line,
word for word, as one friend tells it to another, `| <number>. <the line> | <the words heard before that made you expect it> | yes
or no |`. Quote those words. A question that fits after any sentence ("so what happened next?") is a `no`. The first line of a
scene says `yes` only when it answers what the scene before left you asking, or says why the story turns away from it.

**5. Mend and send it again.** The maker mends every fault, then a new subagent that never heard the script takes the whole step
from part 1. When the same scene fails twice, write that scene anew from its events, never patch it a third time. A line changed
after the gate passed (by a later step, for the voice, for the length) goes back to the subagent that passed it, with the whole
script, and it writes the last hearing anew. The build compares the heard lines with the words the project speaks, and refuses
the voice when one word differs, when a line has no `yes`, or when the count is not 0. **Why:** the listener's questions stood
inside the words rule check, among all other rules about words, and its checker ended on 0 broken rules with three jumps written
down as warnings. The owner, of that video: "No natural smooth transition / No logical sequence of sentences".

## Script entertainment

This step starts once the script quality gate found 0 faults, with two subagents that did not write the script. The owner:
"another step which is entertainment checker ... make sure that the script is [entertaining] enough and it makes sense to listen
to it and it's ... [cozy]", played by "two subagents, the first one apply, the second criticize". A script can be clear in every line
and still be nothing one wants to hear.

**The order, all in `script-entertainment.md`, each under its heading:** `## Improvement 1` (the first subagent), `## Critic 1` (the
second), `## Improvement 2` (the first again, from the critic), `## Critic 2`, `## Improvement 3`. Keep the same two subagents through
all of it: the first gets the script, the research note and this part, the second the bare spoken words and this part. The build
refuses the voice while one of the five is missing. Then the subagent that passed the script quality gate hears the whole new script
and writes its last hearing.

**What makes it entertaining.** The first subagent looks for each of these in the script and writes what it lacks; the critic judges
each from the words alone and quotes the words that do it:

1. **One question carries the video.** The listener can say it after the first two scenes, each scene answers a small part of it, and
   it is answered only near the end.
2. **Something can be lost.** The words say what, before the outcome, also in a quiet story: a friendship, a home, a wish.
3. **The outcome is held back at the best moment.** Hearing a danger or a choice first and its end later makes suspense; hearing an
   end first and asking how makes curiosity; a fact that goes against what one expected makes surprise. The script holds at least one
   suspense and one surprise, each from the note.
4. **Somebody does something.** A row of small actions in one place pulls the listener along by itself ("She lit the lamp. She went
   down to the cellar. The door was open."). A summary ("She had a hard year.") does not. The peak and one more moment are told so.
5. **One detail nobody would make up** in every scene: a thing, a price, a word somebody said, from the note.
6. **A smile or a warm moment**, where the story allows it, from what really happened. Never a joke of the narrator's, never at the
   person's cost, never beside a death.
7. **It is good company.** It sounds like a friend who tells it by the fire and likes the person: plain words, short and longer
   sentences in turn, one thought in each, a breath after a heavy line, and now and then one sentence on what it meant. A row of
   sentences built the same way is a list, and a sentence nobody would say aloud to a friend is written anew.
8. **The end pays back.** It answers the question, brings back something from the beginning, and leaves one feeling to go to sleep with.

**The first subagent** changes the words where they lack one of these, and writes each change: the line, the old words, the new words,
which of the eight it serves, and the event of the note it comes from. It reorders, tells a moment slower, brings a detail or a small
action from the note, and takes out what bores. It keeps every rule of the script: the length, every fact as the note holds it, no
teaser and no promise of what comes (constitution rule 2), no invented thought, weather or word, and every link the gate passed.
More words for one moment are paid for with the dullest line. Under `## Improvement 1` it lists what changes for the listener and at which
second, and fills or cuts every stretch of more than 15 seconds with no change. It also reads the spoken words of the channel's last five
videos, whose samples in `studio/samples/` you who send it name by their paths (the five with the latest public times, scheduled ones included), writes one line for each on how it opens, turns and closes, and changes this script where it
does the same ("Make each video a story of its own" of the entertainment protocol). In `## Improvement 2` and `## Improvement 3` it answers every point of
the critic: changed, or why the note does not allow it.

**The critic** reads the words once, aloud, as somebody who came home tired and may swipe away at any second. It writes the
line where it would have left and why, the line it would tell a friend tomorrow (none is a fault), a score from 0 to 10 for each of
the eight with the words that earn it, and for each score under 7 what it wants to feel there and at which line. It writes three answers
more, without being told the plan: the question the video answers, with the line at which it was clear; what it felt at the line it would
tell a friend, in one word; and each sentence that could stand in a video about any other famous person. You who send it compare these with
the plan ("Compare what a listener got with what you planned" of the entertainment protocol). It judges the second
time from the first word again, and says of each earlier point whether it is better now. It never asks for a fact the note does
not hold, and never praises to be kind. When a score is still under 5 in `## Critic 2`, `## Improvement 3` writes that scene anew.

**Why these eight:** listeners liked the same story better when its outcome was held back, told first or came unexpected (Brewer and
Lichtenstein's experiments on suspense, curiosity and surprise); any row of actions makes one ask where it leads (Ira Glass of This
American Life); a story says in small steps why to keep listening, with one thought to a sentence (NPR Training); and there are stakes
in the gentlest true story (the Royal Television Society on factual television).

## Words rule check

- The two steps before this one judge how the script leads and whether one wants to hear it. This step judges every other rule about
  words, on the script they passed. A line you change goes back to the script quality gate, as its part 5 says.
- Refuse as `major`: a `PEAK:` line that does not name the highest ranked event, or that event told as a summary; an
  outcome said before its choice; a script with no `IF:` line; a scene whose sentences could change order; a second
  praise of the person; and, in a script file that names no link kinds, three lines in a row where the same person only
  goes on.
- Run this step on the finished script, before any voice is made, with a fresh subagent that wrote none of it, and
  give it this part as its instruction. It reads the constitution, this playbook, the style, the type,
  `instructions/script.md` and `instructions/fact_check.md` to their last line, and checks every rule about words against
  the script, scene by scene, one by one. It reads each sentence alone, up to its full stop, as a listener who cannot see
  the text, and refuses as `major` one that sounds unfinished. Every fix it writes keeps
  the script inside the style's length (about 2.2 words a second for the whole narration, its pauses included, then the
  recordings added; a Short's narration stays under about 170 s, which 320 words in 22 lines already fill): a fix that adds words
  names the event it cuts to pay for them, the one with the lowest score first. **Why:** two
  rounds of this check on singer Shorts wrote fixes that together added 60 words to scripts already near 180 seconds,
  and each round's rewrite came back with new faults from the cuts made blind. The rules it checks: at most one number to a
  sentence and each one a viewer can feel (rules 5, 6, 24); no sentence the voice needs more than about 6 seconds
  for (count about 2.5 words a second); the hook's length and what it holds; each sentence led to by the one before
  it, a new scene by its first words (rules 5, 43); each fact said once (rule 35); every person or animal the words
  put in harm's way with what came of them; every claim as strong as its source line and no stronger; every fact,
  number and name in the research note; the parts the style keeps (where it is, going there, the closing line).
  It also refuses as `major`: a script file with no `THREAD:` line, a scene with no `LEFT OPEN:` line, and a scene
  whose first sentence answers nothing the scene before left open (read each pair of scenes, and write what the viewer
  wonders at the end of the first and which sentence of the second answers it; a year or a name as the only link is no
  answer); and a scene that only adds the next fact, which it finds by asking what changed for the person between the
  scene's first and last sentence. It refuses as `major` a story of someone saving or helping others that does not say
  who was in danger, from whom, what the person did and what came of it, and a death the script leaves after one sentence:
  it looks in the note for what the death did to the subject and for the subject's own words on it, and names them in the fix.
  Where the "Scriptwriter" part asks for `WORK:` lines (not in the style `quotation`, which tells the story of one saying, nor in a video
  of one angle), it
  refuses as `major` a script with fewer than three of them, or with a part of one that is empty, is not
  in the spoken words, or does not do its job: it reads only the spoken words and says in its own words what each work is
  about, what the person did in it and one detail of it. A work it cannot tell this of is only named.
  It lists every person who does something for, to or with the video's person (sends, gives, buys, refuses, calls, visits), and
  writes beside each, from the spoken words alone, who it was and why they did it. It refuses as `major` one with an empty place
  while the note holds the answer, a "somebody" or "someone" above all.
  It lists every sentence that speaks of a marriage, a wedding, a husband or a wife, writes beside each to whom, from that sentence
  alone, and refuses as `major` one that gives no name, also when the next sentence gives it. It refuses parents who are not called
  the parents ("born to Danes who moved") the same way.
  It refuses as `major` a death told in a word a listener may not know, or in a softer word, or with a circumstance in the place
  of the reason: it says in its own words what a listener who hears the line once believes happened, and why.
- It tests the script validation's answers, never trusts them: it covers each line's `link`, reads the line and the one before
  it, and says for itself how the second follows. It refuses as `major` a link that holds only in the `link` field and not in
  the words a listener hears, a link the research note does not hold, a fact with no job in the story, a thread the spoken words
  do not begin and do not come back to near the end, and a script with no `script-validation.md`.
- It refuses as `major` a sentence that another finished video of the same person says too, in the same or nearly the same words:
  it reads the spoken words of each such sample in `studio/samples/`, and lays the line that says who the person is, the line
  that leads into the story and the closing line of each beside this script's. The person's quoted words are left out. The fix
  names another fact of the research note, or other words.
- A line whose words change after the check found 0 broken goes back to the same checker, with the line before and the line
  after it, before its voice is made. The checker reads those three as part of the whole and writes the new count of broken
  rules at the end of its file. A line changed for the voice alone (heard wrongly, sounding acted) is a changed line too.
- When a script goes to a second round of this check, give the new critic the decisions the earlier rounds settled, each
  with the rule that settled it ("the closing line names the song by its title, since the letter before it already said
  nobody would play it: rule 35"), and tell it not to reopen them. A fix that puts back words an earlier round took out
  breaks the rule that took them out. **Why:** fresh critics of singer Shorts put back, round after round, a line the
  round before had cut for saying a fact twice, and a sentence cut as weak came back as a fix.
- It writes `words-rule-check.md`, one line per finding: `broken · <the rule: its number, or the file and its part> ·
  <scene> · <the words> · <why they break the rule>`, a `warning` line in the same shape for a rule it cannot settle, and
  the count of rules broken. A jump is always `broken`, never a `warning`: a line that follows "only loosely", a link the note does
  not hold, a change of scene with nothing that leads over it, and years nothing is said about. "The note has no link" and "the
  length leaves no room" excuse none: the fix says the step between, or takes one of the two events out and gives its words to the
  others. A rule it cannot settle from the words alone (what the picture shows) is left to your own look at the built video. **Why:**
  of the 13 rules a Short's built video broke, 7 were in its words alone, and each cost a whole build to find.

## Scene review

These are the checks of the built video. You run them yourself, once, before the video goes to the owner.
Start no subagent to check the built video: the owner, of the helper that did it, "Remove this step from flow", after
"hurry up", "Skip steps" and "Save tokens". Fix every `major` fault below that you see, build again only the scenes it
touches, look at those scenes, and send the video.

- Refuse as `major` music that does not fit the story: read the track's `mood` in `assets/sound/index.json` beside the one word
  for the story's feeling, and refuse a track made for another person, or one of 30 seconds that repeats under the whole video.
- Refuse as `major` a video of a singer or a musician whose song stops after its own scene: when `flow/research-enhancement.md`
  names `Music of the person`, listen ten seconds after the song's scene, or in three scenes when two recordings or more are
  named, and hear the person's own music quietly under the narrator, with every spoken word clear.
- Refuse as `major` a recorded song or a film's sound that nobody tested on YouTube: list every sound of the video that was not made for
  it, and read beside each, in `flow/research-enhancement.md`, its `YouTube test: not blocked <link>`.
- Refuse as `major` a sound effect on what moves (a whoosh as a scene opens or a photo slides in, a ding, a pin drop): read
  `soundSet` in the build folder's `direction.json`, which is `none`, and listen to the first two seconds of three scenes.
- Refuse as `major` a video about a person with no film and no sound of them when `flow/research-enhancement.md` names one, or
  names fewer places searched than "Research enhancement" lists. Send it back too when a film is written off there because no
  sentence spoke of what it shows.
- Judge each rendered scene against its words. Cut a still of every second of the built video, each named by its second
  (`t036.jpg` is second 36), and read each beside the words spoken then.
- Refuse as `major` one thing of the story shown with two looks: put the stills of every scene that shows it side by side, and ask
  whether a stranger would call it the same coat, house or car. Refuse as `major` a place shown as the person's own that is not
  theirs, and an object on a still that did not exist in the year of the words.
- Mark a sentence when its picture shows another person, place or year than the words, shows nothing of what the
  words name, or has not changed for more than about 6 seconds.
- Refuse as `major` a photo in which the person does or wears something the words of that second do not speak of: write beside each
  still what the person does and wears, and name the word that explains it. An instrument, a stage headphone, a racing suit or a
  weapon with no such word goes back to "Scene plan", and so does a smile or a laugh at words of a death, a loss or an anger.
- Refuse as `major` a still in which another person's name can be read beside the person (a name card on a table, a badge), and a
  still whose subject is a sign with a part of its word cut off: read every word in the photo at full size.
- Refuse as `major` a video that looks like another finished video of the same person: lay the stills of both side by side, and
  send back every picture that stands in both, the opening portrait first. An opening portrait with a `planned_second_use` stays
  only when it is plainly cut in another way than in the other video.
- Look at every portrait of the person in the media before you pass the opening. An opening photo with the mouth open
  mid-word, the eyes away, or lettering or a busy wall behind the face is a `major` fault when another portrait does
  better.
- Count the drawings on the time rail (its pictures whose `pictures` entry says `"drawn": true`). More than 2 is a
  `major` fault of the whole scene, and so is a drawn moment that a real photo of its time would show. Search for that
  real photo yourself before you pass a drawing: when you find one, the drawing is a `major` fault, and the scene goes
  back with the photo you found.
- Refuse as `major` a `film_reel` frame with a caption that no `caption` event names, and another person's words shown
  over a photo of the subject.
- Refuse as `major` a drawing of a real accident, injury or death whose picture differs from the research note's
  account of it: read the note's lines on the event, list what the picture shows beside each, and send back one that
  shows something the note does not say.
- Refuse as `major` a sentence that names another person (a mother, a father, a partner) while the screen lights,
  marks or zooms the subject's face, or brings in a new portrait of the subject, and one that brings in a new person, by
  name or not ("a man asked him"), while the face of the person before is still shown: read every sentence with a family
  word, another person's name or a person with no name beside its stills, and ask whose face a viewer would take it for.
- Refuse as `major` a photo with a stranger in it, beside the subject or alone, at words that speak of somebody else ("a friend
  said"), a co-star the words do not name (a kiss in a film) at words of the subject's own marriage or children, and a caption
  over lettering in the photo.
- Read every caption on the stills beside the words spoken then, and refuse as `major` one that says again what the voice
  says, sums the sentence up or names a mood ("Borrowed shoes", "A contract"), and a name on a photo that does not show that
  person ("Scene plan", captions).
- Refuse as `major` a sweep, a flash or another effect the constitution allows once that is seen twice (rule 37): count it on the
  stills of the whole video. Mark every still that shows neither a photo of the story nor the thing its sentence names, only the
  design's own thing (a train, a road, a sea), write beside it what a viewer who was told nothing takes it for at that word, and send
  back each one with no answer, and every one after the first between two photos.
- Refuse as `major` a video whose special design runs through all of it (constitution rule 44, step 5): write beside each scene
  "design" or "full screen", and send the scene plan back when no full screen photos stand between the opening and the quote, or
  when a later scene in the design has no moment that asks for it.
- Refuse as `major` an opening whose design says nothing with its words (constitution rule 44, step 3): look at the first scene's still,
  read only the words spoken in it, and say why the person's photo hangs, lies or stands in that thing. When you need a later scene or
  the plan for the answer, the opening goes back to the scene plan. Do the same for the scene that shows the words again.
- Refuse as `major` a photo at a death that a family would not put on the funeral card (a party, a laugh, revealing clothes).
- Refuse as `major` a video whose closing question is not a `depth_photo` scene: look at its stills for the background
  blurring and darkening while the person comes forward. A new version of a finished video keeps the ending it has.
- Refuse as `major` a line spoken with a feeling the lines round it do not have. Read the build's "sounds acted" notes, and listen
  to each line named, to every quoted outburst and to the line before and after it.
- Refuse as `major` a face cut by the edge of any picture's frame, a small window inside a scene too (constitution rule
  12): look at every window's stills across its whole move, not only the main picture. The owner, of a singer's face
  slid half out of the opening's stage window: "Faces are moved in this video out of the box".
- Refuse as `major` an award on screen (a gold or platinum record, a statuette, a trophy) that the research note's
  awards line does not hold for that work, or that is of another kind than the one it holds: read every award on the
  stills beside the note's awards line for its work.
- Refuse as `major` an award the words name that the screen does not show as itself: search the script for every award
  (Oscar, Emmy, Grammy, a medal), and look at the still of the second each one is said.
- Look at every camera move of the video in stills a fifth of a second apart (`ffmpeg -ss <start> -t 3 -i <video> -vf
  "fps=5,scale=270:-1,tile=5x3" -frames:v 1 <sheet>.png`): a still a second hides a move that takes one second. Refuse as
  `major` a move to a part the words spoken then do not name, and one that goes down and then up, or the other way round
  (constitution rule 32).
- Refuse as `major` a video whose first picture is a drawing, and a photo the camera crosses back and forth: write down
  each photo's camera stops in order, left or right, and mark a stop it already made or a turn back (constitution rules
  27 and 32).
- A fault goes back to the step that owns it: a wrong or missing picture or move to "Scene plan" and "Words against
  plan", a scene that is not built as planned to the scene designer. After a fix, and on the upload builds (another
  voice take or speed), look only at the full-size stills of the spots that changed.
