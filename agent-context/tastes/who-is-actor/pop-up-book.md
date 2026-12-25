# Taste: pop-up book

Style: `who-is-actor`

Changes: the look and the tools of six scenes. The whole video is a child's pop-up book: a page falls towards the viewer and becomes
the ground, and paper scenery stands up on it. The roles are paper things that fly, roll over or drive in, the opening turns the
actor's one face into the other at a pull tab, the actor stands in every scene of the life as a paper figure, the quote folds open
line by line, and at the death the paper trees fold away. The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: a big paper book opened on a table under a warm lamp. Bright flat colours, white cut edges, paper that wobbles and gives
way: playful and quick, with a quiet evening page at its end.

Feeling: a smile at every page, and at the end a warm goodbye to somebody who made us laugh.

Look: pages that fall and stand up as streets, seas and desert towns, cut-out figures with a white edge, slats that turn, signs that hang
askew; sunny yellow, red, teal and cream paper, with every colour of a children's book.

Themes: comedians and actors of comedy; somebody serious who turned funny; a playful, childlike or absurd person; many roles in many
strange places; a life of jokes, pranks and lucky accidents.

Not for: a life of illness, violence or a death told at length, an actor known for grave or cruel roles alone, or a glamorous star.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

Start a new video of this taste as a copy of its template when `agent-context/styles/examples/who-is-actor/tastes/pop-up-book/`
holds one, and before that as a copy of the film set taste's template with the tools below in its scenes.

The owner, of the draft this taste was built from: "Love it".

## For every worker

- The project's `style` is `black`, and the colours are the tools' own. Set no other colours.
- The person keeps a straight face while the paper round them plays: a sign tilts, a lamp droops, a liner rolls over. Never change the
  face or the body of a photo for a joke.
- In this taste a person may be cut out of a photo and stand in paper scenery, which the concept forbids elsewhere: the scenery is
  plainly paper, so nobody takes it for a photo of a real place. Cut the person whole down to the waist or lower, and look at
  the cut at full size: hair, ears, hands and shoulders are all there, and nothing of the old background is left.
- Words on the screen are few: a year, a place, a name, the quote.
- Never speak of the book, the paper or the pages: the look says it, the voice tells the life.

## Story

- The scenes are the style's, in its order: the roles (about 6 seconds, no words), the opening on the actor's photo, the life in
  time order, the quote, the death, the closing question. The first scene is a `popup_roles`, which takes the place of the
  style's film strip.
- Tell one part of the life in the book, 2 to 9 events, the part with the jokes, the absurd places or the pranks. The rest of the life
  stands on full screen photos ("Scene plan").
- Look for the turn from one side of the person to the other (serious to funny, shy to loud), and open on it: the opening's card
  turns from the one face to the other.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv),
  between two of these scenes.

## Scene plan

- The roles: `popup_roles`. Four or five things of the best known roles, the best known one last; one animation with `words` "" and
  one `run` of about 1.5 seconds for each page. Give each the `scenery` the role plays in and the `act` that tells its joke or its danger
  (an ocean liner that rolls over, an airliner that loops), and give neighbouring pages different sceneries.
- The opening on the actor's photo: `popup_photo`. First the face the first words speak of, then the other face at the surprising fact,
  both about the same size, and the name's ribbon at the very word that says the name.
- The life: `popup_life`. One photo to an event, each with the year the voice says over it, a `caption` only where it adds a place or a
  name, and the `scenery` of the place where the event happened. Cut the person out when the photo's background says nothing, and keep the
  whole photo as a card when the background is the event. End on `whole`, once, on the scene's last sentence, with at least
  3 seconds left after it. An event the voice stays on for more than about 8 seconds becomes two events with two photos.
- The quote: `popup_quote`. A photo with the speaker's face, with room round it. The lead-in and the quote are one animation, with `show`
  at the lead-in's last words, so the strip folds open as the words begin.
- The death: `popup_farewell`. A calm photo, the person cut out, with the chest under the face; `remember` on the words of the death, and
  after it one photo for each sentence that follows (the grave, a friend), at most two.
- The closing question: `depth_photo`, as the concept and the style say.
- The book opens the video and comes back at specific moments. The scenes between them are full screen photos that slide to the next
  (`footage_mix` with `how` `slide`), as constitution rule 44, step 5, says.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste, and no tool of the comic or the jewel case look: they read
  as another video.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Every role's thing is in the look `paper-cut`: `mvs pick-drawing-look <project.json>` writes it into the project and prints its
  look sentence, which opens every prompt (the picture protocol's part 2). It takes the place of the style's film negative.
- Draw a role by one thing alone, with nobody in it, by code: a flying saucer, an ocean liner, a police car, each of your own design. Save it
  as a PNG about 900 pixels wide, cut close round the thing, with a clear ground; the tool stands it in its scenery.
- Any other drawing of the video stands on its page like a photo. Plan one only when no real photo is found, as the concept says.
- These things are seen as they are, so each goes to the protocol's critics and carries its review.
- Cut a person out of a photo with `scripts/cut_person.py <out folder> <photo> ...`, which saves each as `<photo>-cut.png`. On a machine
  where no model may run, run it on another one.

## Scene review

- Refuse as `major` a first scene that is not a `popup_roles` of at least four things resting on the best known role, a thing a viewer
  cannot name, scenery of another kind of place than the event's, a cut-out person with a piece of the old background or with a
  missing ear, hand or shoulder, a sign or a ribbon on a face, a year the voice does not say, and a joke of the paper at words of a
  death, a loss or an illness.
