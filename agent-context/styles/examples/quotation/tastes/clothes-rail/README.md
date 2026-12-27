# Example and template of the quotation style, taste clothes-rail

**The example** is the Studio sample "Anna May Wong: homesick for it" (`studio/samples/quotation-anna-may-wong/`). Open its `project.json`
before you plan a video of this taste: it shows at which word a garment comes, when the camera goes close to a cloth, when clothes are given
up, and which sentences leave the room for full screen photos and films.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the person's portrait, photos and film into `media/`, write the words, choose the
garments the sources tell of, and write in `tasteReason` who chose the person's clothes. The words that open the video, the words again and
the closing question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

Hang only garments that a source tells of, and as many as the words count.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `wardrobe_quote` | the person's portrait on a clothes hanger, their words woven into the label under it as they are said (kept in every video) |
| 2 Who said it | `spotlight_photo` | two full screen photos: the person, and the family they came from |
| 3 What others made them wear | `wardrobe_rail` | a dress, pins, and coat after coat |
| 4 The same look, years later | `footage_mix` | photos that slide to the next, and a film of the person |
| 5 What they wished for | `spotlight_photo` | one full screen photo to a sentence |
| 6 How they were received | `footage_mix` | photos and a film of the person |
| 7 What they chose themselves | `wardrobe_rail` | an old cloth that becomes a gown, and the clothes they give up |
| 8 Why | `year_ruler` | two photos of the person: why they said the words |
| 9 The words again | `wardrobe_quote` with `still` | the opening's portrait and label, silent, 6.7 seconds (kept in every video) |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste clothes-rail`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
