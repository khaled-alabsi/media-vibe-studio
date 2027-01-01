# Example and template of the quotation style, taste medals

**The example** is the Studio sample "Annie Oakley: one dollar" (`studio/samples/annie-oakley-one-dollar/`). Open its `project.json`
before you plan a video of this taste: it shows at which word each medal is hung up, when they melt, and which sentences leave the show
case for full screen photos and paintings.

**The template** is `template/`: the example's 9 scenes, tools, medals and moves, with every picture a grey card that names what goes
there, every spoken line a sentence that says what it tells, and every name, place, year and quote a placeholder. A new video of this
taste starts as a copy of `template/` in `output/<name>/`: put the person's portrait and photos into `media/`, write the words, write the
person's name into both `medal_case` scenes, and write in `tasteReason` what the medals tell about this person. The words that open the
video, the words again and the closing question are kept in every video; the scenes between them are guidance and can be redesigned,
enhanced and extended.

Give each medal the sign and the ribbon that fit what was won, and hang as many as the words name successes. The case takes six. Keep the
same medals in the same order in the second case, so the viewer knows them again when they melt.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `medal_quote` | the person's portrait in the show case, their words on the card under it (kept in every video) |
| 2 The hard years | `footage_mix` | who said the words, a film of the person, then photos and paintings of their childhood's time that slide to the next |
| 3 The first thing they gave | `spotlight_photo` | two full screen photos: home again, and what the person did for their family |
| 4 The medals | `medal_case` | a medal is hung up at each success the voice names |
| 5 What nobody was told | `footage_mix` | what they caught up on for themselves, and what they paid for others |
| 6 The medals are melted | `medal_case` | the whole case, the medals in the pot, the coins on the table |
| 7 Why | `spotlight_photo` | one quiet photo of the person: why they said the words |
| 8 The words again | `medal_quote` with `still` | the opening's case, silent, 8 seconds (kept in every video) |
| 9 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste medals`. When the taste changes, or a
new video of it becomes the owner's approved example, make the template again from that example in the same change.
