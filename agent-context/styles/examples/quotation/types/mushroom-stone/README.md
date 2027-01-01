# Example and template of the quotation style, taste mushroom-stone

**The example** is the Studio sample "Beatrix Potter: stronger at thirty" (`studio/samples/quotation-beatrix-potter/`). Open its
`project.json` before you plan a video of this taste: it shows at which word the stone stirs, when the mushroom lifts it and opens, when
the meadow comes, and which sentences leave the design for full screen photos and pictures.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, label and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the portrait, the other photos and the person's own work into `media/`, write the
words, and write in `tasteReason` what lay on the person and what they did almost unseen until it gave way. The words that open the video,
the words again and the closing question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced
and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the portrait over the whole screen, the words on a card under the face (kept in every video) |
| 2 Who wrote it, and where | `footage_mix` | full screen photos: the person, the later famous work, the place, the years before |
| 3 The flat stone | `mushroom_stone` with `start` `closed` | the stone lies flat, then its edge stirs at the words of the wish |
| 4 The work nobody asked for | `footage_mix` | full screen: what the person made, whom they showed it to, who refused |
| 5 The work that found its way | `film_reel` | letters, prints and the cover, each a copy in the reel's narrow shape with a `keep` box, so no word is cut |
| 6 A joy, and a loss | `spotlight_photo` | full screen photos: the one who came, and the one who was left |
| 7 The stone is lifted | `mushroom_stone` with `start` `stirred` | the mushroom lifts the stone and opens, then the meadow stands about 4 s |
| 8 Why the words were written | `film_reel` | the new life, the words of old age, and back to the day of the opening's words |
| 9 The words again | `transcript_quote` with `still` | the opening's photo and card, silent (kept in every video) |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste mushroom-stone`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
