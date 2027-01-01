# Example and template of the quotation style, taste flying-letter

**The example** is the Studio sample "Amelia Earhart: the last grand adventure" (`studio/samples/quotation-amelia-earhart/`). Open its
`project.json` before you plan a video of this taste: it shows at which word the letter is written, folds itself and flies off, when it takes
ice, falls and is caught, when it leaves for good, and which sentences leave it for full screen photos and films.

**The template** is `template/`: the example's 13 scenes, tools, events and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year, quote and line of the letter a placeholder. A new
video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's portrait, photos and film into `media/`, write the
words, and write in `tasteReason` which letter the person wrote, and before which journey. The words that open the video, the words again and
the closing question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

Write the real letter into `lines`, at most 34 letters to a line, the same lines in all four scenes of the letter. `already` counts the lines
that stand on the sheet before the voice reads the rest.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `transcript_quote` | the person's portrait over the whole screen, their words on a card under the chin (kept in every video) |
| 2 Who wrote it, and before what | `spotlight_photo` | full screen photos: who wrote the words, to whom, and which danger lay ahead |
| 3 How it began | `year_ruler` | full screen photos: the day with the one who gets the letter |
| 4 The letter | `letter_desk` with `already` | the ink writes the words the voice reads, then the sheet folds itself and flies off |
| 5 Why once was not enough | `spotlight_photo` | full screen photos: the welcome, and the wish to do it alone |
| 6 The storm | `letter_flight` with the sky `storm` | ice, the fall and the catch |
| 7 The win | `footage_mix` | photos and films, then the person's own voice |
| 8 One more | `year_ruler` | two photos of the year of the last journey |
| 9 The evening | `letter_flight` with the sky `evening` | the letter grows small, until only the sea is left |
| 10 What is still there | `footage_mix` | one portrait: the letter still exists |
| 11 Why they wrote the words | `letter_desk` with `creased` | the kept letter, with the folds still in it |
| 12 The words again | `transcript_quote` with `still` | the opening's portrait and card, silent (kept in every video) |
| 13 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste flying-letter`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
