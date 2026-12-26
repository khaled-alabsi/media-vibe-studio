# Example and template of the who-is actor style, taste poker table

**The example** is the Studio sample "Who was James Garner (poker table)" (`studio/samples/who-is-james-garner/`). Open its
`project.json` before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its
events.

**The template** is `template/`: the example's 12 scenes, tools, look, events and moves, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year, name and quote a
placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`
and write the words. The roles, the opening on the actor's photo and the life in time order are kept in every video; every other
scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `black`. The table opens the video and comes back at the lucky chance, the fight, the quote and the
death; full screen photos and the actor's own film stand between them.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `poker_roles` | five court cards dealt one after the other, each with one thing of a role, for 4 to 5 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `poker_photo` | the face on a card as it looked in the best known role's years, then a second one with the name on a brass plate at its word (kept in every video) |
| 3 The childhood | `footage_mix` | full screen photos of the place in that time, one sliding to the next, with the year of the birth |
| 4 The lucky chance | `poker_place` | a row of cars on cards: somebody leaves a place, the person takes it, and the photo shows them at that age |
| 5 The first success | `footage_mix` | full screen photos: the work that made the person known, and the family |
| 6 The person's own voice | `screen_recording` | a free film of the person on a TV, introduced by the narrator |
| 7 The fight | `poker_bet` | a bet against the towers of somebody stronger, one move to a sentence; the towers fall only when a source says the person won |
| 8 The second success | `spotlight_photo` | a photo each for the work, its award, the next trouble and how it ended |
| 9 A quote | `poker_quote` | the person's own words, printed on a card under their photo |
| 10 Somebody close | `spotlight_photo` | who stood by the person, tied to a late work |
| 11 The death | `poker_farewell` | only when the person died: a calm photo, the name and the years on a brass plate, then a photo to the sentence after it |
| 12 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste poker-table`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
