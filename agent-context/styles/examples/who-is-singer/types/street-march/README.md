# Example and template of the who-is singer style, taste street march

**The example** is the Studio sample "Who is Harry Belafonte" (`studio/samples/who-is-harry-belafonte/`). Open its `project.json`
before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 11 scenes, tools, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year and quote
a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos into `media/`
and write the words. The portrait raised on a sign in the opening, the full screen scenes between the scenes of the march, and the
closing question are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended. Set each
photo's `aim`, `x`, `y`, `from` and `to` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `march_rise` | one portrait on a sign before the brick wall; the song's title, then the name, are raised at their words (kept in every video) |
| 2 Where the sense of right and wrong comes from | `march_walk` | three photos on carried signs, with a place and a year |
| 3 The turning point | `footage_mix`, `how` `slide` | four full screen photos, each sliding to the next |
| 4 The songs | `spotlight_photo` | three full screen photos, one to a sentence |
| 5 The person who brings the singer to the movement | `march_walk` | three photos on carried signs, the person's name and the year raised at their words |
| 6 In their own words | `screen_recording`, `layout` tv | the singer speaking in a free film, never singing |
| 7 The best moment, step by step | `footage_mix`, `how` `slide` | eight full screen photos, the year over the first |
| 8 What came of it | `tour_photos` | four full screen photos of the later years |
| 9 A quote | `march_quote` | the singer's photo on a sign, then the words printed on signs of their own |
| 10 The death | `march_farewell` | only when the singer died: the sign is set down, and two signs with the singer's own words join it |
| 11 The question | `depth_photo` | a pause of 1.5 s in which the singer comes forward, then the closing question alone (kept in every video) |

When no free film of the singer speaking exists, leave scene 6 out.

The template is made by a script of the owner's private repository from the example, with `--taste street-march`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
