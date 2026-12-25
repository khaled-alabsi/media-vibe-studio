# Example and template of the quotation style, taste gramophone

**Very limited use:** only for a singer or musician whose own record is free to use and is the video's music
(`agent-context/tastes/quotation/gramophone.md`).

**The example** is the Studio sample "Harry Lauder: when my heart is breaking" (`studio/samples/harry-lauder-heart-is-breaking/`), the
video of the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows at which word the
needle is lifted, how long the song stays silent, and at which word it plays on.

**The template** is `template/`: the example's 7 scenes, tools, things and moves, with every picture a grey card of the same size that
names what goes there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new
video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos and their own records into `media/`,
name the records in `musicRecordings` and the first one on the label (`record`), write the words, and write in `tasteReason` what the
record tells about this person. The words that open the video, the words again and the closing question are kept in every video; the
scenes between them are guidance and can be redesigned, enhanced and extended.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `gramophone_quote` | the whole gramophone plays the person's record; their words come up on its sleeve (kept in every video) |
| 2 The song stops | `gramophone_table` | who said the words, what they wanted to give up, the needle that is lifted, a telegram on the still record, the one who was lost |
| 3 The silence | `footage_mix` | full screen photos with no music: where the person went, and what would end without them |
| 4 The song plays on | `gramophone_table` with `starts_silent` | who asked them to come back, what changed their mind, and the needle that goes down again |
| 5 That day and after | `footage_mix` | full screen photos that slide to the next, and a film of the person |
| 6 The words again | `gramophone_quote` with `still` | the opening's sleeve while the record plays, 7 seconds (kept in every video) |
| 7 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste gramophone`. When the taste changes,
or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
