# Example and template of the who-is singer style, taste sheet music

**The example** is the Studio sample "Who is Josephine Baker" (`studio/samples/who-is-josephine-baker/`). Open its `project.json`
before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 12 scenes, tools, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every song, name, place, year, hidden
line and quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the singer's photos
into `media/` and write the words. The portrait on the sheet in the opening, the scene in which the secret is told, the full screen
scenes between them, and the closing question are kept in every video; every other scene is guidance and can be redesigned, enhanced
and extended. Set each photo's `x`, `y`, `from` and `to` anew: they belong to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `sheet_secret` | the singer's face, then the sheet of music with the name and the song's title; one hidden word comes up (kept in every video) |
| 2 The beginning | `footage_mix`, `how` `slide` | four full screen photos, the year of birth over the first |
| 3 From the first work to the breakthrough | `tour_photos` | five full screen photos, two of them with a place |
| 4 The singer's own record | `screen_recording`, `layout` tv | a free film of the singer, while a free record is heard for one line |
| 5 How the secret began | `footage_mix`, `how` `slide` | seven full screen photos, with a year and a place |
| 6 The secret is told | `sheet_secret` | three hidden lines come up between the staves, each at its word (kept in every video) |
| 7 How it was thanked | `spotlight_photo` | two full screen photos, one to a sentence |
| 8 What the singer made of it | `tour_photos` | two full screen photos: the place, then the people |
| 9 A quote | `sheet_quote` | the singer's face, then the words written in ink between the staves |
| 10 The late years | `spotlight_photo` | four full screen photos, one to a sentence |
| 11 The death | `sheet_farewell` | only when the singer died: the portrait pales, and one word of the song is changed by hand |
| 12 The question | `depth_photo` | a pause of 1.5 s in which the singer comes forward, then the closing question alone (kept in every video) |

When no free film or no free record of the singer exists, leave scene 4 out. When the singer never changed the words of the song, leave
the events `strike` and `write` out of scene 11.

The template is made by a script of the owner's private repository from the example, with `--taste sheet-music`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
