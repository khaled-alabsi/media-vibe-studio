# Example and template of the who-is singer style, taste front row

**The example** is the Studio sample "Who is Nina Simone" (`studio/samples/who-is-nina-simone/`). Open its
`project.json` before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and
its events.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year and
quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos
into `media/` and write the words. The picture on the piano in the opening, the scene of the two seats, the full screen scenes
between the scenes of the room, and the closing question are kept in every video; every other scene is guidance and can be
redesigned, enhanced and extended. Set each photo's `from` and `to` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `recital_opening` | the singer's picture and name on the piano; the camera draws back to the two front seats (kept in every video) |
| 2 The first music | `footage_mix`, `how` `slide` | four full screen photos |
| 3 The seats | `recital_seats` | the hat and the bag in the front row, then at the back, then in front again (kept in every video) |
| 4 The singer's own words | `recital_quote` | the words printed on the programme line by line as they are said |
| 5 The refusal | `spotlight_photo` | three full screen photos, one to a line |
| 6 The way up | `tour_photos` | six full screen photos with the fast sideways change |
| 7 The singer's own song | `spotlight_photo` | four full screen photos, one to a sentence |
| 8 The later years | `footage_mix` | five full screen photos |
| 9 The death | `recital_farewell` | only when the singer died: the name and the years, then the empty chairs |
| 10 The question | `depth_photo` | a pause in which the singer comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste front-row`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
