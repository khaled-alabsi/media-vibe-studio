# Taste: film set

Style: `who-is-actor`

Changes: the look and the tools of five scenes. The video is light, in white, black ink and one red, and its scenes
are set on a film set in daylight in place of a dark cinema: the roles are drawings that fill the frame, the opening
is the actor's photo with a plain name label, the life runs under a ruler of years, the clip plays in a light room, and the death pales into
paper. The flow of the scenes, the words, the voice and the music stay the style's. The style as it is written, with
its film strip and its reel on black, is the taste `film-reel`.

Atmosphere: a film set in daylight. White pages, black ink, one red, photos that fill the frame and a ruler of years: clear,
warm and plain.

Feeling: friendly and at ease; the viewer gets to know a good colleague and is glad for the late success.

Look: photos from edge to edge in their own colours, drawn roles, a ruler of years under the life, plain black letters with one red, a
light room for the film clip, and paper that pales at the end.

Themes: actors known for their craft, for comedy, or for warm and everyday parts; a life told over many years and many places;
long work that was seen late; family, friends and colleagues.

Not for: a dark or frightening story, or a star whose life was glamour and jewels.

Example and template: `agent-context/styles/examples/who-is-actor/tastes/film-set/` (`README.md` lists them). The example is the
Studio sample "Who was Chuck Norris (film set)" (`studio/samples/who-is-chuck-norris-film-set/`); start a new video of
this taste as a copy of that folder's `template/`, never of the style's own template.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

## For every worker

- The whole video is in the look `whiteboard` (the project's `style`), the light look: a white page, black ink and
  the red accent `#e11d2a`. No scene is dark but the closing question's, and nothing is gold.
- Every photo fills the frame. Nothing moves over a photo as a pattern (no slats, no blinds): a photo is there from
  its first frame.
- A band, a paper or a background beside a photo is never plain white: it takes its colour from the photo on screen,
  as if the photo went on behind it. The tools of this taste do that themselves.

## Story

- The scenes are the style's, in its order: the roles (4 seconds, no words), the opening on the actor's photo, the
  life in time order in one scene, the actor's own voice on a TV, the quote, the death, the closing question. The
  first scene is a `role_run`, which takes the place of the style's film strip.

## Scene plan

- The roles: `role_run`. Six to eight drawings of the best known roles, each filling the whole frame, each pushed out
  upwards by the next, the best known one last; one animation with `words` "" and one `run` of 4 seconds.
- The opening on the actor's photo: `footage_mix`. One tall photo fills the frame with a slow push in, whole and
  uncovered, and the actor's name comes in as a plain label (`texts`) at the word that says it, below the chin or at the
  top left, never over the face. When the opening is spoken over more than about 8 seconds, a second photo from another
  occasion comes in at the surprising fact. Show no clapperboard and no camera viewfinder in any scene: the owner, of the
  clapperboard, "We don’t use that shape anymore". The build refuses `set_take`.
- The life: `year_ruler`, one scene for every event, entered once and never left until the life is told. One photo
  to an event in time order, each cut tall around its subject, the year the voice says in the band at the top, a
  white tab with the red bar for a place or a name. It takes the place of the style's reel: no film strip, no
  theatre sign, and the style's rule that the reel takes only portrait photos does not apply, since each photo is cut
  to fill the frame under the band. A photo of a place (a house, a bay) rests with no `focus`, since the words speak of the
  person: a `focus` goes to the actor's face at the words about the actor, or to the one thing a sentence names. ❌ The camera
  goes to the door of a house while the voice speaks of the actor's mother. ✅ The house rests under its name, and the next
  sentence brings the next photo. The band pushes the picture down, so the frame cuts its bottom and the subtitle stands on
  the part above that: give the scene a picture whose subject ends in its upper three quarters (row 1,450 of 1,920), and
  plain ground below it. A role drawing that also stands here gets a second version with everything set higher.
- The actor's own voice: `screen_recording` with `layout` tv, as the style says; in this look the TV stands before a
  light wall on a cabinet of light wood, and the scene closes on the page's colour.
- The quote: `text_card` of kind `quote` with the large photo, as the style says; in this look the card is white with
  red quote marks.
- The death: `memorial_fade`, which takes the place of `memorial_photo`. The photo fills the frame, its colour drains
  while the camera draws back, its lower part pales into paper of the photo's own tone, and the name, a red line, the
  years and the place rise on the paper. Choose a late photo with the face in its upper third.
- The closing question: `depth_photo`, as the concept and the style say: a new photo of the actor fills the frame, `pop` in the
  pause brings the actor forward while the background blurs and darkens, then the question alone. It is the one scene of this
  taste whose background goes dark.
- Set `light` to `none` in every `spotlight_photo` scene, since the tool darkens the photo without it. The style's rule
  that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Before the first drawing, let the program choose the look: `mvs pick-drawing-look <project.json>` draws one of this
  taste's looks at random (`screen-print`, `pencil` or `watercolour`), writes it into the project as `drawingLook` and
  prints its look sentence. Run it once for each video, make every role drawing of the video in that look, and choose
  another only when the user names one (`--look <name>`). The owner: "I want all three styles ... to be random. So each
  video should call a random tool that tell it which one to use. In the future we may add more styles". A new look is
  an entry in `agent-context/base/drawing-looks.json` and its name in this taste's `drawing_looks`.
- That sentence is the picture protocol's part 2: put it first in each description, in place of the style's film
  negative.
- Draw each role tall, 864 x 1536, since each fills the tall frame, and cut off the white margin a picture model leaves
  round it.
- A role drawn by code in the look `pencil` or `watercolour` is first drawn flat: natural colours, one colour to a
  shape, thin dark outlines, hard edges (`shape-rendering="crispEdges"`), no shading. Then `mvs paint-drawings
  <pictures> --look <name> --out <folder>` paints it by hand, about 10 seconds a picture with no model. For `pencil`, give two
  shapes that touch colours of a different brightness: a dark tower on a dark night sky is lost in grey. Draw a thing made of tubes (a wheelchair, a bicycle, a bed frame) in
  solid black lines that run into each other, on light ground: on dark ground the hatching swallows their joints, and it
  looks broken into pieces.
- In the look `screen-print`, a description that needs night or dusk gets a red sky in place of a black one, so no picture
  comes out dark.
- A sign held in a hand (a rifle, a stick) comes out as another thing in `screen-print`: give the person empty hands and
  put the sign in the scene (a holster on the hip, a truck, an aeroplane).

## Scene review

- Refuse as `major` a scene on a dark background other than the closing question's, a first scene that is not a `role_run` of at least six drawings
  resting on the best known role, a role drawing that is not in the look the project's `drawingLook` names, a clapperboard or a camera viewfinder in any scene, a band or paper beside a photo that is plain white, a moving pattern laid over
  a photo, and a picture of the life scene whose subject the frame's bottom cuts or the subtitle covers.
