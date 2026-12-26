# Taste: night train

Style: `who-is-actor`

Changes: the look and the tools of up to five scenes. The big departures of the life happen on a night train: the roles stand as real
things in the lit windows of a carriage that rolls past, a photo is a station outside the window that a passing lamp lights, the quote is
printed on a paper ticket, and at the death, once in the video, the train rides past and goes into a tunnel. The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: a night train under steam. Dark blue country outside, a warm lit carriage, wet platforms, lamps that come near and stay
behind: quiet, wide and always on the way.

Feeling: the pull of going far from home, and at the end the stillness when the lamps go out.

Look: a real-looking steam engine with red carriages in a night country, photos that come in the light of a lamp behind glass, blue
enamel station signs, a cream paper ticket; dark blue, warm lamp yellow, dark red and brass.

Themes: an actor who came from far, moved between countries or between stage and film, left home early, fled a home or a war, or came
late to the part everybody knows; a life of long waits, new starts and arrivals.

Not for: an actor who stayed in one town and one kind of part, a life of glamour and jewels, a clown, or somebody killed or hurt by a
train.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

Example and template: `agent-context/styles/examples/who-is-actor/tastes/night-train/` (`README.md` lists them). Start a new
video of this taste as a copy of its `template/`.

The owner, of the draft this taste was built from: "Yes". Of the drafts before it: "Try less and more random water drops", "this same
water drop image sliding is boring , and let you wonder about the meaning", "Make the water drop reflection of the image less and
blurry", and of a train drawn in flat shapes: "The train is very cheap". Of the first whole video, with the train riding past between the
photos of the journey: "It look nice", and "if you show it maybe one, that would be enough because I think you want to say that when he
died the train has reached his final station".

## For every worker

- The project's `style` is `black`, and the colours are the tools' own. Set no other colours.
- After the opening's carriage with the roles, show the train riding past once in the whole video: at the death, where it goes into the
  tunnel and the viewer reads it as the last station of the life. Never put the train, a landscape or another mood picture between two
  photos or two scenes: a viewer asks there what it means. ❌ The train over a bridge, then a photo, then the train before a city, then a
  photo. ✅ Photo after photo in the light of the next lamp, and the train at the words "He died".
- Every main thing on the screen is a real-looking solid thing with material, light and shadow: the train, and each role's thing. Never
  put a flat drawing in a window.
- Raindrops are there once, on the opening's first photo: few, uneven, and gone as the glass clears.
- Words on the screen are few: a year, a place, a name, the quote. A name or a year over a full screen photo stands on the train's blue
  sign too: give every `footage_mix`, `spotlight_photo` and `screen_recording` scene the setting `"tag": {"look": "sign"}`, never the
  plate with the yellow bar, which the actor style forbids.
- Never speak of the train, the journey or the stations as a picture of the life: the look says it, the voice tells the life. A train the
  person really took is told like any other fact.

## Story

- The scenes are the style's, in its order: the roles (4 seconds, no words), the opening on the actor's photo, the life in
  time order, the quote, the death, the closing question. The first scene is a `train_roles`, which takes the place of the
  style's film strip.
- The look of the train opens the video and comes back only at its big moments: the departures of the life, the quote and the death. The
  rest of the life stands on full screen photos ("Scene plan").
- Tell the departures on one or two journeys of 2 to 4 events each: leaving home, a move to another country, the way to the part everybody
  knows. Let each of these events say where it happened, for its sign. An event with no departure in it is told on full screen photos.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv),
  between two of these scenes.

## Scene plan

- The roles: `train_roles`. Four to eight things of the best known roles, the best known one last; one animation with `words` "" and
  one `run` of 4 seconds.
- The opening on the actor's photo: `train_photo`. One photo of the face, and the name's sign at the very word that says the name. When
  the opening is spoken over more than about 8 seconds, a second photo from another occasion comes at the surprising fact.
- A journey: `train_life`, only for events in which the actor leaves for another place. One photo to an event, `show` on the word that
  starts the event, each with the year the voice says over it and a `caption` with its place or a name. Each photo comes over the one
  before in the light of the next lamp.
- The quote: `train_quote`. A photo with the speaker's face in its upper half and room under the chin. The lead-in and the quote are one
  animation, with `show` at the lead-in's last words, so the ticket slides up as the words begin. When the speaker's own recording plays
  the quote, the recording is an animation of its own after the lead-in, and `show` stays at the lead-in's last words.
- The death: `train_farewell`, the video's one ride of the train. Start its first sentence with the death itself ("He died in ..."), so the
  train goes into the tunnel under these very words. A calm photo with the chest under the face; `remember` on the words of the death, and after it one photo
  for each sentence that follows (a friend who spoke of the person, the grave), at most two. Give a friend's photo the friend's
  `name`, so nobody takes the friend for the one who died. A video about a living person has no such
  scene, and no tunnel.
- The closing question: `depth_photo`, as the concept and the style say.
- The scenes between them are full screen photos that slide to the next (`footage_mix` with `how` `slide`), as constitution rule 44, step 5,
  says.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste, and no tool of the comic, the jewel case, the pop-up book,
  the highway or the poker table: they read as another video.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Every role's thing is in the look `solid-thing`: `mvs pick-drawing-look <project.json>` writes it into the project and prints its look
  sentence, which opens every prompt (the picture protocol's part 2). It takes the place of the style's film negative.
- Draw a role by one thing alone, with nobody in it, in 3D: `Blender -b -P scripts/night-train/piece.py -- <thing> <picture.png>` draws
  one thing of `scripts/night-train/role_things.py`, lit as the window is, on a clear ground. A role with no thing there gets a function
  of its own in that file, built of solid parts. Never draw the work's own design (its ship, its costume, its emblem).
- Look at each thing in its window, about 300 pixels wide: a thing you cannot name there is built more simply, or another thing of the
  role takes its place.
- Any other drawing of the video stands outside the window like a photo. Plan one only when no real photo is found, as the concept says.
- These things are seen as they are, so each goes to the protocol's critics and carries its review.

## Scene review

- Refuse as `major` a first scene that is not a `train_roles` of at least four things resting on the best known role, a thing a viewer
  cannot name or one that looks flat, a journey whose events hold no departure, a train that rides past anywhere but at the death (count
  the rides on the stills of the whole video: one after the opening, none when the actor lives), a sign or a ticket over a face, a friend after the
  death over the name of the one who died, a name beside a yellow bar, a year on a sign the voice does not say, a sign that runs in before its photo is there, and a ticket with any words but the
  speaker's own.
