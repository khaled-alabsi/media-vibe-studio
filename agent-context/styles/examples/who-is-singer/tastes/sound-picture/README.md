# Example and template of the who-is singer style, taste sound picture

**The example** is the Studio sample "Who is Bob Weir (sound picture)" (`studio/samples/who-is-bob-weir-sound-picture/`), made in
the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows every scene's tool, its
data, its context, its spoken words and its events.

**The template** is `template/`: the example's 10 scenes, tools, tints, events and moves, with every picture a grey card of the
same size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year and
quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos into
`media/` and write the words. The portraits in columns of the opening, the songs in the shape of a sound wave and the closing
question are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended. Set each photo's
`tint` and `stage_light` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `sound_bars` | three portraits, one to a sentence, in columns that move a little with the voice; the song on the first, the name on the last (kept in every video) |
| 2 Where it began | `sound_rings` | three photos that spread out in rings, with a place and a year |
| 3 The turning point | `sound_string` | six photos, each behind a plucked string, a person's name and a year at their words |
| 4 The songs | `sound_wave` | one photo to a song in the shape of a sound wave, the title under it (kept in every video) |
| 5 The loss or the conflict | `sound_rings` | three photos; the last one stands under what happened |
| 6 A quote | `sound_quote` | a photo of the singer that is drawn up in columns, then the words under it |
| 7 The people | `sound_string` | eight photos for ten sentences, a year on one of them |
| 8 The late years | `sound_bars` | two photos to the honour and the last concerts |
| 9 The death | `memorial_fade` | only when the singer died |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the singer comes forward, then the closing question alone (kept in every video) |

When a free film of the singer speaking exists, it gets a scene of its own on a TV (`screen_recording` with `layout` tv), right
after the story it belongs to.

The template is made by a script of the owner's private repository from the example, with `--taste sound-picture`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
