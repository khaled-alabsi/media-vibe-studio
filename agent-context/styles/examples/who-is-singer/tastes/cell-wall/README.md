# Example and template of the who-is singer style, taste cell wall

**The example** is the Studio sample "Who is Johnny Cash" (`studio/samples/who-is-johnny-cash/`). Open its `project.json`
before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year and
quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos
into `media/` and write the words. The picture on the cell's wall in the opening, the full screen scenes between the cells, and
the closing question are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended. Set
each photo's `x`, `y`, `from` and `to` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `cell_wall` | 1.6 s of the singer's face alone, then the wall with the name and the song's title scratched in; the camera leaves for the other cells, each with a picture of the singer (kept in every video) |
| 2 The beginning | `footage_mix`, `how` `slide` | eight full screen photos, three of them with a year |
| 3 The singer's own voice | `screen_recording`, `layout` tv | a free film in which the singer speaks: still while the narrator leads in, then with its sound |
| 4 The trouble begins | `footage_mix` | one full screen photo of the singer at work |
| 5 The night in a cell | `cell_night` | an empty bunk: the days are scratched, the pills land, and the morning sun comes in |
| 6 The way back | `tour_photos` | eight full screen photos, one of them with a year and a place |
| 7 A quote | `cell_quote` | the singer's face, then the words scratched into the wall line by line |
| 8 The late years | `spotlight_photo` | four full screen photos, one to a sentence |
| 9 The death | `cell_farewell` | only when the singer died: the empty cell, its door open, and the picture that stays |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the singer comes forward, then the closing question alone (kept in every video) |

When no source tells of a night in a cell, leave scene 5 out, and tell the trouble in full screen photos. When no free film of the
singer speaking exists, leave scene 3 out.

The template is made by a script of the owner's private repository from the example, with `--taste cell-wall`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
