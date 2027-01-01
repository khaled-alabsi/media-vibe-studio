# Example and template of the quotation style, taste hidden-globe

**The example** is the Studio sample "Mark Twain: how poor I am" (`studio/samples/quotation-mark-twain/`). Open its `project.json`
before you plan a video of this taste: it shows at which word the closet opens, when the camera goes to the globe, how each flag
leaves at its own name, and which sentences leave the design for full screen photos.

**The template** is `template/`: the example's 13 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, label and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the portrait and the other photos into `media/`, write the words, and write in
`tasteReason` who belonged to the family, and who died or moved away in which order. The flags carry the names of one family: draw them
anew with `scripts/hidden-globe/scene.py` for another one. The words that open the video, the words again and the closing question are
kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the portrait over the whole screen, the words on a card under the face (kept in every video) |
| 2 Who wrote it, and what is not meant | `footage_mix` | an old, small film of the person whole on a strip of film (`"as": "film_strip"`) with the name, then a photo |
| 3 The loss that could be made good | `spotlight_photo` | full screen photos, one for each sentence |
| 4 The first one is gone | `film_reel` | the person, the one who died with the name, then the person with their own words |
| 5 Who else went | `year_ruler` | one portrait for each, with the year and the name |
| 6 The last one at home | `spotlight_photo` | the portrait, then the house, with the light on its doors at the word "home" |
| 7 The last evening | `film_reel` | photos of the person, one with their own words |
| 8 The morning | `footage_mix` | the portrait of the one who died, then the person who writes |
| 9 The hidden present | `hidden_globe` with `start` `closet` | the door opens at the word that names the closet, the camera goes near at the word that names the globe |
| 10 The person before the present | `depth_photo` | the person with the eyes turned away |
| 11 The count | `hidden_globe` with `start` `flags` | one flag leaves at each name, in short sentences; then the camera passes along the fallen flags (`near`) |
| 12 The words again | `transcript_quote` with `still` | the opening's photo and card, silent (kept in every video) |
| 13 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste hidden-globe`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
