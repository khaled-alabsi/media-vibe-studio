# Example and template of the quotation style, taste empty-light

**The example** is the Studio sample "Anna Pavlova: my art dies" (`studio/samples/quotation-anna-pavlova/`). Open its `project.json`
before you plan a video of this taste: it shows how the person dances on the stage out of their own film, at which word they vanish, when
smaller steps follow, when the curtain rises on the empty light, and which sentences leave the stage for full screen photos and films.

**The template** is `template/`: the example's 10 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this taste
starts as a copy of `template/` in `output/<name>/`: put the person's portrait, photos and film into `media/`, write the words, and write in
`tasteReason` what was gone when the person was gone. The words that open the video, the words again and the closing question are kept in
every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

The grey figure on the template's stage stands still at one place. In a new film, follow the person's feet: write into `track` where they
stand at each half second (`x` and `y` as shares of the film's picture), so that the light and the steps stay under them.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the person's portrait over the whole screen, their words on a card under the chin (kept in every video) |
| 2 Who said it | `spotlight_photo` | full screen photos: who said the words, and of which art |
| 3 The art, and why no film keeps it | `footage_mix` | photos, then the person's own film |
| 4 The person goes, the steps stay | `dust_steps` | the person dances in the light and vanishes, and smaller steps follow |
| 5 The one who was asked to follow | `year_ruler` | full screen photos: the pupil's lessons, the wish, the no |
| 6 The last journey | `footage_mix` | photos that slide to the next: the way to the last performance, and the death |
| 7 The empty light | `dust_steps` with `curtain` | the curtain rises, and nobody stands in the light |
| 8 Why | `year_ruler` | two photos of the year of the words: why they were said |
| 9 The words again | `transcript_quote` with `still` | the opening's portrait and card, silent (kept in every video) |
| 10 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste empty-light`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
