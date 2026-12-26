# Example and template of the quotation style, taste board game

**The example** is the Studio sample "Nellie Bly: dead and successful" (`studio/samples/nellie-bly-dead-and-successful/`), the first
video in the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows at which word the figure
hops, when the storm comes and goes, and which sentences leave the board for full screen photos.

**The template** is `template/`: the example's 8 scenes, tools, fields and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this
taste starts as a copy of `template/` in `output/<name>/`: put the scan of the old board, the person's cut-out figure and their photos
into `media/`, write the words, and write in `tasteReason` what the game tells about this person. The words that open the video, the
words again and the closing question are kept in every video; the scenes between them are guidance and can be redesigned, enhanced and
extended.

The boxes on the grey board are the fields of the example's board. Every board has its own: read the new scan at full size, write the
middle of each field you use into `fields` (in percent of the picture), and choose the fields by what the voice says.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `boardgame_quote` | the person's portrait on a card that stands on the open board, their words under it (kept in every video) |
| 2 Held back | `boardgame_trip` | who said the words, the whole board at the promise, the storm that holds the figure |
| 3 Full screen | `footage_mix` | photos that slide to the next, and a film: where the promise came from, the start, the rival |
| 4 The hardest hour and the arrival | `boardgame_trip` | the storm drives the figure back, the sun returns, the figure reaches the goal, the rival's pawn comes after it |
| 5 The person's own book | `book_pages` | an earlier time they kept their word, read page after page, for a person who wrote a book |
| 6 Why | `footage_mix` | one photo of the person and one field of the board: why they said the words |
| 7 The words again | `boardgame_quote` with `still` | the opening's card, silent, 7 seconds (kept in every video) |
| 8 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste board-game`. When the taste changes,
or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
