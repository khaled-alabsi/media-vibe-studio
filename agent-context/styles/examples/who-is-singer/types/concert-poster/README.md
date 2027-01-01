# Example and template of the who-is singer style, taste concert poster

**The example** is the Studio sample "Who is Mike Love (concert posters)" (`studio/samples/who-is-mike-love-concert-posters/`),
the video the owner accepted. Its German subtitle version is the sample
`studio/samples/who-is-mike-love-concert-posters-atlas-of-everything-german-subtitles/`. Open the example's `project.json`
before you plan a video of this taste: it shows every scene's tool, its data, its context, its spoken words and its events.

**The template** is `template/`: the example's 11 scenes, tools, inks, events and moves, with every picture a grey card of the
same size that names what goes there, every spoken line a sentence that says what it tells, every song, name, place, year and
quote a placeholder, and the clip a grey placeholder clip. A new video of this taste starts as a copy of `template/` in
`output/<name>/`: put the singer's photos into `media/` and write the words. The printed portrait of the opening, the songs on
the wall and the closing question are kept in every video; every other scene is guidance and can be redesigned, enhanced and
extended. Set each photo's `tint` anew: it belongs to the photo, not to the scene.

| Scene | Tool | What it holds |
|---|---|---|
| 1 Opening | `poster_print` | the portrait printed colour by colour, one ink to a sentence, the song and the name under the chin (kept in every video) |
| 2 Where it began | `poster_fold` | three photos that fold open, with a place and a year |
| 3 The turning point | `poster_tear` | four photos, each torn off to show the next, with a year |
| 4 The songs | `poster_wall` | one poster to a song, pasted at its words, then the whole wall (kept in every video) |
| 5 The conflict | `poster_tear` | four photos; the last one stands under the singer's own words |
| 6 The people | `poster_column` | five photos that turn past on an advertising column, a name or a year on two of them |
| 7 A quote | `poster_quote` | a photo of the singer with the person the quote is about, then the words printed under it |
| 8 In their own words | `screen_recording` (`layout` tv) | the singer's own speaking voice on a TV, introduced while it stands paused |
| 9 The late years | `poster_fold` | five photos to the honour and what came with it |
| 10 The death | `memorial_fade` | only when the singer died |
| 11 The question | `depth_photo` | a pause of 1.5 s in which the singer comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste concert-poster`. When the
taste changes, or a new video of it becomes the owner's approved example, make the template again from that example in the
same change.
