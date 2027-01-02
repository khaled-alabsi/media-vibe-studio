# Entertainment protocol: how you plan many videos about one subject, and how you keep the viewer watching

Read this to its last line before you plan more than one video about the same person, band, character, place or thing,
before you choose what one video is about, and before you write its story or judge whether its script entertains. The
research protocol says how you find facts and the picture protocol how a picture is drawn. This file says which stories you
take from the facts, how each video of one subject gets an angle of its own, and what makes a viewer stay.

The constitution stands above this file. Where a playbook or a style says what its opening holds or in which order its parts
come, that stands too, and this file helps you fill it. A playbook made for whole lives says which of its parts hold for a video
of one angle (`playbooks/who-is.md`, "A video of one angle"). How a story is built and told is said in these places, and not again
here. Read each to its last line when you do its work:

| Work | Where |
| --- | --- |
| the one question, the piece of the answer in each scene, the thing that comes back | `instructions/script.md`, "Decide the whole story before you write its first sentence" |
| join events by "but" and "so", give each scene a turn, tell the best moment slowly | `playbooks/who-is.md`, "Story technique" |
| the eight things that make a script a pleasure to hear, and the critic who scores them | `playbooks/who-is.md`, "Script entertainment" |

# Part 1: many videos about one subject

## 1. Collect everything, then turn it into angles

1. Write down every work, event, tour, year, place, home, object, habit, person beside the subject, quarrel, honour, rumour and
   famous sentence your sources hold. Go through the lists others keep (the works, the time line, the concerts), not only one
   biography. Mark each moment in which something was refused, hidden, risked, lost, made by accident, made against advice or done
   for the last time.
2. Hold every entry against every door of this table and write the angle where one opens. Do not judge yet. Stop when a whole pass
   through all doors adds nothing.
3. An **angle** is one line that ends in a question a viewer can answer after the video. Each kind of door has its form:

| Door | The angle |
| --- | --- |
| One day or one hour, one last time | who wants to get through it, what stands in the way: how did they do it, or how did it come to this end? |
| One work | who wants to make it, what nearly stops it: how did it come to be? |
| One bond | two people, what each needs from the other: what did it cost them? |
| One decision, one failure | what could be won and lost: why did they choose so, and what came of it? |
| One conflict | two sides that are both right in part: who was right? |
| One secret | what was hidden and from whom: why, and how did it come out? |
| One skill | what nobody else can do: how does it work? |
| One object, place or habit | a small thing the subject cared for: what does it tell about them? |
| One false belief | what everybody tells: what do the sources show? |
| What came after | who wants what with the things, the works or the name the subject left: what became of them? |
| The crowd | what the people in front of the subject did: why did they? |
| Somebody beside the subject | what one person near the subject did for them: what would the story be without them? The subject stays in the centre, unless the request says otherwise |

❌ "The band's stadium tours." ✅ "A singer whose voice is failing has one concert left to sing. How does she get through it?" ✅ "A singer
does with her throat what opera singers cannot. How does it work?"

When an angle fits two doors, it belongs to the one whose question the video answers. A fact with no question becomes a part of another
video.

Decide the length of each angle now. Write down the smaller questions whose answers its one question needs: one or two make a Short, four or
more can carry a long video, and three make a Short unless the owner wants it long.

**Work in two passes, so that a long list costs little.** First give every angle its line, its door, its length, one source, its views
(section 4) and the points for Interest, Pull, Turn and Feeling (section 5). Then only the twenty with the most points get section 3 and the
points for Pictures and Newness. Do the next twenty when fewer than five of these are left to make. The whole list stays in the plan.

## 2. Make each video a story of its own, never a copy of the last with other names

Merge two angles only when they have the same question, the same strongest moment, or most of their facts in common. Compare them by
the key facts in the plan (section 3), never by who is in them: two videos about the same shy man at home are two videos when they tell two
stories.

A series that looks made from a template can cost the channel its income. YouTube pays for no "content that looks like it's made with a
template, or that may feel repetitive to viewers after watching several videos in a row", names "a highly similar storyline template
across multiple videos" and "AI-generated content made with generic or unoriginal templates", and allows a series in which "each video
has a distinct storyline, focus, or concept". So:

- **When you write the story**, write into it what this video adds of its own: a link between two facts nobody makes, a reading with its
  reason, a measurement, a question answered from the sources. A video that only retells a page is not made. Choose its design by
  constitution rule 44, with this angle as the main topic. Choose an opening picture that differs from those of the subject's other
  videos at a glance.
- **When you improve the script**, "Script entertainment" compares it with the channel's last five videos. Where two open, turn or close
  the same way, change the new one: another way in (a moment, a thing, a sentence somebody said, a number, a
  false belief), another order, another kind of closing question.

The whole life from birth to death is told in one video of each length. When such a video is finished already, every new one is narrow:
the smaller the piece of the life, the closer the viewer comes to the person.

## 3. Check what the sources and the pictures can carry

1. Write for each of the twenty angles three to five key facts, its strongest moment and its two best sources. When the best is a book, an
   interview or a letter of somebody who was there, tell it as theirs ("his assistant remembered"). What only gossip pages tell is not told, or it is the subject of a false belief video.
2. Mark an angle that touches an illness, a death, sex, a crime or a living private person. It needs a source close to the event, says
   nothing about what somebody felt that no source holds, and has a calm title that names its real topic without the loud detail. Of a
   living private person you tell only what they made public themselves or what a court recorded.
3. Count the subject's free photos and films by occasion: the whole series shares them (constitution rule 28). Write where a video's
   pictures come from: the subject, real places, objects and documents, people beside the subject, crowds and rooms of that year, drawings.
4. An angle that must be heard or seen to work (a voice, a performance under copyright) needs words or a measurement that carry it, or a clip
   that passes constitution rule 29. A free licence on a recording does not free the song in it.
5. An angle whose pictures or sources are missing waits, marked with what it needs, and so does one whose length has no style yet. It is
   not deleted. Tell the owner once which angles wait for a style, and for which one.

## 4. Measure what people want to see, and read the numbers with care

1. Run `.venv/bin/python scripts/youtube_topic_views.py search "<wording>" ...` with a wording for each angle, about thirty in one command. It
   prints the views, the title and the link of the Shorts and the long videos YouTube shows. Change a wording that brings another subject
   (a queen bee for the band Queen).
2. Read the titles and keep only the videos that tell the angle's story in words of their own. Set aside a performance, an interview clip,
   a cover, a parody, a scene of a film, and a video about something else: they measure the clip or another thing.
3. Write the views and links of the best two that are left beside the angle, of the length the angle has, and the date. When none is left,
   write `unknown`.
4. A search shows the winners and hides the many that failed with the same story, and a Short's public views count every start, also of
   people who swiped on at once. Take the numbers as a sign of interest, never as a promise, and never copy a video for them.

## 5. Rank the list

For Interest, compare the angles with each other, Shorts and long videos apart: order those that have views by their second best video, since
one video alone can be luck, and divide the row into four equal parts. An angle that only one video tells stands one part lower than that
video would put it.

Give each angle points for each line, with a few words of reason:

| | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| **Interest** | the last part | the third part, or `unknown` | the second part | the first part |
| **Pull** | only a fan asks the question | somebody who likes the subject does | somebody who knows only the name does | say the angle without any name: a stranger still asks the question |
| **Turn or surprise** | everything goes as expected | one small surprise | one thing nobody expects, and the outcome would have been the same without it | one unexpected moment decided the outcome, or the answer is the opposite of what one expects |
| **Feeling or use** | it only informs | one mild feeling, or only sad | a strong feeling, or a clear answer | a strong feeling or answer the viewer will want to tell somebody |
| **Pictures** | none | places and things alone | things and places, and the subject near that time | the moment itself |
| **Newness** | everybody tells it the same way | one detail the others leave out | a side the others leave out | an answer or a link the others do not have |

Add them up. An angle with 0 in Pull goes to the end. One with 0 in Pictures waits (section 3). Between equal sums, the higher Pull goes
first. A sad story gets 2 or 3 for feeling when it tells what somebody did in it. For Newness, watch the best two videos of
section 4 or read the transcript YouTube shows under them: their titles do not say what they tell. A story nobody tells there gets 3 when
the sources carry it.

Once the twenty are ranked, reserve two pictures with the subject's face for each video, one for the opening and one for the closing question,
the first in the ranking first. For a band, take the face of the member the story is about, or the whole band. When the pictures run out,
search for more. When there are no more, reserve one for each video, for its opening, and put the closing question over a real thing or
place of the story; then plan the second uses constitution rule 28 allows, each only after you looked at its cut at the size of the
video's frame. The angles left without wait.

## 6. Order the videos

- A date the public remembers (a birthday, the day of a famous concert, a film's release) comes first: put its video on that date.
- Otherwise go down the ranking, but never put two of the same door or the same feeling one after the other.
- Each video is whole for somebody who sees only that one.
- Lead the viewer to the subject's next video. A link in a Short's description cannot be clicked: set the video nearest in story, the long
  one above all, as the Short's "Related video" in YouTube Studio, by hand, or ask the owner of the channel to when you cannot open it.
  In a long video, link the nearest one in the description and on the end screen, for which the closing
  scene keeps room (`playbooks/who-is.md`, "Scene plan"). For a film or series the links in the description come from
  its playbook ("The videos of one series belong together"); the related video and the end screen hold for it too.
- Before you rank or start the next video of the subject, get the numbers of those already public (section 13), and rank the rest again
  where several videos of one door did clearly better or worse.

## 7. Keep one plan that says what is used up

Keep one file for the subject, `video-plan.md`, in the folder that holds all its research (your project's rules name it), so it is saved and
shared with it. A band and its members, or a series and its characters, share one plan, since they share facts and photos: it lies in the
folder of the band or the series, and you look there first for a member or a character. It holds for each angle:

- from the first pass: number, state, door, the angle, its length, the source, the best two views with their links, the feeling it should
  leave in one word, and the points, each of the six apart;
- from the second pass: the key facts, the strongest moment, the two best sources, the date it is tied to, the title and the thumbnail picture;
- once the script is done: the facts and quotes it tells, its pictures by file name, its first sentence, the sentence that says who the
  subject is, its closing question, and later its numbers.

The state is `planned`, `waits for ...`, `in progress` (who, since when), `paused` (what is made, what stopped it), `made` or `uploaded`.
Save and share the row as `in progress` before you start, so that nobody else makes the same angle.

- Fill it first with the subject's finished videos: read their words and their pictures from their projects or samples.
- Read it before each new story, and fill in the row when the script is done.
- Before the script, write the title: the angle said as a plain statement, never as its question (constitution rule 2), and name the
  thumbnail picture, where the channel's own rules do not name it. The script then tells what these two say.
- When a long video is uploaded, start YouTube Studio's test of up to three titles and thumbnails, which keeps the one with the most watch
  time, or ask the owner of the channel to.
- What is used up is the angle, never the person: the same subject comes again with another angle. A strongest moment is
  told in one video alone. Another video that needs the same fact as background says it in one short sentence, in other words.

# Part 2: keep the viewer watching

## 8. Win the first seconds with this video's own story

- The first sentence names the subject and says the strongest true thing of this story that needs no explanation. ❌ "Ada Lund was
  born in 1931 in a small town." ✅ "Ada Lund sang her last concert with a broken rib, and told nobody."
- It lets the listener see the strange thing itself, and so does the title. How somebody found it out comes later. ❌ "Experts examined the
  wreck's cargo and identified no weapons." ✅ "A warship lies on the sea floor, and there is not one weapon on it." An average or a percentage
  shows nothing: start with one person or thing behind it, and let the number follow.
- People stop most for the worst thing in a story: a disaster, a loss, a death, somebody given up. Look for it before you settle the first sentence
  and the title. A discovery is always named so (`playbooks/discovery.md`, "Name and opening"); elsewhere weigh it against section 3, point 2.
- The worst thing is a danger, a death or a loss, never something disgusting: people turn away from blood-filled ticks as fast as they stop for a
  disaster.
- It uses only things a stranger knows, and so does the title: a thing that means nothing yet comes after the reason to care about it.
- It says a whole fact whose reason the story then tells. Somebody who was told nothing wonders about nothing, and a promise in the place
  of the fact is the teaser constitution rule 2 forbids. ❌ "What she did next changed everything." ❌ "Why did she do it?" as the first words.
- What the playbook says of every opening holds too: `playbooks/who-is.md`, "A video of one angle", says how the best-known work and this
  story's fact share the first sentences.
- **A Short** is met in a feed, where the next video is one swipe away. Among the opening pictures the playbook allows, take the one
  nearest to the story's moment.
- **A long video** is chosen by its title and thumbnail: its first 30 seconds show and say what these two named. YouTube reports how
  many viewers are left after them.

## 9. Leave no dead stretch

"Script entertainment" lets no more than 15 seconds pass without a change for the listener. A change is a fact that turns the matter, a
person who comes in, a place, a price, a word somebody said. Fewer people see the end than the start, so a strong
detail that can stand earlier without breaking the order stands earlier.

A long video holds a question and a small peak of its own in each chapter. Each chapter ends on something the story has
told and not settled yet, never on a promise of what comes, and the next chapter's first sentence takes it up. One of its strongest moments stands in the first third.

## 10. Say the end at once in a Short, and a famous end in every video

A Short says its result in its first 3 seconds, except a `what-if` video (constitution rule 8). In a long video too, when most viewers know
the end, say it at the start. ❌ Hiding for two minutes that a world-famous singer died. An end they do not know may wait in a long video: the
listener learns it when the people in the story do.

Where the end is said at once, the question that "Script entertainment" asks for is how or why it came to it, and the outcome it wants held
back is that of a step on the way: does the bus come in time, does she find the letter? The opening says the fact, and the slow telling later
adds only the steps the opening did not say.

## 11. Leave the viewer with something to pass on

- Stories that wake people up are passed on more than stories that make them sad: awe, laughter, tension, anger at an injustice.
  Useful and interesting ones are passed on as much, so a clear answer to "how does it work" is as good as a great moment.
- Look for awe where a person does what seems impossible, a crowd acts as one, or a great thing is made from cheap ones.
- Give each side of a quarrel its best argument, and let the viewer take a side.
- Show what does not fit together in the person: loud on the stage, shy at the door.
- Tell what the subject did, and let the viewer say "legend", "icon" or "genius".

## 12. Compare what a listener got with what you planned

The critic of "Script entertainment" hears only the words and is never told the plan. Compare its answers with the plan: the
question with the angle, the line it would tell a friend with the planned strongest moment, the feeling with the one in the plan, and every
fact with the rows of `video-plan.md`. Mend in the story what differs. Write each sentence that fits anybody anew or take it out,
unless it only leads on to the next.

# Part 3: learn from each video

## 13. Read the numbers of every video

Do this before you rank or start the next video of a subject, for each of its videos that has been public for a week or more and has no
numbers in its row. Read them in the channel's YouTube Studio, or ask the owner of the channel for them once, write `asked <date>` into
the row, and go on without them until they come:

- **A Short**: the share that chose to view and did not swipe on. A low one says the first picture or the first sentence failed.
- **A long video**: how often its thumbnail was clicked when shown, the share left after 30 seconds, and which title and thumbnail won the test.
- **Both**: the curve of viewers with the sentence and the picture at each drop, each flat part and each spike (people watched it twice,
  because it was good or because it was unclear), the average share watched, the likes, and what the comments ask for.

Compare a video only with our own of about the same length and age. One video proves nothing. When three videos of the same length show the
same, propose the change of the rule to the owner of the channel with these numbers, and write the numbers beside the rule once it is
accepted.

# Where the rules come from

- **The template rule** (section 2): YouTube's monetization policies, "Generic or Repetitive Content",
  https://support.google.com/youtube/answer/1311392.
- **What a Short's views count** (section 4): "the number of times a Short starts to play or replay, with no minimum watch time",
  https://support.google.com/youtube/answer/10059070.
- **The start, the curve, the strong moment moved forward** (sections 8, 9 and 13): https://support.google.com/youtube/answer/9314415.
- **What is passed on** (section 11): New York Times articles one standard deviation higher in a quality were more likely to be among the
  most e-mailed: anger by 34%, awe 30%, practical value 30%, interest 25%, anxiety 21%, surprise 14%; sadness made it 16% less likely.
  Berger and Milkman, https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf. It measured e-mailed articles, never videos.
- **The known part before the missing one** (section 8), a theory and no test of videos: curiosity is the wish to fill a gap one is aware
  of. Golman and Loewenstein, https://www.cmu.edu/dietrich/sds/docs/golman/golman_loewenstein_curiosity.pdf.
- **A narrow piece of a life** (section 2), one teacher's advice on written portraits: "the smaller the narrative scope of the profile, the
  more focused our 'viewing' of the subject is", https://oer.pressbooks.pub/narrativejournalism/chapter/chapter-5-character/.
- **Links, related videos, end screens and tests** (sections 6 and 7): https://support.google.com/youtube/answer/6388789, https://support.google.com/youtube/answer/13748639,
  https://support.google.com/youtube/answer/14075157 and https://support.google.com/youtube/answer/16391400.
- **Our own choices, not measured yet**: the doors of section 1, the lengths and the twenty of section 1, one whole life for each length
  (section 2), the points of section 5, the order of section 6, the week and the three videos of section 13, the 15 seconds and the chapters of section 9, a famous end said at once
  (studies on known endings disagree, https://en.wikipedia.org/wiki/Spoiler_(media)), and in section 11 where to look for awe and what does
  not fit together in a person. Section 13 corrects them.
