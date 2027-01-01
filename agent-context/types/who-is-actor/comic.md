# Taste: comic

Style: `who-is-actor`

Changes: the look and the tools of six scenes. The whole video is a printed comic: the roles are slanted panels that slam
onto one page, every photo is printed in growing dots of ink, the life is one comic page the camera walks over from panel
to panel, the quote stands in a speech balloon, and at the death the print goes back into dots until bare paper is left.
The flow of the scenes, the words, the voice and the music stay the style's.

Atmosphere: a printed comic on warm paper. Slanted panels, thick ink, yellow boxes and print dots: fast, bold and playful, with
a blow in every picture.

Feeling: excitement and fun; the viewer cheers for somebody who gets up again.

Look: photos in slanted panels on one large page the camera walks over, growing dots of ink, thick black lines, yellow boxes, a speech
balloon; ink, warm paper, yellow, red and teal.

Themes: fighters, action and adventure heroes, masked heroes; a life full of blows, falls and comebacks; somebody the big
studios turned away who came back stronger.

Not for: a quiet life, a great love story, or an actor known for calm and serious parts.

Example and template: `agent-context/styles/examples/who-is-actor/tastes/comic/` (`README.md` lists them). Start a new video
of this taste as a copy of that folder's `template/`, never of the style's own template.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything
else the style says of that scene still holds (what it tells, when things come in, which photo to choose).

The owner, of the draft this taste was built from: "I really love it."

## For every worker

- The project's `style` is `whiteboard`, and its colours are the tools' own: ink, warm paper, yellow, red and teal. Set no
  other colours.
- Every photo keeps its own colours and is printed whole: no photo is redrawn as a comic picture, and nothing is drawn over a
  photo but its yellow boxes.
- Words on the screen are few: a year, a place, a name, the quote. Write no sound word ("POW") and no thought balloon: a
  balloon holds the person's exact words only.

## Story

- The scenes are the style's, in its order: the roles (4 seconds, no words), the opening on the actor's photo, the life in
  time order, the quote, the death, the closing question. The first scene is a `comic_roles`, which takes the place of the
  style's film strip.
- Tell the life on one page of up to 16 events. When the quote belongs in the middle of the life, tell the life on two
  pages, one before the quote and one after it, and never go back to the first page.
- Plan 4 or 9 events for a page when the story allows it, since every panel then has the frame's own shape.
- When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv),
  between two of these scenes.

## Scene plan

- The roles: `comic_roles`. Six to eight drawings of the best known roles, the best known one last; one animation with
  `words` "" and one `run` of 4 seconds, or 5 seconds for eight drawings.
- The opening on the actor's photo: `comic_photo`. One photo of the face, and the yellow box with the name at the very word
  that says the name. When the opening is spoken over more than about 8 seconds, a second photo from another occasion is
  printed at the surprising fact.
- The life: `comic_page`. One photo to an event, each with the year the voice says over it, a `caption` only where it adds a
  place or a name, and `whole` once, on the scene's last sentence, with at least 4 seconds left after it. An event the voice
  stays on for more than about 8 seconds becomes two events with two photos. Give the widest photos to the pages whose
  number of events leaves wide panels.
- The quote: `comic_quote`. A tall photo with the face in its upper half and room beside it for the balloon's tail. The
  lead-in and the quote are one animation, with `show` at the lead-in's last words.
- The death: `comic_farewell`. A calm photo with the chest under the face; `remember` on the words of the death, and after it
  one photo for each sentence that follows (a friend who spoke at the funeral, the grave), at most two.
- The closing question: `depth_photo`, as the concept and the style say.
- Use no `role_run`, `year_ruler`, `memorial_fade` or `text_card` in this taste: their light pages read as another video.
- The style's rule that every video has a scene with the dark photo and the light on the face does not hold in this taste.

## Draw sketches

- Every drawing of the video, the roles' and the life's, is in the look `comic`: `mvs pick-drawing-look <project.json>`
  writes it into the project and prints its look sentence, which opens every prompt (the picture protocol's part 2). It takes
  the place of the style's film negative.
- Draw a role by its sign alone, with nobody in it, by code: a car, a mask, a place, an arena. Large shapes with ink
  outlines, flat colours of the taste, and print dots for the shadows. Draw a person only from behind and by a picture model
  from the actor's photo, as the protocol says.
- Draw the last role tall (1080 x 1920), since it fills the frame, and each other role 1080 x 1280, its sign in the middle:
  the panel's leaning edges take a little off each side.
- These drawings are seen as they are, so each goes to the protocol's critics and carries its review.

## Scene review

- Refuse as `major` a first scene that is not a `comic_roles` of at least six drawings resting on the best known role, a
  drawing that is not in the look `comic`, a life page that does not end on the whole page, a year on the page the voice does
  not say, a yellow box over a face, a balloon whose tail does not point at the speaker's mouth, and a balloon with any words
  but the person's own.
