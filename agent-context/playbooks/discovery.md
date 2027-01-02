# Playbook: discovery

Fits: a video about one discovery, a finding about the world or a proof, told so that an average person enjoys it and can tell a
friend about it. Not for a lesson the viewer practises (`teaching`), a news event (`news-report`), a life (`who-is`) or a product.

Entertainment comes first, keeping up to date second. The viewer does not have to be able to explain the science afterwards.

Every video of this playbook:

- Is about one discovery. Its name and its first sentence say the worst or most extreme thing its story holds, as something one can see, in words
  a stranger to the topic understands, over a real photo or film. The second sentence says what was found.
- Is made for the average person ("For every worker").
- Gives the interesting parts most of the time and makes the others short, by score.
- Says how sure the finding is.
- Is told by one narrator, with no greeting, no goodbye and no host on screen.
- Has the look of its own that "Scene plan" gives, never the look of a video about a person. The user: "why you using same actor design for
  discovery videos (tags, pills, film tabs)".

Styles:

- `discovery-important`: it changes people's lives or will: what changes, for whom, how near it is, and its harm.
- `discovery-interesting`: it surprises, also with no use: the strange fact and the explanations the viewer can weigh.
- `discovery-boring`: few people care: the one thing anybody would repeat, and the answers to what a curious person asks about it.
- `discovery-hard`: too mathematical or too deep to explain: the question, the people and what the answer changes, never the method.
- `discovery-known`: not recent, above all one everybody knows, such as fire: who made it and how, what it did to life, and what if it had
  never been made.

A project of this playbook names its style in `videoStyle`. `mvs workflow --style <style>` prints the steps. Each step makes one
decision, leaves one file and is checked before the next one starts. A step whose check is "fresh" is judged by a subagent that
made nothing of this video and gets only what its part names.

## For every worker

- **The viewer is an average person, with the knowledge an average person has: not an expert, and not stupid.** Explain or replace
  what only people of the field know. Never explain what everybody knows, and never praise the viewer for following. ❌ "Proteins,
  tiny machines made by ribosomes, carry a sex marker." ❌ "A tooth is the hard white thing in your mouth." ✅ "Tooth enamel keeps
  proteins for hundreds of thousands of years, and one of them is found only in males."
- Keep what the sources say apart from what you conclude. "Suggests" never becomes "proves", and a claim nobody has checked is told
  as a claim, with the name of who made it.

## Choose the discovery

- Take the one the request names. When it names none, take it from the pending list your project keeps; when there is no list, or
  every entry is done, search for new ones as the research protocol says, newest first, and never take one that was covered before.
- Decide what kind of discovery it is, since the steps, the flow and the design follow from it. Ask these questions in order and stop at
  the first yes:
  1. Is it older than about two years? `known`. One most people never heard of gets one more sentence that says what it is.
  2. Is its method beyond one plain comparison, as with a proof? `hard`.
  3. Does it change how somebody lives, or will it soon? `important`.
  4. Would an average person tell a friend about it? `interesting`.
  5. None of these: `boring`.
- Weigh a discovery that is disgusting to see or to think of (parasites, animals full of blood, rot, what comes out of a body) against the next one
  of the list, and leave it when disgust is all it has. Write into `chosen-discovery.md` what its pictures would show. When its story is worth it,
  "Scene plan" says how such a thing is shown. The user, of a worm lured with ticks full of blood: "No [disgusting] discovery", and later: "when you
  really need to show a bug or snake [or] anything [disgusting], it don't need to be full screen".
- Before you take it, tell it in two everyday sentences: what is normal, and what is different here. When they need a lesson in the field first,
  weigh another discovery, or the kind `hard`.
- Judge as the average person, never by what the field or its press release says. Each kind has its style, `discovery-<kind>`. When the kind
  does not fit the style the video was started in, stop and start it in the right one.
- Write `chosen-discovery.md`: the discovery in one plain sentence, its date, who made it, its first source, the kind and why.

## Viewer questions

Think like a curious reporter who hears of this discovery for the first time and may ask anything.

- Write into `viewer-questions.md` every question you would ask, at least 12, before you read a second source. Ask of the thing: what is it,
  what does it look like, how big is it, where is it, how does it live or work, what does it eat or run on, what is odd about it? Ask of the
  discovery: who made it, when, how exactly, **why only now and not long before**, what did everybody believe until then, what comes next?
  Leave out a question that makes no sense for this thing, and add those only this thing raises.
- Fresh check: a subagent gets only the one plain sentence of the discovery and writes its own ten questions. Add those you lack.
- Mark the ones a viewer wants answered most; what both of you asked is a good sign. Keep one row each: `| <question> | wanted: much, some or
  little | <answer> | <source> | <the line that tells it, or why it is left out> |`. The research fills the answer and the source, the script
  the rest.
- The questions are for choosing, never a list to work off in the video: a dull answer stays out or gets half a sentence, also when everybody
  asked, and a surprising answer to a question nobody asked goes in.

## Discovery facts

- Read the research protocol, `agent-context/base/research-protocol.md`, to its last line before the first search.
- Search the questions of `viewer-questions.md` too, the much wanted ones longest, and write each answer with its source into its row. When
  nobody has answered one for this very thing, take what is known of its close relatives and say in the answer that it is about them.
- Read the paper itself when there is one, and at least two good reports by others. For a known discovery, read at least two good
  histories of it.
- Write what was done, what was found, how the finding was made and how sure it is: proven and checked by others, published, claimed
  and not checked, or a first sign. Write the other explanations experts give beside it.
- Each fact has its source and the source's date. When two sources disagree, write both and which one you follow.

## Discovery people

- Find who did it, what they were looking for, what stood in the way, what went wrong, and the moment it turned.
- Search for the worst that happened around it: who died, who lost everything, who was in danger, robbed, laughed at or wrong for a lifetime. The
  name and the introduction are made from it.
- For a known discovery, find the background of the person or the people too: where they came from, what they did before, and what
  the discovery brought them or cost them. Where no single person is known, find the people who used it first and the traces they left.
- Write each event with its year, its place and its source. An event with no source is not written.

## Discovery effect

- Find what the discovery changed in life, the good and the bad, each with one example an average person can feel.
- Find what people do now because of it, and what they build or test next.
- For a new discovery a few lines are enough: what it can be used for, and what is tested next.

## Discovery media

- Collect free photos, films, sounds and 3D models of the thing itself, the place, the people and the tools they used. For a known
  discovery, collect old photos, paintings, drawings and objects of its own time from museums and archives.
- Read each licence on the item's own page, and keep each file with its source, its author and its licence.
- Write which part has no picture, in `gap-list.md`. The first picture of the video has to be a real one: when none is free, say so
  there first.

## Explain in full

- Write `explanation.md` from the three notes, in these parts, each with the facts it rests on: the name and what it means; the result;
  what it is good for; how it works or lives; who made it and how; why only then; what it did or does to life; how sure it is; what comes next.
  The answers of `viewer-questions.md` stand in it.
- Explain it completely here, the hard parts too. This file is the truth the script is checked against.
- Fresh check: a subagent reads each sentence beside the sources and lists every one that says more than its source. Mend until the
  list is empty.

## Explain simply

- Write the same explanation for the average person, at most 200 words, then in one sentence.
- Begin it with what is normal and why that matters to anybody, and only then say what is different here. ❌ "This animal destroys most of its DNA."
  (What is DNA good for, and what should happen to an animal without it?) ✅ "Nearly every cell of your body keeps the whole plan you were built
  from. This animal tears up more than half of its plan, and lives."
- List what a viewer has to learn before the story makes sense, one row each. One such thing is easy to carry, and each more loses viewers: drop the
  parts that need another one, or weigh another discovery. The user, of a video that wanted ten new things learned: "I don't understand a [shit]".
- Choose one comparison with a thing everybody has held or seen, and write where the comparison is wrong, so the script never uses
  that side of it.
- Write the level: `open` (understood in one sentence), `one step` (one idea has to be explained first) or `closed` (the method is too
  mathematical or too deep). A `closed` discovery belongs to the style `discovery-hard`: when this video is in another style, go back to
  "Choose the discovery".
- Fresh check: a subagent reads only the simple explanation and tells it back in its own words. What comes back wrong or is missing
  was explained badly: write that part anew and give it to another subagent.

## Score the parts

- Cut the explanation and the stories into parts of one point each, about 8 to 15 of them.
- Give each part two scores from 0 to 10. Interest: 9 or 10 when the viewer tells it to somebody the same day, 7 or 8 when it
  surprises or touches their life, 5 or 6 when it is worth a sentence, under 5 when only the field cares. Ease: 10 when it is
  understood at once, 0 when it needs a course.
- Make each answer a viewer wants much a part of its own, and score the answer, not the question: wanting to know adds a point or two, and a dull
  answer stays low.
- Mark a part `needed` when the story is not understood without it. Mark few.
- Score what the viewer feels, never how important the part is to science.
- Fresh check: a subagent scores the same parts without seeing your scores. Where the two differ by 3 or more, write both reasons and
  decide again.

## Share the time

- Keep about 12 seconds for the opening and the closing question. Share the rest by interest: 9 or 10 gets three shares, 7 or 8 two, 5
  or 6 one, a `needed` part under 5 half a share, and every other part is left out.
- A part with under 6 for ease, yours or the subagent's, is told anew in everyday words and scored again by another subagent. With 7 or more for interest
  it also gets the best picture of the video. When it still stays under 6 and its interest is under 7, it is left out, also when it is `needed` or the
  style asks for it: the viewer gets one plain sentence in its place.
- Write the seconds beside each part and add them up. About 90 seconds is normal, and no Short passes 170.

## One video or several

- Stay with one video when every part with 7 or more for interest fits into it and the average person still follows.
- When such a part would have to be cut, or when two parts score 9 or 10 and each answers a question of its own, split the discovery
  into several Shorts. Choose whichever way is nicer to watch.
- Each video of a split has its own opening and is whole for somebody who sees only that one. One line may say that it goes on in the
  next part.

## Choose the opening

- Write one first sentence for each way in that fits this discovery: the worst thing in its story (a death, a loss, a danger), the strange fact,
  what it can do, what its odd name means, the long wait for it, the people, the size or age.
- Each says one whole fact in under 15 words, with things a stranger to the topic knows. A thing nobody knows yet (a formula, dots on paper, a
  marker) waits until the viewer knows why it matters. Never open with a definition, a formula, a journal's name, a question or a
  promise (constitution rule 2).
- Say the strange thing itself, as somebody would see it who stands before it. How it came out (the scientists, the study, the test) is told
  later, unless that is the strangest part of this story. ❌ "Scientists tested twenty ancient humans from one cave, and could not find a
  male." ✅ "This cave is full of ancient skeletons, and all of them seem to be female." Keep the word that says how sure it is
  ("seems").
- A finding that is a number (how much longer, how many percent, how often) cannot be seen. Open on one real person, animal or thing behind
  the number and on what it did, and tell the number in the lines after. ❌ "With a new pill, people dying of pancreatic cancer typically
  lived about half a year longer." ✅ "A woman went hiking in Italy's mountains, after a doctor had told her she had
  only months to live."
- For a known discovery the sentence names it and says a true fact about it most people have not heard.
- Fresh check: a subagent hears the sentences alone, in another order, and says for each what it sees before its eyes, what it
  understood, which words leave it asking "what is that, and why should I care?", and whether it would listen on. A sentence with such a word, or
  one that lets it see only people at work on a test, a doctor talking or a number, goes back. Take the one it understood rightly and wants most. When that one does not say the finding, the second sentence says it. Never fall
  back to a duller one because it is clearer or holds more of the finding.

## Idea order

- Write the outline from the chosen opening, the parts and their seconds, in the order the style gives. Move a part only when it is not
  understood in its place, and write why.
- Write beside each scene the one new idea it brings, its seconds, and the facts it tells. No scene brings two new ideas.
- Every scene stays on this discovery and its evidence: the people, the find, what the find shows, how sure it is. A scene that leaves the find
  and starts on the field's general story (what fire gives people today, how many die of smoke, what other researchers once found) starts another
  video inside this one, and goes (the design critic of the fire Short, 2027-01-02: "the story is over and a different video starts"; the owner, on
  its turn from the campfire to a modern kitchen: "What the fuck is this transition").
- A sentence that changes the time, the place or the kind of people is a scene change, and a scene change falls in a pause of the voice
  (constitution rule 5): never cut the picture while a line stands there, and never let the last 10 seconds before a change carry more than the
  line the next picture can pay for.
- Tell the story in one line: what is normal, what is different here, and why anybody cares. Hold each scene against that line, and take out a side
  fact that it does not need (relatives of the thing, its history, a second odd side), however nice it is alone.
- Write a working title here: the strange thing of the opening, as a plain statement, never the test that showed it. ❌ "No male found among 20
  ancient humans from one cave" ✅ "The cave where every skeleton seems to be female" The step "Name and opening" picks the name the video gets.
- Fresh check: a subagent reads the title alone first and says what it sees and whether it would tap it. Then it reads the outline and
  names every place where an idea comes before what it needs. Mend until it would tap the title and names no such place.

## Scriptwriter

- Write from the outline and keep to its seconds, at about 2.2 words a second counted over the whole video, its pauses
  included (constitution rule 5).
- Use at most one word of the field in the whole video, and say what it means when you first say it.
- Keep to the one comparison of the simple explanation, and never use the side on which it is wrong.
- Put a fact inside what somebody did, where the story holds it.
- Say once how sure the finding is, where the story tells it.
- Say when each important event happened, in the line that tells it first: the find, the test, its publication, an approval, a price, a
  quarrel, a death. Give the month and the year for what happened in the last two years, and the year for the rest. "Years later", "now"
  and "recently" are no dates. ❌ "Years later, scientists tested teeth from this cave." ✅ "In June twenty twenty-six, scientists
  published a test of teeth from this cave." When two such lines follow each other, put the date at the end of one of them.
- Tell the chosen answers of `viewer-questions.md` inside the story, each where the line before makes one want it. ❌ "It was found in twenty
  fifteen. It eats worms. It is small." ✅ "It lives under the ground, where it hunts worms, and that is why hardly anybody ever saw one."
- The last line is one question the viewer can answer with an opinion.
- Plan the breaks as you write: every sentence ends where a pause begins, the next picture change falls inside a pause, and
  no two lines stand so long together that the caption never leaves the screen. Write the pause beside each scene's seconds
  (constitution rule 5).

## Name and opening

Do this when the whole script is written, before anybody checks it. The critics after you judge the new name and the new introduction.

- Look through the script, the explanation and the notes for the worst thing the story holds: a death, a disaster, a loss, a danger, a
  terrible mistake, somebody given up. Write down each one with its source. Where nothing bad happened, take the most extreme thing it holds.
- Write at least ten names from them, each at most 100 characters: the most provocative, dramatic and horrible ones, which make somebody stop.
  Put the worst word near the front, and leave out what calms it: the method, the journal, the name of the field. ❌ "No male marker found in
  the teeth of 20 ancient humans" ✅ "A cave full of the dead, and no trace of a single male"
- Extreme means danger, death, loss or wonder, never disgust: drop a name or a first picture that makes one turn away. ❌ "They laid out ticks full of
  blood as bait" ✅ "Told she had months to live, she took a pill that can kill"
- A name is extreme through the fact you pick, never through a word you add. Each part of it stands in the notes, and the video tells it. A
  name that says more than its source, asks a question or only promises something is dropped (constitution rules 1 and 2).
- Use only what anybody knows without the video, in the name and in the first two sentences: the thing of the discovery comes in once the viewer
  knows why it matters. ❌ "An AI broke a guess about dots on paper" (who guesses about dots, and why would anybody care?)
- Fresh check: a subagent that knows nothing of the topic gets the names alone, in a mixed order, with the title of the outline among them. It
  says what each one tells it, which words leave it asking "what is that?", which ones disgust it (those are dropped), which one it would tap first and what it expects to see then. Take the
  first one that it understood and whose video gives it that. Then it hears the new introduction, and says in the same way what it did not follow.
- Write the introduction anew from that name: the first sentence says its thing as something one sees happen, and the second says what was
  found. Judge it by "Choose the opening". Then mend the lines after it, so that each still follows and no fact is said twice.
- Write `name-and-opening.md`: the worst things with their sources, all names, what the subagent said, the introduction before and after, and
  at its end `Name: <the name>` and `Second name: <another of the ten, for the second channel>`.

## Script validation

Follow "Script validation" of the who-is playbook (`agent-context/playbooks/who-is.md`), with "the person" read as the discovery and the
people who made it. What it says of marriages, children, works and deaths holds only where the script speaks of one.

## Curious listener

A fresh subagent plays this step. Give it the name, the bare spoken words and this part, and nothing else.

- You are a curious person who knows nothing of this topic. Read the name and hear the first two sentences alone, before the rest. Write what you
  see happen in them, each word that makes you ask "what is that, and why should I care?", and whether you would watch on or swipe away. One such
  word, or a swipe, sends the name and the introduction back to "Name and opening".
- Hear the rest of the words once, then write what you would still ask the narrator, the one you
  want answered most first. Ask as you would a friend who tells you this: what does it eat, how does it work, how did they find it, why did
  nobody find it before?
- Mark each `missed` when you feel the video should have told it, or `curious` when you would only like to know more. A good video leaves some
  `curious` ones.
- The maker weighs each `missed` one: look up the answer, and tell it when it makes the story better or when most viewers would miss it. Leave it
  out when the answer is dull, when nobody knows it, or when a better part would have to go for it. Write the decision and its reason beside the
  question. When three or more were `missed`, have another subagent hear the new words.

## Set the level

- Go through every line of the script as the average person. Replace or explain each word and each step that only people of the field
  know. Take out each line that explains what everybody knows.
- Write one row for each line you changed: the old words, the new words, and which of the two it was.

## Level gate

A fresh subagent plays this step. Give it the bare spoken words and this part, and nothing else.

- You are an average person: you went to school, you read the news now and then, and you know nothing of this field. You lie on the sofa and swipe through
  videos. You hear each line once, at the speed of speech, and cannot go back. Use no knowledge of your own that such a person lacks.
- Write for each line `ok`, `too hard` with the word or the step you did not follow, or `talks down` with the words that explain what
  you knew already. Write beside it each new thing the line asks you to learn or to keep in mind (a thing of the field, a name, a second animal or
  place, a cause with more than one step).
- Mark a line `lost` when it builds on such a thing that came by only once and quickly, when it opens a new side before the last one was clear, or
  when you cannot say what it has to do with the story. Easy words do not save such a line.
- Then answer as that person, from memory: What is normal here? What is different, and why would I care? Write `lost` once more for each answer the
  words never gave, and for an explanation you could not tell a friend.
- Mark each line, and each thing it lets you see, `disgusting` when you would look away.
- Count the new things you wrote down. When there are more than you could tell a friend tomorrow, name the lines to take out, and count them as `lost`.
- Close the file with `Level faults: <count>`, all marks but `ok` added up.
- The maker mends each `disgusting`, `too hard` and `talks down`, and a missing answer to what is different or why one would care. It weighs each `lost`
  line: mend it or take it out when the story hangs on it or many stand close together, and keep it, with the reason beside it, when one can miss
  it and still follow. The user liked a video on the first stars in which a listener had been lost at some lines, and turned down one in which nobody could say
  why it mattered. Then another subagent hears the whole script. The voice waits until no fault is open that had to be mended.

## Script facts

A fresh subagent plays this step. Give it the script, the full explanation and the notes.

- Write for each spoken line the sentence of the explanation it rests on. A line with none, or one that says more than its sentence
  (surer, larger, first, only, always, because), is a fault. Check the name of the video in the same way, as if it were the first line.
- Check that the words say how sure the finding is, and say it no surer than the explanation.
- List every event the words tell (somebody finds, tests, publishes, approves, pays, quarrels, dies), one row each: `| <line> | <the event> |
  <its date in the notes> | <the spoken words that say when> |`. An important event with an empty last cell, or with "years later", "now" or
  "recently" in it, is a wrong fact. An event is important when the story cannot be told without it. The steps of one moment share its date.
- Close the file with `Wrong facts: <count>`. The voice waits until it is 0.

## Script quality gate

Follow "Script quality gate" of the who-is playbook, with "the person" read as the discovery. Its question on who the video is about asks
here: what was found, why anybody cares, and who found it.

## Script entertainment

Follow "Script entertainment" of the who-is playbook. The improver never buys suspense by hiding the finding, which the opening has said:
what is held back is how it was found, or what it turned out to mean.

## Words rule check

Follow "Words rule check" of the who-is playbook for everything that is about words, and leave out what it asks only of a life (works,
marriages, parents, children).

## Check again

- Lines changed after the level gate and the fact check. Give the whole script to the subagent that passed the level gate and to the one
  that passed the facts, with the changed lines named. Each writes its count again in `script-recheck.md`.
- The voice is made only when no wrong fact is left, every level fault is mended or weighed as "Level gate" says, and the script quality gate has heard the
  final words.

## Scene plan

**The look: the one that does not fit.** A discovery is one thing that did not fit what everybody believed, and the picture shows it so.

- Name the one thing of this video: the grain, the tooth, the flash, the animal. At the opening and at the finding, and at one more moment when the
  story has one, its real photo stands in grey and the thing alone takes one colour, orange, in its own exact shape (`footage_mix`: `thing`,
  `colour_thing`). Once the viewer understands what was found, the photo gets its natural colours back (`natural_colours`). Make the picture of the
  thing with `scripts/one-colour/make_thing.py` and look at it. ❌ The capsule that carried the dust is orange too.
- It is the same thing each time. A discovery with no single thing (a proof, half of the patients) has its colour on the board or in the dots, or has none.
- Every other picture is a full screen photo or film in its natural colours. No film strip, no light that searches a dark photo for a face, no plate, pill
  or box: these belong to the videos about people, and the build refuses them (`tag_look`, `words_without_box`, `tools_left_out`).
- Names and dates are large white letters straight on the picture (`"tag": {"look": "bare"}`). One stands on a part of the picture that is calm.
- Weigh every other word you mean to write over a picture (constitution rule 2): it stays when the photo, its caption and the voice together do not tell it (where the thing is from, when it was made, which of several like pictures this is, what scale it has); it goes when it only names what can be seen. ❌ "A burnt-out campfire" over a burnt-out campfire, "Another cave, South Africa" while the subtitle says an African cave (the owner, 2027-01-02: "Useless title").
- Put the main thing of two pictures in a row at about the same place of the frame, so that the eye stays where it was.
- Write "Drawing" on a picture an artist made of what nobody could photograph.
- **Show a bug, a snake or something disgusting only where the story needs it, and then small or as a cartoon**: a colourful, abstract character, drawn by
  the image model or in 3D, in a small world of its own, with no ugly detail. Never lay it on a real photo (constitution rule 4). The user: "it should look
  like [an] animation character, some cartoon character, colorful, abstract, doesn't focus on the ugly detail".

The pictures:

- Choose for each sentence what shows it, in this order: a real photo or film of the thing; the chalkboard, for the one idea behind the
  discovery; 3D, for what no camera can see; a picture of the image model last.
- Fill the frame with real pictures between the board and the 3D. Neither comes in two scenes in a row, and each in at most two scenes
  (constitution rule 37).
- Write each date the voice says on the picture at that word ("June 2026"), as the tool's tag or a word on the board.
- The first picture is a real photo or film of the discovery or its thing (constitution rule 27), and shows what the first sentence lets
  one see. ❌ A doctor at his desk, under a sentence on what a medicine did for people.
- A drawing on the board explains with its shapes: as few words as possible, and no formula unless the formula is the discovery.
- A 3D scene shows one thing, moves for a reason the words give, and names at most three parts.

## Main scene

- Design the scene that carries the video before the others: the style says which one it is. Make two or three plain stills of it, at the
  moments that carry its meaning.
- Fresh check: a subagent sees the stills with no words and says what they show and what changes between them. When that is not what the
  scene has to say, design it anew.

## Design check

A fresh subagent that is a design critic plays this step. Draw one plain still of each planned scene, at the moment that carries it, and lay them in one
sheet in order. Give it the sheet, this part, and nothing else: no plan, no title, no reason for anything.

- Say what kind of video this is and what it is about, from the pictures alone. A life story, an old film, a news report or a slide show is a fault,
  and so is each part that made you think so: a strip of film, words on a plate, a pill or a box, a light that searches for a face.
- Say what the one colour stands for. It is a fault when you cannot, when it lies on more than one kind of thing, or when it is in more than three pictures.
- Name what looks cheap, pasted on or flat, each name or date that is hard to read, and each picture one would look away from. A word over a photo that only names what the photo shows is one of these: say so and name the word.
- Say which still would stop you while you swipe, and which one you would swipe past.
- Close the file with `Design faults: <count>`.
- The maker mends the plan, and another subagent judges the new sheet. The scenes are drawn when the count is 0.

## Scene review

Follow "Scene review" of the who-is playbook where it speaks of pictures, moves, sound and words, and leave out what it asks of a person's
life.

- Judge the opening first, as somebody who swipes past it. Write what happens in its first picture and its first sentence, in one line: who or
  what does or is something one would stop for. When all you can write is a number, a test or somebody talking, the opening is a fault and
  goes back to "Name and opening".
- Write each scene change with the line that leads into it and the second it falls at: a change whose words were not said before it, a change on top
  of a caption line, or a scene that has left the discovery and its evidence for the field's general story is a fault (the owner, of the fire Short
  cutting from a modern researcher to a kitchen and a bushfire: "What the fuck is this transition").
- Read the name and the first two sentences as somebody who never heard of the topic, and write each word or thing that makes you ask "what is that,
  and why should I care?". One is a fault. So is a name when the story holds something more extreme, or when the first scene does not show its thing.
- Write each picture one would look away from (blood, parasites, an open body, a mouth full of teeth, a real bug or snake that fills the screen). One is a
  fault: show it small or as the cartoon of "Scene plan", or take it out.
- Ask of each scene whether it could stand in a video about an actor. A film strip, a plate behind words or a box under them is a fault. So is colour on
  anything but the one thing of the video.
- List every date the voice says beside the date written on its picture: a missing or different one is a fault.
- Ask of each scene whether the picture makes the sentence easier to understand than the words alone. When it does not, the picture goes back
  to the scene plan.
- Write each word standing over a photo beside the sentence the voice says there and the photo itself: a word that names only what the photo shows,
  or what the subtitle has just said, is a fault (constitution rule 2). Say for each word you keep what it tells that the three do not.
- Count the caption's breaks from the built video's subtitles: a break of 0 s, a picture change on top of a break shorter than half a second,
  or captions standing over 70 per cent of the video is a fault (constitution rule 5). Write each, with its seconds.

## Fresh viewer

- Give a subagent the name alone first. It says whether it would tap it and what it expects to see. Then give it the finished video's stills, one
  each second, with the words spoken then, once. It is the average person of this playbook.
- It says whether the video gave it what the name promised. It tells the discovery to a friend in three or four sentences, names the moment it would have swiped away, each moment it was lost or disgusted, and what it would like to ask. It judges as
  "Level gate" says: one hearing, no knowledge of its own.
- Compare what it tells with the simple explanation. A thing told wrongly goes back to the step that owns it, and a name it would
  not tap, or whose promise the video did not keep, goes back to "Name and opening". When it tells it rightly, the
  video is finished.

## Assembly

- Music plays quietly under the voice, made for this story's feeling. No sound effect is laid on what moves.
- Every word written in a picture is a text the project holds, so that a version in another language can change it.
