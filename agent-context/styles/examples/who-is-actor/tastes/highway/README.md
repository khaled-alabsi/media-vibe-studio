# Example and template of the who-is actor style, taste highway

**The example** is the Studio sample "Who was Dennis Hopper (highway)" (`studio/samples/who-is-dennis-hopper/`), made in a design
the owner accepted. Open its `project.json` before you plan a video of this taste: it shows every scene's tool, its data, its
context, its spoken words and its events.

**The template** is `template/`: the example's 8 scenes, tools, look, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year, name and quote a
placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`
and write the words. The roles, the opening on the actor's photo and the life in time order are kept in every video; every other
scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `black`. The ride opens the video and comes back where the story is on the road, at the quote and at
the death; full screen photos stand between them.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `highway_roles` | a ride past five road signs, each with one thing of a role, for 4 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `highway_photo` | the face on a billboard as it looked in the best known role's years, then on a second one with the name at its word, in the morning (kept in every video) |
| 3 The start | `footage_mix` | full screen photos in time order, one sliding to the next, with a place, a year and a name |
| 4 The way back | `highway_photo` | the ride again, in the afternoon: one event to a billboard, up to the best known work |
| 5 The second fall | `footage_mix` | full screen photos: what went wrong after the success, who helped, and the parts that came of it |
| 6 A quote | `highway_quote` | the person's own words on the screen of a drive-in cinema at dusk, beside their photo |
| 7 The death | `highway_farewell` | only when the person died: the name and the years, a photo to each sentence after them, and another rider who leaves into the evening |
| 8 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste highway`. When the taste changes,
or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
