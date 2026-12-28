# Entertainment protocol: how you plan many videos about one subject, and how you keep the viewer watching

Read this to its last line before you plan more than one video about the same person, band, character, place or thing,
before you choose what one video is about, and before you write its story or judge whether its script entertains. The
research protocol says how you find facts and the picture protocol how a picture is drawn. This file says which stories you
take from the facts, how each video of one subject gets an angle of its own, and what makes a viewer stay.

The constitution stands above this file. Where a concept or a style says what its opening holds or in which order its parts
come, that stands too, and this file helps you fill it. A concept made for whole lives says which of its parts hold for a video
of one angle (`concepts/who-is.md`, "A video of one angle"). How a story is built and told is said in these places, and not again
here. Read each to its last line when you do its work:

| Work | Where |
| --- | --- |
| the one question, the piece of the answer in each scene, the thing that comes back | `instructions/script.md`, "Decide the whole story before you write its first sentence" |
| join events by "but" and "so", give each scene a turn, tell the best moment slowly | `concepts/who-is.md`, "Story technique" |
| the eight things that make a script a pleasure to hear, and the critic who scores them | `concepts/who-is.md`, "Script entertainment" |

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
| One day or one hour, one last time | who wants to get through it, what stands in the way: how does it end, or, when the end is famous, how did they do it? |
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

A fact with no question becomes a part of another video.

## 2. Make each video a story of its own, never a copy of the last with other names

Merge two angles only when they have the same question, the same strongest moment, or most of their facts in common. Compare them by
the facts in the plan (section 7), never by who is in them: two videos about the same shy man at home are two videos when they tell two
stories.

A series that looks made from a template can cost the channel its income. YouTube pays for no "content that looks like it's made with a
template, or that may feel repetitive to viewers after watching several videos in a row", names "a highly similar storyline template
across multiple videos" and "AI-generated content made with generic or unoriginal templates", and allows a series in which "each video
has a distinct storyline, focus, or concept". So:

- **When you write the story**, write into it what this video adds of its own: a link between two facts nobody makes, a reading with its
  reason, a measurement, a question answered from the sources. A video that only retells a page is not made. Choose its design by
  what this angle is about (constitution rule 44), never by the person alone: another angle then brings another design by itself. Choose an
  opening picture that differs from those of the subject's other videos at a glance.
- **When you improve the script** ("Script entertainment", `## Improvement 1`), lay it beside the words of the channel's last five videos.
  Where two open, turn or close the same way, change the new one: another way in (a moment, a thing, a sentence somebody said, a number, a
  false belief), another order, another kind of closing question.

The whole life from birth to death is told in one video of each length. When such a video is finished already, every new one is narrow:
the smaller the piece of the life, the closer the viewer comes to the person.

## 3. Check what the sources and the pictures can carry

1. Write for each angle its two best sources. When the best is a book, an interview or a letter of somebody who was there, tell it as
   theirs ("his assistant remembered"). What only gossip pages tell is not told, or it is the subject of a false belief video.
2. Mark an angle that touches an illness, a death, sex, a crime or a living private person. It needs a source close to the event, says
   nothing about what somebody felt that no source holds, and has a calm title that names its real topic without the loud detail. Of a
   living private person you tell only what they made public themselves or what a court recorded.
3. Count the subject's free photos and films by occasion: the whole series shares them (constitution rule 28). Reserve the opening
   picture of each video first. Then write where its other pictures come from: real places, objects and documents, people beside the
   subject, crowds and rooms of that year, drawings. Give the scarce photos to the angles that cannot do without the face.
4. An angle that must be heard or seen to work (a voice, a performance under copyright) needs words, a measurement or a free recording
   that carry it.
5. An angle whose pictures or sources are missing waits, marked with what it needs. It is not deleted.

## 4. Measure what people want to see, and read the numbers with care

1. Run `.venv/bin/python scripts/youtube_topic_views.py search "<wording>" ...` with ten wordings for the subject. It prints the views of the
   Shorts and the long videos YouTube shows, and the middle value of each group. The middle value of all Shorts together is the subject's
   **usual views**; take the long videos apart in the same way. Then search each angle with a wording of its own.
2. Read the titles and keep only the videos that tell the angle's story in words of their own. Set aside a performance, an interview clip,
   a cover, a parody, a scene of a film, and a video about something else: they measure the clip or another thing.
3. Write the views of the best two that are left beside the angle. A story is **wanted** when both have more than three times the subject's
   usual views. When none is left, write `unknown`.
4. A search shows the winners and hides the many that failed with the same story, and a Short's public views count every start, also of
   people who swiped on at once. Take the numbers as a sign of interest, never as a promise, and never copy a video for them.

## 5. Rank the list

Give each angle points for each line, with a few words of reason:

| | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| **Interest** | the best is under the usual views | `unknown`, or the best has one to three times the usual views | only the best has more than three times the usual views | wanted (section 4) |
| **Pull** | only a fan asks the question | somebody who likes the subject does | somebody who knows only the name does | somebody who never heard of the subject does |
| **Turn or surprise** | everything goes as expected | one small surprise | one thing nobody expects | the outcome hung on one moment, or it is the opposite of what one expects |
| **Feeling or use** | it only informs | one mild feeling, or only sad | a strong feeling, or a clear answer | a strong feeling or answer the viewer will want to tell somebody |
| **Pictures** | none | places and things alone | things and places, and the subject near that time | the moment itself |
| **Newness** | everybody tells it the same way | one detail the others leave out | a side the others leave out | an answer or a link the others do not have |

Add them up. An angle with 0 in Pull goes to the end. One with 0 in Pictures waits (section 3). Between equal sums, the higher Pull goes
first. A sad story gets more than 1 for feeling when it tells what somebody did in it.

Decide the length by the questions the angle holds, each with an answer of its own: one or two are a Short, four or more can carry a long
video, and three are a Short unless the owner wants it long.

## 6. Order the videos

- A date the public remembers (a birthday, the day of a famous concert, a film's release) comes first: put its video on that date.
- Otherwise go down the ranking, but never put two of the same door or the same feeling one after the other.
- Each video is whole for somebody who sees only that one.
- Give the subject a playlist, and let each description link the video nearest to it in story, a Short its long one above all.
- Read the numbers after every fifth video (section 13), and rank the rest again where several videos of one door did clearly better or worse.

## 7. Keep one plan that says what is used up

Keep one file for the subject, `video-plan.md`, in the folder that holds all its research (your project's rules name it), so it is saved and
shared with it. It is a table with one row for each angle: number, state (`planned`, `waits for ...`, `made`), door, the angle, the strongest moment, the points, the length, the date it is tied to, and, once the script is done, the facts and
quotes it tells, its pictures by file name, its first sentence, the sentence that says who the subject is, its closing question, and its
numbers.

- Fill it first with the subject's finished videos: read their words and their pictures from their projects or samples.
- Read it before each new story, and fill in the row when the script is done.
- What is used up is the angle, never the person: the same subject comes again with another angle. A fact two videos need belongs to the
  one whose strongest moment it is.

# Part 2: keep the viewer watching

## 8. Win the first seconds with this video's own story

- The first sentence names the subject and says the strongest true thing of this story that needs no explanation. ❌ "Ada Lund was
  born in 1931 in a small town." ✅ "Ada Lund sang her last concert with a broken rib, and told nobody."
- It says a whole fact whose reason the story then tells. Somebody who was told nothing wonders about nothing, and a promise in the place
  of the fact is the teaser constitution rule 2 forbids. ❌ "What she did next changed everything." ❌ "Why did she do it?" as the first words.
- **A Short** is met in a feed: the viewer decides before the second sentence. Its first picture shows the subject at the most telling
  moment the style allows.
- **A long video** is chosen by its title and thumbnail: its first 30 seconds show and say what these two named. YouTube reports how
  many viewers are left after them.

## 9. Leave no dead stretch

Something changes for the listener at least every 15 seconds: a fact that turns the matter, a person who comes in, a place, a price, a
word somebody said. "Script entertainment" says where these changes are written down. Fewer people see the end than the start, so a strong
detail that can stand earlier without breaking the order stands earlier.

A long video holds a question and a small peak of its own in each chapter. The question of the next chapter comes up before this one
closes. One of its strongest moments stands in the first third.

## 10. Say a famous end at once

When most viewers know how it ended, say the end first and tell how it came to it. ❌ Hiding for two minutes that a world-famous singer
died. When the end is not known, let the listener learn it when the people in the story do.

## 11. Leave the viewer with something to pass on

- Stories that wake people up are passed on more than stories that make them sad: awe, laughter, tension, anger at an injustice.
  Useful and interesting ones are passed on as much, so a clear answer to "how does it work" is as good as a great moment.
- Look for awe where a person does what seems impossible, a crowd acts as one, or a great thing is made from cheap ones.
- Give each side of a quarrel its best argument, and let the viewer take a side.
- Show what does not fit together in the person: loud on the stage, shy at the door.
- Tell what the subject did, and let the viewer say "legend", "icon" or "genius".

## 12. Compare what a listener got with what you planned

The critic of "Script entertainment" hears only the words. It writes down the question the video answers, the line it would tell a friend,
what it felt there, and the sentences that could stand in a video about any other famous person. Never tell it the plan.

You compare: the question with the angle, the line with the planned strongest moment, the feeling with the one the angle was ranked for,
and every fact with the rows of `video-plan.md`. Mend in the story what differs. Write each sentence that fits anybody anew or take it out,
unless it only leads on to the next.

# Part 3: learn from each video

## 13. Read the numbers of every video

Whoever can open the channel's YouTube Studio does this, a week or more after a video is public, and writes the numbers into the video's row:

- **A Short**: the share that chose to view and did not swipe on. A low one says the first picture or the first sentence failed.
- **A long video**: how often its thumbnail was clicked when shown, and the share left after 30 seconds.
- **Both**: the curve of viewers with the sentence and the picture at each drop, each flat part and each spike (people watched it twice,
  because it was good or because it was unclear), the average share watched, the likes, and what the comments ask for.

Compare a video only with our own of about the same length and age. One video proves nothing. When three videos of the same length show the
same, propose the change of the rule to the owner of the channel with these numbers, and write the numbers beside the rule once it is
accepted.

When the owner says that a video entertains or bores, or speaks of the choice of its story, write it into the section whose decision it
was, in general words, and change or take out what it proves wrong.

# Where the rules come from

- **The template rule** (section 2): YouTube's monetization policies, "Generic or Repetitive Content",
  https://support.google.com/youtube/answer/1311392.
- **What a Short's views count** (section 4): "the number of times a Short starts to play or replay, with no minimum watch time",
  https://support.google.com/youtube/answer/10059070.
- **The start, the curve, the strong moment moved forward** (sections 8, 9 and 13): https://support.google.com/youtube/answer/9314415.
- **What is passed on** (section 11): New York Times articles one standard deviation higher in a quality were more likely to be among the
  most e-mailed: anger by 34%, awe 30%, practical value 30%, interest 25%, anxiety 21%, surprise 14%; sadness made it 16% less likely.
  Berger and Milkman, https://faculty.wharton.upenn.edu/wp-content/uploads/2011/11/Virality.pdf. It measured e-mailed articles, never videos.
- **The known part before the missing one** (section 8): curiosity is the wish to fill a gap one is aware of. Golman and Loewenstein,
  https://www.cmu.edu/dietrich/sds/docs/golman/golman_loewenstein_curiosity.pdf.
- **A narrow piece of a life** (section 2): "the smaller the narrative scope of the profile, the more focused our 'viewing' of the
  subject is", https://oer.pressbooks.pub/narrativejournalism/chapter/chapter-5-character/.
- **Our own choices, not measured yet**: a famous end said at once (studies on known endings disagree,
  https://en.wikipedia.org/wiki/Spoiler_(media)), the 15 seconds and the chapters of section 9, the limits of section 4, the points of
  section 5 and the order of section 6. Section 13 corrects them.
