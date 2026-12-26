# Example and template of the quotation style, taste speaking-hands

**The example** is the Studio sample "Lon Chaney: the lowliest people" (`studio/samples/lon-chaney-lowliest-people/`). Open its
`project.json` before you plan a video of this taste: it shows at which word each hand comes up, what it says, which photos hang on the
wall, and which sentences leave the wall for full screen photos and films.

**The template** is `template/`: the example's 8 scenes, tools, hands and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this
taste starts as a copy of `template/` in `output/<name>/`: put the person's portraits and photos into `media/`, write the words, and write
in `tasteReason` what the hands tell about this person. The words that open the video, the words again and the closing question are kept
in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

Give each hand the move that the sentence says, from the table in the taste's file. A story in which nobody signs still keeps the first
wall scene for whose hands they are, and the second one for the moment they stop.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `hands_quote` | the person's portrait in a frame on the sunlit wall, their words under it (kept in every video) |
| 2 Whose hands they are | `hands_wall` | who said the words, then the two hands that speak, stop, and are helped by another hand |
| 3 The way in | `footage_mix` | photos and films that slide to the next: what stood in the way, and the chance |
| 4 The proof | `spotlight_photo` | one full screen photo of the moment that decided it |
| 5 What they did with it | `footage_mix` | the works, one picture each, and what the person did for others |
| 6 The hand that says it | `hands_wall` | the signs at the end of the story, the hand that sinks, and why the person said the words |
| 7 The words again | `hands_quote` with `still` | the opening's frame, silent, 7 seconds (kept in every video) |
| 8 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste speaking-hands`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
