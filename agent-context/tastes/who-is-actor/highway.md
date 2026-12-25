# Taste: highway

Style: `who-is-actor`

Changes: the look and the tools of five scenes. The whole video is one ride through the desert, seen from the seat of a motorcycle with
both gloved hands on the grips: the roles are yellow road signs with a thing on each, every photo is a tall billboard at the roadside,
a year is a route shield, the quote stands on the screen of a drive-in cinema at dusk, and at the death another rider leaves into the
evening. The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: an empty desert road in America. Hot wind, wide sky, table mountains, timber billboards and a motor under you: free, dusty
and far from everybody, from a clear morning to a red evening.

Feeling: the pull of going one's own way and what it costs, and at the end the quiet when the motor is far off.

Look: a real-looking road, rocks and motorcycle in sunlight, photos pasted up as paper on wooden billboards, enamelled letters and white
route shields, a lit drive-in screen; sand, sky blue, rust, sign yellow, and a red evening.

Themes: rebels and outsiders of film; somebody who would not take orders, was thrown out and came back; road films, westerns, bikers and
drifters; an actor who also directed against the studios; a wild life that ended calm.

Not for: an actor of the theatre or of courts and drawing rooms, a life of glamour and gowns, a clown, a careful career with no break in
it, or somebody killed or hurt on a road.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

Start a new video of this taste as a copy of its template when `agent-context/styles/examples/who-is-actor/tastes/highway/`
holds one, and before that as a copy of the film set taste's template with the tools below in its scenes.

The owner, of the draft this taste was built from: "Accepted". Of the drafts before it: "Nice concept / Cheap drawing", "Road and bic amd
Mountain all are very cheap", and "Missing hands that drives the bike".

## For every worker

- The project's `style` is `black`, and the colours are the tools' own. Set no other colours.
- Every main thing on the screen is a real-looking solid thing with material, light and shadow, and the rider's hands are on the grips in
  every ride. Never lay a flat drawing into the desert but on a road sign, where a real one is painted too.
- The day goes on through the video and never back: `light` is `morning` for the opening and the first life scene, `afternoon` for the
  next, `evening` for the last one before the death. The roles have their own morning, the quote and the farewell their own evening.
- Every photo keeps its own colours and is shown whole on its billboard.
- Words on the screen are few: a year, a place, a name, the quote.
- Never speak of the road, the ride or the signs as a picture of the life: the look says it, the voice tells the life. A ride the person
  really took is told like any other fact.

## Story

- The scenes are the style's, in its order: the roles (4 seconds, no words), the opening on the actor's photo, the life in
  time order, the quote, the death, the closing question. The first scene is a `highway_roles`, which takes the place of the
  style's film strip.
- Ride only where the story is on the road or on the way back: a journey, a film of the road, a return. The rest of the life stands on full
  screen photos ("Scene plan"). A ride holds 2 to 8 events, and no two rides follow each other.
- Give each event at least two sentences. The ride to it takes about 2 seconds, and a photo that stands for less than a second is
  no photo.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv),
  between two of these scenes.

## Scene plan

- The roles: `highway_roles`. Five to eight signs of the best known roles, the best known one last; one animation with `words` "" and
  one `run` of 4 seconds, or 6 seconds for eight signs. Give a role one of the tool's own things (`thing`) where it fits, since it stands
  out of the sign and catches the sun; every other role gets a drawing. No two signs hold the same thing.
- The opening on the actor's photo: `highway_photo`. One photo of the face, and the name's `caption` at the very word that says the name.
  When the opening is spoken over more than about 8 seconds, the ride goes on to a second photo from another occasion at the surprising
  fact.
- The life: `highway_life`. One photo to an event, `show` on the word that starts the event, at least 3 seconds after the one before, each
  with the year the voice says over it and a `caption` only where it adds a place or a name. An event the voice stays on for more
  than about 8 seconds becomes two events with two photos. Choose photos a little taller than wide, or cut a wide one around its people.
- The quote: `highway_quote`. A photo with the speaker's face and room round it. The lead-in and the quote are one animation, with `show`
  at the lead-in's last words, so the words come onto the screen as they begin.
- The death: `highway_farewell`. A calm photo with the face in its upper two thirds; `remember` on the words of the death, and after it
  one photo for each sentence that follows (a friend who spoke of the person, the grave), at most two. Leave the scene 2.6 seconds
  after its last word, so the other rider is seen leaving.
- The closing question: `depth_photo`, as the concept and the style say.
- The ride opens the video and comes back at specific moments. The scenes between them are full screen photos that slide to the next
  (`footage_mix` with `how` `slide`), as constitution rule 44, step 5, says.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste, and no tool of the comic, the jewel case, the pop-up book
  or the night train look: they read as another video.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Every role's drawing is in the look `road-sign`: `mvs pick-drawing-look <project.json>` writes it into the project and prints its look
  sentence, which opens every prompt (the picture protocol's part 2). It takes the place of the style's film negative.
- Draw a role by one thing alone, with nobody in it, by code: a flat black shape such as a road sign's deer or lorry. Save it as a square PNG
  of 1080 x 1080 with a clear ground; the tool paints it on the yellow sheet. Never draw the work's own design (its vehicle, its
  costume, its emblem).
- Look at each sign at the size it has when the ride passes it, about 300 pixels: a thing you cannot name there is drawn again more simply,
  or another thing of the role takes its place.
- Any other drawing of the video fills its billboard like a photo. Plan one only when no real photo is found, as the concept says.
- These signs are seen as they are, so each drawn one goes to the protocol's critics and carries its review. The tool's own things need
  none.

## Assembly

- Build the video on a machine whose graphics card is free: each of the five tools takes about a minute of drawing for a second of video.
  When other machines have a free card too, let each draw scenes of its own with `scripts/draw_scenes_elsewhere.py`: its first lines say
  how, and the next build takes the finished scenes.

## Scene review

- Refuse as `major` a first scene that is not a `highway_roles` of at least five signs resting on the best known role, a sign a viewer
  cannot name, a ride with no hands on the grips, a time of day that goes back, a shield or a plate over a face, a year on a shield the
  voice does not say, metal letters that name something the voice does not, and a drive-in screen with any words but the speaker's own.
