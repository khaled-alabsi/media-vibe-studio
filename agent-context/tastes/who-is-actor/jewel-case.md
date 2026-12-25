# Taste: jewel case

Style: `who-is-actor`

Changes: the look and the tools of six scenes. The whole video lies in a jewel case of dark violet velvet: the roles are cut
stones with a gold sign in each, every photo comes together out of the facets of a stone, the life is one long necklace of
lockets the camera follows, the quote is engraved on the gold plate of an open locket, and at the death the facets go dark one
after the other. The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: a jewel case opened at night. Violet velvet, gold, pearls and light that runs over cut stones: precious, close and
glamorous, with a sadness under it.

Feeling: wonder at so much beauty, and a quiet pity for the one who wore it.

Look: roles as cut stones, photos that come together out of facets, one long necklace of lockets the camera follows, engraved gold words;
violet, gold, pearl and the six stones, with light that glides over them.

Themes: the great stars of the studio years, their beauty and their fame; a life of loves, marriages and partings; wealth,
jewels, gowns and premieres, and what they were worth in the end; somebody the whole world looked at, who used that look for
others.

Not for: fighters and action heroes, comedy, a plain or poor life with no glamour in it, or an actor known for everyday people.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

Example and template: `agent-context/styles/examples/who-is-actor/tastes/jewel-case/` (`README.md` lists them). Start a new video
of this taste as a copy of that folder's `template/`, never of the style's own template.

The owner, of the draft this taste was built from: "Wow", then "I love how creative you are."

## For every worker

- The project's `style` is `black`, and the colours are the tools' own: violet velvet, gold, pearl, and the six stones (ruby,
  sapphire, topaz, amethyst, diamond, emerald). Set no other colours.
- Every photo keeps its own colours. The facets are there only while a photo comes in: each photo then stands whole and
  clear, with nothing over it but its gold words.
- Words on the screen are few: a year, a place, a name, the quote.
- Compare no person with a jewel in the words, and never speak of the stones: the look says it, the voice tells the life.

## Story

- The scenes are the style's, in its order: the roles (4 seconds, no words), the opening on the actor's photo, the life in
  time order, the quote, the death, the closing question. The first scene is a `jewel_roles`, which takes the place of the
  style's film strip.
- Tell one part of the life on a necklace of 2 to 9 events, the part that belongs to it: the loves, the weddings, the partings, the
  fame. The rest of the life stands on full screen photos ("Scene plan"), and the video never goes back to the necklace.
- Plan an odd number of events when the story allows it: the middle one then hangs in the large pendant at the bottom, so
  put the turning point of the life there. With an even number a ruby hangs in its place.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv),
  between two of these scenes.

## Scene plan

- The roles: `jewel_roles`. Six to eight signs of the best known roles, the best known one last; one animation with `words`
  "" and one `run` of 4 seconds, or 5 seconds for eight signs. Give neighbouring roles stones of different colours, and choose
  a stone that fits the role (an emerald for a queen, a topaz for a desert).
- The opening on the actor's photo: `jewel_photo`. One photo of the face, and the name in gold at the very word that says the
  name. When the opening is spoken over more than about 8 seconds, a second photo from another occasion comes in at the
  surprising fact.
- The life: `jewel_necklace`. One photo to an event, each with the year the voice says over it, a `caption` only where it adds a
  place or a name, and `whole` once, on the scene's last sentence, with at least 4 seconds left after it. An event the voice
  stays on for more than about 8 seconds becomes two events with two photos. A locket is tall with round corners: choose a
  photo whose people stand in its middle.
- The quote: `jewel_quote`. A photo with the speaker's face, with room round it. The lead-in and the quote are one animation,
  with `show` at the lead-in's last words, so the locket opens as the words begin.
- The death: `jewel_farewell`. A calm photo with the chest under the face; `remember` on the words of the death, and after it
  one photo for each sentence that follows (a friend who spoke of the person, the grave), at most two.
- The closing question: `depth_photo`, as the concept and the style say.
- The jewel case opens the video and comes back at specific moments. At least one long part of the life between the opening and the
  quote is full screen photos that slide to the next (`footage_mix` with `how` `slide`), as constitution rule 44, step 5, says.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste: their light pages read as another video. Use
  no `comic_` tool either.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Every role's sign is in the look `gold-sign`: `mvs pick-drawing-look <project.json>` writes it into the project and prints its
  look sentence, which opens every prompt (the picture protocol's part 2). It takes the place of the style's film negative.
- Draw a role by its sign alone, with nobody in it, by code: a boat, a telephone, a horseshoe, a crown of your own design. Save
  it as a square PNG of 1080 x 1080 with a clear ground; the tool lays it on the stone.
- Any other drawing of the video fills its locket or its frame like a photo. Plan one only when no real photo is found, as the
  concept says.
- Look at each sign at the size it has among the others, about 300 pixels: a sign you cannot name there is drawn again more
  simply, or another sign of the role takes its place. ❌ A broken glass that reads as a torn paper bag.
- These signs are seen as they are, so each goes to the protocol's critics and carries its review.

## Scene review

- Refuse as `major` a first scene that is not a `jewel_roles` of at least six signs resting on the best known role, a sign a
  viewer cannot name, a necklace that does not end on the whole necklace, a year on it the voice does not say, gold words over a
  face, a face cut by the edge of its locket, and a gold plate with any words but the speaker's own.
