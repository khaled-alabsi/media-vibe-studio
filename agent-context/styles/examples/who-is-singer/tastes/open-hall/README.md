# Example and template of the who-is singer style, taste open hall

**The example** is the Studio sample "Who is Marian Anderson" (`studio/samples/who-is-marian-anderson/`). Open its
`project.json` before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and
its events.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year and
quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos
into `media/` and write the words. The picture before the shut doors in the opening, the full screen scenes between the three
scenes of the hall, and the closing question are kept in every video; every other scene is guidance and can be redesigned,
enhanced and extended. Set each photo's `x`, `y`, `from` and `to` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `hall_doors` | the singer's picture before the hall with the name; the open sky and the chairs at the concert; the chained doors at the refusal (kept in every video) |
| 2 The beginning | `footage_mix`, `how` `slide` | seven full screen photos |
| 3 The way up | `tour_photos` | four full screen photos, and what the singer wanted to be judged by |
| 4 The refusal | `spotlight_photo` | four full screen photos, one to a sentence, the real hall among them |
| 5 The singer's own words | `hall_quote` | the words cut into the stone line by line as they are said |
| 6 The day | `spotlight_photo` | one great photo of that day |
| 7 The song | `screen_recording`, `layout` tv | a free film of the singer singing: still while the narrator leads in, then with its sound |
| 8 The doors open | `footage_mix` | six full screen photos: the hall again, the next stage, the singer after |
| 9 The death | `hall_farewell` | only when the singer died: the doors open, the name and the years come |
| 10 The question | `depth_photo` | a pause in which the singer comes forward, then the closing question alone (kept in every video) |

When no free film of the singer singing exists, leave scene 7 out.

The template is made by a script of the owner's private repository from the example, with `--taste open-hall`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
