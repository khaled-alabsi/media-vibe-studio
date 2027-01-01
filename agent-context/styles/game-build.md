# Style: game-build

Fits: a narrated benchmark of games a language model built from a request, for a viewer who wants to see each game
played and learn what the model did well, what went wrong, what was hard and easy for it, how many fix rounds it needed
and how long each stage took, without opening any game. Not for a benchmark of one app built by several models
(`large-language-model`), and not for a review of one game on its own (`app-review`).

Playbook: `game-benchmarking` (`agent-context/playbooks/game-benchmarking.md`). Types: none yet.

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given.

## For every worker

- The viewer is the owner of the benchmark. After the video, the viewer can name each game, say what it is in one
  sentence, say what works and what does not, which game was hardest for the model, how many fix rounds each needed
  and how long each stage took.
- The design is fun: playful shapes, bouncy motion, arcade cards, effects that celebrate. The words are never a joke.
  No pun, no wordplay, no funny remark, no comic exaggeration, in a spoken line, a title, a badge or a label. The fun
  lives only in the picture and the sound. **Why:** the owner: "do not try to make jokes. You are not allowed to make
  jokes. I meant only the design should be fun."
- The tone follows the result, in the words' framing, the picture and the sound alike. A good result is met with
  surprise and joy ("It works on the first try."), drawn bright with a pop and sparkles, a happy sound. A bad result is
  met with an unsure, disappointed, reluctant acceptance ("The crate never arrives. Not even once."), drawn in a muted
  colour with a slow droop, a low sound. **Why:** the owner: "the tone between very surprised, happy with the result,
  when the result is good, and ... not sure, disappointed or hardly accepting the fact when something is not okay ...
  That is a rule in the design."
- A game is shown only by its own film, playing full screen: the desktop film (played with a mouse) in a wide video, the
  phone film (played by touch) in a Short. Never a drawing of the game, never a still in place of a film.
- Every claim, number and unit comes from the benchmark's files, as the playbook says: a fault, a number or a cause the
  files do not give is never said, and nothing "unknown" is said.
- The same words from first scene to last: each game's name as its request writes it, "plan", "build" and "fix round"
  for the three prompts, "fault" for a thing the review found not working.
- A number says what it counts: "the build took 13 minutes", "18 of 36 checklist items ticked", "42 of 42 browser
  tests passed".

## Planner

- Find the benchmark's goal before you plan, in its README and its request: the question it asks of the model (for a
  game benchmark, "how far can the model be pushed in building a game, and where is its limit"). The video is built
  around that question: the introduction asks it, every game's part answers a piece of it, the closing gives the
  answer. **Why:** the owner, on a draft that opened with a lineup and the title: "very boring ... sometimes you're
  missing the goal. When you create the video try to find the goal and use it for the introduction."
- Keep the viewer moving: the goal in the first seconds, the setup in a few seconds, then a game on screen. The setup
  never takes more than one short scene. **Why:** the owner: "when we show the setup of the test let's do that quickly
  because people get boring very fast."
- Show one game at a time. The introduction never lines every game up side by side; each game appears first in its own
  part. **Why:** the owner: "we don't have to show them all at once."
- Plan these parts in order.
  0. The introduction: the goal as a question to the viewer, on a big early-80s upright arcade machine drawn large
     in the frame, the one place where a film plays inside a frame. Its screen shows a game-select menu that is part
     of the machine; the menu selects the first game, its film plays on the screen, the menu comes back, the next game
     is selected, and so on; at the end the screen shows who made the games (the model's name). No words laid over the
     films. **Why:** the owner, on an introduction of full-screen films sliding in with words laid over them: "the
     text layout ... very wrongly positioned ... let's make for this introduction an exception for adding a frame for
     videos. The frame will be a machine ... this old retro machine ... you show a list ... it looks like a menu as if
     it's part of this machine ... at the end of this scene you show who created the game."
  1. The setup, one short scene (`process_path`, arcade look, at most 8 seconds): the stages the benchmark really has
     (for example "one prompt, then one follow-up"), each a card, said in one or two sentences.
     Before you write it, read the prompts and each game's request, and pick out what makes the job hard or easy:
     what the model was given, what it was not allowed (no game library, its own 3D code, nothing from the internet,
     no picture files), and the few demanding numbers a viewer can see in the game (six missiles, a stall past sixteen
     degrees). A rule every game shares goes in the setup in one sentence; what one game's request adds goes in one
     sentence when that game first plays. Only what is interesting, never the request read out. **Why:** the owner:
     "summarize the prompt about each game ... for some games the model was not allowed to use library ... which makes
     much more challenging ... what is given, what's not ... only interesting stuff."
  2. One part per game, in the order the benchmark ran them, each of the same shape:
     - The first impression: the game on screen at once, its film playing, and how it feels to play it in one or two
       sentences (the good or the bad that strikes first), in the tone of the result.
     - The game card: its name and the idea in one sentence, on its own card (no film inside it).
     - The play in detail: the film full screen (the desktop film in a wide video, the phone film in a Short), pointing
       at the good part and the bad part while the words say it.
          - Whether the game can be won and whether it can be lost, checked in its film: a game where nothing ever
       threatens the player (the danger comes too slowly, a miss costs nothing) is said to be one you never lose, and a
       game nobody can finish is said to be one you never win. **Why:** the owner, on a sock game whose film never
       came close to a loss: "it seems like you will never lose. It's super slow. So you should have detected that
       yourself."
     - Your opinion as a player before the next game: one or two lines, in the scriptwriter's player voice.
     - What was easy and what was hard for the model, from the decisions and the logs.
     - The fix round: each fault the review sent, the film second that shows it, and whether the fix round fixed it.
     - The numbers: the time of each stage and the tests passed.
  3. The comparison: one scene of every game's stage times and fix results side by side (`bar_panels` or
     `score_screen`), the hardest game named.
  4. The closing: a `score_screen` with every game as a column and one line that names the result, then a goodbye.
- One animation for each sentence that names a part of the picture.

## Scriptwriter

- First person, the reviewer speaking: "I gave Claude Haiku three games to build."
- The reviewer is a gamer in their twenties who plays a lot. Each game's part ends with their own verdict before the
  next game starts, said the way a player says it to a friend: "Hmm, I like it. I'd play this on the bus.", "Honestly,
  I would not play it again.", "I'd give this to a ten-year-old, but a teenager would be bored in a minute." The
  verdict follows from what the film showed (too slow, never lost, fun to chase a combo) and is never a joke. **Why:**
  the owner: "you should say your opinion to the game before you go to the next one ... I like it ... or I don't like
  it or I might not play it or I will recommend it to some kids but not teenager ... some feedback from you as a gaming
  expert ... around 20, 25 years old."
- Short spoken sentences, one fact and at most one number each, a pause after every sentence. No colons, no lists in a
  sentence.
- A greeting and an introduction first, a goodbye last. The greeting is one short sentence that ends with an exclamation
  mark. The introduction's second sentence asks the benchmark's goal ("How far can Claude Haiku go in building a game?
  Where is its limit?"); the setup after it is one or two sentences.
- A good result is said with surprise and joy, a bad one with unsure, reluctant acceptance; the facts stay the facts.
- Never say what the picture does by itself: going back to a menu, opening a screen, a camera move. The words name the
  game, the result and the model; the machine moves in silence between them. **Why:** the owner, on a line "Back to the
  menu": "why the fuck should the speaker say back to the menu?"
- Keep one even tone through a scene: neighbouring lines differ in mood only when the result they say differs, and
  never jump from loud to calm and back. **Why:** the owner, on a scene whose lines each took their own mood: "the up
  and down from the sound are not good enough ... it's not consistent."
- Moods for the voice: `excited` (loud, a game show opening) for the greeting, the goal question and the goodbye;
  `surprised` or `happy` for a good result; `unsure` or `sad` for a bad one; `calm` only for the short setup; `happy`
  for every other line. Every voice of this style acts them, drafts included.

## Fact critic

- Every claim, number and fault against the benchmark's files; a claim the files do not give is `major`.
- A joke, a pun or a funny remark in any word of the video is `major`.
- A good result said flatly, or a bad one said cheerfully, is `minor`: the tone follows the result.
- An opening that is not `excited` (the greeting, the goal question), or a line other than the setup marked `calm`, is
  `minor`: the video is loud and alive from its first second.

## Director and casting

- Every film plays full screen (constitution rule 16): a `screen_recording` with `layout: "full"`, never inside the
  `game_cabinet` or any other frame. A wide video (1920 x 1080) plays the desktop film; a Short plays the phone film.
  The game's numbers and stamps come on their own card before or after its film. **Why:** the owner, on films shown in a
  cabinet: "Recording are always in full screen of the game ... no frame for recording."
- That every game must play on a small screen and a big screen is said once, in the setup scene, with the plan and build
  prompts ("each game gets the same two prompts, a plan and then the build, for a game that plays on a phone and on a
  computer"). A game's own part never repeats it, in words or in a label. **Why:** the owner: "We don't need to do that
  for all games ... when we talk about the plan step, we say we ask Haiku to create the game and they should be
  playable on small screen and big screen. And that's enough." A fault seen only on the other screen is said and
  shown: its recording zoomed in until it fills the video (a
  `screen_recording` with a `crop` round the app), whole only when a zoom would cut the fault away. **Why:** the owner:
  "we still need to mention that it also tested on small screen or big screen ... if there any issue, we need to
  mention it. And show it ... use with zoom in to make it full screen, which I prefer."
  When the other screen shows no fault, its film is not shown at all, and nothing about the two screens is said in
  that game's part. A phone film zoomed to fill a wide video is a
  blurry, mostly empty picture (a 390-pixel-wide film grown five times).
- Each game's film plays with its own sound (constitution rule 22): its `screen_recording` scene sets `film_sound` to
  true, so the game is heard while it plays and the arcade music is off for that scene. Few words go over the play, a
  short line now and then, since the viewer is there to see the game played and enjoyed. A film with no sound of its
  own keeps the music. **Why:** the owner: "we need to show we playing the game more and as we enjoy it ... we don't
  have to talk a lot, just play it and we turn off the background music and turn on the game music."
- A circle round a number on a film hugs only that number: give the mark the box of the number's own words, since the
  circle runs about a fifth of the box's size outside it, and a box round several lines draws the ring through the
  lines above and below.
- The look is a game world of its own: `style` `arcade`, the program's light candy arcade look (the owner dislikes dark
  looks and gold, so never `dark`, `neon` or a `gold` ramp). Its page is pale, its accent is the arcade violet
  `#5b3df5` for titles, card edges and frames, and every tool that has arcade cards draws them by itself in this look:
  8-bit letters (the pixel font "Press Start 2P"), square corners, a thick black edge and a hard offset shadow; the
  scene titles are in pixel letters too. Model names and numbers stay in the plain bold face, since the pixel font draws
  an 8 like an &.
- The sound effects are the `game` set (`sound_set` `game`): the arcade bleeps on what moves, the level-up fanfare
  (`arcade-level-up`) for a good result and the falling `arcade-bit-drop` for a bad one.
- Each game has a candy colour of its own, in the order the benchmark ran them: `coral`, `sky`, `mint`, `tangerine`,
  `pink` (the `colour` of a card tool that has one); a `pixel_fx` scene takes the `candy` ramp.
- A good result is drawn in the deep green `#0d664a` (the `good` tone of chips and stamps) with a `pixel_fx`
  `achievement` or `confetti` and a happy stamp; a bad result in the look's red or grey (the `bad` tone), a droop stamp
  and no sparkles.
- The setup scene takes `screen_filter` `old_screen` on its own, as an arcade screen; every scene with a film stays
  plain, so the film is seen as it was recorded.
- No face in any scene.

## Voice

- Every version, the drafts too, is spoken by a voice that acts the moods, with the personality `blitz` (loud and excited
  for the greeting, the goal question and the goodbye like the opening of a game show; surprised and happy for a good
  result, unsure and disappointed for a bad one; calm only for the short setup): ZONOS3-Mini with the American woman's
  voice Savannah through the service provider, never the flat draft voice, never the copied Chatterbox voice, and
  never the announcer Thaddeus, whose voice the public knows. **Why:** the owner, on the copied Chatterbox voice:
  "let's not use this clown voice"; on Thaddeus: "this voice is very known to the public"; on Savannah, chosen from
  six other ZONOS3 voices in the same mood: "Use this". **Why:** the owner, on a draft in the flat voice: "this sound has no
  mood. I thought we found a model that can do sound with mood and emotion and we choose character." And on the game
  world: "It should be very very alive character, like starting with very loud voices and excitement."
- Blitz speaks ZONOS3's `happy` at 3 of 5, eased to 35% after 1 s (its `zonos3Steer`), the owner's favourite: glad
  and even, no line rising more than about 2 dB toward its end. Strength 4 eased to 70% went up and down too much;
  3 eased to 45% was a little too excited; strength 2 with an ease to 35% after 0.5 s he called boring; strength 5 with no ease jumped up at "building games"
  and "where it failed". His surprised is surprised 2 with happy 3: surprised 5 rose about 5 dB toward a line's end
  ("The round ends with seven hundred points."), surprised 2 under 1 dB. Keep the whole scene in one mood. **Why:** the owner, at 4 eased to 70%: "the up and down
  are too much ... I don't want to exaggerate"; at 3 eased to 45%: "this one is good", then "maybe can reduce the
  excitement a little bit"; at 3 eased to 35%: "Yes".
- The words you send are copied from the scene as the page holds it (`get_scene`), read in the same turn, never
  written from memory. **Why:** a scene's two lines went to the owner as one invented line.
- While the owner reads the words, put them into the page and build everything but the voice: never sit idle for
  his OK. **Why:** the owner, finding the session idle after it sent words: "Don't wait, I hate waiting."
- The words of every new or changed scene go to the owner as text, each line beside what the screen shows then, and the
  voice is made only after he agrees to them. **Why:** the owner, after a voiced draft with lines he did not want: "First
  generate the text, what the speaker will say and send it back to me. I want to look at it before we generate sound."

## Assembly

- Music: `arcade-8-bit-loop`, the library's 8-bit game loop (a square-wave tune, 150 beats a minute), under the whole
  video; the library lays it 18 dB under the voice and settles it 12 dB lower. Never the synthwave loop: it is dark
  and made for a cyberpunk video. In a scene whose `screen_recording` sets `film_sound`, the music is off while the
  film plays, and fades back in after it.
- Sound effects: the `game` set (the director's `sound_set`, and the same set in the Studio project's Sound effects
  menu): a scene opens with `arcade-open`, a moving film or marker is `arcade-hop`, a good result sounds the level-up
  fanfare `arcade-level-up` and a bad one the falling `arcade-bit-drop`.
