# Example and template of the who-is actor style, taste night train

**The example** is the Studio sample "Who was Patrick Stewart: Captain Picard (night train)"
(`studio/samples/who-is-patrick-stewart-picard/`), made in a design the owner accepted. Open its `project.json` before you plan a
video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 9 scenes, tools, look, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year, name and quote a
placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`
and write the words. The roles, the opening on the actor's photo and the life in time order are kept in every video; every other
scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `black`. The look of the train opens the video and comes back for the journey, the quote and the death;
full screen photos stand between them. The train itself is seen in the opening and once more, at the death.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `train_roles` | a lit carriage rolls past with one solid thing of each role in its windows, for 4 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `train_photo` | the face comes in the light of a passing lamp, then a second photo from another occasion with the name on a blue sign at its word (kept in every video) |
| 3 The journey | `train_life` | the departures that led to the best known part, one photo to a stop, each in the light of the next lamp; no train rides between them |
| 4 The conflict | `footage_mix` | full screen photos, one sliding to the next, each person named on the blue sign |
| 5 A quote | `train_quote` | the person's own words on a paper ticket, spoken in their own recording when a free one exists |
| 6 The price of the success | `spotlight_photo` | full screen photos with no light on a part: what the success could cost, and the work that came of it |
| 7 The return | `footage_mix` | full screen photos: how the person took the best known part up again |
| 8 The death | `train_farewell` | only when the person died: the train rides past for the one time in the video and goes into a tunnel, the photo turns grey over the name and the year, then one photo to a sentence, a friend's over the friend's own name |
| 9 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

A role's thing stands on a clear ground, as `scripts/night-train/piece.py` draws it: replace the template's grey cards by such PNG
pictures.

The template is made by a script of the owner's private repository from the example, with `--taste night-train`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
