# Example and template of the quotation style, taste motorcycle-in-pieces

**The example** is the Studio sample "Keanu Reeves: the demon ride" (`studio/samples/keanu-reeves-demon-ride/`). Open its
`project.json` before you plan a video of this taste: it shows at which word the motorcycle falls, the helmet is crushed and the new
motorcycle grows, and which sentences leave the workshop for full screen photos.

**The template** is `template/`: the example's 9 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this
taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`, write the words, and write in
`tasteReason` which crash and which new beginning the motorcycle tells. The words that open the video, the words again and the closing
question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

Lay each event of the workshop on the word that names it, from the table in the taste's file. A story in which no helmet was run over
leaves `crush` out.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `workshop_quote` | the person's print on the workshop's wall, their words under it, the blue motorcycle below (kept in every video) |
| 2 The last ride | `footage_mix` | who said the words, what they mean, and the road as far as the bend |
| 3 The crash | `workshop_motorcycle` | the motorcycle falls into its parts, the helmet, all the parts from above |
| 4 The lesson | `spotlight_photo` | one full screen photo for each sentence: what the person learned, and whether it held |
| 5 The love of it | `footage_mix` | where it began, and what the person asked for years later |
| 6 Built anew | `workshop_motorcycle` | the parts are taken off down to the engine, and a new red motorcycle grows round it |
| 7 What came of it | `spotlight_photo` | the success, then back to the road of the crash, and why the person said the words |
| 8 The words again | `workshop_quote` with `still` and `anew` | the opening's print over the new motorcycle, silent, 7 seconds (kept in every video) |
| 9 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste motorcycle-in-pieces`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
