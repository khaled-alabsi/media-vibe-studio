# Example and template of the who-is actor style, taste comic

**The example** is the Studio sample "Who was Bruce Lee (comic)" (`studio/samples/who-is-bruce-lee/`), a video the owner
approved and had uploaded. Its version with German subtitles is
`studio/samples/who-was-bruce-lee-comic-atlas-of-everything-german-subtitles/`. Open the example's `project.json` before you
plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 7 scenes, tools, look, events and moves, with every picture a grey card of
the same size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year,
name and quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the
person's photos into `media/` and write the words. The roles, the opening on the actor's photo and the life in time order
are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `whiteboard`, and its drawings are in the look `comic`.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `comic_roles` | six drawings of the best known roles, landing one after the other as slanted panels of one page for 4 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `comic_photo` | one tall photo of the actor printed in growing dots of ink, and the name in a yellow box at its word (kept in every video) |
| 3 The life | `comic_page` | the events in time order, one slanted panel to an event on one large page the camera walks over; a yellow box with a year or a name; the whole page at the end (kept in every video) |
| 4 A quote | `comic_quote` | the person's own words in a speech balloon beside their face, right after the story they belong to |
| 5 The way back | `comic_page` | the second page: the blow, how the person got up again, and the best known work |
| 6 The death | `comic_farewell` | only when the person died: the print goes back into dots until bare paper is left, with the name and the years; then a photo for each sentence that follows |
| 7 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv) in a
scene of its own, which this example has none of.

The template is made by a script of the owner's private repository from the example, with `--taste comic`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same
change.
