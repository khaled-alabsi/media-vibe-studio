# Example and template of the quotation style, taste book

**The example** is the Studio sample "Ellen Terry: to be very happy or very miserable" (`studio/samples/ellen-terry-happy-or-miserable/`),
the first video in the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows every
page's photo, its printed words, the words the voice says, and at which word a page is turned or torn.

**The template** is `template/`: the example's 4 scenes, tools, pages, turns and tears, with every picture a grey card of the same
size that names what goes there, every spoken line a sentence that says what it tells, and every name, place, year and quote a
placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`,
write the words, print them on the pages, and write in `tasteReason` why this design fits this person. The words that open the video,
the words again and the closing question are kept in every video; the pages between them are guidance and can be redesigned, enhanced
and extended.

Choose anew which page is torn: it belongs to the sentence that says who parted, not to a place in the scene. Without such a sentence
no page is torn. A page with words alone stands where the story speaks of something that is not there.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `book_quote` | the person's words under a close portrait, underlined by a pencil while they are spoken, two of them in red (kept in every video) |
| 2 The story | `book_pages` | 31 pages, one to nearly every sentence: who said the words, the first chapter with its torn page, a stranger, the happy years, a second torn page, the person's own recorded voice on two pages, the great night, the end, and why the words were written |
| 3 The words again | `book_quote` with `still` | the opening's page as the reader left it, silent, 6.5 seconds (kept in every video) |
| 4 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste book`. When the taste changes, or a
new video of it becomes the owner's approved example, make the template again from that example in the same change.
