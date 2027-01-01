# Example and template of the quotation style, taste red thread

**The example** is the Studio sample "Marie Dressler: something for others" (`studio/samples/marie-dressler-something-for-others/`),
the first video in the design the owner accepted. Open its `project.json` before you plan a video of this taste: it shows every
scene's tool, its data, its context, its spoken words, and what the thread does at which word.

**The template** is `template/`: the example's 6 scenes, tools, sewn things, events and moves, with every picture a grey card of the
same size that names what goes there, every spoken line a sentence that says what it tells, and every name, place, year and quote a
placeholder. A new video of this taste starts as a copy of `template/` in `output/<name>/`: put the person's photos into `media/`,
write the words, and write in `tasteReason` why this design fits this person. The words that open the video, the words again and the
closing question are kept in every video; every other scene is guidance and can be redesigned, enhanced and extended.

Choose anew, for each photo, what is sewn on it and where: it belongs to the photo and to the sentence, not to the scene. Look at
where the face, the hands and the empty cloth are before you set a place.

| Scene | Tool | What it holds |
|---|---|---|
| 1 The words | `thread_quote` | the person's words, stitched under the chin of a close portrait while they are spoken (kept in every video) |
| 2 Who said it, and the first story | `thread_cloth` | eleven photos, one to nearly every sentence; the name written in thread, a year, two people hand in hand, a tear, a bow |
| 3 The next person of the story | `footage_mix` | a short film of the place in its time, then two photos of the person who comes in, with their name |
| 4 What came of it | `thread_cloth` | thirteen photos: the help given, the trouble, the help that comes back, and why the words were said |
| 5 The words again | `thread_quote` with `still` | the opening's photo and words, whole and silent, 7 seconds (kept in every video) |
| 6 The question | `depth_photo` | a pause of 1.5 s in which the person comes forward, then the closing question alone (kept in every video) |

The template is made by a script of the owner's private repository from the example, with `--taste red-thread`. When the taste
changes, or a new video of it becomes the owner's approved example, make the template again from that example in the same change.
