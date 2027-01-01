# Example and template of the who-is actor style, taste film set

**The example** is the Studio sample "Who was Chuck Norris (film set)" (`studio/samples/who-is-chuck-norris-film-set/`),
the video the owner approved and had uploaded. Its German subtitle version is the sample "Who was Chuck Norris (German
subtitles)" (`studio/samples/who-was-chuck-norris-german-subtitles/`). Open the example's `project.json` before you plan a
video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 7 scenes, tools, look, events and moves, with every picture a grey card of
the same size that names what goes there, every spoken line a sentence that says what it tells, every caption, year,
name and quote a placeholder, and the clip a grey placeholder clip. A new video of this taste starts as a copy of
`template/` in `output/<name>/`: put the person's photos into `media/` and write the words. The roles,
the opening on the actor's photo and the life under the ruler of years are kept in every video; every other scene is
guidance and can be redesigned, enhanced and extended. The role pictures are drawn for each video, in the look `mvs
pick-drawing-look` draws at random for it, as the taste's "Draw sketches" part says.

The whole video is in the look `whiteboard` (white page, black ink, one red).

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `role_run` | six to eight drawings of the best known roles, each filling the frame, pushed out upwards by the next for 4 seconds with no words, resting on the best known one (kept in every video) |
| 2 Opening: the person | `footage_mix` | one tall photo of the actor fills the frame with a slow push in, and the name comes in as a plain label at its word, never over the face (kept in every video; the example still shows the clapperboard this scene had before, which the build now refuses) |
| 3 The life | `year_ruler` | every event of the life in time order, one photo to an event under a band with the year and a ruler of years; a tab with a place or a name; a `focus` on a part of a large photo the voice stays on (kept in every video) |
| 4 In their own words | `screen_recording` (`layout` tv) | the person's own clip on a TV before a light wall on a light wood cabinet, introduced while it stands paused |
| 5 A quote | `text_card` (kind `quote`) | the person's words right after the story they belong to: a tall photo of them, then the words on a white card with red quote marks |
| 6 The death | `memorial_fade` | only when the person died: the photo's colour drains, its lower part pales into paper, and the name, a red line, the years and the place rise there |
| 7 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video; the example still shows a flat photo there, which the build now refuses) |

The template is made by a script of the owner's private repository from the example, with `--taste film-set`. When
the taste changes, or a new video of it becomes the owner's approved example, make the template again from that example
in the same change.
