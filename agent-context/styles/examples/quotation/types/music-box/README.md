# Example and template of the quotation style, taste music-box

**The example** is the Studio sample "Hedy Lamarr: what is inside" (`studio/samples/quotation-hedy-lamarr/`). Open its `project.json`
before you plan a video of this taste: it shows at which word the box opens, when its parts lift out and go back, when the two paper rolls
start, and which sentences leave the box for full screen photos.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the person's portrait and photos into `media/`, write the words, and write in
`tasteReason` what the person had inside that others did not see. The words that open the video, the words again and the closing question
are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `musicbox_quote` | the person's portrait in the lid of the box, their words punched into the paper as they are said (kept in every video) |
| 2 Who said it | `spotlight_photo` | full screen photos of the person: who they are, and what nobody saw |
| 3 The child who looked inside | `musicbox_works` | the box opens, its parts lift out, and it is put together again |
| 4 What others saw, and what they did at home | `footage_mix` | photos that slide to the next |
| 5 The idea | `spotlight_photo` | one full screen photo to a sentence: the trouble, and the idea against it |
| 6 How it works | `musicbox_rolls` | two paper rolls that run in step, one for each side |
| 7 What became of it | `footage_mix` | the plan on paper, then the person's own announcement in a recording |
| 8 The late honour, and why | `year_ruler` | a photo to each year, back to the year of the words |
| 9 The words again | `musicbox_quote` with `still` | the opening's portrait and strip, silent (kept in every video) |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste music-box`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
