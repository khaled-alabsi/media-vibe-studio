# Example and template of the who-is actor style, taste jewel case

**The example** is the Studio sample "Who was Elizabeth Taylor (jewel case)" (`studio/samples/who-is-elizabeth-taylor/`), made in a
design the owner accepted. Its version with German subtitles is
`studio/samples/who-was-elizabeth-taylor-jewel-case-atlas-of-everything-germ/`. Open the example's `project.json` before you
plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 8 scenes, tools, look, events and moves, with every picture a grey card of
the same size that names what goes there, every spoken line a sentence that says what it tells, and every caption, year,
name and quote a placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the
person's photos into `media/` and write the words. The roles, the opening on the actor's photo and the life in time order
are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended.

The whole video is in the look `black`, and the signs of the roles are in the look `gold-sign`.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening: the roles | `jewel_roles` | six cut stones, each with a gold sign of one best known role, for 4 seconds with no words, the best known one last (kept in every video) |
| 2 Opening: the person | `jewel_photo` | the best known role, then a portrait at the surprising fact, each coming together out of facets, and the name in gold at its word (kept in every video) |
| 3 The life | `jewel_necklace` | the events in time order, one locket to an event, a year or a name in gold; the whole necklace at the end (kept in every video) |
| 4 The best known work | `jewel_photo` | how the person got the part, what the work is about, and what came of it, one photo to each |
| 5 The turning point | `footage_mix` | full screen photos, one sliding to the next: what the person did with the fame, with a year and a name |
| 6 A quote | `jewel_quote` | the person's own words, engraved on the gold plate of an open locket under their photo |
| 7 The death | `jewel_farewell` | only when the person died: the facets go dark one after the other, with the name and the years |
| 8 The question | `depth_photo` | a pause of 1.5 s with no words in which the person comes forward out of their last good photo while the background blurs, then the closing question alone (kept in every video) |

When a film or a recording of the actor may be used, it plays on the style's TV (`screen_recording` with `layout` tv) in a
scene of its own, which this example has none of.

The template is made by a script of the owner's private repository from the example, with `--taste jewel-case`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same
change.
