# Example and template of the who-is actor style

**The example** is the Studio sample "Who was Patrick Stewart" (`studio/samples/who-is-patrick-stewart-v4/`), the video
the owner approved after his remarks on its drafts. Open its `project.json` before you plan a video of this style: it
shows every scene's tool, its data, its context, its spoken words and its events, and its `media/` shows what each
picture is.

**The template** is `template/`: the example's 8 scenes, tools, looks, events and moves, with every picture a grey card
that names what goes there, every spoken line a sentence that says what it tells, every caption, year, name and quote a
placeholder, and the interview a grey placeholder clip. A new video of this style starts as a copy of `template/` in
`output/studio-projects/<name>/`: put the person's photos into `media/` and write the words. The film strip of the
actor's roles, the opening on the actor's photo and the time rail (every important event, sorted in time) are kept in
every video; every other scene is guidance and can be redesigned, enhanced and extended (the style, "Every video keeps
three parts of the template"). The strip's pictures are drawn for each video, as the style's "Draw sketches" part says.

The whole video is in the look `black` (film black, no blue).

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `sketch_strip` (look `negative`, `old_film`) | six to eight drawings of the best known roles rolling past on an old film for 4 seconds with no words, stopping on the best known one (kept in every video) |
| 2 Opening: the person | `spotlight_photo` with `photos` | the newest photos of the person, one to a sentence, the light falling on the face as the camera zooms in (a photo whose face already fills the screen gets the light and no zoom): the best known role, the surprising fact, the name |
| 3 The time rail | `film_reel` | every event of the life on one reel, in time order, each frame with its year, the theatre sign for a title or an honour |
| 4 A quote | `text_card` (kind `quote`) | the person's words right after the story they belong to: a tall photo of them fills the screen, then moves to the upper half and the words come in large under it (kept in every video) |
| 5 In their own words | `screen_recording` (`layout` tv) | an interview clip on a TV in a dark room, introduced while it stands paused, started with its play button |
| 6 The tribute | `spotlight_photo` | a photo of the person with a friend, the light on each face in turn as the friend's words are told |
| 7 The death | `memorial_photo` | only when the person died: the photo turns black and white into a framed portrait, with the name, the years and the place |
| 8 The question | `brush_photo` | a pause of 1.5 s with no words while the brush paints in the person's last good photo, then the closing question alone |

The template is made by a script of the owner's private repository from the example. When the style changes, or a new
video of it becomes the owner's approved example, make the template again from that example in the same change.
