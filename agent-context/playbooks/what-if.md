# Playbook: what if

Fits: a video that imagines a situation that never happened and cannot happen as told, such as two fighters from
different times meeting, and shows how it would go. Not for a turn of a real life that nearly went another way (that is
the one sentence of constitution rule 1 in a `who-is` video), and never for a news event.

A what-if video has two worlds. Our world is true: real people, real photos, sourced facts, told in the past tense. The
imagined world is invented: characters of your own, drawn, in a place of its own. The viewer always knows which of the
two is on screen. The outcome of the imagined part follows from the facts of the first part by argument, never by taste.

Every video of this playbook is made by its workflow (`what-if.workflow.json`): you choose the premise, research it,
argue the outcome, plan the turns, write the words, check them, make the voice, plan the scenes, draw the imagined
world, build the scenes, look at the video and assemble it. What each step is told is under its own heading here.
`mvs workflow --playbook what-if` prints the steps.

Styles:

- `what-if-fight`: a tall YouTube Short of a fight between two invented fighters, each built on the fighting traits of a
  real fighter, actor or hero the viewer knows.

A project of this playbook names its style in `videoStyle`.

## For every worker

- Keep the two worlds apart. A real person is only in our world: in a free photo that is not changed, and in a sourced
  fact about what they did. In the imagined world there are only the invented characters.
- At each real person's first mention, say who they are in a few words ("the boxer Muhammad Ali"), and give the measure
  in which the two differ most, such as their weights in a fight.
- Keep the line "Imagined fight", or one like it, on screen on every scene that shows a real person.
- Say in the first two sentences that what follows is imagined.
- Never say or show what a real person would have done, won, lost or suffered. "In this courtyard the Sparrow wins" is
  right. "Bruce Lee would have beaten Ali" is never said, in the title, the thumbnail or the description either.
- Give every invented character a name, a face, a costume and an emblem of your own. They share a fighter's traits (their
  size, their way of moving, their weapon), never the look of a real person, a film character or a costume that belongs to
  somebody: no copy of a suit, a mask, a jumpsuit, shorts or a logo a viewer knows as theirs, and no name that sounds
  like theirs.
- Never draw a realistic picture of a real person, and give no real person's photo to a picture model as a reference for
  an invented character.
- A real person's photo is used as it was taken: no changed face, body, clothes or background, no weapon added, never cut
  out and set into another picture so that two people seem to have met. You may crop it to its frame while each person
  in it stays whole. Design around the photo: the frame, the page, a seam between two of them, light on the paper.
- Nothing sexual, no blood, no broken body, nothing that humiliates. The loser keeps their dignity and both fighters
  respect each other at the end.
- A character of a film under copyright (a superhero in his armour, a film's soldier) has no free picture of the role: a
  photo of its actor is used only when it is free and shows the actor, never the role's costume. When a premise needs the
  role's own picture, choose another premise.

## Premise

- Choose a pair of subjects that viewers know and argue about, whose meeting never happened, with different times allowed
  (one of them may have died before the other was born).
- The pair must pass all of these, each written down with its evidence:
  1. A real question: somebody who knows both wonders how it would go.
  2. Opposite strengths: each has a strength the other has no answer to on paper.
  3. Facts: each has at least four sourced facts that matter in the imagined situation (a measure, a skill, a way of
     doing it, a test of it in real life).
  4. Pictures: a free photo of each, in an action or a fighting pose when one exists, and not used in another finished
     video (constitution rule 28). A pair whose free photos are only portraits is taken only when the design itself sets
     the two against each other.
  5. A real test: some real event that came close to the imagined one makes the argument stronger. Choose a pair that has
     one when two pairs are otherwise equal.
- Say in one line why this pair and not two others you considered.

## Premise research

- Research each subject by the research protocol, only for what decides the imagined situation, not their whole life:
  their body and measures, their skills and how they got them, their habits in the situation, their weak points that a
  source names, and a real event that tested them.
- Every fact has its source. A measure is taken from the source with its unit, and a claim of greatness with no measure
  behind it is left out.
- Search free photos of each in the pose the premise needs, then portraits, then places and things, and keep their
  licences. Before you choose a photo, look in the finished samples (`studio/samples/`) for it, and for another copy of
  the same shot.
- Write `feature-sheet.md`: one table for each subject with the trait, the fact, its source and what it does in the
  imagined situation; then the real test; then the photos with their licences.

## Outcome argument

- Fix the rules of the imagined place first, and say them in the video: the same rules decide differently (no kicks and a
  ring favour one fighter; no rules favour the other).
- Write one line for each trait of the feature sheet: who it helps, under these rules, and how much (decides, matters,
  hardly matters), with the fact's source.
- The winner is the one whose deciding traits the other cannot answer. Write the case for the other side as strongly, then
  why it falls short under these rules. When both cases stand, change no fact: change the rules of the place and say them.
- Write one sentence of what would turn the result round, and say it in the video.
- Write `outcome.md` with the rules, the trait lines, the winner, the reason in one sentence, and the turnaround sentence.

## Turns

- The video is made for the imagined part: the characters are invented so that they can act, and the viewer watches them
  do it. The owner: "the whole idea for re using imagination and im imaginative character to make 'em fighting to show how
  they fight". A narrator explaining over still pictures has failed.
- Show it move by move, and give it most of the video's seconds: each move is seen starting and seen landing, one after
  the other in shots of one to three seconds, and the one it hits is seen to take it. Never tell a blow over two people
  standing, or show only what is left after it.
- Tell the imagined part in turns, each a beat of at most one blow or move: what one does, what the other does, what has
  changed after it.
- Each turn follows from the one before (the other's answer, or the same one pressing what worked), and each changes who
  is ahead, how they stand or what they know. A turn after which nothing changed is cut.
- Every reason given for the result was shown by a turn, and the rules that would turn it round are given with why they
  change it.
- Each turn comes from a trait of the feature sheet; write the trait beside it.
- Let each side lead at least once, the loser more than once, so that the winner stays open to the last turns; the
  winner's deciding trait is shown before it decides, without saying that it will.
- Write `turns.md`: one row per turn with the move, the answer, the change and the trait, who leads after it from -1
  to 1, and the picture of that moment: who is on which side, how far apart, what each body does. A turn whose picture
  looks like the one before is merged with it or shown from another side.

## Scriptwriter

- Open by naming what is imagined, that it is imagined, and under which rules, and never who wins or anything that
  hints at it (constitution rule 8). Then the imagined part with our world's facts inside it, then the winner, why, what
  would turn it round, and one question to the viewer. The video has no greeting and no goodbye.
- Facts about our world are in the past tense with one number a sentence; the imagined turns are in the present tense.
- Over the imagined part, explain each attack while it happens: what it is, why it is thrown and what it does to the one
  it hits.
- Say a fact of our world where a turn needs it, in one short sentence or two, never all of them before the action
  starts.
- Where you bring in the invented characters, say in one line each whose way it has ("the Tower boxes the way
  Muhammad Ali boxed"). No other imagined line names a real person or points back at what happened to one.
- Tell a real meeting or test with what it was, who met whom, why it went that way and under which rules, each from the
  research.
- A fact no turn and no reason uses is cut.
- Keep a Short under 170 seconds.

## Script validation

Read the finished script from the first word to the last as somebody who knows neither subject. Each sentence of our
world is led to by the one before it and sets up a trait that the imagined part uses; each turn answers the turn before
it. A fact that no turn and no reason uses is cut. Write `thread` as the question the video answers and what decides
it, each scene's `turn` as what it changes, and each line's `link`. Then read it as the viewer watches it, each line
beside what the screen shows then, and mend every fault of "Words rule check" about the imagined part.

## Script quality gate

Follow "Script quality gate" of the who-is playbook (`agent-context/playbooks/who-is.md`), with "the person" read as the two subjects.
Give the subagent what the screen shows beside each line of the imagined part: a move the viewer sees needs no words.

## Script entertainment

Follow "Script entertainment" of the who-is playbook. The question that carries the video is who wins, and no line hints at the
answer before the end. In the imagined part the actions on screen carry the suspense: the words stay few.

## Words rule check

Run this on the finished script, before any voice is made: one line per fault, ending with "Rules broken: <count>". Judge
the words beside the pictures: write for each line what the screen shows while it is said and for how many seconds (the
plan's pictures of the turns, or the built video when there is one), and count the seconds of the imagined action.

- The video is watched, not listened to. Each of these breaks a rule, as `major`: the imagined action holds under half of
  the video's seconds; a move is told and not seen (two people standing while the words name a blow, only its result, a
  blow that never reaches the other); one picture of the action stands for more than 3 seconds with nobody moving; an
  attack passes with no words that explain it; a label writes again what the voice says; our world is told for so long
  before the action that the viewer waits for it; the winner is told or hinted before the last blow, by a word, a
  poster, a label or the title; when there is a built video or its stills, the imagined world looks cheap or ugly (flat
  light, bare plain surfaces, doll-like bodies, open floppy hands, sliding feet, the fighters small in an empty frame),
  or the video would bore somebody who came to watch it happen.
- Every sentence about a real person has a line of the feature sheet behind it, and says no more than it.
- Every imagined sentence speaks of the invented characters alone, except the line that says whose way each one has, and
  no sentence says what a real person would do.
- Each real person is said to be who they are at first mention, and each invented one is tied to their real trait.
- No "he", "that man" or "the smaller one" reaches from one world into the other: a line of our world never points back
  to an invented character, and an imagined line never to a real person.
- The result told at the end is the invented fighter's win, never "his style wins", which reads as a claim about the
  real person.
- The first two sentences say the situation is imagined.
- Each turn follows from the one before and changes something; the deciding trait is set up before it decides.
- The outcome follows from the trait lines of `outcome.md`, and the turnaround sentence is said.
- No gore, no humiliation, nothing sexual; no copy of a protected character, costume, emblem or name in the words or in
  any drawing's prompt.
- No film, series or book of either subject is retold: a role or a fight on film is at most named, and no scene, line
  or costume of it is rebuilt in words or drawings, so that nothing reads as official or backed by its owner.

## Imagined drawings

- Read the picture protocol, `agent-context/base/picture-protocol.md`, to its last line before the first prompt.
- Draw a sheet of the invented characters first, side by side, from words alone, then every picture of the imagined world
  with that sheet as its reference picture, so the two keep their faces and costumes from turn to turn.
- Before any picture is drawn from the sheet, a fresh critic who has read nothing about the video sees the sheet alone and
  names whom each invented person recalls. A sheet on which it names a real person or a protected character is drawn
  again. Choose hair, beard and face so that the usual picture of a famous fighter or game hero does not come out: a
  cropped ginger head with a full beard, or a grey-haired giant with a dark beard, comes out as one somebody knows.
- Every invented fighter is unmistakably a grown adult: give each an age of thirty or more and the signs of it (a beard
  or a lined, angular face, grey hair, an adult's shoulders and forearms), and make a short one short by height, never by
  a child's proportions. Name the age of each as a stranger would before you draw from the sheet; refuse, in your own
  check and the critics', any picture whose fighter a stranger would call a teenager or a child.
- One look for the whole imagined world, said first in every prompt; never a real person's photo as a reference.
- Each drawing shows its turn's moment, the two fighters whole and apart, no letters, no signs, no blood.
- A drawing of an invented character needs the critics of the picture protocol like any drawing.

## Assembly

- The thumbnail shows both real subjects in their free photos, set against each other by the design (the opening's
  poster, with both photos, both names and "VS"), in fighting poses where such photos exist: cut it from the opening scene
  once the poster stands whole, with no subtitle under it. Never a drawn character alone, never a changed photo, never a
  quote card. Write no claim of a winner on it.
- The title names both real subjects and says the meeting is imagined ("Bruce Lee's style against Muhammad Ali's: an
  imagined fight"), is no question, and never says that one of them wins.
- The description says that the fight is invented, that its characters are invented, and credits each photo and every
  body, motion and surface whose licence asks for it.
