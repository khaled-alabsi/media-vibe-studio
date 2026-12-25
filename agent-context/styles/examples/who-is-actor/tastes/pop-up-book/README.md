# Example and template of the who-is actor style, taste pop-up book

**The example** is the Studio sample "Who was Leslie Nielsen (pop-up book)" (`studio/samples/who-is-leslie-nielsen/`), made in a
design the owner accepted. Its version with German subtitles is
`studio/samples/who-was-leslie-nielsen-pop-up-book-atlas-of-everything-germa/`. Open the example's `project.json` before you
plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 9 scenes, tools, look, events and moves, with every picture a grey card of
the same size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year,
name and quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the
person's photos into `media/` and write the words. The roles, the opening on the actor's photo and the life in time order
are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `black`, and the things of the roles are in the look `paper-cut`. The book opens the video and comes
back at the quote, the best known work and the death; full screen photos and the film on the television stand between them.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `popup_roles` | four paper things of the best known roles, each on its own page, for 6 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `popup_photo` | the person cut out of a photo on a page, first with the one face, then with the other at the surprising fact, and the name at its word (kept in every video) |
| 3 The life | `footage_mix` | full screen photos in time order, one sliding to the next, with a year, a place and a title (kept in every video) |
| 4 A quote | `popup_quote` | the person's own words, folded open line by line beside their photo |
| 5 The turning point | `footage_mix` | full screen photos: who saw what the others did not, and the part that came of it |
| 6 The best known work | `popup_life` | page after page: the next work, what went wrong, the best known work and one scene of it, and how it went |
| 7 The person's own voice | `screen_recording` | a free film of the person on the style's television, introduced before it plays; left out when none is free |
| 8 The death | `popup_farewell` | only when the person died: the paper scenery folds away, with the name and the years, then a photo of what came after |
| 9 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste pop-up-book`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same
change.
