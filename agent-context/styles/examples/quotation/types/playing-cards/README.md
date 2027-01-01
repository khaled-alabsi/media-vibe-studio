# Example and template of the quotation style, taste playing cards

**The example** is the Studio sample "Harry Houdini: one word from my loved departed" (`studio/samples/harry-houdini-one-word/`), the
first video in the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows every card, what it
does and at which word, and where the cards make room for full screen photos.

**The template** is `template/`: the example's 8 scenes, tools, cards and moves, with every picture a grey card of the same size that
names what goes there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new
video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`, write the words, and
write in `tasteReason` what a card tells about this person. The words that open the video, the words again and the closing question are
kept in every video; the scenes between them are guidance and can be redesigned, enhanced and extended.

Choose anew what each card does: a card leans, leaves or is turned only at a sentence that says so. A story in which nobody stays silent
has no empty fan.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `card_quote` | the person's words come up in ink on their own card, the King or the Queen of Spades (kept in every video) |
| 2 The cards | `card_table` | who said the words; two people as two cards: one is turned at the name, one leans, one leaves, one is turned face down at a death |
| 3 Full screen | `footage_mix` | six photos that slide to the next, and a film of the person |
| 4 One photo | `spotlight_photo` | two people in one photo: the light falls on the first, then on the second, whose name comes next |
| 5 Full screen | `footage_mix` | the offer and the answer: photos, and two pages of a book with the quoted words marked in yellow |
| 6 The cards again | `card_table` | a fan of fourteen cards that are all empty, a death, the one who waits, the light that goes out, and the page on which the words stand |
| 7 The words again | `card_quote` with `still` | the opening's card, silent, 7 seconds (kept in every video) |
| 8 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

A page of a book is shown with a yellow marker stroke over the words the voice reads, painted into the picture before the build: without
it nobody finds them on the page.

The template is made by a script of the owner's private repository from the example, with `--taste playing-cards`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
